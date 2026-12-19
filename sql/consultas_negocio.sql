-- Consultas SQL de analisis comercial sobre data/processed/andestech_peru.db
-- Motor: SQLite 3 | Moneda: Soles peruanos (S/)
-- Cada bloque inicia con "-- CONSULTA XX: ..." para ser leido por src/ejecutar_sql.py

-- CONSULTA 01: Evolucion mensual y crecimiento MoM
WITH ventas_mensuales AS (
    SELECT
        strftime('%Y-%m', fecha_venta) AS anio_mes,
        CAST(strftime('%Y', fecha_venta) AS INTEGER) AS anio,
        CAST(strftime('%m', fecha_venta) AS INTEGER) AS mes,
        COUNT(id_venta) AS pedidos_completados,
        ROUND(SUM(venta_neta), 2) AS ventas_netas_soles,
        ROUND(SUM(margen_bruto), 2) AS margen_bruto_soles,
        ROUND(SUM(margen_bruto) * 100.0 / NULLIF(SUM(venta_neta), 0), 2) AS margen_pct
    FROM fact_ventas
    WHERE estado_pedido = 'Completado'
    GROUP BY strftime('%Y-%m', fecha_venta)
)
SELECT
    anio_mes,
    pedidos_completados,
    ventas_netas_soles,
    margen_bruto_soles,
    margen_pct,
    ROUND(
        (ventas_netas_soles - LAG(ventas_netas_soles) OVER (ORDER BY anio_mes)) * 100.0
        / NULLIF(LAG(ventas_netas_soles) OVER (ORDER BY anio_mes), 0),
        2
    ) AS crecimiento_mom_pct,
    CASE mes
        WHEN 5  THEN 'Campaña Día de la Madre'
        WHEN 7  THEN 'Fiestas Patrias / Cyber'
        WHEN 11 THEN 'Black Friday / Cyber'
        WHEN 12 THEN 'Campaña Navideña'
        ELSE 'Mes Regular'
    END AS hito_estacional
FROM ventas_mensuales
ORDER BY anio_mes;

-- CONSULTA 02: Rentabilidad por categoria y canal
WITH resumen_canal_cat AS (
    SELECT
        t.nombre_tienda AS canal_venta,
        t.tipo_canal,
        p.categoria,
        COUNT(v.id_venta) AS pedidos_completados,
        COUNT(DISTINCT v.id_cliente) AS clientes_unicos,
        ROUND(COUNT(v.id_venta) * 1.0 / NULLIF(COUNT(DISTINCT v.id_cliente), 0), 2) AS pedidos_por_cliente,
        ROUND(SUM(v.venta_neta), 2) AS ventas_netas_soles,
        ROUND(AVG(v.venta_neta), 2) AS ticket_promedio_soles,
        ROUND(SUM(v.margen_bruto), 2) AS margen_bruto_soles,
        ROUND(SUM(v.margen_bruto) * 100.0 / NULLIF(SUM(v.venta_neta), 0), 2) AS margen_pct,
        ROUND(AVG(v.descuento_pct), 2) AS descuento_promedio_pct
    FROM fact_ventas v
    INNER JOIN dim_tiendas t   ON v.id_tienda = t.id_tienda
    INNER JOIN dim_productos p ON v.id_producto = p.id_producto
    WHERE v.estado_pedido = 'Completado'
    GROUP BY t.nombre_tienda, t.tipo_canal, p.categoria
)
SELECT
    canal_venta,
    tipo_canal,
    categoria,
    pedidos_completados,
    clientes_unicos,
    pedidos_por_cliente,
    ventas_netas_soles,
    ticket_promedio_soles,
    margen_bruto_soles,
    margen_pct,
    descuento_promedio_pct,
    RANK() OVER (PARTITION BY tipo_canal ORDER BY margen_bruto_soles DESC) AS rank_utilidad_en_tipo
FROM resumen_canal_cat
ORDER BY ventas_netas_soles DESC;

-- CONSULTA 03: Impacto de tramos de descuento sobre el margen
WITH pedidos_tramo AS (
    SELECT
        p.categoria,
        CASE
            WHEN v.descuento_pct = 0  THEN '1) 0% (Sin descuento)'
            WHEN v.descuento_pct <= 10 THEN '2) 1% - 10%'
            WHEN v.descuento_pct <= 20 THEN '3) 11% - 20%'
            ELSE '4) > 20% (Crítico)'
        END AS tramo_descuento,
        v.venta_neta,
        v.monto_descuento,
        v.margen_bruto,
        CASE WHEN v.margen_bruto < 0 THEN 1 ELSE 0 END AS es_perdida,
        CASE WHEN v.margen_bruto < 0 THEN v.margen_bruto ELSE 0 END AS monto_perdida
    FROM fact_ventas v
    INNER JOIN dim_productos p ON v.id_producto = p.id_producto
    WHERE v.estado_pedido = 'Completado'
)
SELECT
    categoria,
    tramo_descuento,
    COUNT(*) AS pedidos,
    ROUND(SUM(venta_neta), 2) AS ventas_netas_soles,
    ROUND(SUM(monto_descuento), 2) AS descuento_otorgado_soles,
    ROUND(SUM(margen_bruto), 2) AS margen_bruto_soles,
    ROUND(SUM(margen_bruto) * 100.0 / NULLIF(SUM(venta_neta), 0), 2) AS margen_pct,
    SUM(es_perdida) AS pedidos_con_perdida,
    ROUND(SUM(monto_perdida), 2) AS perdida_directa_soles
FROM pedidos_tramo
GROUP BY categoria, tramo_descuento
ORDER BY categoria, tramo_descuento;

-- CONSULTA 04: Analisis de Pareto 80-20 de utilidad por producto
WITH utilidad_producto AS (
    SELECT
        p.id_producto,
        p.nombre_producto,
        p.categoria,
        p.marca,
        COUNT(v.id_venta) AS pedidos,
        ROUND(SUM(v.venta_neta), 2) AS ventas_netas_soles,
        ROUND(SUM(v.margen_bruto), 2) AS utilidad_bruta_soles
    FROM fact_ventas v
    INNER JOIN dim_productos p ON v.id_producto = p.id_producto
    WHERE v.estado_pedido = 'Completado'
    GROUP BY p.id_producto, p.nombre_producto, p.categoria, p.marca
),
pareto AS (
    SELECT
        RANK() OVER (ORDER BY utilidad_bruta_soles DESC) AS ranking,
        id_producto,
        nombre_producto,
        categoria,
        marca,
        pedidos,
        ventas_netas_soles,
        utilidad_bruta_soles,
        ROUND(
            SUM(utilidad_bruta_soles) OVER (
                ORDER BY utilidad_bruta_soles DESC
                ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
            ),
            2
        ) AS utilidad_acumulada_soles,
        ROUND(
            SUM(utilidad_bruta_soles) OVER (
                ORDER BY utilidad_bruta_soles DESC
                ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
            ) * 100.0 / NULLIF(SUM(utilidad_bruta_soles) OVER (), 0),
            2
        ) AS pct_utilidad_acumulada,
        ROUND(
            RANK() OVER (ORDER BY utilidad_bruta_soles DESC) * 100.0
            / COUNT(*) OVER (),
            2
        ) AS pct_catalogo_acumulado
    FROM utilidad_producto
)
SELECT
    ranking,
    id_producto,
    nombre_producto,
    categoria,
    ventas_netas_soles,
    utilidad_bruta_soles,
    utilidad_acumulada_soles,
    pct_utilidad_acumulada,
    pct_catalogo_acumulado,
    CASE
        WHEN pct_utilidad_acumulada <= 80.5 THEN 'Grupo A (Top 80% Utilidad)'
        WHEN pct_utilidad_acumulada <= 95.0 THEN 'Grupo B (Siguiente 15%)'
        ELSE 'Grupo C (Cola 5%)'
    END AS clasificacion_abc
FROM pareto
ORDER BY ranking;

-- CONSULTA 05: Top 10 productos mas rentables y Top 5 con mayor perdida por descuentos
WITH resumen_sku AS (
    SELECT
        p.id_producto,
        p.nombre_producto,
        p.categoria,
        p.marca,
        COUNT(v.id_venta) AS pedidos_totales,
        ROUND(SUM(v.venta_neta), 2) AS ventas_netas_soles,
        ROUND(SUM(v.margen_bruto), 2) AS utilidad_total_soles,
        ROUND(SUM(v.margen_bruto) * 100.0 / NULLIF(SUM(v.venta_neta), 0), 2) AS margen_pct,
        SUM(CASE WHEN v.margen_bruto < 0 THEN 1 ELSE 0 END) AS pedidos_en_perdida,
        ROUND(SUM(CASE WHEN v.margen_bruto < 0 THEN v.margen_bruto ELSE 0 END), 2) AS perdida_por_descuentos_soles
    FROM fact_ventas v
    INNER JOIN dim_productos p ON v.id_producto = p.id_producto
    WHERE v.estado_pedido = 'Completado'
    GROUP BY p.id_producto, p.nombre_producto, p.categoria, p.marca
),
top_rentables AS (
    SELECT
        'Top 10 Más Rentables' AS grupo_ranking,
        RANK() OVER (ORDER BY utilidad_total_soles DESC) AS posicion,
        id_producto,
        nombre_producto,
        categoria,
        pedidos_totales,
        ventas_netas_soles,
        utilidad_total_soles,
        margen_pct,
        pedidos_en_perdida,
        perdida_por_descuentos_soles
    FROM resumen_sku
),
top_perdidas AS (
    SELECT
        'Top 5 Mayor Pérdida por Descuentos' AS grupo_ranking,
        RANK() OVER (ORDER BY perdida_por_descuentos_soles ASC) AS posicion,
        id_producto,
        nombre_producto,
        categoria,
        pedidos_totales,
        ventas_netas_soles,
        utilidad_total_soles,
        margen_pct,
        pedidos_en_perdida,
        perdida_por_descuentos_soles
    FROM resumen_sku
    WHERE perdida_por_descuentos_soles < 0
)
SELECT * FROM top_rentables WHERE posicion <= 10
UNION ALL
SELECT * FROM top_perdidas WHERE posicion <= 5
ORDER BY grupo_ranking DESC, posicion ASC;

-- CONSULTA 06: Desempeno por ciudad y tasa de cancelacion o devolucion
SELECT
    c.ciudad,
    CASE
        WHEN c.ciudad = 'Lima' THEN 'Lima Metropolitana'
        WHEN c.ciudad = 'No Especificado' THEN 'Sin Dato'
        ELSE 'Provincia'
    END AS region_logistica,
    COUNT(v.id_venta) AS pedidos_totales,
    SUM(CASE WHEN v.estado_pedido = 'Completado' THEN 1 ELSE 0 END) AS pedidos_completados,
    SUM(CASE WHEN v.estado_pedido IN ('Cancelado', 'Devuelto') THEN 1 ELSE 0 END) AS pedidos_fallidos,
    ROUND(
        SUM(CASE WHEN v.estado_pedido IN ('Cancelado', 'Devuelto') THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(v.id_venta), 0),
        2
    ) AS tasa_cancel_dev_pct,
    ROUND(
        SUM(CASE WHEN v.estado_pedido = 'Completado' THEN v.venta_neta ELSE 0 END),
        2
    ) AS ventas_netas_soles,
    ROUND(
        AVG(CASE WHEN v.estado_pedido = 'Completado' THEN v.venta_neta END),
        2
    ) AS ticket_promedio_soles,
    ROUND(
        SUM(CASE WHEN v.estado_pedido = 'Completado' THEN v.margen_bruto ELSE 0 END) * 100.0
        / NULLIF(SUM(CASE WHEN v.estado_pedido = 'Completado' THEN v.venta_neta ELSE 0 END), 0),
        2
    ) AS margen_pct
FROM fact_ventas v
INNER JOIN dim_clientes c ON v.id_cliente = c.id_cliente
GROUP BY c.ciudad
ORDER BY ventas_netas_soles DESC;

-- CONSULTA 07: Segmentacion RFM de clientes
WITH fecha_corte AS (
    SELECT MAX(fecha_venta) AS max_fecha FROM fact_ventas
),
rfm_base AS (
    SELECT
        v.id_cliente,
        CAST(julianday((SELECT max_fecha FROM fecha_corte)) - julianday(MAX(v.fecha_venta)) AS INTEGER) AS recencia_dias,
        COUNT(v.id_venta) AS frecuencia,
        ROUND(SUM(v.venta_neta), 2) AS valor_monetario
    FROM fact_ventas v
    WHERE v.estado_pedido = 'Completado'
    GROUP BY v.id_cliente
),
rfm_scores AS (
    SELECT
        id_cliente,
        recencia_dias,
        frecuencia,
        valor_monetario,
        NTILE(5) OVER (ORDER BY recencia_dias DESC) AS r_score,
        NTILE(5) OVER (ORDER BY frecuencia ASC)     AS f_score,
        NTILE(5) OVER (ORDER BY valor_monetario ASC) AS m_score
    FROM rfm_base
),
rfm_segmentado AS (
    SELECT
        id_cliente,
        recencia_dias,
        frecuencia,
        valor_monetario,
        r_score,
        f_score,
        m_score,
        CASE
            WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4 THEN 'Campeones'
            WHEN r_score >= 3 AND f_score >= 3                  THEN 'Leales'
            WHEN r_score >= 4 AND f_score <= 2                  THEN 'Potenciales'
            WHEN r_score = 2  AND f_score >= 2                  THEN 'En Riesgo'
            ELSE 'Perdidos'
        END AS segmento_rfm
    FROM rfm_scores
)
SELECT
    segmento_rfm,
    COUNT(id_cliente) AS cantidad_clientes,
    ROUND(COUNT(id_cliente) * 100.0 / SUM(COUNT(id_cliente)) OVER (), 2) AS pct_clientes,
    ROUND(AVG(recencia_dias), 1) AS recencia_prom_dias,
    ROUND(AVG(frecuencia), 2) AS frecuencia_prom,
    ROUND(AVG(valor_monetario), 2) AS valor_monetario_prom_soles,
    ROUND(SUM(valor_monetario), 2) AS ventas_totales_segmento_soles,
    ROUND(SUM(valor_monetario) * 100.0 / SUM(SUM(valor_monetario)) OVER (), 2) AS pct_ingresos
FROM rfm_segmentado
GROUP BY segmento_rfm
ORDER BY ventas_totales_segmento_soles DESC;

-- CONSULTA 08: Tasa de recompra y retencion de clientes por anio
WITH cliente_anio AS (
    SELECT
        CAST(strftime('%Y', fecha_venta) AS INTEGER) AS anio,
        id_cliente,
        COUNT(id_venta) AS pedidos_anio
    FROM fact_ventas
    WHERE estado_pedido = 'Completado'
    GROUP BY CAST(strftime('%Y', fecha_venta) AS INTEGER), id_cliente
),
retencion AS (
    SELECT
        act.anio,
        COUNT(DISTINCT act.id_cliente) AS clientes_activos,
        SUM(CASE WHEN act.pedidos_anio >= 2 THEN 1 ELSE 0 END) AS clientes_recompra_mismo_anio,
        COUNT(DISTINCT prev.id_cliente) AS clientes_retenidos_anio_anterior
    FROM cliente_anio act
    LEFT JOIN cliente_anio prev
        ON act.id_cliente = prev.id_cliente
       AND act.anio = prev.anio + 1
    GROUP BY act.anio
)
SELECT
    anio,
    clientes_activos,
    clientes_recompra_mismo_anio,
    ROUND(clientes_recompra_mismo_anio * 100.0 / NULLIF(clientes_activos, 0), 2) AS tasa_recompra_anual_pct,
    clientes_retenidos_anio_anterior,
    ROUND(
        clientes_retenidos_anio_anterior * 100.0
        / NULLIF(LAG(clientes_activos) OVER (ORDER BY anio), 0),
        2
    ) AS tasa_retencion_yoy_pct
FROM retencion
ORDER BY anio;

-- CONSULTA 09: Pedidos cancelados y devueltos por canal y metodo de pago
SELECT
    t.nombre_tienda AS canal_venta,
    v.metodo_pago,
    CASE
        WHEN c.ciudad = 'Lima' THEN 'Lima'
        WHEN c.ciudad = 'No Especificado' THEN 'No Especificado'
        ELSE 'Provincia'
    END AS zona_entrega,
    COUNT(v.id_venta) AS pedidos_totales,
    SUM(CASE WHEN v.estado_pedido = 'Cancelado' THEN 1 ELSE 0 END) AS cancelados,
    SUM(CASE WHEN v.estado_pedido = 'Devuelto'  THEN 1 ELSE 0 END) AS devueltos,
    ROUND(
        SUM(CASE WHEN v.estado_pedido IN ('Cancelado', 'Devuelto') THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(v.id_venta), 0),
        2
    ) AS tasa_falla_pct,
    ROUND(
        SUM(CASE WHEN v.estado_pedido IN ('Cancelado', 'Devuelto') THEN v.venta_neta ELSE 0 END),
        2
    ) AS dinero_perdido_soles
FROM fact_ventas v
INNER JOIN dim_tiendas t  ON v.id_tienda = t.id_tienda
INNER JOIN dim_clientes c ON v.id_cliente = c.id_cliente
GROUP BY t.nombre_tienda, v.metodo_pago, zona_entrega
HAVING SUM(CASE WHEN v.estado_pedido IN ('Cancelado', 'Devuelto') THEN 1 ELSE 0 END) > 0
ORDER BY dinero_perdido_soles DESC
LIMIT 20;

-- CONSULTA 10: Resumen anual comparativo (2024 vs 2025 vs 2026)
-- 2026 contiene 11 meses (enero a noviembre)
WITH anual AS (
    SELECT
        CAST(strftime('%Y', fecha_venta) AS INTEGER) AS anio,
        COUNT(DISTINCT strftime('%Y-%m', fecha_venta)) AS meses_con_datos,
        COUNT(id_venta) AS pedidos_totales,
        SUM(CASE WHEN estado_pedido = 'Completado' THEN 1 ELSE 0 END) AS pedidos_completados,
        COUNT(DISTINCT CASE WHEN estado_pedido = 'Completado' THEN id_cliente END) AS clientes_unicos,
        ROUND(SUM(CASE WHEN estado_pedido = 'Completado' THEN venta_neta ELSE 0 END), 2) AS ventas_netas_soles,
        ROUND(SUM(CASE WHEN estado_pedido = 'Completado' THEN margen_bruto ELSE 0 END), 2) AS margen_bruto_soles,
        ROUND(
            SUM(CASE WHEN estado_pedido = 'Completado' THEN margen_bruto ELSE 0 END) * 100.0
            / NULLIF(SUM(CASE WHEN estado_pedido = 'Completado' THEN venta_neta ELSE 0 END), 0),
            2
        ) AS margen_pct,
        ROUND(AVG(CASE WHEN estado_pedido = 'Completado' THEN venta_neta END), 2) AS ticket_promedio_soles,
        ROUND(
            SUM(CASE WHEN estado_pedido IN ('Cancelado', 'Devuelto') THEN 1 ELSE 0 END) * 100.0
            / NULLIF(COUNT(id_venta), 0),
            2
        ) AS tasa_cancel_dev_pct,
        ROUND(
            SUM(CASE WHEN estado_pedido IN ('Cancelado', 'Devuelto') THEN venta_neta ELSE 0 END),
            2
        ) AS ventas_perdidas_cancel_dev_soles
    FROM fact_ventas
    GROUP BY CAST(strftime('%Y', fecha_venta) AS INTEGER)
)
SELECT
    anio,
    meses_con_datos,
    pedidos_totales,
    pedidos_completados,
    clientes_unicos,
    ventas_netas_soles,
    ROUND(
        (ventas_netas_soles - LAG(ventas_netas_soles) OVER (ORDER BY anio)) * 100.0
        / NULLIF(LAG(ventas_netas_soles) OVER (ORDER BY anio), 0),
        2
    ) AS crecimiento_ventas_yoy_pct,
    ROUND(ventas_netas_soles / NULLIF(meses_con_datos, 0), 2) AS venta_promedio_mensual_soles,
    margen_bruto_soles,
    margen_pct,
    ticket_promedio_soles,
    tasa_cancel_dev_pct,
    ventas_perdidas_cancel_dev_soles
FROM anual
ORDER BY anio;
