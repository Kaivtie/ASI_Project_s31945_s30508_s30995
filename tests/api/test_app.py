import pytest
from fastapi.testclient import TestClient

import asi_project.api.app as api
from asi_project.api.schemas import PredictionResponse

API_KEY = "test-key"
AUTH_HEADERS = {"X-API-Key": API_KEY}

VALID_PAYLOAD = {
    "cap-diameter": 5.2,
    "stem-height": 8.1,
    "stem-width": 12.4,
    "cap-shape": "x",
    "cap-surface": "s",
    "cap-color": "n",
    "does-bruise-or-bleed": "f",
    "gill-attachment": "a",
    "gill-spacing": "c",
    "gill-color": "w",
    "stem-root": None,
    "stem-surface": None,
    "stem-color": "w",
    "veil-type": None,
    "veil-color": None,
    "has-ring": "f",
    "ring-type": None,
    "spore-print-color": None,
    "habitat": "d",
    "season": "a",
}


class FakePredictionService:
    model_version = "test-model-v1"

    def __init__(self, package_path):
        pass

    def predict(self, data):
        return PredictionResponse(
            label=1,
            positive_probability=0.87,
            model_version=self.model_version,
        )


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("API_KEY", API_KEY)
    monkeypatch.setenv("MODEL_PACKAGE_PATH", "unused-test-path")
    monkeypatch.setenv("PERSISTENCE_MODE", "disabled")
    monkeypatch.setattr(api, "PredictionService", FakePredictionService)

    with TestClient(api.app) as test_client:
        yield test_client


def test_healthz_is_public(client):
    response = client.get("/healthz")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "model_version": "test-model-v1",
        "persistence": "disabled",
    }


def test_predict_returns_prediction(client):
    response = client.post("/predict", json=VALID_PAYLOAD, headers=AUTH_HEADERS)

    assert response.status_code == 200
    assert response.json() == {
        "label": 1,
        "positive_probability": 0.87,
        "model_version": "test-model-v1",
    }


@pytest.mark.parametrize("headers", [{}, {"X-API-Key": "wrong-key"}])
def test_predict_rejects_missing_or_wrong_key(client, headers):
    response = client.post("/predict", json=VALID_PAYLOAD, headers=headers)

    assert response.status_code == 401


def test_predict_rejects_invalid_input(client):
    invalid_payload = {**VALID_PAYLOAD, "stem-height": "abc"}
    response = client.post("/predict", json=invalid_payload, headers=AUTH_HEADERS)

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "stem-height"]
