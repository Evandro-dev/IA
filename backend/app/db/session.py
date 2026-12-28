from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import Settings


def create_database(cfg: Settings):
    engine = (
        create_async_engine(
            cfg.database_url.get_secret_value(),
            pool_pre_ping=True,
            pool_size=5,
            max_overflow=5,
            pool_timeout=5,
            hide_parameters=True,
            connect_args={"connect_timeout": 5},
        )
        if cfg.database_url
        else None
    )

    factory = async_sessionmaker(engine, expire_on_commit=False) if engine is not None else None
    return engine, factory
