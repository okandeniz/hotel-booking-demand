"""Cluster label alignment utilities."""

import numpy as np
from scipy.optimize import linear_sum_assignment


def align_cluster_labels(
    reference_labels,
    candidate_labels,
    n_clusters,
):
    """Map candidate cluster IDs to reference cluster IDs."""

    reference = np.asarray(reference_labels)
    candidate = np.asarray(candidate_labels)

    if (
        reference.ndim != 1
        or candidate.ndim != 1
        or reference.shape != candidate.shape
        or reference.size == 0
    ):
        raise ValueError("Invalid label arrays.")

    expected = set(range(n_clusters))

    if (
        not np.issubdtype(reference.dtype, np.integer)
        or not np.issubdtype(candidate.dtype, np.integer)
        or set(reference) != expected
        or set(candidate) != expected
    ):
        raise ValueError("Invalid cluster labels.")

    overlap = np.zeros(
        (n_clusters, n_clusters),
        dtype=int,
    )

    np.add.at(
        overlap,
        (candidate, reference),
        1,
    )

    candidate_ids, reference_ids = (
        linear_sum_assignment(-overlap)
    )

    return {
        int(candidate_id): int(reference_id)
        for candidate_id, reference_id in zip(
            candidate_ids, reference_ids
        )
    }


def apply_cluster_mapping(labels, mapping):
    """Convert raw model labels into stable profile IDs."""

    labels = np.asarray(labels)
    expected = set(range(len(mapping)))

    if (
        not mapping
        or set(mapping) != expected
        or set(mapping.values()) != expected
    ):
        raise ValueError("Invalid cluster mapping.")

    if (
        labels.ndim != 1
        or not np.issubdtype(labels.dtype, np.integer)
        or not set(labels).issubset(expected)
    ):
        raise ValueError("Invalid cluster labels.")

    lookup = np.array([
        mapping[i] for i in range(len(mapping))
    ])

    return lookup[labels]
