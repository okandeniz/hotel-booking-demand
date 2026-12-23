"""Transactionally load and reconcile the local model-score batch in SQL Server."""

import argparse
import json
import re
from contextlib import closing
from pathlib import Path

import numpy as np
import pandas as pd
import pyodbc

from scripts.reconcile_sql import CONNECTION_STRING
from src.batch_scores import BATCH_CSV, PROXY_COLUMNS, summarize_batch
from src.booking_scoring import CUTOFF, MODEL_IDS, MODEL_VERSION, SCOPE, THRESHOLD
from src.frozen_snapshot import HOLDOUT_ROWS, PREPARED_SHA256, ROOT


NUMERIC_COLUMNS = ("p_cancel", "predicted_adr", *PROXY_COLUMNS)
COLUMNS = (
    "source_row_id", "total_nights", "p_cancel", "risk_flag", "predicted_adr",
    *PROXY_COLUMNS, "cancellation_model_id", "adr_model_id", "model_version",
    "snapshot_sha256", "training_cutoff", "scored_at_utc", "score_scope",
)
KEY = (PREPARED_SHA256, MODEL_VERSION)
VERSION_FILTER = "snapshot_sha256 = ? AND model_version = ?"


def read_batch(path):
    batch = pd.read_csv(path)
    if (
        tuple(batch.columns) != COLUMNS
        or len(batch) != HOLDOUT_ROWS
        or not batch["source_row_id"].is_unique
        or not pd.api.types.is_integer_dtype(batch["source_row_id"])
        or not pd.api.types.is_integer_dtype(batch["total_nights"])
        or not batch["total_nights"].ge(0).all()
    ):
        raise ValueError("Invalid batch schema or booking grain.")
    for column, expected in {
        "snapshot_sha256": PREPARED_SHA256, "model_version": MODEL_VERSION,
        "training_cutoff": CUTOFF, "score_scope": SCOPE,
        "cancellation_model_id": MODEL_IDS["cancellation"], "adr_model_id": MODEL_IDS["adr"],
    }.items():
        if not batch[column].eq(expected).all():
            raise ValueError(f"Unexpected batch metadata: {column}.")
    if (
        not batch["p_cancel"].between(0, 1).all()
        or not batch["risk_flag"].eq(batch["p_cancel"].ge(THRESHOLD).astype(int)).all()
        or not batch["predicted_adr"].ge(0).all()
        or np.isinf(batch[list(NUMERIC_COLUMNS)].to_numpy()).any()
    ):
        raise ValueError("Invalid batch scores.")
    return batch.sort_values("source_row_id").reset_index(drop=True)


def reconcile(cursor, batch):
    comparable = ("source_row_id", "total_nights", "risk_flag", *NUMERIC_COLUMNS)
    cursor.execute(
        f"SELECT {', '.join(comparable)} FROM dbo.vw_booking_model_scores "
        f"WHERE {VERSION_FILTER} ORDER BY source_row_id",
        *KEY,
    )
    observed = pd.DataFrame.from_records([tuple(row) for row in cursor], columns=comparable)
    expected = batch.loc[:, comparable]
    pd.testing.assert_frame_equal(observed, expected, check_dtype=False, atol=1e-8, rtol=0)
    cursor.execute(
        f"""
        SELECT COUNT_BIG(*), COUNT(DISTINCT s.source_row_id), SUM(CAST(s.risk_flag AS int)),
               COUNT(s.recorded_booked_value), COUNT(s.estimated_booked_value),
               {', '.join(f'SUM(s.{field})' for field in PROXY_COLUMNS)},
               SUM(CASE WHEN b.booking_date < s.training_cutoff OR b.total_nights <> s.total_nights
                         OR ABS(b.booked_value_proxy - s.recorded_booked_value) > 0.00000001
                         OR (b.booked_value_proxy IS NULL AND s.recorded_booked_value IS NOT NULL)
                         OR (b.booked_value_proxy IS NOT NULL AND s.recorded_booked_value IS NULL)
                        THEN 1 ELSE 0 END)
        FROM dbo.booking_model_scores AS s
        INNER JOIN dbo.hotel_bookings AS b ON b.source_row_id = s.source_row_id
        WHERE s.snapshot_sha256 = ? AND s.model_version = ?
        """,
        *KEY,
    )
    observed_totals = tuple(cursor.fetchone())
    summary = summarize_batch(batch)
    if observed_totals[:5] != tuple(summary.values())[:5] or observed_totals[-1] != 0:
        raise ValueError("Batch counts, cutoff, or source facts failed SQL reconciliation.")
    aggregate_max_difference = max(
        abs(actual - expected)
        for actual, expected in zip(observed_totals[5:-1], summary["proxy_totals"].values(), strict=True)
    )
    if aggregate_max_difference > 0.01:
        raise ValueError("SQL proxy totals differ by more than 0.01.")
    return {
        **summary,
        "sql_max_abs_score_difference": float(
            (observed[list(NUMERIC_COLUMNS)] - expected[list(NUMERIC_COLUMNS)]).abs().max().max()
        ),
        "sql_max_abs_total_difference": aggregate_max_difference,
    }


def load_scores(path, *, commit=False, verify_only=False):
    batch = read_batch(path)
    with closing(pyodbc.connect(CONNECTION_STRING, timeout=8)) as connection:
        cursor = connection.cursor()
        try:
            if not verify_only:
                cursor.execute("SET XACT_ABORT ON; SET NOCOUNT ON;")
                sql = (ROOT / "sql/17_booking_scores.sql").read_text(encoding="utf-8")
                for statement in re.split(r"^GO\s*$", sql, flags=re.MULTILINE):
                    if statement.strip():
                        cursor.execute(statement)
                cursor.execute(
                    f"SELECT COUNT_BIG(*) FROM dbo.booking_model_scores WITH (UPDLOCK, HOLDLOCK) "
                    f"WHERE {VERSION_FILTER}", *KEY,
                )
                if cursor.fetchone()[0]:
                    raise ValueError("This snapshot and model version already exist. Use --verify-only.")
                records = batch.astype(object).where(batch.notna(), None)
                cursor.executemany(
                    f"INSERT INTO dbo.booking_model_scores ({', '.join(COLUMNS)}) "
                    f"VALUES ({', '.join('?' for _ in COLUMNS)})",
                    records.itertuples(index=False, name=None),
                )
            summary = reconcile(cursor, batch)
            if commit:
                connection.commit()
                return {"mode": "committed", **summary}
            return {"mode": "verified" if verify_only else "rolled_back", **summary}
        finally:
            if not commit or "summary" not in locals():
                connection.rollback()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch", type=Path, default=BATCH_CSV)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--commit", action="store_true", help="Keep the reconciled additive batch.")
    mode.add_argument("--verify-only", action="store_true", help="Read an existing batch.")
    args = parser.parse_args()
    print(json.dumps(load_scores(args.batch, commit=args.commit, verify_only=args.verify_only), indent=2))
