# Ejecuta las 10 consultas de sql/consultas_negocio.sql sobre andestech_peru.db,
# guarda la salida en reports/resultados_sql.txt y exporta el libro Excel gerencial.

from datetime import datetime
import json
from pathlib import Path
import re
import sqlite3
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "processed" / "andestech_peru.db"
SQL_PATH = BASE_DIR / "sql" / "consultas_negocio.sql"
AUDIT_PATH = BASE_DIR / "reports" / "auditoria_calidad.json"
TXT_OUT_PATH = BASE_DIR / "reports" / "resultados_sql.txt"
XLSX_OUT_PATH = BASE_DIR / "reports" / "reporte_gerencial_andestech.xlsx"

NOMBRES_PESTANAS = {
    "01": "01_Tendencia_Mensual",
    "02": "02_Canal_y_Categoria",
    "03": "03_Tramos_Descuento",
    "04": "04_Pareto_80_20",
    "05": "05_Top_Rentab_Perdidas",
    "06": "06_Desempeno_Ciudad",
    "07": "07_Segmentacion_RFM",
    "08": "08_Recompra_Retencion",
    "09": "09_Cancel_y_Devoluc",
    "10": "10_Resumen_Anual",
}


def cargar_consultas_sql(ruta_sql: Path) -> list[tuple[str, str, str]]:
    contenido = ruta_sql.read_text(encoding="utf-8")
    patron = re.compile(r"^-- CONSULTA (\d+): (.+)$", re.MULTILINE)
    coincidencias = list(patron.finditer(contenido))

    consultas = []
    for i, match in enumerate(coincidencias):
        num = match.group(1)
        titulo = match.group(2).strip()
        inicio = match.end()
        fin = coincidencias[i + 1].start() if i + 1 < len(coincidencias) else len(contenido)
        bloque_sql = contenido[inicio:fin].strip()
        consultas.append((num, titulo, bloque_sql))
    return consultas


def aplicar_estilos_hoja(ws, titulo_hoja: str, df: pd.DataFrame) -> None:
    navy_fill = PatternFill(start_color="0F2942", end_color="0F2942", fill_type="solid")
    header_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
    zebra_fill = PatternFill(start_color="F4F7FA", end_color="F4F7FA", fill_type="solid")
    alert_fill = PatternFill(start_color="FDECEC", end_color="FDECEC", fill_type="solid")

    title_font = Font(name="Calibri", size=13, bold=True, color="FFFFFF")
    subtitle_font = Font(name="Calibri", size=9, italic=True, color="D9E6F2")
    header_font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
    data_font = Font(name="Calibri", size=10, color="1E293B")
    negative_font = Font(name="Calibri", size=10, bold=True, color="B91C1C")

    thin_border = Border(
        left=Side(style="thin", color="CBD5E1"),
        right=Side(style="thin", color="CBD5E1"),
        top=Side(style="thin", color="CBD5E1"),
        bottom=Side(style="thin", color="CBD5E1"),
    )

    n_cols = max(len(df.columns), 1)
    ws.views.sheetView[0].showGridLines = True

    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=n_cols)
    ws.cell(row=1, column=1, value=f"AndesTech Perú | {titulo_hoja}").font = title_font
    ws.cell(row=1, column=1).fill = navy_fill
    ws.cell(row=1, column=1).alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 28

    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=n_cols)
    ws.cell(
        row=2,
        column=1,
        value=f"Base: andestech_peru.db | Moneda: Soles (S/) | {datetime.now().strftime('%Y-%m-%d %H:%M')}",
    ).font = subtitle_font
    ws.cell(row=2, column=1).fill = navy_fill
    ws.cell(row=2, column=1).alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[2].height = 18

    header_row = 4
    ws.row_dimensions[header_row].height = 24
    for col_idx, col_name in enumerate(df.columns, start=1):
        etiqueta = col_name.replace("_", " ").upper()
        cell = ws.cell(row=header_row, column=col_idx, value=etiqueta)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = thin_border

    for row_idx, (_, fila) in enumerate(df.iterrows(), start=header_row + 1):
        es_par = (row_idx % 2) == 0
        ws.row_dimensions[row_idx].height = 20
        for col_idx, col_name in enumerate(df.columns, start=1):
            val = fila[col_name]
            if pd.isna(val):
                val = None
            cell = ws.cell(row=row_idx, column=col_idx, value=val)
            cell.font = data_font
            cell.border = thin_border
            if es_par:
                cell.fill = zebra_fill

            nombre_l = col_name.lower()
            if isinstance(val, (int, float)) and val is not None:
                if "soles" in nombre_l:
                    cell.number_format = '"S/ "#,##0.00;-"S/ "#,##0.00;"S/ "0.00'
                    cell.alignment = Alignment(horizontal="right", vertical="center")
                elif "pct" in nombre_l:
                    cell.number_format = '0.00"%"'
                    cell.alignment = Alignment(horizontal="right", vertical="center")
                elif isinstance(val, int) or "anio" in nombre_l or "ranking" in nombre_l or "posicion" in nombre_l:
                    cell.number_format = "0" if "anio" in nombre_l else "#,##0"
                    cell.alignment = Alignment(horizontal="right", vertical="center")
                else:
                    cell.number_format = "#,##0.00"
                    cell.alignment = Alignment(horizontal="right", vertical="center")

                if val < 0 and ("margen" in nombre_l or "perdida" in nombre_l):
                    cell.font = negative_font
                    cell.fill = alert_fill
            else:
                cell.alignment = Alignment(horizontal="left", vertical="center")

    for col_idx, col_name in enumerate(df.columns, start=1):
        letra = get_column_letter(col_idx)
        max_len = len(col_name.replace("_", " ")) + 3
        for val in df[col_name].head(100):
            if pd.notna(val):
                largo = len(str(val))
                if "soles" in col_name.lower():
                    largo += 5
                max_len = max(max_len, largo)
        ws.column_dimensions[letra].width = min(max(max_len + 3, 12), 44)

    ws.freeze_panes = f"A{header_row + 1}"
    ws.auto_filter.ref = f"A{header_row}:{get_column_letter(n_cols)}{header_row + len(df)}"


def crear_portada_excel(wb: Workbook, resultados: dict[str, pd.DataFrame]) -> None:
    ws = wb.active
    ws.title = "00_Resumen_Ejecutivo"
    ws.views.sheetView[0].showGridLines = True

    navy_fill = PatternFill(start_color="0F2942", end_color="0F2942", fill_type="solid")
    sub_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
    card_fill = PatternFill(start_color="F1F5F9", end_color="F1F5F9", fill_type="solid")
    thin_border = Border(
        left=Side(style="thin", color="CBD5E1"),
        right=Side(style="thin", color="CBD5E1"),
        top=Side(style="thin", color="CBD5E1"),
        bottom=Side(style="thin", color="CBD5E1"),
    )

    ws.merge_cells("A1:E1")
    ws["A1"] = "AndesTech Perú: Reporte de ventas y rentabilidad (2024 - 2026)"
    ws["A1"].font = Font(name="Calibri", size=14, bold=True, color="FFFFFF")
    ws["A1"].fill = navy_fill
    ws["A1"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[1].height = 32

    ws.merge_cells("A2:E2")
    ws["A2"] = "Fuente: andestech_peru.db | Moneda: Soles peruanos (S/) | Periodo: Ene 2024 a Nov 2026"
    ws["A2"].font = Font(name="Calibri", size=10, italic=True, color="E2E8F0")
    ws["A2"].fill = navy_fill
    ws["A2"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[2].height = 20

    df_anual = resultados["10"]
    ventas_tot = float(df_anual["ventas_netas_soles"].sum())
    margen_tot = float(df_anual["margen_bruto_soles"].sum())
    margen_pct = (margen_tot / ventas_tot * 100.0) if ventas_tot else 0.0
    pedidos_comp = int(df_anual["pedidos_completados"].sum())
    pedidos_tot = int(df_anual["pedidos_totales"].sum())
    perdidas_cd = float(df_anual["ventas_perdidas_cancel_dev_soles"].sum())
    ticket_prom = ventas_tot / pedidos_comp if pedidos_comp else 0.0
    tasa_cd = ((pedidos_tot - pedidos_comp) / pedidos_tot * 100.0) if pedidos_tot else 0.0

    ws.merge_cells("A4:E4")
    ws["A4"] = "1. Indicadores consolidados (2024 - 2026)"
    ws["A4"].font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    ws["A4"].fill = sub_fill
    ws["A4"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[4].height = 24

    kpis = [
        ("Ventas netas completadas", ventas_tot, '"S/ "#,##0.00'),
        ("Margen bruto total", margen_tot, '"S/ "#,##0.00'),
        ("Margen bruto porcentual", margen_pct, '0.00"%"'),
        ("Ticket promedio (completados)", ticket_prom, '"S/ "#,##0.00'),
        ("Pedidos completados", pedidos_comp, "#,##0"),
        ("Tasa de cancelación y devolución", tasa_cd, '0.00"%"'),
        ("Ingresos no concretados (cancelados/devueltos)", perdidas_cd, '"S/ "#,##0.00'),
    ]

    for idx, (nombre, valor, fmt) in enumerate(kpis, start=5):
        ws.row_dimensions[idx].height = 21
        c1 = ws.cell(row=idx, column=1, value=nombre)
        c2 = ws.cell(row=idx, column=2, value=valor)
        c1.font = Font(name="Calibri", size=10, bold=True, color="0F172A")
        c2.font = Font(name="Calibri", size=10, bold=True, color="0F2942")
        c1.fill = card_fill
        c2.fill = card_fill
        c1.border = thin_border
        c2.border = thin_border
        c2.number_format = fmt
        c2.alignment = Alignment(horizontal="right", vertical="center")

    if AUDIT_PATH.exists():
        audit = json.loads(AUDIT_PATH.read_text(encoding="utf-8"))["resumen_global"]
        start_r = 14
        ws.merge_cells(f"A{start_r}:E{start_r}")
        ws[f"A{start_r}"] = "2. Resumen de limpieza de datos (ETL)"
        ws[f"A{start_r}"].font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        ws[f"A{start_r}"].fill = sub_fill
        ws[f"A{start_r}"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
        ws.row_dimensions[start_r].height = 24

        filas_audit = [
            ("Registros crudos iniciales (fact_ventas_crudas)", audit["registros_iniciales_ventas"], "#,##0"),
            ("Duplicados eliminados", audit["duplicados_eliminados"], "#,##0"),
            ("Fechas estandarizadas (DD/MM/YYYY a ISO)", audit["fechas_corregidas"], "#,##0"),
            ("Ciudades normalizadas", audit["ciudades_estandarizadas"], "#,##0"),
            ("Valores nulos imputados (pago y ciudad)", audit["nulos_imputados_total"], "#,##0"),
            ("Registros inválidos descartados", audit["registros_invalidos_descartados"], "#,##0"),
            ("Registros finales cargados en SQLite", audit["registros_finales_ventas"], "#,##0"),
            ("Porcentaje de retención", audit["porcentaje_retencion_datos"], '0.00"%"'),
        ]
        for offset, (nombre, valor, fmt) in enumerate(filas_audit, start=1):
            r = start_r + offset
            ws.row_dimensions[r].height = 20
            c1 = ws.cell(row=r, column=1, value=nombre)
            c2 = ws.cell(row=r, column=2, value=valor)
            c1.font = Font(name="Calibri", size=10, color="1E293B")
            c2.font = Font(name="Calibri", size=10, bold=True, color="0F2942")
            c1.border = thin_border
            c2.border = thin_border
            c2.number_format = fmt
            c2.alignment = Alignment(horizontal="right", vertical="center")

    ws.column_dimensions["A"].width = 48
    ws.column_dimensions["B"].width = 24
    ws.column_dimensions["C"].width = 18
    ws.column_dimensions["D"].width = 18
    ws.column_dimensions["E"].width = 18


def main() -> None:
    print("Ejecutando consultas SQL sobre andestech_peru.db ...")

    consultas = cargar_consultas_sql(SQL_PATH)
    if len(consultas) != 10:
        raise RuntimeError(f"Se esperaban 10 consultas en {SQL_PATH}, se encontraron {len(consultas)}.")

    conn = sqlite3.connect(DB_PATH)
    resultados: dict[str, pd.DataFrame] = {}
    titulos: dict[str, str] = {}
    bloques_txt = [
        "AndesTech Peru - Resultados de las 10 consultas SQL",
        f"Base de datos: {DB_PATH.name} | Generado: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
    ]

    try:
        for num, titulo, query in consultas:
            df = pd.read_sql_query(query, conn)
            resultados[num] = df
            titulos[num] = titulo

            bloques_txt.append(f"CONSULTA {num}: {titulo} ({len(df)} filas)")
            bloques_txt.append("-" * 90)
            bloques_txt.append(df.to_string(index=False))
            bloques_txt.append("")
            print(f"Consulta {num}: {titulo} ({len(df)} filas)")

        df_canal_resumen = pd.read_sql_query(
            """
            SELECT
                t.nombre_tienda AS canal_venta,
                t.tipo_canal,
                COUNT(v.id_venta) AS pedidos_completados,
                ROUND(COUNT(v.id_venta) * 100.0 / SUM(COUNT(v.id_venta)) OVER (), 2) AS participacion_pedidos_pct,
                COUNT(DISTINCT v.id_cliente) AS clientes_unicos,
                ROUND(COUNT(v.id_venta) * 1.0 / COUNT(DISTINCT v.id_cliente), 2) AS pedidos_por_cliente,
                ROUND(SUM(v.venta_neta), 2) AS ventas_netas_soles,
                ROUND(AVG(v.venta_neta), 2) AS ticket_promedio_soles,
                ROUND(SUM(v.margen_bruto), 2) AS margen_bruto_soles,
                ROUND(SUM(v.margen_bruto) * 100.0 / SUM(v.venta_neta), 2) AS margen_pct
            FROM fact_ventas v
            INNER JOIN dim_tiendas t ON v.id_tienda = t.id_tienda
            WHERE v.estado_pedido = 'Completado'
            GROUP BY t.nombre_tienda, t.tipo_canal
            ORDER BY ticket_promedio_soles DESC;
            """,
            conn,
        )
        bloques_txt.append("ANEXO: Comparativa consolidada por canal de venta")
        bloques_txt.append("-" * 90)
        bloques_txt.append(df_canal_resumen.to_string(index=False))
        bloques_txt.append("")

        df_mp_zona = pd.read_sql_query(
            """
            SELECT
                v.metodo_pago,
                CASE WHEN c.ciudad = 'Lima' THEN 'Lima'
                     WHEN c.ciudad = 'No Especificado' THEN 'No Especificado'
                     ELSE 'Provincia' END AS zona,
                COUNT(*) AS pedidos_totales,
                SUM(CASE WHEN v.estado_pedido IN ('Cancelado', 'Devuelto') THEN 1 ELSE 0 END) AS fallidos,
                ROUND(SUM(CASE WHEN v.estado_pedido IN ('Cancelado', 'Devuelto') THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 2) AS tasa_falla_pct,
                ROUND(SUM(CASE WHEN v.estado_pedido IN ('Cancelado', 'Devuelto') THEN v.venta_neta ELSE 0 END), 2) AS dinero_perdido_soles
            FROM fact_ventas v
            INNER JOIN dim_clientes c ON v.id_cliente = c.id_cliente
            GROUP BY v.metodo_pago, zona
            ORDER BY tasa_falla_pct DESC;
            """,
            conn,
        )
        bloques_txt.append("ANEXO: Cancelacion y devolucion por metodo de pago y zona")
        bloques_txt.append("-" * 90)
        bloques_txt.append(df_mp_zona.to_string(index=False))
        bloques_txt.append("")

    finally:
        conn.close()

    TXT_OUT_PATH.write_text("\n".join(bloques_txt), encoding="utf-8")
    print(f"Resultados guardados en: {TXT_OUT_PATH}")

    wb = Workbook()
    crear_portada_excel(wb, resultados)

    for num, df in resultados.items():
        nombre_hoja = NOMBRES_PESTANAS[num]
        ws = wb.create_sheet(title=nombre_hoja)
        aplicar_estilos_hoja(ws, f"Consulta {num}: {titulos[num]}", df)

    wb.save(XLSX_OUT_PATH)
    print(f"Reporte Excel guardado en: {XLSX_OUT_PATH}")


if __name__ == "__main__":
    main()
