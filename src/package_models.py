"""Fit the two exact frozen configurations and publish a verified local release."""

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

import joblib
import numpy as np
import pandas as pd
from catboost import CatBoostClassifier
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.pipeline import Pipeline
from threadpoolctl import threadpool_limits

from src.booking_scoring import (
    CUTOFF, FEATURES, MODEL_DIR, MODEL_IDS, MODEL_VERSION, SCOPE, THRESHOLD,
    dependency_versions, load_model, score_model,
)
from src.frozen_snapshot import (
    HASHES, HOLDOUT_ROWS, OBSERVATION_END, PREPARED_SHA256, RESEARCH_DIR,
    fingerprint, frozen_holdout, load_snapshot, verify_evaluation_eligibility,
    verify_file, verify_manifest,
)
from src.ml_features import SUPERVISED_CATEGORICAL, SUPERVISED_NUMERIC, build_booking_features
from src.ml_preprocessing import build_preprocessor
from src.ml_splits import final_training_positions, split_booking_positions


TRAINING = {
    "cancellation": ("classification", "is_canceled", 97842),
    "adr": ("regression", "adr_for_analysis", 97841),
}
# Research CSV serialization roundoff on probability and original ADR scales.
TOLERANCES = {"p_cancel": 1e-12, "predicted_adr": 1e-8}


def build_pipeline(track, config):
    numeric, categorical = config["numeric_groups"], config["categorical_columns"]
    if (
        numeric != {"P00": list(SUPERVISED_NUMERIC)}
        or categorical != list(SUPERVISED_CATEGORICAL)
        or config["sparse_output"] is not False
        or config["training_cutoff"] != CUTOFF
        or config["research_decision"] != "GO"
        or config["final_holdout_records"] != HOLDOUT_ROWS
    ):
        raise ValueError("Unexpected frozen feature, cohort or acceptance contract.")
    if track == "cancellation":
        if (
            config["config_id"] != MODEL_IDS[track]
            or config["estimator"] != "CatBoostClassifier"
            or config["calibration_method"] != "Raw"
            or config["threshold"] != THRESHOLD
            or config["rare_min_frequency"] != 0.005
            or config["dataset_sha256"] != PREPARED_SHA256
            or config["observation_end_exclusive"] != OBSERVATION_END
        ):
            raise ValueError("Unexpected frozen cancellation configuration.")
        estimator = CatBoostClassifier(**config["parameters"])
        step = "classifier"
    else:
        if (
            track != "adr"
            or config["model_id"] != MODEL_IDS[track]
            or config["family"] != "HistGradientBoostingRegressor"
            or config["target_transform"] != "raw"
            or config["prediction_lower_bound"] != 0.0
            or config["rare_min_frequency"] is not None
            or config["processed_sha256"] != PREPARED_SHA256
            or config["features"] != list(FEATURES)
            or config["label_observation_end"] != OBSERVATION_END
        ):
            raise ValueError("Unexpected frozen ADR configuration.")
        estimator = HistGradientBoostingRegressor(**config["estimator_params"])
        step = "regressor"
    preprocessor = build_preprocessor(
        numeric, categorical, rare_min_frequency=config["rare_min_frequency"], sparse_output=False,
    )
    return Pipeline([("preprocessor", preprocessor), (step, estimator)])


def compare_frozen_scores(track, scores, reference):
    scored = scores.set_index("source_row_id")
    frozen = reference.set_index("source_row_id")
    if (
        len(scored) != HOLDOUT_ROWS
        or not scored.index.is_unique
        or not frozen.index.is_unique
        or set(scored.index) != set(frozen.index)
        or not frozen["model_id"].eq(MODEL_IDS[track]).all()
        or not frozen["training_cutoff"].eq(CUTOFF).all()
        or not frozen["score_scope"].eq("final_holdout").all()
    ):
        raise ValueError(f"{track} frozen IDs, cutoff or scope mismatch.")
    frozen = frozen.loc[scored.index]
    column = "p_cancel" if track == "cancellation" else "predicted_adr"
    difference = (scored[column] - frozen[column]).abs()
    max_difference = float(difference.max())
    if difference.isna().any() or max_difference > TOLERANCES[column]:
        raise ValueError(
            f"{track} frozen parity failed: max difference {max_difference:.16g} "
            f"exceeds {TOLERANCES[column]:g} or a score is missing."
        )
    if track == "cancellation" and not scored["risk_flag"].astype(int).equals(
        frozen["risk_flag"].astype(int)
    ):
        raise ValueError("Frozen risk flags differ.")
    return max_difference


def fit_release(output=MODEL_DIR):
    """Promote a release only after both frozen and serializer parity checks pass."""
    if output.exists():
        raise FileExistsError(f"Release already exists: {output.name}.")
    verify_manifest()
    bookings = load_snapshot()
    development_positions, _ = split_booking_positions(bookings)
    development = bookings.iloc[development_positions]
    holdout = frozen_holdout(bookings)
    verify_evaluation_eligibility(holdout)
    output.parent.mkdir(parents=True, exist_ok=True)
    summary = {}
    with TemporaryDirectory(prefix=".packaging-", dir=output.parent) as staging:
        release = Path(staging) / "release"
        release.mkdir()
        for track, (task, target, expected_count) in TRAINING.items():
            config_path = RESEARCH_DIR / track / "frozen_config.json"
            config = json.loads(config_path.read_text(encoding="utf-8"))
            train = development.iloc[final_training_positions(development, task)]
            if len(train) != expected_count or len(train) != config["final_training_records"]:
                raise ValueError(f"{track} training eligibility count mismatch.")
            model = build_pipeline(track, config)
            with threadpool_limits(limits=4):
                model.fit(
                    build_booking_features(train, task),
                    train[target].astype(int if task == "classification" else float),
                )
                scores = score_model(track, model, holdout)
            reference_path = RESEARCH_DIR / track / "holdout_predictions.csv"
            verify_file(reference_path, HASHES[reference_path])
            reference = pd.read_csv(reference_path)
            max_difference = compare_frozen_scores(
                track, scores.assign(source_row_id=holdout["source_row_id"]), reference,
            )
            binary = release / f"{track}.joblib"
            joblib.dump(model, binary)
            metadata = {
                "model_id": MODEL_IDS[track],
                "model_version": MODEL_VERSION,
                "features": list(FEATURES),
                "snapshot_sha256": PREPARED_SHA256,
                "frozen_config_sha256": HASHES[config_path],
                "binary_sha256": fingerprint(binary),
                "training_cutoff": CUTOFF,
                "date_basis": "derived_booking_date",
                "trained_at_utc": datetime.now(UTC).isoformat(),
                "training_records": len(train),
                "holdout_records": len(holdout),
                "scope": SCOPE,
                "live_deployment_approved": False,
                "research_decision": "GO",
                "versions": dependency_versions(),
                "frozen_configuration": config,
                "frozen_max_abs_difference": max_difference,
                "frozen_absolute_tolerance": TOLERANCES[next(iter(scores.columns))],
                "parity_verified": True,
                "limitations": [
                    "Original booking-time feature availability is unverified.",
                    "Arrival-selected records and mature labels constrain coverage.",
                    "Raw probabilities have no certified calibration." if track == "cancellation"
                    else "Historical ADR is systematically underpredicted. Currency is unconfirmed.",
                ],
            }
            (release / f"{track}.json").write_text(
                json.dumps(metadata, indent=2) + "\n", encoding="utf-8",
            )
            with threadpool_limits(limits=4):
                reloaded = score_model(track, load_model(track, release), holdout)
            pd.testing.assert_frame_equal(scores, reloaded, check_exact=True)
            summary[track] = {
                "training": len(train), "matched_holdout": len(holdout),
                "research_max_abs_difference": max_difference, "reload_max_abs_difference": 0.0,
            }
        verify_manifest()
        release.rename(output)
    return summary


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    print(json.dumps(fit_release(), indent=2))
