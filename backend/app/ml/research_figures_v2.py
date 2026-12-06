"""
Figuras y explicabilidad SHAP del Protocolo Científico v2 (para el artículo).

A partir de una corrida guardada de `research_protocol_v2`:
1. Entrena los modelos finales (XGBoost e híbrido RF+XGB) con TODAS las celdas y los hiperparámetros
   consolidados del E1, y calcula TreeSHAP global (importancia relativa y correlación predictor-SHAP).
2. Genera las figuras del artículo con los resultados v2:
   - Figura 2: ROC, Precision-Recall y diagrama de confiabilidad (OOF de la CV espacial anidada).
   - Figura 3: F1 por bloque espacial y contraste espacial vs. Out-of-Time.
   - Figura 4: SHAP global (XGBoost vs. híbrido) y atención temporal media de la 2D-CNN+LSTM.

Uso: python -m app.ml.research_figures_v2 [ruta_corrida]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.calibration import calibration_curve  # noqa: E402
from sklearn.metrics import precision_recall_curve, roc_curve  # noqa: E402

from app.config import FEATURE_COLUMNS  # noqa: E402
from app.ml.explainability import compute_hybrid_rf_xgb_shap, compute_shap_global_and_local_tree  # noqa: E402
from app.ml.hybrid_rf_xgb import SpatialStackedRFXGBHybrid  # noqa: E402
from app.ml.preprocessing import GeospatialPreprocessor  # noqa: E402
from app.ml.research_protocol_v2 import (  # noqa: E402
    MODEL_LABELS,
    MODEL_ORDER,
    load_named_dataset,
    make_estimator,
    prepare_dataframe,
)

STYLE = {
    "RULE_BASELINE": dict(color="#5f6f86", ls="--", marker="s", label="Referencia AHP (Reglas)"),
    "RANDOM_FOREST": dict(color="#0b84d1", ls="-", marker="o", label="Random Forest"),
    "XGBOOST": dict(color="#d62728", ls="-", marker="D", label="XGBoost"),
    "LIGHTGBM": dict(color="#11977a", ls="-.", marker="^", label="LightGBM"),
    "HYBRID_RF_XGB": dict(color="#7c3aed", ls="-", marker="P", label="Híbrido RF+XGB (Stacking)"),
    "HYBRID_CNN_LSTM": dict(color="#e07b00", ls=":", marker="v", label="Híbrido 2D-CNN+LSTM"),
}
SHORT = {"RULE_BASELINE": "AHP\nReglas", "RANDOM_FOREST": "Random\nForest", "XGBOOST": "XGBoost",
         "LIGHTGBM": "LightGBM", "HYBRID_RF_XGB": "Híbrido\nRF+XGB", "HYBRID_CNN_LSTM": "Híbrido\nCNN+LSTM"}
BLOCK_NAMES = {"1": "B1: Costa\nNorte", "2": "B2: Costa\nNorcentral", "3": "B3: Lima\nRímac",
               "4": "B4: Selva\nAmazónica", "5": "B5: Sur y\nAltiplano"}
VAR_LABELS = {
    "antecedent_precip_api_mm": "Precipitación antecedente (API-15)", "precip_max_24h_mm": "Precipitación máxima 24 h",
    "dist_river_m": "Distancia a ríos principales", "precip_intensity_mm_h": "Intensidad de precipitación",
    "precip_accum_mm": "Precipitación acumulada (15 d)", "twi": "Índice Topográfico de Humedad (TWI)",
    "slope_deg": "Pendiente del terreno", "geomorph_suscept_index": "Susceptibilidad geomorfológica",
    "drainage_density_km_km2": "Densidad de drenaje", "basin_compactness_kc": "Compacidad de cuenca (Kc)",
    "flow_accumulation_log": "Acumulación de flujo (log)", "urban_fraction": "Fracción urbanizada",
    "lulc_runoff_coeff": "Escorrentía LULC", "infra_density_km_km2": "Densidad de infraestructura",
    "pop_density_hab_km2": "Densidad poblacional", "strahler_order": "Orden de Strahler",
    "elevation_m": "Elevación", "dist_waterbody_m": "Proximidad a cuerpos de agua",
    "seasonality_index": "Estacionalidad", "curvature": "Curvatura", "aspect_deg": "Orientación",
}
plt.rcParams.update({"font.size": 9, "axes.titleweight": "bold", "axes.titlesize": 11,
                     "axes.edgecolor": "#334155", "grid.alpha": 0.3, "grid.linestyle": "--"})


def compute_final_shap(results: Dict[str, Any]) -> Dict[str, Any]:
    """TreeSHAP de los modelos finales (todas las celdas, hiperparámetros consolidados del E1)."""
    df, _, _ = load_named_dataset("seed") if "SEED" in results["dataset"]["name"].upper() or \
        results["dataset"]["data_origin"].upper().startswith("SEED") else load_named_dataset(results["dataset"]["name"])
    df = prepare_dataframe(df)
    y = df["flood_event_target"].astype(int).values
    params = results["experiments"]["spatial_cv"]["consolidated_hyperparameters"]
    seed = results["config"]["seed"]
    prep = GeospatialPreprocessor()
    X = prep.fit_transform(df)
    xgb = make_estimator("XGBOOST", params["XGBOOST"], y, seed).fit(X, y)
    hyb = SpatialStackedRFXGBHybrid(rf_params=params["RANDOM_FOREST"], xgb_params=params["XGBOOST"],
                                    random_state=seed).fit(X, y, spatial_blocks=df["spatial_block"].astype(str).values)
    g_xgb, _ = compute_shap_global_and_local_tree(xgb, X)
    g_hyb, _ = compute_hybrid_rf_xgb_shap(hyb, X)
    return {"description": "TreeSHAP sobre modelos finales entrenados con las 800 celdas y los hiperparámetros consolidados",
            "XGBOOST": g_xgb, "HYBRID_RF_XGB": g_hyb,
            "hybrid_meta_coefficients_final": hyb.get_architecture_metadata()}


def _save(fig: plt.Figure, path: Path) -> Path:
    fig.savefig(path, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path


def figure_2(results: Dict[str, Any], out: Path, aspect: float = 3.069) -> Path:
    e1 = results["experiments"]["spatial_cv"]
    df, _, _ = load_named_dataset("seed")
    y = prepare_dataframe(df)["flood_event_target"].astype(int).values
    oof = {m: np.asarray(v, dtype=float) for m, v in e1["oof_predictions"].items()}
    ev = e1["evaluation"]["per_model"]
    w = 15.5
    fig, ax = plt.subplots(1, 3, figsize=(w, w / aspect))
    for m in MODEL_ORDER:
        if m not in oof:
            continue
        st = STYLE[m]
        lw = 2.4 if m != "RULE_BASELINE" else 2.0
        fpr, tpr, _ = roc_curve(y, oof[m])
        ax[0].plot(fpr, tpr, color=st["color"], ls=st["ls"], lw=lw,
                   label=f"{st['label']} ({ev[m]['metrics']['roc_auc']:.4f})")
        pr, rc, _ = precision_recall_curve(y, oof[m])
        ax[1].plot(rc, pr, color=st["color"], ls=st["ls"], lw=lw,
                   label=f"{st['label']} ({ev[m]['metrics']['pr_auc']:.4f})")
        fo, mp = calibration_curve(y, oof[m], n_bins=8, strategy="quantile")
        ax[2].plot(mp, fo, color=st["color"], marker=st["marker"], lw=1.8,
                   label=f"{st['label'].split(' (')[0]} (Brier={ev[m]['metrics']['brier_score']:.4f}; ECE={ev[m]['calibration']['ece']:.3f})")
    ax[0].plot([0, 1], [0, 1], ":", color="#bbbbbb")
    ax[1].axhline(y.mean(), ls=":", color="#999999", label=f"Prevalencia ({y.mean():.3f})")
    ax[2].plot([0, 1], [0, 1], "--", color="#334155", lw=1, label="Calibración perfecta")
    ax[0].set(title=f"(a) Curvas ROC (CV espacial anidada OOF, n = {len(y)})",
              xlabel="Tasa de Falsos Positivos (1 - Especificidad)", ylabel="Sensibilidad (Recall)")
    ax[1].set(title="(b) Curvas Precision-Recall (CV espacial anidada OOF)", xlabel="Sensibilidad (Recall)",
              ylabel="Precisión", ylim=(0.69, 1.005))
    ax[2].set(title="(c) Diagrama de calibración y Brier Score", xlabel="Probabilidad predicha media",
              ylabel="Frecuencia empírica observada")
    for a in ax:
        a.grid(True)
        a.legend(fontsize=7, loc="lower right" if a is not ax[2] else "lower right")
    fig.tight_layout()
    return _save(fig, out / "figura2_roc_pr_calibracion_v2.png")


def figure_3(results: Dict[str, Any], out: Path, aspect: float = 2.746) -> Path:
    e1, e2 = results["experiments"]["spatial_cv"], results["experiments"]["out_of_time"]
    models = [m for m in MODEL_ORDER if m in e1["evaluation"]["per_model"]]
    w = 15.5
    fig, (a, b) = plt.subplots(1, 2, figsize=(w, w / aspect), gridspec_kw={"width_ratios": [1.1, 1]})
    xs = [BLOCK_NAMES.get(str(f["spatial_block"]), f"B{f['spatial_block']}") for f in e1["folds"]]
    for m in models:
        st = STYLE[m]
        f1 = [f["metrics"][m]["f1_score"] for f in e1["folds"]]
        cv = e1["block_stability"][m]["cv_f1_pct"]
        a.plot(xs, f1, color=st["color"], ls=st["ls"], marker=st["marker"], lw=2.2, ms=7,
               label=f"{st['label']} (CV={cv:.2f}%)")
    a.set(title="(a) Estabilidad entre bloques (CV espacial anidada)", ylabel="F1-Score por bloque espacial",
          ylim=(0.55, 1.01))
    a.grid(True)
    a.legend(fontsize=7.5, loc="lower right")
    x = np.arange(len(models))
    f1_sp = [e1["evaluation"]["per_model"][m]["metrics"]["f1_score"] for m in models]
    f1_ot = [e2["evaluation"]["per_model"][m]["metrics"]["f1_score"] for m in models]
    br_ot = [e2["evaluation"]["per_model"][m]["metrics"]["brier_score"] for m in models]
    b.bar(x - 0.18, f1_sp, 0.36, color="#3b5bdb", edgecolor="#1e293b", label=f"F1 CV espacial (n = {e1['evaluation']['n']})")
    b.bar(x + 0.18, f1_ot, 0.36, color="#2a9d8f", edgecolor="#1e293b",
          label=f"F1 temporal OOT {min(e2['test_years'])}–{max(e2['test_years'])} (n = {e2['n_test']})")
    for xi, v in zip(x, f1_ot):
        b.text(xi + 0.18, v + 0.006, f"{v:.3f}", ha="center", fontsize=8, color="#11796b", fontweight="bold")
    b.set_xticks(x)
    b.set_xticklabels([SHORT[m] for m in models])
    b.set(ylim=(0.6, 1.15), ylabel="F1-Score", title="(b) Generalización espacial vs. temporal Out-of-Time")
    b2 = b.twinx()
    b2.plot(x, br_ot, "D-", color="#d62728", lw=2, label="Brier Score OOT (↓ mejor)")
    b2.set_ylim(0, 0.23)
    b2.set_ylabel("Brier Score OOT (↓ menor error)", color="#d62728")
    b2.tick_params(axis="y", colors="#d62728")
    h1, l1 = b.get_legend_handles_labels()
    h2, l2 = b2.get_legend_handles_labels()
    b.legend(h1 + h2, l1 + l2, fontsize=7.5, loc="upper right")
    b.grid(True, axis="y")
    fig.tight_layout()
    return _save(fig, out / "figura3_estabilidad_temporal_v2.png")


def figure_4(results: Dict[str, Any], shap: Dict[str, Any], out: Path, aspect: float = 2.673) -> Path:
    att = np.asarray(results["experiments"]["spatial_cv"]["cnn_attention_mean_15d"], dtype=float) * 100
    w = 15.5
    fig, (a, b) = plt.subplots(1, 2, figsize=(w, w / aspect), gridspec_kw={"width_ratios": [1.45, 1]})
    top = shap["XGBOOST"][:12]
    hyb = {r["variable"]: r for r in shap["HYBRID_RF_XGB"]}
    yv = np.arange(len(top))[::-1]
    for yi, r in zip(yv, top):
        col = "#dc2626" if r["feature_shap_correlation"] >= 0 else "#2563eb"
        a.barh(yi + 0.19, r["relative_importance_pct"], 0.38, color=col, edgecolor="#1e293b", alpha=0.9)
        a.barh(yi - 0.19, hyb[r["variable"]]["relative_importance_pct"], 0.38, color="#a8b3c7",
               edgecolor="#475569", hatch="///")
        a.text(r["relative_importance_pct"] + 0.3, yi + 0.1,
               f"{r['relative_importance_pct']:.1f}% (r={r['feature_shap_correlation']:+.2f})", fontsize=7.5, va="center")
    a.set_yticks(yv)
    a.set_yticklabels([VAR_LABELS.get(r["variable"], r["variable"]) for r in top])
    a.set_xlim(0, max(r["relative_importance_pct"] for r in top) * 1.45)
    a.set(xlabel="Importancia global SHAP relativa (%)", title="(a) Contribución SHAP global y direccionalidad física")
    from matplotlib.patches import Patch
    a.legend(handles=[Patch(color="#dc2626", label="XGBoost: incrementa susceptibilidad (+)"),
                      Patch(color="#2563eb", label="XGBoost: reduce susceptibilidad (-)"),
                      Patch(facecolor="#a8b3c7", edgecolor="#475569", hatch="///", label="Híbrido RF+XGB")],
             fontsize=7.5, loc="lower right")
    a.grid(True, axis="x")
    days = [f"t-{14 - i}" if i < 14 else "t0" for i in range(len(att))]
    colors = ["#a5cdfb"] * 9 + ["#5b8def"] * 3 + ["#dc2626"] * 3
    b.bar(days, att, color=colors[-len(att):], edgecolor="#1e293b")
    b.plot(days, att, "o-", color="#111827", ms=4)
    b.axhline(100 / len(att), ls="--", color="#5f6f86", label=f"Atención uniforme ({100 / len(att):.2f} %)")
    b.axvspan(len(att) - 3.5, len(att) - 0.5, color="#fecaca", alpha=0.35)
    b.text(len(att) - 7.2, att.max() * 0.93, f"Ventana crítica 72 h\n({att[-3:].sum():.2f} % atención total)".replace(".", ",") + "",
           color="#991b1b", fontweight="bold", fontsize=8.5,
           bbox=dict(boxstyle="round", fc="#fff1f2", ec="#dc2626"))
    b.set_xticks(range(0, len(att), 2))
    b.set_xticklabels(days[::2])
    b.set(ylim=(0, att.max() * 1.18), ylabel="Peso medio de atención softmax (%)",
          xlabel="Día previo al evento hidrometeorológico",
          title="(b) Memoria temporal aprendida por 2D-CNN+LSTM")
    b.legend(fontsize=7.5, loc="upper left")
    b.grid(True, axis="y")
    fig.tight_layout()
    return _save(fig, out / "figura4_shap_atencion_v2.png")


def build_all(run_dir: Path) -> Dict[str, Any]:
    results = json.loads((run_dir / "protocolo_v2_resultados.json").read_text(encoding="utf-8"))
    shap = compute_final_shap(results)
    (run_dir / "shap_modelos_finales_v2.json").write_text(json.dumps(shap, ensure_ascii=False, indent=2), encoding="utf-8")
    paths = {"fig2": figure_2(results, run_dir), "fig3": figure_3(results, run_dir), "fig4": figure_4(results, shap, run_dir)}
    return {"paths": paths, "shap": shap}


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[2] / "artifacts" / "research_v2"
    run = Path(sys.argv[1]) if len(sys.argv) > 1 else sorted(root.glob("PROT2-*"))[-1]
    out = build_all(run)
    for k, p in out["paths"].items():
        print(k, p)
    for m in ("XGBOOST", "HYBRID_RF_XGB"):
        print(m)
        for r in out["shap"][m][:21]:
            print(f"  {r['variable']:28s} {r['relative_importance_pct']:6.2f}  r={r['feature_shap_correlation']:+.3f}")
    print(out["shap"]["hybrid_meta_coefficients_final"])
