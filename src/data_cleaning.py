import pandas as pd

def handle_missing_values(df: pd.DataFrame) -> pd.DataFrame:
    """Handle missing booking values while preserving original information."""

    required_columns = ["company", "agent", "children", "country"]

    missing_columns = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    cleaned = df.copy()

    nullable_integer_columns = [
        "company",
        "agent",
        "children"
    ]

    for column in nullable_integer_columns:
        cleaned[f"{column}_missing"] = (
            cleaned[column].isna().astype("int8")
        )

        cleaned[column] = cleaned[column].astype("Int64")

    cleaned["country_missing"] = (
        cleaned["country"].isna().astype("int8")
    )

    cleaned["country"] = (
        cleaned["country"]
        .astype("string")
        .fillna("Unknown")
    )

    return cleaned


def handle_adr_values(df: pd.DataFrame) -> pd.DataFrame:
    """Create analytical ADR and flag unusual ADR values."""

    if "adr" not in df.columns:
        raise ValueError("Missing required column: adr")

    cleaned = df.copy()

    adr_values = cleaned["adr"].astype("Float64")

    negative_mask = adr_values.lt(0).fillna(False)
    extreme_mask = adr_values.eq(5400).fillna(False)

    cleaned["negative_adr_flag"] = negative_mask.astype("int8")

    cleaned["extreme_adr_flag"] = extreme_mask.astype("int8")

    cleaned["adr_for_analysis"] = adr_values.mask(negative_mask)

    return cleaned

def add_data_quality_flags(df: pd.DataFrame) -> pd.DataFrame:
    """Identify unusual guest counts and stay durations."""

    guest_columns = [
        "adults",
        "children",
        "babies"
    ]

    night_columns = [
        "stays_in_weekend_nights",
        "stays_in_week_nights"
    ]

    required_columns = guest_columns + night_columns

    missing_columns = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    cleaned = df.copy()

    zero_guests_mask = (
        cleaned[guest_columns]
        .eq(0)
        .fillna(False)
        .all(axis=1)
    )

    zero_adults_mask = (
       cleaned["adults"].eq(0).fillna(False)
       & (
           cleaned["children"].gt(0).fillna(False)
            | cleaned["babies"].gt(0).fillna(False)
       )
    )

    zero_nights_mask = (
        cleaned[night_columns]
        .eq(0)
        .fillna(False)
        .all(axis=1)
    )

    cleaned["zero_guests_flag"] = zero_guests_mask.astype("int8")
    cleaned["zero_adults_flag"] = zero_adults_mask.astype("int8")
    cleaned["zero_nights_flag"] = zero_nights_mask.astype("int8")

    return cleaned

# Development of a cleaning pipeline
def clean_bookings(df: pd.DataFrame) -> pd.DataFrame:
    """Apply the cleaning pipeline to raw booking records."""

    generated_columns = [
        "company_missing",
        "agent_missing",
        "children_missing",
        "country_missing",
        "negative_adr_flag",
        "extreme_adr_flag",
        "adr_for_analysis",
        "zero_guests_flag",
        "zero_adults_flag",
        "zero_nights_flag",
        "source_row_id"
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

    cleaned = handle_missing_values(df)

    cleaned = handle_adr_values(cleaned)

    cleaned = add_data_quality_flags(cleaned)

    cleaned["source_row_id"] = range(len(cleaned))

    return cleaned
