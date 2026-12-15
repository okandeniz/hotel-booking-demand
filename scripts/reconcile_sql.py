import csv
import math
from collections import Counter
from contextlib import closing
from datetime import date
from itertools import zip_longest
from pathlib import Path

import pyodbc

PROJECT_ROOT = Path(__file__).resolve().parents[1]

CSV_PATH = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "hotel_bookings_clean.csv"
)

EXPECTED_ROWS = 119390
EXPECTED_COLUMNS = 55

FLOAT_TOLERANCE = 1e-8
TOTAL_TOLERANCE = 0.01

CONNECTION_STRING = (
    "DRIVER={ODBC Driver 17 for SQL Server};"
    "SERVER=localhost;"
    "DATABASE=HotelBookingDemand;"
    "Trusted_Connection=yes;"
    "Encrypt=yes;"
    "TrustServerCertificate=yes;"
)

TEXT_COLUMNS = {
    "hotel",
    "arrival_date_month",
    "meal",
    "country",
    "market_segment",
    "distribution_channel",
    "reserved_room_type",
    "assigned_room_type",
    "deposit_type",
    "customer_type",
    "reservation_status",
    "lead_time_group",
}

DATE_COLUMNS = {
    "reservation_status_date",
    "arrival_date",
    "booking_date",
    "expected_checkout_date",
}

FLOAT_COLUMNS = {
    "adr",
    "adr_for_analysis",
    "booked_value_proxy",
    "canceled_value_proxy",
    "stayed_value_proxy",
}

PROXY_COLUMNS = (
    "booked_value_proxy",
    "canceled_value_proxy",
    "stayed_value_proxy",
)

def parse_csv_value(column, value):
    """Convert a CSV value according to the data contract."""

    if value == "":
        return None

    if column in TEXT_COLUMNS:
        return value

    if column in DATE_COLUMNS:
        return date.fromisoformat(value)

    if column in FLOAT_COLUMNS:
        return float(value)

    return int(value)

def values_match(column, expected, observed):
    """Compare values using the correct comparison policy."""

    if expected is None or observed is None:
        return expected is None and observed is None

    if column in FLOAT_COLUMNS:
        return math.isclose(
            expected,
            observed,
            rel_tol=0.0,
            abs_tol=FLOAT_TOLERANCE,
        )

    return expected == observed

def main():
    mismatch_counts = Counter()
    mismatch_examples = []

    null_position_mismatches = 0
    max_float_difference = 0.0
    compared_rows = 0

    source_proxy_values = {
        column: [] for column in PROXY_COLUMNS
    }

    with closing(
        pyodbc.connect(
            CONNECTION_STRING,
            timeout=10,
            autocommit=True,
        )
    ) as connection:

        cursor = connection.cursor()

        # Verify the active SQL Server connection
        cursor.execute(
            """
            SELECT
                DB_NAME(),
                CAST(
                    CONNECTIONPROPERTY('auth_scheme')
                    AS NVARCHAR(30)
                );
            """
        )

        database_name, auth_scheme = cursor.fetchone()

        print("=== CONNECTION ===")
        print(f"Database: {database_name}")
        print(f"Authentication: {auth_scheme}")

        # Read SQL records in source identifier order
        cursor.execute(
            """
            SELECT *
            FROM dbo.hotel_bookings
            ORDER BY source_row_id;
            """
        )

        sql_columns = [
            column[0] for column in cursor.description
        ]

        with CSV_PATH.open(
            encoding="utf-8",
            newline="",
        ) as file:

            reader = csv.reader(file, strict=True)
            csv_columns = next(reader)

            column_match = csv_columns == sql_columns

            print("\n=== SCHEMA RECONCILIATION ===")
            print(f"CSV columns: {len(csv_columns)}")
            print(f"SQL columns: {len(sql_columns)}")
            print(f"Column order match: {column_match}")

            if (
                not column_match
                or len(csv_columns) != EXPECTED_COLUMNS
            ):
                raise RuntimeError("Column reconciliation failed.")

            id_index = csv_columns.index("source_row_id")

            # Compare every source and SQL record
            for csv_row, sql_row in zip_longest(reader, cursor):

                if csv_row is None or sql_row is None:
                    raise RuntimeError("Row count mismatch.")

                if len(csv_row) != EXPECTED_COLUMNS:
                    raise RuntimeError("Invalid CSV row width.")

                source_id = int(csv_row[id_index])
                sql_id = sql_row[id_index]

                if (
                    source_id != sql_id
                    or source_id != compared_rows
                ):
                    raise RuntimeError(
                        f"Source ID mismatch: {source_id}, {sql_id}"
                    )

                for column, raw_value, observed in zip(
                    csv_columns,
                    csv_row,
                    sql_row,
                ):
                    expected = parse_csv_value(
                        column, raw_value
                    )

                    if column in PROXY_COLUMNS:
                        if expected is not None:
                            source_proxy_values[column].append(
                                expected
                            )

                    if (expected is None) != (observed is None):
                        null_position_mismatches += 1

                    if (
                        column in FLOAT_COLUMNS
                        and expected is not None
                        and observed is not None
                    ):
                        difference = abs(expected - observed)

                        max_float_difference = max(
                            max_float_difference,
                            difference,
                        )

                    if not values_match(
                        column, expected, observed
                    ):
                        mismatch_counts[column] += 1

                        if len(mismatch_examples) < 10:
                            mismatch_examples.append(
                                (
                                    source_id,
                                    column,
                                    expected,
                                    observed,
                                )
                            )

                compared_rows += 1

        # Obtain independent, unrounded SQL totals
        cursor.execute(
            """
            SELECT
                SUM(booked_value_proxy),
                SUM(canceled_value_proxy),
                SUM(stayed_value_proxy)
            FROM dbo.hotel_bookings;
            """
        )

        sql_totals = cursor.fetchone()

    # Report cell-level reconciliation
    mismatched_cells = sum(mismatch_counts.values())
    compared_cells = compared_rows * EXPECTED_COLUMNS

    print("\n=== CELL-LEVEL RECONCILIATION ===")
    print(f"Compared rows: {compared_rows}")
    print(f"Compared cells: {compared_cells}")
    print(f"Matched cells: {compared_cells - mismatched_cells}")
    print(f"Mismatched cells: {mismatched_cells}")
    print(f"Mismatched columns: {len(mismatch_counts)}")
    print(f"NULL position mismatches: {null_position_mismatches}")
    print(f"Maximum float difference: {max_float_difference:.12e}")
    print(f"Mismatch counts: {dict(mismatch_counts)}")
    print(f"Mismatch examples: {mismatch_examples}")

    # Compare independent aggregate values
    print("\n=== BOOKING VALUE RECONCILIATION ===")

    totals_match = True

    for column, sql_total in zip(PROXY_COLUMNS, sql_totals):

        python_total = math.fsum(
            source_proxy_values[column]
        )

        difference = abs(python_total - sql_total)

        passed = difference <= TOTAL_TOLERANCE
        totals_match = totals_match and passed

        print(f"\n{column}")
        print(f"Python total: {python_total:.10f}")
        print(f"SQL total:    {sql_total:.10f}")
        print(f"Difference:   {difference:.12e}")
        print(f"Status: {'PASS' if passed else 'FAIL'}")

    reconciliation_passed = (
        compared_rows == EXPECTED_ROWS
        and mismatched_cells == 0
        and null_position_mismatches == 0
        and totals_match
    )

    print("\n=== FINAL RECONCILIATION STATUS ===")
    print(f"Row count match: {compared_rows == EXPECTED_ROWS}")
    print(f"Cell-level match: {mismatched_cells == 0}")
    print(f"NULL position match: {null_position_mismatches == 0}")
    print(f"Aggregate match: {totals_match}")
    print(f"Overall status: {'PASS' if reconciliation_passed else 'FAIL'}")

    if not reconciliation_passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
