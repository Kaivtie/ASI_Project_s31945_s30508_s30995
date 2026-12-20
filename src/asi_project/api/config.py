from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class APISettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    api_key: str = Field(min_length=1)
    model_package_path: Path
    persistence_mode: Literal["sql", "disabled"] = "disabled"
    database_url: str = "sqlite:///predictions.db"
