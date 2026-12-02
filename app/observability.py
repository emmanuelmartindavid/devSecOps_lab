import json
import logging
from time import perf_counter
from uuid import uuid4

from fastapi import APIRouter, Request, Response
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)
from sqlalchemy import func, select, text
from sqlalchemy.exc import SQLAlchemyError

from .models import WebhookEvent

router = APIRouter()
logger = logging.getLogger("uvicorn.error.secureops.requests")


class Observability:
    def __init__(self):
        self.registry = CollectorRegistry()
        self.requests = Counter("secureops_http_requests_total", "HTTP requests",
                                ["method", "route", "status"], registry=self.registry)
        self.duration = Histogram("secureops_http_duration_seconds", "HTTP duration",
                                  ["method", "route"], registry=self.registry)

    async def middleware(self, request: Request, call_next):
        request_id = uuid4().hex
        request.state.request_id = request_id
        start = perf_counter()
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
            response.headers["X-Request-ID"] = request_id
            return response
        finally:
            route = getattr(request.scope.get("route"), "path", "unmatched")
            method = request.method if request.method in {"GET", "POST", "PATCH", "PUT", "DELETE", "HEAD", "OPTIONS"} else "OTHER"
            elapsed = perf_counter() - start
            self.requests.labels(method, route, str(status)).inc()
            self.duration.labels(method, route).observe(elapsed)
            logger.info(json.dumps({"request_id": request_id, "method": method,
                                    "route": route, "status": status, "duration_ms": round(elapsed * 1000, 2)}))


@router.get("/metrics", include_in_schema=False)
def metrics(request: Request):
    registry = request.app.state.observability.registry

    snapshot = CollectorRegistry()
    gauge = Gauge("secureops_webhook_events", "Durable webhook events by status",
                  ["status"], registry=snapshot)
    try:
        with request.app.state.session_factory() as session:
            counts = dict(session.execute(
                select(WebhookEvent.status, func.count()).group_by(WebhookEvent.status)
            ).all())
        for status in ("pending", "processed", "failed"):
            gauge.labels(status).set(counts.get(status, 0))
    except SQLAlchemyError:
        return Response(status_code=503)
    return Response(generate_latest(registry) + generate_latest(snapshot),
                    media_type=CONTENT_TYPE_LATEST)


@router.get("/ready")
def readiness(request: Request):
    try:
        with request.app.state.session_factory() as session:
            session.execute(text("SELECT 1"))
    except SQLAlchemyError:
        return Response(status_code=503)
    return {"status": "ready"}
