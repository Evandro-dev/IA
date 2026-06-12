from .config import Settings, get_settings, settings

_DB_EXPORTS = {
    "Base",
    "SessionLocal",
    "create_all",
    "db_session",
    "drop_all",
    "engine",
    "get_db",
    "test_connection",
}


def __getattr__(name: str):
    if name in _DB_EXPORTS:
        from . import db

        return getattr(db, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "Base",
    "SessionLocal",
    "Settings",
    "create_all",
    "db_session",
    "drop_all",
    "engine",
    "get_db",
    "get_settings",
    "settings",
    "test_connection",
]
