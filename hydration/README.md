# When does a representative panel predict hydration free energies?

A panel can cover many chemical neighborhoods and still give poor predictions. To test that distinction, we choose compounds without labels, then reveal only their experimental hydration free energies and fit the same regression model to every panel.

**At 128 labels per fold, integrated variance reduction beat random selection in ten of ten runs under both split rules.** At 16 labels it won six of ten. Selecting the compound with the highest individual uncertainty often did worse than random selection.

## Reproduce the comparison

Run from the repository root with Python 3.11 or later. Each command that uses `--download` fetches the same [FreeSolv table from MobleyLab](https://github.com/MobleyLab/FreeSolv/blob/134cd763f95d54d818fc0618095aa01cbe470fc3/database.txt). The reader checks the file's SHA-256 digest before parsing. Substitute `--input database.txt` for offline use.

```bash
python -m pip install '.[test]'
export OPENBLAS_NUM_THREADS=1
python -m pytest -q hydration/tests
python -m hydration --download --seed 614 > run.json
python -m hydration --download --details > predictions.json
python -m hydration.replicate --download > repeated.json
```

[Single run](results.json) · [Ten-seed summary](replicates.json) · [Source checks](source.py) · [Design algorithms](design.py) · [Scoring](study.py)

## How information enters the experiment

```mermaid
flowchart LR
    A[642 structures] --> B[Similarity graph]
    B --> C[Five component folds]
    C --> D[Training kernel]
    D --> E[Four selection paths]
    E --> F[Panel IDs]
    G[Experimental values] -->|Selected labels| H[Kernel ridge fit]
    F --> H
    C --> I[Held out structures]
    H --> J[Predictions]
    I --> J
    G -->|Held out labels| K[Paired errors]
    J --> K
```

1. Build 2,048-bit Morgan fingerprints with radius two and chirality using the [panel library](../paneldiversity/model.py). Join pairs whose Tanimoto similarity is at least the cutoff. Assign connected components intact, largest first, to the smallest fold. A cutoff of 1 keeps fingerprint aliases together. At 0.55 the split also blocks chains of close neighbors.
2. Within each fold, expose only the training kernel to selection. Randomize index order once for all four strategies, so ties use a common permutation. The first 16, 32, 64 and 128 entries form nested panels. Each fold selects a fresh panel.
3. Center the acquired labels by their own mean. Solve kernel ridge regression with a fixed diagonal penalty of 0.1 by Cholesky factorization. The published computed free energies have a separate descriptive error in the single-run output and never enter training.
4. Predict each held-out record once, pool its absolute error with those of the other records and compare methods with the random panel from the same run. Repeating seeds 614 through 623 varies the partitions, tie order and random reference together.

### Why entropy and integrated variance give different answers

Coverage maximizes the sum of each training molecule's best similarity to the panel. Entropy picks the most uncertain remaining compound according to the current covariance matrix C. A compound can have high uncertainty yet share very little structure with the rest of the library.

Integrated variance instead scores each candidate j by the reduction in the trace of C after one noisy observation.

$$
g_j = \frac{\sum_i C_{ij}^2}{C_{jj}+0.1}
\qquad
C \leftarrow C - \frac{C_{:j}C_{j:}}{C_{jj}+0.1}
$$

The covariance starts at the training kernel. The update costs quadratic time per selection and avoids a new matrix inverse for each candidate. The penalty is a modeling choice. Its value has no interpretation as a measured experimental noise level here.

## Held-out mean absolute error

All cells are means over ten runs, in kcal/mol. Lower values are better. The last column gives the number of runs in which integrated variance reduced MAE relative to random selection.

| Cutoff | Labels | Random | Coverage | Entropy | Integrated | Wins |
|---:|---:|---:|---:|---:|---:|---:|
| 1.00 | 16 | 2.634 | 2.717 | 2.684 | 2.606 | 6 |
| 1.00 | 32 | 2.392 | 2.341 | 2.567 | 2.350 | 8 |
| 1.00 | 64 | 2.126 | 2.069 | 2.267 | 2.001 | 10 |
| 1.00 | 128 | 1.800 | 1.690 | 1.864 | 1.659 | 10 |
| 0.55 | 16 | 2.678 | 2.782 | 2.812 | 2.629 | 6 |
| 0.55 | 32 | 2.412 | 2.373 | 2.555 | 2.370 | 9 |
| 0.55 | 64 | 2.161 | 2.173 | 2.299 | 2.103 | 9 |
| 0.55 | 128 | 1.866 | 1.812 | 1.911 | 1.785 | 10 |

At 128 labels, the paired mean reduction shrank from 0.141 to 0.081 kcal/mol with the more restrictive split. The sample standard deviations across seeds were 0.038 and 0.041 respectively. These numbers measure sensitivity to the study design. The same 642 compounds appear in every run, so treating the runs as independent experimental cohorts would understate uncertainty.

### Inspect a failure

Use the detailed output to select a fold and join its `ids` against `fold_by_record`. For one budget, compare the entropy and random `predictions` at each held-out index. Check `nearest` before attributing a large residual to poor representation. An entire connected component can be remote from all four panels. The comparison is retrospective, conditional on one fingerprint and endpoint, and provides no validation for binding affinity or clinical outcomes.
