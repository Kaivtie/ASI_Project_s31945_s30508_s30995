
from asi_project.api.database import PredictionLog


class PredictionRepository:
    def __init__(self, session_factory):
        self.session_factory = session_factory

    def save(self, prediction: int, model_version: str) -> None:
        with self.session_factory() as session:
            session.add(
                PredictionLog(
                    prediction=prediction,
                    model_version=model_version,
                )
            )
            session.commit()
