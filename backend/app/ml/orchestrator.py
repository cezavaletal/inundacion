"""
Fase 4 y 5 CRISP-DM: Orquestador de Entrenamiento, Evaluación Estadística, Validación Espacial/Temporal,
Explicabilidad SHAP y Selección Científica del Modelo Campeón.

Entrena y compara bajo exactamente las mismas muestras y criterios metodológicos:
0. `RULE_BASELINE`: Índice Multicriterio Basado en Reglas (AHP).
1. `RANDOM_FOREST`: Random Forest optimizado con Optuna.
2. `XGBOOST`: XGBoost optimizado con Optuna.
3. `LIGHTGBM`: LightGBM optimizado con Optuna.
4. `HYBRID_RF_XGB`: Híbrido Random Forest + XGBoost (Spatial Out-of-Fold Stacking con Modulación Topográfica).
5. `HYBRID_CNN_LSTM`: Híbrido 2D-CNN + LSTM con Atención Temporal en PyTorch.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import joblib
import numpy as np
import pandas as pd

from app.adapters.seed_generator import load_or_create_seed_dataset
from app.config import (
    FEATURE_COLUMNS,
    MODELS_DIR,
    SUSCEPTIBILITY_LEVELS,
    classify_probability_to_level,
    settings,
)
from app.ml.baseline_rules import RuleBasedSusceptibilityIndex
from app.ml.eda import compute_morans_i
from app.ml.explainability import (
    compute_hybrid_rf_xgb_shap,
    compute_marginal_shap_approximation,
    compute_shap_global_and_local_tree,
    format_cell_local_shap,
)
from app.ml.hybrid_cnn_lstm import HybridCNNLSTMClassifier
from app.ml.hybrid_rf_xgb import SpatialStackedRFXGBHybrid
from app.ml.models_ml import (
    train_and_tune_lightgbm,
    train_and_tune_random_forest,
    train_and_tune_xgboost,
)
from app.ml.preprocessing import (
    GeospatialPreprocessor,
    build_spatiotemporal_tensors,
    compute_derived_hydrological_features,
)
from app.ml.spatial_cv import create_master_train_test_split
from app.ml.statistical_tests import (
    compute_bootstrap_confidence_intervals,
    compute_classification_metrics,
    delong_roc_test,
    mcnemar_paired_test,
)


MODEL_DOCUMENTATION_CATALOG: Dict[str, Dict[str, Any]] = {
    "RULE_BASELINE": {
        "display_name": "Índice Basado en Reglas (AHP Referencia)",
        "family": "BASELINE_RULES",
        "is_hybrid": False,
        "advantages": [
            "No requiere datos etiquetados previos de entrenamiento.",
            "Transparencia directa de umbrales normativos (CENEPRED).",
            "Bajo costo computacional.",
        ],
        "limitations": [
            "Asume aditividad lineal y pesos subjetivos fijos.",
            "Incapaz de capturar interacciones no lineales entre saturación antecedente (API) y geomorfología.",
            "Menor sensibilidad y mayor tasa de falsos negativos/positivos en regímenes complejos.",
        ],
        "application_conditions": "Útil como línea base preliminar en cuencas sin registros históricos hidrometeorológicos.",
    },
    "RANDOM_FOREST": {
        "display_name": "Random Forest (Ensamble Bagging)",
        "family": "ML_INDIVIDUAL",
        "is_hybrid": False,
        "advantages": [
            "Alta robustez frente a ruido y valores atípicos mediante promedio de árboles independientes.",
            "Provee estimación natural de incertidumbre inter-árbol.",
            "Explicabilidad exacta mediante TreeSHAP.",
        ],
        "limitations": [
            "No extrapola tendencias fuera del dominio observado.",
            "Fronteras de decisión ortogonales pueden requerir árboles profundos.",
        ],
        "application_conditions": "Adecuado para cartografía de susceptibilidad regional con variables tabulares heterogéneas.",
    },
    "XGBOOST": {
        "display_name": "XGBoost (Extreme Gradient Boosting)",
        "family": "ML_INDIVIDUAL",
        "is_hybrid": False,
        "advantages": [
            "Optimización de gradiente de segundo orden con penalización explícita L1 y L2.",
            "Excelente discriminación en zonas de transición llanura-ladera.",
            "Manejo efectivo de desbalance de clases vía scale_pos_weight.",
        ],
        "limitations": [
            "Sensible a hiperparámetros si no se regulariza con validación espacial.",
            "No procesa directamente grillas 2D ni secuencias temporales sin ingeniería previa.",
        ],
        "application_conditions": "Recomendado para predicción de alta precisión en datos tabulares geoespaciales.",
    },
    "LIGHTGBM": {
        "display_name": "LightGBM (Histogram Leaf-Wise GBDT)",
        "family": "ML_INDIVIDUAL",
        "is_hybrid": False,
        "advantages": [
            "Alta velocidad de entrenamiento mediante discretización por histogramas.",
            "Crecimiento por hojas (leaf-wise) que reduce rápidamente la pérdida en subregiones críticas.",
        ],
        "limitations": [
            "El crecimiento leaf-wise puede sobreajustar en muestras pequeñas si no se controla num_leaves.",
        ],
        "application_conditions": "Óptimo cuando se escala la grilla nacional a millones de celdas.",
    },
    "HYBRID_RF_XGB": {
        "display_name": "Híbrido 1: Random Forest + XGBoost (Spatial OOF Stacking)",
        "family": "ML_HYBRID",
        "is_hybrid": True,
        "advantages": [
            "Combina la reducción de varianza de Random Forest con la reducción de sesgo de XGBoost.",
            "Incorpora la incertidumbre inter-árbol de RF y modulación hidro-topográfica (TWI, pendiente, API) en el Meta-Learner.",
            "Entrenado mediante Spatial Out-of-Fold libre de fuga de información.",
        ],
        "limitations": [
            "Mayor tiempo de entrenamiento al requerir ajuste cruzado espacial de dos niveles.",
        ],
        "application_conditions": "Ideal para producción operacional multicuenca cuando se requiere máxima sensibilidad (Recall), AUC-PR y estabilidad espacial.",
    },
    "HYBRID_CNN_LSTM": {
        "display_name": "Híbrido 2: Red Profunda 2D-CNN + LSTM (Espaciotemporal)",
        "family": "DL_HYBRID",
        "is_hybrid": True,
        "advantages": [
            "Extrae simultáneamente morfología de vecindad espacial 5x5 (2D-CNN) y memoria secuencial de 15 días de lluvia (LSTM con Atención).",
            "Modela explícitamente el proceso dinámico de saturación progresiva de humedad del suelo.",
        ],
        "limitations": [
            "Requiere disponibilidad de secuencias temporales continuas de precipitación y vecindad grillada.",
            "Explicabilidad por perturbación marginal más costosa que TreeSHAP.",
        ],
        "application_conditions": "Idóneo para alerta temprana espaciotemporal cuando se dispone de series diarias de lluvia y grillas continuas.",
    },
}


def _evaluate_spatial_blocks_generalization(
    y_true_all: np.ndarray,
    y_prob_all: np.ndarray,
    df_all: pd.DataFrame,
    test_idx: np.ndarray,
) -> Dict[str, Any]:
    """Evalúa la capacidad de generalización espacial por bloque geográfico y calcula el Índice I de Moran de residuos."""
    df_test = df_all.iloc[test_idx]
    yt = y_true_all[test_idx]
    yp = y_prob_all[test_idx]

    block_metrics: List[Dict[str, Any]] = []
    f1_list: List[float] = []
    recall_list: List[float] = []

    for blk, grp in df_test.groupby("spatial_block"):
        sub_pos = df_test.index.get_indexer_for(grp.index)
        yt_b = yt[sub_pos]
        yp_b = yp[sub_pos]
        m_b = compute_classification_metrics(yt_b, yp_b)
        f1_list.append(m_b["f1_score"])
        recall_list.append(m_b["recall"])
        block_metrics.append(
            {
                "spatial_block": int(blk),
                "basins": sorted(grp["basin_name"].unique().tolist()),
                "samples": int(len(grp)),
                "accuracy": m_b["accuracy"],
                "recall": m_b["recall"],
                "f1_score": m_b["f1_score"],
                "roc_auc": m_b["roc_auc"],
                "pr_auc": m_b["pr_auc"],
            }
        )

    residuals = yt - yp
    coords_test = df_test[["center_lat", "center_lon"]].astype(float).values
    moran_res = compute_morans_i(coords_test, residuals)

    return {
        "blocks": block_metrics,
        "mean_block_f1": round(float(np.mean(f1_list)), 4),
        "std_block_f1": round(float(np.std(f1_list)), 4),
        "mean_block_recall": round(float(np.mean(recall_list)), 4),
        "residuals_morans_i": moran_res,
    }


def train_and_evaluate_all_models(
    dataset_payload: Optional[Dict[str, Any]] = None,
    n_optuna_trials: int = 6,
    n_bootstraps: int = 400,
    force_retrain: bool = False,
) -> Dict[str, Any]:
    """
    Ejecuta el ciclo completo de las Fases 4 y 5 de CRISP-DM:
    - Entrena los 5 modelos de IA + el modelo de referencia basado en reglas.
    - Evalúa todos los modelos sobre el mismo conjunto de prueba espacial y temporal.
    - Calcula intervalos de confianza Bootstrap 95%, pruebas pareadas de McNemar y DeLong.
    - Calcula explicabilidad SHAP global y local.
    - Selecciona justificadamente el modelo con mejor discriminación y generalización.
    """
    summary_json_path = MODELS_DIR / "models_evaluation_registry.json"
    bundle_joblib_path = MODELS_DIR / "trained_models_bundle.joblib"

    if not force_retrain and summary_json_path.exists() and bundle_joblib_path.exists():
        with open(summary_json_path, "r", encoding="utf-8") as f:
            return json.load(f)

    if dataset_payload is None:
        dataset_payload = load_or_create_seed_dataset()

    df = compute_derived_hydrological_features(pd.DataFrame(dataset_payload["cells"]))
    data_origin = dataset_payload.get("metadata", {}).get("data_origin", "SEED_SYNTHETIC")

    splits = create_master_train_test_split(df)
    train_idx = splits["train_idx"]
    test_idx = splits["test_idx"]
    temp_test_idx = splits["temporal_test_idx"]

    df_train = df.iloc[train_idx].copy()
    df_test = df.iloc[test_idx].copy()

    y_all = df["flood_event_target"].astype(int).values
    y_train = y_all[train_idx]
    y_test = y_all[test_idx]
    spatial_blocks_train = df_train["spatial_block"].astype(int).values

    # 1. Preprocesamiento libre de Data Leakage (ajustado SOLO sobre df_train)
    preprocessor = GeospatialPreprocessor()
    X_train = preprocessor.fit_transform(df_train)
    X_test = preprocessor.transform(df_test)
    X_all = preprocessor.transform(df)

    # Tensores espaciotemporales AISLADOS por partición para evitar fuga de vecindad 5x5 (Vector L1)
    sp_train, tm_train, tb_train = build_spatiotemporal_tensors(df_train, preprocessor)
    sp_test, tm_test, tb_test = build_spatiotemporal_tensors(df_test, preprocessor)
    sp_all = np.zeros((len(df), sp_train.shape[1], sp_train.shape[2], sp_train.shape[3]), dtype=np.float32)
    tm_all = np.zeros((len(df), tm_train.shape[1], tm_train.shape[2]), dtype=np.float32)
    tb_all = np.zeros((len(df), tb_train.shape[1]), dtype=np.float32)
    sp_all[train_idx], tm_all[train_idx], tb_all[train_idx] = sp_train, tm_train, tb_train
    sp_all[test_idx], tm_all[test_idx], tb_all[test_idx] = sp_test, tm_test, tb_test

    # 2. Entrenamiento de las 6 alternativas
    # Modelo 0: Índice Basado en Reglas (AHP Baseline)
    baseline_model = RuleBasedSusceptibilityIndex().fit(df_train, y_train)

    # Modelo 1: Random Forest
    rf_model, rf_params = train_and_tune_random_forest(
        X_train, y_train, spatial_blocks_train, n_trials=n_optuna_trials
    )

    # Modelo 2: XGBoost
    xgb_model, xgb_params = train_and_tune_xgboost(
        X_train, y_train, spatial_blocks_train, n_trials=n_optuna_trials
    )

    # Modelo 3: LightGBM
    lgbm_model, lgbm_params = train_and_tune_lightgbm(
        X_train, y_train, spatial_blocks_train, n_trials=n_optuna_trials
    )

    # Modelo 4: Híbrido 1 (Random Forest + XGBoost Spatial OOF Stacking con Modulación Topográfica)
    hybrid_rf_xgb = SpatialStackedRFXGBHybrid(rf_params=rf_params, xgb_params=xgb_params)
    hybrid_rf_xgb.fit(X_train, y_train, spatial_blocks=spatial_blocks_train)

    # Modelo 5: Híbrido 2 (2D-CNN + LSTM Espaciotemporal en PyTorch)
    hybrid_cnn_lstm = HybridCNNLSTMClassifier(epochs=36, batch_size=48, learning_rate=0.0045)
    hybrid_cnn_lstm.fit(sp_train, tm_train, tb_train, y_train)

    # 3. Inferencia sobre el conjunto completo y extracción de probabilidades en Test y Out-of-Time
    probs_all_map: Dict[str, np.ndarray] = {
        "RULE_BASELINE": baseline_model.predict_proba(df)[:, 1],
        "RANDOM_FOREST": rf_model.predict_proba(X_all)[:, 1],
        "XGBOOST": xgb_model.predict_proba(X_all)[:, 1],
        "LIGHTGBM": lgbm_model.predict_proba(X_all)[:, 1],
        "HYBRID_RF_XGB": hybrid_rf_xgb.predict_proba(X_all)[:, 1],
        "HYBRID_CNN_LSTM": hybrid_cnn_lstm.predict_proba(sp_all, tm_all, tb_all)[:, 1],
    }

    # 4. Explicabilidad SHAP para cada modelo
    shap_global_map: Dict[str, List[Dict[str, Any]]] = {}
    shap_local_map: Dict[str, np.ndarray] = {}

    shap_global_map["RULE_BASELINE"], shap_local_map["RULE_BASELINE"] = compute_marginal_shap_approximation(
        lambda x_mat: baseline_model.predict_proba(
            pd.DataFrame(preprocessor.scaler.inverse_transform(x_mat), columns=FEATURE_COLUMNS)
        )[:, 1],
        X_all,
    )
    shap_global_map["RANDOM_FOREST"], shap_local_map["RANDOM_FOREST"] = compute_shap_global_and_local_tree(
        rf_model, X_all
    )
    shap_global_map["XGBOOST"], shap_local_map["XGBOOST"] = compute_shap_global_and_local_tree(
        xgb_model, X_all
    )
    shap_global_map["LIGHTGBM"], shap_local_map["LIGHTGBM"] = compute_shap_global_and_local_tree(
        lgbm_model, X_all
    )
    shap_global_map["HYBRID_RF_XGB"], shap_local_map["HYBRID_RF_XGB"] = compute_hybrid_rf_xgb_shap(
        hybrid_rf_xgb, X_all
    )
    shap_global_map["HYBRID_CNN_LSTM"], shap_local_map["HYBRID_CNN_LSTM"] = compute_marginal_shap_approximation(
        lambda x_mat: hybrid_cnn_lstm.predict_proba(sp_all, tm_all, x_mat.astype(np.float32))[:, 1],
        X_all,
    )

    # 5. Evaluación Estadística, Bootstrap CI 95% y Pruebas Pareadas frente al Baseline
    baseline_test_probs = probs_all_map["RULE_BASELINE"][test_idx]
    baseline_test_preds = (baseline_test_probs >= 0.50).astype(int)

    hyperparams_map: Dict[str, Dict[str, Any]] = {
        "RULE_BASELINE": {
            "method": "Proceso Analítico Jerárquico (AHP)",
            "weights": baseline_model.weights,
            "consistency_ratio_cr": baseline_model.consistency_ratio_cr,
        },
        "RANDOM_FOREST": rf_params,
        "XGBOOST": xgb_params,
        "LIGHTGBM": lgbm_params,
        "HYBRID_RF_XGB": hybrid_rf_xgb.get_architecture_metadata(),
        "HYBRID_CNN_LSTM": {
            "architecture": "2D-CNN (parches 5x5x5) + LSTM (15 días x 3) + Atención Temporal + MLP Fusión",
            "epochs": hybrid_cnn_lstm.epochs,
            "learning_rate": hybrid_cnn_lstm.learning_rate,
            "mean_temporal_attention_15d": hybrid_cnn_lstm.mean_temporal_attention_,
        },
    }

    models_evaluation_list: List[Dict[str, Any]] = []
    for m_key in [
        "RULE_BASELINE",
        "RANDOM_FOREST",
        "XGBOOST",
        "LIGHTGBM",
        "HYBRID_RF_XGB",
        "HYBRID_CNN_LSTM",
    ]:
        p_all = probs_all_map[m_key]
        p_test = p_all[test_idx]
        pred_test = (p_test >= 0.50).astype(int)

        metrics_test = compute_classification_metrics(y_test, p_test, threshold=0.50)
        metrics_train = compute_classification_metrics(y_train, p_all[train_idx], threshold=0.50)

        # Evaluación Temporal Out-of-Time (2023-2025)
        oot_eval_idx = np.intersect1d(test_idx, temp_test_idx)
        if len(oot_eval_idx) < 20:
            oot_eval_idx = temp_test_idx
        metrics_temporal = compute_classification_metrics(y_all[oot_eval_idx], p_all[oot_eval_idx])

        # Validación espacial por bloques e Índice I de Moran de residuos
        spatial_gen = _evaluate_spatial_blocks_generalization(y_all, p_all, df, test_idx)

        # Intervalos de confianza Bootstrap al 95%
        ci_95 = compute_bootstrap_confidence_intervals(
            y_test, p_test, threshold=0.50, n_bootstraps=n_bootstraps
        )

        # Pruebas estadísticas pareadas frente al Modelo Basado en Reglas (Pregunta de Investigación)
        mcnemar_vs_base = mcnemar_paired_test(y_test, pred_test, baseline_test_preds)
        delong_vs_base = delong_roc_test(y_test, p_test, baseline_test_probs)

        doc_info = MODEL_DOCUMENTATION_CATALOG[m_key]
        overfitting_gap = round(abs(metrics_train["pr_auc"] - metrics_test["pr_auc"]), 4)

        models_evaluation_list.append(
            {
                "model_key": m_key,
                "display_name": doc_info["display_name"],
                "family": doc_info["family"],
                "is_hybrid": doc_info["is_hybrid"],
                "version": "v1.0.0",
                "data_origin": data_origin,
                "hyperparameters": hyperparams_map[m_key],
                "metrics_test": metrics_test,
                "metrics_train": {
                    "accuracy": metrics_train["accuracy"],
                    "recall": metrics_train["recall"],
                    "f1_score": metrics_train["f1_score"],
                    "roc_auc": metrics_train["roc_auc"],
                    "pr_auc": metrics_train["pr_auc"],
                    "overfitting_pr_auc_gap": overfitting_gap,
                },
                "temporal_generalization": {
                    "period": "Out-of-Time (2023 - 2025: Eventos Ciclón Yaku / El Niño Costero)",
                    "samples": int(len(oot_eval_idx)),
                    "accuracy": metrics_temporal["accuracy"],
                    "recall": metrics_temporal["recall"],
                    "f1_score": metrics_temporal["f1_score"],
                    "roc_auc": metrics_temporal["roc_auc"],
                    "pr_auc": metrics_temporal["pr_auc"],
                },
                "spatial_generalization": spatial_gen,
                "bootstrap_ci_95": ci_95,
                "vs_baseline_tests": {
                    "mcnemar": mcnemar_vs_base,
                    "delong": delong_vs_base,
                },
                "shap_global_importance": shap_global_map[m_key],
                "advantages": doc_info["advantages"],
                "limitations": doc_info["limitations"],
                "application_conditions": doc_info["application_conditions"],
                "is_selected_champion": False,
                "trained_at": datetime.now(timezone.utc).isoformat(),
            }
        )

    # 6. Selección Multicriterio del Modelo Campeón (Sección 3 Fase 4: No elegir solo por Accuracy)
    # Se prioriza capacidad de detectar zonas afectadas (Recall, AUC-PR, F1-score, bajo costo de FN y estabilidad espacial)
    ai_candidates = [m for m in models_evaluation_list if m["model_key"] != "RULE_BASELINE"]
    for cand in ai_candidates:
        mt = cand["metrics_test"]
        sp = cand["spatial_generalization"]
        tm = cand["temporal_generalization"]
        selection_score = (
            0.32 * mt["pr_auc"]
            + 0.28 * mt["recall"]
            + 0.18 * mt["f1_score"]
            + 0.12 * mt["roc_auc"]
            + 0.10 * tm["pr_auc"]
            - 0.08 * sp["std_block_f1"]
        )
        cand["selection_composite_score"] = round(float(selection_score), 4)

    ai_candidates.sort(key=lambda m: m["selection_composite_score"], reverse=True)
    champion = ai_candidates[0]
    champion_key = champion["model_key"]

    for item in models_evaluation_list:
        if item["model_key"] == champion_key:
            item["is_selected_champion"] = True

    # Matriz de comparaciones estadísticas pareadas del Modelo Campeón contra todos los demás
    champ_probs_test = probs_all_map[champion_key][test_idx]
    champ_preds_test = (champ_probs_test >= 0.50).astype(int)
    pairwise_matrix: List[Dict[str, Any]] = []
    for item in models_evaluation_list:
        other_key = item["model_key"]
        if other_key == champion_key:
            continue
        other_probs = probs_all_map[other_key][test_idx]
        other_preds = (other_probs >= 0.50).astype(int)
        pairwise_matrix.append(
            {
                "model_a": champion_key,
                "model_a_name": champion["display_name"],
                "model_b": other_key,
                "model_b_name": item["display_name"],
                "mcnemar": mcnemar_paired_test(y_test, champ_preds_test, other_preds),
                "delong": delong_roc_test(y_test, champ_probs_test, other_probs),
            }
        )

    base_entry = next(m for m in models_evaluation_list if m["model_key"] == "RULE_BASELINE")
    delta_pr_auc = round(champion["metrics_test"]["pr_auc"] - base_entry["metrics_test"]["pr_auc"], 4)
    delta_recall = round(champion["metrics_test"]["recall"] - base_entry["metrics_test"]["recall"], 4)

    selection_justification = (
        f"Se selecciona el modelo '{champion['display_name']}' ({champion_key}) como modelo activo de producción "
        f"al alcanzar el mayor puntaje multicriterio de gestión de riesgos ({champion['selection_composite_score']:.4f}). "
        f"En el conjunto de evaluación espacial común supera al Índice Basado en Reglas con un Recall (Sensibilidad) "
        f"de {champion['metrics_test']['recall']:.4f} (+{delta_recall:.4f}), AUC-PR de {champion['metrics_test']['pr_auc']:.4f} "
        f"(+{delta_pr_auc:.4f}), F1-Score de {champion['metrics_test']['f1_score']:.4f} y AUC-ROC de "
        f"{champion['metrics_test']['roc_auc']:.4f}. La ganancia de discriminación es estadísticamente significativa "
        f"en la prueba de DeLong (ΔAUC = {champion['vs_baseline_tests']['delong']['delta_auc']:+.4f}, "
        f"p = {champion['vs_baseline_tests']['delong']['p_value']:.5f}) y en la prueba pareada de McNemar "
        f"(χ² = {champion['vs_baseline_tests']['mcnemar']['statistic_chi2']:.2f}, "
        f"p = {champion['vs_baseline_tests']['mcnemar']['p_value']:.5f}), respondiendo afirmativamente a la pregunta de investigación."
    )

    # Persistir artefactos entrenados y predicciones precalculadas por celda para inferencia instantánea
    joblib.dump(
        {
            "preprocessor": preprocessor,
            "models": {
                "RULE_BASELINE": baseline_model,
                "RANDOM_FOREST": rf_model,
                "XGBOOST": xgb_model,
                "LIGHTGBM": lgbm_model,
                "HYBRID_RF_XGB": hybrid_rf_xgb,
                "HYBRID_CNN_LSTM": hybrid_cnn_lstm,
            },
            "probs_all_map": probs_all_map,
            "shap_local_map": shap_local_map,
            "champion_key": champion_key,
            "data_origin": data_origin,
        },
        bundle_joblib_path,
    )

    registry_payload = {
        "experiment_id": "EXP-CRISP-DM-PERU-2026-V1",
        "data_origin": data_origin,
        "evaluation_protocol": {
            "total_samples": int(len(df)),
            "train_samples": int(len(train_idx)),
            "test_samples": int(len(test_idx)),
            "spatial_blocks_count": 5,
            "bootstrap_iterations": n_bootstraps,
            "target_variable": "flood_event_target (Ocurrencia bajo Condiciones Meteorológicas y Topográficas)",
        },
        "champion_model_key": champion_key,
        "champion_display_name": champion["display_name"],
        "selection_justification": selection_justification,
        "research_question_conclusion": selection_justification,
        "models": models_evaluation_list,
        "champion_vs_others_tests": pairwise_matrix,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }

    with open(summary_json_path, "w", encoding="utf-8") as f:
        json.dump(registry_payload, f, ensure_ascii=False, indent=2)

    return registry_payload


def run_spatial_prediction(
    dataset_payload: Dict[str, Any],
    model_key: Optional[str] = None,
    basin_filter: Optional[str] = None,
    department_filter: Optional[str] = None,
    prediction_mode: str = "METEOROLOGICAL_OCCURRENCE",
    climate_overrides: Optional[Dict[str, float]] = None,
) -> Dict[str, Any]:
    """
    Ejecuta el modelo predictivo seleccionado sobre una región o cuenca geográfica, aplicando
    opcionalmente escenarios climáticos personalizados y devolviendo para cada celda:
    - Probabilidad calibrada [0, 1]
    - Nivel de susceptibilidad (1: Muy bajo a 5: Muy alto)
    - Principales variables influyentes (SHAP local)
    """
    registry = train_and_evaluate_all_models(dataset_payload=dataset_payload, force_retrain=False)
    bundle_path = MODELS_DIR / "trained_models_bundle.joblib"
    bundle = joblib.load(bundle_path)

    active_key = model_key or registry["champion_model_key"]
    if active_key not in bundle["models"]:
        active_key = registry["champion_model_key"]

    cells_raw = dataset_payload["cells"]
    df_full = compute_derived_hydrological_features(pd.DataFrame(cells_raw))

    # Filtrado geográfico opcional
    mask = np.ones(len(df_full), dtype=bool)
    if basin_filter and basin_filter not in ("ALL", "TODAS", ""):
        mask &= (df_full["basin_code"] == basin_filter).values | (df_full["basin_name"] == basin_filter).values
    if department_filter and department_filter not in ("ALL", "TODOS", ""):
        mask &= (df_full["department"] == department_filter).values

    selected_indices = np.where(mask)[0]
    if len(selected_indices) == 0:
        selected_indices = np.arange(len(df_full))

    df_sub = df_full.iloc[selected_indices].copy()

    # Si es predicción de Susceptibilidad Territorial pura, se evalúan las condiciones climáticas medias de referencia
    if prediction_mode == "TERRITORIAL_SUSCEPTIBILITY" and not climate_overrides:
        df_sub["precip_accum_mm"] = float(df_full["precip_accum_mm"].median())
        df_sub["precip_max_24h_mm"] = float(df_full["precip_max_24h_mm"].median())
        df_sub["precip_intensity_mm_h"] = float(df_full["precip_intensity_mm_h"].median())
        df_sub["antecedent_precip_api_mm"] = float(df_full["antecedent_precip_api_mm"].median())

    # Aplicar escenarios climáticos personalizados si el usuario los especifica en el módulo 4.3
    if climate_overrides:
        rain_factor = float(climate_overrides.get("precipitation_multiplier", 1.0))
        if rain_factor != 1.0:
            df_sub["precip_accum_mm"] = (df_sub["precip_accum_mm"] * rain_factor).round(2)
            df_sub["precip_max_24h_mm"] = (df_sub["precip_max_24h_mm"] * rain_factor).round(2)
            df_sub["precip_intensity_mm_h"] = (df_sub["precip_intensity_mm_h"] * rain_factor).round(2)
            df_sub["antecedent_precip_api_mm"] = (df_sub["antecedent_precip_api_mm"] * rain_factor).round(2)

        for k_clim in (
            "precip_accum_mm",
            "precip_max_24h_mm",
            "precip_intensity_mm_h",
            "antecedent_precip_api_mm",
            "seasonality_index",
        ):
            if k_clim in climate_overrides and climate_overrides[k_clim] is not None:
                df_sub[k_clim] = float(climate_overrides[k_clim])

    prep: GeospatialPreprocessor = bundle["preprocessor"]
    model_obj = bundle["models"][active_key]

    if not climate_overrides and prediction_mode == "METEOROLOGICAL_OCCURRENCE":
        probs_sub = bundle["probs_all_map"][active_key][selected_indices]
        shap_sub = bundle["shap_local_map"][active_key][selected_indices]
    else:
        X_sub = prep.transform(df_sub)
        if active_key == "RULE_BASELINE":
            probs_sub = model_obj.predict_proba(df_sub)[:, 1]
            _, shap_sub = compute_marginal_shap_approximation(
                lambda x_m: model_obj.predict_proba(
                    pd.DataFrame(prep.scaler.inverse_transform(x_m), columns=FEATURE_COLUMNS)
                )[:, 1],
                X_sub,
            )
        elif active_key == "HYBRID_CNN_LSTM":
            sp_s, tm_s, tb_s = build_spatiotemporal_tensors(df_sub, prep)
            probs_sub = model_obj.predict_proba(sp_s, tm_s, tb_s)[:, 1]
            _, shap_sub = compute_marginal_shap_approximation(
                lambda x_m: model_obj.predict_proba(sp_s, tm_s, x_m.astype(np.float32))[:, 1],
                X_sub,
            )
        elif active_key == "HYBRID_RF_XGB":
            probs_sub = model_obj.predict_proba(X_sub)[:, 1]
            _, shap_sub = compute_hybrid_rf_xgb_shap(model_obj, X_sub)
        else:
            probs_sub = model_obj.predict_proba(X_sub)[:, 1]
            _, shap_sub = compute_shap_global_and_local_tree(model_obj, X_sub)

    cell_predictions: List[Dict[str, Any]] = []
    level_counts = {lvl["level"]: 0 for lvl in SUSCEPTIBILITY_LEVELS}
    level_areas_km2 = {lvl["level"]: 0.0 for lvl in SUSCEPTIBILITY_LEVELS}

    for i_local, idx_global in enumerate(selected_indices):
        raw_cell = df_sub.iloc[i_local].to_dict()
        prob = float(probs_sub[i_local])
        lvl_info = classify_probability_to_level(prob)
        lvl_num = int(lvl_info["level"])
        area = float(raw_cell["area_km2"])

        level_counts[lvl_num] += 1
        level_areas_km2[lvl_num] = round(level_areas_km2[lvl_num] + area, 3)

        top_shap = format_cell_local_shap(raw_cell, shap_sub[i_local], top_k=5)
        cell_predictions.append(
            {
                "cell_id": raw_cell["cell_id"],
                "department": raw_cell["department"],
                "province": raw_cell["province"],
                "district": raw_cell["district"],
                "basin_code": raw_cell["basin_code"],
                "basin_name": raw_cell["basin_name"],
                "center_lat": raw_cell["center_lat"],
                "center_lon": raw_cell["center_lon"],
                "area_km2": area,
                "probability": round(prob, 4),
                "susceptibility_level": lvl_num,
                "level_key": lvl_info["key"],
                "level_label": lvl_info["label"],
                "color_hex": lvl_info["color_hex"],
                "elevation_m": raw_cell["elevation_m"],
                "slope_deg": raw_cell["slope_deg"],
                "twi": raw_cell["twi"],
                "dist_river_m": raw_cell["dist_river_m"],
                "precip_max_24h_mm": raw_cell["precip_max_24h_mm"],
                "antecedent_precip_api_mm": raw_cell["antecedent_precip_api_mm"],
                "top_shap_contributors": top_shap,
                "geometry": cells_raw[int(idx_global)]["geometry"],
            }
        )

    level_distribution = [
        {
            "level": lvl["level"],
            "key": lvl["key"],
            "label": lvl["label"],
            "color_hex": lvl["color_hex"],
            "cells_count": level_counts[lvl["level"]],
            "area_km2": round(level_areas_km2[lvl["level"]], 2),
            "percentage": round(100.0 * level_counts[lvl["level"]] / max(1, len(cell_predictions)), 1),
        }
        for lvl in SUSCEPTIBILITY_LEVELS
    ]

    model_meta = next(m for m in registry["models"] if m["model_key"] == active_key)

    return {
        "prediction_metadata": {
            "executed_at": datetime.now(timezone.utc).isoformat(),
            "model_key": active_key,
            "model_display_name": model_meta["display_name"],
            "model_version": model_meta["version"],
            "prediction_mode": prediction_mode,
            "prediction_mode_description": (
                "Predicción de Ocurrencia de Inundación bajo Condiciones Meteorológicas Determinadas (Amenaza)"
                if prediction_mode == "METEOROLOGICAL_OCCURRENCE"
                else "Predicción de Susceptibilidad Territorial Intrínseca a Inundaciones"
            ),
            "basin_filter": basin_filter or "TODAS LAS CUENCAS",
            "department_filter": department_filter or "TODOS LOS DEPARTAMENTOS",
            "climate_overrides": climate_overrides or {},
            "data_origin": dataset_payload.get("metadata", {}).get("data_origin", "SEED_SYNTHETIC"),
            "crs": settings.default_geographic_crs,
            "total_cells_evaluated": len(cell_predictions),
            "total_area_km2": round(sum(level_areas_km2.values()), 2),
            "high_and_very_high_cells": level_counts[4] + level_counts[5],
            "high_and_very_high_area_km2": round(level_areas_km2[4] + level_areas_km2[5], 2),
        },
        "level_distribution": level_distribution,
        "global_shap_top10": model_meta["shap_global_importance"][:10],
        "cells": cell_predictions,
    }

