from fastapi import FastAPI

from .auth import router as auth_router
from .config import Settings
from .db import create_session_factory
from .incidents import router as incidents_router
from .observability import Observability
from .observability import router as observability_router
from .rate_limit import RateLimiter
from .routes import router
from .webhooks import router as webhook_router


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings.from_env()
    application = FastAPI(title=settings.app_name)
    application.state.settings = settings
    application.state.session_factory = create_session_factory(settings.database_url)
    application.middleware("http")(RateLimiter().middleware)
    application.state.observability = Observability()
    application.middleware("http")(application.state.observability.middleware)
    application.include_router(observability_router)
    application.include_router(router)
    application.include_router(auth_router)
    application.include_router(incidents_router)
    application.include_router(webhook_router)
    return application


app = create_app()
