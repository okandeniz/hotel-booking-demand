"""Reusable preprocessing configurations for ML experiments."""

import numpy as np
import pandas as pd

from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import (
    StandardScaler,
    RobustScaler,
    MinMaxScaler,
    FunctionTransformer,
    PowerTransformer,
    OneHotEncoder
)

from sklearn.compose import ColumnTransformer

from sklearn.decomposition import PCA


def log1p_nonnegative(values):
    """Apply log1p to nonnegative numeric values."""

    values = np.asarray(values, dtype=float)

    if np.any(values < 0):
        raise ValueError(
            "Log1p requires nonnegative values."
        )

    return np.log1p(values)

def require_positive(values):
    """Validate the strictly positive Box-Cox domain."""

    values = np.asarray(values, dtype=float)

    if np.any(values <= 0):
        raise ValueError(
            "Box-Cox requires strictly positive values."
        )

    return values

def build_numeric_pipeline(pipeline_id: str) -> Pipeline:
    """Build a numeric preprocessing pipeline."""

    transformations = {
        "P00": [
            ("scaler", "passthrough"),
        ],
        "P01": [
            ("scaler", StandardScaler()),
        ],
        "P02": [
            ("scaler", RobustScaler()),
        ],
        "P03": [
            ("scaler", MinMaxScaler()),
        ],
        "P04": [
            (
                "log1p",
                FunctionTransformer(
                    func=log1p_nonnegative,
                    validate=True,
                    feature_names_out="one-to-one",
                ),
            ),
            ("scaler", StandardScaler()),
        ],
        "P05": [
            (
                "power",
                PowerTransformer(
                    method="yeo-johnson",
                    standardize=True,
                ),
            ),
        ],
       "P06": [
           (
                "positive_domain",
                FunctionTransformer(
                    func=require_positive,
                    validate=True,
                    feature_names_out="one-to-one",
                ),
            ),
            (
                "power",
                PowerTransformer(
                    method="box-cox",
                    standardize=True,
                ),
            ),
       ] ,
        "P08": [
            ("scaler", StandardScaler()),
            ("pca", PCA(n_components=0.95, svd_solver="full")),
        ],
    }

    if pipeline_id not in transformations:
        raise ValueError(
            f"Unsupported numeric pipeline: {pipeline_id}"
        )

    return Pipeline(
       steps=[
           (
               "imputer",
               SimpleImputer(
                   strategy="median",
                    keep_empty_features=True,
               ),
           ),
           *transformations[pipeline_id]
       ] 
    )

def normalize_categorical_values(values):
    """Convert categorical values into consistent strings."""

    frame = pd.DataFrame(values).astype("string")

    normalized = ("value=" + frame).fillna(
        "missing="
    )

    return normalized.to_numpy(dtype=object)

def build_categorical_pipeline(
    *,
    rare_min_frequency=None,
    sparse_output=True,
) -> Pipeline:
    """Build a categorical preprocessing pipeline."""

    unknown_policy = (
        "ignore"
        if rare_min_frequency is None
        else "infrequent_if_exist"
    )

    return Pipeline(
        steps=[
            (
                "normalize",
                FunctionTransformer(
                    func=normalize_categorical_values,
                    validate=False,
                    feature_names_out="one-to-one",
                ),
            ),
            (
                "encoder",
                OneHotEncoder(
                    handle_unknown=unknown_policy,
                    min_frequency=rare_min_frequency,
                    sparse_output=sparse_output,
                ),
            ),
        ]
    )

def build_preprocessor(
    numeric_groups: dict[str, list[str]],
    categorical_columns: list[str],
    *,
    rare_min_frequency=None,
    sparse_output=True,
) -> ColumnTransformer:
    """Build a mixed-type column preprocessor."""

    selected_columns = [
        column
        for columns in numeric_groups.values()
        for column in columns
    ] + categorical_columns

    if not selected_columns:
        raise ValueError("No features were selected.")

    if len(selected_columns) != len(set(selected_columns)):
        raise ValueError(
            "A feature cannot belong to more than one group."
        )

    transformers = []

    for pipeline_id, columns in numeric_groups.items():
        if columns:
            transformers.append(
                (
                    pipeline_id.lower(),
                    build_numeric_pipeline(pipeline_id),
                    columns,
                )
            )

    if categorical_columns:
        transformers.append(
            (
                "categorical",
                build_categorical_pipeline(
                    rare_min_frequency=rare_min_frequency,
                    sparse_output=sparse_output,
                ),
                categorical_columns,
            )
        )

    return ColumnTransformer(
        transformers=transformers,
        remainder="drop",
        sparse_threshold=1.0 if sparse_output else 0.0,
    )


