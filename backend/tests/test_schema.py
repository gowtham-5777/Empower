from io import StringIO
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect
from sqlalchemy.schema import CreateTable
from sqlalchemy.dialects import postgresql

from app.core.config import get_settings
from app.db.base import Base
from app.db.session import make_engine


def test_all_21_tables_migrated_and_postgres_ddl(db):
    assert len(Base.metadata.tables) == 21
    assert "verification_document_blobs" in Base.metadata.tables
    tables = set(inspect(db.bind).get_table_names()) - {"alembic_version"}
    assert tables == set(Base.metadata.tables)
    for table in Base.metadata.sorted_tables:
        sql = str(CreateTable(table).compile(dialect=postgresql.dialect()))
        assert "CREATE TABLE" in sql
    worker_sql = str(CreateTable(Base.metadata.tables["worker_profiles"]).compile(dialect=postgresql.dialect()))
    assert "JSONB" in worker_sql


def test_migration_round_trip_and_no_drift(tmp_path, monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "database_url", "sqlite:///" + (tmp_path / "migration.db").as_posix())
    monkeypatch.setattr(settings, "direct_database_url", None)
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    command.upgrade(config, "head")
    command.check(config)
    command.downgrade(config, "base")
    engine = make_engine(settings.database_url)
    assert set(inspect(engine).get_table_names()) == {"alembic_version"}
    engine.dispose()
    command.upgrade(config, "head")


def test_direct_url_used_for_postgresql_offline_migration(monkeypatch):
    monkeypatch.setattr(get_settings(), "direct_database_url", "postgresql://example:example@localhost/empower")
    output = StringIO()
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"), output_buffer=output)
    command.upgrade(config, "head", sql=True)
    sql = output.getvalue()
    assert "CREATE TABLE users" in sql and "JSONB" in sql
    assert "uq_active_application" in sql and "WHERE status IN" in sql
