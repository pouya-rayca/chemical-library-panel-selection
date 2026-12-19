# Choosing a molecular panel with a fixed budget

You have four places for twelve compounds. One compound is already promised a place. A family of pyridyl analogues has twice the priority of the others. Should the last place go to a second pyridyl or to the only thiophene on the panel?

The answer depends on what the panel is supposed to achieve. In the example below, choosing the second pyridyl maximizes weighted average coverage. Choosing a different pyridyl and a thiophene protects the least represented compounds. A third question arises when the goal is to **predict an experimental property** after measuring the selected compounds. The repository tests that decision separately against public hydration free energies.

[Build a panel](#run-the-study) · [Explore replacements](#interactive-explorer) · [Inspect family weights](RESEARCH.md) · [Certify a similarity floor](docs/advanced-computation.md) · [Reproduce the FreeSolv benchmark](hydration/README.md)

## Compare the two panels first

The [small library](examples/input.json) contains four families with three structures each. In zero-based order, indices 0–2 are phenyl, 3–5 pyridyl, 6–8 cyclohexyl and 9–11 thiophene. Index 0 is mandatory. The panel may contain at most one phenyl and two pyridyl compounds.

| Criterion | Chosen indices | Weighted mean | Lowest similarity | Rows below 0.35 |
|---|---|---:|---:|---:|
| [Highest weighted coverage](examples/report.json) | 0, 4, 6, 5 | 0.621 | 0.273 | 3 |
| [Highest attainable floor](science/result.json) | 0, 3, 6, 9 | 0.609 | 0.375 | 0 |

The threshold of 0.35 is a diagnostic chosen for this illustration. There is no universal chemical meaning attached to it. The two solvers optimize different functions of the same fingerprint similarities.

```mermaid
flowchart TD
    L["Twelve demand rows"] --> A["Nearest selected representative"]
    A --> B["Twelve best similarities"]
    B --> C["Weight by priority"]
    B --> D["Find the smallest value"]
    C --> E["Average coverage"]
    D --> F["Coverage floor"]
    E --> G["Inspect displaced families"]
    F --> G
```

An upper cap makes some selections illegal. It does not reserve space for a family. A project that must include a particular reference can mark its index as required. A project that needs a lower quota for every family would need different constraints.

## Run the study

Use Python 3.11 or 3.12 from the repository root. The command line writes JSON to standard output. Save the original order of structures with every report because all selected indices and assignments refer to that order.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[test,service]'
panel-diversity examples/input.json > panel.json
python -m paneldiversity.experiment > sizes.json
python -m pytest -q
```

The first analysis returns the selected order, incremental gains, final assignments and an exhaustive audit when the input is small enough. The [size experiment](paneldiversity/experiment.py) builds a different twelve-member library with three families of four. It compares greedy, farthest-first and exact selection for panel sizes one through six. See the [recorded sweep](examples/experiment.json) and [protocol](docs/experiment.md) before comparing numbers across files.

### How to specify your own library

- Supply one connected structure per `smiles` entry. The [input preparation code](paneldiversity/model.py) rejects duplicate canonical structures. Keep the original compound identifiers in a separate index.
- Give every entry one family label in `groups`. The labels come from the caller. The optimizer does not decide which structures constitute a series.
- Set `size` to the requested final count. Each distinct entry in `required` consumes one place and counts toward its family limit.
- Pass strictly positive `weights` when some demand rows matter more. The scorer normalizes by their sum. Multiplying all weights by the same positive constant leaves the objective unchanged.

## Follow the last selection

RDKit constructs 2,048-bit Morgan fingerprints with radius two and chirality. Let $K_{ij}$ be the Tanimoto similarity between compounds $i$ and $j$. For a panel S, let $b_i$ be the greatest similarity of row i to a selected member. Adding candidate j improves row i only when $K_{ij}$ exceeds its current best.

$$
\Delta(j\mid S)=\frac{\sum_i w_i\max(0,K_{ij}-b_i)}{\sum_i w_i}.
$$

In the default fixture, twelve compounds contribute 15 total units of demand because each of three pyridyl compounds contributes two. The mandatory member begins at index 0. After placing it, the algorithm adds indices 4, 6 and 5. Their gains are about 0.17369, 0.11059 and 0.08601. Subtracting these from the final 0.62052 shows that index 0 alone contributes about 0.25023.

```mermaid
flowchart TD
    A["Fixed member 0"] --> B["Add 4 · gain 0.174"]
    B --> C["Add 6 · gain 0.111"]
    C --> D["Add 5 · gain 0.086"]
    D --> E["Row 9 to 0"]
    D --> F["Row 10 to 4"]
    D --> G["Row 11 to 5"]
```

Verify the arithmetic from the saved report. The following code also identifies every compound below the diagnostic threshold, including its assigned representative.

```sh
python - <<'PY'
import json
from pathlib import Path

data = json.loads(Path("examples/input.json").read_text())
result = json.loads(Path("panel.json").read_text())
weights = data["weights"]
similarity = result["similarity"]
mean = sum(w * s for w, s in zip(weights, similarity)) / sum(weights)
print("weighted mean", mean)
print("required contribution", mean - sum(result["gains_after_required"]))
for i, score in enumerate(similarity):
    if score < 0.35:
        print(i, data["groups"][i], result["representative"][i], score)
PY
```

### Which molecules lose representation when a family gets priority?

[Repeat selection at three weight settings](RESEARCH.md). With all priorities equal, the selected order is 0, 6, 10, 4. Doubling pyridyl priority removes thiophene 10. Raising the priority again rearranges the order while preserving the same final set. Its reported weighted score rises even though no representative changes. When comparing panels selected under different priorities, rescore them using a common set of weights.

### How much work can the search avoid?

Each row’s best similarity only increases as the panel grows. Consequently an old marginal gain is an upper bound on the current gain. The [greedy implementation](paneldiversity/model.py) stores gains in a heap and refreshes a stale value when it reaches the top. It discards candidates whose family has filled its quota.

The [enumeration audit](paneldiversity/audit.py) starts from eleven remaining candidates and three open slots. There are 165 unconstrained triples. Only 83 respect all family caps. The default greedy result matches the best weighted mean among them. This is a finite-instance certificate. The audit skips enumeration when the initial combination count exceeds 50,000, even when caps would later reject many of those combinations.

## Protecting the worst represented library member

With Go 1.22 or later installed, export the matrix and run the [bounded search](science/main.go). Priorities are omitted because every member receives the same minimum-similarity requirement.

```sh
python science/export.py < examples/input.json > panel-matrix.json
go run ./science -nodes 2000000 < panel-matrix.json
go test ./science
```

At a proposed floor, every candidate covers a known set of demand rows. The solver tries to cover the library within the remaining places and family limits. A row with few eligible neighbors makes a useful early branching point. Only matrix entries need to be considered as possible optimal floors.

In the recorded example, 14 search nodes suffice to certify 0.375. A larger search may finish with a gap between `guaranteed_floor` and `upper_bound`. Report both values when `certified_optimal` is false. The [algorithm notes](docs/advanced-computation.md) and [enumeration comparisons](science/main_test.go) cover early termination and feasibility checks. A 64-bit neighborhood mask limits this reference solver to 64 structures.

## Interactive explorer

Use Node.js 20 or newer to load the bundled example in the [Preact explorer](explorer/README.md). Run these commands in a subshell so the working directory remains at the repository root.

```sh
(
  cd explorer
  npm ci
  npm test
  npm start
)
```

Open the local application at `http://127.0.0.1:8787`. Set the threshold to 0.35 and compare the two saved panels. Inspect one of the orange-outlined pairs, then sort valid replacements by the change in minimum similarity. Export the resulting assignments before leaving the page. Stop the local server with Ctrl+C.

Equal similarities can yield different representative indices. The browser resolves ties by smallest index while the Python selection uses panel order. Compare the scores first. The browser accepts files under 2 MB and retains imported data locally.

## How much does panel choice change prediction error?

![At a 0.55 similarity cutoff, integrated variance reaches 1.785 kcal/mol MAE with 128 labels. Random selection reaches 1.866.](figures/hydration-error.svg)

The [FreeSolv experiment](hydration/README.md) uses a [separate benchmark module](hydration/). It evaluates a separate design problem on 642 compounds from a [pinned public table](https://github.com/MobleyLab/FreeSolv/blob/134cd763f95d54d818fc0618095aa01cbe470fc3/database.txt). Within each training fold it chooses a panel before observing its responses. It then fits the same kernel ridge model to every acquired panel. The endpoint is experimental hydration free energy in kcal/mol.

```mermaid
flowchart TD
    B["Connected groups of structures"]
    B --> C["Training compounds"]
    B --> D["Held out compounds"]
    C --> E["Choose panel without labels"]
    E --> F["Reveal selected responses"]
    F --> H["Fit and predict held-out values"]
    D --> H
    H --> I["Pair errors with random selection"]
```

```sh
export OPENBLAS_NUM_THREADS=1
python -m hydration --download --details > predictions.json
python -m hydration.replicate --download > repeated.json
python -m pytest -q hydration/tests
```

The [reader](hydration/source.py) verifies the source digest. Replace `--download` with `--input database.txt` for a local copy. With a similarity cutoff of 0.55 and 128 labels per fold, the [ten-seed results](hydration/replicates.json) give mean absolute errors of 1.866 for random selection, 1.812 for coverage, 1.911 for entropy and **1.785 for integrated variance reduction**.

At 16 labels the integrated rule beats random selection in six of ten runs. The seeds reuse the same compounds. Variation across runs measures sensitivity to partitioning, ties and random panels. The endpoint and fixed representation limit generalization to other tasks.

### Why the acquisition rules separate

The [design code](hydration/design.py) lets the entropy rule select the most uncertain remaining compound according to the current covariance matrix. The integrated rule looks at the entire covariance column. For a candidate with variance 1 and regularizer 0.1, a column containing just its own nonzero entry reduces total variance by about 0.909. If the candidate also has covariance 0.5 with each of two neighbors, the reduction is instead (1 + 0.25 + 0.25) / 1.1, or about 1.364. Both candidates have the same individual variance.

This example explains why selecting an isolated structure can be attractive under one criterion and less useful under the other. The full [evaluation code](hydration/study.py) keeps the held-out compounds outside the acquisition calculation. Only after selecting a panel does it evaluate distances to those compounds and predict their measured values. The reported difference concerns this particular model, fingerprint and endpoint.

## What to look for

A feasibility error usually calls for checking required members against family caps and total remaining capacity. For memory pressure, account for the full quadratic similarity matrix. For unexpected assignments, inspect ties and confirm that preprocessing preserved the index mapping.

## Read the implementation

The [methods](docs/methods.md), [Python tests](tests) and [verification guide](docs/verification.md) describe the checks. The [Rust calculation](native/check.rs) recomputes coverage from final similarities and weights. The [service guide](docs/operations.md) and [architecture](docs/architecture.md) describe local run storage.

## Scope and provenance

The small design cases are synthetic. FreeSolv contributes public measurements to the retrospective prediction study. Neither analysis establishes biological activity or clinical performance. Code and documentation were developed with AI assistance, with shared infrastructure for the local service, Go batch client and Java comparison utilities.
