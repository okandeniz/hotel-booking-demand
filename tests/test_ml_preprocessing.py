import numpy as np
import pandas as pd
import pytest

from src.ml_preprocessing import (
    build_numeric_pipeline,
    build_categorical_pipeline,
    build_preprocessor,
)

@pytest.mark.parametrize(
    "pipeline_id, expected_missing_value",
    [
        ("P00", 2.0),
        ("P01", 0.0),
        ("P02", 0.0),
        ("P03", 0.5),
    ]
)

def test_numeric_pipeline_transform(
    pipeline_id,
    expected_missing_value,
):
    X_train = np.array([
        [1.0],
        [3.0],
        [np.nan],
    ])

    X_validation = np.array([
        [np.nan],
        [100.0],
    ])

    pipeline = build_numeric_pipeline(pipeline_id)

    pipeline.fit(X_train)

    result = pipeline.transform(X_validation)

    assert result.shape == (2, 1)

    assert result[0, 0] == pytest.approx(
        expected_missing_value
    )

    assert (
        pipeline.named_steps["imputer"].statistics_[0]
        == pytest.approx(2.0)
    )

def test_unsupported_numeric_pipeline():
    with pytest.raises(ValueError):
        build_numeric_pipeline("INVALID")

def test_minmax_validation_value_can_exceed_one():
    X_train = np.array([[10.0], [20.0]])
    X_validation = np.array([[30.0]])

    pipeline = build_numeric_pipeline("P03")
    pipeline.fit(X_train)

    result = pipeline.transform(X_validation)

    assert result[0, 0] == pytest.approx(2.0)

def test_log1p_pipeline_uses_training_statistics():
    X_train = np.array([
        [0.0],
        [3.0],
        [8.0],
    ])

    X_validation = np.array([
        [2.0],
        [np.nan],
    ])

    pipeline = build_numeric_pipeline("P04")
    pipeline.fit(X_train)

    transformed_train = np.log1p(X_train)

    expected = (
        np.log1p(np.array([[2.0], [3.0]]))
        - transformed_train.mean()
    ) / transformed_train.std()

    result = pipeline.transform(X_validation)

    np.testing.assert_allclose(result, expected)

@pytest.mark.parametrize(
    "pipeline_id, train_values, validation_values",
    [
        (
            "P05",
            [-3.0, -1.0, 0.0, 2.0, 8.0, np.nan],
            [-2.0, 0.0, 5.0, np.nan],
        ),
        (
            "P06",
            [1.0, 2.0, 4.0, 8.0, np.nan],
            [0.5, 5.0, np.nan],
        ),
    ],
)
def test_power_pipeline_transform_is_finite(
    pipeline_id,
    train_values,
    validation_values,
):
    X_train = np.array(train_values).reshape(-1, 1)
    X_validation = np.array(
        validation_values
    ).reshape(-1, 1)

    pipeline = build_numeric_pipeline(pipeline_id)
    pipeline.fit(X_train)

    lambdas_before = (
        pipeline.named_steps["power"]
        .lambdas_.copy()
    )

    result = pipeline.transform(X_validation)

    assert result.shape == X_validation.shape
    assert np.isfinite(result).all()

    np.testing.assert_array_equal(
        pipeline.named_steps["power"].lambdas_,
        lambdas_before,
    )

@pytest.mark.parametrize(
    "pipeline_id, invalid_value",
    [
        ("P04", -1.0),
        ("P06", 0.0),
        ("P06", -1.0),
    ],
)
def test_numeric_pipeline_rejects_invalid_domain(
    pipeline_id,
    invalid_value,
):
    X_train = np.array([[1.0], [2.0], [4.0]])
    X_invalid = np.array([[invalid_value]])

    pipeline = build_numeric_pipeline(pipeline_id)

    with pytest.raises(ValueError):
        pipeline.fit(
            np.array(
                [[1.0], [2.0], [invalid_value]]
            )
        )

    pipeline.fit(X_train)

    with pytest.raises(ValueError):
        pipeline.transform(X_invalid)

def test_categorical_pipeline_missing_and_unknown():
    X_train = pd.DataFrame({
        "category": pd.Series(
            ["A", pd.NA, "missing="],
            dtype="string",
        )
    })

    X_validation = pd.DataFrame({
        "category": pd.Series(
            ["B", pd.NA, "missing="],
            dtype="string",
        )
    })

    pipeline = build_categorical_pipeline(
        sparse_output=False
    )

    pipeline.fit(X_train)

    result = pipeline.transform(X_validation)

    assert result.shape == (3, 3)
    assert result[0].sum() == 0
    assert result[1].sum() == 1
    assert result[2].sum() == 1

    assert not np.array_equal(result[1], result[2])

def test_rare_categories_are_grouped_on_training():
    X_train = pd.DataFrame({
        "category": ["A", "A", "A", "B", "C"]
    })

    X_validation = pd.DataFrame({
        "category": ["B", "D"]
    })

    pipeline = build_categorical_pipeline(
        rare_min_frequency=2,
        sparse_output=False,
    )

    pipeline.fit(X_train)

    result = pipeline.transform(X_validation)

    assert result.shape == (2, 2)

    np.testing.assert_array_equal(
        result[0],
        result[1],
    )

    assert result[0].sum() == 1

def test_preprocessor_drops_unselected_features():
    X_train = pd.DataFrame({
        "lead_time": [0, 3, 8],
        "total_nights": [1, 2, 3],
        "hotel": ["City", "Resort", "City"],
        "is_canceled": [0, 1, 0],
    })

    X_validation = pd.DataFrame({
        "lead_time": [2],
        "total_nights": [np.nan],
        "hotel": ["Unknown Hotel"],
        "is_canceled": [1],
    })

    preprocessor = build_preprocessor(
        numeric_groups={
            "P04": ["lead_time"],
            "P01": ["total_nights"],
        },
        categorical_columns=["hotel"],
        sparse_output=False,
    )

    preprocessor.fit(X_train)

    result = preprocessor.transform(X_validation)
    names = preprocessor.get_feature_names_out()

    assert result.shape == (1, 4)
    assert result[0, 1] == pytest.approx(0.0)
    assert not any(
        "is_canceled" in name for name in names
    )

@pytest.mark.parametrize(
    "numeric_groups, categorical_columns",
    [
        (
            {"P01": ["lead_time"], "P02": ["lead_time"]},
            [],
        ),
        (
            {"P01": ["lead_time"]},
            ["lead_time"],
        ),
    ],
)
def test_preprocessor_rejects_overlapping_features(
    numeric_groups,
    categorical_columns,
):
    with pytest.raises(
        ValueError,
        match="more than one group",
    ):
        build_preprocessor(
            numeric_groups=numeric_groups,
            categorical_columns=categorical_columns,
        )

def test_pca_reduces_numeric_dimensions_without_refit():
    X_train = pd.DataFrame({
        "feature_1": [1.0, 2.0, 3.0, 4.0],
        "feature_2": [2.0, 4.0, 6.0, 8.0],
        "hotel": ["City", "Resort", "City", "Resort"],
    })

    X_validation = pd.DataFrame({
        "feature_1": [100.0, 200.0],
        "feature_2": [300.0, -400.0],
        "hotel": ["City", "Unknown Hotel"],
    })

    preprocessor = build_preprocessor(
        numeric_groups={
            "P08": ["feature_1", "feature_2"],
        },
        categorical_columns=["hotel"],
        sparse_output=False,
    )

    preprocessor.fit(X_train)

    pca = (
        preprocessor
        .named_transformers_["p08"]
        .named_steps["pca"]
    )

    components_before = pca.components_.copy()

    result = preprocessor.transform(X_validation)

    assert pca.n_components_ == 1
    assert result.shape == (2, 3)
    assert np.isfinite(result).all()

    np.testing.assert_array_equal(
        pca.components_,
        components_before,
    )

