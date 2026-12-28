from alembic import context
from sqlalchemy import create_engine, pool

from app.core.config import settings
from app.db.models import metadata

if not settings.database_url:
    raise RuntimeError("Defina DATABASE_URL")
url = settings.database_url.get_secret_value()
if context.is_offline_mode():
    context.configure(url=url, target_metadata=metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = create_engine(url, poolclass=pool.NullPool, hide_parameters=True)
    with engine.connect() as conn:
        context.configure(connection=conn, target_metadata=metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()
