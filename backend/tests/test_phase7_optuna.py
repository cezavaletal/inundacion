"""
Pruebas unitarias y de integración para la Fase 7:
Módulo de Optimización Optuna UI, Visualización Científica de Trials y Persistencia en Producción.
"""
from __future__ import annotations

import json
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.optuna_service import (
    run_optuna_tuning,
    render_optimization_history_figure,
    render_param_importances_figure,
    render_parallel_coordinate_figure,
    render_slice_figure,
    get_plotly_optimization_history,
    get_plotly_param_importances,
    get_plotly_parallel_coordinate,
    get_plotly_slice,
    apply_optuna_hyperparameters_to_registry,
    MODELS_REGISTRY_PATH,
)
from streamlit_app.modules.optuna_bridge import (
    build_trials_dataframe,
    generate_trials_excel_workbook,
    export_best_params_to_json,
)


@pytest.fixture(scope="module")
def optuna_rf_study():
    """Ejecuta un estudio rápido de 4 trials para reutilizar en las aserciones de prueba."""
    study, summary = run_optuna_tuning(
        model_key="RANDOM_FOREST",
        target_metric="PR-AUC",
        n_trials=4,
        seed=42,
    )
    return study, summary


def test_run_optuna_tuning_study(optuna_rf_study):
    """Verifica que el estudio bayesiano TPE ejecute los trials y genere el resumen estructurado."""
    study, summary = optuna_rf_study

    assert len(study.trials) == 4
    assert summary["model_key"] == "RANDOM_FOREST"
    assert summary["target_metric"] == "PR-AUC"
    assert summary["best_score"] >= 0.50
    assert summary["best_trial_id"] in [t.number for t in study.trials]
    assert "n_estimators" in summary["best_params"]
    assert "max_depth" in summary["best_params"]
    assert len(summary["trials_records"]) == 4
    assert isinstance(summary["param_importances"], dict)
    assert len(summary["param_importances"]) > 0


def test_render_figures_dual_dpi(optuna_rf_study):
    """Verifica la generación de figuras científicas en 300 DPI y 600 DPI (calidad editorial)."""
    study, summary = optuna_rf_study

    # 1. Historial de convergencia
    png_hist_300 = render_optimization_history_figure(study, target_metric="PR-AUC", dpi=300)
    png_hist_600 = render_optimization_history_figure(study, target_metric="PR-AUC", dpi=600)
    assert len(png_hist_300) > 10000
    assert len(png_hist_600) > len(png_hist_300)

    # 2. Importancia de parámetros (fANOVA)
    png_imp_300 = render_param_importances_figure(study, summary["param_importances"], dpi=300)
    png_imp_600 = render_param_importances_figure(study, summary["param_importances"], dpi=600)
    assert len(png_imp_300) > 10000
    assert len(png_imp_600) > len(png_imp_300)

    # 3. Coordenadas paralelas
    png_pc_300 = render_parallel_coordinate_figure(study, target_metric="PR-AUC", dpi=300)
    png_pc_600 = render_parallel_coordinate_figure(study, target_metric="PR-AUC", dpi=600)
    assert len(png_pc_300) > 10000
    assert len(png_pc_600) > len(png_pc_300)

    # 4. Cortes marginales
    png_sl_300 = render_slice_figure(study, target_metric="PR-AUC", dpi=300)
    png_sl_600 = render_slice_figure(study, target_metric="PR-AUC", dpi=600)
    assert len(png_sl_300) > 10000
    assert len(png_sl_600) > len(png_sl_300)


def test_plotly_interactive_figures(optuna_rf_study):
    """Verifica que los generadores de gráficos interactivos Plotly retornen figuras válidas."""
    study, summary = optuna_rf_study

    f1 = get_plotly_optimization_history(study, target_metric="PR-AUC")
    assert f1 is not None and hasattr(f1, "data")
    assert len(f1.data) == 2  # Trials individuales + Mejor valor

    f2 = get_plotly_param_importances(study, summary["param_importances"])
    assert f2 is not None and hasattr(f2, "data")

    f3 = get_plotly_parallel_coordinate(study, target_metric="PR-AUC")
    assert f3 is not None and hasattr(f3, "data")

    f4 = get_plotly_slice(study, target_metric="PR-AUC")
    assert f4 is not None and hasattr(f4, "data")


def test_trials_dataframe_and_excel_export(optuna_rf_study):
    """Verifica la construcción del DataFrame de trials y la generación del libro Excel."""
    study, summary = optuna_rf_study

    df = build_trials_dataframe(summary)
    assert len(df) == 4
    assert "Trial #" in df.columns
    assert "Score (PR-AUC)" in df.columns
    assert "Estado" in df.columns

    excel_bytes = generate_trials_excel_workbook(df, summary)
    assert len(excel_bytes) > 2000
    assert excel_bytes[:2] == b"PK"  # Firma mágica de archivo Zip / OpenXML (.xlsx)

    json_str = export_best_params_to_json(summary)
    parsed_json = json.loads(json_str)
    assert parsed_json["model_key"] == "RANDOM_FOREST"
    assert "best_hyperparameters" in parsed_json


def test_apply_best_hyperparameters_to_registry(optuna_rf_study):
    """Verifica la persistencia de los hiperparámetros óptimos en el registro oficial."""
    _, summary = optuna_rf_study

    result = apply_optuna_hyperparameters_to_registry(
        model_key="RANDOM_FOREST",
        best_params=summary["best_params"],
        best_score=summary["best_score"],
        target_metric="PR-AUC",
        username="admin@cyds.gob.pe",
        role="Administrador",
    )

    assert result["status"] == "success"
    assert result["model_key"] == "RANDOM_FOREST"
    assert result["best_score"] == summary["best_score"]

    # Verificar lectura directa del archivo
    with open(MODELS_REGISTRY_PATH, "r", encoding="utf-8") as f:
        registry = json.load(f)

    rf_entry = next(m for m in registry["models"] if m["model_key"] == "RANDOM_FOREST")
    assert "optuna_optimized_at" in rf_entry["hyperparameters"]
    assert "optuna_best_pr_auc" in rf_entry["hyperparameters"]


def test_fastapi_optuna_endpoints():
    """Verifica los endpoints REST de Optuna en la API FastAPI."""
    client = TestClient(app)

    # 1. Login como administrador
    login_res = client.post("/api/v1/auth/login", json={"username": "admin", "password": "Admin2026!"})
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Endpoint de optimización
    opt_res = client.post(
        "/api/v1/models/optuna/optimize",
        headers=headers,
        json={
            "model_key": "RANDOM_FOREST",
            "target_metric": "PR-AUC",
            "n_trials": 3,
            "seed": 42,
        },
    )
    assert opt_res.status_code == 200
    summary = opt_res.json()
    assert summary["model_key"] == "RANDOM_FOREST"
    assert summary["n_trials"] == 3
    assert "best_score" in summary

    # 3. Endpoint de aplicación de mejores hiperparámetros
    apply_res = client.post(
        "/api/v1/models/optuna/apply-best",
        headers=headers,
        json={
            "model_key": "RANDOM_FOREST",
            "target_metric": "PR-AUC",
            "best_score": summary["best_score"],
            "best_params": summary["best_params"],
        },
    )
    assert apply_res.status_code == 200
    assert apply_res.json()["status"] == "success"
