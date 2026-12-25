from alembic import context
from app.core.config import get_settings
from app.db.base import Base
from app.db.session import make_engine
from app.sales import models  # noqa: F401 - register metadata


def run_migrations_offline() -> None:
    context.configure(url=get_settings().sales_admin_url, target_metadata=Base.metadata,
                      literal_binds=True, dialect_opts={"paramstyle": "named"})
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine = make_engine(get_settings().sales_admin_url)
    try:
        with engine.connect() as connection:
            context.configure(connection=connection, target_metadata=Base.metadata)
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
