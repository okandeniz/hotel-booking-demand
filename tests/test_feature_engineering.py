import pandas as pd
import pytest

from src.feature_engineering import (
    add_booking_dates,
    add_guest_stay_features,
    add_lead_time_features,
    add_booking_value_features,
    engineer_features
)


@pytest.fixture
def date_bookings():
    return pd.DataFrame(
        {
            "arrival_date_year": [2016],
            "arrival_date_month": ["February"],
            "arrival_date_day_of_month": [29],
            "arrival_date_week_number": [10],
            "lead_time": [2],
            "is_canceled": [0]
        },
        index=[10]
    )


@pytest.mark.parametrize(
    "year, month, day, lead_time, expected_arrival, "
    "expected_booking, expected_iso_year, expected_iso_week",
    [
        (
            2016, "July", 15, 30,
            "2016-07-15", "2016-06-15", 2016, 28
        ),
        (
            2016, "February", 29, 2,
            "2016-02-29", "2016-02-27", 2016, 9
        ),
        (
            2016, "January", 1, 1,
            "2016-01-01", "2015-12-31", 2015, 53
        ),
        (
            2017, "January", 2, 0,
            "2017-01-02", "2017-01-02", 2017, 1
        )
    ],
    ids=[
        "normal_date",
        "leap_year",
        "year_boundary",
        "zero_lead_time"
    ]
)
def test_booking_date_features(
    year,
    month,
    day,
    lead_time,
    expected_arrival,
    expected_booking,
    expected_iso_year,
    expected_iso_week
):
    # Arrange
    bookings = pd.DataFrame(
        {
            "arrival_date_year": [year],
            "arrival_date_month": [month],
            "arrival_date_day_of_month": [day],
            "lead_time": [lead_time]
        }
    )

    # Act
    featured = add_booking_dates(bookings)

    # Assert
    assert featured["arrival_date"].iloc[0] == pd.Timestamp(
        expected_arrival
    )

    assert featured["booking_date"].iloc[0] == pd.Timestamp(
        expected_booking
    )

    assert featured["arrival_iso_year"].iloc[0] == expected_iso_year
    assert featured["arrival_iso_week"].iloc[0] == expected_iso_week

    assert pd.api.types.is_datetime64_any_dtype(
        featured["arrival_date"]
    )

    assert pd.api.types.is_datetime64_any_dtype(
        featured["booking_date"]
    )

    assert str(featured["arrival_iso_year"].dtype) == "UInt32"
    assert str(featured["arrival_iso_week"].dtype) == "UInt32"


@pytest.mark.parametrize(
    "column, invalid_value",
    [
        ("arrival_date_month", "InvalidMonth"),
        ("arrival_date_day_of_month", 30),
        ("arrival_date_year", 2016.5),
        ("lead_time", -1),
        ("lead_time", 1.5),
        ("lead_time", None)
    ],
    ids=[
        "invalid_month",
        "invalid_calendar_date",
        "fractional_year",
        "negative_lead_time",
        "fractional_lead_time",
        "missing_lead_time"
    ]
)
def test_invalid_booking_date_inputs(
    date_bookings,
    column,
    invalid_value
):
    # Arrange
    invalid_bookings = date_bookings.assign(
        **{column: invalid_value}
    )

    # Act and Assert
    with pytest.raises(ValueError):
        add_booking_dates(invalid_bookings)


def test_booking_dates_preserve_original_data(date_bookings):
    # Arrange
    original = date_bookings.copy(deep=True)

    # Act
    featured = add_booking_dates(date_bookings)

    # Assert
    pd.testing.assert_frame_equal(
        date_bookings,
        original
    )

    pd.testing.assert_frame_equal(
        featured[original.columns],
        original
    )

    assert featured is not date_bookings
    assert featured.shape[1] == original.shape[1] + 4


def test_booking_dates_missing_column_raises_error(date_bookings):
    # Arrange
    invalid_bookings = date_bookings.drop(
        columns=["lead_time"]
    )

    # Act and Assert
    with pytest.raises(ValueError, match="lead_time"):
        add_booking_dates(invalid_bookings)


def test_booking_dates_reject_generated_columns(date_bookings):
    # Arrange
    invalid_bookings = date_bookings.assign(
        arrival_date=pd.Timestamp("2016-02-29")
    )

    # Act and Assert
    with pytest.raises(ValueError, match="arrival_date"):
        add_booking_dates(invalid_bookings)

## python -m pytest tests/test_feature_engineering.py --collect-only -q
## python -m pytest tests/test_feature_engineering.py -v
## python -m pytest -q

@pytest.fixture
def stay_bookings():
    return pd.DataFrame(
        {
            "adults": [2],
            "children": [1],
            "babies": [0],
            "stays_in_weekend_nights": [2],
            "stays_in_week_nights": [3],
            "arrival_date": [pd.Timestamp("2016-07-15")],
            "reservation_status": ["Check-Out"],
            "reservation_status_date": ["2016-07-20"],
            "is_canceled": [0]
        },
        index=[10]
    )

@pytest.mark.parametrize(
    "guest_counts, night_counts, status, status_date, "
    "expected_guests, expected_nights, expected_checkout, "
    "expected_mismatch",
    [
        (
            [2, 1, 0], [2, 3], "Check-Out", "2016-07-20",
            3, 5, "2016-07-20", 0
        ),
        (
            [0, 0, 0], [0, 0], "Check-Out", "2016-07-15",
            0, 0, "2016-07-15", 0
        ),
        (
            [2, None, 0], [2, 3], "Check-Out", "2016-07-20",
            None, 5, "2016-07-20", 0
        ),
        (
            [2, 1, 0], [None, 3], "Check-Out", "2016-07-20",
            3, None, None, 0
        ),
        (
            [2, 1, 0], [2, 3], "Check-Out", "2016-07-19",
            3, 5, "2016-07-20", 1
        ),
        (
            [2, 1, 0], [2, 3], "Canceled", "2016-06-10",
            3, 5, "2016-07-20", 0
        ),
        (
            [2, 1, 0], [2, 3], "No-Show", "2016-07-15",
            3, 5, "2016-07-20", 0
        ),
        (
            [2, 1, 0], [2, 3], "Check-Out", None,
            3, 5, "2016-07-20", 0
        )
    ],
    ids=[
        "normal_booking",
        "zero_guests_and_nights",
        "missing_children",
        "missing_nights",
        "checkout_mismatch",
        "canceled_booking",
        "no_show_booking",
        "missing_status_date"
    ]
)

def test_guest_stay_features(
    guest_counts,
    night_counts,
    status,
    status_date,
    expected_guests,
    expected_nights,
    expected_checkout,
    expected_mismatch
):
    # Arrange
    count_columns = [
        "adults",
        "children",
        "babies",
        "stays_in_weekend_nights",
        "stays_in_week_nights"
    ]

    bookings = pd.DataFrame(
        [guest_counts + night_counts],
        columns=count_columns,
        dtype="Int64",
        index=[10]
    )

    bookings["arrival_date"] = pd.Timestamp("2016-07-15")
    bookings["reservation_status"] = status
    bookings["reservation_status_date"] = status_date

    # Act
    featured = add_guest_stay_features(bookings)

    # Assert
    expected_counts = pd.DataFrame(
        {
            "total_guests": [expected_guests],
            "total_nights": [expected_nights]
        },
        index=bookings.index,
        dtype="Int64"
    )

    pd.testing.assert_frame_equal(
        featured[expected_counts.columns],
        expected_counts
    )

    actual_checkout = featured["expected_checkout_date"].iloc[0]

    if expected_checkout is None:
        assert pd.isna(actual_checkout)
    else:
        assert actual_checkout == pd.Timestamp(expected_checkout)

    assert (
        featured["checkout_date_mismatch_flag"].iloc[0]
        == expected_mismatch
    )

    assert str(
        featured["checkout_date_mismatch_flag"].dtype
    ) == "int8"

    assert pd.api.types.is_datetime64_any_dtype(
        featured["expected_checkout_date"]
    )

@pytest.mark.parametrize(
    "column, invalid_value, expected_message",
    [
        ("adults", -1, "cannot be negative"),
        ("children", 1.5, "must be integers"),
        ("stays_in_weekend_nights", -2, "cannot be negative"),
        ("stays_in_week_nights", 2.5, "must be integers")
    ],
    ids=[
        "negative_guests",
        "fractional_guests",
        "negative_nights",
        "fractional_nights"
    ]
)

def test_invalid_guest_stay_inputs(
    stay_bookings,
    column,
    invalid_value,
    expected_message
):
    # Arrange
    invalid_bookings = stay_bookings.assign(
        **{column: invalid_value}
    )

    # Act and Assert
    with pytest.raises(ValueError, match=expected_message):
        add_guest_stay_features(invalid_bookings)

def test_guest_stay_preserve_original_data(stay_bookings):
    # Arrange
    original = stay_bookings.copy(deep=True)

    # Act
    featured = add_guest_stay_features(stay_bookings)

    # Assert
    pd.testing.assert_frame_equal(
        stay_bookings,
        original
    )

    pd.testing.assert_frame_equal(
        featured[original.columns],
        original
    )

    assert featured is not stay_bookings
    assert featured.shape[1] == original.shape[1] + 4

def test_guest_stay_missing_column_raises_error(stay_bookings):
    # Arrange
    invalid_bookings = stay_bookings.drop(
        columns=["arrival_date"]
    )

    # Act and Assert
    with pytest.raises(ValueError, match="arrival_date"):
        add_guest_stay_features(invalid_bookings)

def test_guest_stay_reject_generated_columns(stay_bookings):
    # Arrange
    invalid_bookings = stay_bookings.assign(
        total_guests=3
    )

    # Act and Assert
    with pytest.raises(ValueError, match="total_guests"):
        add_guest_stay_features(invalid_bookings)

def test_guest_stay_invalid_arrival_dtype(stay_bookings):
    # Arrange
    invalid_bookings = stay_bookings.assign(
        arrival_date="2016-07-15"
    )

    # Act and Assert
    with pytest.raises(ValueError, match="datetime dtype"):
        add_guest_stay_features(invalid_bookings)

# python -m pytest tests/test_feature_engineering.py -k guest_stay -v
# python -m pytest tests/test_feature_engineering.py -q
# python -m pytest -q

@pytest.mark.parametrize(
    "lead_time, expected_group",
    [
        (0, "0-7"),
        (7, "0-7"),
        (8, "8-30"),
        (30, "8-30"),
        (31, "31-90"),
        (90, "31-90"),
        (91, "91-180"),
        (180, "91-180"),
        (181, "181+"),
        (737, "181+")
    ],
    ids=[
        "zero",
        "upper_7",
        "lower_8",
        "upper_30",
        "lower_31",
        "upper_90",
        "lower_91",
        "upper_180",
        "lower_181",
        "large_lead_time"
    ]
)

def test_lead_time_group_boundaries(
    lead_time,
    expected_group
):
    # Arrange
    bookings = pd.DataFrame(
        {"lead_time": [lead_time]}
    )

    # Act
    featured = add_lead_time_features(bookings)

    # Assert
    assert (
        featured["lead_time_group"].iloc[0]
        == expected_group
    )

    assert str(
        featured["lead_time_group"].dtype
    ) == "category"

@pytest.mark.parametrize(
    "invalid_value, expected_message",
    [
        (-1, "cannot be negative"),
        (7.5, "must contain integer values"),
        (None, "cannot be missing"),
        ("invalid", None),
        (float("inf"), "must be finite")
    ],
    ids=[
        "negative_lead_time",
        "fractional_lead_time",
        "missing_lead_time",
        "non_numeric_lead_time",
        "infinite_lead_time"
    ]
)

def test_invalid_lead_time_inputs(
    invalid_value,
    expected_message
):
    # Arrange
    bookings = pd.DataFrame(
        {"lead_time": [invalid_value]}
    )

    # Act and Assert
    with pytest.raises(
        ValueError,
        match=expected_message
    ):
        add_lead_time_features(bookings)

def test_lead_time_category_order_and_preservation():
    # Arrange
    bookings = pd.DataFrame(
        {
            "lead_time": [200, 5, 60, 15, 120],
            "is_canceled": [1, 0, 1, 0, 1]
        },
        index=[10, 20, 30, 40, 50]
    )

    original = bookings.copy(deep=True)

    expected_categories = [
        "0-7",
        "8-30",
        "31-90",
        "91-180",
        "181+"
    ]

    # Act
    featured = add_lead_time_features(bookings)

    # Assert
    assert featured["lead_time_group"].cat.ordered

    assert (
        featured["lead_time_group"]
        .cat.categories.tolist()
        == expected_categories
    )

    assert (
        featured["lead_time_group"]
        .sort_values()
        .tolist()
        == expected_categories
    )

    pd.testing.assert_frame_equal(
        bookings,
        original
    )

    pd.testing.assert_frame_equal(
        featured[original.columns],
        original
    )

    assert featured is not bookings

    assert featured.shape[1] == original.shape[1] + 1

def test_lead_time_missing_column_raises_error():
    # Arrange
    bookings = pd.DataFrame(
        {"is_canceled": [0, 1]}
    )

    # Act and Assert
    with pytest.raises(ValueError, match="lead_time"):
        add_lead_time_features(bookings)

def test_lead_time_rejects_generated_column():
    # Arrange
    bookings = pd.DataFrame(
        {
            "lead_time": [15],
            "lead_time_group": ["8-30"]
        }
    )

    # Act and Assert
    with pytest.raises(
        ValueError,
        match="lead_time_group"
    ):
        add_lead_time_features(bookings)

# python -m pytest tests/test_feature_engineering.py -k lead_time -v
# python -m pytest tests/test_feature_engineering.py -q
# python -m pytest -q

@pytest.fixture
def value_bookings():
    return pd.DataFrame(
        {
            "adr_for_analysis": [100.0, 150.0, 0.0, None],
            "total_nights": [3, 4, 2, 5],
            "is_canceled": [0, 1, 0, 1]
        },
        index=[10, 20, 30, 40]
    )

@pytest.mark.parametrize(
    "adr, nights, canceled, expected_values",
    [
        (100.0, 5, 0, [500.0, 0.0, 500.0]),
        (100.0, 5, 1, [500.0, 500.0, 0.0]),
        (0.0, 5, 0, [0.0, 0.0, 0.0]),
        (100.0, 0, 1, [0.0, 0.0, 0.0]),
        (None, 5, 0, [None, 0.0, None]),
        (None, 5, 1, [None, None, 0.0]),
        (100.0, None, 0, [None, 0.0, None]),
        (100.0, None, 1, [None, None, 0.0]),
        (None, 0, 1, [None, None, 0.0])
    ],
    ids=[
        "non_canceled_booking",
        "canceled_booking",
        "zero_adr",
        "zero_nights",
        "missing_adr_non_canceled",
        "missing_adr_canceled",
        "missing_nights_non_canceled",
        "missing_nights_canceled",
        "missing_adr_zero_nights"
    ]
)

def test_booking_value_calculation(
    adr,
    nights,
    canceled,
    expected_values
):
    # Arrange
    bookings = pd.DataFrame(
        {
            "adr_for_analysis": pd.array(
                [adr], dtype="Float64"
            ),
            "total_nights": pd.array(
                [nights], dtype="Int64"
            ),
            "is_canceled": [canceled]
        },
        index=[10]
    )

    value_columns = [
        "booked_value_proxy",
        "canceled_value_proxy",
        "stayed_value_proxy"
    ]

    expected = pd.DataFrame(
        [expected_values],
        columns=value_columns,
        index=bookings.index,
        dtype="Float64"
    )

    # Act
    featured = add_booking_value_features(bookings)

    # Assert
    pd.testing.assert_frame_equal(
        featured[value_columns],
        expected
    )

@pytest.mark.parametrize(
    "column, invalid_value, expected_message",
    [
        (
            "adr_for_analysis",
            -6.38,
            "cannot be negative"
        ),
        (
            "total_nights",
            -1,
            "cannot be negative"
        ),
        (
            "total_nights",
            2.5,
            "must contain integer values"
        ),
        (
            "adr_for_analysis",
            float("inf"),
            "must be finite"
        ),
        (
            "total_nights",
            float("inf"),
            "must be finite"
        ),
        (
            "is_canceled",
            2,
            "must contain only 0 and 1"
        ),
        (
            "is_canceled",
            None,
            "must contain only 0 and 1"
        ),
        (
            "adr_for_analysis",
            "invalid",
            None
        )
    ],
    ids=[
        "negative_adr",
        "negative_nights",
        "fractional_nights",
        "infinite_adr",
        "infinite_nights",
        "invalid_target",
        "missing_target",
        "non_numeric_adr"
    ]
)

def test_invalid_booking_value_inputs(
    value_bookings,
    column,
    invalid_value,
    expected_message
):
    # Arrange
    invalid_bookings = value_bookings.assign(
        **{column: invalid_value}
    )

    # Act and Assert
    with pytest.raises(
        ValueError,
        match=expected_message
    ):
        add_booking_value_features(invalid_bookings)

def test_booking_value_reconciliation(value_bookings):
    # Act
    featured = add_booking_value_features(value_bookings)

    reconciled_value = (
        featured["canceled_value_proxy"]
        + featured["stayed_value_proxy"]
    )

    # Assert
    pd.testing.assert_series_equal(
        reconciled_value,
        featured["booked_value_proxy"],
        check_names=False
    )

def test_booking_value_preserve_original_data(value_bookings):
    # Arrange
    original = value_bookings.copy(deep=True)

    # Act
    featured = add_booking_value_features(value_bookings)

    # Assert
    pd.testing.assert_frame_equal(
        value_bookings,
        original
    )

    pd.testing.assert_frame_equal(
        featured[original.columns],
        original
    )

    assert featured is not value_bookings
    assert featured.shape[1] == original.shape[1] + 3

@pytest.mark.parametrize(
    "missing_column",
    [
        "adr_for_analysis",
        "total_nights",
        "is_canceled"
    ]
)

def test_booking_value_missing_column(
    value_bookings,
    missing_column
):
    # Arrange
    invalid_bookings = value_bookings.drop(
        columns=[missing_column]
    )

    # Act and Assert
    with pytest.raises(
        ValueError,
        match=missing_column
    ):
        add_booking_value_features(invalid_bookings)

@pytest.mark.parametrize(
    "generated_column",
    [
        "booked_value_proxy",
        "canceled_value_proxy",
        "stayed_value_proxy"
    ]
)

def test_booking_value_rejects_generated_columns(
    value_bookings,
    generated_column
):
    # Arrange
    invalid_bookings = value_bookings.assign(
        **{generated_column: 0.0}
    )

    # Act and Assert
    with pytest.raises(
        ValueError,
        match=generated_column
    ):
        add_booking_value_features(invalid_bookings)

# python -m pytest tests/test_feature_engineering.py -k booking_value -v
# python -m pytest tests/test_feature_engineering.py -q
# python -m pytest -q

@pytest.fixture
def feature_pipeline_bookings():
    return pd.DataFrame(
        {
            "arrival_date_year": [2016, 2016, 2016, 2016, 2016],
            "arrival_date_month": [
                "July", "January", "January", "July", "February"
            ],
            "arrival_date_day_of_month": [15, 1, 1, 15, 29],
            "arrival_date_week_number": [29, 1, 1, 29, 10],
            "lead_time": [30, 1, 1, 0, 181],
            "adults": [2, 2, 2, 0, 2],
            "children": pd.array(
                [1, None, None, 0, 0],
                dtype="Int64"
            ),
            "babies": [0, 0, 0, 0, 0],
            "stays_in_weekend_nights": [2, 0, 0, 0, 1],
            "stays_in_week_nights": [3, 2, 2, 0, 2],
            "adr_for_analysis": pd.array(
                [100.0, 5400.0, 5400.0, 0.0, None],
                dtype="Float64"
            ),
            "reservation_status": [
                "Check-Out",
                "Canceled",
                "Canceled",
                "Check-Out",
                "Check-Out"
            ],
            "reservation_status_date": [
                "2016-07-20",
                "2015-12-31",
                "2015-12-31",
                "2016-07-16",
                "2016-03-03"
            ],
            "is_canceled": [0, 1, 1, 0, 0],
            "source_row_id": [100, 101, 102, 103, 104]
        },
        index=[10, 20, 30, 40, 50]
    )

def test_feature_pipeline_dates(feature_pipeline_bookings):
    # Act
    featured = engineer_features(feature_pipeline_bookings)

    # Assert
    expected_arrivals = pd.to_datetime(
        [
            "2016-07-15",
            "2016-01-01",
            "2016-01-01",
            "2016-07-15",
            "2016-02-29"
        ]
    ).tolist()

    expected_bookings = pd.to_datetime(
        [
            "2016-06-15",
            "2015-12-31",
            "2015-12-31",
            "2016-07-15",
            "2015-09-01"
        ]
    ).tolist()

    assert featured["arrival_date"].tolist() == expected_arrivals
    assert featured["booking_date"].tolist() == expected_bookings

    assert featured["arrival_iso_year"].tolist() == [
        2016, 2015, 2015, 2016, 2016
    ]

    assert featured["arrival_iso_week"].tolist() == [
        28, 53, 53, 28, 9
    ]

    assert str(featured["arrival_iso_year"].dtype) == "UInt32"
    assert str(featured["arrival_iso_week"].dtype) == "UInt32"

def test_feature_pipeline_guest_stay_and_lead_time(
    feature_pipeline_bookings
):
    # Arrange
    expected_counts = pd.DataFrame(
        {
            "total_guests": [3, None, None, 0, 2],
            "total_nights": [5, 2, 2, 0, 3]
        },
        index=feature_pipeline_bookings.index,
        dtype="Int64"
    )

    expected_checkout = pd.to_datetime(
        [
            "2016-07-20",
            "2016-01-03",
            "2016-01-03",
            "2016-07-15",
            "2016-03-03"
        ]
    ).tolist()

    # Act
    featured = engineer_features(feature_pipeline_bookings)

    # Assert
    pd.testing.assert_frame_equal(
        featured[expected_counts.columns],
        expected_counts
    )

    assert (
        featured["expected_checkout_date"].tolist()
        == expected_checkout
    )

    assert featured["checkout_date_mismatch_flag"].tolist() == [
        0, 0, 0, 1, 0
    ]

    assert str(
        featured["checkout_date_mismatch_flag"].dtype
    ) == "int8"

    assert featured["lead_time_group"].tolist() == [
        "8-30", "0-7", "0-7", "0-7", "181+"
    ]

    assert featured["lead_time_group"].cat.ordered

    assert featured["lead_time_group"].cat.categories.tolist() == [
        "0-7", "8-30", "31-90", "91-180", "181+"
    ]

def test_feature_pipeline_booking_values(
    feature_pipeline_bookings
):
    # Arrange
    expected_values = pd.DataFrame(
        {
            "booked_value_proxy": [
                500.0, 10800.0, 10800.0, 0.0, None
            ],
            "canceled_value_proxy": [
                0.0, 10800.0, 10800.0, 0.0, 0.0
            ],
            "stayed_value_proxy": [
                500.0, 0.0, 0.0, 0.0, None
            ]
        },
        index=feature_pipeline_bookings.index,
        dtype="Float64"
    )

    # Act
    featured = engineer_features(feature_pipeline_bookings)

    # Assert
    pd.testing.assert_frame_equal(
        featured[expected_values.columns],
        expected_values
    )

    reconciled_value = (
        featured["canceled_value_proxy"]
        + featured["stayed_value_proxy"]
    )

    pd.testing.assert_series_equal(
        reconciled_value,
        featured["booked_value_proxy"],
        check_names=False
    )

    assert featured["booked_value_proxy"].sum() == pytest.approx(
        22100.0
    )

    assert featured["canceled_value_proxy"].sum() == pytest.approx(
        21600.0
    )

    assert featured["stayed_value_proxy"].sum() == pytest.approx(
        500.0
    )

def test_feature_pipeline_preserves_input(
    feature_pipeline_bookings
):
    # Arrange
    original = feature_pipeline_bookings.copy(deep=True)

    # Act
    featured = engineer_features(feature_pipeline_bookings)

    # Assert
    pd.testing.assert_frame_equal(
        feature_pipeline_bookings,
        original
    )

    pd.testing.assert_frame_equal(
        featured[original.columns],
        original
    )

    assert featured is not feature_pipeline_bookings

    assert len(featured) == len(original)

    assert featured.shape[1] == original.shape[1] + 12

    assert featured["source_row_id"].is_unique

    assert original.drop(
        columns=["source_row_id"]
    ).duplicated().sum() == 1

    assert featured.drop(
        columns=["source_row_id"]
    ).duplicated().sum() == 1

def test_feature_pipeline_is_reproducible(
    feature_pipeline_bookings
):
    # Act
    first_result = engineer_features(feature_pipeline_bookings)
    second_result = engineer_features(feature_pipeline_bookings)

    # Assert
    pd.testing.assert_frame_equal(
        first_result,
        second_result
    )

def test_feature_pipeline_rejects_processed_input(
    feature_pipeline_bookings
):
    # Arrange
    featured = engineer_features(feature_pipeline_bookings)

    # Act and Assert
    with pytest.raises(
        ValueError,
        match="already contains generated columns"
    ):
        engineer_features(featured)

@pytest.mark.parametrize(
    "missing_column",
    [
        "arrival_date_month",
        "reservation_status",
        "adr_for_analysis"
    ]
)
def test_feature_pipeline_missing_column(
    feature_pipeline_bookings,
    missing_column
):
    # Arrange
    invalid_bookings = feature_pipeline_bookings.drop(
        columns=[missing_column]
    )

    # Act and Assert
    with pytest.raises(
        ValueError,
        match=missing_column
    ):
        engineer_features(invalid_bookings)

@pytest.mark.parametrize(
    "generated_column",
    [
        "arrival_date",
        "total_guests",
        "lead_time_group",
        "booked_value_proxy"
    ]
)
def test_feature_pipeline_rejects_generated_columns(
    feature_pipeline_bookings,
    generated_column
):
    # Arrange
    invalid_bookings = feature_pipeline_bookings.assign(
        **{generated_column: 0}
    )

    # Act and Assert
    with pytest.raises(
        ValueError,
        match=generated_column
    ):
        engineer_features(invalid_bookings)

# python -m pytest tests/test_feature_engineering.py -k feature_pipeline -v
# python -m pytest tests/test_feature_engineering.py -q
# python -m pytest -q
