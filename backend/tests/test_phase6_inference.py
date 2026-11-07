"""
Pruebas de validación de la Fase 6: Módulo de Inferencia Individual, Severidad
y Explicabilidad SHAP en Tiempo Real.
"""
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.inference_service import (
    PRESET_SCENARIOS,
    run_single_cell_inference,
)


client = TestClient(app)


def test_preset_scenarios_exist_and_consistent():
    """Verifica que existan los escenarios preconfigurados emblemáticos de Perú."""
    assert len(PRESET_SCENARIOS) >= 4
    assert "YAKU_PIURA" in PRESET_SCENARIOS
    assert "HUAYCO_RIMAC" in PRESET_SCENARIOS
    assert "TERRAZA_SEGURA" in PRESET_SCENARIOS

    yaku = PRESET_SCENARIOS["YAKU_PIURA"]
    assert yaku["features"]["precip_max_24h_mm"] > 100.0
    assert yaku["features"]["twi"] > 12.0


def test_single_cell_inference_yaku_high_risk():
    """Verifica que el escenario Ciclón Yaku resulte en alta severidad y valores SHAP consistentes."""
    features = PRESET_SCENARIOS["YAKU_PIURA"]["features"]
    res = run_single_cell_inference(features=features, model_key="RANDOM_FOREST", threshold=0.50)

    assert "probability" in res
    assert res["probability"] >= 0.50
    assert res["binary_decision"] == 1
    assert res["cenepred"]["level"] in (4, 5)
    assert res["cenepred"]["key"] in ("ALTO", "MUY_ALTO")
    assert res["severity_score"] >= 50.0

    # Verificación de pruebas estadísticas robustas (Intervalo Bootstrap 95%)
    assert "uncertainty" in res
    ci = res["uncertainty"]
    assert 0.0 <= ci["ci_95_lower"] <= ci["ci_95_upper"] <= 1.0

    # Verificación de explicabilidad SHAP local
    assert "shap" in res
    shap_data = res["shap"]
    assert len(shap_data["full_breakdown"]) == 21
    assert len(shap_data["top_triggering_factors"]) > 0

    # Verificación de protocolo de recomendaciones INDECI
    assert "indeci_protocol" in res
    proto = res["indeci_protocol"]
    assert "🔴" in proto["alert_level"] or "🟠" in proto["alert_level"]

    # Verificación de figuras renderizadas
    assert len(res["figures"]["waterfall_300dpi"]) > 5000
    assert len(res["figures"]["waterfall_600dpi"]) > 10000


def test_single_cell_inference_safe_terrace_low_risk():
    """Verifica que el escenario de terraza alta segura resulte en nivel Bajo o Muy Bajo."""
    features = PRESET_SCENARIOS["TERRAZA_SEGURA"]["features"]
    res = run_single_cell_inference(features=features, model_key="RANDOM_FOREST", threshold=0.50)

    assert res["probability"] < 0.40
    assert res["cenepred"]["level"] in (1, 2)
    assert res["cenepred"]["key"] in ("BAJO", "MUY_BAJO")
    assert res["severity_score"] < 40.0
    assert len(res["shap"]["top_mitigating_factors"]) > 0


def test_single_cell_api_endpoint():
    """Verifica la ejecución a través de la API REST /api/v1/predictions/single-cell."""
    features = PRESET_SCENARIOS["YAKU_PIURA"]["features"]
    r = client.post(
        "/api/v1/predictions/single-cell",
        json={
            "model_key": "RANDOM_FOREST",
            "threshold": 0.50,
            "features": features,
        },
    )
    assert r.status_code == 200
    data = r.json()
    assert "probability" in data
    assert "cenepred" in data
    assert "shap" in data
    assert "indeci_protocol" in data

    # Presets endpoint
    r_pre = client.get("/api/v1/predictions/presets")
    assert r_pre.status_code == 200
    assert "presets" in r_pre.json()

