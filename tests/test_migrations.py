from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect
from app.core.config import get_settings


def test_migration_roundtrip(tmp_path, monkeypatch):
    url = 'sqlite:///' + (tmp_path / 'migration.db').as_posix()
    monkeypatch.setenv('SALES_ADMIN_URL', url)
    get_settings.cache_clear()
    engine = create_engine(url)
    config = Config('alembic.ini')
    try:
        command.upgrade(config, 'head')
        assert {'regions','customers','products','orders','order_items'} <= set(inspect(engine).get_table_names())
        command.check(config)
        command.downgrade(config, 'base')
        assert set(inspect(engine).get_table_names()) <= {'alembic_version'}
        command.upgrade(config, 'head')
        command.check(config)
    finally:
        engine.dispose()
        get_settings.cache_clear()
