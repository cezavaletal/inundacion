"""
Página 01: Dashboard Ejecutivo y Monitoreo General de Riesgo de Inundaciones
"""
from __future__ import annotations

import sys
from pathlib import Path

_ROOT_DIR = Path(__file__).resolve().parent.parent.parent
_BACKEND_DIR = _ROOT_DIR / "backend"

for _p in [str(_BACKEND_DIR), str(_ROOT_DIR)]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import pandas as pd
import seaborn as sns
import streamlit as st

from streamlit_app.config import SUSCEPTIBILITY_PALETTE
from streamlit_app.modules.data_manager import (
    load_real_benchmark_dataset,
    load_real_exposure_data,
    load_real_indeci_floods,
)
from streamlit_app.modules.database import log_audit_event
from streamlit_app.modules.ml_bridge import predict_dataset_susceptibility
from streamlit_app.modules.ui_helpers import (
    init_session_state,
    render_scientific_figure_card,
    render_scientific_table,
    ensure_dataset_loaded,
    render_sidebar_data_controls,
)

init_session_state()
render_sidebar_data_controls()
log_audit_event("DASHBOARD", "Consulta del Dashboard Ejecutivo", username=st.session_state.username, role=st.session_state.user_role)

col_d_title, col_d_portal = st.columns([3, 1])
with col_d_title:
    st.title("📊 Dashboard Ejecutivo de Susceptibilidad y Exposición a Inundaciones")
    st.caption("Visión panorámica nacional basada en datos de terreno del INDECI, UNOSAT y calibración hidrológica.")
with col_d_portal:
    st.write("")
    st.link_button(
        "🌐 Portal Gerencial (Angular)",
        url="http://localhost:4200",
        type="primary",
        use_container_width=True,
        help="Abrir la aplicación web ejecutiva en Angular (http://localhost:4200)",
    )
st.markdown("---")

df_benchmark = ensure_dataset_loaded()
df_floods = load_real_indeci_floods()
df_exposure = load_real_exposure_data()

# Filtro por Cuenca en la barra lateral
cuencas_disponibles = ["TODAS"] + sorted(df_benchmark["basin_name"].dropna().unique().tolist())
selected_basin = st.selectbox("Filtrar por Cuenca Hidrográfica:", cuencas_disponibles)

if selected_basin != "TODAS":
    df_active = df_benchmark[df_benchmark["basin_name"] == selected_basin].copy()
else:
    df_active = df_benchmark.copy()

# Cálculo de predicción rápida con el modelo ensamble
df_pred = predict_dataset_susceptibility(df_active)

# 1. KPIs Generales
kpi1, kpi2, kpi3, kpi4 = st.columns(4)
with kpi1:
    st.metric("Total Eventos INDECI Registrados", f"{len(df_floods):,}", "Histórico Oficial")
with kpi2:
    st.metric("Celdas Analizadas en la Cuenca", f"{len(df_active):,}", f"Área: {df_active['area_km2'].sum():,.0f} km²")
with kpi3:
    criticas = len(df_pred[df_pred["susceptibility_level"].isin(["MUY ALTO", "ALTO"])])
    pct_crit = (criticas / len(df_pred)) * 100.0 if len(df_pred) > 0 else 0
    st.metric("Zonas de Alta o Muy Alta Susceptibilidad", f"{criticas} celdas", f"{pct_crit:.1f}% del territorio")
with kpi4:
    st.metric("Provincias con Exposición Evaluada", f"{len(df_exposure)}", "Nivel Nacional (ADM2)")

st.markdown("---")

# 2. Gráfico 1: Distribución Territorial de Susceptibilidad (CENEPRED)
col_left, col_right = st.columns(2)

with col_left:
    level_counts = df_pred["susceptibility_level"].value_counts()
    order = ["MUY ALTO", "ALTO", "MODERADO", "BAJO", "MUY BAJO"]
    total_cells = len(df_pred)
    counts = [level_counts.get(lvl, 0) for lvl in order]

    # Filtrar solo cuñas con celdas (> 0) para evitar colisión de textos en cuñas de 0%
    active_data = [
        (lvl, level_counts.get(lvl, 0), SUSCEPTIBILITY_PALETTE[lvl.replace(" ", "_")])
        for lvl in order
        if level_counts.get(lvl, 0) > 0
    ]

    fig_pie, ax_pie = plt.subplots(figsize=(6.5, 4.3), dpi=200)

    if active_data:
        p_counts = [item[1] for item in active_data]
        p_colors = [item[2] for item in active_data]

        wedges, texts, autotexts = ax_pie.pie(
            p_counts,
            labels=None,  # Se trasladan a la leyenda para evitar superposiciones
            autopct=lambda val: f"{val:.1f}%" if val >= 2.0 else "",
            colors=p_colors,
            startangle=140,
            wedgeprops=dict(width=0.45, edgecolor="white", linewidth=1.8),
            pctdistance=0.72,
        )
        plt.setp(autotexts, size=9, weight="bold", color="white")

        # Total en el centro de la dona
        ax_pie.text(
            0, 0,
            f"{total_cells:,}\nCeldas",
            ha="center", va="center",
            fontsize=11, weight="bold", color="#1e293b"
        )

        # Leyenda estructurada completa (incluye niveles en 0% de forma informativa)
        legend_labels = [
            f"{lvl}: {level_counts.get(lvl, 0):,} ({level_counts.get(lvl, 0) / max(1, total_cells) * 100:.1f}%)"
            for lvl in order
        ]
        legend_handles = [
            mpatches.Patch(color=SUSCEPTIBILITY_PALETTE[lvl.replace(" ", "_")], label=lbl)
            for lvl, lbl in zip(order, legend_labels)
        ]
        ax_pie.legend(
            handles=legend_handles,
            loc="center left",
            bbox_to_anchor=(0.96, 0.5),
            frameon=True,
            fontsize=8,
            title="Niveles CENEPRED"
        )
    ax_pie.set_title("Distribución Normativa de Susceptibilidad (CENEPRED)", fontsize=10, weight="bold")

    render_scientific_figure_card(
        title="Proporción del Territorio por Nivel de Susceptibilidad",
        fig=fig_pie,
        explanation=(
            "La gráfica representa la proporción de unidades espaciales clasificadas bajo los cinco niveles normativos del CENEPRED. "
            "Las categorías 'Alto' y 'Muy Alto' representan sectores con alta acumulación de flujo, pendientes suaves (< 3°) y "
            "cercanía crítica a cauces principales (< 500 m), requiriendo medidas estructurales prioritarias."
        ),
        key_prefix="distribucion_susceptibilidad",
    )

with col_right:
    # Gráfico 2: Evolución temporal de eventos históricos de inundación (INDECI)
    year_counts = df_floods["year"].value_counts().sort_index()

    fig_hist, ax_hist = plt.subplots(figsize=(6, 4.5), dpi=200)
    sns.barplot(x=year_counts.index.astype(str), y=year_counts.values, ax=ax_hist, color="#0284c7")
    ax_hist.set_title("Ocurrencia Histórica de Inundaciones Registradas (INDECI)", fontsize=10, weight="bold")
    ax_hist.set_xlabel("Año del Evento", fontsize=8.5)
    ax_hist.set_ylabel("Número de Eventos de Emergencia", fontsize=8.5)
    ax_hist.grid(axis="y", linestyle="--", alpha=0.5)

    render_scientific_figure_card(
        title="Frecuencia Anual de Inundaciones Reportadas",
        fig=fig_hist,
        explanation=(
            "Muestra la concentración interanual de emergencias hidrometeorológicas. "
            "Los picos históricos se asocian de forma directa a la presencia de eventos El Niño y al Ciclón Yaku, "
            "que alteraron significativamente el régimen convectivo de la vertiente del Pacífico."
        ),
        key_prefix="evolucion_eventos_indeci",
    )

# 3. Tabla Resumen de Celdas Críticas
st.subheader("📋 Unidades Espaciales de Mayor Prioridad en la Cuenca")
cols_table = ["cell_id", "department", "province", "district", "basin_name", "elevation_m", "slope_deg", "twi", "dist_river_m", "susceptibility_prob", "susceptibility_level"]
df_criticas_table = df_pred[df_pred["susceptibility_level"].isin(["MUY ALTO", "ALTO"])][cols_table].sort_values(by="susceptibility_prob", ascending=False).head(15)

render_scientific_table(
    title="Top 15 Sectores con Mayor Probabilidad de Anegamiento",
    df=df_criticas_table,
    explanation=(
        "Tabla de celdas territoriales identificadas como zonas de alta prioridad de intervención. "
        "Se observa una fuerte correlación entre valores de TWI elevados (> 9.0), pendientes bajas (< 4°) y distancias menores a 300 m respecto a la red fluvial."
    ),
    key_prefix="top_celdas_criticas",
)

