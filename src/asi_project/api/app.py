import os
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path
from secrets import compare_digest
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.security import APIKeyHeader

from asi_project.api.schemas import PredictionRequest, PredictionResponse
from asi_project.api.service import PredictionService

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    api_key = os.environ["API_KEY"]
    if not api_key.strip():
        raise ValueError("API_KEY must not be empty")

    app.state.api_key = api_key.encode("utf-8")
    app.state.prediction_service = PredictionService(Path(os.environ["MODEL_PACKAGE_PATH"]))
    yield


app = FastAPI(lifespan=lifespan)


def require_api_key(
    request: Request,
    supplied_key: Annotated[str | None, Depends(api_key_header)],
) -> None:
    if supplied_key is None or not compare_digest(
        supplied_key.encode("utf-8"), request.app.state.api_key
    ):
        raise HTTPException(status_code=401, detail="Invalid or missing API key")


@app.get("/healthz")
def healthz(request: Request) -> dict[str, str]:
    service = request.app.state.prediction_service
    return {
        "status": "ok",
        "model_version": service.model_version,
        "persistence": "disabled",
    }


@app.post("/predict", dependencies=[Depends(require_api_key)])
def predict(data: PredictionRequest, request: Request) -> PredictionResponse:
    return request.app.state.prediction_service.predict(data)
