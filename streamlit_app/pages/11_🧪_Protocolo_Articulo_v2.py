"""
Página 11: Protocolo Científico v2 para el artículo.

Ejecuta el motor `app.ml.research_protocol_v2` (CV espacial anidada con buffer, Out-of-Time estricto,
transferencia multicuenca y sensibilidad al muestreo negativo) y entrega los parámetros de entrenamiento,
validación cruzada e hiperparámetros listos para la redacción del artículo.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

_ROOT_DIR = Path(__file__).resolve().parent.parent.parent
_BACKEND_DIR = _ROOT_DIR / "backend"
for _p in [str(_BACKEND_DIR), str(_ROOT_DIR)]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

from app.ml.research_protocol_v2 import (
    MODEL_LABELS,
    MODEL_ORDER,
    ProtocolConfig,
    build_methods_markdown,
    build_tables,
    export_results,
    load_named_dataset,
    results_to_excel_bytes,
    results_to_json_str,
    run_research_protocol,
)
from streamlit_app.modules.database import log_audit_event
from streamlit_app.modules.ui_helpers import (
    init_session_state,
    render_scientific_figure_card,
    render_sidebar_data_controls,
)

RUNS_DIR = _BACKEND_DIR / "artifacts" / "research_v2"
COLORS = {"RULE_BASELINE": "#7f7f7f", "RANDOM_FOREST": "#2ca02c", "XGBOOST": "#d62728",
          "LIGHTGBM": "#1f77b4", "HYBRID_RF_XGB": "#9467bd", "HYBRID_CNN_LSTM": "#ff7f0e"}

init_session_state()
render_sidebar_data_controls()
log_audit_event("PROTOCOLO_V2", "Acceso al Protocolo Científico v2", username=st.session_state.username,
                role=st.session_state.user_role)

st.title("🧪 Protocolo Científico v2 — Evidencia para el Artículo")
st.caption("CV espacial anidada con buffer · Out-of-Time estricto · Transferencia multicuenca · "
           "Efecto techo por muestreo negativo · Calibración · DeLong/McNemar con Holm")

with st.expander("¿Qué resuelve esta versión frente al motor v1?", expanded=False):
    st.markdown(
        """
| Aspecto | Motor v1 (páginas 03–04) | Motor v2 (esta página) |
|---|---|---|
| Validación espacial | Holdout por columnas de grilla (0–6 / 7–9) | **CV anidada leave-one-block-out** con predicciones OOF de todas las celdas |
| Buffer de exclusión | Definido pero no usado en el entrenamiento | Aplicado en los bucles externo **e** interno, con el conteo de celdas excluidas |
| Optuna | Bloques internos sin buffer; Nested CV con hiperparámetros fijos | TPE dentro de cada pliegue externo, sin ver el bloque de prueba |
| Out-of-Time | Entrenado con todos los años (incluye 2023–2025) | Preprocesamiento, ajuste y entrenamiento **solo con años ≤ corte** |
| Transferencia | No evaluada | Dejar fuera una vertiente o una cuenca |
| Muestreo negativo | Comparación entre datasets distintos | Mismos positivos con negativos fáciles / aleatorios / difíciles |
| Calibración | Brier | Brier + Murphy, ECE/MCE, pendiente e intercepto |
| Comparaciones múltiples | Sin corrección | **Holm** por familia de pruebas |
| Salida | Registro JSON | Excel con 17 tablas + anexo metodológico en Markdown |
"""
    )

# =============================================================================
# 1. Fuente de datos
# =============================================================================
st.subheader("1. Conjunto de datos")
sources = {
    "Semilla multicuenca del artículo (800 celdas, 10 cuencas, 2017–2025)": "seed",
    "Benchmark calibrado (2 000 celdas, 5 cuencas, 2025–2026)": "benchmark",
}
if st.session_state.get("custom_dataset") is not None:
    sources = {"Dataset activo de la sesión": "session", **sources}
src_label = st.radio("Fuente:", list(sources), horizontal=False)
src = sources[src_label]

if src == "session":
    df_src = st.session_state.custom_dataset.copy()
    meta = st.session_state.get("custom_metadata") or {}
    ds_name = meta.get("file_name", "dataset_sesion")
    origin = str(df_src["data_origin"].iloc[0]) if "data_origin" in df_src.columns else "DESCONOCIDO"
else:
    df_src, origin, ds_name = load_named_dataset(src)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Celdas", f"{len(df_src):,}")
c2.metric("Cuencas", df_src["basin_name"].nunique() if "basin_name" in df_src.columns else "—")
c3.metric("Bloques espaciales", df_src["spatial_block"].nunique() if "spatial_block" in df_src.columns else "—")
years = sorted(df_src["obs_year"].astype(int).unique().tolist()) if "obs_year" in df_src.columns else []
c4.metric("Años", f"{years[0]}–{years[-1]}" if years else "—")
if str(origin).upper().startswith("SEED"):
    st.warning(f"Origen `{origin}`: datos calibrados sintéticos. Los resultados validan el protocolo; "
               "no deben presentarse como desempeño observado sobre inventarios reales.")
else:
    st.info(f"Origen declarado: `{origin}`.")

# =============================================================================
# 2. Configuración del protocolo
# =============================================================================
st.subheader("2. Configuración del protocolo")
with st.form("protocol_cfg"):
    a, b, c = st.columns(3)
    with a:
        st.markdown("**Optimización y validación**")
        n_trials = st.slider("Ensayos Optuna por modelo y pliegue", 2, 60, 15)
        buffer_km = st.number_input("Buffer de exclusión (km)", 0.0, 20.0, 1.67, 0.01)
        n_boot = st.select_slider("Réplicas Bootstrap", [100, 200, 500, 1000, 2000], value=1000)
        seed = st.number_input("Semilla", 0, 10_000, 42)
    with b:
        st.markdown("**Umbrales y Out-of-Time**")
        thr = st.slider("Umbral de decisión (modelos de IA)", 0.10, 0.90, 0.50, 0.01)
        ahp_thr = st.slider("Umbral de decisión (AHP)", 0.10, 0.90, 0.52, 0.01)
        if len(years) >= 2:
            oot_train = st.selectbox("Entrenar con años ≤", years[:-1], index=min(2, len(years) - 2))
            later = [y for y in years if y > oot_train]
            oot_test = st.selectbox("Probar con años ≥", later, index=min(1, len(later) - 1))
        else:
            oot_train, oot_test = None, None
            st.caption("Un solo año disponible: el experimento Out-of-Time se omitirá.")
    with c:
        st.markdown("**Experimentos y modelos**")
        run_e1 = st.checkbox("E1 · CV espacial anidada", True)
        run_e2 = st.checkbox("E2 · Out-of-Time", len(years) >= 2)
        run_e3 = st.checkbox("E3 · Transferencia multicuenca", True)
        run_e4 = st.checkbox("E4 · Muestreo negativo", True)
        use_cnn = st.checkbox("Incluir 2D-CNN+LSTM (más lento)", True)
        cnn_epochs = st.number_input("Épocas 2D-CNN+LSTM", 5, 200, 42)
    submitted = st.form_submit_button("🚀 Ejecutar protocolo v2", type="primary", use_container_width=True)

if submitted:
    cfg = ProtocolConfig(
        seed=int(seed), buffer_deg=round(buffer_km / 111.32, 5), n_optuna_trials=int(n_trials),
        n_bootstraps=int(n_boot), decision_threshold=float(thr), ahp_threshold=float(ahp_thr),
        oot_train_max_year=oot_train, oot_test_min_year=oot_test, include_cnn_lstm=use_cnn,
        cnn_epochs=int(cnn_epochs), run_spatial_cv=run_e1, run_out_of_time=run_e2 and oot_train is not None,
        run_transfer=run_e3, run_negative_sampling=run_e4,
    )
    bar = st.progress(0.0)
    status = st.empty()
    t0 = time.time()

    def _prog(frac: float, msg: str) -> None:
        bar.progress(min(1.0, max(0.0, frac)))
        status.markdown(f"⏱️ `{100 * frac:5.1f} %` · {msg} · {time.time() - t0:,.0f} s")

    try:
        res = run_research_protocol(df_src, cfg, data_origin=origin, dataset_name=ds_name, progress=_prog)
        paths = export_results(res, RUNS_DIR / res["run_id"])
        st.session_state.protocol_v2_results = res
        status.success(f"Protocolo completado en {res['runtime_seconds']:,.0f} s. Resultados guardados en "
                       f"`{paths['xlsx'].parent}`.")
        log_audit_event("PROTOCOLO_V2", f"Protocolo v2 ejecutado: {res['run_id']} sobre {ds_name}",
                        username=st.session_state.username, role=st.session_state.user_role)
    except Exception as err:  # pragma: no cover - feedback al usuario
        status.error(f"Error durante el protocolo: {err}")
        st.exception(err)

# Cargar una corrida previa
previous = sorted([p for p in RUNS_DIR.glob("PROT2-*/protocolo_v2_resultados.json")], reverse=True) if RUNS_DIR.exists() else []
if previous:
    with st.expander(f"📂 Abrir una corrida guardada ({len(previous)})"):
        pick = st.selectbox("Corrida:", previous, format_func=lambda p: p.parent.name)
        if st.button("Cargar corrida"):
            st.session_state.protocol_v2_results = json.loads(Path(pick).read_text(encoding="utf-8"))
            st.rerun()

res = st.session_state.get("protocol_v2_results")
if not res:
    st.info("Configura el protocolo y pulsa **Ejecutar protocolo v2**, o abre una corrida guardada. "
            "Con 15 ensayos, 1 000 réplicas y la red 2D-CNN+LSTM, la semilla de 800 celdas tarda varios minutos.")
    st.stop()

# =============================================================================
# 3. Resultados
# =============================================================================
st.divider()
st.subheader(f"3. Resultados · `{res['run_id']}` · {res['dataset']['name']} ({res['dataset']['data_origin']})")
tables = build_tables(res)
exps = res["experiments"]


def _show(key: str, caption: str = "") -> None:
    if key in tables:
        if caption:
            st.caption(caption)
        st.dataframe(tables[key], use_container_width=True, hide_index=True)


tabs = st.tabs(["⚙️ Protocolo e hiperparámetros", "🧭 E1 CV espacial", "⏳ E2 Out-of-Time",
                "🌎 E3 Transferencia", "🎯 E4 Muestreo negativo", "📥 Exportar para el artículo"])

with tabs[0]:
    _show("01_Protocolo", "Parámetros de entrenamiento y validación de esta corrida.")
    _show("05_Hiperparametros_consolidados", "Hiperparámetros consolidados (mediana/moda de los óptimos por pliegue).")
    _show("04_Hiperparametros_por_pliegue", "Óptimos del bucle interno en cada pliegue externo.")
    _show("02_Espacio_busqueda", "Espacios de búsqueda bayesiana.")
    _show("03_Parametros_fijos", "Parámetros no optimizados.")
    _show("17_Software", "Entorno de ejecución real (úsese en la sección de software del artículo).")

with tabs[1]:
    e1 = exps.get("spatial_cv")
    if not e1:
        st.info("E1 no se ejecutó.")
    else:
        _show("06_Pliegues_E1", "Composición de los pliegues externos.")
        if sum(f["n_removed_by_buffer"] for f in e1["folds"]) == 0:
            st.warning("El buffer no excluyó ninguna celda: los bloques son cuencas completas, separadas más que el "
                       "buffer. La independencia espacial la aporta la separación por cuenca.")
        _show("07_Metricas_E1_CV_espacial", "Desempeño sobre predicciones fuera de pliegue de todas las celdas.")
        _show("08_Pruebas_E1_vs_AHP", "DeLong y McNemar frente a AHP (corrección de Holm).")
        _show("09_Pruebas_E1_todos", "Todas las comparaciones pareadas.")
        _show("10_Calibracion_E1", "Diagnóstico de calibración.")

        ev = e1["evaluation"]["per_model"]
        fig, axes = plt.subplots(1, 3, figsize=(16, 4.8))
        for m in MODEL_ORDER:
            if m not in ev or "roc_curve" not in ev[m]:
                continue
            axes[0].plot(ev[m]["roc_curve"]["fpr"], ev[m]["roc_curve"]["tpr"], color=COLORS[m],
                         label=f"{MODEL_LABELS[m]} ({ev[m]['metrics']['roc_auc']:.3f})")
            tab = pd.DataFrame(ev[m]["calibration"]["reliability_table"])
            axes[1].plot(tab["mean_predicted"], tab["observed_frequency"], "o-", color=COLORS[m],
                         label=f"{MODEL_LABELS[m]} (ECE {ev[m]['calibration']['ece']:.3f})")
            f1s = [f["metrics"].get(m, {}).get("f1_score") for f in e1["folds"]]
            axes[2].plot([f"B{f['spatial_block']}" for f in e1["folds"]], f1s, "o-", color=COLORS[m],
                         label=MODEL_LABELS[m])
        axes[0].plot([0, 1], [0, 1], "k--", lw=0.8)
        axes[1].plot([0, 1], [0, 1], "k--", lw=0.8)
        axes[0].set(title="(a) Curvas ROC (OOF)", xlabel="1 − Especificidad", ylabel="Sensibilidad")
        axes[1].set(title="(b) Diagrama de confiabilidad", xlabel="Probabilidad predicha", ylabel="Frecuencia observada")
        axes[2].set(title="(c) F1 por bloque espacial", ylabel="F1-Score")
        for ax in axes:
            ax.grid(alpha=0.3)
            ax.legend(fontsize=7)
        fig.tight_layout()
        render_scientific_figure_card(
            "Figura E1. Discriminación, calibración y estabilidad espacial", fig,
            "Las curvas se calculan sobre predicciones fuera de pliegue: ninguna celda fue vista por el modelo que la "
            "predice. La diagonal del panel (b) es la calibración perfecta; la dispersión del panel (c) es la "
            "estabilidad entre bloques.", key_prefix="prot2_e1")
        plt.close(fig)
        if e1.get("cnn_attention_mean_15d"):
            att = e1["cnn_attention_mean_15d"]
            fig2, ax2 = plt.subplots(figsize=(9, 3.2))
            ax2.bar([f"t−{14 - i}" if i < 14 else "t0" for i in range(len(att))], np.array(att) * 100,
                    color=COLORS["HYBRID_CNN_LSTM"])
            ax2.set(ylabel="Atención (%)", title="Atención temporal media de la 2D-CNN+LSTM (promedio de pliegues)")
            ax2.tick_params(axis="x", labelsize=7)
            fig2.tight_layout()
            render_scientific_figure_card(
                "Figura E1b. Perfil de atención temporal", fig2,
                f"Las últimas 72 h concentran {100 * sum(att[-3:]):.2f} % de la atención.", key_prefix="prot2_att")
            plt.close(fig2)

with tabs[2]:
    e2 = exps.get("out_of_time")
    if not e2:
        st.info("E2 no se ejecutó.")
    elif e2.get("skipped"):
        st.warning(e2["reason"])
    else:
        st.markdown(f"Entrenamiento: **{e2['train_years']}** (n = {e2['n_train']}) → "
                    f"Prueba: **{e2['test_years']}** (n = {e2['n_test']})")
        _show("11_Metricas_E2_OOT")
        _show("12_Pruebas_E2_vs_AHP", "Pruebas frente a AHP (Holm).")
        _show("13_Hiperparametros_E2_OOT", "Hiperparámetros óptimos del modelo Out-of-Time.")

with tabs[3]:
    if not exps.get("transfer"):
        st.info("E3 no se ejecutó.")
    for tag in ("vertiente", "cuenca"):
        if f"14_Transferencia_{tag}" in tables:
            st.markdown(f"#### Dejar fuera una {tag}")
            _show(f"14_Transferencia_{tag}")
            _show(f"15_Transferencia_{tag}_global", "Agregado de todas las predicciones fuera de grupo.")

with tabs[4]:
    e4 = exps.get("negative_sampling")
    if not e4:
        st.info("E4 no se ejecutó.")
    else:
        _show("16_Muestreo_negativo", "Mismos positivos; cambia solo la selección de negativos.")
        names = list(e4["scenarios"])
        fig, ax = plt.subplots(figsize=(10, 4))
        w = 0.8 / len(e4["models"])
        for i, m in enumerate(e4["models"]):
            vals = [e4["scenarios"][n]["evaluation"]["per_model"][m]["metrics"]["roc_auc"] for n in names]
            ax.bar(np.arange(len(names)) + i * w, vals, w, color=COLORS[m], label=MODEL_LABELS[m])
        ax.set_xticks(np.arange(len(names)) + w * (len(e4["models"]) - 1) / 2)
        ax.set_xticklabels(names, fontsize=8)
        ax.set_ylim(0.8, 1.005)
        ax.set_ylabel("AUC-ROC (OOF espacial)")
        ax.legend(fontsize=8)
        ax.grid(axis="y", alpha=0.3)
        fig.tight_layout()
        render_scientific_figure_card(
            "Figura E4. Efecto techo por muestreo negativo", fig,
            "Con negativos fáciles todos los modelos, incluido AHP, se acercan a AUC = 1 y la diferencia deja de ser "
            "significativa. Con negativos de la franja de transición aparece la ventaja real de los modelos no lineales.",
            key_prefix="prot2_e4")
        plt.close(fig)

with tabs[5]:
    md = build_methods_markdown(res)
    d1, d2, d3 = st.columns(3)
    d1.download_button("📊 Tablas (Excel, 17 hojas)", results_to_excel_bytes(res),
                       file_name=f"{res['run_id']}_tablas.xlsx",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                       use_container_width=True)
    d2.download_button("📝 Anexo metodológico (Markdown)", md.encode("utf-8"),
                       file_name=f"{res['run_id']}_anexo_metodologico.md", mime="text/markdown",
                       use_container_width=True)
    d3.download_button("🧾 Resultados completos (JSON)", results_to_json_str(res).encode("utf-8"),
                       file_name=f"{res['run_id']}_resultados.json", mime="application/json",
                       use_container_width=True)
    st.caption(f"Copia en disco: `{RUNS_DIR / res['run_id']}`")
    st.markdown("---")
    st.markdown(md)
