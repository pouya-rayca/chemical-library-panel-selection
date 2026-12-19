"""One acquisition path per design, shared across all nested budgets."""

from __future__ import annotations

import numpy as np


def _validate(matrix, budget):
    if matrix.ndim != 2 or matrix.shape[0] != matrix.shape[1]:
        raise ValueError("Expected square kernel")
    if not np.isfinite(matrix).all() or not np.allclose(matrix, matrix.T):
        raise ValueError("Expected finite symmetric kernel")
    if type(budget) is not int or not 1 <= budget <= len(matrix):
        raise ValueError("Budget outside library")


def coverage_path(matrix, budget):
    """Eager marginal gains provide a check against the package's lazy solver."""
    _validate(matrix, budget)
    selected = []
    best = np.zeros(len(matrix))
    for _ in range(budget):
        increments = np.maximum(matrix - best[None, :], 0).sum(axis=1)
        increments[selected] = -np.inf
        pick = int(increments.argmax())
        best = np.maximum(best, matrix[pick])
        selected.append(pick)
    return np.array(selected)


def covariance_path(matrix, budget, regularizer, *, criterion):
    """Select by marginal information or integrated posterior variance.

    Given posterior covariance C and independent observation noise tau, the
    rank-one reduction is C[:,j] C[j,:] / (tau + C[j,j]). The trace of this
    term sums variance reduction over the entire training library.
    """
    _validate(matrix, budget)
    if regularizer <= 0 or not np.isfinite(regularizer):
        raise ValueError("Need positive finite regularizer")
    if criterion not in ("entropy", "integrated"):
        raise ValueError("Unknown acquisition rule")
    covariance = matrix.astype(float, copy=True)
    available = np.ones(len(matrix), bool)
    chosen = []
    for _ in range(budget):
        variance = covariance.diagonal()
        if variance.min() < -1e-8:
            raise ValueError("Negative predictive variance")
        if criterion == "entropy":
            gain = variance
        else:
            reduction = np.einsum("ij,ij->j", covariance, covariance)
            gain = reduction / (regularizer + variance)
        index = int(np.where(available, gain, -np.inf).argmax())
        chosen.append(index)
        available[index] = False
        column = covariance[:, index].copy()
        covariance -= np.outer(column, column) / (regularizer + variance[index])
    return np.asarray(chosen)


def designs(matrix, budget, regularizer, seed):
    """Random tie order is common across methods. Labels are absent by design."""
    _validate(matrix, budget)
    order = np.random.default_rng(seed).permutation(len(matrix))
    shuffled = matrix[np.ix_(order, order)]
    result = {
        "random": order[:budget].copy(),
        "coverage": order[coverage_path(shuffled, budget)],
    }
    for criterion in ("entropy", "integrated"):
        indexes = covariance_path(shuffled, budget, regularizer, criterion=criterion)
        result[criterion] = order[indexes]
    return result


def estimate(gram, cross, labels, ridge):
    """Center labels using the acquired panel only. Float64 Cholesky solve."""
    if gram.shape != (len(labels), len(labels)) or cross.shape[1] != len(labels):
        raise ValueError("Prediction matrix and labels disagree")
    if (
        not len(labels)
        or not np.isfinite(labels).all()
        or not np.isfinite(ridge)
        or ridge <= 0
    ):
        raise ValueError("Invalid labels or regularizer")
    center = labels.mean()
    factor = np.linalg.cholesky(gram + ridge * np.eye(len(labels)))
    alpha = np.linalg.solve(factor.T, np.linalg.solve(factor, labels - center))
    return center + cross @ alpha
