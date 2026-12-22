import numpy as np
import pandas as pd
import pytest

from src.ml_splits import (
    split_booking_positions,
    make_supervised_fold,
    final_training_positions,
    build_supervised_cv
)

from pathlib import Path

from src.data_export import load_prepared_bookings

@pytest.fixture
def sample_bookings():
    records = [
        ("2016-03-01", "2016-03-31", 0, 100.0),
        ("2016-03-01", "2016-04-01", 1, 120.0),
        ("2016-04-01", "2016-04-02", 1, 0.0),
        ("2016-06-30", "2017-03-31", 0, 5400.0),
        ("2016-06-30", "2017-04-01", 1, 100.0),
        ("2016-07-01", "2016-07-02", 0, 100.0),
        ("2016-05-01", "2016-04-30", 0, 100.0),
        ("2016-05-01", None, 0, 100.0),
        ("2016-05-01", "2016-05-02", 2, 100.0),
        ("2016-05-01", "2016-05-02", 0, -1.0),
        ("2016-05-01", "2016-05-02", 1, np.nan),
        ("2017-04-01", "2017-04-02", 1, 100.0),
    ]

    return pd.DataFrame(
        records,
        columns=[
            "booking_date",
            "reservation_status_date",
            "is_canceled",
            "adr_for_analysis",
        ],
        index=range(100, 112),
    )

def test_booking_partition_boundary(sample_bookings):
    dev, holdout = split_booking_positions(
        sample_bookings
    )

    np.testing.assert_array_equal(
        dev,
        np.arange(11)
    )

    np.testing.assert_array_equal(holdout, [11])

@pytest.mark.parametrize(
    "task, expected_validation",
    [
        ("classification", [2, 3, 9, 10]),
        ("regression", [2, 3, 8]),
    ],
)
def test_supervised_fold_maturity(
    sample_bookings,
    task,
    expected_validation,
):
    development = sample_bookings.iloc[:11]

    train, validation = make_supervised_fold(
        development,
        task,
        "2016-04-01",
        "2016-07-01",
    )

    np.testing.assert_array_equal(train, [0])

    np.testing.assert_array_equal(
        validation,
        expected_validation,
    )

@pytest.mark.parametrize(
    "task, expected",
    [
        ("classification", [0, 1, 2, 3, 5, 9, 10]),
        ("regression", [0, 1, 2, 3, 5, 8]),
    ],
)
def test_final_training_maturity(
    sample_bookings,
    task,
    expected,
):
    development = sample_bookings.iloc[:11]

    positions = final_training_positions(
        development,
        task,
    )

    np.testing.assert_array_equal(
        positions,
        expected,
    )


def test_holdout_rows_rejected(sample_bookings):
    with pytest.raises(ValueError, match="Holdout"):
        make_supervised_fold(
            sample_bookings,
            "classification",
            "2016-04-01",
            "2016-07-01",
        )


def test_missing_booking_date_rejected(sample_bookings):
    invalid = sample_bookings.copy()

    invalid.loc[100, "booking_date"] = None

    with pytest.raises(
        ValueError,
        match="Missing booking dates",
    ):
        split_booking_positions(invalid)


def test_invalid_validation_window(sample_bookings):
    development = sample_bookings.iloc[:11]

    with pytest.raises(
        ValueError,
        match="Invalid validation window",
    ):
        make_supervised_fold(
            development,
            "classification",
            "2016-10-01",
            "2017-07-01",
        )

@pytest.fixture(scope="module")
def frozen_booking_split():
    data_path = (
        Path(__file__).resolve().parents[1]
        / "data"
        / "processed"
        / "hotel_bookings_clean.csv"
    )

    data = load_prepared_bookings(data_path)

    dev_positions, holdout_positions = (
        split_booking_positions(data)
    )

    development = data.iloc[dev_positions].copy()

    return development, len(holdout_positions)

def test_frozen_booking_partition_counts(
    frozen_booking_split,
):
    development, holdout_count = frozen_booking_split

    assert len(development) == 110075
    assert holdout_count == 9315

@pytest.mark.parametrize(
    "task, expected_counts",
    [
        (
            "classification",
            [
                (39507, 11136),
                (54296, 10674),
                (68327, 11937),
                (82907, 10065),
            ],
        ),
        (
            "regression",
            [
                (39507, 11136),
                (54296, 10673),
                (68327, 11937),
                (82907, 10065),
            ],
        ),
    ],
)
def test_frozen_temporal_fold_counts(
    frozen_booking_split,
    task,
    expected_counts,
):
    development, _ = frozen_booking_split

    primary_folds = build_supervised_cv(
        development,
        task,
    )

    all_folds = build_supervised_cv(
        development,
        task,
        include_sensitivity=True,
    )

    primary_counts = [
        (len(train), len(validation))
        for train, validation in primary_folds
    ]

    all_counts = [
        (len(train), len(validation))
        for train, validation in all_folds
    ]

    assert primary_counts == expected_counts[:3]
    assert all_counts == expected_counts
