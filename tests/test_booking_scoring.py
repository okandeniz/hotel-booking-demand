"""Critical inference and frozen parity checks on isolated data."""

import pandas as pd
import pytest
from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.pipeline import make_pipeline

from src import package_models
from src.batch_scores import build_batch
from src.booking_scoring import SCORE_COLUMNS, score_model
from src.frozen_snapshot import verify_evaluation_eligibility
from src.ml_features import SUPERVISED_CATEGORICAL, SUPERVISED_NUMERIC, build_booking_features
from src.ml_preprocessing import build_preprocessor


@pytest.fixture
def booking_examples():
    return pd.DataFrame({
        "source_row_id": [901, 900],
        "arrival_date": pd.to_datetime(["2017-08-15", "2017-06-04"]),
        "total_nights": [0, 2],
        "adr_for_analysis": [None, 0.0],
        **{column: [1, 2] for column in SUPERVISED_NUMERIC},
        **{column: ["Known", "Known"] for column in SUPERVISED_CATEGORICAL[:-2]},
    })


@pytest.fixture
def toy_models(booking_examples):
    features = build_booking_features(booking_examples, "classification")
    models = {}
    for track, estimator, labels in (
        ("cancellation", DummyClassifier(strategy="prior"), [0, 1]),
        ("adr", DummyRegressor(strategy="constant", constant=-1), [0, 2]),
    ):
        preprocessor = build_preprocessor(
            {"P00": list(SUPERVISED_NUMERIC)}, list(SUPERVISED_CATEGORICAL),
            rare_min_frequency=0.005 if track == "cancellation" else None,
            sparse_output=False,
        )
        models[track] = make_pipeline(preprocessor, estimator).fit(features, labels)
    return models


def test_batch_separates_outcomes_and_preserves_zero_and_missing(booking_examples, toy_models):
    modified = booking_examples.assign(hotel="Unseen", children=None, is_canceled=1)
    batch = build_batch(modified, toy_models)
    assert batch["source_row_id"].tolist() == [901, 900]
    assert batch["p_cancel"].tolist() == [0.5, 0.5]
    assert batch["risk_flag"].tolist() == [1, 1]
    assert batch["predicted_adr"].tolist() == [0.0, 0.0]
    assert batch["estimated_expected_value"].tolist() == [0.0, 0.0]
    assert batch["recorded_booked_value"].isna().tolist() == [True, False]
    assert batch["recorded_booked_value"].iloc[1] == 0.0
    assert {"adr_for_analysis", "is_canceled"}.isdisjoint(batch.columns)
    for track, model in toy_models.items():
        assert tuple(score_model(track, model, modified).columns) == SCORE_COLUMNS[track]
    with pytest.raises(ValueError, match="unique"):
        build_batch(modified.assign(source_row_id=1), toy_models)


def test_frozen_parity_joins_by_id_and_rejects_material_drift(monkeypatch):
    monkeypatch.setattr(package_models, "HOLDOUT_ROWS", 2)
    reference = pd.DataFrame({
        "source_row_id": [1, 2], "p_cancel": [0.14, 0.5], "risk_flag": [0, 1],
        "model_id": "OPT_CAT_17", "training_cutoff": "2017-04-01", "score_scope": "final_holdout",
    })
    scored = pd.DataFrame({"source_row_id": [2, 1], "p_cancel": [0.5, 0.14], "risk_flag": [1, 0]})
    assert package_models.compare_frozen_scores("cancellation", scored, reference) == 0.0
    with pytest.raises(ValueError, match="flags"):
        package_models.compare_frozen_scores("cancellation", scored.assign(risk_flag=0), reference)
    with pytest.raises(ValueError, match="parity"):
        package_models.compare_frozen_scores("cancellation", scored.assign(p_cancel=0.6), reference)


def test_evaluation_eligibility_normalizes_status_dates_and_excludes_cutoff():
    holdout = pd.DataFrame({
        "reservation_status_date": pd.Series(["2017-09-14"], dtype="string"),
        "booking_date": pd.to_datetime(["2017-04-01"]),
        "is_canceled": [1],
        "adr_for_analysis": [0.0],
    })
    verify_evaluation_eligibility(holdout)
    with pytest.raises(ValueError, match="eligibility"):
        verify_evaluation_eligibility(holdout.assign(reservation_status_date="2017-09-15"))
