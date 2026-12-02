from fastapi.testclient import TestClient

from .main import create_app
from .rate_limit import RateLimiter


def test_login_limit():
    client = TestClient(create_app())
    for _ in range(10):
        assert client.post("/auth/login", json={}).status_code == 422
    response = client.post("/auth/login", json={})
    assert response.status_code == 429
    assert response.headers["Retry-After"] == "60"
    assert client.get("/health").status_code == 200


def test_bounded_clients():
    limiter = RateLimiter(max_clients=1)
    assert limiter.allow("first", 1)
    assert not limiter.allow("first", 1)
    assert not limiter.allow("second", 1)
    assert len(limiter.entries) == 1
