
import sqlite3

from fastapi.testclient import TestClient

import asi_project.api.app as api
from tests.api.test_app import FakePredictionService, VALID_PAYLOAD


def test_prediction_saved_to_sqlite(monkeypatch, tmp_path):
    database_path = tmp_path / "predictions.db"

    monkeypatch.setenv("API_KEY", "test-key")
    monkeypatch.setenv("MODEL_PACKAGE_PATH", "unused-test-path")
    monkeypatch.setenv("PERSISTENCE_MODE", "sql")
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{database_path}")
    monkeypatch.setattr(api, "PredictionService", FakePredictionService)

    with TestClient(api.app) as client:
        response = client.post(
            "/predict",
            headers={"X-API-Key": "test-key"},
            json=VALID_PAYLOAD,
        )

        assert response.status_code == 200
        assert client.get("/healthz").json()["persistence"] == "sql"

    with sqlite3.connect(database_path) as connection:
        rows = connection.execute(
            "SELECT prediction, model_version FROM prediction_logs"
        ).fetchall()

    assert rows == [(1, "test-model-v1")]


def test_prediction_without_persistence(monkeypatch, tmp_path):
    database_path = tmp_path / "predictions.db"

    monkeypatch.setenv("API_KEY", "test-key")
    monkeypatch.setenv("MODEL_PACKAGE_PATH", "unused-test-path")
    monkeypatch.setenv("PERSISTENCE_MODE", "disabled")
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{database_path}")
    monkeypatch.setattr(api, "PredictionService", FakePredictionService)

    with TestClient(api.app) as client:
        response = client.post(
            "/predict",
            headers={"X-API-Key": "test-key"},
            json=VALID_PAYLOAD,
        )

        assert response.status_code == 200
        assert response.json()["label"] == 1
        assert client.get("/healthz").json()["persistence"] == "disabled"

    assert not database_path.exists()
