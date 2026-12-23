"""Integrity and cohort contracts shared by the local retrospective tools."""

from hashlib import sha256
from pathlib import Path

import pandas as pd

from src.data_export import load_prepared_bookings
from src.ml_splits import split_booking_positions


ROOT = Path(__file__).resolve().parents[1]
RAW_CSV = ROOT / "data/hotel_bookings.csv"
PREPARED_CSV = ROOT / "data/processed/hotel_bookings_clean.csv"
RESEARCH_DIR = PREPARED_CSV.parent / "ml_research"
PREPARED_SHA256 = "61AA7AD4B10919491EEBCAD696896092911B7A8D9B84BD1063417E541C00509A"
HOLDOUT_ROWS = 9315
OBSERVATION_END = "2017-09-15"
HASHES = {
    RAW_CSV: "7C2AE42A7353905EA136E5C2287F17C92C5435826598BFBB8491C6F0C7B1FC06",
    PREPARED_CSV: PREPARED_SHA256,
    **{
        RESEARCH_DIR / name: digest
        for name, digest in {
            "cancellation/frozen_config.json": "12AFCD7F5815E081A2282D78D2940E692F09A76D64F6B23C8E53D3A859CE6080",
            "cancellation/holdout_predictions.csv": "1D3C6568C1D59BC3F0D0BC824C9D86B8678C19E0E491E19222AA63CB87428B8A",
            "adr/frozen_config.json": "44A5E7BBCA1A2C94250A88D64E9E5B34465F5EC454B819EAC1CFAE9B6E0EE754",
            "adr/holdout_predictions.csv": "DDF40A9020271F66ECCE4670226C6F334A0BECCD100AA9EB07BD49FB27D2E802",
            "segmentation/frozen_config.json": "47510AF9C9C1D44637126C1A73D84D4CCC9B7D25615BF4209D79EFC7921D3854",
            "segmentation/holdout_predictions.csv": "0C2FC51778FABFC87DC97F7302021DFCAA615E96FFB4B67A42B78AA252A857DC",
            "segmentation/final_evaluation.json": "22766F57F45F413B7996B7DE087E3915A990BD624E346FBA0D56D5A41FD6AC99",
            "forecast/frozen_config.json": "D230B7A4076576AA4717CA9513686DBC95AC85F48CFF3C123E754EEAB041707E",
            "forecast/holdout_predictions.csv": "EEDA0A8021905A6B24EB75FA07C46EB5AEE786D10F45631A948F99C469C1C63B",
            "forecast/final_evaluation.json": "3B861D528E5F228F9BB92EC3B1A2F28EA5D07AD04C104DA1376017C0A50DAFB2",
        }.items()
    },
}


def fingerprint(path):
    with Path(path).open("rb") as file:
        return sha256(file.read()).hexdigest().upper()


def verify_file(path, expected):
    if fingerprint(path) != expected:
        raise ValueError(f"Frozen fingerprint mismatch for {Path(path).name}.")


def verify_manifest():
    for path, expected in HASHES.items():
        verify_file(path, expected)
    return len(HASHES)


def load_snapshot(path=PREPARED_CSV):
    verify_file(path, PREPARED_SHA256)
    return load_prepared_bookings(path)


def frozen_holdout(bookings):
    """All 9,315 cutoff rows passed both frozen supervised eligibility rules."""
    _, positions = split_booking_positions(bookings)
    holdout = bookings.iloc[positions]
    if len(holdout) != HOLDOUT_ROWS or not holdout["source_row_id"].is_unique:
        raise ValueError("Unexpected final cohort grain or size.")
    return holdout


def verify_evaluation_eligibility(holdout):
    """Confirm the registered evaluation rules, separately from random sampling."""
    status = pd.to_datetime(holdout["reservation_status_date"])
    booking_dates = pd.to_datetime(holdout["booking_date"])
    valid = (
        status.notna()
        & status.ge(booking_dates)
        & status.lt(pd.Timestamp(OBSERVATION_END))
        & holdout["is_canceled"].isin([0, 1])
        & holdout["adr_for_analysis"].ge(0)
        & holdout["adr_for_analysis"].lt(float("inf"))
    )
    if not valid.fillna(False).all():
        raise ValueError("Frozen cohort does not match supervised eligibility.")


if __name__ == "__main__":
    print(f"{verify_manifest()} protected fingerprints match.")
