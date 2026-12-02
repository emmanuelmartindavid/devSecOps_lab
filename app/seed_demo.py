"""Explicit synthetic fixtures for a disposable local demo database."""
import argparse
import json

from sqlalchemy import select

from .config import Settings
from .db import create_session_factory
from .models import Incident, IncidentEvent, User

SCENARIOS = (
    ("Repeated failed sign-ins", "high", "investigating"),
    ("Unexpected outbound connection", "critical", "open"),
    ("Expired internal certificate", "medium", "open"),
    ("Unrecognized test device", "low", "resolved"),
    ("Suspicious attachment in test inbox", "high", "open"),
)


def seed_demo(factory, username: str) -> int:
    created = 0
    with factory.begin() as session:
        actor = session.scalar(select(User).where(User.username == username))
        if actor is None or actor.role != "admin":
            raise ValueError("An existing administrator is required")
        for name, severity, status in SCENARIOS:
            title = f"[DEMO] {name}"
            if session.scalar(select(Incident.id).where(Incident.title == title)) is not None:
                continue
            incident = Incident(
                title=title, description="Synthetic portfolio fixture. No real incident data.",
                severity=severity, status=status, assignee_id=actor.id,
            )
            session.add(incident)
            session.flush()
            events = [("created", {"severity": severity}), ("assigned", {"from": None, "to": actor.id})]
            if status in {"investigating", "resolved"}:
                events.append(("status_changed", {"from": "open", "to": "investigating"}))
            if status == "resolved":
                events.append(("status_changed", {"from": "investigating", "to": "resolved"}))
            for action, detail in events:
                session.add(IncidentEvent(incident_id=incident.id, actor_id=actor.id,
                                          action=action, detail=json.dumps(detail)))
            created += 1
    return created


def main():
    parser = argparse.ArgumentParser(description="Add synthetic incidents to a disposable demo database")
    parser.add_argument("--admin", required=True)
    parser.add_argument("--confirm-demo", action="store_true", required=True)
    args = parser.parse_args()
    settings = Settings.from_env()
    if settings.environment not in {"development", "test"}:
        parser.error("Demo seeding is forbidden in production")
    factory = create_session_factory(settings.database_url)
    try:
        print(f"Created {seed_demo(factory, args.admin)} synthetic incidents")
    except ValueError as exc:
        parser.error(str(exc))
    finally:
        factory.kw["bind"].dispose()


if __name__ == "__main__":
    main()
