import pytest
from fastapi.testclient import TestClient

from .config import Settings
from .main import app, create_app

client = TestClient(app)


def test_read_main():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"status": "success", "message": "DevSecOps Pipeline Active"}


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_factory_isolated_settings():
    first = create_app(Settings(environment="test"))
    second = create_app(Settings(environment="production"))
    assert first is not second
    assert first.state.settings.environment == "test"
    assert second.state.settings.environment == "production"
    assert TestClient(first).get("/openapi.json").json()["info"]["title"] == "SecureOps"


def test_environment_configuration(monkeypatch):
    monkeypatch.setenv("SECUREOPS_ENV", "test")
    assert Settings.from_env().environment == "test"
    monkeypatch.setenv("SECUREOPS_ENV", "invalid")
    with pytest.raises(ValueError, match="Invalid SECUREOPS_ENV"):
        Settings.from_env()
