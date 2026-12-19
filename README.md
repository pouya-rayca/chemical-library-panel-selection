# Selecting a representative molecular panel with family limits

[![Tracked source bytes by language, including tests](docs/source-bytes.svg)](#implementation-map)

A small panel can cover most of a library and still miss a rare family. The objective here rewards the closest selected analogue for every library member, with optional weights and a ceiling on each family.

Select representative molecular panels with fingerprint coverage and constrained submodular optimization. The package runs as a Python command or as a local experiment service. The included study uses synthetic examples.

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

## Additional analysis

**[Protecting the worst represented library member](docs/advanced-computation.md)**

The primary optimizer rewards high average similarity. A small or lightly weighted chemical family can receive little coverage even when that average looks attractive. The [Go solver](science/main.go) asks for the largest similarity floor that every library member can reach through at least one selected representative.

```sh
python science/export.py < examples/input.json | go run ./science
```

[Go implementation](science/main.go) · [Test cases](science/main_test.go) · [Example result](science/result.json)

## Implementation map

The chart counts bytes in tracked source and test files by extension. It excludes data, documentation, lockfiles and workflow configuration. Rebuild it from the repository root with `python scripts/source_bytes.py` after staging new files. GitHub Linguist uses its own classification rules.

| Language | Module | Responsibility |
| --- | --- | --- |
| Python | [Model](paneldiversity/model.py) · [FastAPI](paneldiversity/service.py) | Research computation and experiment API |
| Go | [Batch client](cmd/batch/batch.go) | Concurrent submissions with ordered receipts |
| Rust | [Independent calculation](native/check.rs) | Recompute selected measurements from tabular observations |
| Java | [Comparison utility](native/Compare.java) | Validate keys and numerical tolerances |
| SQL | [SQLite schema](paneldiversity/schema.sql) | Transactional storage and windowed comparisons |
| Shell | [Verification script](scripts/check.sh) | Build and run the cross-language checks |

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
