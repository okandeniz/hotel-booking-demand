import pandas as pd

MONTH_MAPPING = {
    "January": 1,
    "February": 2,
    "March": 3,
    "April": 4,
    "May": 5,
    "June": 6,
    "July": 7,
    "August": 8,
    "September": 9,
    "October": 10,
    "November": 11,
    "December": 12
}

LEAD_TIME_BINS = [-1, 7, 30, 90, 180, float("inf")]

LEAD_TIME_LABELS = [
    "0-7",
    "8-30",
    "31-90",
    "91-180",
    "181+"
]

def add_booking_dates(df: pd.DataFrame) -> pd.DataFrame:
    """Create arrival, derived booking, and ISO calendar features."""

    required_columns = [
        "arrival_date_year",
        "arrival_date_month",
        "arrival_date_day_of_month",
        "lead_time"
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    generated_columns = [
        "arrival_date",
        "booking_date",
        "arrival_iso_year",
        "arrival_iso_week"
    ]

    existing_columns = [
        column
        for column in generated_columns
        if column in df.columns
    ]

    if existing_columns:
        raise ValueError(
            f"Input already contains generated columns: {existing_columns}"
        )

    featured = df.copy()

    month_numbers = featured["arrival_date_month"].map(MONTH_MAPPING)

    if month_numbers.isna().any():
        raise ValueError("Missing or invalid arrival month")

    numeric_columns = [
        "arrival_date_year",
        "arrival_date_day_of_month",
        "lead_time"
    ]

    numeric_values = featured[numeric_columns].apply(
        pd.to_numeric,
        errors="raise"
    )

    if numeric_values.isna().any().any():
        raise ValueError("Missing numeric date values")

    if numeric_values.mod(1).ne(0).any().any():
        raise ValueError("Date values and lead time must be integers")

    if numeric_values["lead_time"].lt(0).any():
        raise ValueError("Lead time cannot be negative")

    numeric_values = numeric_values.astype("int64")

    date_parts = pd.DataFrame(
        {
            "year": numeric_values["arrival_date_year"],
            "month": month_numbers.astype("int64"),
            "day": numeric_values["arrival_date_day_of_month"]
        },
        index=featured.index
    )

    featured["arrival_date"] = pd.to_datetime(
        date_parts,
        errors="raise"
    )

    featured["booking_date"] = (
        featured["arrival_date"]
        - pd.to_timedelta(
            numeric_values["lead_time"],
            unit="D"
        )
    )

    iso_calendar = featured["arrival_date"].dt.isocalendar()

    featured["arrival_iso_year"] = iso_calendar["year"].astype("UInt32")
    featured["arrival_iso_week"] = iso_calendar["week"].astype("UInt32")

    return featured

def add_guest_stay_features(df: pd.DataFrame) -> pd.DataFrame:
    """Create guest counts, stay duration, and checkout features."""

    guest_columns = [
        "adults",
        "children",
        "babies"
    ]

    night_columns = [
        "stays_in_weekend_nights",
        "stays_in_week_nights"
    ]

    count_columns = guest_columns + night_columns

    required_columns = count_columns + [
        "arrival_date",
        "reservation_status",
        "reservation_status_date"
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    generated_columns = [
        "total_guests",
        "total_nights",
        "expected_checkout_date",
        "checkout_date_mismatch_flag"
    ]

    existing_columns = [
        column
        for column in generated_columns
        if column in df.columns
    ]

    if existing_columns:
        raise ValueError(
            f"Input already contains generated columns: {existing_columns}"
        )

    if not pd.api.types.is_datetime64_any_dtype(df["arrival_date"]):
        raise ValueError("arrival_date must have a datetime dtype")

    featured = df.copy()

    count_values = featured[count_columns].apply(
        pd.to_numeric,
        errors="raise"
    )

    if count_values.lt(0).fillna(False).any().any():
        raise ValueError("Guest and night counts cannot be negative")

    if count_values.mod(1).ne(0).fillna(False).any().any():
        raise ValueError("Guest and night counts must be integers")

    count_values = count_values.astype("Int64")

    featured["total_guests"] = (
        count_values[guest_columns]
        .sum(axis=1, min_count=3)
        .astype("Int64")
    )

    featured["total_nights"] = (
        count_values[night_columns]
        .sum(axis=1, min_count=2)
        .astype("Int64")
    )

    featured["expected_checkout_date"] = (
        featured["arrival_date"]
        + pd.to_timedelta(
            featured["total_nights"].astype("float64"),
            unit="D"
        )
    )

    checked_out_mask = (
        featured["reservation_status"]
        .eq("Check-Out")
        .fillna(False)
    )

    status_dates = pd.to_datetime(
        featured["reservation_status_date"].where(
            checked_out_mask
        ),
        errors="raise"
    )

    comparable_dates_mask = (
        featured["expected_checkout_date"].notna()
        & status_dates.notna()
    )

    checkout_mismatch_mask = (
        checked_out_mask
        & comparable_dates_mask
        & featured["expected_checkout_date"].ne(status_dates)
    )

    featured["checkout_date_mismatch_flag"] = (
        checkout_mismatch_mask.astype("int8")
    )

    return featured

def add_lead_time_features(df: pd.DataFrame) -> pd.DataFrame:
    """Create ordered lead time groups using fixed business rules."""

    if "lead_time" not in df.columns:
        raise ValueError("Missing required column: lead_time")

    if "lead_time_group" in df.columns:
        raise ValueError(
            "Input already contains generated column: lead_time_group"
        )

    featured = df.copy()

    lead_time = pd.to_numeric(
        featured["lead_time"],
        errors="raise"
    )

    if lead_time.isna().any():
        raise ValueError("Lead time cannot be missing")

    if lead_time.isin(
        [float("inf"), float("-inf")]
    ).any():
        raise ValueError("Lead time must be finite")

    if lead_time.lt(0).any():
        raise ValueError("Lead time cannot be negative")

    if lead_time.mod(1).ne(0).any():
        raise ValueError("Lead time must contain integer values")

    featured["lead_time_group"] = pd.cut(
        lead_time,
        bins=LEAD_TIME_BINS,
        labels=LEAD_TIME_LABELS,
        right=True,
        ordered=True
    )

    return featured

def add_booking_value_features(df: pd.DataFrame) -> pd.DataFrame:
    """Create analytical booking value proxies."""

    required_columns = [
        "adr_for_analysis",
        "total_nights",
        "is_canceled"
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    generated_columns = [
        "booked_value_proxy",
        "canceled_value_proxy",
        "stayed_value_proxy"
    ]

    existing_columns = [
        column
        for column in generated_columns
        if column in df.columns
    ]

    if existing_columns:
        raise ValueError(
            f"Input already contains generated columns: {existing_columns}"
        )

    featured = df.copy()

    adr = pd.to_numeric(
        featured["adr_for_analysis"],
        errors="raise"
    ).astype("Float64")

    nights = pd.to_numeric(
        featured["total_nights"],
        errors="raise"
    ).astype("Float64")

    target = featured["is_canceled"]

    if adr.isin([float("inf"), float("-inf")]).any():
        raise ValueError("Analytical ADR must be finite")

    if nights.isin([float("inf"), float("-inf")]).any():
        raise ValueError("Total nights must be finite")

    if adr.lt(0).fillna(False).any():
        raise ValueError("Analytical ADR cannot be negative")

    if nights.lt(0).fillna(False).any():
        raise ValueError("Total nights cannot be negative")

    if nights.mod(1).ne(0).fillna(False).any():
        raise ValueError("Total nights must contain integer values")

    if target.isna().any() or not target.isin([0, 1]).all():
        raise ValueError("is_canceled must contain only 0 and 1")

    booked_value = (adr * nights).astype("Float64")

    featured["booked_value_proxy"] = booked_value

    featured["canceled_value_proxy"] = booked_value.where(
        target.eq(1),
        other=0.0
    )

    featured["stayed_value_proxy"] = booked_value.where(
        target.eq(0),
        other=0.0
    )

    return featured

def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """Apply feature engineering to cleaned booking records."""

    featured = add_booking_dates(df)

    featured = add_guest_stay_features(featured)

    featured = add_lead_time_features(featured)

    featured = add_booking_value_features(featured)

    return featured
