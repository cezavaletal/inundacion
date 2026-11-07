"""
Pruebas de validación de la Fase 4: Entrenamiento real de los 5 modelos de IA + Baseline AHP,
validación espacial/temporal, Bootstrap CI 95%, pruebas de McNemar y DeLong, y explicabilidad SHAP.
"""
import numpy as np

from app.adapters.seed_generator import load_or_create_seed_dataset
from app.ml.orchestrator import train_and_evaluate_all_models, run_spatial_prediction


def test_train_and_evaluate_all_six_models():
    """
    Verifica que los 5 modelos de IA y el modelo basado en reglas se entrenen realmente,
    calculen todas las métricas estadísticas y respondan la pregunta de investigación.
    """
    payload = load_or_create_seed_dataset()
    registry = train_and_evaluate_all_models(
        dataset_payload=payload,
        n_optuna_trials=5,
        n_bootstraps=300,
        force_retrain=True,
    )

    assert "champion_model_key" in registry
    assert len(registry["models"]) == 6

    expected_keys = {
        "RULE_BASELINE",
        "RANDOM_FOREST",
        "XGBOOST",
        "LIGHTGBM",
        "HYBRID_RF_XGB",
        "HYBRID_CNN_LSTM",
    }
    found_keys = {m["model_key"] for m in registry["models"]}
    assert found_keys == expected_keys

    baseline_model = next(m for m in registry["models"] if m["model_key"] == "RULE_BASELINE")
    champion_model = next(m for m in registry["models"] if m["is_selected_champion"] is True)

    # Verificar que el modelo campeón supere al índice basado en reglas en AUC-PR y Recall
    assert champion_model["metrics_test"]["pr_auc"] > baseline_model["metrics_test"]["pr_auc"]
    assert champion_model["metrics_test"]["roc_auc"] > baseline_model["metrics_test"]["roc_auc"]
    assert champion_model["metrics_test"]["recall"] >= 0.75

    # Verificar intervalos de confianza Bootstrap 95%, McNemar, DeLong y SHAP en cada modelo
    for m in registry["models"]:
        ci = m["bootstrap_ci_95"]
        for metric_key in ("accuracy", "precision", "recall", "specificity", "f1_score", "roc_auc", "pr_auc"):
            assert metric_key in ci
            assert ci[metric_key]["ci95_lower"] <= ci[metric_key]["ci95_upper"]

        assert "mcnemar" in m["vs_baseline_tests"]
        assert "delong" in m["vs_baseline_tests"]
        assert len(m["shap_global_importance"]) == 21
        assert len(m["spatial_generalization"]["blocks"]) == 5


def test_spatial_prediction_and_local_shap():
    """Verifica la ejecución de predicciones espaciales por cuenca, modo y escenario climático."""
    payload = load_or_create_seed_dataset()
    pred_res = run_spatial_prediction(
        dataset_payload=payload,
        basin_filter="UH-PIURA",
        prediction_mode="METEOROLOGICAL_OCCURRENCE",
        climate_overrides={"precipitation_multiplier": 1.25},
    )

    meta = pred_res["prediction_metadata"]
    assert meta["total_cells_evaluated"] == 80
    assert len(pred_res["level_distribution"]) == 5

    cell0 = pred_res["cells"][0]
    assert 0.0 <= cell0["probability"] <= 1.0
    assert cell0["susceptibility_level"] in {1, 2, 3, 4, 5}
    assert len(cell0["top_shap_contributors"]) == 5

