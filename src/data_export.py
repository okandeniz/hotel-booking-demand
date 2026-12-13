from pathlib import Path

import pandas as pd

from src.schema import (
    PREPARED_COLUMNS,
    ORIGINAL_INTEGER_COLUMNS,
    ORIGINAL_STRING_COLUMNS,
    FLAG_COLUMNS,
    NULLABLE_INTEGER_COLUMNS,
    NULLABLE_FLOAT_COLUMNS,
    DATETIME_COLUMNS,
    NON_NULLABLE_COLUMNS,
    EXPECTED_LEAD_TIME_CATEGORIES
)

from hashlib import file_digest

from src.pipeline import prepare_bookings

PROCESSED_FILE_NAME = "hotel_bookings_clean.csv"

def export_prepared_bookings(
    df: pd.DataFrame,
    output_dir: Path,
    *,
    overwrite: bool = False
) -> Path:
    """Export the prepared booking dataset to a CSV file."""

    if df.columns.tolist() != PREPARED_COLUMNS:
        raise ValueError(
            "Input does not match the prepared column contract"
        )

    output_dir = Path(output_dir)

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    output_path = output_dir / PROCESSED_FILE_NAME

    write_mode = "w" if overwrite else "x"

    df.to_csv(
        output_path,
        index=False,
        header=True,
        encoding="utf-8",
        sep=",",
        decimal=".",
        date_format="%Y-%m-%d",
        na_rep="",
        mode=write_mode
    )

    return output_path

def load_prepared_bookings(
    input_path: Path
) -> pd.DataFrame:
    """Load an exported dataset and restore its analytical schema."""

    input_path = Path(input_path)

    read_dtypes = {
        **{
            column: "int64"
            for column in ORIGINAL_INTEGER_COLUMNS
        },
        **{
            column: "string"
            for column in ORIGINAL_STRING_COLUMNS
        },
        **{
            column: "Int64"
            for column in NULLABLE_INTEGER_COLUMNS
        },
        **{
            column: "float64"
            for column in NULLABLE_FLOAT_COLUMNS
        },
        **{
            column: "int64"
            for column in FLAG_COLUMNS
        },
        **{
            column: "string"
            for column in DATETIME_COLUMNS
        },
        "country": "string",
        "adr": "float64",
        "source_row_id": "int64",
        "arrival_iso_year": "int64",
        "arrival_iso_week": "int64",
        "lead_time_group": "string"
    }

    restored = pd.read_csv(
        input_path,
        dtype=read_dtypes,
        encoding="utf-8",
        sep=",",
        decimal=".",
        keep_default_na=False,
        na_values=[""],
        engine="c"
    )

    if restored.columns.tolist() != PREPARED_COLUMNS:
        raise ValueError(
            "CSV does not match the prepared column contract"
        )

    missing_counts = (
        restored[NON_NULLABLE_COLUMNS]
        .isna()
        .sum()
    )

    violations = missing_counts[
        missing_counts.gt(0)
    ].to_dict()

    if violations:
        raise ValueError(
            f"Unexpected missing values: {violations}"
        )

    if not restored[FLAG_COLUMNS].isin([0, 1]).all().all():
        raise ValueError("Flag columns must contain only 0 and 1")

    if not restored["is_canceled"].isin([0, 1]).all():
        raise ValueError("is_canceled must contain only 0 and 1")

    if not restored["arrival_iso_week"].between(1, 53).all():
        raise ValueError("Invalid ISO week values")

    if not restored["arrival_iso_year"].between(1, 9999).all():
        raise ValueError("Invalid ISO year values")

    if not restored["lead_time_group"].isin(
        EXPECTED_LEAD_TIME_CATEGORIES
    ).all():
        raise ValueError("Invalid lead time category")

    for column in FLAG_COLUMNS:
        restored[column] = restored[column].astype("int8")

    for column in NULLABLE_FLOAT_COLUMNS:
        restored[column] = restored[column].astype("Float64")

    restored["arrival_iso_year"] = (
        restored["arrival_iso_year"].astype("UInt32")
    )

    restored["arrival_iso_week"] = (
        restored["arrival_iso_week"].astype("UInt32")
    )

    for column in DATETIME_COLUMNS:

        valid_format = (
            restored[column]
            .str.fullmatch(r"\d{4}-\d{2}-\d{2}")
            .fillna(False)
        )

        if not valid_format.all():
            raise ValueError(
                f"Invalid date format: {column}"
            )

        restored[column] = pd.to_datetime(
            restored[column],
            format="%Y-%m-%d",
            errors="raise"
        ).astype("datetime64[ns]")

    restored["lead_time_group"] = pd.Categorical(
        restored["lead_time_group"],
        categories=EXPECTED_LEAD_TIME_CATEGORIES,
        ordered=True
    )

    return restored

def main() -> None:
    """Prepare and export the complete booking dataset."""

    project_root = Path(__file__).resolve().parents[1]

    raw_path = (
        project_root
        / "data"
        / "hotel_bookings.csv"
    )

    output_dir = (
        project_root
        / "data"
        / "processed"
    )

    raw = pd.read_csv(raw_path)

    prepared = prepare_bookings(raw)

    output_path = export_prepared_bookings(
        prepared,
        output_dir
    )

    file_size = output_path.stat().st_size

    with output_path.open("rb") as file:
        sha256 = file_digest(
            file,
            "sha256"
        ).hexdigest().upper()

    print("=" * 80)
    print("PROCESSED DATASET EXPORT")
    print("=" * 80)

    print(f"Raw dataset shape: {raw.shape}")
    print(f"Prepared dataset shape: {prepared.shape}")
    print(f"Output path: {output_path}")
    print(f"File size (bytes): {file_size:,}")
    print(f"File size (MiB): {file_size / 1024**2:.4f}")
    print(f"SHA-256: {sha256}")

    print("=" * 80)


if __name__ == "__main__":
    main()
