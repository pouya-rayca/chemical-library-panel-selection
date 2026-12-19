"""Paired out-of-fold evaluation of representation and predictive error."""

from __future__ import annotations

import platform
from dataclasses import asdict, dataclass

import numpy as np
import rdkit

from .design import designs, estimate
from .source import DIGEST, REVISION, URL, Library, partition


@dataclass(frozen=True)
class Protocol:
    folds: int = 5
    budgets: tuple[int, ...] = (16, 32, 64, 128)
    seed: int = 614
    ridge: float = 0.1
    thresholds: tuple[float, ...] = (1.0, 0.55)

    def validate(self):
        if not self.budgets or tuple(sorted(set(self.budgets))) != self.budgets:
            raise ValueError("Expected an increasing sequence of distinct budgets")
        if not self.thresholds or any(
            type(n) is not int or n < 1 for n in self.budgets
        ):
            raise ValueError("Invalid budget or empty protocols")
        if len(set(self.thresholds)) != len(self.thresholds):
            raise ValueError("Duplicated protocol")


def evaluate_fold(matrix, values, train, test, protocol, seed):
    """No model sees withheld features during design or withheld responses during fitting."""
    if len(np.intersect1d(train, test)) or len(np.unique(train)) != len(train):
        raise ValueError("Training and evaluation must be disjoint")
    gram = matrix[np.ix_(train, train)]
    paths = designs(gram, max(protocol.budgets), protocol.ridge, seed)
    for name, path in paths.items():
        for size in protocol.budgets:
            selected = train[path[:size]]
            cross = matrix[np.ix_(test, selected)]
            prediction = estimate(
                matrix[np.ix_(selected, selected)],
                cross,
                values[selected],
                protocol.ridge,
            )
            yield name, size, selected, prediction, cross.max(axis=1)


def summarize(residual, similarity, reference, fold_labels):
    errors = np.abs(residual)
    paired = errors - np.abs(reference)
    fold_means = [
        float(paired[fold_labels == f].mean()) for f in np.unique(fold_labels)
    ]
    return {
        "mae": float(errors.mean()),
        "rmse": float(np.sqrt(np.mean(residual**2))),
        "mean_nearest_similarity": float(similarity.mean()),
        "error_p90": float(np.quantile(errors, 0.9)),
        "paired_mae_minus_random": float(paired.mean()),
        "paired_fold_deltas": fold_means,
        "fold_wins_over_random": sum(x < 0 for x in fold_means),
    }


def evaluate(library: Library, protocol: Protocol, *, retain_predictions=False):
    protocol.validate()
    kernel = library.kernel()
    n = len(kernel)
    results = []
    for cutoff in protocol.thresholds:
        labels = partition(kernel, protocol.folds, protocol.seed, cutoff)
        outputs = {}
        panels = []
        for fold in range(protocol.folds):
            test = np.flatnonzero(labels == fold)
            train = np.flatnonzero(labels != fold)
            if np.max(kernel[np.ix_(train, test)]) >= cutoff:
                raise RuntimeError("Cross-fold similarity at or above the cutoff")
            trial_seed = np.random.SeedSequence([protocol.seed, fold])
            for name, size, selected, prediction, nearest in evaluate_fold(
                kernel, library.experimental, train, test, protocol, trial_seed
            ):
                if (name, size) not in outputs:
                    outputs[name, size] = np.full((2, n), np.nan)
                outputs[name, size][0, test] = prediction
                outputs[name, size][1, test] = nearest
                if retain_predictions and size == max(protocol.budgets):
                    panels.append(
                        {
                            "fold": fold,
                            "method": name,
                            "order": [library.ids[i] for i in selected],
                        }
                    )
        study = {
            "threshold": cutoff,
            "fold_sizes": np.bincount(labels).tolist(),
            "comparisons": [],
        }
        for (name, size), (pred, sim) in sorted(
            outputs.items(), key=lambda x: (x[0][1], x[0][0])
        ):
            if not np.isfinite([pred, sim]).all():
                raise RuntimeError("Missing out-of-fold output")
            err = pred - library.experimental
            ref = outputs["random", size][0] - library.experimental
            metrics = summarize(err, sim, ref, labels)
            row = {"method": name, "budget": size, **metrics}
            if retain_predictions:
                row["predictions"] = pred.tolist()
                row["nearest"] = sim.tolist()
            study["comparisons"].append(row)
        if retain_predictions:
            study.update(panels=panels, ids=library.ids, fold_by_record=labels.tolist())
        results.append(study)
    return {
        "protocol": asdict(protocol),
        "records": n,
        "results": results,
        "published_calculation_mae": float(
            np.abs(library.experimental - library.calculated).mean()
        ),
    }


def provenance():
    return {
        "revision": REVISION,
        "url": URL,
        "sha256": DIGEST,
        "python": platform.python_version(),
        "rdkit": rdkit.__version__,
        "numpy": np.__version__,
    }
