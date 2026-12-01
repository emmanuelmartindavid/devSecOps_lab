import logging
import time

from sqlalchemy import select

from .config import Settings
from .db import create_session_factory
from .models import Incident, WebhookEvent
from .webhooks import Alert

logger = logging.getLogger(__name__)
MAX_ATTEMPTS = 3


def process_one(factory):
    with factory.begin() as session:
        event = session.scalar(
            select(WebhookEvent).where(WebhookEvent.status == "pending")
            .order_by(WebhookEvent.id).limit(1).with_for_update(skip_locked=True)
        )
        if event is None:
            return False
        event.attempts += 1
        try:
            with session.begin_nested():
                alert = Alert.model_validate_json(event.payload)
                incident = Incident(title=alert.title, description=alert.description,
                                    severity=alert.severity, status="open")
                session.add(incident)
                session.flush()
                event.incident_id = incident.id
                event.status = "processed"
        except Exception:
            logger.exception("Webhook processing failed for event %s", event.id)
            event.status = "failed" if event.attempts >= MAX_ATTEMPTS else "pending"
        return True


def main():
    logging.basicConfig(level=logging.INFO)
    factory = create_session_factory(Settings.from_env().database_url)
    try:
        while True:
            try:
                process_one(factory)
            except Exception:
                logger.exception("Webhook worker transaction failed")
            time.sleep(2)
    finally:
        factory.kw["bind"].dispose()


if __name__ == "__main__":
    main()
