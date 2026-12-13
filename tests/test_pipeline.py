import pandas as pd
import pytest

from src.pipeline import prepare_bookings

# Import ve fixture
@pytest.fixture
def raw_bookings():
    return pd.DataFrame(
        {
            "hotel": [
                "City Hotel",
                "City Hotel",
                "City Hotel",
                "Resort Hotel"
            ],
            "company": [10, 10, None, None],
            "agent": [20, 20, None, 30],
            "children": [1, 1, None, 0],
            "country": ["PRT", "PRT", None, "GBR"],
            "adr": [100.0, 100.0, 5400.0, -6.38],
            "adults": [2, 2, 0, 2],
            "babies": [0, 0, 1, 0],
            "stays_in_weekend_nights": [2, 2, 0, 1],
            "stays_in_week_nights": [3, 3, 2, 2],
            "arrival_date_year": [2016, 2016, 2016, 2016],
            "arrival_date_month": [
                "July", "July", "January", "February"
            ],
            "arrival_date_day_of_month": [15, 15, 1, 29],
            "arrival_date_week_number": [29, 29, 1, 10],
            "lead_time": [30, 30, 1, 181],
            "reservation_status": [
                "Check-Out",
                "Check-Out",
                "Canceled",
                "Check-Out"
            ],
            "reservation_status_date": [
                "2016-07-20",
                "2016-07-20",
                "2015-12-31",
                "2016-03-02"
            ],
            "is_canceled": [0, 0, 1, 0]
        },
        index=[10, 20, 30, 40]
    )

# End-to-end transformation test
def test_end_to_end_transformations(raw_bookings):
    # Arrange
    expected_counts = pd.DataFrame(
        {
            "total_guests": [3, 3, None, 2],
            "total_nights": [5, 5, 2, 3]
        },
        index=raw_bookings.index,
        dtype="Int64"
    )

    expected_values = pd.DataFrame(
        {
            "booked_value_proxy": [
                500.0, 500.0, 10800.0, None
            ],
            "canceled_value_proxy": [
                0.0, 0.0, 10800.0, 0.0
            ],
            "stayed_value_proxy": [
                500.0, 500.0, 0.0, None
            ]
        },
        index=raw_bookings.index,
        dtype="Float64"
    )

    # Act
    prepared = prepare_bookings(raw_bookings)

    # Assert
    assert prepared["country"].tolist() == [
        "PRT", "PRT", "Unknown", "GBR"
    ]

    assert prepared["children_missing"].tolist() == [
        0, 0, 1, 0
    ]

    assert prepared["negative_adr_flag"].tolist() == [
        0, 0, 0, 1
    ]

    assert prepared["extreme_adr_flag"].tolist() == [
        0, 0, 1, 0
    ]

    assert prepared["zero_adults_flag"].tolist() == [
        0, 0, 1, 0
    ]

    pd.testing.assert_frame_equal(
        prepared[expected_counts.columns],
        expected_counts
    )

    pd.testing.assert_frame_equal(
        prepared[expected_values.columns],
        expected_values
    )

    assert prepared["checkout_date_mismatch_flag"].tolist() == [
        0, 0, 0, 1
    ]

    assert prepared["lead_time_group"].tolist() == [
        "8-30", "8-30", "0-7", "181+"
    ]

    assert prepared["booked_value_proxy"].sum() == pytest.approx(
        11800.0
    )

# Row and target preservation test
def test_end_to_end_preserves_rows_and_target(raw_bookings):
    # Act
    prepared = prepare_bookings(raw_bookings)

    # Assert
    assert len(prepared) == len(raw_bookings)

    assert prepared.shape[1] == raw_bookings.shape[1] + 23

    pd.testing.assert_index_equal(
        prepared.index,
        raw_bookings.index
    )

    pd.testing.assert_series_equal(
        prepared["is_canceled"],
        raw_bookings["is_canceled"]
    )

    assert prepared["source_row_id"].is_unique

    assert prepared["source_row_id"].tolist() == [
        0, 1, 2, 3
    ]

    assert raw_bookings.duplicated().sum() == 1

    assert prepared.drop(
        columns=["source_row_id"]
    ).duplicated().sum() == 1

# Raw input preservation test
def test_end_to_end_preserves_raw_input(raw_bookings):
    # Arrange
    original = raw_bookings.copy(deep=True)

    transformed_columns = [
        "company",
        "agent",
        "children",
        "country"
    ]

    unchanged_columns = original.columns.difference(
        transformed_columns,
        sort=False
    )

    # Act
    prepared = prepare_bookings(raw_bookings)

    # Assert
    pd.testing.assert_frame_equal(
        raw_bookings,
        original
    )

    pd.testing.assert_frame_equal(
        prepared[unchanged_columns],
        original[unchanged_columns]
    )

    assert prepared is not raw_bookings

# Reproducibility test
def test_end_to_end_is_reproducible(raw_bookings):
    # Act
    first_result = prepare_bookings(raw_bookings)
    second_result = prepare_bookings(raw_bookings)

    # Assert
    pd.testing.assert_frame_equal(
        first_result,
        second_result
    )

# Missing column exception tests
@pytest.mark.parametrize(
    "missing_column",
    [
        "adr",
        "arrival_date_month"
    ]
)

def test_end_to_end_missing_column(
    raw_bookings,
    missing_column
):
    # Arrange
    invalid_bookings = raw_bookings.drop(
        columns=[missing_column]
    )

    # Act and Assert
    with pytest.raises(
        ValueError,
        match=missing_column
    ):
        prepare_bookings(invalid_bookings)

# Processed input protection test
def test_end_to_end_rejects_processed_input(raw_bookings):
    # Arrange
    prepared = prepare_bookings(raw_bookings)

    # Act and Assert
    with pytest.raises(
        ValueError,
        match="already contains generated columns"
    ):
        prepare_bookings(prepared)

# python -m pytest tests/test_pipeline.py --collect-only -q
# python -m pytest tests/test_pipeline.py -v
# python -m pytest -q
