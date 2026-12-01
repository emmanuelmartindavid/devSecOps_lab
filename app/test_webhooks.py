import hashlib
import hmac
import json
import secrets
import time

from fastapi.testclient import TestClient
from sqlalchemy import func, select

from .config import Settings
from .db import Base
from .main import create_app
from .models import Incident, WebhookEvent
from .worker import process_one


def test_webhook_lifecycle(tmp_path):
    key = secrets.token_hex(32)
    app = create_app(Settings(database_url=f"sqlite:///{tmp_path / 'webhooks.db'}", webhook_secret=key))
    factory = app.state.session_factory
    Base.metadata.create_all(factory.kw["bind"])
    client = TestClient(app)

    def send(payload, timestamp=None, valid=True):
        body = json.dumps(payload).encode()
        stamp = str(int(time.time()) if timestamp is None else timestamp)
        signature = hmac.new(key.encode(), stamp.encode() + b"." + body, hashlib.sha256).hexdigest()
        return client.post("/webhooks/alerts", content=body, headers={
            "X-Timestamp": stamp, "X-Signature": signature if valid else secrets.token_hex(32),
        })

    try:
        payload = {"event_key": "synthetic-1", "title": "Synthetic alert", "severity": "high"}
        assert send(payload, valid=False).status_code == 401
        assert send(payload, timestamp=int(time.time()) - 600).status_code == 401
        assert send(dict(payload, severity="unknown")).status_code == 422
        response = send(payload)
        assert response.status_code == 202
        assert send(payload).json() == {"id": response.json()["id"], "duplicate": True}
        assert send(dict(payload, title="Different")).status_code == 409
        assert process_one(factory)
        assert not process_one(factory)
        with factory() as session:
            event = session.get(WebhookEvent, response.json()["id"])
            assert event.status == "processed"
            assert event.attempts == 1
            assert session.get(Incident, event.incident_id).title == payload["title"]
            assert session.scalar(select(func.count()).select_from(Incident)) == 1
        with factory.begin() as session:
            session.add(WebhookEvent(event_key="invalid", payload="{}", payload_digest="0" * 64))
        for _ in range(3):
            assert process_one(factory)
        assert not process_one(factory)
        with factory() as session:
            event = session.scalar(select(WebhookEvent).where(WebhookEvent.event_key == "invalid"))
            assert event.status == "failed"
            assert event.attempts == 3
    finally:
        factory.kw["bind"].dispose()
