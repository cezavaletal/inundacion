"""
Página 08: Inferencia Individual, Severidad en Tiempo Real y Explicabilidad SHAP Local
Fase 6 de Compendio Maestro / Fase 6 de CRISP-DM — SIPGI-IA
"""
from __future__ import annotations

import io
import json
import sys
from pathlib import Path

_ROOT_DIR = Path(__file__).resolve().parent.parent.parent
_BACKEND_DIR = _ROOT_DIR / "backend"

for _p in [str(_BACKEND_DIR), str(_ROOT_DIR)]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

import streamlit as st
import pandas as pd
import numpy as np

from streamlit_app.modules.ui_helpers import (
    init_session_state,
    render_kpi_card,
    render_scientific_table,
    ensure_dataset_loaded,
    render_sidebar_data_controls,
)
from streamlit_app.modules.database import log_audit_event
from streamlit_app.modules.data_manager import load_real_benchmark_dataset
from streamlit_app.modules.ml_bridge import load_models_registry
from app.services.inference_service import (
    PRESET_SCENARIOS,
    run_single_cell_inference,
)
from app.config import FEATURE_COLUMNS, PREDICTOR_VARIABLES

init_session_state()
render_sidebar_data_controls()
log_audit_event(
    "INFERENCIA_INDIVIDUAL",
    "Acceso al Módulo de Inferencia Individual y Severidad en Tiempo Real",
    username=st.session_state.username,
    role=st.session_state.user_role,
)

st.title("🔮 Fase 6: Módulo de Inferencia Individual, Severidad y Explicabilidad SHAP")
st.caption(
    "Fase 6 de CRISP-DM (Sistema de Soporte a la Decisión - DSS): Simulación puntual de celdas territoriales, "
    "cálculo de probabilidad de susceptibilidad con intervalos de confianza Bootstrap al 95% (pruebas estadísticas robustas), "
    "clasificación normativa CENEPRED (5 niveles), desglose explicativo local SHAP y recomendaciones operativas para INDECI."
)
st.markdown("---")

df_benchmark = ensure_dataset_loaded()
registry = load_models_registry()

champion_key = registry.get("champion_model_key", "RANDOM_FOREST") if registry else "RANDOM_FOREST"
models_keys = [m["model_key"] for m in registry.get("models", [])] if registry else ["RANDOM_FOREST", "HYBRID_RF_XGB", "XGBOOST", "LIGHTGBM"]
default_idx = models_keys.index(champion_key) if champion_key in models_keys else 0

# -----------------------------------------------------------------------------
# SECCIÓN 1: CONFIGURACIÓN DE INFERENCIA Y CARGA DE ESCENARIOS
# -----------------------------------------------------------------------------
st.subheader("🎯 Configuración del Modelo y Carga de Escenario")

top_col1, top_col2, top_col3 = st.columns([1.5, 1.2, 1.8])

with top_col1:
    sel_model = st.selectbox(
        "Modelo Predictor:",
        models_keys,
        index=default_idx,
        help="El Modelo Campeón validado por pruebas inferenciales de DeLong y McNemar viene seleccionado por defecto."
    )

with top_col2:
    sel_threshold = st.slider(
        "Umbral Operativo (τ):",
        min_value=0.10,
        max_value=0.90,
        value=0.50,
        step=0.05,
        help="τ < 0.50: Política Humanitaria (prioriza Recall / cero omisiones). τ > 0.50: Política Fiscal (reduce falsas alarmas)."
    )

with top_col3:
    preset_names = ["(Personalizado / Manual)"] + [f"{k} — {v['name']}" for k, v in PRESET_SCENARIOS.items()]
    sel_preset = st.selectbox("Cargar Escenario Emblemático:", preset_names, index=1)

# Diccionario base de valores de características
initial_features: Dict[str, float] = {}

if sel_preset != "(Personalizado / Manual)":
    chosen_key = sel_preset.split(" — ")[0]
    preset_data = PRESET_SCENARIOS[chosen_key]
    initial_features = preset_data["features"].copy()
    st.info(f"📍 **Escenario Activo:** `{preset_data['name']}` ({preset_data['basin']} — {preset_data['department']}). {preset_data['description']}")
else:
    # Cargar valores por defecto
    for v in PREDICTOR_VARIABLES:
        initial_features[v["name"]] = float(v.get("default_value", 10.0))

# Opción alternativa: Cargar celda del Benchmark
with st.expander("📂 Opcional: Cargar Parámetros desde una Celda Real del Benchmark Auditado"):
    cb_col1, cb_col2 = st.columns([2, 1])
    with cb_col1:
        basin_list = ["TODAS"] + sorted(df_benchmark["basin_name"].dropna().unique().tolist())
        filter_b = st.selectbox("Filtrar por Cuenca:", basin_list, key="cb_basin_filter")
    filtered_cells = df_benchmark if filter_b == "TODAS" else df_benchmark[df_benchmark["basin_name"] == filter_b]
    
    selected_cell_id = st.selectbox(
        "Seleccionar Celda ID:",
        filtered_cells["cell_id"].tolist()[:100],
        key="cb_cell_id"
    )
    if st.button("📥 Importar Parámetros de la Celda Seleccionada"):
        row = filtered_cells[filtered_cells["cell_id"] == selected_cell_id].iloc[0]
        for col in FEATURE_COLUMNS:
            if col in row:
                initial_features[col] = float(row[col])
        st.success(f"Cargados los 21 parámetros físicos de la celda `{selected_cell_id}`.")
        st.rerun()

st.markdown("---")

# -----------------------------------------------------------------------------
# SECCIÓN 2: FORMULARIO REACTIVO DE 21 CARACTERÍSTICAS EN 4 DIMENSIONES
# -----------------------------------------------------------------------------
st.subheader("⚙️ Parámetros Físicos, Climáticos y Territoriales de la Celda")

input_vals: Dict[str, float] = {}

tab_topo, tab_clima, tab_hidro, tab_terr = st.tabs([
    "⛰️ 1. Topografía y Relieve",
    "🌧️ 2. Clima e Hidrometeorología",
    "🌊 3. Hidrología y Red Fluvial",
    "🏘️ 4. Territorio y Cobertura",
])

with tab_topo:
    st.caption("Factores morfométricos derivados del Modelo Digital de Elevación (SRTM / Copernicus 30m)")
    tc1, tc2, tc3 = st.columns(3)
    with tc1:
        input_vals["elevation_m"] = st.number_input(
            "Elevación MDE (msnm):",
            min_value=-50.0,
            max_value=5500.0,
            value=float(initial_features.get("elevation_m", 25.0)),
            step=5.0,
            help="Cota topográfica respecto al nivel del mar."
        )
        input_vals["slope_deg"] = st.slider(
            "Pendiente del Terreno (°):",
            min_value=0.0,
            max_value=60.0,
            value=float(initial_features.get("slope_deg", 1.5)),
            step=0.2,
            help="Pendientes < 2° corresponden a llanuras inundables."
        )
    with tc2:
        input_vals["twi"] = st.slider(
            "Índice Topográfico de Humedad (TWI):",
            min_value=2.0,
            max_value=22.0,
            value=float(initial_features.get("twi", 13.5)),
            step=0.2,
            help="ln(a / tan β). Valores > 10 indican alta saturación hídrica."
        )
        input_vals["aspect_deg"] = st.slider(
            "Orientación / Aspecto (°):",
            min_value=0.0,
            max_value=360.0,
            value=float(initial_features.get("aspect_deg", 180.0)),
            step=5.0,
        )
    with tc3:
        input_vals["curvature"] = st.number_input(
            "Curvatura del Terreno (1/100m):",
            min_value=-2.0,
            max_value=2.0,
            value=float(initial_features.get("curvature", -0.05)),
            step=0.01,
            help="Valores negativos representan zonas cóncavas de acumulación."
        )
        input_vals["flow_accumulation_log"] = st.slider(
            "Acumulación de Flujo (ln celdas):",
            min_value=0.0,
            max_value=16.0,
            value=float(initial_features.get("flow_accumulation_log", 9.2)),
            step=0.2,
        )

with tab_clima:
    st.caption("Factores hidrometeorológicos y antecedentes de precipitación (SENAMHI / PISCO)")
    cc1, cc2, cc3 = st.columns(3)
    with cc1:
        input_vals["precip_max_24h_mm"] = st.slider(
            "Precipitación Máx. 24h (mm/día):",
            min_value=0.0,
            max_value=350.0,
            value=float(initial_features.get("precip_max_24h_mm", 120.0)),
            step=5.0,
            help="Lluvia acumulada en el día crítico del evento."
        )
        input_vals["precip_accum_mm"] = st.slider(
            "Precipitación Acumulada 72h (mm):",
            min_value=0.0,
            max_value=600.0,
            value=float(initial_features.get("precip_accum_mm", 210.0)),
            step=10.0,
        )
    with cc2:
        input_vals["precip_intensity_mm_h"] = st.slider(
            "Intensidad Pluvial Máx. (mm/h):",
            min_value=0.0,
            max_value=90.0,
            value=float(initial_features.get("precip_intensity_mm_h", 35.0)),
            step=2.0,
            help="Intensidad de precipitación para escorrentía superficial rápida."
        )
        input_vals["antecedent_precip_api_mm"] = st.slider(
            "Precipitación Antecedente API-15 (mm):",
            min_value=0.0,
            max_value=400.0,
            value=float(initial_features.get("antecedent_precip_api_mm", 110.0)),
            step=5.0,
            help="Índice de saturación previa del suelo en los 15 días anteriores."
        )
    with cc3:
        input_vals["seasonality_index"] = st.slider(
            "Índice de Estacionalidad Climática [0-1]:",
            min_value=0.0,
            max_value=1.0,
            value=float(initial_features.get("seasonality_index", 0.85)),
            step=0.05,
        )

with tab_hidro:
    st.caption("Parámetros de la red hidrográfica y distancia a fuentes hídricas (ANA / IGN)")
    hc1, hc2, hc3 = st.columns(3)
    with hc1:
        input_vals["dist_river_m"] = st.number_input(
            "Distancia al Río Principal (m):",
            min_value=0.0,
            max_value=10000.0,
            value=float(initial_features.get("dist_river_m", 90.0)),
            step=25.0,
            help="Distancia horizontal al cauce activo más cercano."
        )
        input_vals["dist_waterbody_m"] = st.number_input(
            "Distancia a Cuerpo de Agua (m):",
            min_value=0.0,
            max_value=10000.0,
            value=float(initial_features.get("dist_waterbody_m", 150.0)),
            step=25.0,
        )
    with hc2:
        input_vals["drainage_density_km_km2"] = st.slider(
            "Densidad de Drenaje (km/km²):",
            min_value=0.0,
            max_value=8.0,
            value=float(initial_features.get("drainage_density_km_km2", 2.6)),
            step=0.1,
        )
        input_vals["strahler_order"] = st.slider(
            "Orden de Corriente (Strahler):",
            min_value=1,
            max_value=7,
            value=int(initial_features.get("strahler_order", 5)),
            step=1,
        )
    with hc3:
        input_vals["basin_compactness_kc"] = st.slider(
            "Compacidad de Cuenca (Gravelius Kc):",
            min_value=1.0,
            max_value=3.0,
            value=float(initial_features.get("basin_compactness_kc", 1.45)),
            step=0.05,
            help="Kc cercano a 1.0 indica forma circular y mayor concentración de crecidas."
        )

with tab_terr:
    st.caption("Uso de suelo, geomorfología, infraestructura y densidad poblacional (IGN / INEI / INGEMMET)")
    mc1, mc2, mc3 = st.columns(3)
    with mc1:
        input_vals["lulc_runoff_coeff"] = st.slider(
            "Coeficiente de Escorrentía (C):",
            min_value=0.05,
            max_value=0.95,
            value=float(initial_features.get("lulc_runoff_coeff", 0.78)),
            step=0.02,
            help="C alto (asfalto/arcilla) acelera la escorrentía superficial."
        )
        input_vals["pop_density_hab_km2"] = st.number_input(
            "Densidad Poblacional (hab/km²):",
            min_value=0.0,
            max_value=5000.0,
            value=float(initial_features.get("pop_density_hab_km2", 380.0)),
            step=25.0,
        )
    with mc2:
        input_vals["urban_fraction"] = st.slider(
            "Fracción Urbana / Impermeable [0-1]:",
            min_value=0.0,
            max_value=1.0,
            value=float(initial_features.get("urban_fraction", 0.55)),
            step=0.05,
        )
        input_vals["infra_density_km_km2"] = st.slider(
            "Densidad Vial / Infraestructura (km/km²):",
            min_value=0.0,
            max_value=12.0,
            value=float(initial_features.get("infra_density_km_km2", 4.2)),
            step=0.2,
        )
    with mc3:
        input_vals["geomorph_suscept_index"] = st.slider(
            "Susceptibilidad Geomorfológica [1-5]:",
            min_value=1,
            max_value=5,
            value=int(initial_features.get("geomorph_suscept_index", 5)),
            step=1,
            help="1=Cresta rocosa estable; 5=Llanura de inundación / cono de deyección activo."
        )

st.markdown("---")

# -----------------------------------------------------------------------------
# SECCIÓN 3: EJECUCIÓN DE LA INFERENCIA EN TIEMPO REAL
# -----------------------------------------------------------------------------
btn_infer = st.button("🔮 Ejecutar Inferencia de Susceptibilidad y Severidad", type="primary", use_container_width=True)

if btn_infer:
    with st.spinner("Procesando inferencia probabilística, pruebas estadísticas y descomposición SHAP..."):
        try:
            infer_result = run_single_cell_inference(
                features=input_vals,
                model_key=sel_model,
                threshold=sel_threshold,
            )
            st.session_state["infer_result"] = infer_result
            log_audit_event(
                "INFERENCIA_INDIVIDUAL",
                f"Inferencia ejecutada con {sel_model}: P={infer_result['probability_percentage']}% ({infer_result['cenepred']['label']})",
                username=st.session_state.username,
                role=st.session_state.user_role,
                resource_id=f"INFER-{infer_result['cenepred']['key']}"
            )
        except Exception as e:
            st.error(f"Error al ejecutar inferencia individual: {e}")

res = st.session_state.get("infer_result")

if res:
    st.markdown("---")
    cen = res["cenepred"]
    unc = res["uncertainty"]
    p_pct = res["probability_percentage"]
    sev = res["severity_score"]
    proto = res["indeci_protocol"]
    figs = res.get("figures", {})

    # Banner Principal de Severidad CENEPRED
    st.markdown(
        f"""
        <div style="background-color: {cen['color_hex']}22; border-left: 6px solid {cen['color_hex']}; padding: 16px 20px; border-radius: 6px; margin-bottom: 20px;">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <div>
                    <span style="font-size: 1.1rem; font-weight: 800; color: {cen['color_hex']};">CLASIFICACIÓN NORMATIVA CENEPRED: NIVEL {cen['level']} — {cen['label'].upper()}</span>
                    <p style="margin: 4px 0 0 0; font-size: 0.95rem; color: #334155;">
                        <b>Modelo Activo:</b> {res['model_key']} {'🏆 (Campeón)' if res['is_champion'] else ''} &nbsp;|&nbsp; 
                        <b>Decisión a τ = {res['decision_threshold']:.2f}:</b> <span style="font-weight: 700;">{res['decision_label']}</span>
                    </p>
                </div>
                <div style="text-align: right;">
                    <span style="font-size: 2.2rem; font-weight: 900; color: {cen['color_hex']};">{p_pct:.1f}%</span><br>
                    <span style="font-size: 0.78rem; color: #64748b;">Probabilidad de Susceptibilidad</span>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    # Métricas Robustas (Bootstrap IC 95% e Incertidumbre)
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Probabilidad Estimada", f"{res['probability']:.4f}", f"{p_pct:.1f}% de riesgo de inundación")
    with k2:
        render_kpi_card("IC 95% Bootstrap", unc["ci_95_label"], f"Error estándar: ±{unc['std_error']:.4f}")
    with k3:
        render_kpi_card("Score de Severidad", f"{sev:.1f} / 100", f"Riesgo ponderado: {cen['severity_tag']}")
    with k4:
        render_kpi_card("Cota de Evacuación Segura", f"≥ {proto['safe_zone_elevation_m']:.0f} msnm", "Punto seguro sugerido INDECI")

    st.markdown("---")

    # -------------------------------------------------------------------------
    # SECCIÓN 4: EXPLICABILIDAD SHAP LOCAL Y DESCOMPOSICIÓN DE FACTORES
    # -------------------------------------------------------------------------
    st.subheader("🧠 Explicabilidad Local SHAP: Desglose de Factores Desencadenantes vs. Atenuantes")
    st.write(
        "Se descompone exactamente la predicción probabilística mediante valores aditivos de Shapley (TreeSHAP). "
        "Las barras rojas representan los factores físicos que empujaron el riesgo hacia arriba, mientras que las "
        "barras azules corresponden a los factores de resguardo natural que amortiguaron la susceptibilidad."
    )

    if figs.get("waterfall_300dpi"):
        st.image(figs["waterfall_300dpi"], use_container_width=True)
        
        c_dl1, c_dl2, _ = st.columns([1.3, 1.6, 2])
        with c_dl1:
            st.download_button(
                "💾 Guardar SHAP (PNG 300 DPI)",
                data=figs["waterfall_300dpi"],
                file_name=f"inferencia_shap_{cen['key'].lower()}_300dpi.png",
                mime="image/png",
                key="btn_dl_shap_infer_300",
            )
        with c_dl2:
            st.download_button(
                "🔬 Guardar SHAP (PNG 600 DPI Científico)",
                data=figs["waterfall_600dpi"],
                file_name=f"inferencia_shap_{cen['key'].lower()}_600dpi.png",
                mime="image/png",
                key="btn_dl_shap_infer_600",
                help="Calidad editorial 600 DPI para expedientes de peritaje o publicaciones científicas."
            )

    col_t, col_m = st.columns(2)
    with col_t:
        st.markdown("#### 🚨 Factores Desencadenantes Principales (+)")
        triggers = res["shap"]["top_triggering_factors"]
        if triggers:
            df_trig = pd.DataFrame([
                {
                    "Variable Física": t["label"],
                    "Valor en la Celda": f"{t['feature_val']} {t['unit']}",
                    "Aporte SHAP (φ)": f"+{t['shap_val']:.4f}",
                    "Dimensión": t["category"],
                }
                for t in triggers
            ])
            st.dataframe(df_trig, use_container_width=True, hide_index=True)
        else:
            st.info("No se identificaron factores desencadenantes críticos en esta celda.")

    with col_m:
        st.markdown("#### 🛡️ Factores Atenuantes / Protectores (-)")
        mitigators = res["shap"]["top_mitigating_factors"]
        if mitigators:
            df_mit = pd.DataFrame([
                {
                    "Variable Física": m["label"],
                    "Valor en la Celda": f"{m['feature_val']} {m['unit']}",
                    "Aporte SHAP (φ)": f"{m['shap_val']:.4f}",
                    "Dimensión": m["category"],
                }
                for m in mitigators
            ])
            st.dataframe(df_mit, use_container_width=True, hide_index=True)
        else:
            st.info("No se identificaron factores atenuantes significativos.")

    st.markdown("---")

    # -------------------------------------------------------------------------
    # SECCIÓN 5: PROTOCOLO OPERATIVO INDECI / SINAGERD Y EXPORTACIÓN
    # -------------------------------------------------------------------------
    st.subheader("📋 Directiva Operativa de Campo y Protocolo INDECI / SINAGERD")
    
    st.markdown(f"### {proto['alert_level']}")
    st.write(f"**Directiva Principal:** {proto['operational_directive']}")

    p_col1, p_col2 = st.columns(2)
    with p_col1:
        st.warning(f"🏃 **Acción de Evacuación y Refugio:**\n\n{proto['evacuation_action']}")
        st.info(f"📍 **Cota Mínima de Seguridad Sugerida:**\n\nLas cuadrillas deben guiar a la población hacia sectores con cota topográfica **≥ {proto['safe_zone_elevation_m']:.0f} msnm**.")
    with p_col2:
        st.error(f"🚜 **Medidas de Ingeniería y Protección Civil:**\n\n{proto['engineering_measures']}")
        st.info(f"🔎 **Diagnóstico Técnico de Campo:**\n\n{proto['field_guidance']}")

    st.markdown("---")
    st.subheader("📥 Exportación de la Ficha Técnica de Inferencia")
    
    # Preparar buffer Excel de la Ficha de Inferencia
    df_export_full = pd.DataFrame(res["shap"]["full_breakdown"])
    buf_infer_xlsx = io.BytesIO()
    with pd.ExcelWriter(buf_infer_xlsx, engine="openpyxl") as writer:
        df_export_full.to_excel(writer, index=False, sheet_name="SHAP_Local")
        pd.DataFrame([{
            "Parametro": "Probabilidad", "Valor": res["probability"]
        }, {
            "Parametro": "Nivel CENEPRED", "Valor": cen["label"]
        }, {
            "Parametro": "IC 95% Inferior", "Valor": unc["ci_95_lower"]
        }, {
            "Parametro": "IC 95% Superior", "Valor": unc["ci_95_upper"]
        }, {
            "Parametro": "Score Severidad", "Valor": sev
        }, {
            "Parametro": "Modelo", "Valor": res["model_key"]
        }, {
            "Parametro": "Timestamp UTC", "Valor": res["timestamp_utc"]
        }]).to_excel(writer, index=False, sheet_name="Resumen_Inferencia")
    buf_infer_xlsx.seek(0)

    e_col1, e_col2 = st.columns([1.5, 2.5])
    with e_col1:
        st.download_button(
            "📗 Descargar Ficha de Inferencia en Excel (.xlsx)",
            data=buf_infer_xlsx,
            file_name=f"ficha_inferencia_{res['model_key']}_{cen['key'].lower()}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
            key="dl_infer_xlsx",
        )
    with e_col2:
        st.download_button(
            "📄 Exportar Resumen en JSON Estructurado",
            data=json.dumps({k: v for k, v in res.items() if k != "figures"}, indent=2),
            file_name=f"ficha_inferencia_{res['model_key']}_{cen['key'].lower()}.json",
            mime="application/json",
            use_container_width=True,
            key="dl_infer_json",
        )

