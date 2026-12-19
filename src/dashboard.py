# Dashboard de ventas, rentabilidad y clientes para AndesTech Peru.
# Lee directamente desde data/processed/andestech_peru.db con consultas SQL.

import json
from pathlib import Path
import sqlite3
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "processed" / "andestech_peru.db"
AUDIT_PATH = BASE_DIR / "reports" / "auditoria_calidad.json"

st.set_page_config(
    page_title="AndesTech Perú | Análisis comercial",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Paleta corporativa sobria
NAVY = "#0F2942"
SLATE_BLUE = "#1E3A8A"
ACCENT_BLUE = "#2563EB"
SKY = "#0EA5E9"
TEAL = "#0D9488"
LIGHT_BG = "#FFFFFF"
SUCCESS = "#059669"
WARNING = "#D97706"
DANGER = "#DC2626"

MESES_ES = {
    1: "Ene",
    2: "Feb",
    3: "Mar",
    4: "Abr",
    5: "May",
    6: "Jun",
    7: "Jul",
    8: "Ago",
    9: "Sep",
    10: "Oct",
    11: "Nov",
    12: "Dic",
}

st.markdown(
    f"""
    <style>
        .main {{
            background-color: {LIGHT_BG};
        }}
        .block-container {{
            padding-top: 1.3rem;
            padding-bottom: 2rem;
        }}
        .header-banner {{
            background: linear-gradient(90deg, {NAVY} 0%, {SLATE_BLUE} 100%);
            padding: 1.15rem 1.5rem;
            border-radius: 8px;
            color: #FFFFFF;
            margin-bottom: 1.1rem;
        }}
        .header-banner h1 {{
            margin: 0;
            font-size: 1.55rem;
            font-weight: 700;
            color: #FFFFFF;
        }}
        .header-banner p {{
            margin: 0.28rem 0 0 0;
            font-size: 0.92rem;
            color: #E2E8F0;
        }}
        div[data-testid="stMetric"] {{
            background-color: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-left: 4px solid {SLATE_BLUE};
            padding: 0.9rem 1.05rem;
            border-radius: 6px;
        }}
        div[data-testid="stMetricLabel"] p {{
            font-size: 0.85rem !important;
            font-weight: 600 !important;
            color: #475569 !important;
        }}
        div[data-testid="stMetricValue"] {{
            font-size: 1.5rem !important;
            font-weight: 700 !important;
            color: {NAVY} !important;
        }}
        .insight-box {{
            background-color: #F8FAFC;
            border: 1px solid #CBD5E1;
            border-left: 4px solid {SLATE_BLUE};
            border-radius: 6px;
            padding: 1.1rem 1.35rem;
            margin-top: 0.9rem;
        }}
        .insight-box h4 {{
            margin: 0 0 0.6rem 0;
            color: {NAVY};
            font-size: 1.02rem;
        }}
        .insight-box ul {{
            margin: 0;
            padding-left: 1.2rem;
            color: #1E293B;
            line-height: 1.6;
            font-size: 0.92rem;
        }}
        .section-title {{
            color: {NAVY};
            font-size: 1.02rem;
            font-weight: 700;
            margin: 0.35rem 0 0.55rem 0;
        }}
    </style>
    """,
    unsafe_allow_html=True,
)


def fmt_soles(valor: float, decimales: int = 0) -> str:
    if pd.isna(valor):
        return "S/ 0"
    if decimales == 0:
        return f"S/ {valor:,.0f}"
    return f"S/ {valor:,.{decimales}f}"


def fmt_pct(valor: float, decimales: int = 1) -> str:
    if pd.isna(valor):
        return "0.0%"
    return f"{valor:,.{decimales}f}%"


def etiqueta_mes_es(anio_mes: str) -> str:
    anio, mes = anio_mes.split("-")
    return f"{MESES_ES[int(mes)]} {anio}"


def aplicar_layout_plotly(
    fig: go.Figure,
    altura: int = 400,
    margen_top: int = 78,
    margen_bottom: int = 36,
    leyenda_abajo: bool = False,
) -> go.Figure:
    """Ajusta margenes, fuentes y posicion de leyenda para evitar superposiciones."""
    if leyenda_abajo:
        legend_cfg = dict(
            orientation="h",
            yanchor="top",
            y=-0.22,
            xanchor="center",
            x=0.5,
        )
        margen_bottom = max(margen_bottom, 75)
    else:
        legend_cfg = dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0.0,
        )

    fig.update_layout(
        height=altura,
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(family="Segoe UI, Calibri, sans-serif", size=12, color="#0F172A"),
        title=dict(y=0.97, x=0.01, xanchor="left", font=dict(size=14, color=NAVY)),
        margin=dict(l=24, r=24, t=margen_top, b=margen_bottom),
        legend=legend_cfg,
        hoverlabel=dict(bgcolor=NAVY, font_color="#FFFFFF"),
    )
    fig.update_xaxes(showgrid=False, linecolor="#CBD5E1")
    fig.update_yaxes(gridcolor="#E2E8F0", linecolor="#CBD5E1", zerolinecolor="#94A3B8")
    return fig


@st.cache_data(ttl=300)
def ejecutar_sql(query: str, params: tuple = ()) -> pd.DataFrame:
    conn = sqlite3.connect(DB_PATH)
    try:
        return pd.read_sql_query(query, conn, params=params)
    finally:
        conn.close()


@st.cache_data(ttl=300)
def obtener_opciones_filtros() -> dict[str, list]:
    anios = ejecutar_sql(
        "SELECT DISTINCT CAST(strftime('%Y', fecha_venta) AS INTEGER) AS anio FROM fact_ventas ORDER BY anio;"
    )["anio"].tolist()
    ciudades = ejecutar_sql(
        "SELECT DISTINCT ciudad FROM dim_clientes ORDER BY ciudad;"
    )["ciudad"].tolist()
    canales = ejecutar_sql(
        "SELECT DISTINCT nombre_tienda FROM dim_tiendas ORDER BY nombre_tienda;"
    )["nombre_tienda"].tolist()
    categorias = ejecutar_sql(
        "SELECT DISTINCT categoria FROM dim_productos ORDER BY categoria;"
    )["categoria"].tolist()
    return {
        "anios": anios,
        "ciudades": ciudades,
        "canales": canales,
        "categorias": categorias,
    }


def construir_where(
    anios: list[int],
    ciudades: list[str],
    canales: list[str],
    categorias: list[str],
    incluir_cancelados: bool,
    forzar_todos_estados: bool = False,
) -> tuple[str, tuple]:
    condiciones = []
    params: list = []

    if anios:
        ph = ",".join(["?"] * len(anios))
        condiciones.append(f"CAST(strftime('%Y', v.fecha_venta) AS INTEGER) IN ({ph})")
        params.extend(anios)
    if ciudades:
        ph = ",".join(["?"] * len(ciudades))
        condiciones.append(f"c.ciudad IN ({ph})")
        params.extend(ciudades)
    if canales:
        ph = ",".join(["?"] * len(canales))
        condiciones.append(f"t.nombre_tienda IN ({ph})")
        params.extend(canales)
    if categorias:
        ph = ",".join(["?"] * len(categorias))
        condiciones.append(f"p.categoria IN ({ph})")
        params.extend(categorias)

    if not forzar_todos_estados and not incluir_cancelados:
        condiciones.append("v.estado_pedido = 'Completado'")

    where_sql = "WHERE " + " AND ".join(condiciones) if condiciones else ""
    return where_sql, tuple(params)


if not DB_PATH.exists():
    st.error(
        "No se encontró la base de datos data/processed/andestech_peru.db. "
        "Ejecuta primero src/generar_datos.py y src/etl_limpieza.py."
    )
    st.stop()


st.markdown(
    """
    <div class="header-banner">
        <h1>AndesTech Perú: Panel de ventas y rentabilidad</h1>
        <p>Indicadores comerciales en soles (2024 - 2026)</p>
    </div>
    """,
    unsafe_allow_html=True,
)

opciones = obtener_opciones_filtros()

with st.sidebar:
    st.markdown("### Filtros")

    sel_anios = st.multiselect(
        "Año",
        options=opciones["anios"],
        default=opciones["anios"],
    )
    sel_ciudades = st.multiselect(
        "Ciudad",
        options=opciones["ciudades"],
        default=opciones["ciudades"],
    )
    sel_canales = st.multiselect(
        "Canal de venta",
        options=opciones["canales"],
        default=opciones["canales"],
    )
    sel_categorias = st.multiselect(
        "Categoría",
        options=opciones["categorias"],
        default=opciones["categorias"],
    )

    st.divider()
    incluir_cancelados = st.toggle(
        "Incluir pedidos cancelados y devueltos",
        value=False,
        help="Por defecto se muestran solo pedidos completados para medir ingresos cobrados.",
    )
    st.caption("Moneda: Soles peruanos (S/)")

if not (sel_anios and sel_ciudades and sel_canales and sel_categorias):
    st.warning("Selecciona al menos una opción en cada filtro para ver los datos.")
    st.stop()

where_sql, params = construir_where(
    sel_anios, sel_ciudades, sel_canales, sel_categorias, incluir_cancelados
)
where_all_states, params_all_states = construir_where(
    sel_anios, sel_ciudades, sel_canales, sel_categorias, True, forzar_todos_estados=True
)

tab1, tab2, tab3, tab4 = st.tabs(
    [
        "Resumen ejecutivo",
        "Rentabilidad y descuentos",
        "Clientes (RFM)",
        "Calidad de datos",
    ]
)


# -----------------------------------------------------------------------------
# Pestana 1: Resumen ejecutivo
# -----------------------------------------------------------------------------
with tab1:
    q_kpi = f"""
        SELECT
            COUNT(v.id_venta) AS pedidos,
            SUM(CASE WHEN v.estado_pedido = 'Completado' THEN 1 ELSE 0 END) AS pedidos_completados,
            COALESCE(SUM(v.venta_neta), 0) AS ventas_netas,
            COALESCE(SUM(v.margen_bruto), 0) AS margen_bruto,
            COALESCE(AVG(v.venta_neta), 0) AS ticket_promedio
        FROM fact_ventas v
        INNER JOIN dim_clientes c  ON v.id_cliente = c.id_cliente
        INNER JOIN dim_tiendas t   ON v.id_tienda = t.id_tienda
        INNER JOIN dim_productos p ON v.id_producto = p.id_producto
        {where_sql};
    """
    df_kpi = ejecutar_sql(q_kpi, params)

    q_anios_comp = f"""
        SELECT
            CAST(strftime('%Y', v.fecha_venta) AS INTEGER) AS anio,
            COUNT(DISTINCT strftime('%Y-%m', v.fecha_venta)) AS meses,
            COUNT(v.id_venta) AS pedidos,
            SUM(v.venta_neta) AS ventas_netas,
            SUM(v.margen_bruto) AS margen_bruto,
            AVG(v.venta_neta) AS ticket_promedio
        FROM fact_ventas v
        INNER JOIN dim_clientes c  ON v.id_cliente = c.id_cliente
        INNER JOIN dim_tiendas t   ON v.id_tienda = t.id_tienda
        INNER JOIN dim_productos p ON v.id_producto = p.id_producto
        {where_sql}
        GROUP BY CAST(strftime('%Y', v.fecha_venta) AS INTEGER)
        ORDER BY anio;
    """
    df_comp = ejecutar_sql(q_anios_comp, params)

    ventas_tot = float(df_kpi.at[0, "ventas_netas"])
    margen_tot = float(df_kpi.at[0, "margen_bruto"])
    margen_pct = (margen_tot / ventas_tot * 100.0) if ventas_tot > 0 else 0.0
    ticket_prom = float(df_kpi.at[0, "ticket_promedio"])
    pedidos_kpi = int(
        df_kpi.at[0, "pedidos_completados"]
        if not incluir_cancelados
        else df_kpi.at[0, "pedidos"]
    )

    delta_ventas = None
    delta_margen = None
    delta_ticket = None
    delta_pedidos = None

    # Comparativo mensual entre los dos ultimos anos seleccionados (2026 tiene 11 meses)
    if len(df_comp) >= 2:
        act = df_comp.iloc[-1]
        prev = df_comp.iloc[-2]
        v_act_m = act["ventas_netas"] / max(act["meses"], 1)
        v_prev_m = prev["ventas_netas"] / max(prev["meses"], 1)
        p_act_m = act["pedidos"] / max(act["meses"], 1)
        p_prev_m = prev["pedidos"] / max(prev["meses"], 1)
        m_act = (act["margen_bruto"] / act["ventas_netas"] * 100.0) if act["ventas_netas"] else 0.0
        m_prev = (prev["margen_bruto"] / prev["ventas_netas"] * 100.0) if prev["ventas_netas"] else 0.0

        anio_act, anio_prev = int(act["anio"]), int(prev["anio"])
        delta_ventas = f"{((v_act_m - v_prev_m) / v_prev_m * 100):+.1f}%/mes ({anio_act} vs {anio_prev})"
        delta_margen = f"{(m_act - m_prev):+.2f} pp ({anio_act} vs {anio_prev})"
        delta_ticket = f"{((act['ticket_promedio'] - prev['ticket_promedio']) / prev['ticket_promedio'] * 100):+.1f}% ({anio_act} vs {anio_prev})"
        delta_pedidos = f"{((p_act_m - p_prev_m) / p_prev_m * 100):+.1f}%/mes ({anio_act} vs {anio_prev})"

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Ventas netas", fmt_soles(ventas_tot), delta=delta_ventas)
    col2.metric("Margen bruto", fmt_pct(margen_pct, 2), delta=delta_margen)
    col3.metric("Ticket promedio", fmt_soles(ticket_prom, 2), delta=delta_ticket)
    etiqueta_pedidos = "Pedidos totales" if incluir_cancelados else "Pedidos completados"
    col4.metric(etiqueta_pedidos, f"{pedidos_kpi:,}", delta=delta_pedidos)

    st.markdown("")

    q_mensual = f"""
        SELECT
            strftime('%Y-%m', v.fecha_venta) AS anio_mes,
            CAST(strftime('%m', v.fecha_venta) AS INTEGER) AS mes,
            ROUND(SUM(v.venta_neta), 2) AS ventas_netas,
            ROUND(SUM(v.margen_bruto), 2) AS margen_bruto,
            ROUND(SUM(v.margen_bruto) * 100.0 / NULLIF(SUM(v.venta_neta), 0), 2) AS margen_pct,
            COUNT(v.id_venta) AS pedidos
        FROM fact_ventas v
        INNER JOIN dim_clientes c  ON v.id_cliente = c.id_cliente
        INNER JOIN dim_tiendas t   ON v.id_tienda = t.id_tienda
        INNER JOIN dim_productos p ON v.id_producto = p.id_producto
        {where_sql}
        GROUP BY strftime('%Y-%m', v.fecha_venta)
        ORDER BY anio_mes;
    """
    df_mes = ejecutar_sql(q_mensual, params)

    mapa_hitos = {
        5: "Día de la Madre",
        7: "Fiestas Patrias / Cyber",
        11: "Black Friday",
        12: "Navidad",
    }
    df_mes["campana"] = df_mes["mes"].map(mapa_hitos).fillna("Mes regular")
    df_mes["etiqueta_mes"] = df_mes["anio_mes"].apply(etiqueta_mes_es)

    # Ticks cada trimestre en espanol (Ene, Abr, Jul, Oct)
    tick_vals = df_mes.loc[df_mes["mes"].isin([1, 4, 7, 10]), "anio_mes"].tolist()
    tick_text = [etiqueta_mes_es(m) for m in tick_vals]
    if not tick_vals and not df_mes.empty:
        tick_vals = df_mes["anio_mes"].tolist()
        tick_text = df_mes["etiqueta_mes"].tolist()

    fig_trend = make_subplots(specs=[[{"secondary_y": True}]])
    fig_trend.add_trace(
        go.Bar(
            x=df_mes["anio_mes"],
            y=df_mes["ventas_netas"],
            name="Ventas netas (S/)",
            marker_color=[ACCENT_BLUE if m in mapa_hitos else "#94A3B8" for m in df_mes["mes"]],
            customdata=df_mes[["etiqueta_mes", "campana", "pedidos"]],
            hovertemplate=(
                "<b>%{customdata[0]}</b> (%{customdata[1]})<br>"
                "Ventas netas: S/ %{y:,.0f}<br>Pedidos: %{customdata[2]:,}<extra></extra>"
            ),
        ),
        secondary_y=False,
    )
    fig_trend.add_trace(
        go.Scatter(
            x=df_mes["anio_mes"],
            y=df_mes["margen_pct"],
            name="Margen bruto (%)",
            mode="lines+markers",
            line=dict(color=NAVY, width=2.4),
            marker=dict(size=5),
            customdata=df_mes["etiqueta_mes"],
            hovertemplate="<b>%{customdata}</b><br>Margen bruto: %{y:.2f}%<extra></extra>",
        ),
        secondary_y=True,
    )
    fig_trend.update_layout(
        title="Evolución mensual de ventas netas y margen % (barras azules: meses de campaña)"
    )
    fig_trend.update_xaxes(
        type="category",
        tickmode="array",
        tickvals=tick_vals,
        ticktext=tick_text,
    )
    fig_trend.update_yaxes(title_text="Ventas netas (S/)", tickprefix="S/ ", secondary_y=False)
    fig_trend.update_yaxes(
        title_text="Margen bruto (%)",
        ticksuffix="%",
        showgrid=False,
        secondary_y=True,
    )
    aplicar_layout_plotly(fig_trend, altura=410, margen_top=88)
    st.plotly_chart(fig_trend, width="stretch")

    c_izq, c_der = st.columns(2)

    q_ciudad = f"""
        SELECT
            c.ciudad,
            ROUND(SUM(CASE WHEN v.estado_pedido = 'Completado' THEN v.venta_neta ELSE 0 END), 2) AS ventas_completadas,
            ROUND(SUM(v.venta_neta), 2) AS ventas_filtradas,
            COUNT(v.id_venta) AS pedidos_totales,
            ROUND(
                SUM(CASE WHEN v.estado_pedido IN ('Cancelado', 'Devuelto') THEN 1 ELSE 0 END) * 100.0
                / NULLIF(COUNT(v.id_venta), 0),
                2
            ) AS tasa_cancel_dev_pct
        FROM fact_ventas v
        INNER JOIN dim_clientes c  ON v.id_cliente = c.id_cliente
        INNER JOIN dim_tiendas t   ON v.id_tienda = t.id_tienda
        INNER JOIN dim_productos p ON v.id_producto = p.id_producto
        {where_all_states}
        GROUP BY c.ciudad
        ORDER BY ventas_completadas ASC;
    """
    df_ciudad = ejecutar_sql(q_ciudad, params_all_states)

    with c_izq:
        col_v = "ventas_filtradas" if incluir_cancelados else "ventas_completadas"
        max_ciudad = float(df_ciudad[col_v].max()) if not df_ciudad.empty else 1.0
        fig_ciu = px.bar(
            df_ciudad,
            x=col_v,
            y="ciudad",
            orientation="h",
            text=df_ciudad[col_v].apply(lambda x: fmt_soles(x)),
            color="tasa_cancel_dev_pct",
            color_continuous_scale=["#1E3A8A", "#D97706", "#DC2626"],
            labels={
                col_v: "Ventas netas (S/)",
                "ciudad": "Ciudad",
                "tasa_cancel_dev_pct": "% Cancel/Dev",
            },
            title="Ventas por ciudad (color según tasa de cancelación/devolución)",
        )
        fig_ciu.update_traces(textposition="outside", cliponaxis=False)
        # Se amplia el eje X en 30% y se aleja la barra de color para evitar cruces con Lima
        fig_ciu.update_xaxes(tickprefix="S/ ", range=[0, max_ciudad * 1.32])
        fig_ciu.update_coloraxes(
            colorbar=dict(title="% Cancel/Dev", x=1.03, thickness=14, len=0.82)
        )
        aplicar_layout_plotly(fig_ciu, altura=400, margen_top=68)
        fig_ciu.update_layout(margin=dict(l=24, r=82, t=68, b=36))
        st.plotly_chart(fig_ciu, width="stretch")

    q_canal = f"""
        SELECT
            t.nombre_tienda AS canal_venta,
            t.tipo_canal,
            COUNT(v.id_venta) AS pedidos,
            COUNT(DISTINCT v.id_cliente) AS clientes_unicos,
            ROUND(COUNT(v.id_venta) * 1.0 / NULLIF(COUNT(DISTINCT v.id_cliente), 0), 2) AS recurrencia,
            ROUND(SUM(v.venta_neta), 2) AS ventas_netas,
            ROUND(AVG(v.venta_neta), 2) AS ticket_promedio,
            ROUND(SUM(v.margen_bruto) * 100.0 / NULLIF(SUM(v.venta_neta), 0), 2) AS margen_pct
        FROM fact_ventas v
        INNER JOIN dim_clientes c  ON v.id_cliente = c.id_cliente
        INNER JOIN dim_tiendas t   ON v.id_tienda = t.id_tienda
        INNER JOIN dim_productos p ON v.id_producto = p.id_producto
        {where_sql}
        GROUP BY t.nombre_tienda, t.tipo_canal
        ORDER BY ventas_netas DESC;
    """
    df_canal = ejecutar_sql(q_canal, params)

    with c_der:
        max_ticket = float(df_canal["ticket_promedio"].max()) if not df_canal.empty else 1.0
        fig_can = make_subplots(specs=[[{"secondary_y": True}]])
        fig_can.add_trace(
            go.Bar(
                x=df_canal["canal_venta"],
                y=df_canal["ventas_netas"],
                name="Ventas netas (S/)",
                marker_color=[TEAL if c == "App Móvil" else SLATE_BLUE for c in df_canal["canal_venta"]],
                customdata=df_canal[["pedidos", "recurrencia", "margen_pct"]],
                hovertemplate=(
                    "<b>%{x}</b><br>Ventas netas: S/ %{y:,.0f}<br>Pedidos: %{customdata[0]:,}"
                    "<br>Recurrencia: %{customdata[1]:.2f} ped/cli<br>Margen: %{customdata[2]:.2f}%<extra></extra>"
                ),
            ),
            secondary_y=False,
        )
        fig_can.add_trace(
            go.Scatter(
                x=df_canal["canal_venta"],
                y=df_canal["ticket_promedio"],
                name="Ticket promedio (S/)",
                mode="lines+markers",
                line=dict(color=DANGER, width=2.4),
                marker=dict(size=8, color=DANGER, line=dict(color="#FFFFFF", width=1.5)),
                hovertemplate="<b>%{x}</b><br>Ticket promedio: S/ %{y:,.2f}<extra></extra>",
            ),
            secondary_y=True,
        )
        # Etiquetas con fondo blanco semitransparente para contrastar sobre las barras oscuras
        for _, fila_c in df_canal.iterrows():
            fig_can.add_annotation(
                x=fila_c["canal_venta"],
                y=fila_c["ticket_promedio"],
                yref="y2",
                text=f"S/ {fila_c['ticket_promedio']:,.0f}",
                showarrow=False,
                yshift=18,
                font=dict(size=10, color="#0F172A", family="Segoe UI, Calibri, sans-serif"),
                bgcolor="rgba(255, 255, 255, 0.92)",
                bordercolor="#CBD5E1",
                borderwidth=1,
                borderpad=2,
            )

        fig_can.update_layout(title="Ventas netas y ticket promedio por canal")
        fig_can.update_xaxes(tickangle=-18)
        fig_can.update_yaxes(title_text="Ventas netas (S/)", tickprefix="S/ ", secondary_y=False)
        fig_can.update_yaxes(
            title_text="Ticket promedio (S/)",
            tickprefix="S/ ",
            range=[0, max_ticket * 1.24],
            showgrid=False,
            secondary_y=True,
        )
        aplicar_layout_plotly(fig_can, altura=400, margen_top=68, leyenda_abajo=True)
        st.plotly_chart(fig_can, width="stretch")

    # Bloque de observaciones comerciales calculado con los filtros activos
    q_fuga_dyn = f"""
        SELECT
            COUNT(*) AS ped_criticos,
            COALESCE(SUM(CASE WHEN v.margen_bruto < 0 THEN v.margen_bruto ELSE 0 END), 0) AS perdida_directa,
            ROUND(COALESCE(SUM(v.margen_bruto) * 100.0 / NULLIF(SUM(v.venta_neta), 0), 0), 2) AS margen_tramo
        FROM fact_ventas v
        INNER JOIN dim_clientes c  ON v.id_cliente = c.id_cliente
        INNER JOIN dim_tiendas t   ON v.id_tienda = t.id_tienda
        INNER JOIN dim_productos p ON v.id_producto = p.id_producto
        {where_sql}
        AND v.descuento_pct > 20
        AND p.categoria IN ('Laptops', 'Smartphones');
    """
    df_fuga_dyn = ejecutar_sql(q_fuga_dyn, params)

    q_cancel_dyn = f"""
        SELECT
            COUNT(*) AS total_ped,
            SUM(CASE WHEN v.estado_pedido IN ('Cancelado', 'Devuelto') THEN 1 ELSE 0 END) AS fallidos,
            COALESCE(SUM(CASE WHEN v.estado_pedido IN ('Cancelado', 'Devuelto') THEN v.venta_neta ELSE 0 END), 0) AS dinero_perdido,
            ROUND(
                SUM(CASE WHEN v.metodo_pago = 'Pago Contra Entrega' AND c.ciudad NOT IN ('Lima', 'No Especificado') AND v.estado_pedido IN ('Cancelado', 'Devuelto') THEN 1 ELSE 0 END) * 100.0
                / NULLIF(SUM(CASE WHEN v.metodo_pago = 'Pago Contra Entrega' AND c.ciudad NOT IN ('Lima', 'No Especificado') THEN 1 ELSE 0 END), 0),
                1
            ) AS tasa_ce_prov
        FROM fact_ventas v
        INNER JOIN dim_clientes c  ON v.id_cliente = c.id_cliente
        INNER JOIN dim_tiendas t   ON v.id_tienda = t.id_tienda
        INNER JOIN dim_productos p ON v.id_producto = p.id_producto
        {where_all_states};
    """
    df_cancel_dyn = ejecutar_sql(q_cancel_dyn, params_all_states)

    perdida_desc = abs(float(df_fuga_dyn.at[0, "perdida_directa"]))
    ped_crit = int(df_fuga_dyn.at[0, "ped_criticos"])
    margen_tramo_crit = float(df_fuga_dyn.at[0, "margen_tramo"])

    tot_p_all = int(df_cancel_dyn.at[0, "total_ped"])
    fallidos_all = int(df_cancel_dyn.at[0, "fallidos"])
    tasa_falla_all = (fallidos_all / tot_p_all * 100.0) if tot_p_all > 0 else 0.0
    dinero_perdido_cd = float(df_cancel_dyn.at[0, "dinero_perdido"])
    tasa_ce_prov = df_cancel_dyn.at[0, "tasa_ce_prov"]

    canal_top_ticket = (
        df_canal.sort_values("ticket_promedio", ascending=False).iloc[0]
        if not df_canal.empty
        else None
    )

    nota_descuentos = (
        f"En Laptops y Smartphones, los {ped_crit:,} pedidos con descuentos mayores al 20% "
        f"promedian un margen de {margen_tramo_crit:.2f}% y dejan una pérdida directa de "
        f"{fmt_soles(perdida_desc)}. Conviene limitar el descuento máximo a 15% en estas "
        f"dos categorías y armar combos con accesorios o audio en fechas de campaña."
        if ped_crit > 0
        else "En la selección actual no se registran pedidos con descuento superior al 20% en Laptops o Smartphones."
    )

    nota_canal = (
        f"{canal_top_ticket['canal_venta']} tiene el ticket promedio más alto "
        f"({fmt_soles(canal_top_ticket['ticket_promedio'], 2)}), una frecuencia de "
        f"{canal_top_ticket['recurrencia']:.2f} pedidos por cliente y un margen de "
        f"{canal_top_ticket['margen_pct']:.2f}%. Se puede incentivar que más clientes "
        f"recurrentes de la web pasen a comprar desde la app ofreciendo envío gratis por monto mínimo."
        if canal_top_ticket is not None
        else "No hay datos de canales disponibles con los filtros seleccionados."
    )

    detalle_ce = (
        f" En los envíos a provincia con Pago Contra Entrega esa tasa sube a {tasa_ce_prov:.1f}%."
        if pd.notna(tasa_ce_prov)
        else ""
    )
    nota_logistica = (
        f"Los pedidos cancelados o devueltos suman {fallidos_all:,} casos ({tasa_falla_all:.2f}% del total), "
        f"equivalentes a {fmt_soles(dinero_perdido_cd)} que no llegaron a concretarse.{detalle_ce} "
        f"Una medida práctica es pedir un adelanto por Yape o Plin antes de despachar pedidos contra entrega fuera de Lima."
    )

    st.markdown(
        f"""
        <div class="insight-box">
            <h4>Conclusiones y acciones sugeridas</h4>
            <ul>
                <li>{nota_descuentos}</li>
                <li>{nota_canal}</li>
                <li>{nota_logistica}</li>
            </ul>
        </div>
        """,
        unsafe_allow_html=True,
    )


# -----------------------------------------------------------------------------
# Pestana 2: Rentabilidad y descuentos
# -----------------------------------------------------------------------------
with tab2:
    q_tramos = f"""
        SELECT
            p.categoria,
            CASE
                WHEN v.descuento_pct = 0  THEN '0% (Sin desc.)'
                WHEN v.descuento_pct <= 10 THEN '1% - 10%'
                WHEN v.descuento_pct <= 20 THEN '11% - 20%'
                ELSE '> 20%'
            END AS tramo_descuento,
            CASE
                WHEN v.descuento_pct = 0  THEN 1
                WHEN v.descuento_pct <= 10 THEN 2
                WHEN v.descuento_pct <= 20 THEN 3
                ELSE 4
            END AS orden_tramo,
            COUNT(*) AS pedidos,
            ROUND(SUM(v.venta_neta), 2) AS ventas_netas,
            ROUND(SUM(v.margen_bruto), 2) AS margen_bruto,
            ROUND(SUM(v.margen_bruto) * 100.0 / NULLIF(SUM(v.venta_neta), 0), 2) AS margen_pct
        FROM fact_ventas v
        INNER JOIN dim_clientes c  ON v.id_cliente = c.id_cliente
        INNER JOIN dim_tiendas t   ON v.id_tienda = t.id_tienda
        INNER JOIN dim_productos p ON v.id_producto = p.id_producto
        {where_sql}
        GROUP BY p.categoria, tramo_descuento, orden_tramo
        ORDER BY orden_tramo, p.categoria;
    """
    df_tramos = ejecutar_sql(q_tramos, params)

    min_m = float(df_tramos["margen_pct"].min()) if not df_tramos.empty else -20.0
    max_m = float(df_tramos["margen_pct"].max()) if not df_tramos.empty else 60.0

    fig_tramo = px.bar(
        df_tramos,
        x="tramo_descuento",
        y="margen_pct",
        color="categoria",
        barmode="group",
        text=df_tramos["margen_pct"].apply(lambda x: f"{x:.1f}%"),
        color_discrete_sequence=[NAVY, ACCENT_BLUE, TEAL, SKY, "#64748B"],
        labels={
            "tramo_descuento": "Tramo de descuento",
            "margen_pct": "Margen bruto (%)",
            "categoria": "Categoría",
        },
        title="Margen bruto (%) por tramo de descuento y categoría",
    )
    fig_tramo.add_hline(
        y=0,
        line_dash="dash",
        line_color=DANGER,
        annotation_text="Punto de pérdida (0%)",
        annotation_position="bottom left",
    )
    fig_tramo.update_traces(textposition="outside", cliponaxis=False)
    fig_tramo.update_yaxes(
        ticksuffix="%",
        range=[min(min_m - 8, -5), max_m + 10],
    )
    aplicar_layout_plotly(fig_tramo, altura=420, margen_top=88)
    st.plotly_chart(fig_tramo, width="stretch")

    q_pareto = f"""
        WITH util_sku AS (
            SELECT
                p.id_producto,
                p.nombre_producto,
                p.categoria,
                ROUND(SUM(v.venta_neta), 2) AS ventas_netas,
                ROUND(SUM(v.margen_bruto), 2) AS utilidad_bruta
            FROM fact_ventas v
            INNER JOIN dim_clientes c  ON v.id_cliente = c.id_cliente
            INNER JOIN dim_tiendas t   ON v.id_tienda = t.id_tienda
            INNER JOIN dim_productos p ON v.id_producto = p.id_producto
            {where_sql}
            GROUP BY p.id_producto, p.nombre_producto, p.categoria
        )
        SELECT
            id_producto,
            nombre_producto,
            categoria,
            ventas_netas,
            utilidad_bruta,
            ROUND(
                SUM(utilidad_bruta) OVER (ORDER BY utilidad_bruta DESC ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
                * 100.0 / NULLIF(SUM(utilidad_bruta) OVER (), 0),
                2
            ) AS pct_acumulado
        FROM util_sku
        ORDER BY utilidad_bruta DESC;
    """
    df_pareto = ejecutar_sql(q_pareto, params)

    col_p1, col_p2 = st.columns([3, 2])
    with col_p1:
        top_n_pareto = df_pareto.head(25)
        n_80 = int((df_pareto["pct_acumulado"] <= 80.5).sum())
        pct_skus_80 = (n_80 / len(df_pareto) * 100.0) if len(df_pareto) > 0 else 0.0

        fig_par = make_subplots(specs=[[{"secondary_y": True}]])
        fig_par.add_trace(
            go.Bar(
                x=top_n_pareto["nombre_producto"],
                y=top_n_pareto["utilidad_bruta"],
                name="Utilidad bruta (S/)",
                marker_color=[SLATE_BLUE if p <= 80.5 else "#94A3B8" for p in top_n_pareto["pct_acumulado"]],
            ),
            secondary_y=False,
        )
        fig_par.add_trace(
            go.Scatter(
                x=top_n_pareto["nombre_producto"],
                y=top_n_pareto["pct_acumulado"],
                name="% acumulado",
                mode="lines+markers",
                line=dict(color=DANGER, width=2.2),
                marker=dict(size=5),
            ),
            secondary_y=True,
        )
        fig_par.add_hline(y=80, line_dash="dot", line_color=WARNING, secondary_y=True)
        fig_par.update_layout(
            title=f"Pareto de utilidad (Top 25 SKUs): {n_80} de {len(df_pareto)} productos ({pct_skus_80:.1f}%) suman ~80%"
        )
        fig_par.update_xaxes(tickangle=-42, tickfont=dict(size=9))
        fig_par.update_yaxes(title_text="Utilidad bruta (S/)", tickprefix="S/ ", secondary_y=False)
        fig_par.update_yaxes(
            title_text="% acumulado",
            ticksuffix="%",
            range=[0, 108],
            showgrid=False,
            secondary_y=True,
        )
        aplicar_layout_plotly(fig_par, altura=460, margen_top=86, margen_bottom=115)
        st.plotly_chart(fig_par, width="stretch")

    q_perdidas = f"""
        SELECT
            p.nombre_producto AS Producto,
            p.categoria AS Categoría,
            SUM(CASE WHEN v.margen_bruto < 0 THEN 1 ELSE 0 END) AS Pedidos_en_Pérdida,
            ROUND(AVG(CASE WHEN v.margen_bruto < 0 THEN v.descuento_pct END), 1) AS Desc_Prom_Pct,
            ROUND(SUM(CASE WHEN v.margen_bruto < 0 THEN v.margen_bruto ELSE 0 END), 2) AS Pérdida_Soles
        FROM fact_ventas v
        INNER JOIN dim_clientes c  ON v.id_cliente = c.id_cliente
        INNER JOIN dim_tiendas t   ON v.id_tienda = t.id_tienda
        INNER JOIN dim_productos p ON v.id_producto = p.id_producto
        {where_sql}
        GROUP BY p.id_producto, p.nombre_producto, p.categoria
        HAVING SUM(CASE WHEN v.margen_bruto < 0 THEN v.margen_bruto ELSE 0 END) < 0
        ORDER BY Pérdida_Soles ASC
        LIMIT 12;
    """
    df_perdidas = ejecutar_sql(q_perdidas, params)

    with col_p2:
        st.markdown('<div class="section-title">Productos con mayor pérdida por descuentos</div>', unsafe_allow_html=True)
        if df_perdidas.empty:
            st.info("No hay transacciones con margen negativo en los filtros seleccionados.")
        else:
            df_show = df_perdidas.copy()
            df_show["Desc. prom."] = df_show["Desc_Prom_Pct"].apply(lambda x: f"{x:.1f}%")
            df_show["Pérdida total"] = df_show["Pérdida_Soles"].apply(lambda x: fmt_soles(x, 0))
            st.dataframe(
                df_show[["Producto", "Categoría", "Pedidos_en_Pérdida", "Desc. prom.", "Pérdida total"]].rename(
                    columns={"Pedidos_en_Pérdida": "Pedidos (<0%)"}
                ),
                width="stretch",
                hide_index=True,
                height=410,
            )


# -----------------------------------------------------------------------------
# Pestana 3: Clientes (RFM)
# -----------------------------------------------------------------------------
with tab3:
    q_rfm = f"""
        WITH corte AS (
            SELECT MAX(v.fecha_venta) AS max_fecha
            FROM fact_ventas v
            INNER JOIN dim_clientes c  ON v.id_cliente = c.id_cliente
            INNER JOIN dim_tiendas t   ON v.id_tienda = t.id_tienda
            INNER JOIN dim_productos p ON v.id_producto = p.id_producto
            {where_sql}
        ),
        rfm_base AS (
            SELECT
                v.id_cliente,
                CAST(julianday((SELECT max_fecha FROM corte)) - julianday(MAX(v.fecha_venta)) AS INTEGER) AS recencia_dias,
                COUNT(v.id_venta) AS frecuencia,
                ROUND(SUM(v.venta_neta), 2) AS valor_monetario
            FROM fact_ventas v
            INNER JOIN dim_clientes c  ON v.id_cliente = c.id_cliente
            INNER JOIN dim_tiendas t   ON v.id_tienda = t.id_tienda
            INNER JOIN dim_productos p ON v.id_producto = p.id_producto
            {where_sql}
            GROUP BY v.id_cliente
        ),
        rfm_scores AS (
            SELECT
                id_cliente, recencia_dias, frecuencia, valor_monetario,
                NTILE(5) OVER (ORDER BY recencia_dias DESC) AS r_score,
                NTILE(5) OVER (ORDER BY frecuencia ASC)     AS f_score,
                NTILE(5) OVER (ORDER BY valor_monetario ASC) AS m_score
            FROM rfm_base
        ),
        rfm_seg AS (
            SELECT
                *,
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
            COUNT(id_cliente) AS clientes,
            ROUND(AVG(recencia_dias), 1) AS recencia_prom,
            ROUND(AVG(frecuencia), 2) AS frecuencia_prom,
            ROUND(AVG(valor_monetario), 2) AS valor_promedio,
            ROUND(SUM(valor_monetario), 2) AS ventas_totales
        FROM rfm_seg
        GROUP BY segmento_rfm
        ORDER BY ventas_totales DESC;
    """
    df_rfm = ejecutar_sql(q_rfm, params + params)

    col_r1, col_r2 = st.columns(2)
    orden_rfm = ["Campeones", "Leales", "Potenciales", "En Riesgo", "Perdidos"]
    colores_rfm = {
        "Campeones": SUCCESS,
        "Leales": SLATE_BLUE,
        "Potenciales": SKY,
        "En Riesgo": WARNING,
        "Perdidos": DANGER,
    }

    with col_r1:
        max_cli = float(df_rfm["clientes"].max()) if not df_rfm.empty else 1.0
        fig_rfm_cnt = px.bar(
            df_rfm,
            x="segmento_rfm",
            y="clientes",
            color="segmento_rfm",
            color_discrete_map=colores_rfm,
            category_orders={"segmento_rfm": orden_rfm},
            text="clientes",
            labels={"segmento_rfm": "Segmento RFM", "clientes": "Clientes"},
            title="Distribución de clientes por segmento RFM",
        )
        fig_rfm_cnt.update_traces(texttemplate="%{text:,}", textposition="outside", cliponaxis=False)
        fig_rfm_cnt.update_yaxes(range=[0, max_cli * 1.18])
        fig_rfm_cnt.update_layout(showlegend=False)
        aplicar_layout_plotly(fig_rfm_cnt, altura=380, margen_top=64)
        st.plotly_chart(fig_rfm_cnt, width="stretch")

    with col_r2:
        max_val = float(df_rfm["valor_promedio"].max()) if not df_rfm.empty else 1.0
        fig_rfm_val = px.bar(
            df_rfm,
            x="segmento_rfm",
            y="valor_promedio",
            color="segmento_rfm",
            color_discrete_map=colores_rfm,
            category_orders={"segmento_rfm": orden_rfm},
            text=df_rfm["valor_promedio"].apply(lambda x: fmt_soles(x)),
            labels={"segmento_rfm": "Segmento RFM", "valor_promedio": "Valor promedio (S/)"},
            title="Valor monetario promedio por cliente",
        )
        fig_rfm_val.update_traces(textposition="outside", cliponaxis=False)
        fig_rfm_val.update_yaxes(tickprefix="S/ ", range=[0, max_val * 1.18])
        fig_rfm_val.update_layout(showlegend=False)
        aplicar_layout_plotly(fig_rfm_val, altura=380, margen_top=64)
        st.plotly_chart(fig_rfm_val, width="stretch")

    q_recompra = f"""
        WITH cli_anio AS (
            SELECT
                CAST(strftime('%Y', v.fecha_venta) AS INTEGER) AS anio,
                v.id_cliente,
                COUNT(v.id_venta) AS pedidos_anio
            FROM fact_ventas v
            INNER JOIN dim_clientes c  ON v.id_cliente = c.id_cliente
            INNER JOIN dim_tiendas t   ON v.id_tienda = t.id_tienda
            INNER JOIN dim_productos p ON v.id_producto = p.id_producto
            {where_sql}
            GROUP BY CAST(strftime('%Y', v.fecha_venta) AS INTEGER), v.id_cliente
        ),
        ret AS (
            SELECT
                act.anio,
                COUNT(DISTINCT act.id_cliente) AS clientes_activos,
                SUM(CASE WHEN act.pedidos_anio >= 2 THEN 1 ELSE 0 END) AS clientes_recompra,
                COUNT(DISTINCT prev.id_cliente) AS retenidos_anio_ant
            FROM cli_anio act
            LEFT JOIN cli_anio prev
                ON act.id_cliente = prev.id_cliente AND act.anio = prev.anio + 1
            GROUP BY act.anio
        )
        SELECT
            anio,
            clientes_activos,
            clientes_recompra,
            ROUND(clientes_recompra * 100.0 / NULLIF(clientes_activos, 0), 2) AS tasa_recompra_pct,
            ROUND(
                retenidos_anio_ant * 100.0 / NULLIF(LAG(clientes_activos) OVER (ORDER BY anio), 0),
                2
            ) AS tasa_retencion_yoy_pct
        FROM ret
        ORDER BY anio;
    """
    df_rec = ejecutar_sql(q_recompra, params)

    c_re1, c_re2 = st.columns([1.2, 1.3])
    with c_re1:
        fig_rec = go.Figure()
        fig_rec.add_trace(
            go.Bar(
                x=df_rec["anio"].astype(str),
                y=df_rec["tasa_recompra_pct"],
                name="Recompra anual (%)",
                marker_color=SLATE_BLUE,
                text=df_rec["tasa_recompra_pct"].apply(lambda x: f"{x:.1f}%"),
                textposition="inside",
                insidetextfont=dict(color="#FFFFFF"),
            )
        )
        fig_rec.add_trace(
            go.Scatter(
                x=df_rec["anio"].astype(str),
                y=df_rec["tasa_retencion_yoy_pct"],
                name="Retención interanual (%)",
                mode="lines+markers+text",
                text=df_rec["tasa_retencion_yoy_pct"].apply(lambda x: f"{x:.1f}%" if pd.notna(x) else ""),
                textposition="top center",
                line=dict(color=TEAL, width=2.5),
                marker=dict(size=8),
            )
        )
        fig_rec.update_layout(title="Recompra anual y retención interanual (%)")
        fig_rec.update_yaxes(ticksuffix="%", range=[0, 114])
        aplicar_layout_plotly(fig_rec, altura=355, margen_top=84)
        st.plotly_chart(fig_rec, width="stretch")

    with c_re2:
        st.markdown('<div class="section-title">Resumen por segmento RFM</div>', unsafe_allow_html=True)
        df_rfm_tbl = df_rfm.copy()
        df_rfm_tbl["Valor prom."] = df_rfm_tbl["valor_promedio"].apply(lambda x: fmt_soles(x, 0))
        df_rfm_tbl["Ventas totales"] = df_rfm_tbl["ventas_totales"].apply(lambda x: fmt_soles(x, 0))
        st.dataframe(
            df_rfm_tbl[
                ["segmento_rfm", "clientes", "recencia_prom", "frecuencia_prom", "Valor prom.", "Ventas totales"]
            ].rename(
                columns={
                    "segmento_rfm": "Segmento",
                    "clientes": "Clientes",
                    "recencia_prom": "Recencia (días)",
                    "frecuencia_prom": "Frecuencia prom.",
                }
            ),
            width="stretch",
            hide_index=True,
            height=300,
        )


# -----------------------------------------------------------------------------
# Pestana 4: Calidad de datos
# -----------------------------------------------------------------------------
with tab4:
    if not AUDIT_PATH.exists():
        st.warning("No se encontró reports/auditoria_calidad.json. Ejecuta primero src/etl_limpieza.py.")
    else:
        audit_data = json.loads(AUDIT_PATH.read_text(encoding="utf-8"))
        res = audit_data["resumen_global"]
        det_v = audit_data["detalle_por_tabla"]["fact_ventas"]
        det_c = audit_data["detalle_por_tabla"]["dim_clientes"]

        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Registros crudos iniciales", f"{res['registros_iniciales_ventas']:,}")
        k2.metric("Registros cargados", f"{res['registros_finales_ventas']:,}")
        k3.metric("Retención de datos", f"{res['porcentaje_retencion_datos']:.2f}%")
        k4.metric("Incidencias corregidas", f"{res['total_incidencias_resueltas']:,}")

        st.markdown("")
        col_a1, col_a2 = st.columns([1.3, 1])

        df_inc = pd.DataFrame(
            [
                {"Incidencia": "Duplicados eliminados (ventas)", "Registros": res["duplicados_eliminados"], "Acción": "Eliminado"},
                {"Incidencia": "Nulos imputados (método de pago)", "Registros": res["nulos_imputados_metodo_pago"], "Acción": "Imputado"},
                {"Incidencia": "Fechas estandarizadas (DD/MM/YYYY)", "Registros": res["fechas_corregidas"], "Acción": "Corregido"},
                {"Incidencia": "Registros inválidos (cant<=0 o desc>90%)", "Registros": res["registros_invalidos_descartados"], "Acción": "Descartado"},
                {"Incidencia": "Ciudades normalizadas (espacios/errores)", "Registros": res["ciudades_estandarizadas"], "Acción": "Normalizado"},
                {"Incidencia": "Nulos imputados (ciudad cliente)", "Registros": res["nulos_imputados_ciudad"], "Acción": "Imputado"},
            ]
        ).sort_values("Registros", ascending=True)

        with col_a1:
            max_inc = float(df_inc["Registros"].max()) if not df_inc.empty else 1.0
            fig_aud = px.bar(
                df_inc,
                x="Registros",
                y="Incidencia",
                color="Acción",
                orientation="h",
                text="Registros",
                color_discrete_map={
                    "Eliminado": DANGER,
                    "Descartado": "#B91C1C",
                    "Imputado": WARNING,
                    "Corregido": ACCENT_BLUE,
                    "Normalizado": TEAL,
                },
                title="Detalle de incidencias procesadas en la limpieza ETL",
            )
            fig_aud.update_traces(texttemplate="%{text:,}", textposition="outside", cliponaxis=False)
            fig_aud.update_xaxes(range=[0, max_inc * 1.22])
            aplicar_layout_plotly(fig_aud, altura=400, margen_top=84)
            st.plotly_chart(fig_aud, width="stretch")

        with col_a2:
            st.markdown('<div class="section-title">Criterios de limpieza aplicados</div>', unsafe_allow_html=True)
            st.info(f"Método de pago nulo: {det_v['criterio_nulos_metodo_pago']}")
            st.info(f"Ciudad nula en clientes: {det_c['criterio_nulos_ciudad']}")
            st.warning(f"Registros inválidos: {det_v['criterio_registros_invalidos']}")
            st.caption(f"Última ejecución ETL: {audit_data['fecha_ejecucion_etl']} (verificación de llaves foráneas aprobada).")
