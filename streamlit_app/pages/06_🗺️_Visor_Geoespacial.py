"""
Página 06: Visor Geoespacial Cartográfico Interactivo (Folium)
Fase 6 de CRISP-DM
"""
from __future__ import annotations

import sys
from pathlib import Path

_ROOT_DIR = Path(__file__).resolve().parent.parent.parent
_BACKEND_DIR = _ROOT_DIR / "backend"

for _p in [str(_BACKEND_DIR), str(_ROOT_DIR)]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

import folium
from folium import LayerControl
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

from streamlit_app.config import CARTO_API_KEY, SUSCEPTIBILITY_PALETTE
from streamlit_app.modules.data_manager import (
    load_real_benchmark_dataset,
    load_real_indeci_floods,
)
from streamlit_app.modules.database import log_audit_event
from streamlit_app.modules.ml_bridge import predict_dataset_susceptibility
from streamlit_app.modules.ui_helpers import (
    init_session_state,
    render_scientific_table,
    ensure_dataset_loaded,
    render_sidebar_data_controls,
)

init_session_state()
log_audit_event("VISOR_GEOESPACIAL", "Consulta de Cartografía y Capas Geoespaciales", username=st.session_state.username, role=st.session_state.user_role)

st.title("🗺️ Visor Geoespacial Cartográfico Interactivo")
st.caption("Fase 6 CRISP-DM: Mapeo de susceptibilidad por IA, verdad de terreno INDECI y huella satelital UNOSAT 2023.")
st.markdown("---")

df_benchmark = ensure_dataset_loaded()
df_floods = load_real_indeci_floods()

# Barra lateral de filtros cartográficos dinámicos
with st.sidebar:
    render_sidebar_data_controls()
    st.markdown("### 🛠️ Filtros de Capas y Ámbito")
    
    # 1. Filtro de Cuenca Hidrográfica
    cuencas = ["TODAS"] + sorted(df_benchmark["basin_name"].dropna().unique().tolist())
    sel_cuenca = st.selectbox("Cuenca Hidrográfica:", cuencas)

    # 2. Filtro de Niveles Normativos CENEPRED
    niveles_opciones = ["MUY ALTO", "ALTO", "MODERADO", "BAJO", "MUY BAJO"]
    sel_niveles = st.multiselect(
        "Niveles de Susceptibilidad:",
        niveles_opciones,
        default=["MUY ALTO", "ALTO", "MODERADO"]
    )

    # 3. Filtro fino de probabilidad
    min_prob = st.slider("Probabilidad Mínima de Anegamiento:", 0.0, 1.0, 0.40, 0.05)

    st.divider()
    st.markdown("### 👁️ Visibilidad de Capas")
    show_pred_grid = st.checkbox("Grilla de Predicción IA", value=True)
    show_indeci_points = st.checkbox("Eventos Históricos INDECI / SINPAD", value=True)
    show_unosat_truth = st.checkbox("Huella Satelital UNOSAT 2023 (Sentinel-2)", value=(sel_cuenca in ["TODAS", "Cuenca del Río Piura", "Cuenca La Leche - Motupe"]))

# ==============================================================================
# PROCESAMIENTO Y FILTRADO ESPACIAL DINÁMICO
# ==============================================================================

# Filtrado de predicciones de IA
if sel_cuenca != "TODAS":
    df_cuenca = df_benchmark[df_benchmark["basin_name"] == sel_cuenca].copy()
else:
    df_cuenca = df_benchmark.copy()

df_pred = predict_dataset_susceptibility(df_cuenca)
df_display = df_pred[
    (df_pred["susceptibility_prob"] >= min_prob) &
    (df_pred["susceptibility_level"].isin(sel_niveles))
]

# Filtrado geográfico de eventos INDECI dentro del ámbito de la cuenca
if sel_cuenca != "TODAS" and len(df_cuenca) > 0:
    min_lat, max_lat = float(df_cuenca["center_lat"].min()), float(df_cuenca["center_lat"].max())
    min_lon, max_lon = float(df_cuenca["center_lon"].min()), float(df_cuenca["center_lon"].max())
    df_floods_filtered = df_floods[
        (df_floods["latitude"] >= min_lat - 0.20) & (df_floods["latitude"] <= max_lat + 0.20) &
        (df_floods["longitude"] >= min_lon - 0.20) & (df_floods["longitude"] <= max_lon + 0.20)
    ]
else:
    df_floods_filtered = df_floods.sample(n=min(300, len(df_floods)), random_state=42)

# ==============================================================================
# TARJETAS DE INFORMACIÓN ÚTIL (DSS: Soporte a la Decisión)
# ==============================================================================
st.markdown("#### 📊 Métricas Operacionales del Territorio Filtrado")
kpi_c1, kpi_c2, kpi_c3, kpi_c4 = st.columns(4)

total_area_km2 = df_display["area_km2"].sum() if len(df_display) > 0 else 0
pop_expuesta = (df_display["pop_density_hab_km2"] * df_display["area_km2"]).sum() if len(df_display) > 0 else 0
dist_rio_media = df_display["dist_river_m"].mean() if len(df_display) > 0 else 0

with kpi_c1:
    st.metric("Celdas en Riesgo Crítico", f"{len(df_display)}", f"Área: {total_area_km2:,.0f} km²")
with kpi_c2:
    st.metric("Población Estimada Expuesta", f"{int(pop_expuesta):,} hab.", "En celdas seleccionadas")
with kpi_c3:
    st.metric("Distancia Promedio a Cauce", f"{dist_rio_media:,.0f} m", "Proximidad al río")
with kpi_c4:
    st.metric("Eventos Históricos Confirmados", f"{len(df_floods_filtered):,}", f"INDECI ({sel_cuenca})")

# Centro y Zoom del mapa adaptado a los filtros
if len(df_display) > 0:
    center_lat = float(df_display["center_lat"].mean())
    center_lon = float(df_display["center_lon"].mean())
    zoom_level = 9 if sel_cuenca != "TODAS" else 7
else:
    center_lat, center_lon = -7.5, -78.0
    zoom_level = 7

# ==============================================================================
# CONSTRUCCIÓN DEL MAPA FOLIUM
# ==============================================================================
m = folium.Map(
    location=[center_lat, center_lon],
    zoom_start=zoom_level,
    tiles=None
)

# Capas Base con la API Key oficial de CARTO
folium.TileLayer(
    tiles=f"https://{{s}}.basemaps.cartocdn.com/light_all/{{z}}/{{x}}/{{y}}.png?key={CARTO_API_KEY}",
    attr="&copy; <a href='https://www.openstreetmap.org/copyright'>OpenStreetMap</a> contributors &copy; <a href='https://carto.com/attributions'>CARTO</a>",
    name="CartoDB Positron (Claro - Por defecto)",
    subdomains="abcd",
    control=True
).add_to(m)

folium.TileLayer(
    tiles=f"https://{{s}}.basemaps.cartocdn.com/dark_all/{{z}}/{{x}}/{{y}}.png?key={CARTO_API_KEY}",
    attr="&copy; <a href='https://www.openstreetmap.org/copyright'>OpenStreetMap</a> contributors &copy; <a href='https://carto.com/attributions'>CARTO</a>",
    name="CartoDB Dark Matter (Oscuro)",
    subdomains="abcd",
    control=True
).add_to(m)

folium.TileLayer(
    tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
    attr="Esri World Imagery",
    name="Vista Satelital (Esri)",
    control=True
).add_to(m)

folium.TileLayer(
    tiles="OpenStreetMap",
    name="Mapa Callejero (OpenStreetMap)",
    control=True
).add_to(m)

# 1. Capa Grilla de Predicción de IA
if show_pred_grid and len(df_display) > 0:
    fg_pred = folium.FeatureGroup(name="Predicción IA (Niveles CENEPRED)")
    sample_render = df_display.head(450)
    for _, row in sample_render.iterrows():
        popup_html = f"""
        <div style="font-family: sans-serif; font-size: 11.5px; line-height: 1.4; min-width: 200px;">
            <b style="font-size: 13px; color: #0f172a;">Sector: {row['district']}</b><br>
            <span style="color: #64748b;">Prov. {row['province']}, {row['department']}</span>
            <hr style="margin: 6px 0; border: none; border-top: 1px solid #e2e8f0;">
            <b>Nivel:</b> <span style="background-color: {row['susceptibility_color']}; color: white; padding: 2px 6px; border-radius: 4px; font-weight: bold;">{row['susceptibility_level']}</span><br>
            <b>Probabilidad de Inundación:</b> {row['susceptibility_prob'] * 100:.1f}%<br>
            <b>Índice TWI:</b> {row['twi']:.2f} (Humedad topográfica)<br>
            <b>Pendiente:</b> {row['slope_deg']:.1f}°<br>
            <b>Lluvia Máx. 24h:</b> {row['precip_max_24h_mm']:.1f} mm<br>
            <b>Distancia al Río:</b> {row['dist_river_m']:.0f} m<br>
            <b>Población Expuesta:</b> ~{int(row['pop_density_hab_km2'] * row['area_km2']):,} hab.
        </div>
        """
        folium.CircleMarker(
            location=[float(row["center_lat"]), float(row["center_lon"])],
            radius=7,
            color=row["susceptibility_color"],
            fill=True,
            fill_color=row["susceptibility_color"],
            fill_opacity=0.82,
            popup=folium.Popup(popup_html, max_width=280)
        ).add_to(fg_pred)
    fg_pred.add_to(m)

# 2. Capa de Eventos Históricos INDECI
if show_indeci_points and len(df_floods_filtered) > 0:
    fg_indeci = folium.FeatureGroup(name="Eventos Históricos Confirmados (INDECI)")
    sample_indeci = df_floods_filtered.head(300)
    for _, row in sample_indeci.iterrows():
        popup_indeci = f"""
        <div style="font-family: sans-serif; font-size: 11.5px; line-height: 1.4; min-width: 200px;">
            <b style="font-size: 12.5px; color: #1e3a8a;">Emergencia Real: {row.get('event_name', 'Inundación')}</b>
            <hr style="margin: 5px 0; border: none; border-top: 1px solid #cbd5e1;">
            <b>Año del Evento:</b> {row.get('year')}<br>
            <b>Personas Afectadas / Damnificadas:</b> {row.get('figure', 'No especificado')}<br>
            <b>Ubicación:</b> {row.get('locations_name', '')}
        </div>
        """
        folium.CircleMarker(
            location=[float(row["latitude"]), float(row["longitude"])],
            radius=4,
            color="#1e1b4b",
            fill=True,
            fill_color="#2563eb",
            fill_opacity=0.70,
            popup=folium.Popup(popup_indeci, max_width=260)
        ).add_to(fg_indeci)
    fg_indeci.add_to(m)

# 3. Capa de Verdad Satelital UNOSAT (Piura y Lambayeque 2023)
if show_unosat_truth:
    fg_unosat = folium.FeatureGroup(name="Huella Satelital UNOSAT 2023 (Sentinel-2)")
    piura_zones = [
        {"name": "Sector Catacaos - Llanura Aluvial Inundada", "bounds": [[-5.32, -80.72], [-5.24, -80.64]], "area": "34.5 km² anegados"},
        {"name": "Sector Cura Mori - Desborde Río Piura", "bounds": [[-5.39, -80.70], [-5.31, -80.63]], "area": "28.1 km² anegados"},
        {"name": "Sector Tambogrande - Cuenca Media", "bounds": [[-4.98, -80.40], [-4.91, -80.32]], "area": "19.3 km² anegados"},
        {"name": "Valle La Leche - Motupe (Lambayeque)", "bounds": [[-6.52, -79.92], [-6.44, -79.82]], "area": "22.8 km² anegados"},
    ]
    for pz in piura_zones:
        folium.Rectangle(
            bounds=pz["bounds"],
            color="#0284c7",
            fill=True,
            fill_color="#38bdf8",
            fill_opacity=0.45,
            popup=f"<b>UNOSAT Sentinel-2 (Yaku 2023):</b><br>{pz['name']}<br><i>{pz['area']}</i>"
        ).add_to(fg_unosat)
    fg_unosat.add_to(m)

LayerControl().add_to(m)

# Renderizado interactivo del mapa
st_folium(m, width="100%", height=550)

# Leyenda Cartográfica Explicativa
st.markdown("### 🎨 Leyenda Cartográfica Normativa y Simbología")
col_l1, col_l2, col_l3, col_l4, col_l5 = st.columns(5)
with col_l1:
    st.markdown("🔴 **Muy Alto** (Prob >= 80%)")
with col_l2:
    st.markdown("🟠 **Alto** (Prob 60% - 79%)")
with col_l3:
    st.markdown("🟡 **Moderado** (Prob 40% - 59%)")
with col_l4:
    st.markdown("🔵 **Emergencia Real INDECI**")
with col_l5:
    st.markdown("🟦 **Huella Satélite UNOSAT**")

st.markdown("---")

# Tabla de Celdas Filtradas en Pantalla
cols_table = [
    "cell_id", "department", "province", "district", "basin_name",
    "susceptibility_prob", "susceptibility_level", "dist_river_m", "slope_deg", "twi", "precip_max_24h_mm"
]
render_scientific_table(
    title=f"Unidades Territoriales Críticas Seleccionadas ({len(df_display)} celdas coincidentes)",
    df=df_display[cols_table].sort_values(by="susceptibility_prob", ascending=False).head(25),
    explanation=(
        "La tabla refleja de forma priorizada los sectores que superan los umbrales de riesgo configurados. "
        "Permite a las autoridades provinciales y distritales focalizar acciones de alerta temprana, reubicación preventiva "
        "y refuerzo de fajas marginales antes del inicio de la temporada de precipitaciones extraordinarias."
    ),
    key_prefix="tabla_celdas_mapa_filtradas"
)

st.markdown("---")
bot_rep_c1, bot_rep_c2 = st.columns([2.5, 1.5])
with bot_rep_c1:
    st.info("💡 **Mapeo territorial completado:** Procede al generador oficial de reportes tripartitos (PDF Ejecutivo, Word Técnico a 600 DPI y Excel de celdas).")
with bot_rep_c2:
    if st.button("🚀 Ir al Siguiente Paso: Generador de Reportes (07) ➡️", type="primary", use_container_width=True, key="btn_next_step_reports"):
        st.switch_page("pages/07_📑_Generador_Reportes.py")
