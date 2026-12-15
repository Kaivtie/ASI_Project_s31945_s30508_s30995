from pathlib import Path

import pandas as pd

from asi_project.api.schemas import PredictionRequest, PredictionResponse
from asi_project.data import normalize_input
from asi_project.model_package import load_model_package


class PredictionService:
    def __init__(self, package_path: Path) -> None:
        self.model, metadata = load_model_package(package_path)
        self.features = metadata["features"]
        self.model_version = metadata["git_sha"]

    def predict(self, data: PredictionRequest) -> PredictionResponse:
        record = data.model_dump(by_alias=True)
        frame = pd.DataFrame([record])
        features = normalize_input(frame[self.features])

        label = self.model.predict(features).iloc[0]
        probabilities = self.model.predict_proba(features)

        return PredictionResponse(
            label=int(label),
            positive_probability=float(probabilities[1].iloc[0]),
            model_version=self.model_version,
        )
