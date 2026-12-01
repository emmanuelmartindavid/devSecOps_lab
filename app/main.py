from fastapi import FastAPI

from .config import Settings
from .routes import router


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings.from_env()
    application = FastAPI(title=settings.app_name)
    application.state.settings = settings
    application.include_router(router)
    return application


app = create_app()
