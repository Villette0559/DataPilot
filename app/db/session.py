from sqlalchemy import Engine, create_engine, event

from app.core.config import Settings, get_settings


def make_engine(url: str) -> Engine:
    engine = create_engine(url, pool_pre_ping=True)
    if engine.dialect.name == "sqlite":
        @event.listens_for(engine, "connect")
        def enable_foreign_keys(dbapi_connection, _record):
            dbapi_connection.execute("PRAGMA foreign_keys=ON")
    return engine


def admin_engine(settings: Settings | None = None) -> Engine:
    return make_engine((settings or get_settings()).sales_admin_url)


def reader_engine(settings: Settings | None = None) -> Engine:
    return make_engine((settings or get_settings()).sales_read_url)
