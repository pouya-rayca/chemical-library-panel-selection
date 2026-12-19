# Panel Diversity

Select representative molecular panels with fingerprint coverage and constrained submodular optimization.

## Research question

How much of a chemical library can a small reference panel represent? Each library member contributes its importance weight times its highest Tanimoto similarity to a selected molecule. Greedy selection maximizes marginal gain under group caps. A priority queue reuses previous gains as upper bounds because the objective has diminishing returns.

## Run an experiment

Use Python 3.11 or 3.12. The example runs locally without API keys or a network connection after installation.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[test]'
panel-diversity examples/input.json
python -m pytest -q
```

[Input fixture](examples/input.json) · [Example output](examples/report.json) · [Implementation](paneldiversity/model.py)

## Data and interpretation

Use unique connected SMILES. Supply a group label per row, upper limits keyed by group and a panel size. Optional required indices are zero-based. Positive weights default to one. The objective is divided by total weight, so complete self-coverage scores one. Ties favor the earliest index.

## Scope

Coverage depends on radius-two, 2048-bit Morgan fingerprints. The quadratic similarity matrix is designed for modest libraries. Coverage alone measures neither experimental activity nor safety. The example uses synthetic data. Its results are a check on the implementation and carry no empirical performance claim.

## Validation study

Benchmark greedy coverage against an exact small-library oracle. Enumerate combinations after fixing the mandatory members. Skip the search explicitly when the unconstrained count exceeds 50,000. A reported gap of zero certifies optimality only for the supplied finite instance.

See the [analysis](paneldiversity/audit.py) and [regression cases](tests/test_audit.py). The command includes these results under `audit`.

## Reproduce the experiment

**Trace the coverage frontier under a chemical family cap**

For each panel size, compare the lazy solution with exact enumeration and a farthest-first baseline seeded at the first library member. Both heuristics obey the same group caps. Farthest-first minimizes similarity to the nearest selected member and does not directly optimize mean coverage.

```sh
python -m paneldiversity.experiment
```

[Experiment code](paneldiversity/experiment.py) · [Recorded results](examples/experiment.json) · [Checks](tests/test_experiment.py)
