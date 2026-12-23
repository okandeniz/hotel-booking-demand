"""Serving contract, feature-only sampling and the Streamlit review flow."""

import random
from datetime import date

import numpy as np
import pytest
from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest
from streamlit.testing.v1.app_test import TMP_DIR

from app import api, scoring_service
from app.demo_inputs import INPUT_FIELDS, load_random_pool, random_booking
from src.booking_scoring import FEATURES, MODEL_IDS, MODEL_VERSION
from src.frozen_snapshot import HOLDOUT_ROWS, ROOT, frozen_holdout, load_snapshot
from src.ml_features import build_booking_features


BOOKING = {
    "arrival_date": "2017-06-10", "lead_time": 10, "stays_in_weekend_nights": 1,
    "stays_in_week_nights": 2, "adults": 2, "children": None, "babies": 0,
    "hotel": "Unseen Hotel", "meal": "BB", "reserved_room_type": "A",
    "market_segment": "Direct", "distribution_channel": "Direct",
}


class FakeModel:
    def predict_proba(self, features):
        assert tuple(features.columns) == FEATURES
        assert features["arrival_month"].between(1, 12).all()
        assert features["arrival_day_of_week"].between(0, 6).all()
        return np.tile([0.77, 0.23], (len(features), 1))

    def predict(self, features):
        assert tuple(features.columns) == FEATURES
        return np.full(len(features), 100.0)


def demo_models(directory=None):
    statuses = {
        track: {"status": "ready", "model_id": model_id, "model_version": MODEL_VERSION}
        for track, model_id in MODEL_IDS.items()
    }
    return {track: FakeModel() for track in MODEL_IDS}, {**statuses, **scoring_service.REJECTED}


def test_api_contract_health_and_rejected_tracks(monkeypatch):
    monkeypatch.setattr(api, "load_available_models", demo_models)
    with TestClient(api.create_app()) as client:
        assert client.get("/health").json()["ready"] is True
        assert client.get("/docs").status_code == 200
        assert "BookingInput" in client.get("/openapi.json").json()["components"]["schemas"]
        cancellation = client.post("/predict/cancellation", json=BOOKING)
        assert cancellation.status_code == 200
        assert cancellation.json()["risk_flag"] is True
        assert cancellation.json()["p_cancel"] == cancellation.json()["threshold"] == 0.23
        assert client.post("/predict", json=BOOKING).json() == cancellation.json()
        adr = client.post("/predict/adr", json=BOOKING)
        assert adr.status_code == 200
        assert adr.json()["predicted_adr"] == 100.0
        assert adr.json()["score_scope"] == "retrospective_demo"
        for track in scoring_service.REJECTED:
            response = client.post(f"/predict/{track}")
            assert response.status_code == 503
            assert response.json()["detail"]["status"] == "rejected"


@pytest.mark.parametrize("invalid", [
    {"lead_time": -1}, {"adults": True}, {"babies": "0"},
    {"arrival_date": "2017-02-30"}, {"meal": ""}, {"is_canceled": 1},
])
def test_api_rejects_invalid_and_excluded_fields(tmp_path, invalid):
    with TestClient(api.create_app(tmp_path)) as client:
        response = client.post("/predict/cancellation", json={**BOOKING, **invalid})
        assert response.status_code == 422
        assert all("input" not in issue for issue in response.json()["detail"])


def test_api_keeps_process_health_separate_from_models(tmp_path):
    with TestClient(api.create_app(tmp_path)) as client:
        health = client.get("/health").json()
        assert health["status"] == "ok" and not health["ready"]
        response = client.post("/predict/adr", json=BOOKING)
        assert response.status_code == 503
        assert response.json()["detail"]["status"] == "unavailable"


def test_random_pool_and_calendar_use_original_final_cohort(tmp_path):
    pool = load_random_pool()
    holdout = frozen_holdout(load_snapshot())
    assert len(pool) == HOLDOUT_ROWS
    assert pool.index.is_unique and set(pool.index) == set(holdout["source_row_id"])
    assert tuple(pool.columns) == INPUT_FIELDS
    chosen = random_booking(pool, random.Random(42))
    chosen_row = pool.iloc[random.Random(42).randrange(len(pool))]
    assert chosen.arrival_date == chosen_row["arrival_date"].date()
    assert chosen.hotel == chosen_row["hotel"]
    features = build_booking_features(chosen_row.to_frame().T, "classification")
    assert features["arrival_month"].iloc[0] == chosen.arrival_date.month
    assert features["arrival_day_of_week"].iloc[0] == chosen.arrival_date.weekday()
    with pytest.raises(FileNotFoundError):
        load_random_pool(tmp_path / "missing.csv")
    bad = tmp_path / "bad.csv"
    bad.write_text("wrong snapshot", encoding="utf-8")
    with pytest.raises(ValueError, match="fingerprint"):
        load_random_pool(bad)


@pytest.fixture(scope="session")
def streamlit_test_app():
    yield AppTest
    # AppTest 1.69 holds its scratch directory globally until interpreter exit.
    TMP_DIR.cleanup()


def test_streamlit_random_fill_edit_predict_and_reset(monkeypatch, streamlit_test_app):
    monkeypatch.setattr(scoring_service, "load_available_models", demo_models)
    view = streamlit_test_app.from_file(ROOT / "app/streamlit_app.py", default_timeout=25).run()
    assert not view.exception
    view.button[2].click().run()
    assert view.error and not view.metric
    view.button[0].click().run()
    assert isinstance(view.date_input(key="arrival_date").value, date)
    assert not view.metric
    field = view.number_input(key="lead_time")
    amended = field.value + 1
    field.set_value(amended).run()
    view.button[2].click().run()
    assert view.number_input(key="lead_time").value == amended
    assert len(view.metric) == 5 and not view.exception
    view.number_input(key="lead_time").set_value(amended + 1).run()
    assert not view.metric
    view.button[1].click().run()
    assert view.date_input(key="arrival_date").value is None
    assert not view.metric
