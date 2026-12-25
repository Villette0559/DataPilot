from fastapi import FastAPI

from app.core.config import Settings, get_settings


def create_app(settings: Settings | None = None) -> FastAPI:
    config = settings if settings is not None else get_settings()
    application = FastAPI(
        title=config.app_name,
        description="AI Agent for Enterprise Data Analytics",
        version=config.app_version,
    )

    @application.get("/health", tags=["system"])
    def health_check() -> dict[str, str]:
        return {
            "status": "ok",
            "service": config.app_name.lower(),
            "version": config.app_version,
        }

    return application


app = create_app()
