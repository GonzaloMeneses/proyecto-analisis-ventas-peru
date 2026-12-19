# Generador de datos simulados para el caso AndesTech Peru (2024 - 2026).
# Crea las 4 tablas crudas en data/raw/ con estacionalidad local e inconsistencias
# de captura para probar el proceso de limpieza ETL.

from pathlib import Path
import numpy as np
import pandas as pd

SEED = 42
RNG = np.random.default_rng(SEED)

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)


def generar_dim_productos() -> pd.DataFrame:
    # (nombre, categoria, marca, costo_unitario, precio_lista, peso_demanda)
    # Laptops y Smartphones tienen margenes base ajustados (~15%-19%), tipico en retail tech.
    catalogo = [
        # Laptops
        ("Laptop ProBook 14 i5 16GB", "Laptops", "HP", 2680.0, 3190.0, 5.5),
        ("Laptop IdeaPad Slim 5 Ryzen 7", "Laptops", "Lenovo", 2850.0, 3390.0, 6.2),
        ("Laptop MacBook Air M3 13\"", "Laptops", "Apple", 4420.0, 5199.0, 4.8),
        ("Laptop ThinkPad E14 i7 16GB", "Laptops", "Lenovo", 3740.0, 4450.0, 3.6),
        ("Laptop VivoBook 15 OLED i5", "Laptops", "Asus", 2320.0, 2790.0, 5.0),
        ("Laptop Pavilion Gaming RTX 4050", "Laptops", "HP", 3980.0, 4690.0, 2.9),
        ("Laptop Nitro V15 Gaming RTX 4060", "Laptops", "Acer", 4250.0, 4990.0, 2.4),
        ("Laptop Inspiron 15 i5 8GB", "Laptops", "Dell", 2050.0, 2450.0, 3.2),
        ("Laptop ZenBook 14 Ultralight", "Laptops", "Asus", 4590.0, 5390.0, 1.3),
        # Smartphones
        ("Smartphone Galaxy S24 256GB", "Smartphones", "Samsung", 2890.0, 3399.0, 6.8),
        ("Smartphone iPhone 15 128GB", "Smartphones", "Apple", 3360.0, 3949.0, 6.4),
        ("Smartphone Redmi Note 13 Pro", "Smartphones", "Xiaomi", 1090.0, 1299.0, 8.2),
        ("Smartphone Galaxy A55 5G", "Smartphones", "Samsung", 1420.0, 1699.0, 7.5),
        ("Smartphone iPhone 15 Pro 256GB", "Smartphones", "Apple", 4390.0, 5149.0, 3.4),
        ("Smartphone Poco X6 Pro 5G", "Smartphones", "Xiaomi", 1290.0, 1549.0, 5.1),
        ("Smartphone Moto Edge 50 Fusion", "Smartphones", "Motorola", 1260.0, 1499.0, 3.8),
        ("Smartphone Honor 200 Lite", "Smartphones", "Honor", 990.0, 1189.0, 2.8),
        ("Smartphone Galaxy A35 5G", "Smartphones", "Samsung", 1110.0, 1329.0, 4.1),
        ("Smartphone Pixel 8a 128GB", "Smartphones", "Google", 2150.0, 2549.0, 1.2),
        # Monitores
        ("Monitor UltraGear 27\" 144Hz IPS", "Monitores", "LG", 760.0, 1149.0, 4.4),
        ("Monitor Odyssey G5 27\" Curvo", "Monitores", "Samsung", 810.0, 1229.0, 3.9),
        ("Monitor Dell UltraSharp 24\" FHD", "Monitores", "Dell", 690.0, 1049.0, 3.5),
        ("Monitor ProArt 27\" 4K Diseño", "Monitores", "Asus", 1490.0, 2190.0, 1.5),
        ("Monitor Xiaomi A27i 27\" 100Hz", "Monitores", "Xiaomi", 430.0, 649.0, 5.2),
        ("Monitor LG Ergo 32\" 4K UHD", "Monitores", "LG", 1620.0, 2390.0, 1.1),
        ("Monitor HP M24f IPS 24\"", "Monitores", "HP", 410.0, 619.0, 3.1),
        ("Monitor Acer Nitro 24\" 165Hz", "Monitores", "Acer", 540.0, 819.0, 2.5),
        # Audio
        ("Audífonos WH-1000XM5 ANC", "Audio", "Sony", 820.0, 1399.0, 4.5),
        ("Audífonos AirPods Pro 2da Gen", "Audio", "Apple", 670.0, 1099.0, 5.6),
        ("Parlante JBL Flip 6 Bluetooth", "Audio", "JBL", 250.0, 449.0, 6.0),
        ("Audífonos Galaxy Buds2 Pro", "Audio", "Samsung", 360.0, 629.0, 4.0),
        ("Audífonos Tune 770NC Over-Ear", "Audio", "JBL", 220.0, 389.0, 4.8),
        ("Parlante SoundLink Flex", "Audio", "Bose", 390.0, 679.0, 2.2),
        ("Barra de Sonido S40T 2.1", "Audio", "Samsung", 480.0, 799.0, 1.6),
        ("Micrófono Yeti USB Podcast", "Audio", "Logitech", 340.0, 589.0, 1.4),
        ("Audífonos Redmi Buds 5 Pro", "Audio", "Xiaomi", 145.0, 259.0, 5.4),
        # Accesorios
        ("Mouse MX Master 3S Inalámbrico", "Accesorios", "Logitech", 210.0, 429.0, 5.8),
        ("Teclado Mecánico G Pro TKL", "Accesorios", "Logitech", 240.0, 479.0, 3.7),
        ("Cargador GaN 65W USB-C", "Accesorios", "Anker", 68.0, 149.0, 7.2),
        ("Hub USB-C 7 en 1 HDMI 4K", "Accesorios", "Ugreen", 75.0, 169.0, 6.5),
        ("SSD Externo T7 Shield 1TB", "Accesorios", "Samsung", 225.0, 419.0, 4.9),
        ("Mochila Antirrobo Laptop 15.6\"", "Accesorios", "Targus", 85.0, 189.0, 5.1),
        ("Mousepad Ergonómico XL", "Accesorios", "HyperX", 42.0, 99.0, 4.6),
        ("Webcam C920s Pro Full HD", "Accesorios", "Logitech", 165.0, 339.0, 2.3),
        ("Power Bank 20000mAh Carga Rápida", "Accesorios", "Anker", 92.0, 199.0, 5.9),
    ]

    filas = []
    for idx, (nombre, cat, marca, costo, precio, peso) in enumerate(catalogo, start=1):
        filas.append(
            {
                "id_producto": f"PROD-{idx:03d}",
                "nombre_producto": nombre,
                "categoria": cat,
                "marca": marca,
                "costo_unitario": round(costo, 2),
                "precio_lista": round(precio, 2),
                "_peso_demanda": peso,
            }
        )

    return pd.DataFrame(filas)


def generar_dim_tiendas() -> pd.DataFrame:
    tiendas = [
        ("TND-01", "Web E-commerce", "Digital", "Nacional"),
        ("TND-02", "App Móvil", "Digital", "Nacional"),
        ("TND-03", "Tienda Lima Centro", "Físico", "Lima"),
        ("TND-04", "Tienda Lima Sur", "Físico", "Lima"),
        ("TND-05", "Tienda Arequipa", "Físico", "Arequipa"),
        ("TND-06", "Tienda Trujillo", "Físico", "Trujillo"),
    ]
    return pd.DataFrame(
        tiendas, columns=["id_tienda", "nombre_tienda", "tipo_canal", "ciudad_sede"]
    )


def generar_dim_clientes(n_clientes: int = 4500) -> pd.DataFrame:
    ciudades = ["Lima", "Arequipa", "Trujillo", "Cusco", "Piura", "Chiclayo"]
    pesos_ciudad = [0.54, 0.14, 0.11, 0.08, 0.07, 0.06]

    segmentos = ["Consumidor", "Emprendedor", "Corporativo", "VIP"]
    pesos_seg = [0.62, 0.20, 0.12, 0.06]

    ids = [f"CLI-{i:05d}" for i in range(1, n_clientes + 1)]
    ciudad_limpia = RNG.choice(ciudades, size=n_clientes, p=pesos_ciudad)
    segmento = RNG.choice(segmentos, size=n_clientes, p=pesos_seg)

    # Registros concentrados entre 2022 y 2025 para tener historial de recompra
    inicio = np.datetime64("2022-01-01")
    dias_totales = int((np.datetime64("2025-12-31") - inicio).astype(int))
    u = RNG.beta(0.65, 2.1, size=n_clientes)
    fechas_reg = pd.to_datetime(inicio) + pd.to_timedelta(
        (u * dias_totales).astype(int), unit="D"
    )

    return pd.DataFrame(
        {
            "id_cliente": ids,
            "ciudad": ciudad_limpia,
            "segmento_cliente": segmento,
            "fecha_registro": fechas_reg.strftime("%Y-%m-%d"),
        }
    )


def inyectar_suciedad_clientes(df_clientes_limpio: pd.DataFrame) -> pd.DataFrame:
    # Generacion de nulos y errores tipograficos en ciudad para probar el ETL
    df = df_clientes_limpio.copy()
    n = len(df)

    idx_nulos = RNG.choice(df.index, size=int(n * 0.03), replace=False)
    df.loc[idx_nulos, "ciudad"] = np.nan

    disponibles = df.index.difference(idx_nulos)
    idx_sucios = RNG.choice(disponibles, size=int(n * 0.06), replace=False)

    variantes = {
        "Lima": ["lima ", "LIMA", "Lima  ", "lIma", "LIMA "],
        "Arequipa": ["Areqipa", "arequipa", "AREQUIPA ", "Arequipa  "],
        "Trujillo": ["Trujilo", "TRUJILLO", "trujillo "],
        "Cusco": ["Cuzco", "cusco ", "CUSCO"],
        "Piura": ["piura", "PIURA ", "Piura  "],
        "Chiclayo": ["Chiclayo ", "CHICLAYO", "chiclayo"],
    }

    for idx in idx_sucios:
        c = df.at[idx, "ciudad"]
        if pd.notna(c) and c in variantes:
            df.at[idx, "ciudad"] = RNG.choice(variantes[c])

    return df


def generar_fechas_estacionales(n_transacciones: int) -> pd.DatetimeIndex:
    # Simulacion de estacionalidad en campanas locales (mayo, julio, noviembre y diciembre)
    calendario = pd.date_range("2024-01-01", "2026-11-30", freq="D")

    mult_mes = {
        1: 0.85,
        2: 0.88,
        3: 1.02,
        4: 0.94,
        5: 1.42,  # Dia de la Madre
        6: 0.98,
        7: 1.54,  # Fiestas Patrias y Cyber
        8: 0.95,
        9: 0.96,
        10: 1.04,
        11: 1.68,  # Black Friday
        12: 1.92,  # Navidad
    }
    mult_anio = {2024: 1.00, 2025: 1.14, 2026: 1.26}

    pesos = np.array(
        [
            mult_mes[d.month]
            * mult_anio[d.year]
            * (1.18 if d.weekday() >= 4 else 0.95)
            for d in calendario
        ]
    )
    pesos = pesos / pesos.sum()

    elegidos = RNG.choice(len(calendario), size=n_transacciones, p=pesos)
    return calendario[elegidos]


def generar_fact_ventas(
    df_prod: pd.DataFrame,
    df_cli_limpio: pd.DataFrame,
    df_tiendas: pd.DataFrame,
    n_transacciones: int = 60000,
) -> pd.DataFrame:
    fechas = generar_fechas_estacionales(n_transacciones)

    # Participacion por canal/sede (App Movil con menor volumen relativo)
    tiendas_ids = df_tiendas["id_tienda"].values
    pesos_tienda = [0.32, 0.11, 0.22, 0.16, 0.10, 0.09]
    id_tienda = RNG.choice(tiendas_ids, size=n_transacciones, p=pesos_tienda)

    # Grupos de comportamiento para reflejar distintas frecuencias y recencias
    cli_ids = df_cli_limpio["id_cliente"].values
    cli_ciudades = df_cli_limpio["ciudad"].values
    cli_fechas_reg = pd.to_datetime(df_cli_limpio["fecha_registro"]).values

    n_cli = len(cli_ids)
    idx_campeones_app = np.arange(0, int(n_cli * 0.07))
    idx_leales = np.arange(int(n_cli * 0.07), int(n_cli * 0.40))
    idx_ocasionales = np.arange(int(n_cli * 0.40), int(n_cli * 0.75))
    idx_dormidos = np.arange(int(n_cli * 0.75), n_cli)

    cli_por_ciudad = {
        c: np.where(cli_ciudades == c)[0] for c in np.unique(cli_ciudades)
    }

    id_cliente_idx = np.empty(n_transacciones, dtype=int)
    anios = fechas.year.values

    for i in range(n_transacciones):
        t = id_tienda[i]
        anio = anios[i]

        if t == "TND-02":
            if RNG.random() < 0.86:
                id_cliente_idx[i] = RNG.choice(idx_campeones_app)
            else:
                id_cliente_idx[i] = RNG.choice(idx_leales)
        elif t in ("TND-03", "TND-04"):
            if RNG.random() < 0.88:
                id_cliente_idx[i] = RNG.choice(cli_por_ciudad["Lima"])
            else:
                id_cliente_idx[i] = RNG.choice(idx_ocasionales)
        elif t == "TND-05":
            if RNG.random() < 0.72:
                id_cliente_idx[i] = RNG.choice(cli_por_ciudad["Arequipa"])
            else:
                id_cliente_idx[i] = RNG.choice(idx_ocasionales)
        elif t == "TND-06":
            if RNG.random() < 0.72:
                id_cliente_idx[i] = RNG.choice(cli_por_ciudad["Trujillo"])
            else:
                id_cliente_idx[i] = RNG.choice(idx_ocasionales)
        else:
            if anio == 2024:
                r = RNG.random()
                if r < 0.42:
                    id_cliente_idx[i] = RNG.choice(idx_dormidos)
                elif r < 0.74:
                    id_cliente_idx[i] = RNG.choice(idx_leales)
                else:
                    id_cliente_idx[i] = RNG.choice(idx_ocasionales)
            elif anio == 2025:
                r = RNG.random()
                if r < 0.14:
                    id_cliente_idx[i] = RNG.choice(idx_dormidos)
                elif r < 0.62:
                    id_cliente_idx[i] = RNG.choice(idx_leales)
                else:
                    id_cliente_idx[i] = RNG.choice(idx_ocasionales)
            else:
                r = RNG.random()
                if r < 0.02:
                    id_cliente_idx[i] = RNG.choice(idx_dormidos)
                elif r < 0.58:
                    id_cliente_idx[i] = RNG.choice(idx_leales)
                elif r < 0.94:
                    id_cliente_idx[i] = RNG.choice(idx_ocasionales)
                else:
                    id_cliente_idx[i] = RNG.choice(idx_campeones_app)

    id_cliente = cli_ids[id_cliente_idx]
    ciudad_cliente = cli_ciudades[id_cliente_idx]
    fechas_dt = fechas

    # Demanda concentrada en los modelos de mayor rotacion (efecto Pareto)
    prod_ids = df_prod["id_producto"].values
    prod_cats = df_prod["categoria"].values
    prod_precios = df_prod["precio_lista"].values
    pesos_base = df_prod["_peso_demanda"].values.copy()
    pesos_generales = np.power(pesos_base, 2.2)
    pesos_generales = pesos_generales / pesos_generales.sum()

    # En App Movil predominan compras de equipos de mayor ticket
    pesos_app = pesos_generales.copy()
    for j, (cat, precio) in enumerate(zip(prod_cats, prod_precios)):
        if cat in ("Laptops", "Monitores") or (cat == "Smartphones" and precio >= 1600):
            pesos_app[j] *= 2.4
        elif cat == "Accesorios" and precio < 200:
            pesos_app[j] *= 0.35
    pesos_app = pesos_app / pesos_app.sum()

    prod_idx = np.empty(n_transacciones, dtype=int)
    mask_app = id_tienda == "TND-02"
    n_app = int(mask_app.sum())
    prod_idx[mask_app] = RNG.choice(len(prod_ids), size=n_app, p=pesos_app)
    prod_idx[~mask_app] = RNG.choice(
        len(prod_ids), size=n_transacciones - n_app, p=pesos_generales
    )

    id_producto = prod_ids[prod_idx]
    categoria = prod_cats[prod_idx]
    precio_lista = prod_precios[prod_idx]

    precio_unitario = np.round(
        precio_lista * RNG.uniform(0.985, 1.015, size=n_transacciones), 2
    )

    cantidad = np.ones(n_transacciones, dtype=int)
    for i in range(n_transacciones):
        cat = categoria[i]
        if id_tienda[i] == "TND-02":
            if cat in ("Accesorios", "Audio"):
                cantidad[i] = RNG.choice([1, 2, 3, 4], p=[0.35, 0.38, 0.19, 0.08])
            else:
                cantidad[i] = RNG.choice([1, 2, 3], p=[0.66, 0.27, 0.07])
        else:
            if cat in ("Accesorios", "Audio"):
                cantidad[i] = RNG.choice([1, 2, 3, 4], p=[0.62, 0.25, 0.09, 0.04])
            else:
                cantidad[i] = RNG.choice([1, 2, 3], p=[0.87, 0.11, 0.02])

    # Politica de descuentos (en campanas aumentan los descuentos agresivos en equipos)
    meses = fechas_dt.month.values
    es_campana = np.isin(meses, [5, 7, 11, 12])
    descuento_pct = np.zeros(n_transacciones, dtype=float)

    for i in range(n_transacciones):
        cat = categoria[i]
        camp = es_campana[i]
        en_app = id_tienda[i] == "TND-02"

        if cat in ("Laptops", "Smartphones"):
            if en_app:
                tramo = RNG.choice([0, 1, 2, 3], p=[0.42, 0.36, 0.17, 0.05])
            elif camp:
                tramo = RNG.choice([0, 1, 2, 3], p=[0.18, 0.24, 0.28, 0.30])
            else:
                tramo = RNG.choice([0, 1, 2, 3], p=[0.34, 0.30, 0.22, 0.14])
        else:
            if camp:
                tramo = RNG.choice([0, 1, 2, 3], p=[0.22, 0.34, 0.30, 0.14])
            else:
                tramo = RNG.choice([0, 1, 2, 3], p=[0.45, 0.32, 0.17, 0.06])

        if tramo == 0:
            descuento_pct[i] = 0.0
        elif tramo == 1:
            descuento_pct[i] = float(RNG.choice([5, 8, 10]))
        elif tramo == 2:
            descuento_pct[i] = float(RNG.choice([12, 15, 18, 20]))
        else:
            descuento_pct[i] = float(RNG.choice([22, 24, 25, 28, 30, 32]))

    # Tarifas de envio para canales digitales (tiendas fisicas = 0)
    costo_envio = np.zeros(n_transacciones, dtype=float)
    es_digital = np.isin(id_tienda, ["TND-01", "TND-02"])
    es_provincia = ciudad_cliente != "Lima"

    for i in range(n_transacciones):
        if es_digital[i]:
            if es_provincia[i]:
                costo_envio[i] = float(RNG.choice([25.0, 29.0, 35.0, 39.0]))
            else:
                if id_tienda[i] == "TND-02" and precio_unitario[i] >= 1500:
                    costo_envio[i] = 0.0
                else:
                    costo_envio[i] = float(RNG.choice([10.0, 12.0, 15.0, 18.0]))

    # Metodos de pago y estados de pedido (mayor rechazo en contra entrega a provincia)
    metodos = [
        "Tarjeta de Crédito",
        "Tarjeta de Débito",
        "Yape / Plin",
        "Transferencia Bancaria",
        "Pago Contra Entrega",
    ]
    metodo_pago = np.empty(n_transacciones, dtype=object)

    for i in range(n_transacciones):
        if id_tienda[i] == "TND-01":
            metodo_pago[i] = RNG.choice(metodos, p=[0.28, 0.20, 0.22, 0.08, 0.22])
        elif id_tienda[i] == "TND-02":
            metodo_pago[i] = RNG.choice(metodos, p=[0.40, 0.23, 0.30, 0.04, 0.03])
        else:
            metodo_pago[i] = RNG.choice(metodos[:4], p=[0.38, 0.30, 0.26, 0.06])

    estado_pedido = np.full(n_transacciones, "Completado", dtype=object)
    for i in range(n_transacciones):
        mp = metodo_pago[i]
        prov = es_provincia[i]
        dig = es_digital[i]

        if mp == "Pago Contra Entrega" and prov:
            p_cancel, p_dev = 0.29, 0.13
        elif mp == "Pago Contra Entrega" and not prov:
            p_cancel, p_dev = 0.14, 0.06
        elif dig and prov:
            p_cancel, p_dev = 0.068, 0.042
        elif dig and not prov:
            p_cancel, p_dev = 0.022, 0.015
        else:
            p_cancel, p_dev = 0.012, 0.013

        r = RNG.random()
        if r < p_cancel:
            estado_pedido[i] = "Cancelado"
        elif r < (p_cancel + p_dev):
            estado_pedido[i] = "Devuelto"

    df_fact = pd.DataFrame(
        {
            "id_venta": [f"VTA-{i:06d}" for i in range(1, n_transacciones + 1)],
            "fecha_venta": fechas_dt.strftime("%Y-%m-%d"),
            "id_producto": id_producto,
            "id_cliente": id_cliente,
            "id_tienda": id_tienda,
            "cantidad": cantidad,
            "precio_unitario": precio_unitario,
            "descuento_pct": descuento_pct,
            "costo_envio": costo_envio,
            "metodo_pago": metodo_pago,
            "estado_pedido": estado_pedido,
        }
    )

    # Generacion de inconsistencias de captura para probar el ETL
    n = len(df_fact)

    idx_mp_nulo = RNG.choice(df_fact.index, size=int(n * 0.03), replace=False)
    df_fact.loc[idx_mp_nulo, "metodo_pago"] = np.nan

    idx_fecha_mala = RNG.choice(df_fact.index, size=int(n * 0.01), replace=False)
    fechas_reformat = pd.to_datetime(df_fact.loc[idx_fecha_mala, "fecha_venta"]).dt.strftime(
        "%d/%m/%Y"
    )
    df_fact.loc[idx_fecha_mala, "fecha_venta"] = fechas_reformat

    n_corruptos = int(n * 0.005)
    idx_corruptos = RNG.choice(df_fact.index, size=n_corruptos, replace=False)
    mitad = n_corruptos // 2
    idx_cant_mala = idx_corruptos[:mitad]
    idx_desc_malo = idx_corruptos[mitad:]

    df_fact.loc[idx_cant_mala, "cantidad"] = RNG.choice([-2, -1, 0], size=len(idx_cant_mala))
    df_fact.loc[idx_desc_malo, "descuento_pct"] = RNG.choice(
        [95.0, 105.0, 120.0, -10.0], size=len(idx_desc_malo)
    )

    # Duplicados exactos simulando doble carga de pedidos
    n_dup = int(n * 0.025)
    duplicados = df_fact.sample(n=n_dup, random_state=SEED)
    df_fact_sucio = pd.concat([df_fact, duplicados], ignore_index=True)
    df_fact_sucio = df_fact_sucio.sample(frac=1.0, random_state=SEED).reset_index(drop=True)

    return df_fact_sucio


def main() -> None:
    print("Generando archivos crudos en data/raw ...")

    df_productos = generar_dim_productos()
    df_tiendas = generar_dim_tiendas()
    df_clientes_limpio = generar_dim_clientes(n_clientes=4500)
    df_clientes_sucio = inyectar_suciedad_clientes(df_clientes_limpio)
    df_ventas_crudas = generar_fact_ventas(
        df_prod=df_productos,
        df_cli_limpio=df_clientes_limpio,
        df_tiendas=df_tiendas,
        n_transacciones=60000,
    )

    df_productos.drop(columns=["_peso_demanda"]).to_csv(
        RAW_DIR / "dim_productos.csv", index=False, encoding="utf-8-sig"
    )
    df_tiendas.to_csv(RAW_DIR / "dim_tiendas.csv", index=False, encoding="utf-8-sig")
    df_clientes_sucio.to_csv(
        RAW_DIR / "dim_clientes.csv", index=False, encoding="utf-8-sig"
    )
    df_ventas_crudas.to_csv(
        RAW_DIR / "fact_ventas_crudas.csv", index=False, encoding="utf-8-sig"
    )

    tasa_no_comp = (
        df_ventas_crudas["estado_pedido"].isin(["Cancelado", "Devuelto"]).mean() * 100
    )

    print(f"dim_productos.csv      : {len(df_productos):,} filas")
    print(f"dim_tiendas.csv        : {len(df_tiendas):,} filas")
    print(f"dim_clientes.csv       : {len(df_clientes_sucio):,} filas")
    print(f"fact_ventas_crudas.csv : {len(df_ventas_crudas):,} filas")
    print(f"Tasa cancelado/devuelto: {tasa_no_comp:.2f}%")


if __name__ == "__main__":
    main()
