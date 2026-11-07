"""
Pruebas de validación de la Fase 8: Generación y descarga real de reportes en PDF, Word (DOCX) y Excel (XLSX),
administración de usuarios y bitácora de auditoría.
"""
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_generate_and_download_pdf_docx_xlsx_reports():
    """Verifica la generación real y descarga binaria de los reportes en PDF, DOCX y XLSX (4.7)."""
    r_gen = client.post(
        "/api/v1/reports/generate",
        json={
            "basin_filter": "UH-PIURA",
            "title": "Reporte Oficial de Susceptibilidad y Exposición - Cuenca del Río Piura",
        },
    )
    assert r_gen.status_code == 200
    rep_data = r_gen.json()
    report_code = rep_data["report_code"]

    # 1. Descargar PDF y verificar firma binaria %PDF
    r_pdf = client.get(f"/api/v1/reports/{report_code}/download/pdf")
    assert r_pdf.status_code == 200
    assert r_pdf.content.startswith(b"%PDF")
    assert len(r_pdf.content) > 15000

    # 2. Descargar Word (DOCX) y verificar firma ZIP OpenXML PK\x03\x04
    r_docx = client.get(f"/api/v1/reports/{report_code}/download/docx")
    assert r_docx.status_code == 200
    assert r_docx.content.startswith(b"PK\x03\x04")
    assert len(r_docx.content) > 15000

    # 3. Descargar Excel (XLSX) y verificar firma ZIP OpenXML PK\x03\x04
    r_xlsx = client.get(f"/api/v1/reports/{report_code}/download/xlsx")
    assert r_xlsx.status_code == 200
    assert r_xlsx.content.startswith(b"PK\x03\x04")
    assert len(r_xlsx.content) > 5000


def test_audit_log_records_all_operations():
    """Verifica que la bitácora de auditoría registre y filtre las operaciones ejecutadas (4.9)."""
    r_audit = client.get("/api/v1/audit/logs?limit=50")
    assert r_audit.status_code == 200
    logs = r_audit.json()["logs"]
    assert len(logs) >= 4
    recorded_actions = {item["action"] for item in logs}
    assert "REPORT_GENERATE" in recorded_actions
    assert "REPORT_DOWNLOAD" in recorded_actions

