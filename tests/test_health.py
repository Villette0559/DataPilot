from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


def test_health() -> None:
    settings = Settings(
        app_name="DataPilot", app_env="test", app_version="0.1.0", _env_file=None
    )
    with TestClient(create_app(settings)) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "datapilot",
        "version": "0.1.0",
    }


def test_application_factory_uses_injected_settings() -> None:
    settings = Settings(
        app_name="TestPilot", app_env="test", app_version="9.9.9", _env_file=None
    )
    with TestClient(create_app(settings)) as client:
        response = client.get("/health")
        schema = client.get("/openapi.json")

    assert response.status_code == 200
    assert response.json()["service"] == "testpilot"
    assert response.json()["version"] == "9.9.9"
    assert schema.status_code == 200
    assert schema.json()["info"]["title"] == "TestPilot"
    assert schema.json()["info"]["version"] == "9.9.9"


def test_settings_read_environment(monkeypatch) -> None:
    monkeypatch.setenv("APP_NAME", "EnvPilot")
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("APP_VERSION", "2.0.0")
    settings = Settings(_env_file=None)

    assert settings.app_name == "EnvPilot"
    assert settings.app_env == "test"
    assert settings.app_version == "2.0.0"
