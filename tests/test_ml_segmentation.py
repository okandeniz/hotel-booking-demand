import numpy as np
import pytest

from src.ml_segmentation import (
    align_cluster_labels,
    apply_cluster_mapping,
)


def test_cluster_label_alignment():
    reference = np.array([0, 0, 1, 1, 2, 2])
    candidate = np.array([2, 2, 0, 0, 1, 1])

    mapping = align_cluster_labels(
        reference, candidate, n_clusters=3
    )

    assert mapping == {0: 1, 1: 2, 2: 0}

    aligned = apply_cluster_mapping(
        candidate, mapping
    )

    np.testing.assert_array_equal(
        aligned, reference
    )


def test_missing_cluster_rejected():
    with pytest.raises(ValueError):
        align_cluster_labels(
            np.array([0, 0, 1, 1]),
            np.array([0, 0, 0, 0]),
            n_clusters=2,
        )


def test_unknown_cluster_rejected():
    with pytest.raises(ValueError):
        apply_cluster_mapping(
            np.array([0, 2]),
            {0: 1, 1: 0},
        )


def test_mapping_accepts_unseen_subset():
    aligned = apply_cluster_mapping(
        np.array([1, 1, 1]),
        {0: 1, 1: 0},
    )

    np.testing.assert_array_equal(
        aligned, np.array([0, 0, 0])
    )
