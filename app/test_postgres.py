import os
from concurrent.futures import ThreadPoolExecutor

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import func, select

from .db import create_session_factory
from .models import Incident, WebhookEvent
from .worker import process_one


def test_concurrent_workers(monkeypatch):
    url = os.getenv("SECUREOPS_TEST_POSTGRES_URL")
    if not url:
        pytest.skip("Dedicated PostgreSQL test database not configured")
    monkeypatch.setenv("DATABASE_URL", url)
    config = Config("alembic.ini")
    command.upgrade(config, "head")
    factory = create_session_factory(url)
    try:
        with factory.begin() as session:
            for index in range(12):
                session.add(WebhookEvent(
                    event_key=f"concurrency-{index}",
                    payload='{"event_key":"test","title":"Synthetic alert","severity":"high"}',
                    payload_digest="0" * 64,
                ))
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(lambda _: process_one(factory), range(24)))
        with factory() as session:
            assert session.scalar(select(func.count()).select_from(Incident)) == 12
            events = list(session.scalars(select(WebhookEvent)))
            assert len(events) == 12
            assert all(event.status == "processed" and event.attempts == 1 for event in events)
            assert len({event.incident_id for event in events}) == 12
    finally:
        factory.kw["bind"].dispose()
        command.downgrade(config, "base")
