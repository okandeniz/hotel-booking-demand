import pandas as pd

def build_cleaning_audit(
    raw: pd.DataFrame,
    prepared: pd.DataFrame
) -> pd.DataFrame:
    """Build a row-level audit for the 17 cleaning decisions."""

    if not raw.index.equals(prepared.index):
        raise ValueError("Raw and prepared indexes must match")

    expected_ids = pd.Series(
        range(len(raw)),
        index=raw.index,
        dtype="int64",
        name="source_row_id"
    )

    if not prepared["source_row_id"].equals(expected_ids):
        raise ValueError("Invalid source row IDs")

    audit = pd.DataFrame(index=raw.index)

    audit["source_row_id"] = prepared["source_row_id"]

    audit["company_missing"] = prepared["company_missing"]

    audit["agent_missing"] = prepared["agent_missing"]

    audit["country_missing"] = prepared["country_missing"]

    audit["children_missing"] = prepared["children_missing"]

    audit["exact_duplicate_excess"] = (
        raw.duplicated(keep="first").astype("int8")
    )

    audit["maximum_adr"] = prepared["extreme_adr_flag"]

    audit["zero_total_guests"] = prepared["zero_guests_flag"]

    audit["zero_adults_with_other_guests"] = (
        prepared["zero_adults_flag"]
    )

    audit["zero_total_nights"] = prepared["zero_nights_flag"]

    audit["negative_adr"] = prepared["negative_adr_flag"]

    audit["zero_adr"] = raw["adr"].eq(0).astype("int8")

    audit["undefined_meal"] = (
        raw["meal"].eq("Undefined").astype("int8")
    )

    audit["undefined_market_segment"] = (
        raw["market_segment"].eq("Undefined").astype("int8")
    )

    audit["undefined_distribution_channel"] = (
        raw["distribution_channel"].eq("Undefined").astype("int8")
    )

    audit["iso_week_mismatch"] = (
        raw["arrival_date_week_number"]
        .ne(prepared["arrival_iso_week"])
        .astype("int8")
    )

    audit["checkout_date_mismatch"] = (
        prepared["checkout_date_mismatch_flag"]
    )

    audit["room_type_mismatch"] = (
        raw["reserved_room_type"]
        .ne(raw["assigned_room_type"])
        .astype("int8")
    )

    return audit
