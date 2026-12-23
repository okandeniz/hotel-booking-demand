"""Feature-only Random Fill from the verified frozen test cohort."""

import random

import pandas as pd

from app.scoring_service import BookingInput
from src.frozen_snapshot import PREPARED_CSV, frozen_holdout, load_snapshot


INPUT_FIELDS = tuple(BookingInput.model_fields)


def load_random_pool(path=PREPARED_CSV):
    holdout = frozen_holdout(load_snapshot(path))
    # The frozen snapshot and ID parity establish eligibility for all cutoff rows.
    return holdout.set_index("source_row_id").loc[:, INPUT_FIELDS]


def random_booking(pool, rng=None):
    if pool.empty:
        raise ValueError("The frozen final test cohort is empty.")
    generator = rng if rng is not None else random.SystemRandom()
    row = pool.iloc[generator.randrange(len(pool))]
    # Cast pandas scalars to the same types accepted by the service.
    values = row.to_dict()
    values["arrival_date"] = pd.Timestamp(values["arrival_date"]).date()
    values["children"] = None if pd.isna(values["children"]) else int(values["children"])
    return BookingInput.model_validate(values)
