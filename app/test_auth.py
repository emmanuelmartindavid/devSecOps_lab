import secrets

import pytest
from fastapi.testclient import TestClient

from .auth import password_hasher
from .config import Settings
from .db import Base
from .main import create_app
from .models import User


@pytest.fixture
def auth_client(tmp_path):
    application = create_app(Settings(database_url=f"sqlite:///{tmp_path / 'auth.db'}", jwt_secret=secrets.token_hex(32)))
    factory = application.state.session_factory
    Base.metadata.create_all(factory.kw["bind"])
    password = secrets.token_urlsafe(20)
    with factory.begin() as session:
        for role in ("admin", "viewer"):
            session.add(User(username=role, password_hash=password_hasher.hash(password), role=role))
    yield TestClient(application), password
    factory.kw["bind"].dispose()


def test_login_and_roles(auth_client):
    client, password = auth_client
    for role, expected in (("admin", 200), ("viewer", 403)):
        response = client.post("/auth/login", json={"username": role, "password": password})
        assert response.status_code == 200
        headers = {"Authorization": "Bearer " + response.json()["access_token"]}
        assert client.get("/auth/me", headers=headers).json()["role"] == role
        assert client.get("/auth/admin", headers=headers).status_code == expected


def test_invalid_credentials(auth_client):
    client, password = auth_client
    assert client.post("/auth/login", json={"username": "missing", "password": password}).status_code == 401
    assert client.get("/auth/me").status_code == 401
    assert client.get("/auth/me", headers={"Authorization": "Bearer invalid"}).status_code == 401


def test_unconfigured_auth():
    client = TestClient(create_app(Settings()))
    assert client.get("/auth/me").status_code == 503
