import secrets

from fastapi.testclient import TestClient

from .auth import current_user
from .config import Settings
from .db import Base
from .main import create_app
from .models import User


def test_incident_lifecycle(tmp_path):
    app = create_app(Settings(database_url=f"sqlite:///{tmp_path / 'incidents.db'}"))
    factory = app.state.session_factory
    Base.metadata.create_all(factory.kw["bind"])
    with factory.begin() as session:
        users = {role: User(username=role, role=role, password_hash=secrets.token_hex(32))
                 for role in ("admin", "analyst", "viewer")}
        session.add_all(users.values())
        session.flush()
    client = TestClient(app)
    try:
        assert client.get("/incidents").status_code == 503
        app.dependency_overrides[current_user] = lambda: users["viewer"]
        payload = {"title": "Synthetic alert", "severity": "high"}
        assert client.post("/incidents", json=payload).status_code == 403
        app.dependency_overrides[current_user] = lambda: users["analyst"]
        response = client.post("/incidents", json=payload)
        assert response.status_code == 201
        path = f"/incidents/{response.json()['id']}"
        assert client.get("/incidents", params={"severity": "high"}).json()[0]["title"] == payload["title"]
        assert client.get("/incidents", params={"severity": "low"}).json() == []
        assert client.patch(path + "/status", json={"status": "resolved"}).status_code == 409
        assert client.patch(path + "/assignee", json={"assignee_id": users["viewer"].id}).status_code == 422
        assert client.patch(path + "/assignee", json={"assignee_id": users["analyst"].id}).status_code == 200
        for status in ("investigating", "resolved"):
            assert client.patch(path + "/status", json={"status": status}).status_code == 200
        assert client.patch(path + "/status", json={"status": "open"}).status_code == 403
        app.dependency_overrides[current_user] = lambda: users["admin"]
        assert client.patch(path + "/status", json={"status": "open"}).status_code == 200
        app.dependency_overrides[current_user] = lambda: users["viewer"]
        assert client.get(path).json()["status"] == "open"
        events = client.get(path + "/events").json()
        assert [event["action"] for event in events] == [
            "created", "assigned", "status_changed", "status_changed", "status_changed"]
        assert events[-1]["actor_id"] == users["admin"].id
        assert client.get("/incidents/99999").status_code == 404
    finally:
        factory.kw["bind"].dispose()
