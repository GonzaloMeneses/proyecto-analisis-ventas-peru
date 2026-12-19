# Pipeline ETL para limpiar los CSV crudos de data/raw/, calcular metricas por
# transaccion, guardar los CSV procesados y cargar la base SQLite andestech_peru.db.

from datetime import datetime
import json
from pathlib import Path
import re
import sqlite3
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
REPORTS_DIR = BASE_DIR / "reports"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = PROCESSED_DIR / "andestech_peru.db"
AUDIT_PATH = REPORTS_DIR / "auditoria_calidad.json"

MAPA_CIUDADES = {
    "lima": "Lima",
    "arequipa": "Arequipa",
    "areqipa": "Arequipa",
    "trujillo": "Trujillo",
    "trujilo": "Trujillo",
    "cusco": "Cusco",
    "cuzco": "Cusco",
    "piura": "Piura",
    "chiclayo": "Chiclayo",
}


def limpiar_dim_productos(df_raw: pd.DataFrame) -> pd.DataFrame:
    df = df_raw.copy()
    for col in ["id_producto", "nombre_producto", "categoria", "marca"]:
        df[col] = df[col].astype(str).str.strip()
    df["costo_unitario"] = pd.to_numeric(df["costo_unitario"], errors="coerce").round(2)
    df["precio_lista"] = pd.to_numeric(df["precio_lista"], errors="coerce").round(2)
    return df.drop_duplicates(subset=["id_producto"], keep="first").reset_index(drop=True)


def limpiar_dim_tiendas(df_raw: pd.DataFrame) -> pd.DataFrame:
    df = df_raw.copy()
    for col in ["id_tienda", "nombre_tienda", "tipo_canal", "ciudad_sede"]:
        df[col] = df[col].astype(str).str.strip()
    return df.drop_duplicates(subset=["id_tienda"], keep="first").reset_index(drop=True)


def limpiar_dim_clientes(df_raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    df = df_raw.copy()
    registros_iniciales = len(df)

    df["id_cliente"] = df["id_cliente"].astype(str).str.strip()
    df["segmento_cliente"] = df["segmento_cliente"].astype(str).str.strip()

    mask_ciudad_nula = df["ciudad"].isna() | (df["ciudad"].astype(str).str.strip() == "")
    nulos_ciudad = int(mask_ciudad_nula.sum())

    ciudades_estandarizadas = 0
    ciudades_limpias = []
    for valor in df["ciudad"]:
        if pd.isna(valor) or str(valor).strip() == "":
            ciudades_limpias.append("No Especificado")
            continue
        original = str(valor)
        clave = re.sub(r"\s+", " ", original.strip()).lower()
        estandar = MAPA_CIUDADES.get(clave, original.strip().title())
        if original != estandar:
            ciudades_estandarizadas += 1
        ciudades_limpias.append(estandar)

    df["ciudad"] = ciudades_limpias
    df["fecha_registro"] = pd.to_datetime(
        df["fecha_registro"], format="mixed", dayfirst=False
    ).dt.strftime("%Y-%m-%d")

    duplicados_cli = int(df.duplicated(subset=["id_cliente"]).sum())
    df = df.drop_duplicates(subset=["id_cliente"], keep="first").reset_index(drop=True)

    metricas_cli = {
        "registros_iniciales": registros_iniciales,
        "registros_finales": len(df),
        "duplicados_eliminados": duplicados_cli,
        "nulos_imputados_ciudad": nulos_ciudad,
        "ciudades_estandarizadas": ciudades_estandarizadas,
        "criterio_nulos_ciudad": (
            "Se reemplazaron los nulos por 'No Especificado' para no alterar la "
            "participación real de Lima o provincias y mantener la integridad de clientes."
        ),
    }
    return df, metricas_cli


def parsear_fecha_venta(valor: str) -> tuple[str | None, bool]:
    # Convierte YYYY-MM-DD o DD/MM/YYYY al formato estandar ISO YYYY-MM-DD
    if pd.isna(valor):
        return None, False
    texto = str(valor).strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", texto):
        return texto, False
    if re.fullmatch(r"\d{2}/\d{2}/\d{4}", texto):
        dt = datetime.strptime(texto, "%d/%m/%Y")
        return dt.strftime("%Y-%m-%d"), True
    try:
        dt = pd.to_datetime(texto, dayfirst=True)
        return dt.strftime("%Y-%m-%d"), True
    except Exception:
        return None, False


def limpiar_fact_ventas(
    df_raw: pd.DataFrame,
    df_productos: pd.DataFrame,
    df_clientes: pd.DataFrame,
    df_tiendas: pd.DataFrame,
) -> tuple[pd.DataFrame, dict]:
    df = df_raw.copy()
    registros_iniciales = len(df)

    for col in ["id_venta", "id_producto", "id_cliente", "id_tienda", "estado_pedido"]:
        df[col] = df[col].astype(str).str.strip()

    duplicados_eliminados = int(df.duplicated(subset=["id_venta"], keep="first").sum())
    df = df.drop_duplicates(subset=["id_venta"], keep="first").copy()

    fechas_corregidas = 0
    fechas_invalidas = 0
    fechas_limpias = []
    for val in df["fecha_venta"]:
        iso, corregida = parsear_fecha_venta(val)
        if iso is None:
            fechas_invalidas += 1
        elif corregida:
            fechas_corregidas += 1
        fechas_limpias.append(iso)
    df["fecha_venta"] = fechas_limpias

    df["cantidad"] = pd.to_numeric(df["cantidad"], errors="coerce")
    df["precio_unitario"] = pd.to_numeric(df["precio_unitario"], errors="coerce")
    df["descuento_pct"] = pd.to_numeric(df["descuento_pct"], errors="coerce")
    df["costo_envio"] = pd.to_numeric(df["costo_envio"], errors="coerce").fillna(0.0)

    # Descarte de filas fuera de rango valido
    mask_fecha_mala = df["fecha_venta"].isna()
    mask_cant_mala = df["cantidad"].isna() | (df["cantidad"] <= 0)
    mask_precio_malo = df["precio_unitario"].isna() | (df["precio_unitario"] <= 0)
    mask_desc_malo = (
        df["descuento_pct"].isna()
        | (df["descuento_pct"] < 0)
        | (df["descuento_pct"] > 90)
    )

    invalidos_cantidad = int(mask_cant_mala.sum())
    invalidos_descuento = int(mask_desc_malo.sum())
    invalidos_precio = int(mask_precio_malo.sum())

    mask_corrupto = mask_fecha_mala | mask_cant_mala | mask_precio_malo | mask_desc_malo
    registros_invalidos_descartados = int(mask_corrupto.sum())
    df = df[~mask_corrupto].copy()

    # Validacion de llaves contra las tres dimensiones
    mask_fk_valida = (
        df["id_producto"].isin(df_productos["id_producto"])
        & df["id_cliente"].isin(df_clientes["id_cliente"])
        & df["id_tienda"].isin(df_tiendas["id_tienda"])
    )
    huerfanos_descartados = int((~mask_fk_valida).sum())
    df = df[mask_fk_valida].copy()

    mask_mp_nulo = df["metodo_pago"].isna() | (
        df["metodo_pago"].astype(str).str.strip().isin(["", "nan", "None"])
    )
    nulos_metodo_pago = int(mask_mp_nulo.sum())
    df.loc[mask_mp_nulo, "metodo_pago"] = "No Especificado"
    df["metodo_pago"] = df["metodo_pago"].astype(str).str.strip()

    df["cantidad"] = df["cantidad"].astype(int)
    df["precio_unitario"] = df["precio_unitario"].round(2)
    df["descuento_pct"] = df["descuento_pct"].round(2)
    df["costo_envio"] = df["costo_envio"].round(2)

    # Calculo de ingresos, costos y margenes por transaccion
    mapa_costos = df_productos.set_index("id_producto")["costo_unitario"]
    costo_unit = df["id_producto"].map(mapa_costos)

    df["venta_bruta"] = (df["cantidad"] * df["precio_unitario"]).round(2)
    df["monto_descuento"] = (df["venta_bruta"] * (df["descuento_pct"] / 100.0)).round(2)
    df["venta_neta"] = (df["venta_bruta"] - df["monto_descuento"]).round(2)
    df["costo_total"] = (df["cantidad"] * costo_unit).round(2)
    df["margen_bruto"] = (df["venta_neta"] - df["costo_total"]).round(2)
    df["margen_pct"] = (
        (df["margen_bruto"] / df["venta_neta"]).where(df["venta_neta"] > 0, 0.0) * 100.0
    ).round(2)

    df = df.sort_values(["fecha_venta", "id_venta"]).reset_index(drop=True)

    registros_finales = len(df)
    pct_retencion = round((registros_finales / registros_iniciales) * 100.0, 2)

    metricas_ventas = {
        "registros_iniciales": registros_iniciales,
        "registros_finales": registros_finales,
        "duplicados_eliminados": duplicados_eliminados,
        "fechas_corregidas": fechas_corregidas,
        "fechas_invalidas_descartadas": fechas_invalidas,
        "nulos_imputados_metodo_pago": nulos_metodo_pago,
        "registros_invalidos_descartados": registros_invalidos_descartados,
        "detalle_invalidos": {
            "cantidad_menor_igual_cero": invalidos_cantidad,
            "descuento_fuera_de_rango_0_90": invalidos_descuento,
            "precio_menor_igual_cero": invalidos_precio,
            "integridad_referencial_huerfanos": huerfanos_descartados,
        },
        "porcentaje_retencion_datos": pct_retencion,
        "criterio_nulos_metodo_pago": (
            "Se imputaron como 'No Especificado' para no perder ventas reales al "
            "conciliar montos y poder rastrear los registros sin medio de pago."
        ),
        "criterio_registros_invalidos": (
            "Se descartaron transacciones con cantidad <= 0 o descuento fuera de 0%-90% "
            "por tratarse de errores de registro incompatibles con las reglas de venta."
        ),
    }

    return df, metricas_ventas


def cargar_sqlite(
    df_productos: pd.DataFrame,
    df_clientes: pd.DataFrame,
    df_tiendas: pd.DataFrame,
    df_ventas: pd.DataFrame,
) -> None:
    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute("PRAGMA foreign_keys = ON;")

        cur.executescript(
            """
            CREATE TABLE dim_productos (
                id_producto     TEXT PRIMARY KEY,
                nombre_producto TEXT NOT NULL,
                categoria       TEXT NOT NULL,
                marca           TEXT NOT NULL,
                costo_unitario  REAL NOT NULL CHECK (costo_unitario > 0),
                precio_lista    REAL NOT NULL CHECK (precio_lista > 0)
            );

            CREATE TABLE dim_clientes (
                id_cliente       TEXT PRIMARY KEY,
                ciudad           TEXT NOT NULL,
                segmento_cliente TEXT NOT NULL,
                fecha_registro   TEXT NOT NULL
            );

            CREATE TABLE dim_tiendas (
                id_tienda     TEXT PRIMARY KEY,
                nombre_tienda TEXT NOT NULL,
                tipo_canal    TEXT NOT NULL,
                ciudad_sede   TEXT NOT NULL
            );

            CREATE TABLE fact_ventas (
                id_venta        TEXT PRIMARY KEY,
                fecha_venta     TEXT NOT NULL,
                id_producto     TEXT NOT NULL,
                id_cliente      TEXT NOT NULL,
                id_tienda       TEXT NOT NULL,
                cantidad        INTEGER NOT NULL CHECK (cantidad > 0),
                precio_unitario REAL NOT NULL CHECK (precio_unitario > 0),
                descuento_pct   REAL NOT NULL CHECK (descuento_pct >= 0 AND descuento_pct <= 90),
                costo_envio     REAL NOT NULL CHECK (costo_envio >= 0),
                metodo_pago     TEXT NOT NULL,
                estado_pedido   TEXT NOT NULL,
                venta_bruta     REAL NOT NULL,
                monto_descuento REAL NOT NULL,
                venta_neta      REAL NOT NULL,
                costo_total     REAL NOT NULL,
                margen_bruto    REAL NOT NULL,
                margen_pct      REAL NOT NULL,
                FOREIGN KEY (id_producto) REFERENCES dim_productos(id_producto),
                FOREIGN KEY (id_cliente)  REFERENCES dim_clientes(id_cliente),
                FOREIGN KEY (id_tienda)   REFERENCES dim_tiendas(id_tienda)
            );
            """
        )

        df_productos.to_sql("dim_productos", conn, if_exists="append", index=False)
        df_clientes.to_sql("dim_clientes", conn, if_exists="append", index=False)
        df_tiendas.to_sql("dim_tiendas", conn, if_exists="append", index=False)
        df_ventas.to_sql("fact_ventas", conn, if_exists="append", index=False)

        cur.executescript(
            """
            CREATE INDEX idx_fact_fecha     ON fact_ventas(fecha_venta);
            CREATE INDEX idx_fact_producto  ON fact_ventas(id_producto);
            CREATE INDEX idx_fact_cliente   ON fact_ventas(id_cliente);
            CREATE INDEX idx_fact_tienda    ON fact_ventas(id_tienda);
            CREATE INDEX idx_fact_estado    ON fact_ventas(estado_pedido);
            CREATE INDEX idx_cli_ciudad     ON dim_clientes(ciudad);
            CREATE INDEX idx_prod_categoria ON dim_productos(categoria);
            """
        )

        errores_fk = cur.execute("PRAGMA foreign_key_check;").fetchall()
        if errores_fk:
            raise RuntimeError(f"Error de llaves foraneas: {errores_fk[:5]}")

        conn.commit()
    finally:
        conn.close()


def main() -> None:
    print("Ejecutando limpieza ETL y carga a SQLite ...")

    raw_prod = pd.read_csv(RAW_DIR / "dim_productos.csv")
    raw_tiendas = pd.read_csv(RAW_DIR / "dim_tiendas.csv")
    raw_clientes = pd.read_csv(RAW_DIR / "dim_clientes.csv")
    raw_ventas = pd.read_csv(RAW_DIR / "fact_ventas_crudas.csv")

    df_prod = limpiar_dim_productos(raw_prod)
    df_tiendas = limpiar_dim_tiendas(raw_tiendas)
    df_clientes, metricas_cli = limpiar_dim_clientes(raw_clientes)
    df_ventas, metricas_ventas = limpiar_fact_ventas(
        raw_ventas, df_prod, df_clientes, df_tiendas
    )

    df_prod.to_csv(PROCESSED_DIR / "dim_productos.csv", index=False, encoding="utf-8-sig")
    df_tiendas.to_csv(PROCESSED_DIR / "dim_tiendas.csv", index=False, encoding="utf-8-sig")
    df_clientes.to_csv(PROCESSED_DIR / "dim_clientes.csv", index=False, encoding="utf-8-sig")
    df_ventas.to_csv(PROCESSED_DIR / "fact_ventas.csv", index=False, encoding="utf-8-sig")

    cargar_sqlite(df_prod, df_clientes, df_tiendas, df_ventas)

    auditoria = {
        "proyecto": "AndesTech Perú - Análisis de ventas",
        "fecha_ejecucion_etl": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "moneda": "PEN (S/)",
        "resumen_global": {
            "registros_iniciales_ventas": metricas_ventas["registros_iniciales"],
            "registros_finales_ventas": metricas_ventas["registros_finales"],
            "duplicados_eliminados": metricas_ventas["duplicados_eliminados"],
            "fechas_corregidas": metricas_ventas["fechas_corregidas"],
            "ciudades_estandarizadas": metricas_cli["ciudades_estandarizadas"],
            "nulos_imputados_total": (
                metricas_ventas["nulos_imputados_metodo_pago"]
                + metricas_cli["nulos_imputados_ciudad"]
            ),
            "nulos_imputados_metodo_pago": metricas_ventas["nulos_imputados_metodo_pago"],
            "nulos_imputados_ciudad": metricas_cli["nulos_imputados_ciudad"],
            "registros_invalidos_descartados": metricas_ventas[
                "registros_invalidos_descartados"
            ],
            "porcentaje_retencion_datos": metricas_ventas["porcentaje_retencion_datos"],
            "total_incidencias_resueltas": (
                metricas_ventas["duplicados_eliminados"]
                + metricas_ventas["fechas_corregidas"]
                + metricas_cli["ciudades_estandarizadas"]
                + metricas_ventas["nulos_imputados_metodo_pago"]
                + metricas_cli["nulos_imputados_ciudad"]
                + metricas_ventas["registros_invalidos_descartados"]
            ),
        },
        "detalle_por_tabla": {
            "fact_ventas": metricas_ventas,
            "dim_clientes": metricas_cli,
            "dim_productos": {"registros_finales": len(df_prod)},
            "dim_tiendas": {"registros_finales": len(df_tiendas)},
        },
    }

    with open(AUDIT_PATH, "w", encoding="utf-8") as f:
        json.dump(auditoria, f, ensure_ascii=False, indent=2)

    r = auditoria["resumen_global"]
    print(f"Registros iniciales ventas   : {r['registros_iniciales_ventas']:,}")
    print(f"Duplicados eliminados        : {r['duplicados_eliminados']:,}")
    print(f"Fechas estandarizadas        : {r['fechas_corregidas']:,}")
    print(f"Ciudades normalizadas        : {r['ciudades_estandarizadas']:,}")
    print(f"Nulos imputados (MP/Ciudad)  : {r['nulos_imputados_metodo_pago']:,} / {r['nulos_imputados_ciudad']:,}")
    print(f"Registros invalidos excluidos: {r['registros_invalidos_descartados']:,}")
    print(f"Registros finales cargados   : {r['registros_finales_ventas']:,} ({r['porcentaje_retencion_datos']:.2f}%)")
    print(f"Base SQLite creada en        : {DB_PATH}")
    print(f"Auditoria guardada en        : {AUDIT_PATH}")


if __name__ == "__main__":
    main()
