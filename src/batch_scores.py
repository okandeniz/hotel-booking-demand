"""Build one local booking-grain batch for the frozen final cohort."""

import argparse
import json
import os
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd
from threadpoolctl import threadpool_limits

from src.booking_scoring import (
    CUTOFF, MODEL_IDS, MODEL_VERSION, SCOPE, load_model, score_model, value_proxies,
)
from src.frozen_snapshot import HOLDOUT_ROWS, PREPARED_CSV, PREPARED_SHA256, frozen_holdout, load_snapshot


BATCH_CSV = PREPARED_CSV.parent / f"booking_scores_{MODEL_VERSION}.csv"
PROXY_FIELDS = ("booked_value", "cancellation_exposure", "expected_value")
PROXY_COLUMNS = tuple(f"{scenario}_{field}" for scenario in ("recorded", "estimated") for field in PROXY_FIELDS)


def build_batch(holdout, models):
    ids = holdout["source_row_id"]
    if ids.isna().any() or not ids.is_unique:
        raise ValueError("Batch requires unique, nonmissing source IDs.")
    nights = holdout["total_nights"]
    if not (nights.ge(0) & nights.lt(float("inf"))).fillna(False).all():
        raise ValueError("Booked nights must be valid and nonnegative.")
    with threadpool_limits(limits=4):
        cancellation = score_model("cancellation", models["cancellation"], holdout)
        adr = score_model("adr", models["adr"], holdout)
    batch = pd.concat([ids, nights, cancellation, adr], axis=1)
    batch["risk_flag"] = batch["risk_flag"].astype(int)
    recorded = holdout["adr_for_analysis"]
    for scenario, rate in (
        ("recorded", recorded.where(recorded.ge(0) & recorded.lt(float("inf")))),
        ("estimated", batch["predicted_adr"]),
    ):
        for field, values in zip(PROXY_FIELDS, value_proxies(batch["p_cancel"], rate, nights), strict=True):
            batch[f"{scenario}_{field}"] = values
    return batch.assign(
        cancellation_model_id=MODEL_IDS["cancellation"],
        adr_model_id=MODEL_IDS["adr"],
        model_version=MODEL_VERSION,
        snapshot_sha256=PREPARED_SHA256,
        training_cutoff=CUTOFF,
        scored_at_utc=datetime.now(UTC).isoformat(timespec="seconds"),
        score_scope=SCOPE,
    )


def summarize_batch(batch):
    return {
        "records": len(batch),
        "unique_ids": int(batch["source_row_id"].nunique()),
        "risk_flags": int(batch["risk_flag"].sum()),
        "recorded_coverage": int(batch["recorded_booked_value"].notna().sum()),
        "estimated_coverage": int(batch["estimated_booked_value"].notna().sum()),
        "proxy_totals": batch.loc[:, PROXY_COLUMNS].sum().to_dict(),
    }


def export_batch(path=BATCH_CSV):
    if path.exists():
        raise FileExistsError(f"Batch already exists: {path.name}.")
    holdout = frozen_holdout(load_snapshot())
    batch = build_batch(holdout, {track: load_model(track) for track in MODEL_IDS})
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".batch-", dir=path.parent) as staging:
        temporary_csv = Path(staging) / path.name
        batch.to_csv(temporary_csv, index=False)
        persisted = pd.read_csv(temporary_csv)
        pd.testing.assert_frame_equal(
            batch.reset_index(drop=True), persisted, check_dtype=False, atol=1e-10, rtol=0,
        )
        if len(persisted) != HOLDOUT_ROWS:
            raise ValueError("Unexpected persisted batch size.")
        # Windows rename is atomic and fails if another writer created the output.
        if os.name == "nt":
            temporary_csv.rename(path)
        else:
            os.link(temporary_csv, path)
    return summarize_batch(batch)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=BATCH_CSV)
    arguments = parser.parse_args()
    print(json.dumps(export_batch(arguments.output), indent=2))
