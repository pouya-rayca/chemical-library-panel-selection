# Experimental protocol

**Trace the coverage frontier under a chemical family cap**

For each panel size, compare the lazy solution with exact enumeration and a farthest-first baseline seeded at the first library member. Both heuristics obey the same group caps. Farthest-first minimizes similarity to the nearest selected member and does not directly optimize mean coverage.

## Reproduction

```sh
python -m paneldiversity.experiment > reproduced.json
python -m pytest -q tests/test_experiment.py tests/test_audit.py
```

Run these commands from the repository root. The study constructs its own cases in [experiment.py](../paneldiversity/experiment.py). Editing the CLI example changes a separate run. Keep both inputs when reporting a discrepancy.

## Recorded observation

Compares the coverage of greedy and farthest-first selection with exact enumeration across six panel sizes.

[Inspect the recorded values](../examples/experiment.json). The numbers describe one scripted experiment. Signal strength, sampling scheme and input distribution constrain any extrapolation.

## A falsification exercise

Set one family’s limit to zero and keep its weight positive. Its members still contribute demand, but none can enter the panel. Inspect which outside family represents them.

Keep the original file unchanged and write the altered data to `alternative.json`. Run the following comparison before inspecting any aggregate metric.

```sh
panel-diversity examples/input.json > baseline.json
panel-diversity alternative.json > alternative-report.json
diff -u baseline.json alternative-report.json
```

A nonzero diff exit status is expected when the output changes. Check which fields moved, whether the change propagated to the audit and whether it is consistent with the mechanism above.

## What to record in a replication

Include the exact Git revision, input, Python version, dependencies, random seed where applicable and both reports. Describe any excluded cases, changed denominators or unavailable metrics. Record a null result as carefully as a positive one.

Inspect the assignment vector and minimum similarity alongside the mean. Mandatory members consume capacity before the first greedy step. An upper cap alone does not ensure a family appears in the result. A required member can enforce representation for a specific family.
