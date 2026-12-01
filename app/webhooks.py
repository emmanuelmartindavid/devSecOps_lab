import hashlib
import hmac
import time
from typing import Annotated

from fastapi import APIRouter, Header, HTTPException, Request
from pydantic import Field, ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from starlette.concurrency import run_in_threadpool

from .incidents import IncidentCreate
from .models import WebhookEvent

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


class Alert(IncidentCreate):
    event_key: str = Field(min_length=1, max_length=200)


def persist(factory, alert, digest):
    try:
        with factory.begin() as session:
            event = WebhookEvent(event_key=alert.event_key, payload=alert.model_dump_json(),
                                 payload_digest=digest)
            session.add(event)
            session.flush()
            return {"id": event.id, "duplicate": False}
    except IntegrityError:
        with factory() as session:
            event = session.scalar(select(WebhookEvent).where(WebhookEvent.event_key == alert.event_key))
            if event is None:
                raise
            if event.payload_digest != digest:
                raise HTTPException(409, "Event key already used for different payload") from None
            return {"id": event.id, "duplicate": True}


@router.post("/alerts", status_code=202)
async def receive_alert(
    request: Request,
    x_timestamp: Annotated[str, Header(max_length=20)],
    x_signature: Annotated[str, Header(max_length=64)],
):
    key = request.app.state.settings.webhook_secret
    if len(key) < 32:
        raise HTTPException(503, "Webhook authentication is not configured")
    try:
        timestamp = int(x_timestamp)
    except ValueError:
        raise HTTPException(401, "Invalid webhook authentication") from None
    if abs(time.time() - timestamp) > 300:
        raise HTTPException(401, "Invalid webhook authentication")
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > 65536:
            raise HTTPException(413, "Payload too large")
        body.extend(chunk)
    expected = hmac.new(key.encode(), x_timestamp.encode() + b"." + body, hashlib.sha256).hexdigest()
    if not x_signature.isascii() or not hmac.compare_digest(expected, x_signature):
        raise HTTPException(401, "Invalid webhook authentication")
    try:
        alert = Alert.model_validate_json(body)
    except ValidationError:
        raise HTTPException(422, "Invalid alert payload") from None
    if not alert.title.strip() or not alert.event_key.strip():
        raise HTTPException(422, "Title and event key must not be blank")
    return await run_in_threadpool(persist, request.app.state.session_factory, alert,
                                   hashlib.sha256(body).hexdigest())
