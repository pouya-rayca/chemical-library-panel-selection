# Selecting a representative molecular panel with family limits

A small panel can cover most of a library and still miss a rare family. The objective here rewards the closest selected analogue for every library member, with optional weights and a ceiling on each family.

[Replicate the comparison](RESEARCH.md) · [Run locally](#run-the-study) · [Methods](docs/methods.md) · [Verification](docs/verification.md) · [Service guide](docs/operations.md)

## Which molecules lose representation when a family gets priority?

The exact optimizer confirms the greedy panel’s weighted objective in the small fixture. Doubling pyridyl weights still drops the lowest similarity from **0.375 to 0.273** and removes the only selected thiophene. [See the sensitivity analysis →](RESEARCH.md)

## How much does panel choice change prediction error?

In a [ten-seed benchmark](hydration/replicates.json) with 642 FreeSolv molecules, selecting 128 labels by integrated variance reduced mean absolute error from 1.866 to 1.785 kcal/mol when close neighbors were held together. With only 16 labels the same rule beat random selection in six of ten runs.

[FreeSolv hydration benchmark](hydration/README.md) · [Study implementation](hydration/)

```mermaid
flowchart LR
    A["Fingerprint matrix"]
    B["Required members"]
    C["Marginal coverage heap"]
    D["Capacity checks"]
    E["Exact small-panel comparison"]
    A --> B --> C --> D --> E
```

## Interactive explorer

**[Explore coverage with Preact and HTM](explorer/README.md)**

Select molecular pairs in a fingerprint heatmap, compare average and worst-case coverage, and try a constrained replacement. The bundled synthetic example runs locally. Imported JSON stays in the browser.

```sh
cd explorer
npm ci
npm test
npm start
```

## Run the study

Use Python 3.11 or 3.12 from the repository root.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[test,service]'
panel-diversity examples/input.json
python -m paneldiversity.experiment
python -m pytest -q
```

The first command after installation reads [this input](examples/input.json) and writes a JSON report to standard output. The second runs the [controlled study](paneldiversity/experiment.py). Compare your output with the [reference report](examples/report.json) and [recorded experiment](examples/experiment.json). Minor floating-point differences can occur across numerical libraries.

## What to look for

Compares the coverage of greedy and farthest-first selection with exact enumeration across six panel sizes.

Inspect the assignment vector and minimum similarity alongside the mean. Mandatory members consume capacity before the first greedy step. An upper cap alone does not ensure a family appears in the result. A required member can enforce representation for a specific family.

## [Protecting the worst represented library member](docs/advanced-computation.md)

The primary optimizer rewards high average similarity. A small or lightly weighted chemical family can receive little coverage even when that average looks attractive. The [Go solver](science/main.go) asks for the largest similarity floor that every library member can reach through at least one selected representative.

```sh
python science/export.py < examples/input.json | go run ./science
```

[Go implementation](science/main.go) · [Test cases](science/main_test.go) · [Example result](science/result.json)

## Read the implementation

| Question | Start here |
| --- | --- |
| Which assumptions drive the result? | [Derivation, worked example and failure modes](docs/methods.md) |
| What does the estimator actually compute? | [Core implementation](paneldiversity/model.py) and [audit](paneldiversity/audit.py) |
| Which checks are independent? | [Verification protocol](docs/verification.md) and [Rust computation](native/check.rs) |
| How are runs stored and compared? | [Architecture and transaction model](docs/architecture.md) |
| How do I replay a batch? | [Operator guide](docs/operations.md) |
| How do I challenge the assumptions? | [Tests](tests) and [experiment design](docs/experiment.md) |

## Scope and provenance

Coverage depends on radius-two, 2048-bit Morgan fingerprints. The quadratic similarity matrix is designed for modest libraries. Coverage alone measures neither experimental activity nor safety. The example uses synthetic data. Its results are a check on the implementation and carry no empirical performance claim.

This research prototype includes AI-assisted code and documentation. The model, audit, experiment and Rust calculation are specific to this project. The local run service, Go client and Java comparison utility follow a shared implementation across the portfolio so each repository can run independently.
