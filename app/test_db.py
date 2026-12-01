from alembic import command
from alembic.config import Config
from sqlalchemy import select

from .db import create_session_factory
from .models import Incident


def test_migration_and_persistence(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'test.db'}"
    monkeypatch.setenv("DATABASE_URL", url)
    config = Config("alembic.ini")
    command.upgrade(config, "head")
    factory = create_session_factory(url)
    try:
        with factory.begin() as session:
            session.add(Incident(title="Synthetic incident", severity="high"))
        with factory() as session:
            incident = session.scalar(select(Incident))
            assert incident.title == "Synthetic incident"
            assert incident.status == "open"
            assert incident.created_at is not None
        command.downgrade(config, "base")
    finally:
        factory.kw["bind"].dispose()
