# Análisis de ventas y rentabilidad: AndesTech Perú

Proyecto personal de análisis de datos sobre las ventas de una tienda ficticia de tecnología en Perú (AndesTech Perú) entre enero de 2024 y noviembre de 2026, expresado en soles peruanos (S/). Los datos son simulados para practicar un flujo completo de trabajo: limpieza de datos con Python, modelado relacional en SQLite, consultas SQL de negocio, exportación a Excel y visualización en Streamlit.

El caso busca responder preguntas frecuentes en un área comercial: dónde se pierde margen al aplicar descuentos, cómo rinde cada canal de venta, qué pasa con los pedidos cancelados o devueltos en provincias y qué grupos de clientes sostienen las compras.

## Estructura del proyecto

```text
proyecto-analisis-ventas-peru/
├── .streamlit/config.toml
├── data/
│   ├── raw/                             # CSV crudos con errores de formato y duplicados
│   └── processed/                       # CSV limpios y base SQLite andestech_peru.db
├── sql/
│   └── consultas_negocio.sql            # 10 consultas SQL sobre el modelo estrella
├── src/
│   ├── generar_datos.py                 # Generación reproducible de los 4 archivos crudos
│   ├── etl_limpieza.py                  # Limpieza, cálculo de métricas y carga a SQLite
│   ├── ejecutar_sql.py                  # Ejecución de consultas y exportación a Excel
│   └── dashboard.py                     # Panel interactivo en Streamlit y Plotly
├── reports/
│   ├── auditoria_calidad.json           # Resumen numérico de limpieza ETL
│   ├── resultados_sql.txt               # Salida de las 10 consultas SQL
│   └── reporte_gerencial_andestech.xlsx # Reporte en Excel con 11 pestañas
└── requirements.txt
```

## Modelo de datos

Las tablas limpias se cargan en `data/processed/andestech_peru.db` siguiendo un esquema estrella con llaves primarias, llaves foráneas e índices en las columnas más consultadas. Los mismos CSV procesados quedan listos en `data/processed/` si se desean conectar a Power BI.

```mermaid
erDiagram
    dim_productos ||--o{ fact_ventas : "id_producto"
    dim_clientes  ||--o{ fact_ventas : "id_cliente"
    dim_tiendas   ||--o{ fact_ventas : "id_tienda"

    fact_ventas {
        TEXT id_venta PK
        TEXT fecha_venta
        TEXT id_producto FK
        TEXT id_cliente FK
        TEXT id_tienda FK
        INTEGER cantidad
        REAL precio_unitario
        REAL descuento_pct
        REAL costo_envio
        TEXT metodo_pago
        TEXT estado_pedido
        REAL venta_bruta
        REAL monto_descuento
        REAL venta_neta
        REAL costo_total
        REAL margen_bruto
        REAL margen_pct
    }

    dim_productos {
        TEXT id_producto PK
        TEXT nombre_producto
        TEXT categoria
        TEXT marca
        REAL costo_unitario
        REAL precio_lista
    }

    dim_clientes {
        TEXT id_cliente PK
        TEXT ciudad
        TEXT segmento_cliente
        TEXT fecha_registro
    }

    dim_tiendas {
        TEXT id_tienda PK
        TEXT nombre_tienda
        TEXT tipo_canal
        TEXT ciudad_sede
    }
```

## Herramientas utilizadas

El procesamiento y la generación de datos se hicieron con Python 3.12, Pandas y NumPy. El almacenamiento y las 10 consultas analíticas (con CTEs, `JOIN` y funciones de ventana como `LAG`, `RANK` y `NTILE`) corren sobre SQLite 3. El reporte en Excel se arma con OpenPyXL y el panel interactivo con Streamlit y Plotly, ejecutando consultas SQL parametrizadas directamente sobre la base de datos.

## Limpieza de datos y control de calidad

El archivo `fact_ventas_crudas.csv` parte con 61,500 filas y errores típicos de captura. Al correr `src/etl_limpieza.py` se registra el detalle en `reports/auditoria_calidad.json`:

| Concepto | Cantidad | Tratamiento aplicado |
| :--- | :---: | :--- |
| Registros iniciales en ventas | 61,500 | Lectura desde `data/raw/` |
| Duplicados por `id_venta` | 1,500 | Eliminados conservando el primer registro |
| Fechas en formato `DD/MM/YYYY` | 600 | Convertidas a `YYYY-MM-DD` |
| Nombres de ciudad mal escritos | 270 | Normalizados (espacios, mayúsculas y errores como `Areqipa`, `Trujilo`, `Cuzco`) |
| Nulos en método de pago y ciudad | 1,791 / 135 | Reemplazados por `No Especificado` para no perder ventas reales ni alterar regiones |
| Registros con cantidad <= 0 o descuento > 90% | 300 | Descartados (150 por cantidad y 150 por descuento fuera de rango) |
| Registros finales en SQLite | 59,700 | Retención de 97.07% e integridad de llaves verificada |

## Hallazgos principales

Los números que siguen salen directamente de `reports/resultados_sql.txt`.

### Evolución de ventas y campañas

Entre enero de 2024 y noviembre de 2026 se completaron 56,082 pedidos por S/ 101,600,704.63 en ventas netas, con un margen bruto total de S/ 11,535,417.63 (11.35%) y un ticket promedio de S/ 1,811.65. En 2024 se facturaron S/ 31,480,277.04 y en 2025 se subió a S/ 36,002,479.41 (+14.37% anual). En 2026 hay 11 meses registrados (S/ 34,117,948.18), pero el promedio mensual llega a S/ 3,101,631.65 frente a S/ 3,000,206.62 en 2025 (+3.38% por mes sin contar diciembre).

Las ventas suben con fuerza en las campañas locales: mayo por Día de la Madre (+55.46% a +61.72% mes contra mes), julio por Fiestas Patrias y Cyber (+53.91% a +69.08%), noviembre por Black Friday (+46.49% a +48.75%) y diciembre por Navidad (S/ 4,286,171.83 en 2024 y S/ 4,937,309.11 en 2025). Sin embargo, en esos meses el margen cae desde ~13% hasta niveles entre 8.65% y 9.85% por el peso de los descuentos altos.

### Pérdidas por descuentos en laptops y smartphones

Laptops y Smartphones tienen márgenes de lista de 15.75% y 15.46%, por lo que cualquier descuento superior al 20% termina vendiendo por debajo del costo. En ese tramo se acumularon 5,172 pedidos completados con pérdida: 1,744 en Laptops (margen de -15.22% y pérdida de S/ 867,165.93) y 3,428 en Smartphones (margen de -15.42% y pérdida de S/ 1,007,179.70), sumando S/ 1,874,345.63 en pérdidas directas. Si se agregan los 3,507 pedidos en pérdida dentro del tramo de 11% a 20% (S/ 357,168.09), la pérdida total por descuentos mal calibrados asciende a S/ 2,231,543.44.

Los cinco modelos con mayor pérdida acumulada por descuentos fueron Smartphone iPhone 15 128GB (-S/ 324,312.59 en 871 pedidos), Smartphone Galaxy S24 256GB (-S/ 323,713.32 en 1,039 pedidos), Laptop IdeaPad Slim 5 Ryzen 7 (-S/ 240,939.40 en 750 pedidos), Laptop MacBook Air M3 13" (-S/ 239,657.16 en 471 pedidos) y Smartphone Galaxy A55 5G (-S/ 158,163.88 en 1,110 pedidos).

### Desempeño por canal

La App Móvil concentra solo el 10.87% de los pedidos completados (6,096), pero tiene el ticket promedio más alto con S/ 2,961.83 frente a S/ 1,669.99 en Web E-commerce y entre S/ 1,652.31 y S/ 1,690.10 en tiendas físicas. También lidera la frecuencia con 6.34 pedidos por cliente (versus 3.96 en Web y 3.33 a 4.40 en tiendas) y el margen bruto con 12.65%, aportando S/ 2,284,108.47 de utilidad.

### Cancelaciones y devoluciones

El 6.06% de los pedidos limpios (3,618 de 59,700) terminaron cancelados o devueltos, lo que representa S/ 6,517,649.47 que no se concretaron. El problema se concentra en Pago Contra Entrega fuera de Lima, donde la tasa sube a 41.76% (780 pedidos fallidos de 1,868 y S/ 1,364,508.80 perdidos; en Web E-commerce a provincia llega a 42.20%). Por ciudad, Cusco (14.63%), Piura (13.96%) y Chiclayo (13.10%) más que triplican la tasa de Lima (3.96%).

### Concentración de utilidad y clientes (Pareto y RFM)

En el análisis de Pareto, 21 de los 45 productos (46.67% del catálogo) explican el 79.41% de la utilidad bruta (S/ 9,159,879.64), y los 10 primeros productos concentran el 49.77% (S/ 5,740,818.28). Los dos productos con mayor utilidad total son Audífonos AirPods Pro 2da Gen (S/ 933,376.86, margen 33.05%) y Audífonos WH-1000XM5 ANC (S/ 804,058.25, margen 35.82%).

En la segmentación RFM sobre 4,484 clientes con compras completadas:

| Segmento RFM | Clientes | % Base | Recencia prom. (días) | Frecuencia prom. | Ventas totales | % Ingresos |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Campeones | 845 | 18.84% | 12.1 | 19.46 | S/ 33,938,759.61 | 33.40% |
| Leales | 1,113 | 24.82% | 30.0 | 14.83 | S/ 28,119,842.17 | 27.68% |
| En Riesgo | 749 | 16.70% | 104.8 | 13.28 | S/ 17,491,480.12 | 17.22% |
| Perdidos | 1,344 | 29.97% | 253.5 | 7.17 | S/ 16,218,771.60 | 15.96% |
| Potenciales | 433 | 9.66% | 12.6 | 8.19 | S/ 5,831,851.13 | 5.74% |

## Acciones sugeridas

Con base en los números anteriores, las medidas más directas serían poner un tope de descuento de 15% en Laptops y Smartphones (usando combos con Accesorios o Audio en fechas de campaña), incentivar el paso de clientes recurrentes de la web hacia la App Móvil con envío gratis por monto mínimo, exigir un adelanto por Yape o Plin antes de despachar pedidos contra entrega a provincias y lanzar una campaña de reactivación para los 749 clientes del segmento En Riesgo antes de que superen los cinco meses sin comprar.

## Cómo ejecutar el proyecto

```bash
# 1. Instalar dependencias
pip install -r requirements.txt

# 2. Generar datos crudos, ejecutar el ETL y correr las 10 consultas SQL
python src/generar_datos.py
python src/etl_limpieza.py
python src/ejecutar_sql.py

# 3. Abrir el dashboard en el navegador
streamlit run src/dashboard.py
```
