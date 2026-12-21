"""Sprawdza działające API na jednym wierszu z próbki CI."""

import argparse
import csv
import os
from pathlib import Path

import httpx
from dotenv import load_dotenv

from asi_project.api.schemas import PredictionRequest, PredictionResponse

SAMPLE = Path(__file__).resolve().parents[1] / "data/01_raw/sample.csv"


def sample_payload() -> dict:
    with SAMPLE.open(encoding="utf-8", newline="") as file:
        row = next(csv.DictReader(file))
    row.pop("class")
    request = PredictionRequest.model_validate({key: value or None for key, value in row.items()})
    return request.model_dump(by_alias=True)


def last_prediction(database_url: str):
    # W trybie disabled nie potrzebujemy połączenia ani sterownika bazy.
    from sqlalchemy import create_engine, select
    from sqlalchemy.pool import NullPool

    from asi_project.api.database import PredictionLog

    query = select(PredictionLog.id, PredictionLog.prediction, PredictionLog.model_version)
    with create_engine(database_url, poolclass=NullPool).connect() as connection:
        return connection.execute(query.order_by(PredictionLog.id.desc()).limit(1)).first()


def run_smoke(
    client: httpx.Client, api_key: str, expected_persistence: str, database_url: str | None = None
) -> None:
    response = client.get("/healthz")
    response.raise_for_status()
    health = response.json()
    if health.get("status") != "ok" or not health.get("model_version"):
        raise ValueError("Brak statusu ok lub wersji modelu w /healthz")
    if health.get("persistence") != expected_persistence:
        raise ValueError(
            f"Oczekiwano trybu {expected_persistence}, jest {health.get('persistence')}"
        )

    payload = sample_payload()
    for headers in ({}, {"X-API-Key": api_key + "-invalid"}):
        if client.post("/predict", json=payload, headers=headers).status_code != 401:
            raise ValueError("Oczekiwano 401 dla braku lub błędnego klucza")

    if expected_persistence == "sql":
        if not database_url:
            raise ValueError("Tryb sql wymaga DATABASE_URL")
        previous = last_prediction(database_url)

    response = client.post("/predict", json=payload, headers={"X-API-Key": api_key})
    response.raise_for_status()
    result = response.json()
    prediction = PredictionResponse.model_validate(result, strict=True)
    if type(result["label"]) is not int:
        raise ValueError("Etykieta musi być liczbą całkowitą")
    if prediction.model_version != health["model_version"]:
        raise ValueError("Różne wersje modelu w /predict i /healthz")

    if expected_persistence == "sql":
        current = last_prediction(database_url)
        if current is None or (previous is not None and current.id <= previous.id):
            raise ValueError("Brak nowego rekordu w prediction_logs")
        if (current.prediction, current.model_version) != (
            prediction.label,
            prediction.model_version,
        ):
            raise ValueError("Zapisana predykcja różni się od odpowiedzi API")
        print(f"Zapisano rekord id={current.id}")

    print(f"Smoke OK ({expected_persistence})", prediction.model_dump_json())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--expected-persistence", choices=["sql", "disabled"], required=True)
    args = parser.parse_args()
    load_dotenv(".env")
    api_key = os.getenv("API_KEY")
    if not api_key:
        parser.error("Ustaw API_KEY w środowisku lub w .env")

    with httpx.Client(base_url=args.base_url, timeout=30) as client:
        run_smoke(client, api_key, args.expected_persistence, os.getenv("DATABASE_URL"))


if __name__ == "__main__":
    main()
