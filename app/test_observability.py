from fastapi.testclient import TestClient

from .config import Settings
from .db import Base
from .main import create_app


def test_observability(tmp_path):
    app = create_app(Settings(database_url=f"sqlite:///{tmp_path / 'metrics.db'}"))
    engine = app.state.session_factory.kw["bind"]
    Base.metadata.create_all(engine)
    try:
        client = TestClient(app)
        response = client.get("/health")
        assert response.status_code == 200
        assert len(response.headers["X-Request-ID"]) == 32
        assert client.get("/ready").status_code == 200
        metrics = client.get("/metrics")
        assert metrics.status_code == 200
        assert "secureops_http_requests_total" in metrics.text
        assert "secureops_http_duration_seconds_bucket" in metrics.text
        assert 'secureops_webhook_events{status="pending"} 0.0' in metrics.text
    finally:
        engine.dispose()
