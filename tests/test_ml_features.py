import pandas as pd
import pytest

from src.ml_features import build_booking_features

@pytest.fixture
def sample_booking():
    return pd.DataFrame({
        "lead_time": [30],
        "stays_in_weekend_nights": [2],
        "stays_in_week_nights": [3],
        "adults": [2],
        "children": [1],
        "babies": [0],
        "total_nights": [5],
        "total_guests": [3],
        "hotel": ["City Hotel"],
        "meal": ["BB"],
        "reserved_room_type": ["A"],
        "market_segment": ["Online TA"],
        "distribution_channel": ["TA/TO"],
        "arrival_date": ["2016-04-01"],
        "is_canceled": [1],
        "reservation_status": ["Canceled"],
        "reservation_status_date": ["2016-03-20"],
        "adr": [120.0],
        "adr_for_analysis": [120.0],
        "booked_value_proxy": [600.0],
        "source_row_id": [100],
        "booking_changes": [2],
        "deposit_type": ["No Deposit"],
    })

@pytest.mark.parametrize(
    "task",
    ["classification", "regression"],
)

def test_supervised_feature_allowlist(
    sample_booking,
    task,
):
    result = build_booking_features(
        sample_booking,
        task,
    )

    expected_columns = [
        "lead_time",
        "stays_in_weekend_nights",
        "stays_in_week_nights",
        "adults",
        "children",
        "babies",
        "hotel",
        "meal",
        "reserved_room_type",
        "market_segment",
        "distribution_channel",
        "arrival_month",
        "arrival_day_of_week",
    ]

    assert result.columns.tolist() == expected_columns

    assert result["arrival_month"].iloc[0] == 4
    assert result["arrival_day_of_week"].iloc[0] == 4

def test_clustering_feature_allowlist(sample_booking):
    result = build_booking_features(
        sample_booking,
        "clustering",
    )

    assert result.columns.tolist() == [
        "lead_time",
        "total_nights",
        "total_guests",
        "meal",
        "reserved_room_type",
        "market_segment",
        "distribution_channel",
    ]

def test_missing_required_feature(sample_booking):
    invalid = sample_booking.drop(
        columns=["lead_time"]
    )

    with pytest.raises(
        ValueError,
        match="Missing required features",
    ):
        build_booking_features(
            invalid,
            "classification",
        )

def test_missing_arrival_date(sample_booking):
    invalid = sample_booking.copy()

    invalid["arrival_date"] = None

    with pytest.raises(
        ValueError,
        match="Missing arrival dates",
    ):
        build_booking_features(
            invalid,
            "regression",
        )
