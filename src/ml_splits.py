"""Temporal splitting and label maturity rules."""

import numpy as np
import pandas as pd


FINAL_CUTOFF = pd.Timestamp("2017-04-01")

VALIDATION_WINDOWS = (
    ("2016-04-01", "2016-07-01"),
    ("2016-07-01", "2016-10-01"),
    ("2016-10-01", "2017-01-01"),
    ("2017-01-01", "2017-04-01"),
)

def _booking_dates(data):
    """Return valid booking dates."""

    dates = pd.to_datetime(data["booking_date"])

    if dates.isna().any():
        raise ValueError("Missing booking dates.")

    return dates

def split_booking_positions(data):
    """Separate development and holdout row positions."""

    dates = _booking_dates(data)

    development = np.flatnonzero(
        dates.lt(FINAL_CUTOFF).to_numpy()
    )

    holdout = np.flatnonzero(
        dates.ge(FINAL_CUTOFF).to_numpy()
    )

    return development, holdout

def _development_dates(data):
    """Prevent holdout rows from entering model development."""

    dates = _booking_dates(data)

    if dates.ge(FINAL_CUTOFF).any():
        raise ValueError(
            "Holdout rows are not allowed in development."
        )

    return dates

def _eligible_mask(data, task, cutoff, booking_dates):
    """Identify valid targets available before a cutoff."""

    status_dates = pd.to_datetime(
        data["reservation_status_date"]
    )

    mature = (
        booking_dates.lt(cutoff)
        & status_dates.notna()
        & status_dates.ge(booking_dates)
        & status_dates.lt(cutoff)
    )

    if task == "classification":
        valid_target = data["is_canceled"].isin([0, 1])

    elif task == "regression":
        adr = data["adr_for_analysis"]

        valid_target = (
            adr.notna()
            & adr.ge(0)
            & adr.lt(np.inf)
        )

    else:
        raise ValueError(f"Unsupported task: {task}")

    return (mature & valid_target).fillna(False)

def make_supervised_fold(
    development,
    task,
    validation_start,
    validation_end,
):
    """Build one chronological supervised learning fold."""

    booking_dates = _development_dates(development)

    start = pd.Timestamp(validation_start)
    end = pd.Timestamp(validation_end)

    if not start < end <= FINAL_CUTOFF:
        raise ValueError("Invalid validation window.")

    train_mask = _eligible_mask(
        development,
        task,
        start,
        booking_dates,
    )

    validation_mask = (
        _eligible_mask(
            development,
            task,
            FINAL_CUTOFF,
            booking_dates,
        )
        & booking_dates.ge(start)
        & booking_dates.lt(end)
    )

    train_positions = np.flatnonzero(
        train_mask.to_numpy(dtype=bool)
    )

    validation_positions = np.flatnonzero(
        validation_mask.to_numpy(dtype=bool)
    )

    if not len(train_positions) or not len(validation_positions):
        raise ValueError("Empty training or validation fold.")

    return train_positions, validation_positions

def build_supervised_cv(
    development,
    task,
    *,
    include_sensitivity=False,
):
    """Build the approved temporal CV folds."""

    windows = (
        VALIDATION_WINDOWS
        if include_sensitivity
        else VALIDATION_WINDOWS[:3]
    )

    return [
        make_supervised_fold(
            development,
            task,
            validation_start=start,
            validation_end=end,
        )
        for start, end in windows
    ]

def final_training_positions(development, task):
    """Return eligible training rows before final holdout."""

    booking_dates = _development_dates(development)

    mask = _eligible_mask(
        development,
        task,
        FINAL_CUTOFF,
        booking_dates,
    )

    return np.flatnonzero(
        mask.to_numpy(dtype=bool)
    )
