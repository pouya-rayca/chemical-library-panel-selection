# Which molecules lose representation when a family gets priority?

[Project overview](README.md) · [Baseline report](examples/report.json) · [Method notes](docs/methods.md) · [Model tests](tests/test_model.py)

## A change in the objective

The [twelve compounds](examples/input.json) fall into four families of three. Index 0 is required. The panel has four places, with caps of one phenyl and two pyridyl members. Only the pyridyl weights vary in this analysis.

| Pyridyl weight | Greedy order by index | Worst similarity | Weighted coverage | Gap to exact optimum |
|---:|---|---:|---:|---:|
| 1 | 0, 6, 10, 4 | 0.3750 | 0.6069 | 0 |
| 2 | 0, 4, 6, 5 | 0.2727 | 0.6205 | 0 |
| 4 | 0, 4, 5, 6 | 0.2727 | 0.6760 | ≈ 0 |

At weight 2, the second pyridyl displaces thiophene 10. Raising the weight again changes the order but leaves the final panel intact. Its weighted coverage rises because the objective now emphasizes molecules the panel already represents well.

## Reproduce the comparison

After [installing the project](README.md#run-the-study), run this block from the repository root. It works on copies of the synthetic fixture and leaves the original files unchanged.

```sh
python - <<'PYTHON'
import json
from copy import deepcopy
from pathlib import Path
from paneldiversity.model import analyze
from paneldiversity.audit import audit

data = json.loads(Path("examples/input.json").read_text())
for weight in (1, 2, 4):
    d = deepcopy(data)
    d["weights"][3:6] = [weight] * 3
    result = analyze(d)
    check = audit(d, result)
    print(weight, result["selected"], min(result["similarity"]),
          result["weighted_coverage"], check["greedy_gap"])
PYTHON
```

## Separate search quality from objective choice

The [enumeration audit](examples/report.json) checks 83 feasible panels for the default weights. A zero greedy gap establishes optimality for that particular weighted mean. It provides no guarantee for a minimum similarity, and exact enumeration becomes impractical as the library grows.

When comparing panels from different weight settings, evaluate them again under a common weighting. Preserve the worst covered molecule and its nearest representative for inspection. A cap limits overrepresentation but cannot guarantee that any given family receives a place.

For a required similarity floor, use the [maximin search](docs/advanced-computation.md). Check its search status before calling a bound attainable or impossible.

## Trace the calculation

[Model](paneldiversity/model.py) · [Audit](paneldiversity/audit.py) · [Audit tests](tests/test_audit.py) · [Controlled experiment](paneldiversity/experiment.py)

## Related experiment

[FreeSolv hydration benchmark](hydration/README.md)

In a [ten-seed benchmark](hydration/replicates.json) with 642 FreeSolv molecules, selecting 128 labels by integrated variance reduced mean absolute error from 1.866 to 1.785 kcal/mol when close neighbors were held together. With only 16 labels the same rule beat random selection in six of ten runs.
