import pandas as pd
import pytest

from src.data_cleaning import (
    handle_missing_values,
    handle_adr_values,
    add_data_quality_flags,
    clean_bookings
)

# Unit Testing: Single function

# A fixture is a reusable structure that prepares the data or objects required by test functions.

@pytest.fixture
def sample_bookings():
    return pd.DataFrame(
        {
            "company": [10.0, None, 30.0],
            "agent": [None, 20.0, 40.0],
            "children": [0.0, 2.0, None],
            "country": ["PRT", None, "GBR"],
            "is_canceled": [0, 1, 0]
        },
        index=[10, 20, 30]
    )

# Parametrization allows us to run the same test function multiple times with different inputs.
@pytest.mark.parametrize(
    "column, expected_values, expected_flags",
    [
        ("company", [10, None, 30], [0, 1, 0]),
        ("agent", [None, 20, 40], [1, 0, 0]),
        ("children", [0, 2, None], [0, 0, 1])
    ]
)

def test_nullable_integer_columns(
    sample_bookings,
    column,
    expected_values,
    expected_flags
):
    # Arrange
    expected = pd.Series(
        expected_values,
        index=sample_bookings.index,
        dtype="Int64",
        name=column
    )

    # Act
    cleaned = handle_missing_values(sample_bookings)

    # Assert
    pd.testing.assert_series_equal(
        cleaned[column],
        expected
    )

    assert cleaned[f"{column}_missing"].tolist() == expected_flags
    assert str(cleaned[f"{column}_missing"].dtype) == "int8"

def test_country_missing_values(sample_bookings):
    #Act
    cleaned = handle_missing_values(sample_bookings)

    # Assert
    assert cleaned["country"].tolist() == ["PRT", "Unknown", "GBR"]
    assert cleaned["country_missing"].tolist() == [0, 1, 0]
    assert str(cleaned["country"].dtype) == "string"
    assert str(cleaned["country_missing"].dtype) == "int8"

def test_original_dataframe_is_unchanged(sample_bookings):
    # Arrange
    original = sample_bookings.copy(deep=True)

    # Act
    cleaned = handle_missing_values(sample_bookings)

    # Assert
    pd.testing.assert_frame_equal(sample_bookings, original)
    assert cleaned is not sample_bookings

def test_rows_and_target_are_preserved(sample_bookings):
    # Act
    cleaned = handle_missing_values(sample_bookings)

    # Assert
    assert len(cleaned) == len(sample_bookings)

    pd.testing.assert_index_equal(
        cleaned.index,
        sample_bookings.index
    )

    pd.testing.assert_series_equal(
        cleaned["is_canceled"],
        sample_bookings["is_canceled"]
    )

def test_missing_required_column_raises_error(sample_bookings):
    # Arrange
    invalid_bookings = sample_bookings.drop(columns=["children"])

    # Act and Assert
    with pytest.raises(ValueError, match="children"):
        handle_missing_values(invalid_bookings)

@pytest.mark.parametrize(
    "adr, expected_adr, expected_negative, expected_extreme",
    [
        (-6.38, None, 1, 0),
        (-0.01, None, 1, 0),
        (0.0, 0.0, 0, 0),
        (0.01, 0.01, 0, 0),
        (100.0, 100.0, 0, 0),
        (5400.0, 5400.0, 0, 1),
        (5401.0, 5401.0, 0, 0),
        (None, None, 0, 0)
    ],
    ids=[
        "negative_adr",
        "below_zero",
        "zero_adr",
        "above_zero",
        "normal_adr",
        "extreme_adr",
        "above_extreme_value",
        "missing_adr"
    ]
)

def test_adr_value_handling(
    adr,
    expected_adr,
    expected_negative,
    expected_extreme
):
    # Arrange
    bookings = pd.DataFrame({"adr": [adr]})

    expected = pd.Series(
        [expected_adr],
        dtype="Float64",
        name="adr_for_analysis"
    )

    # Act
    cleaned = handle_adr_values(bookings)

    # Assert
    pd.testing.assert_series_equal(
        cleaned["adr_for_analysis"],
        expected
    )

    assert cleaned["negative_adr_flag"].iloc[0] == expected_negative
    assert cleaned["extreme_adr_flag"].iloc[0] == expected_extreme

    assert str(cleaned["negative_adr_flag"].dtype) == "int8"
    assert str(cleaned["extreme_adr_flag"].dtype) == "int8"

def test_adr_preserves_original_data():
    # Arrange
    bookings = pd.DataFrame(
        {
            "adr": [-6.38, 0.0, 100.0, 5400.0],
            "is_canceled": [0, 1, 0, 1]
        },
        index=[10, 20, 30, 40]
    )

    original = bookings.copy(deep=True)

    # Act
    cleaned = handle_adr_values(bookings)

    # Assert
    pd.testing.assert_frame_equal(bookings, original)

    pd.testing.assert_frame_equal(
        cleaned[original.columns],
        original
    )

    assert cleaned is not bookings

def test_missing_adr_column_raises_error():
    # Arrange
    invalid_bookings = pd.DataFrame({
        "is_canceled": [0, 1]
    })

    # Act and Assert
    with pytest.raises(ValueError, match="adr"):
        handle_adr_values(invalid_bookings)

# python -m pytest tests/test_data_cleaning.py -k adr -v
# python -m pytest tests/test_data_cleaning.py -q
# python -m pytest -q

@pytest.mark.parametrize(
    "guest_counts, night_counts, expected_flags",
    [
        ([2, 1, 0], [0, 2], [0, 0, 0]),
        ([0, 0, 0], [0, 0], [1, 0, 1]),
        ([0, 2, 0], [1, 0], [0, 1, 0]),
        ([0, 0, 1], [0, 0], [0, 1, 1]),
        ([0, None, 0], [0, 2], [0, 0, 0]),
        ([0, None, 1], [0, 0], [0, 1, 1]),
        ([2, 0, 0], [None, 0], [0, 0, 0]),
        ([None, 1, 0], [0, 1], [0, 0, 0])
    ],
    ids=[
        "normal_booking",
        "zero_guests_and_nights",
        "children_without_adults",
        "baby_without_adults",
        "missing_children",
        "missing_children_with_baby",
        "missing_nights",
        "missing_adults"
    ]
)

def test_data_quality_flags(
    guest_counts,
    night_counts,
    expected_flags
):
    # Arrange
    columns = [
        "adults",
        "children",
        "babies",
        "stays_in_weekend_nights",
        "stays_in_week_nights"
    ]

    flag_columns = [
        "zero_guests_flag",
        "zero_adults_flag",
        "zero_nights_flag"
    ]

    bookings = pd.DataFrame(
        [guest_counts + night_counts],
        columns=columns,
        dtype="Int64"
    )

    expected = pd.DataFrame(
        [expected_flags],
        columns=flag_columns,
        dtype="int8"
    )

    # Act
    cleaned = add_data_quality_flags(bookings)

    # Assert
    pd.testing.assert_frame_equal(
        cleaned[flag_columns],
        expected
    )

def test_quality_flags_preserve_original_data():
    # Arrange
    bookings = pd.DataFrame(
        {
            "adults": [2, 0, 0],
            "children": [1, 0, None],
            "babies": [0, 0, 1],
            "stays_in_weekend_nights": [1, 0, 2],
            "stays_in_week_nights": [2, 0, 3],
            "is_canceled": [0, 1, 0]
        },
        index=[10, 20, 30]
    )

    original = bookings.copy(deep=True)

    # Act
    cleaned = add_data_quality_flags(bookings)

    # Assert
    pd.testing.assert_frame_equal(bookings, original)

    pd.testing.assert_frame_equal(
        cleaned[original.columns],
        original
    )

    assert cleaned is not bookings

def test_quality_flags_missing_column_raises_error():
    # Arrange
    invalid_bookings = pd.DataFrame(
        {
            "adults": [2],
            "children": [0],
            "babies": [0],
            "stays_in_weekend_nights": [1]
        }
    )

    # Act and Assert
    with pytest.raises(
        ValueError,
        match="stays_in_week_nights"
    ):
        add_data_quality_flags(invalid_bookings)

# python -m pytest tests/test_data_cleaning.py -k "data_quality_flags or quality_flags" -v
# python -m pytest tests/test_data_cleaning.py -q
# python -m pytest -q

# Integration Testing: Functions that work together

@pytest.fixture
def pipeline_bookings():
    return pd.DataFrame(
        {
            "company": [10, None, None, 30, None],
            "agent": [None, 20, 20, 40, None],
            "children": [0, None, None, 0, 2],
            "country": ["PRT", None, None, "GBR", "PRT"],
            "adr": [-6.38, 5400, 5400, 0, 100],
            "adults": [2, 0, 0, 0, 0],
            "babies": [0, 1, 1, 0, 0],
            "stays_in_weekend_nights": [1, 0, 0, 0, 1],
            "stays_in_week_nights": [2, 0, 0, 0, 0],
            "is_canceled": [0, 1, 1, 0, 1],
            "hotel": [
                "City Hotel",
                "Resort Hotel",
                "Resort Hotel",
                "City Hotel",
                "City Hotel"
            ]
        },
        index=[10, 20, 30, 40, 50]
    )

def test_cleaning_pipeline_transformations(pipeline_bookings):
    # Arrange
    expected_flags = pd.DataFrame(
        {
            "company_missing": [0, 1, 1, 0, 1],
            "agent_missing": [1, 0, 0, 0, 1],
            "children_missing": [0, 1, 1, 0, 0],
            "country_missing": [0, 1, 1, 0, 0],
            "negative_adr_flag": [1, 0, 0, 0, 0],
            "extreme_adr_flag": [0, 1, 1, 0, 0],
            "zero_guests_flag": [0, 0, 0, 1, 0],
            "zero_adults_flag": [0, 1, 1, 0, 1],
            "zero_nights_flag": [0, 1, 1, 1, 0]
        },
        index=pipeline_bookings.index,
        dtype="int8"
    )

    expected_adr = pd.Series(
        [None, 5400, 5400, 0, 100],
        index=pipeline_bookings.index,
        dtype="Float64",
        name="adr_for_analysis"
    )

    # Act
    cleaned = clean_bookings(pipeline_bookings)

    # Assert
    pd.testing.assert_frame_equal(
        cleaned[expected_flags.columns],
        expected_flags
    )

    pd.testing.assert_series_equal(
        cleaned["adr_for_analysis"],
        expected_adr
    )

    assert cleaned["country"].tolist() == [
        "PRT", "Unknown", "Unknown", "GBR", "PRT"
    ]

    for column in ["company", "agent", "children"]:
        assert str(cleaned[column].dtype) == "Int64"

    assert cleaned.shape[1] == pipeline_bookings.shape[1] + 11

def test_cleaning_pipeline_preserves_input(pipeline_bookings):
    # Arrange
    original = pipeline_bookings.copy(deep=True)

    transformed_columns = [
        "company",
        "agent",
        "children",
        "country"
    ]

    unchanged_columns = original.columns.difference(
        transformed_columns,
        sort=False
    )

    # Act
    cleaned = clean_bookings(pipeline_bookings)

    # Assert
    pd.testing.assert_frame_equal(
        pipeline_bookings,
        original
    )

    pd.testing.assert_frame_equal(
        cleaned[unchanged_columns],
        original[unchanged_columns]
    )

    assert cleaned is not pipeline_bookings

def test_cleaning_pipeline_preserves_rows_and_duplicates(
    pipeline_bookings
):
    # Act
    cleaned = clean_bookings(pipeline_bookings)

    # Assert
    assert len(cleaned) == len(pipeline_bookings)

    pd.testing.assert_index_equal(
        cleaned.index,
        pipeline_bookings.index
    )

    assert cleaned["source_row_id"].is_unique

    assert cleaned["source_row_id"].tolist() == [0, 1, 2, 3, 4]

    assert pipeline_bookings.duplicated().sum() == 1

    assert (
        cleaned
        .drop(columns=["source_row_id"])
        .duplicated()
        .sum()
        == 1
    )

def test_cleaning_pipeline_missing_column_raises_error(
    pipeline_bookings
):
    # Arrange
    invalid_bookings = pipeline_bookings.drop(columns=["adr"])

    # Act and Assert
    with pytest.raises(ValueError, match="adr"):
        clean_bookings(invalid_bookings)

@pytest.mark.parametrize(
    "existing_column",
    ["country_missing", "source_row_id"]
)
def test_cleaning_pipeline_rejects_generated_columns(
    pipeline_bookings,
    existing_column
):
    # Arrange
    invalid_bookings = pipeline_bookings.assign(
        **{existing_column: 0}
    )

    # Act and Assert
    with pytest.raises(ValueError, match=existing_column):
        clean_bookings(invalid_bookings)

# python -m pytest tests/test_data_cleaning.py -k cleaning_pipeline -v
# python -m pytest tests/test_data_cleaning.py -q
# python -m pytest -q