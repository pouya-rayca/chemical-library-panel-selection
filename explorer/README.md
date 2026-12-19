# Fingerprint panel explorer

What happens to the least represented molecule when a candidate panel is optimized for average coverage? This local Preact application answers that question from the same Tanimoto matrix used by the repository's Python and Go implementations.

## Start with the example

Use Node.js 20 or newer and Python 3. Run these commands from the explorer directory.

```sh
npm ci
npm test
npm start
```

Open [the local application](http://127.0.0.1:8787). Native ES modules and an import map load Preact and HTM directly from the locked packages. The included sample works without RDKit or Go. The server binds to loopback. Once dependencies are installed, there are no external data requests.

1. With the synthetic example loaded, set the threshold to 0.35. The minimax panel covers all 12 rows, with a worst similarity of 0.375 and weighted mean of 0.609.
2. Select **Load greedy panel**. Mean coverage rises to 0.621, but three structures now fall below threshold. The two objectives favor different panels.
3. Choose a match in the coverage table to inspect its pair in the heatmap. The dropdowns below the matrix also allow keyboard selection. The dark column markers identify representatives. The orange outline marks the inspected pair.
4. Sort replacements by change in the floor or weighted mean. Each proposed exchange respects the required indices and family limits. Applying one updates all scores. A negative change is possible when the current panel is locally optimal.
5. Export the analysis to preserve the selected indices, nearest neighbors, per-row scores and threshold. Incomplete panels are explicitly flagged. Keep the original matrix with the report.

## Bring a different library

From the repository root with Go 1.22 or later, generate one JSON bundle.

```sh
python -m pip install -e .
python explorer/bundle.py examples/input.json > /tmp/coverage.json
```

Choose **Import matrix** to load the result. This runs the Python weighted greedy procedure and the Go minimax solver during export. The browser independently recalculates both panels' coverage after import. It checks the solver's reported floor against the matrix and verifies the consistency of its bound fields. Establishing optimality still requires running the [bounded Go search](../docs/advanced-computation.md).

The raw output of [science/export.py](../science/export.py) also works. That projection omits SMILES, weights and optimizer outputs. The browser supplies index labels and unit weights, then fills the initial panel greedily in index order under the caps. A standalone solver report lacks pairwise similarities, so it cannot support arbitrary replacements.

## Scoring and limits

For each demand row, take the largest similarity to a selected index. Break exact ties by lowest index. These assignments can differ from a Python tie broken by selection order while giving identical similarities. The weighted mean divides by the sum of input weights. The floor is the minimum over all rows. Threshold counts use a strict less-than comparison. The threshold is a visual diagnostic and has no effect on selection constraints.

For each removable member, the replacement search caches coverage after its deletion. It scores all eligible additions against that cache. The candidate list describes one exchange at a time. A sequence of improving local exchanges has no guarantee of finding a global optimum.

Files must be under 2 MB and contain a symmetric matrix of one to 64 rows with unit diagonal, integer size and group labels. Input stays in the browser. The downloaded analysis contains the source filename and numerical diagnostics. Treat filenames and structure labels as sensitive when using private data.

## Browser checks

With the server running, use an existing local Chromium executable in a second terminal.

```sh
CHROMIUM=/path/to/chromium npm run browser
```

This checks panel changes, exclusion of a required member from edits, threshold updates, malformed and valid imports, report download, and viewport width on desktop and mobile. The Node tests separately compare the fixture against both optimizers and recompute each feasible one-swap change from scratch.
