from __future__ import annotations

from contextlib import contextmanager
from typing import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.settings import settings


class Base(DeclarativeBase):
    """Base declarativa para os models do SQLAlchemy."""
    pass


def _build_engine() -> Engine:
    """
    Cria o engine principal do PostgreSQL.

    Usa psycopg (SQLAlchemy 2) com:
    - pool_pre_ping: evita conexões mortas no pool
    - future=True: compatibilidade estilo SQLAlchemy 2
    """
    return create_engine(
        settings.DATABASE_URL,
        pool_pre_ping=True,
        future=True,
        echo=False,
    )


engine: Engine = _build_engine()

SessionLocal = sessionmaker(
    bind=engine,
    class_=Session,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)


def get_db() -> Generator[Session, None, None]:
    """
    Dependência para FastAPI.

    Uso:
        @router.get("/rota")
        def minha_rota(db: Session = Depends(get_db)):
            ...
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def db_session() -> Generator[Session, None, None]:
    """
    Context manager para uso fora do Depends do FastAPI.

    Uso:
        with db_session() as db:
            ...
    """
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def create_all() -> None:
    """
    Cria todas as tabelas registradas em Base.metadata.
    Bom para começar. Depois você pode migrar para Alembic.
    """
    Base.metadata.create_all(bind=engine)


def drop_all() -> None:
    """
    Remove todas as tabelas registradas em Base.metadata.
    Use com cuidado.
    """
    Base.metadata.drop_all(bind=engine)


def test_connection() -> bool:
    """
    Faz um ping simples no banco.
    Retorna True se a conexão estiver funcionando.
    """
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


__all__ = [
    "Base",
    "SessionLocal",
    "create_all",
    "db_session",
    "drop_all",
    "engine",
    "get_db",
    "test_connection",
]
