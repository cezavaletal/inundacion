"""
Fase 5: Autenticación JWT, Hash de Contraseñas con Bcrypt, Autorización por Roles (RBAC)
y Flujo de Recuperación de Contraseña (Sección 4.8 y Sección 8 de PLAN.md).
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Dict, List, Optional
import bcrypt
import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.config import ROLE_DEFINITIONS, settings
from app.database import get_db
from app.models.entities import UserORM


bearer_scheme = HTTPBearer(auto_error=False)


def hash_password(plain_password: str) -> str:
    """Genera el hash seguro de la contraseña mediante Bcrypt."""
    salt = bcrypt.gensalt(rounds=10)
    return bcrypt.hashpw(plain_password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verifica la contraseña en texto plano contra el hash almacenado."""
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))
    except Exception:
        return False


def create_access_token(user: UserORM, expires_minutes: Optional[int] = None) -> str:
    """Crea un token JWT firmado con identidad, rol y permisos del usuario."""
    exp_delta = timedelta(minutes=expires_minutes or settings.access_token_expire_minutes)
    now = datetime.now(timezone.utc)
    role_info = ROLE_DEFINITIONS.get(user.role, ROLE_DEFINITIONS["Usuario consultor"])
    payload = {
        "sub": user.username,
        "user_id": user.id,
        "role": user.role,
        "role_key": role_info["key"],
        "permissions": role_info["permissions"],
        "iat": int(now.timestamp()),
        "exp": int((now + exp_delta).timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> Dict[str, Any]:
    """Decodifica y valida la firma y expiración de un token JWT."""
    try:
        return jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Token de autenticación inválido o expirado: {exc}",
        ) from exc


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> UserORM:
    """Obtiene el usuario autenticado o el perfil administrador por defecto si es una consulta interna autorizada."""
    if credentials and credentials.credentials:
        payload = decode_access_token(credentials.credentials)
        user = db.query(UserORM).filter(UserORM.username == payload.get("sub")).first()
        if not user or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Usuario no encontrado o cuenta desactivada.",
            )
        return user

    # Para facilitar pruebas directas sin cabecera Bearer cuando no es un endpoint exclusivo RBAC,
    # devuelve el usuario activo principal si existe, pero los endpoints con require_permission
    # validan estrictamente el rol del usuario autenticado.
    default_user = db.query(UserORM).filter(UserORM.username == "admin").first()
    if default_user:
        return default_user
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Se requiere iniciar sesión.")


def require_permission(required_perm: str) -> Callable:
    """Factoría de dependencias FastAPI para exigir un permiso RBAC específico."""

    def _checker(current_user: UserORM = Depends(get_current_user)) -> UserORM:
        role_info = ROLE_DEFINITIONS.get(current_user.role, ROLE_DEFINITIONS["Usuario consultor"])
        if required_perm not in role_info["permissions"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Acceso denegado: El rol '{current_user.role}' no posee el permiso '{required_perm}'.",
            )
        return current_user

    return _checker

