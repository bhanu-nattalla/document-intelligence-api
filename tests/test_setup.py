from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.main import app


def test_health_without_openai_key():
    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None, openai_api_key=None)
    try:
        response = TestClient(app).get("/health")
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "openai_configured": False}
