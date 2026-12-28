from alembic import context
from sqlalchemy import create_engine, pool

from app.core.config import settings
from app.infra import identity_models as identity_models  # noqa: PLC0414
from app.infra.models import Base

if not settings.database_url:
    raise RuntimeError("Defina DATABASE_URL")
url = settings.database_url.get_secret_value()
if context.is_offline_mode():
    context.configure(url=url, target_metadata=Base.metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = create_engine(url, poolclass=pool.NullPool, hide_parameters=True)
    with engine.connect() as conn:
        context.configure(connection=conn, target_metadata=Base.metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()
