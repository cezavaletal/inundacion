"""
Página 08: Módulo de Usuarios, Roles y Bitácora de Auditoría Inmutable
Secciones 4.8 y 4.9 de PLAN.md
"""
from __future__ import annotations

import sys
from pathlib import Path

_ROOT_DIR = Path(__file__).resolve().parent.parent.parent
_BACKEND_DIR = _ROOT_DIR / "backend"

for _p in [str(_BACKEND_DIR), str(_ROOT_DIR)]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

import streamlit as st
import pandas as pd

from streamlit_app.modules.ui_helpers import (
    init_session_state,
    render_scientific_table,
    render_sidebar_data_controls,
)
from streamlit_app.modules.database import (
    log_audit_event,
    get_audit_logs,
    get_all_users,
)

init_session_state()
render_sidebar_data_controls()
log_audit_event("AUDITORIA", "Consulta de Módulo de Seguridad y Bitácora de Auditoría", username=st.session_state.username, role=st.session_state.user_role)

st.title("🛡️ Módulo de Gobernanza, Seguridad (RBAC) y Bitácora de Auditoría")
st.caption("Secciones 4.8 y 4.9 de PLAN.md: Control de acceso basado en roles y registro inmutable de operaciones.")
st.markdown("---")

# 1. Catálogo de Usuarios y Roles (RBAC)
st.subheader("👥 1. Administración de Usuarios, Roles y Perfiles")
users = get_all_users()
user_records = []
for u in users:
    user_records.append({
        "ID": u.id,
        "Usuario": u.username,
        "Nombre Completo": u.full_name,
        "Institución": u.institution,
        "Rol Asignado": u.role,
        "Email": u.email,
        "Estado": "Activo" if u.is_active else "Inactivo",
        "Fecha Creación": u.created_at.strftime("%Y-%m-%d %H:%M") if u.created_at else "N/A"
    })

df_users = pd.DataFrame(user_records)
render_scientific_table(
    title="Usuarios Registrados en el Sistema",
    df=df_users,
    explanation="Control de acceso basado en roles (RBAC) para segregación de funciones entre Administradores, Investigadores y Consultores.",
    key_prefix="tabla_usuarios_rbac"
)

st.markdown("---")

# 2. Bitácora de Auditoría Inmutable
st.subheader("📋 2. Bitácora Inmutable de Operaciones y Auditoría")
st.write(
    "Registra de manera estricta todas las entradas, salidas, modificaciones de datos, ejecuciones de modelos y "
    "descargas de reportes para garantizar máxima transparencia y cumplimiento normativo."
)

col_f1, col_f2 = st.columns([1, 2])
with col_f1:
    mod_filter = st.selectbox(
        "Filtrar por Módulo:",
        ["TODOS", "DASHBOARD", "EDA_INGESTA", "ENTRENAMIENTO", "EVALUACION", "EXPLICABILIDAD", "VISOR_GEOESPACIAL", "REPORTES", "SEGURIDAD", "AUDITORIA"]
    )
with col_f2:
    limit_count = st.slider("Cantidad de Registros a Mostrar:", 20, 200, 50, 10)

logs = get_audit_logs(limit=limit_count, module_filter=mod_filter)
log_records = []
for l in logs:
    log_records.append({
        "ID": l.id,
        "Fecha / Hora (UTC)": l.timestamp.strftime("%Y-%m-%d %H:%M:%S") if l.timestamp else "N/A",
        "Usuario": l.username,
        "Rol": l.role,
        "Módulo": l.module,
        "Acción Ejecutada": l.action,
        "Recurso": l.resource_id or "-",
        "Dirección IP": l.ip_address,
        "Estado": l.status
    })

df_logs = pd.DataFrame(log_records)

render_scientific_table(
    title=f"Registros de Auditoría Recientes ({len(df_logs)} entradas)",
    df=df_logs,
    explanation=(
        "Bitácora de auditoría inmutable que provee evidencia forense y trazabilidad total sobre cada acción "
        "ejecutada en la plataforma, cumpliendo con los estándares de gobernanza y control gubernamental."
    ),
    key_prefix="tabla_bitacora_auditoria"
)

