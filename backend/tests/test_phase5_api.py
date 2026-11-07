"""
Pruebas de validación de la Fase 5: Diseño de base de datos, autenticación JWT, RBAC y servicios REST Backend.
"""
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health_and_dashboard_endpoints():
    """Verifica el endpoint de salud y los indicadores del Dashboard Ejecutivo (4.1)."""
    r_health = client.get("/api/v1/health")
    assert r_health.status_code == 200
    assert r_health.json()["status"] == "ok"

    r_dash = client.get("/api/v1/dashboard/summary")
    assert r_dash.status_code == 200
    data = r_dash.json()
    assert data["kpis"]["total_analyzed_zones"] == 800
    assert data["kpis"]["data_origin"] == "SEED_SYNTHETIC"
    assert len(data["surface_by_susceptibility_level"]) == 5
    assert "model_key" in data["active_ai_model"]


def test_auth_login_rbac_and_password_reset():
    """Verifica login JWT, control de acceso por roles (RBAC) y recuperación de contraseña (4.8)."""
    # Login como Administrador
    r_login = client.post("/api/v1/auth/login", json={"username": "admin", "password": "Admin2026!"})
    assert r_login.status_code == 200
    admin_token = r_login.json()["access_token"]
    assert r_login.json()["user"]["role"] == "Administrador"

    # Login como Consultor (no tiene permiso para crear usuarios ni ejecutar predicciones)
    r_cons = client.post("/api/v1/auth/login", json={"username": "consultor", "password": "Consultor2026!"})
    assert r_cons.status_code == 200
    cons_token = r_cons.json()["access_token"]

    # Consultor intentando ejecutar predicción -> 403 Forbidden
    r_forbidden = client.post(
        "/api/v1/predictions/run",
        json={"basin_filter": "UH-PIURA", "prediction_mode": "METEOROLOGICAL_OCCURRENCE"},
        headers={"Authorization": f"Bearer {cons_token}"},
    )
    assert r_forbidden.status_code == 403

    # Administrador ejecutando predicción -> 200 OK
    r_pred = client.post(
        "/api/v1/predictions/run",
        json={
            "basin_filter": "UH-PIURA",
            "prediction_mode": "METEOROLOGICAL_OCCURRENCE",
            "precipitation_multiplier": 1.3,
        },
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert r_pred.status_code == 200
    assert r_pred.json()["prediction_metadata"]["total_cells_evaluated"] == 80

    # Flujo de restablecimiento de contraseña
    r_reset = client.post(
        "/api/v1/auth/reset-password",
        json={"username_or_email": "consultor", "new_password": "Consultor2026!"},
    )
    assert r_reset.status_code == 200
    assert r_reset.json()["status"] == "password_updated"


def test_geo_explorer_exposure_datasets_and_models_endpoints():
    """Verifica los endpoints de Explorador Geoespacial (4.2), Exposición (4.4), Datasets (4.5) y Modelos (4.6)."""
    r_geo = client.get("/api/v1/geo/explorer?basin_filter=UH-RIMAC")
    assert r_geo.status_code == 200
    assert len(r_geo.json()["cells"]) == 80
    assert len(r_geo.json()["legend_5_levels"]) == 5

    r_eda = client.get("/api/v1/geo/eda")
    assert r_eda.status_code == 200
    assert len(r_eda.json()["descriptive_stats"]) == 21

    r_exp = client.post("/api/v1/exposure/analyze", json={"basin_filter": "UH-PIURA"})
    assert r_exp.status_code == 200
    assert "population_raster_disclaimer" in r_exp.json()["conceptual_and_census_disclaimers"]

    r_ds = client.get("/api/v1/datasets")
    assert r_ds.status_code == 200
    assert len(r_ds.json()["datasets"]) >= 5

    r_mod = client.get("/api/v1/models")
    assert r_mod.status_code == 200
    assert len(r_mod.json()["models"]) == 6

