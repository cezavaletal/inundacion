"""
Módulo de acceso a base de datos, autenticación de usuarios y bitácora de auditoría inmutable.
"""
from __future__ import annotations

import json
from typing import Any, Dict, List, Optional
from sqlalchemy import create_engine, desc
from sqlalchemy.orm import sessionmaker, Session

from streamlit_app.config import DB_PATH
from app.models.entities import UserORM, AuditLogORM
from app.core.security import verify_password, hash_password

engine = create_engine(f"sqlite:///{DB_PATH.as_posix()}", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Session:
    """Devuelve una nueva sesión de base de datos."""
    return SessionLocal()


def authenticate_user(username: str, password: str) -> Optional[UserORM]:
    """Verifica credenciales del usuario y retorna el objeto UserORM si es válido."""
    with get_db() as db:
        user = db.query(UserORM).filter(UserORM.username == username, UserORM.is_active == True).first()
        if user and verify_password(password, user.password_hash):
            return user
    return None


def log_audit_event(
    module: str,
    action: str,
    username: str = "admin",
    role: str = "Administrador",
    details: Optional[Dict[str, Any]] = None,
    resource_id: Optional[str] = None,
    status: str = "SUCCESS"
):
    """Registra una operación en la bitácora de auditoría inmutable."""
    try:
        with get_db() as db:
            entry = AuditLogORM(
                username=username,
                role=role,
                ip_address="127.0.0.1",
                module=module,
                action=action,
                resource_id=resource_id,
                status=status,
                details_json=json.dumps(details or {}, ensure_ascii=False)
            )
            db.add(entry)
            db.commit()
    except Exception as exc:
        print(f"Error al registrar auditoría: {exc}")


def get_audit_logs(limit: int = 100, module_filter: Optional[str] = None) -> List[AuditLogORM]:
    """Consulta los registros más recientes de la bitácora de auditoría."""
    with get_db() as db:
        q = db.query(AuditLogORM)
        if module_filter and module_filter != "TODOS":
            q = q.filter(AuditLogORM.module == module_filter)
        return q.order_by(desc(AuditLogORM.timestamp)).limit(limit).all()


def get_all_users() -> List[UserORM]:
    """Retorna la lista de usuarios del sistema."""
    with get_db() as db:
        return db.query(UserORM).all()
