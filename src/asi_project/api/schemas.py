from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class PredictionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cap_diameter: float = Field(alias="cap-diameter")
    stem_height: float = Field(alias="stem-height")
    stem_width: float = Field(alias="stem-width")
    cap_shape: str | None = Field(alias="cap-shape")
    cap_surface: str | None = Field(alias="cap-surface")
    cap_color: str | None = Field(alias="cap-color")
    does_bruise_or_bleed: str | None = Field(alias="does-bruise-or-bleed")
    gill_attachment: str | None = Field(alias="gill-attachment")
    gill_spacing: str | None = Field(alias="gill-spacing")
    gill_color: str | None = Field(alias="gill-color")
    stem_root: str | None = Field(alias="stem-root")
    stem_surface: str | None = Field(alias="stem-surface")
    stem_color: str | None = Field(alias="stem-color")
    veil_type: str | None = Field(alias="veil-type")
    veil_color: str | None = Field(alias="veil-color")
    has_ring: str | None = Field(alias="has-ring")
    ring_type: str | None = Field(alias="ring-type")
    spore_print_color: str | None = Field(alias="spore-print-color")
    habitat: str | None
    season: str | None


class PredictionResponse(BaseModel):
    label: Literal[0, 1]
    positive_probability: float = Field(ge=0, le=1)
    model_version: str
