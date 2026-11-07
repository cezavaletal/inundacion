"""
Capa de conexión a Base de Datos Relacional y Geoespacial (PostgreSQL + PostGIS en producción/Docker
con soporte automático de motor local SQLite para ejecución inmediata).
"""
from __future__ import annotations

from typing import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings


connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(
    settings.database_url,
    connect_args=connect_args,
    future=True,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)


class Base(DeclarativeBase):
    """Clase base declarativa de SQLAlchemy 2.0."""


def get_db() -> Generator[Session, None, None]:
    """Dependencia de FastAPI para proveer sesión transaccional por petición."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

