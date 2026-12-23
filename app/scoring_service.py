"""Request validation and shared retrospective scoring for both local interfaces."""

from datetime import date
from pathlib import Path
from typing import Annotated, Literal

import pandas as pd
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from src.booking_scoring import (
    CUTOFF, MODEL_DIR, MODEL_IDS, MODEL_VERSION, SCOPE, THRESHOLD, load_model, score_model,
)


Count = Annotated[int, Field(strict=True, ge=0, le=2_147_483_647)]
Category = Annotated[str, StringConstraints(strict=True, strip_whitespace=True, min_length=1, max_length=64)]
CAVEATS = {
    "cancellation": "Raw probability with unverified booking-time availability and calibration.",
    "adr": "Historical daily-rate estimate with observed underprediction and unconfirmed currency.",
}
REJECTED = {
    "forecast": {
        "status": "rejected",
        "model_id": "ARIMA_100",
        "reason": "Final WAPE was 12.6720% versus 12.2003% for the naive baseline. The required 5% improvement failed.",
    },
    "segmentation": {
        "status": "rejected",
        "model_id": "KMEANS_P01_NO_CHANNEL_K4",
        "reason": "The Long-Lead profile was absent. The minimum cluster share was 0% versus the required 3%.",
    },
}


class BookingInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    arrival_date: date
    lead_time: Count
    stays_in_weekend_nights: Count
    stays_in_week_nights: Count
    adults: Count
    children: Count | None = None
    babies: Count
    hotel: Category
    meal: Category
    reserved_room_type: Category
    market_segment: Category
    distribution_channel: Category

    @field_validator("arrival_date", mode="before")
    @classmethod
    def check_iso_date(cls, value):
        if type(value) is date:
            return value
        if isinstance(value, str):
            try:
                parsed = date.fromisoformat(value)
            except ValueError:
                pass
            else:
                if parsed.isoformat() == value:
                    return parsed
        raise ValueError("Use an arrival date in YYYY-MM-DD format.")


class ScoreContext(BaseModel):
    model_id: str
    model_version: str
    training_cutoff: date
    score_scope: Literal["retrospective_demo"]
    caveat: str


class CancellationScore(ScoreContext):
    p_cancel: float = Field(ge=0, le=1)
    risk_flag: bool
    threshold: float


class ADRScore(ScoreContext):
    predicted_adr: float = Field(ge=0)


def load_available_models(directory: Path = MODEL_DIR):
    models, statuses = {}, {}
    for track, model_id in MODEL_IDS.items():
        status = {"model_id": model_id, "model_version": MODEL_VERSION}
        try:
            models[track] = load_model(track, directory)
        except FileNotFoundError:
            status.update(status="unavailable", reason="Build the matching local model package.")
        except Exception:
            # Keep artifact paths, deserialization details and request data out of responses.
            status.update(status="unavailable", reason="The local package is unreadable or incompatible.")
        else:
            status.update(status="ready")
        statuses[track] = status
    return models, {**statuses, **REJECTED}


def predict(track, model, booking: BookingInput):
    data = pd.DataFrame([booking.model_dump()])
    scored = score_model(track, model, data).iloc[0]
    context = {
        "model_id": MODEL_IDS[track], "model_version": MODEL_VERSION, "training_cutoff": CUTOFF,
        "score_scope": SCOPE, "caveat": CAVEATS[track],
    }
    if track == "cancellation":
        return CancellationScore(
            **context, p_cancel=float(scored["p_cancel"]),
            risk_flag=bool(scored["risk_flag"]), threshold=THRESHOLD,
        )
    return ADRScore(**context, predicted_adr=float(scored["predicted_adr"]))
