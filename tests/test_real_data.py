from pathlib import Path
from collections import Counter

import pandas as pd
import pytest

from src.pipeline import prepare_bookings

from src.schema import (
    RAW_COLUMNS,
    PREPARED_COLUMNS,
    ORIGINAL_INTEGER_COLUMNS,
    ORIGINAL_STRING_COLUMNS,
    EXACT_DTYPES,
    DATETIME_COLUMNS,
    NON_NULLABLE_COLUMNS,
    EXPECTED_LEAD_TIME_CATEGORIES
)

from src.cleaning_audit import build_cleaning_audit

from hashlib import file_digest

from src.data_export import (
    PROCESSED_FILE_NAME,
    export_prepared_bookings,
    load_prepared_bookings
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]

RAW_DATA_PATH = (
    PROJECT_ROOT
    / "data"
    / "hotel_bookings.csv"
)

EXPECTED_RAW_SHA256 = (
    "7C2AE42A7353905EA136E5C2287F17C92"
    "C5435826598BFBB8491C6F0C7B1FC06"
)

@pytest.fixture(scope="module")
def real_raw_bookings():
    if not RAW_DATA_PATH.is_file():
        pytest.fail(
            f"Required raw dataset not found: {RAW_DATA_PATH}"
        )

    return pd.read_csv(RAW_DATA_PATH)

@pytest.fixture(scope="module")
def real_prepared_bookings(real_raw_bookings):
    return prepare_bookings(real_raw_bookings)

# Schema coverage test
def test_schema_dtype_contract_coverage():
    # Arrange
    typed_columns = (
        ORIGINAL_INTEGER_COLUMNS
        + ORIGINAL_STRING_COLUMNS
        + list(EXACT_DTYPES)
        + DATETIME_COLUMNS
    )

    # Assert
    assert len(PREPARED_COLUMNS) == 55

    assert len(set(PREPARED_COLUMNS)) == 55

    assert Counter(typed_columns) == Counter(
        PREPARED_COLUMNS
    )

# Raw schema test
def test_schema_raw_columns(real_raw_bookings):
    # Assert
    assert real_raw_bookings.columns.tolist() == RAW_COLUMNS

    assert real_raw_bookings.columns.is_unique

    assert real_raw_bookings.shape[1] == 32

# Prepared schema test
def test_schema_prepared_columns(real_prepared_bookings):
    # Assert
    assert (
        real_prepared_bookings.columns.tolist()
        == PREPARED_COLUMNS
    )

    assert real_prepared_bookings.columns.is_unique

    assert real_prepared_bookings.shape[1] == 55

# Original integer dtype test
def test_schema_original_integer_dtypes(
    real_prepared_bookings
):
    # Arrange
    mismatches = {}

    # Act
    for column in ORIGINAL_INTEGER_COLUMNS:
        dtype = real_prepared_bookings[column].dtype

        if not pd.api.types.is_integer_dtype(dtype):
            mismatches[column] = str(dtype)

    # Assert
    assert not mismatches, (
        f"Invalid integer dtypes: {mismatches}"
    )

# Original string dtype test
def test_schema_original_string_dtypes(
    real_prepared_bookings
):
    # Arrange
    mismatches = {}

    # Act
    for column in ORIGINAL_STRING_COLUMNS:
        series = real_prepared_bookings[column]

        if not pd.api.types.is_string_dtype(series):
            mismatches[column] = str(series.dtype)

    # Assert
    assert not mismatches, (
        f"Invalid string dtypes: {mismatches}"
    )

# Exact dtype test
def test_schema_exact_dtypes(real_prepared_bookings):
    # Arrange
    mismatches = {}

    # Act
    for column, expected_dtype in EXACT_DTYPES.items():
        actual_dtype = str(
            real_prepared_bookings[column].dtype
        )

        if actual_dtype != expected_dtype:
            mismatches[column] = {
                "expected": expected_dtype,
                "actual": actual_dtype
            }

    # Assert
    assert not mismatches, (
        f"Exact dtype mismatches: {mismatches}"
    )

# Datetime dtype test
def test_schema_datetime_dtypes(real_prepared_bookings):
    # Arrange
    mismatches = {}

    # Act
    for column in DATETIME_COLUMNS:
        dtype = real_prepared_bookings[column].dtype

        if not pd.api.types.is_datetime64_any_dtype(dtype):
            mismatches[column] = str(dtype)

    # Assert
    assert not mismatches, (
        f"Invalid datetime dtypes: {mismatches}"
    )

# Ordered category contract test
def test_schema_lead_time_category(
    real_prepared_bookings
):
    # Arrange
    lead_time_group = real_prepared_bookings[
        "lead_time_group"
    ]

    # Assert
    assert isinstance(
        lead_time_group.dtype,
        pd.CategoricalDtype
    )

    assert lead_time_group.cat.ordered

    assert (
        lead_time_group.cat.categories.tolist()
        == EXPECTED_LEAD_TIME_CATEGORIES
    )

# Nullability contract test
def test_schema_non_nullable_columns(
    real_prepared_bookings
):
    # Act
    missing_counts = (
        real_prepared_bookings[NON_NULLABLE_COLUMNS]
        .isna()
        .sum()
    )

    violations = missing_counts[
        missing_counts.gt(0)
    ].to_dict()

    # Assert
    assert not violations, (
        f"Unexpected missing values: {violations}"
    )

# python -m pytest tests/test_real_data.py --collect-only -q
# python -m pytest tests/test_real_data.py -v
# python -m pytest -q

# Regression test

# Population and Target Regression
def test_regression_population_and_target(
    real_raw_bookings,
    real_prepared_bookings
):
    # Arrange
    expected_target_counts = {
        0: 75166,
        1: 44224
    }

    # Assert
    assert real_raw_bookings.shape == (119390, 32)
    assert real_prepared_bookings.shape == (119390, 55)

    assert (
        real_raw_bookings["is_canceled"]
        .value_counts()
        .to_dict()
        == expected_target_counts
    )

    assert (
        real_prepared_bookings["is_canceled"]
        .value_counts()
        .to_dict()
        == expected_target_counts
    )

    assert (
        real_prepared_bookings["is_canceled"].mean() * 100
        == pytest.approx(
            37.0416,
            rel=0,
            abs=0.0001
        )
    )

# Missing Value Regression

def test_regression_missing_values(
    real_raw_bookings,
    real_prepared_bookings
):
    # Arrange
    expected_raw_missing = {
        "company": 112593,
        "agent": 16340,
        "children": 4,
        "country": 488
    }

    expected_prepared_missing = {
        "company": 112593,
        "agent": 16340,
        "children": 4,
        "adr_for_analysis": 1,
        "total_guests": 4,
        "booked_value_proxy": 1,
        "stayed_value_proxy": 1
    }

    # Act
    raw_missing = real_raw_bookings.isna().sum()

    prepared_missing = (
        real_prepared_bookings.isna().sum()
    )

    # Assert
    assert (
        raw_missing[raw_missing.gt(0)].to_dict()
        == expected_raw_missing
    )

    assert (
        prepared_missing[
            prepared_missing.gt(0)
        ].to_dict()
        == expected_prepared_missing
    )

    assert raw_missing.sum() == 129425
    assert prepared_missing.sum() == 128944

# Data Quality Flag Regression
def test_regression_quality_flags(
    real_prepared_bookings
):
    # Arrange
    expected_flag_counts = {
        "company_missing": 112593,
        "agent_missing": 16340,
        "children_missing": 4,
        "country_missing": 488,
        "negative_adr_flag": 1,
        "extreme_adr_flag": 1,
        "zero_guests_flag": 180,
        "zero_adults_flag": 223,
        "zero_nights_flag": 715,
        "checkout_date_mismatch_flag": 27
    }

    flag_columns = list(expected_flag_counts)

    # Act
    flags = real_prepared_bookings[flag_columns]

    actual_flag_counts = flags.sum().to_dict()

    # Assert
    assert flags.isin([0, 1]).all().all()

    assert actual_flag_counts == expected_flag_counts

# Duplicate Preservation Regression
def test_regression_duplicate_preservation(
    real_raw_bookings,
    real_prepared_bookings
):
    # Act
    raw_duplicate_excess = (
        real_raw_bookings.duplicated().sum()
    )

    prepared_without_id = (
        real_prepared_bookings
        .drop(columns=["source_row_id"])
    )

    prepared_duplicate_excess = (
        prepared_without_id.duplicated().sum()
    )

    # Assert
    assert raw_duplicate_excess == 31994

    assert prepared_duplicate_excess == 31994

    assert (
        len(real_raw_bookings)
        - raw_duplicate_excess
        == 87396
    )

    assert (
        len(prepared_without_id)
        - prepared_duplicate_excess
        == 87396
    )

# Date Range Regression
def test_regression_date_ranges(
    real_prepared_bookings
):
    # Arrange
    expected_ranges = {
        "arrival_date": (
            "2015-07-01",
            "2017-08-31"
        ),
        "booking_date": (
            "2013-06-24",
            "2017-08-31"
        ),
        "expected_checkout_date": (
            "2015-07-01",
            "2017-09-14"
        )
    }

    # Act and Assert
    for column, expected_range in expected_ranges.items():

        expected_min, expected_max = expected_range

        actual_min = real_prepared_bookings[column].min()
        actual_max = real_prepared_bookings[column].max()

        assert actual_min == pd.Timestamp(expected_min), column

        assert actual_max == pd.Timestamp(expected_max), column

def test_regression_iso_week_differences(
    real_prepared_bookings
):
    # Act
    week_mismatch = (
        real_prepared_bookings[
            "arrival_date_week_number"
        ].ne(
            real_prepared_bookings["arrival_iso_week"]
        )
    )

    # Assert
    assert week_mismatch.eq(True).sum() == 64054

    assert week_mismatch.eq(False).sum() == 55336

    assert week_mismatch.isna().sum() == 0

    assert (
        real_prepared_bookings["arrival_iso_week"]
        .between(1, 53)
        .all()
    )

# Checkout Quality Regression
def test_regression_checkout_quality(
    real_prepared_bookings
):
    # Arrange
    expected_status_counts = {
        "Canceled": 43017,
        "Check-Out": 75166,
        "No-Show": 1207
    }

    expected_mismatch_counts = {
        "Canceled": 0,
        "Check-Out": 27,
        "No-Show": 0
    }

    # Act
    status_counts = (
        real_prepared_bookings["reservation_status"]
        .value_counts()
        .to_dict()
    )

    mismatch_counts = (
        real_prepared_bookings
        .groupby("reservation_status")[
            "checkout_date_mismatch_flag"
        ]
        .sum()
        .to_dict()
    )

    # Assert
    assert status_counts == expected_status_counts

    assert mismatch_counts == expected_mismatch_counts

# Business Metric Regression Tests
def test_regression_lead_time_groups(
    real_prepared_bookings
):
    # Arrange
    expected_bookings = {
        "0-7": 19746,
        "8-30": 18960,
        "31-90": 29553,
        "91-180": 26439,
        "181+": 24692
    }

    expected_cancellations = {
        "0-7": 1902,
        "8-30": 5283,
        "31-90": 11141,
        "91-180": 11821,
        "181+": 14077
    }

    # Act
    actual_summary = (
        real_prepared_bookings
        .groupby(
            "lead_time_group",
            observed=False
        )
        .agg(
            bookings=("is_canceled", "size"),
            canceled_bookings=("is_canceled", "sum")
        )
    )

    # Assert
    assert (
        actual_summary["bookings"].to_dict()
        == expected_bookings
    )

    assert (
        actual_summary["canceled_bookings"].to_dict()
        == expected_cancellations
    )

    assert actual_summary["bookings"].sum() == 119390

    assert (
        actual_summary["canceled_bookings"].sum()
        == 44224
    )

# Booking Value Regression
def test_regression_booking_value_totals(
    real_prepared_bookings
):
    # Arrange
    expected_totals = {
        "booked_value_proxy": 42723561.33,
        "canceled_value_proxy": 16727237.12,
        "stayed_value_proxy": 25996324.21
    }

    value_columns = list(expected_totals)

    # Act
    actual_totals = (
        real_prepared_bookings[value_columns]
        .sum(min_count=1)
        .to_dict()
    )

    # Assert
    assert actual_totals == pytest.approx(
        expected_totals,
        rel=0,
        abs=0.01
    )

    assert actual_totals[
        "booked_value_proxy"
    ] == pytest.approx(
        actual_totals["canceled_value_proxy"]
        + actual_totals["stayed_value_proxy"],
        rel=0,
        abs=0.01
    )

    canceled_value_share = (
        actual_totals["canceled_value_proxy"]
        / actual_totals["booked_value_proxy"]
        * 100
    )

    assert canceled_value_share == pytest.approx(
        39.1523,
        rel=0,
        abs=0.0001
    )

# Calculation Coverage Regression
def test_regression_booking_value_coverage(
    real_prepared_bookings
):
    # Arrange
    expected_total_bookings = {
        0: 75166,
        1: 44224
    }

    expected_calculable_bookings = {
        0: 75165,
        1: 44224
    }

    # Act
    coverage = (
        real_prepared_bookings
        .groupby("is_canceled")
        .agg(
            total_bookings=("is_canceled", "size"),
            calculable_bookings=(
                "booked_value_proxy",
                "count"
            )
        )
    )

    # Assert
    assert (
        coverage["total_bookings"].to_dict()
        == expected_total_bookings
    )

    assert (
        coverage["calculable_bookings"].to_dict()
        == expected_calculable_bookings
    )

    assert (
        coverage["calculable_bookings"].sum()
        == 119389
    )

    assert (
        real_prepared_bookings["booked_value_proxy"]
        .isna()
        .sum()
        == 1
    )

# Hotel Performance Regression
def test_regression_hotel_performance(
    real_prepared_bookings
):
    # Arrange
    expected_counts = {
        "City Hotel": {
            "bookings": 79330,
            "canceled_bookings": 33102,
            "calculable_bookings": 79330
        },
        "Resort Hotel": {
            "bookings": 40060,
            "canceled_bookings": 11122,
            "calculable_bookings": 40059
        }
    }

    expected_values = {
        "City Hotel": {
            "booked_value": 25279469.96,
            "canceled_value": 10885059.78,
            "stayed_value": 14394410.18
        },
        "Resort Hotel": {
            "booked_value": 17444091.37,
            "canceled_value": 5842177.34,
            "stayed_value": 11601914.03
        }
    }

    # Act
    hotel_summary = (
        real_prepared_bookings
        .groupby("hotel")
        .agg(
            bookings=("is_canceled", "size"),
            canceled_bookings=("is_canceled", "sum"),
            calculable_bookings=(
                "booked_value_proxy",
                "count"
            ),
            booked_value=(
                "booked_value_proxy",
                lambda x: x.sum(min_count=1)
            ),
            canceled_value=(
                "canceled_value_proxy",
                lambda x: x.sum(min_count=1)
            ),
            stayed_value=(
                "stayed_value_proxy",
                lambda x: x.sum(min_count=1)
            )
        )
    )

    # Assert
    assert set(hotel_summary.index) == set(
        expected_counts
    )

    for hotel, expected in expected_counts.items():

        actual_counts = (
            hotel_summary.loc[hotel, list(expected)]
            .to_dict()
        )

        assert actual_counts == expected, hotel

    for hotel, expected in expected_values.items():

        actual_values = (
            hotel_summary.loc[hotel, list(expected)]
            .to_dict()
        )

        assert actual_values == pytest.approx(
            expected,
            rel=0,
            abs=0.01
        ), hotel

# python -m pytest tests/test_real_data.py -k regression -v
# python -m pytest tests/test_real_data.py -q
# python -m pytest -q

# Source Row ID and Index Reconciliation

def test_row_audit_source_identity(
    real_raw_bookings,
    real_prepared_bookings
):
    # Arrange
    expected_ids = pd.Series(
        range(119390),
        index=real_raw_bookings.index,
        dtype="int64",
        name="source_row_id"
    )

    # Assert
    pd.testing.assert_index_equal(
        real_prepared_bookings.index,
        real_raw_bookings.index
    )

    pd.testing.assert_series_equal(
        real_prepared_bookings["source_row_id"],
        expected_ids
    )

    assert real_prepared_bookings["source_row_id"].is_unique

    assert real_prepared_bookings["source_row_id"].notna().all()

# Original Column Preservation
def test_row_audit_original_columns(
    real_raw_bookings,
    real_prepared_bookings
):
    # Arrange
    transformed_columns = [
        "company",
        "agent",
        "children",
        "country"
    ]

    unchanged_columns = [
        column
        for column in RAW_COLUMNS
        if column not in transformed_columns
    ]

    # Assert
    pd.testing.assert_frame_equal(
        real_prepared_bookings[unchanged_columns],
        real_raw_bookings[unchanged_columns],
        check_exact=True
    )

    for column in ["company", "agent", "children"]:

        expected = (
            real_raw_bookings[column].astype("Int64")
        )

        pd.testing.assert_series_equal(
            real_prepared_bookings[column],
            expected
        )

    expected_country = (
        real_raw_bookings["country"]
        .astype("string")
        .fillna("Unknown")
    )

    pd.testing.assert_series_equal(
        real_prepared_bookings["country"],
        expected_country
    )

# Missing Indicators and Analytical ADR
def test_row_audit_missing_and_adr(
    real_raw_bookings,
    real_prepared_bookings
):
    # Arrange
    missing_columns = [
        "company",
        "agent",
        "children",
        "country"
    ]

    # Assert
    for column in missing_columns:

        expected_flag = (
            real_raw_bookings[column]
            .isna()
            .astype("int8")
        )

        pd.testing.assert_series_equal(
            real_prepared_bookings[f"{column}_missing"],
            expected_flag,
            check_names=False
        )

    raw_adr = real_raw_bookings["adr"]

    expected_negative = raw_adr.lt(0).astype("int8")

    expected_extreme = raw_adr.eq(5400).astype("int8")

    expected_adr = (
        raw_adr.mask(raw_adr.lt(0)).astype("Float64")
    )

    pd.testing.assert_series_equal(
        real_prepared_bookings["negative_adr_flag"],
        expected_negative,
        check_names=False
    )

    pd.testing.assert_series_equal(
        real_prepared_bookings["extreme_adr_flag"],
        expected_extreme,
        check_names=False
    )

    pd.testing.assert_series_equal(
        real_prepared_bookings["adr_for_analysis"],
        expected_adr,
        check_names=False,
        check_exact=True
    )

# Guest and Stay Reconciliation

def test_row_audit_guest_and_stay(
    real_raw_bookings,
    real_prepared_bookings
):
    # Arrange
    adults = real_raw_bookings["adults"].astype("Int64")

    children = real_raw_bookings["children"].astype("Int64")

    babies = real_raw_bookings["babies"].astype("Int64")

    expected_guests = adults + children + babies

    expected_nights = (
        real_raw_bookings["stays_in_weekend_nights"]
        + real_raw_bookings["stays_in_week_nights"]
    ).astype("Int64")

    expected_zero_guests = (
        expected_guests.eq(0)
        .fillna(False)
        .astype("int8")
    )

    expected_zero_adults = (
        adults.eq(0)
        & (
            children.gt(0).fillna(False)
            | babies.gt(0).fillna(False)
        )
    ).astype("int8")

    expected_zero_nights = (
        expected_nights.eq(0)
        .fillna(False)
        .astype("int8")
    )

    # Assert
    expected_columns = {
        "total_guests": expected_guests,
        "total_nights": expected_nights,
        "zero_guests_flag": expected_zero_guests,
        "zero_adults_flag": expected_zero_adults,
        "zero_nights_flag": expected_zero_nights
    }

    for column, expected in expected_columns.items():

        pd.testing.assert_series_equal(
            real_prepared_bookings[column],
            expected,
            check_names=False
        )

# Date and Calendar Reconciliation

def test_row_audit_dates_and_calendar(
    real_raw_bookings,
    real_prepared_bookings
):
    # Arrange
    month_names = [
        "January", "February", "March",
        "April", "May", "June",
        "July", "August", "September",
        "October", "November", "December"
    ]

    month_mapping = dict(
        zip(month_names, range(1, 13))
    )

    date_parts = pd.DataFrame(
        {
            "year": real_raw_bookings["arrival_date_year"],
            "month": (
                real_raw_bookings["arrival_date_month"]
                .map(month_mapping)
            ),
            "day": (
                real_raw_bookings["arrival_date_day_of_month"]
            )
        }
    )

    expected_arrival = pd.to_datetime(
        date_parts,
        errors="raise"
    )

    expected_booking = (
        expected_arrival
        - pd.to_timedelta(
            real_raw_bookings["lead_time"],
            unit="D"
        )
    )

    nights = (
        real_raw_bookings["stays_in_weekend_nights"]
        + real_raw_bookings["stays_in_week_nights"]
    )

    expected_checkout = (
        expected_arrival
        + pd.to_timedelta(nights, unit="D")
    )

    expected_iso = expected_arrival.dt.isocalendar()

    status_dates = pd.to_datetime(
        real_raw_bookings["reservation_status_date"],
        format="%Y-%m-%d"
    )

    expected_mismatch = (
        real_raw_bookings["reservation_status"].eq("Check-Out")
        & expected_checkout.ne(status_dates)
    ).astype("int8")

    expected_dates = {
        "arrival_date": expected_arrival,
        "booking_date": expected_booking,
        "expected_checkout_date": expected_checkout
    }

    # Assert
    for column, expected in expected_dates.items():

        pd.testing.assert_series_equal(
            real_prepared_bookings[column].astype("datetime64[ns]"),
            expected.astype("datetime64[ns]"),
            check_names=False
        )

    pd.testing.assert_series_equal(
        real_prepared_bookings["arrival_iso_year"],
        expected_iso["year"].astype("UInt32"),
        check_names=False
    )

    pd.testing.assert_series_equal(
        real_prepared_bookings["arrival_iso_week"],
        expected_iso["week"].astype("UInt32"),
        check_names=False
    )

    pd.testing.assert_series_equal(
        real_prepared_bookings["checkout_date_mismatch_flag"],
        expected_mismatch,
        check_names=False
    )

# Lead Time Group Reconciliation
def test_row_audit_lead_time_groups(
    real_raw_bookings,
    real_prepared_bookings
):
    # Arrange
    lead_time = real_raw_bookings["lead_time"]

    expected = pd.Series(
        "181+",
        index=real_raw_bookings.index,
        dtype="string"
    )

    expected.loc[lead_time.between(0, 7)] = "0-7"

    expected.loc[lead_time.between(8, 30)] = "8-30"

    expected.loc[lead_time.between(31, 90)] = "31-90"

    expected.loc[lead_time.between(91, 180)] = "91-180"

    # Assert
    pd.testing.assert_series_equal(
        real_prepared_bookings["lead_time_group"].astype("string"),
        expected,
        check_names=False
    )

# Row-Level Booking Value Reconciliation

def test_row_audit_booking_values(
    real_raw_bookings,
    real_prepared_bookings
):
    # Arrange
    adr = (
        real_raw_bookings["adr"]
        .mask(real_raw_bookings["adr"].lt(0))
        .astype("Float64")
    )

    nights = (
        real_raw_bookings["stays_in_weekend_nights"]
        + real_raw_bookings["stays_in_week_nights"]
    ).astype("Float64")

    target = real_raw_bookings["is_canceled"]

    expected_booked = adr * nights

    expected_canceled = pd.Series(
        0.0,
        index=real_raw_bookings.index,
        dtype="Float64"
    )

    expected_stayed = expected_canceled.copy()

    expected_canceled.loc[target.eq(1)] = (
        expected_booked.loc[target.eq(1)]
    )

    expected_stayed.loc[target.eq(0)] = (
        expected_booked.loc[target.eq(0)]
    )

    expected_values = {
        "booked_value_proxy": expected_booked,
        "canceled_value_proxy": expected_canceled,
        "stayed_value_proxy": expected_stayed
    }

    # Assert
    for column, expected in expected_values.items():

        pd.testing.assert_series_equal(
            real_prepared_bookings[column],
            expected,
            check_names=False,
            check_exact=False,
            rtol=0,
            atol=1e-8
        )

    reconciled = (
        real_prepared_bookings["canceled_value_proxy"]
        + real_prepared_bookings["stayed_value_proxy"]
    )

    pd.testing.assert_series_equal(
        reconciled,
        real_prepared_bookings["booked_value_proxy"],
        check_names=False,
        check_exact=False,
        rtol=0,
        atol=1e-8
    )

# Audit Structure and Decision Counts

def test_row_audit_decision_inventory(
    real_raw_bookings,
    real_prepared_bookings
):
    # Arrange
    expected_counts = {
        "company_missing": 112593,
        "agent_missing": 16340,
        "country_missing": 488,
        "children_missing": 4,
        "exact_duplicate_excess": 31994,
        "maximum_adr": 1,
        "zero_total_guests": 180,
        "zero_adults_with_other_guests": 223,
        "zero_total_nights": 715,
        "negative_adr": 1,
        "zero_adr": 1959,
        "undefined_meal": 1169,
        "undefined_market_segment": 2,
        "undefined_distribution_channel": 5,
        "iso_week_mismatch": 64054,
        "checkout_date_mismatch": 27,
        "room_type_mismatch": 14917
    }

    # Act
    audit = build_cleaning_audit(
        real_raw_bookings,
        real_prepared_bookings
    )

    flags = audit.drop(columns=["source_row_id"])

     # Assert
    assert audit.shape == (119390, 18)

    assert flags.columns.tolist() == list(expected_counts)

    assert flags.isin([0, 1]).all().all()

    assert flags.dtypes.astype(str).eq("int8").all()

    assert flags.sum().to_dict() == expected_counts

    pd.testing.assert_series_equal(
        audit["source_row_id"],
        real_prepared_bookings["source_row_id"]
    )

    pd.testing.assert_index_equal(
        audit.index,
        real_raw_bookings.index
    )

# Audit Row-Level Mapping

def test_row_audit_decision_mapping(
    real_raw_bookings,
    real_prepared_bookings
):
    # Act
    audit = build_cleaning_audit(
        real_raw_bookings,
        real_prepared_bookings
    )

    # Arrange
    prepared_flag_mapping = {
        "company_missing": "company_missing",
        "agent_missing": "agent_missing",
        "country_missing": "country_missing",
        "children_missing": "children_missing",
        "maximum_adr": "extreme_adr_flag",
        "zero_total_guests": "zero_guests_flag",
        "zero_adults_with_other_guests": "zero_adults_flag",
        "zero_total_nights": "zero_nights_flag",
        "negative_adr": "negative_adr_flag",
        "checkout_date_mismatch": "checkout_date_mismatch_flag"
    }

     # Assert
    for audit_column, prepared_column in (
        prepared_flag_mapping.items()
    ):

        pd.testing.assert_series_equal(
            audit[audit_column],
            real_prepared_bookings[prepared_column],
            check_names=False
        )

    expected_source_flags = {
        "exact_duplicate_excess": (
            real_raw_bookings.duplicated(keep="first")
        ),
        "zero_adr": (
            real_raw_bookings["adr"] == 0
        ),
        "undefined_meal": (
            real_raw_bookings["meal"] == "Undefined"
        ),
        "undefined_market_segment": (
            real_raw_bookings["market_segment"] == "Undefined"
        ),
        "undefined_distribution_channel": (
            real_raw_bookings["distribution_channel"] == "Undefined"
        ),
        "iso_week_mismatch": (
            real_raw_bookings["arrival_date_week_number"]
            != real_prepared_bookings["arrival_iso_week"]
        ),
        "room_type_mismatch": (
            real_raw_bookings["reserved_room_type"]
            != real_raw_bookings["assigned_room_type"]
        )
    }

    for column, expected in expected_source_flags.items():

        pd.testing.assert_series_equal(
            audit[column],
            expected.astype("int8"),
            check_names=False
        )

## Audit Input Contract

@pytest.mark.parametrize(
    "invalid_case, expected_message",
    [
        ("index_mismatch", "indexes must match"),
        ("invalid_source_id", "Invalid source row IDs")
    ]
)
def test_row_audit_invalid_alignment(
    real_raw_bookings,
    real_prepared_bookings,
    invalid_case,
    expected_message
):
    # Arrange
    raw_sample = real_raw_bookings.iloc[:2].copy()

    prepared_sample = (
        real_prepared_bookings.iloc[:2].copy()
    )

    if invalid_case == "index_mismatch":

        prepared_sample.index = [100, 101]

    else:

        prepared_sample["source_row_id"] = [1, 0]

    # Act and Assert
    with pytest.raises(
        ValueError,
        match=expected_message
    ):
        build_cleaning_audit(
            raw_sample,
            prepared_sample
        )

# python -m pytest tests/test_real_data.py -k row_audit -v
# python -m pytest tests/test_real_data.py -q
# python -m pytest -q

def calculate_sha256(path: Path) -> str:
    """Calculate the SHA-256 hash of a file."""

    with path.open("rb") as file:
        digest = file_digest(file, "sha256")

    return digest.hexdigest().upper()

# Raw File Hash Verification

def test_integrity_raw_file_hash():
    # Arrange
    assert RAW_DATA_PATH.is_file()

    # Act
    actual_hash = calculate_sha256(RAW_DATA_PATH)

    # Assert
    assert len(actual_hash) == 64

    assert actual_hash == EXPECTED_RAW_SHA256, (
        f"Raw file hash mismatch: {actual_hash}"
    )

# Raw DataFrame Integrity
def test_integrity_raw_dataframe(
    real_raw_bookings,
    real_prepared_bookings
):
    # Arrange
    fresh_raw = pd.read_csv(RAW_DATA_PATH)

    # Assert
    pd.testing.assert_frame_equal(
        real_raw_bookings,
        fresh_raw,
        check_exact=True
    )

# Real Data Pipeline Reproducibility
def test_integrity_pipeline_reproducibility(
    real_prepared_bookings
):
    # Arrange
    hash_before = calculate_sha256(RAW_DATA_PATH)

    fresh_raw = pd.read_csv(RAW_DATA_PATH)

    original = fresh_raw.copy(deep=True)

    # Act
    repeated_result = prepare_bookings(fresh_raw)

    hash_after = calculate_sha256(RAW_DATA_PATH)

    # Assert
    pd.testing.assert_frame_equal(
        fresh_raw,
        original,
        check_exact=True
    )

    pd.testing.assert_frame_equal(
        repeated_result,
        real_prepared_bookings,
        check_exact=True
    )

    assert hash_before == EXPECTED_RAW_SHA256

    assert hash_after == EXPECTED_RAW_SHA256

    assert hash_before == hash_after

    assert repeated_result is not real_prepared_bookings

# Cleaning Audit Reproducibility
def test_integrity_audit_reproducibility(
    real_raw_bookings,
    real_prepared_bookings
):
    # Arrange
    raw_input = real_raw_bookings.copy(deep=True)

    prepared_input = real_prepared_bookings.copy(deep=True)

    # Act
    first_audit = build_cleaning_audit(
        raw_input,
        prepared_input
    )

    second_audit = build_cleaning_audit(
        raw_input,
        prepared_input
    )

    # Assert
    pd.testing.assert_frame_equal(
        first_audit,
        second_audit,
        check_exact=True
    )

    pd.testing.assert_frame_equal(
        raw_input,
        real_raw_bookings,
        check_exact=True
    )

    pd.testing.assert_frame_equal(
        prepared_input,
        real_prepared_bookings,
        check_exact=True
    )

    assert first_audit is not second_audit

    assert first_audit.shape == (119390, 18)

# python -m pytest tests/test_real_data.py -k integrity -v
# python -m pytest tests/test_real_data.py -q
# python -m pytest -q

@pytest.fixture
def export_sample(real_prepared_bookings):
    """Create a small sample with different data conditions."""

    negative_adr_record = (
        real_prepared_bookings.loc[
            real_prepared_bookings["negative_adr_flag"].eq(1)
        ].head(1)
    )

    missing_country_record = (
        real_prepared_bookings.loc[
            real_prepared_bookings["country_missing"].eq(1)
        ].head(1)
    )

    sample = pd.concat(
        [
            real_prepared_bookings.head(2),
            negative_adr_record,
            missing_country_record
        ]
    )

    return sample.drop_duplicates(
        subset=["source_row_id"]
    ).copy(deep=True)

# File Creation and Structure Test
def test_export_file_creation(
    export_sample,
    tmp_path
):
    # Arrange
    output_dir = tmp_path / "processed"

    # Act
    output_path = export_prepared_bookings(
        export_sample,
        output_dir
    )

    exported = pd.read_csv(output_path)

    # Assert
    assert output_dir.is_dir()

    assert output_path == (
        output_dir / PROCESSED_FILE_NAME
    )

    assert output_path.is_file()

    assert output_path.stat().st_size > 0

    assert exported.shape == export_sample.shape

    assert exported.columns.tolist() == PREPARED_COLUMNS

    assert exported["source_row_id"].tolist() == (
        export_sample["source_row_id"].tolist()
    )

# Date Format and Missing Value Test
def test_export_serialization_format(
    export_sample,
    tmp_path
):
    # Act
    output_path = export_prepared_bookings(
        export_sample,
        tmp_path
    )

    exported = pd.read_csv(
        output_path,
        dtype=str,
        keep_default_na=False
    )

    # Assert
    date_columns = [
        "arrival_date",
        "booking_date",
        "expected_checkout_date"
    ]

    for column in date_columns:

        expected_dates = (
            export_sample[column]
            .dt.strftime("%Y-%m-%d")
            .tolist()
        )

        assert exported[column].tolist() == expected_dates

    negative_adr_rows = exported.loc[
        exported["negative_adr_flag"].eq("1")
    ]

    assert len(negative_adr_rows) == 1

    assert negative_adr_rows["adr_for_analysis"].eq("").all()

    assert negative_adr_rows["booked_value_proxy"].eq("").all()

    assert negative_adr_rows["stayed_value_proxy"].eq("").all()

    assert negative_adr_rows["canceled_value_proxy"].astype(
        float
    ).eq(0).all()

    missing_country_rows = exported.loc[
        exported["country_missing"].eq("1")
    ]

    assert not missing_country_rows.empty

    assert missing_country_rows["country"].eq("Unknown").all()

# Existing File Protection Test
def test_export_rejects_existing_file(
    export_sample,
    tmp_path
):
    # Arrange
    output_path = export_prepared_bookings(
        export_sample,
        tmp_path
    )

    original_content = output_path.read_bytes()

    # Act and Assert
    with pytest.raises(FileExistsError):

        export_prepared_bookings(
            export_sample.iloc[:1],
            tmp_path
        )

    assert output_path.read_bytes() == original_content

# Explicit Overwrite Test
def test_export_allows_explicit_overwrite(
    export_sample,
    tmp_path
):
    # Arrange
    output_path = export_prepared_bookings(
        export_sample,
        tmp_path
    )

    smaller_sample = export_sample.iloc[:1].copy()

    # Act
    overwritten_path = export_prepared_bookings(
        smaller_sample,
        tmp_path,
        overwrite=True
    )

    exported = pd.read_csv(overwritten_path)

    # Assert
    assert overwritten_path == output_path

    assert exported.shape == (1, 55)

    assert exported["source_row_id"].tolist() == (
        smaller_sample["source_row_id"].tolist()
    )

# Invalid Schema Tests
@pytest.mark.parametrize(
    "invalid_case",
    [
        "missing_column",
        "extra_column",
        "reordered_columns"
    ]
)
def test_export_rejects_invalid_schema(
    export_sample,
    tmp_path,
    invalid_case
):
    # Arrange
    if invalid_case == "missing_column":

        invalid_sample = export_sample.drop(
            columns=["hotel"]
        )

    elif invalid_case == "extra_column":

        invalid_sample = export_sample.assign(
            unexpected_column=1
        )

    else:

        invalid_sample = export_sample[
            list(reversed(export_sample.columns))
        ]

    # Act and Assert
    with pytest.raises(
        ValueError,
        match="prepared column contract"
    ):
        export_prepared_bookings(
            invalid_sample,
            tmp_path
        )

    assert not (
        tmp_path / PROCESSED_FILE_NAME
    ).exists()

# Export Non-Mutation Test
def test_export_preserves_input(
    export_sample,
    tmp_path
):
    # Arrange
    original = export_sample.copy(deep=True)

    # Act
    export_prepared_bookings(
        export_sample,
        tmp_path
    )

    # Assert
    pd.testing.assert_frame_equal(
        export_sample,
        original,
        check_exact=True
    )

# python -m pytest tests/test_real_data.py -k export -v
# python -m pytest tests/test_real_data.py -q
# python -m pytest -q

# Full Dataset Round-Trip Fixture
@pytest.fixture(scope="module")
def roundtrip_bookings(
    real_prepared_bookings,
    tmp_path_factory
):
    """Export and restore the complete analytical dataset."""

    output_dir = tmp_path_factory.mktemp(
        "full_dataset_roundtrip"
    )

    output_path = export_prepared_bookings(
        real_prepared_bookings,
        output_dir
    )

    restored = load_prepared_bookings(
        output_path
    )

    return restored

# Structure and Data Type Test
def test_roundtrip_schema(
    real_prepared_bookings,
    roundtrip_bookings
):
    # Assert
    assert roundtrip_bookings.shape == (119390, 55)

    assert (
        roundtrip_bookings.columns.tolist()
        == PREPARED_COLUMNS
    )

    pd.testing.assert_index_equal(
        roundtrip_bookings.index,
        real_prepared_bookings.reset_index(drop=True).index
    )

    for column, expected_dtype in EXACT_DTYPES.items():

        assert str(
            roundtrip_bookings[column].dtype
        ) == expected_dtype, column

    for column in ORIGINAL_INTEGER_COLUMNS:

        assert pd.api.types.is_integer_dtype(
            roundtrip_bookings[column].dtype
        ), column

    for column in ORIGINAL_STRING_COLUMNS:

        assert pd.api.types.is_string_dtype(
            roundtrip_bookings[column]
        ), column

    for column in DATETIME_COLUMNS:

        assert pd.api.types.is_datetime64_any_dtype(
            roundtrip_bookings[column].dtype
        ), column

    assert roundtrip_bookings["lead_time_group"].cat.ordered

    assert (
        roundtrip_bookings["lead_time_group"]
        .cat.categories.tolist()
        == EXPECTED_LEAD_TIME_CATEGORIES
    )

    pd.testing.assert_series_equal(
        roundtrip_bookings["source_row_id"],
        real_prepared_bookings["source_row_id"]
        .reset_index(drop=True)
    )

    assert roundtrip_bookings["source_row_id"].is_unique

# Exact Non-Floating-Point Comparison
def test_roundtrip_exact_values(
    real_prepared_bookings,
    roundtrip_bookings
):
    # Arrange
    float_columns = [
        "adr",
        "adr_for_analysis",
        "booked_value_proxy",
        "canceled_value_proxy",
        "stayed_value_proxy"
    ]

    exact_columns = [
        column
        for column in PREPARED_COLUMNS
        if column not in float_columns
    ]

    expected = (
        real_prepared_bookings[exact_columns]
        .reset_index(drop=True)
        .copy()
    )

    for column in ORIGINAL_STRING_COLUMNS:

        expected[column] = expected[column].astype(
            "string"
        )

    for column in ORIGINAL_INTEGER_COLUMNS:

        expected[column] = expected[column].astype(
            "int64"
        )

    for column in DATETIME_COLUMNS:

        expected[column] = expected[column].astype(
            "datetime64[ns]"
        )

    # Assert
    pd.testing.assert_frame_equal(
        roundtrip_bookings[exact_columns],
        expected,
        check_exact=True
    )

# Floating-Point and Missing Value Comparison
def test_roundtrip_float_and_missing_values(
    real_prepared_bookings,
    roundtrip_bookings
):
    # Arrange
    float_columns = [
        "adr",
        "adr_for_analysis",
        "booked_value_proxy",
        "canceled_value_proxy",
        "stayed_value_proxy"
    ]

    expected = (
        real_prepared_bookings
        .reset_index(drop=True)
    )

    # Assert
    pd.testing.assert_frame_equal(
        roundtrip_bookings.isna(),
        expected.isna(),
        check_exact=True
    )

    for column in float_columns:

        pd.testing.assert_series_equal(
            roundtrip_bookings[column].astype("float64"),
            expected[column].astype("float64"),
            check_exact=False,
            rtol=0,
            atol=1e-8
        )

    assert roundtrip_bookings.isna().sum().sum() == 128944

# Invalid CSV Input Tests
@pytest.mark.parametrize(
    "invalid_case, expected_message",
    [
        (
            "invalid_schema",
            "prepared column contract"
        ),
        (
            "invalid_category",
            "Invalid lead time category"
        ),
        (
            "invalid_flag",
            "Flag columns must contain only 0 and 1"
        ),
        (
            "missing_required_value",
            "Unexpected missing values"
        ),
        (
            "invalid_date_format",
            "Invalid date format"
        )
    ]
)
def test_roundtrip_rejects_invalid_csv(
    export_sample,
    tmp_path,
    invalid_case,
    expected_message
):
    # Arrange
    invalid_sample = export_sample.copy(deep=True)

    if invalid_case == "invalid_schema":

        invalid_sample = invalid_sample.drop(
            columns=["hotel"]
        )

    elif invalid_case == "invalid_category":

        invalid_sample["lead_time_group"] = (
            "Invalid group"
        )

    elif invalid_case == "invalid_flag":

        invalid_sample["company_missing"] = 257

    elif invalid_case == "missing_required_value":

        invalid_sample["hotel"] = pd.NA

    else:

        invalid_sample["arrival_date"] = "15/07/2016"

    input_path = tmp_path / PROCESSED_FILE_NAME

    invalid_sample.to_csv(
        input_path,
        index=False,
        encoding="utf-8",
        date_format="%Y-%m-%d",
        na_rep=""
    )

    # Act and Assert
    with pytest.raises(
        ValueError,
        match=expected_message
    ):
        load_prepared_bookings(input_path)

# Literal Text Preservation Test
def test_roundtrip_preserves_literal_na_text(
    export_sample,
    tmp_path
):
    # Arrange
    sample = export_sample.iloc[:1].copy()

    sample["country"] = sample["country"].astype(
        "string"
    )

    sample["country"] = "NA"

    # Act
    output_path = export_prepared_bookings(
        sample,
        tmp_path
    )

    restored = load_prepared_bookings(
        output_path
    )

    # Assert
    assert restored["country"].iloc[0] == "NA"

    assert restored["country"].notna().all()

# python -m pytest tests/test_real_data.py -k roundtrip -v
# python -m pytest tests/test_real_data.py -q
# python -m pytest -q

@pytest.fixture(
    scope="module",
    params=["temporary", "persistent"]
)
def roundtrip_bookings(
    request,
    real_prepared_bookings,
    tmp_path_factory
):
    """Restore temporary or persistent analytical datasets."""

    if request.param == "temporary":

        output_dir = tmp_path_factory.mktemp(
            "full_dataset_roundtrip"
        )

        output_path = export_prepared_bookings(
            real_prepared_bookings,
            output_dir
        )

    else:

        output_path = (
            PROJECT_ROOT
            / "data"
            / "processed"
            / PROCESSED_FILE_NAME
        )

        if not output_path.is_file():
            pytest.fail(
                f"Processed dataset not found: {output_path}"
            )

    restored = load_prepared_bookings(
        output_path
    )

    return restored
