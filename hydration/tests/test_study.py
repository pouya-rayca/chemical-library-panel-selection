"""Small independent checks. No external dataset is needed for these tests."""

from dataclasses import replace

import numpy as np
import pytest

from hydration.design import covariance_path, coverage_path, designs, estimate
from hydration.replicate import aggregate
from hydration.source import parse, partition, read
from hydration.study import Protocol, evaluate, evaluate_fold


def _library():
    rows = [
        f"m{i};{s};unknown;{i};0.1;{i + 1};0.2"
        for i, s in enumerate(
            ["CCO", "CC", "c1ccccc1", "O", "CCN", "CCl", "NC=O", "CCCC"]
        )
    ]
    return parse("\n".join(rows).encode())


def test_held_out_label_intervention():
    d = _library()
    matrix = d.kernel()
    train, test = np.arange(5), np.arange(5, 8)

    def run(y):
        return list(evaluate_fold(matrix, y, train, test, Protocol(budgets=(2, 4)), 43))

    corrupted = d.experimental.copy()
    corrupted[test] = np.nan
    for a, b in zip(run(d.experimental), run(corrupted), strict=True):
        assert a[:2] == b[:2]
        for x, y in zip(a[2:], b[2:], strict=True):
            np.testing.assert_array_equal(x, y)


def test_unused_label_intervention():
    d = _library()
    matrix = d.kernel()
    training = np.arange(6)

    def select(y):
        return list(
            evaluate_fold(
                matrix, y, training, np.array([6, 7]), Protocol(budgets=(2,)), 14
            )
        )

    for j, row in enumerate(select(d.experimental)):
        changed = d.experimental.copy()
        changed[np.setdiff1d(training, row[2])] = 1e8
        np.testing.assert_allclose(select(changed)[j][3], row[3])


def test_transitive_splits():
    chain = np.eye(5)
    for i in [0, 1]:
        chain[i, i + 1] = chain[i + 1, i] = 0.5
    fold = partition(chain, 3, 2026, 0.5)
    assert len(set(fold[:3])) == 1 and len(set(fold)) == 3
    with pytest.raises(ValueError):
        partition(chain, 4, 0, 0.5)


def test_variance_reduction_refit():
    # Integral variance gain is recomputed by direct dense conditioning.
    rng = np.random.default_rng(42)
    a = rng.normal(size=(8, 6))
    k = a @ a.T
    ridge = 0.05
    selected = []

    def risk(idx):
        g = k[np.ix_(idx, idx)] + ridge * np.eye(len(idx))
        return np.trace(k - k[:, idx] @ np.linalg.solve(g, k[idx, :]))

    for pick in covariance_path(k, 6, ridge, criterion="integrated"):
        candidates = set(range(8)) - set(selected)
        assert risk(selected + [pick]) == pytest.approx(
            min(risk(selected + [j]) for j in candidates)
        )
        selected.append(pick)


def test_coverage_path_matches_objective():
    k = _library().kernel()
    selected = []
    for pick in coverage_path(k, 4):

        def objective(indices):
            return k[indices, :].max(axis=0).sum()

        assert objective(selected + [pick]) == pytest.approx(
            max(objective(selected + [j]) for j in range(len(k)))
        )
        selected.append(pick)


@pytest.mark.parametrize("ridge", [0.01, 0.5, 4])
def test_constant_response(ridge):
    assert np.allclose(
        estimate(np.eye(3), np.ones((2, 3)), np.full(3, 3.8), ridge), 3.8
    )


def test_nested_panel_paths():
    k = _library().kernel()
    a, b = designs(k, 3, 0.1, 2026), designs(k, 6, 0.1, 2026)
    for name in a:
        assert len(set(b[name])) == 6
        np.testing.assert_array_equal(a[name], b[name][:3])


def test_repeated_design_summaries():
    d = _library()
    protocol = Protocol(folds=2, budgets=(2,), thresholds=(1.0,))
    reports = [evaluate(d, replace(protocol, seed=s)) for s in (3, 7)]
    rows = aggregate(reports)
    assert len(rows) == 4
    assert next(row for row in rows if row["method"] == "random")["delta_sd"] == 0
    with pytest.raises(ValueError):
        aggregate([reports[0]] * 2)


@pytest.mark.parametrize(
    "raw",
    [b"", b"x;C", b"x;C.C;label;3;.1;4;.3", b"a;CO;s;1;.1;2;.1\nb;OC;s;1;.1;2;.1"],
)
def test_corrupt_rows(raw):
    with pytest.raises(ValueError):
        parse(raw)


def test_checksum(tmp_path):
    p = tmp_path / "study"
    p.write_bytes(b"not the reference study")
    with pytest.raises(ValueError, match="pinned"):
        read(p)
