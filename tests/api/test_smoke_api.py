import httpx
import pytest
from fastapi.testclient import TestClient
from scripts.smoke_api import run_smoke

import asi_project.api.app as api
from tests.api.test_app import API_KEY, FakePredictionService


@pytest.fixture
def smoke_client(monkeypatch, tmp_path):
    database_url = f"sqlite:///{tmp_path / 'predictions.db'}"
    monkeypatch.setenv("API_KEY", API_KEY)
    monkeypatch.setenv("MODEL_PACKAGE_PATH", "unused")
    monkeypatch.setenv("DATABASE_URL", database_url)
    monkeypatch.setenv("PERSISTENCE_MODE", "sql")
    monkeypatch.setattr(api, "PredictionService", FakePredictionService)
    with TestClient(api.app) as client:
        yield client, database_url


def test_smoke_checks_new_record(smoke_client):
    client, database_url = smoke_client
    run_smoke(client, API_KEY, "sql", database_url)

    # Poprzedni, identyczny wynik nie wystarcza, jeśli zapis przestał działać.
    client.app.state.database_session = None
    with pytest.raises(ValueError, match="Brak nowego rekordu"):
        run_smoke(client, API_KEY, "sql", database_url)


def test_smoke_rejects_wrong_mode(smoke_client):
    client, _ = smoke_client
    with pytest.raises(ValueError, match="Oczekiwano trybu disabled"):
        run_smoke(client, API_KEY, "disabled")


def test_smoke_disabled_checks_model_version_without_database():
    def respond(request):
        if request.url.path == "/healthz":
            return httpx.Response(
                200, json={"status": "ok", "model_version": "v1", "persistence": "disabled"}
            )
        if request.headers.get("X-API-Key") != API_KEY:
            return httpx.Response(401)
        return httpx.Response(
            200, json={"label": 1, "positive_probability": 0.9, "model_version": "v2"}
        )

    with httpx.Client(transport=httpx.MockTransport(respond), base_url="http://test") as client:
        with pytest.raises(ValueError, match="Różne wersje modelu"):
            run_smoke(client, API_KEY, "disabled")
