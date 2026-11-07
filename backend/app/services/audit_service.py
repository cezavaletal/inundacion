"""
Fase 5 y 8: Servicio de Auditoría y Bitácora de Operaciones (Sección 4.9 de PLAN.md).
Registra inicio/cierre de sesión, usuario, rol, IP, módulo, acción, datasets, predicciones,
reportes y entrenamiento/selección de modelos.
"""
from __future__ import annotations

import json
from typing import Any, Dict, List, Optional
from fastapi import Request
from sqlalchemy.orm import Session

from app.models.entities import AuditLogORM, UserORM


def extract_client_ip(request: Optional[Request]) -> str:
    """Obtiene la dirección IP del cliente considerando cabeceras X-Forwarded-For cuando existen."""
    if request is None:
        return "127.0.0.1"
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client and request.client.host:
        return request.client.host
    return "127.0.0.1"


def record_audit_event(
    db: Session,
    module: str,
    action: str,
    user: Optional[UserORM] = None,
    username_fallback: str = "admin",
    role_fallback: str = "Administrador",
    ip_address: str = "127.0.0.1",
    resource_id: Optional[str] = None,
    status: str = "SUCCESS",
    details: Optional[Dict[str, Any]] = None,
) -> AuditLogORM:
    """Registra una entrada inmutable en la bitácora de auditoría."""
    entry = AuditLogORM(
        user_id=user.id if user else None,
        username=user.username if user else username_fallback,
        role=user.role if user else role_fallback,
        ip_address=ip_address,
        module=module,
        action=action,
        resource_id=resource_id,
        status=status,
        details_json=json.dumps(details or {}, ensure_ascii=False),
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry

