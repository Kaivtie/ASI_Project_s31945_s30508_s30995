from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from secrets import compare_digest
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.security import APIKeyHeader

from asi_project.api.config import APISettings
from asi_project.api.database import PredictionLog, create_database
from asi_project.api.logging_config import configure_logging
from asi_project.api.schemas import PredictionRequest, PredictionResponse
from asi_project.api.service import PredictionService

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    settings = APISettings()

    app.state.settings = settings
    app.state.logger = configure_logging()
    app.state.api_key = settings.api_key.encode("utf-8")
    app.state.prediction_service = PredictionService(settings.model_package_path)
    app.state.database_session = (
        create_database(settings.database_url) if settings.persistence_mode == "sql" else None
    )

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
    settings = request.app.state.settings

    return {
        "status": "ok",
        "model_version": service.model_version,
        "persistence": settings.persistence_mode,
    }


@app.post("/predict", dependencies=[Depends(require_api_key)])
def predict(data: PredictionRequest, request: Request) -> PredictionResponse:
    result = request.app.state.prediction_service.predict(data)

    database_session = request.app.state.database_session

    if database_session is not None:
        with database_session() as session:
            session.add(
                PredictionLog(
                    prediction=result.label,
                    model_version=result.model_version,
                )
            )
            session.commit()

    request.app.state.logger.info(
        "prediction_completed",
        extra={"model_version": result.model_version},
    )

    return result
