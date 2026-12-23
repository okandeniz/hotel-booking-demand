"""Shared inference using only trusted, locally generated model packages."""

import json
from importlib.metadata import version

import joblib
import numpy as np
import pandas as pd

from src.frozen_snapshot import PREPARED_SHA256, ROOT, verify_file
from src.ml_features import SUPERVISED_CATEGORICAL, SUPERVISED_NUMERIC, build_booking_features
from src.ml_splits import FINAL_CUTOFF


MODEL_VERSION = "1.0.0"
MODEL_DIR = ROOT / "models" / MODEL_VERSION
SCOPE = "retrospective_demo"
THRESHOLD = 0.23
CUTOFF = FINAL_CUTOFF.date().isoformat()
FEATURES = SUPERVISED_NUMERIC + SUPERVISED_CATEGORICAL
MODEL_IDS = {"cancellation": "OPT_CAT_17", "adr": "OPT_HGB_11"}
DEPENDENCIES = ("numpy", "pandas", "scipy", "scikit-learn", "catboost", "joblib")
SCORE_COLUMNS = {
    "cancellation": ("p_cancel", "risk_flag"),
    "adr": ("predicted_adr",),
}


def dependency_versions():
    return {package: version(package) for package in DEPENDENCIES}


def load_model(track, directory=MODEL_DIR):
    """Load only a bundle built by this project in a trusted local directory."""
    model_path = directory / f"{track}.joblib"
    metadata = json.loads((directory / f"{track}.json").read_text(encoding="utf-8"))
    if (
        metadata["model_id"] != MODEL_IDS[track]
        or metadata["model_version"] != MODEL_VERSION
        or metadata["features"] != list(FEATURES)
        or metadata["snapshot_sha256"] != PREPARED_SHA256
        or metadata["training_cutoff"] != CUTOFF
        or metadata["live_deployment_approved"] is not False
        or metadata["versions"] != dependency_versions()
        or not metadata["parity_verified"]
    ):
        raise ValueError("Model package contract or environment mismatch.")
    verify_file(model_path, metadata["binary_sha256"])
    model = joblib.load(model_path)
    if tuple(model.feature_names_in_) != FEATURES:
        raise ValueError("Fitted pipeline feature order mismatch.")
    return model


def score_model(track, model, bookings):
    task = "classification" if track == "cancellation" else "regression"
    features = build_booking_features(bookings, task)
    if track == "cancellation":
        probability = model.predict_proba(features)[:, 1]
        if not np.isfinite(probability).all() or ((probability < 0) | (probability > 1)).any():
            raise ValueError("Invalid cancellation probability.")
        scores = {"p_cancel": probability, "risk_flag": probability >= THRESHOLD}
    elif track == "adr":
        adr = model.predict(features)
        if not np.isfinite(adr).all():
            raise ValueError("Invalid ADR prediction.")
        scores = {"predicted_adr": np.maximum(adr, 0.0)}
    else:
        raise ValueError("Unsupported model track.")
    return pd.DataFrame(scores, index=bookings.index)


def value_proxies(probability, adr, nights):
    """Compute proxies from aligned nonnegative rates and booked nights."""
    booked = adr * nights
    return booked, probability * booked, (1 - probability) * booked
