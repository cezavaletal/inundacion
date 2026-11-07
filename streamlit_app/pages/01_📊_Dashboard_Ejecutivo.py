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
)

init_session_state()
log_audit_event("DASHBOARD", "Consulta del Dashboard Ejecutivo", username=st.session_state.username, role=st.session_state.user_role)

st.title("📊 Dashboard Ejecutivo de Susceptibilidad y Exposición a Inundaciones")
st.caption("Visión panorámica nacional basada en datos de terreno del INDECI, UNOSAT y calibración hidrológica.")
st.markdown("---")

df_benchmark = load_real_benchmark_dataset()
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
    counts = [level_counts.get(lvl, 0) for lvl in order]
    colors = [SUSCEPTIBILITY_PALETTE[lvl.replace(" ", "_")] for lvl in order]

    fig_pie, ax_pie = plt.subplots(figsize=(6, 4.5), dpi=200)
    wedges, texts, autotexts = ax_pie.pie(
        counts,
        labels=order,
        autopct="%1.1f%%",
        colors=colors,
        startangle=140,
        wedgeprops=dict(width=0.45, edgecolor="white", linewidth=1.5),
        pctdistance=0.75,
    )
    plt.setp(autotexts, size=8.5, weight="bold")
    plt.setp(texts, size=8.5)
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

