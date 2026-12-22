"""Point-in-time feature contracts for booking-level ML."""

import pandas as pd


SUPERVISED_NUMERIC = (
    "lead_time",
    "stays_in_weekend_nights",
    "stays_in_week_nights",
    "adults",
    "children",
    "babies",
)

SUPERVISED_CATEGORICAL = (
    "hotel",
    "meal",
    "reserved_room_type",
    "market_segment",
    "distribution_channel",
    "arrival_month",
    "arrival_day_of_week",
)

CLUSTER_NUMERIC = (
    "lead_time",
    "total_nights",
    "total_guests",
)

CLUSTER_CATEGORICAL = (
    "meal",
    "reserved_room_type",
    "market_segment",
    "distribution_channel",
)

CALENDAR_FEATURES = (
    "arrival_month",
    "arrival_day_of_week",
)

def get_feature_columns(task):
    """Return approved numeric and categorical features."""

    if task in ("classification", "regression"):
        return (
            list(SUPERVISED_NUMERIC),
            list(SUPERVISED_CATEGORICAL),
        )

    if task == "clustering":
        return (
            list(CLUSTER_NUMERIC),
            list(CLUSTER_CATEGORICAL),
        )

    raise ValueError(f"Unsupported task: {task}")

def build_booking_features(data, task):
    """Build approved features without outcome information."""

    numeric, categorical = get_feature_columns(task)

    selected = numeric + categorical

    input_columns = [
        col for col in selected
        if col not in CALENDAR_FEATURES
    ]

    required = input_columns.copy()

    supervised = task in (
        "classification",
        "regression",
    )

    if supervised:
        required.append("arrival_date")

    if not data.columns.is_unique:
        raise ValueError("Duplicate input column names.")

    missing = [
        col for col in required
        if col not in data.columns
    ]

    if missing:
        raise ValueError(
            f"Missing required features: {missing}"
        )

    features = data.loc[:, input_columns].copy()

    if supervised:
        arrival_dates = pd.to_datetime(
            data["arrival_date"]
        )

        if arrival_dates.isna().any():
            raise ValueError("Missing arrival dates.")

        features["arrival_month"] = (
            arrival_dates.dt.month
        )

        features["arrival_day_of_week"] = (
            arrival_dates.dt.day_of_week
        )

    return features.loc[:, selected]
