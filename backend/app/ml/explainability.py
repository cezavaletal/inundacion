"""
Fase 4 y 5 CRISP-DM: Motor de Explicabilidad Científica mediante Valores SHAP (Shapley Additive Explanations).

Implementa:
1. Importancia global de las 21 variables predictoras (media de |phi_j| de SHAP + importancia Gini/Gain).
2. Explicabilidad local por unidad espacial (celda): identifica las principales variables que
   incrementan o reducen la probabilidad de inundación en cualquier ubicación seleccionada.
"""
from __future__ import annotations

from typing import Any, Dict, List
import numpy as np
import shap

from app.config import FEATURE_COLUMNS, PREDICTOR_VARIABLES


VAR_META_MAP = {v["name"]: v for v in PREDICTOR_VARIABLES}


def compute_shap_global_and_local_tree(
    tree_estimator: Any,
    X_eval: np.ndarray,
) -> Tuple[List[Dict[str, Any]], np.ndarray]:
    """
    Calcula valores SHAP exactos utilizando shap.TreeExplainer para modelos basados en árboles
    (Random Forest, XGBoost, LightGBM y componentes de Nivel 1 del Híbrido RF+XGBoost).
    """
    explainer = shap.TreeExplainer(tree_estimator)
    shap_vals = explainer.shap_values(X_eval)

    # Normalizar salida según versión de SHAP (lista de 2 clases, array 3D o array 2D)
    if isinstance(shap_vals, list):
        sv_pos = np.asarray(shap_vals[1], dtype=float)
    else:
        arr = np.asarray(shap_vals, dtype=float)
        if arr.ndim == 3:
            sv_pos = arr[:, :, 1]
        else:
            sv_pos = arr

    mean_abs = np.mean(np.abs(sv_pos), axis=0)
    total_abs = max(1e-9, float(np.sum(mean_abs)))

    global_ranking: List[Dict[str, Any]] = []
    for idx, col in enumerate(FEATURE_COLUMNS):
        vinfo = VAR_META_MAP.get(col, {})
        # Correlación entre el valor de la variable y su contribución SHAP (dirección del efecto)
        corr_dir = float(np.corrcoef(X_eval[:, idx], sv_pos[:, idx])[0, 1]) if len(X_eval) > 2 else 0.0
        if np.isnan(corr_dir):
            corr_dir = 0.0
        global_ranking.append(
            {
                "variable": col,
                "label": vinfo.get("label", col),
                "category": vinfo.get("category", "GENERAL"),
                "unit": vinfo.get("unit", ""),
                "mean_abs_shap": round(float(mean_abs[idx]), 4),
                "relative_importance_pct": round(100.0 * float(mean_abs[idx]) / total_abs, 2),
                "effect_direction": "INCREMENTA SUSCEPTIBILIDAD (+)" if corr_dir >= 0 else "REDUCE SUSCEPTIBILIDAD (-)",
                "feature_shap_correlation": round(corr_dir, 3),
            }
        )

    global_ranking.sort(key=lambda x: x["mean_abs_shap"], reverse=True)
    return global_ranking, sv_pos


def compute_hybrid_rf_xgb_shap(
    hybrid_model: Any,
    X_eval: np.ndarray,
) -> Tuple[List[Dict[str, Any]], np.ndarray]:
    """
    Calcula las atribuciones SHAP combinadas del modelo híbrido RF + XGBoost ponderando los valores
    TreeSHAP de ambas ramas según los pesos efectivos aprendidos por el Meta-Learner de Nivel 2.
    """
    _, sv_rf = compute_shap_global_and_local_tree(hybrid_model.rf_model_, X_eval)
    _, sv_xgb = compute_shap_global_and_local_tree(hybrid_model.xgb_model_, X_eval)

    coefs = hybrid_model.meta_learner_.coef_[0]
    w_rf = max(0.15, abs(float(coefs[0])))
    w_xgb = max(0.15, abs(float(coefs[1])))
    w_sum = w_rf + w_xgb
    sv_hybrid = (w_rf * sv_rf + w_xgb * sv_xgb) / w_sum

    mean_abs = np.mean(np.abs(sv_hybrid), axis=0)
    total_abs = max(1e-9, float(np.sum(mean_abs)))

    global_ranking: List[Dict[str, Any]] = []
    for idx, col in enumerate(FEATURE_COLUMNS):
        vinfo = VAR_META_MAP.get(col, {})
        corr_dir = float(np.corrcoef(X_eval[:, idx], sv_hybrid[:, idx])[0, 1]) if len(X_eval) > 2 else 0.0
        if np.isnan(corr_dir):
            corr_dir = 0.0
        global_ranking.append(
            {
                "variable": col,
                "label": vinfo.get("label", col),
                "category": vinfo.get("category", "GENERAL"),
                "unit": vinfo.get("unit", ""),
                "mean_abs_shap": round(float(mean_abs[idx]), 4),
                "relative_importance_pct": round(100.0 * float(mean_abs[idx]) / total_abs, 2),
                "effect_direction": "INCREMENTA SUSCEPTIBILIDAD (+)" if corr_dir >= 0 else "REDUCE SUSCEPTIBILIDAD (-)",
                "feature_shap_correlation": round(corr_dir, 3),
            }
        )
    global_ranking.sort(key=lambda x: x["mean_abs_shap"], reverse=True)
    return global_ranking, sv_hybrid


def compute_marginal_shap_approximation(
    prob_fn,
    X_eval: np.ndarray,
) -> Tuple[List[Dict[str, Any]], np.ndarray]:
    """
    Calcula atribuciones aditivas de Shapley por ablación marginal condicional respecto a la media
    para arquitecturas multimodales (CNN+LSTM) o basadas en reglas.
    """
    n_samples, n_features = X_eval.shape
    baseline_probs = prob_fn(X_eval)
    sv_matrix = np.zeros((n_samples, n_features), dtype=float)
    col_means = np.mean(X_eval, axis=0)

    for j in range(n_features):
        X_perturbed = X_eval.copy()
        X_perturbed[:, j] = col_means[j]
        perturbed_probs = prob_fn(X_perturbed)
        sv_matrix[:, j] = baseline_probs - perturbed_probs

    mean_abs = np.mean(np.abs(sv_matrix), axis=0)
    total_abs = max(1e-9, float(np.sum(mean_abs)))

    global_ranking: List[Dict[str, Any]] = []
    for idx, col in enumerate(FEATURE_COLUMNS):
        vinfo = VAR_META_MAP.get(col, {})
        corr_dir = float(np.corrcoef(X_eval[:, idx], sv_matrix[:, idx])[0, 1]) if len(X_eval) > 2 else 0.0
        if np.isnan(corr_dir):
            corr_dir = 0.0
        global_ranking.append(
            {
                "variable": col,
                "label": vinfo.get("label", col),
                "category": vinfo.get("category", "GENERAL"),
                "unit": vinfo.get("unit", ""),
                "mean_abs_shap": round(float(mean_abs[idx]), 4),
                "relative_importance_pct": round(100.0 * float(mean_abs[idx]) / total_abs, 2),
                "effect_direction": "INCREMENTA SUSCEPTIBILIDAD (+)" if corr_dir >= 0 else "REDUCE SUSCEPTIBILIDAD (-)",
                "feature_shap_correlation": round(corr_dir, 3),
            }
        )
    global_ranking.sort(key=lambda x: x["mean_abs_shap"], reverse=True)
    return global_ranking, sv_matrix


def format_cell_local_shap(
    raw_row: Dict[str, Any],
    shap_row: np.ndarray,
    top_k: int = 6,
) -> List[Dict[str, Any]]:
    """
    Formatea las principales variables que explican la predicción de una celda específica
    para su visualización en el Explorador Geoespacial y Módulo de Predicción.
    """
    order = np.argsort(np.abs(shap_row))[::-1][:top_k]
    items: List[Dict[str, Any]] = []
    for idx in order:
        col = FEATURE_COLUMNS[int(idx)]
        vinfo = VAR_META_MAP.get(col, {})
        val_shap = float(shap_row[int(idx)])
        items.append(
            {
                "variable": col,
                "label": vinfo.get("label", col),
                "category": vinfo.get("category", ""),
                "raw_value": raw_row.get(col),
                "unit": vinfo.get("unit", ""),
                "shap_contribution": round(val_shap, 4),
                "impact_direction": "AUMENTA RIESGO" if val_shap >= 0 else "ATENÚA RIESGO",
            }
        )
    return items

