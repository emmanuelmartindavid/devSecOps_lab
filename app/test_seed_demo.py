import pytest
from sqlalchemy import func, select

from .db import Base, create_session_factory
from .models import Incident, IncidentEvent, User
from .seed_demo import SCENARIOS, seed_demo


def test_seed_demo_is_repeatable(tmp_path):
    factory = create_session_factory(f"sqlite:///{tmp_path / 'demo.db'}")
    engine = factory.kw["bind"]
    Base.metadata.create_all(engine)
    try:
        with factory.begin() as session:
            session.add(User(username="demo-admin", password_hash="unused fixture", role="admin"))
        with pytest.raises(ValueError):
            seed_demo(factory, "missing")
        assert seed_demo(factory, "demo-admin") == len(SCENARIOS)
        assert seed_demo(factory, "demo-admin") == 0
        with factory() as session:
            assert session.scalar(select(func.count()).select_from(Incident)) == len(SCENARIOS)
            assert session.scalar(select(func.count()).select_from(IncidentEvent)) == 13
            assert all(item.title.startswith("[DEMO]") for item in session.scalars(select(Incident)))
    finally:
        engine.dispose()
