// Inputs are trusted only after dimensional and constraint checks.
const ensure = (ok, message) => {
  if (!ok) throw new Error(message);
};
const indices = (n) => Array.from({ length: n }, (_, i) => i);

export function loadStudy(raw) {
  const { similarity: matrix, groups, size, required = [], limits = {} } = raw;
  ensure(
    Array.isArray(matrix) && matrix.length > 0 && matrix.length <= 64,
    "The similarity matrix needs 1 to 64 rows.",
  );
  const n = matrix.length;
  const ids = indices(n);
  const weights = raw.weights ?? ids.map(() => 1);
  const labels = raw.labels ?? ids.map((i) => "Compound " + i);
  ensure(
    [groups, weights, labels].every(
      (list) => Array.isArray(list) && list.length === n,
    ),
    "Labels, weights and groups must align with matrix rows.",
  );
  ensure(
    groups.every((g) => typeof g === "string" && g.length > 0) &&
      labels.every((g) => typeof g === "string" && g.length > 0),
    "Invalid row labels.",
  );
  ensure(
    weights.every((x) => Number.isFinite(x) && x > 0) &&
      Number.isFinite(weights.reduce((a, b) => a + b)),
    "Invalid weights.",
  );
  ensure(
    Number.isInteger(size) && size >= 1 && size <= n,
    "Invalid panel size.",
  );
  ensure(
    limits && typeof limits === "object" && !Array.isArray(limits),
    "Invalid limits.",
  );
  const caps = new Map(Object.entries(limits));
  for (const [g, k] of caps) {
    ensure(
      groups.includes(g) && Number.isInteger(k) && k >= 0,
      "Invalid family cap.",
    );
  }
  for (const i of ids) {
    const row = matrix[i];
    ensure(
      Array.isArray(row) && row.length === n && row[i] === 1,
      "A square matrix with self-similarity 1 is required.",
    );
    for (const j of ids) {
      ensure(
        Number.isFinite(row[j]) &&
          row[j] >= 0 &&
          row[j] <= 1 &&
          (j >= i || row[j] === matrix[j][i]),
        "Invalid similarity or asymmetric matrix.",
      );
    }
  }
  ensure(Array.isArray(required), "Required indices must be an array.");
  const d = { matrix, ids, groups, weights, caps, required, size, labels };
  ensure(
    allowed(d, required),
    "Required members violate size, index or family constraints.",
  );
  const seed = [...required];
  for (const i of ids) {
    if (seed.length === size) break;
    if (allowed(d, [...seed, i])) seed.push(i);
  }
  ensure(seed.length === size, "Family caps prevent completing this panel.");
  d.initial = seed;
  if (raw.greedy) {
    ensure(
      allowed(d, raw.greedy) && raw.greedy.length === size,
      "Invalid greedy comparison.",
    );
    d.greedy = raw.greedy;
  }
  if (raw.solver) {
    const s = raw.solver;
    ensure(
      allowed(d, s.selected) && s.selected.length === size,
      "Invalid solver selection.",
    );
    const floor = score(d, s.selected).floor;
    ensure(
      Number.isFinite(s.guaranteed_floor) &&
        Math.abs(floor - s.guaranteed_floor) < 1e-10,
      "Solver floor disagrees with imported matrix.",
    );
    ensure(
      Number.isFinite(s.upper_bound) &&
        s.upper_bound >= floor &&
        s.upper_bound <= 1 &&
        s.certified_optimal === (s.upper_bound === floor),
      "Inconsistent search bounds.",
    );
    d.solver = s;
    d.initial = s.selected;
  }
  return d;
}

export function allowed(d, panel) {
  if (
    !Array.isArray(panel) ||
    panel.length > d.size ||
    new Set(panel).size !== panel.length ||
    !d.required.every((i) => panel.includes(i))
  )
    return false;
  const counts = new Map();
  for (const i of panel) {
    if (!d.ids.includes(i)) return false;
    const g = d.groups[i];
    counts.set(g, (counts.get(g) ?? 0) + 1);
    if (counts.get(g) > (d.caps.get(g) ?? Infinity)) return false;
  }
  return true;
}

export function score(d, selected) {
  const sorted = [...selected].sort((a, b) => a - b);
  const closest = d.matrix.map((row) => {
    let best = null;
    for (const i of sorted) if (best === null || row[i] > row[best]) best = i;
    return best;
  });
  const values = closest.map((j, i) => (j === null ? 0 : d.matrix[i][j]));
  const total = d.weights.reduce((a, b) => a + b);
  const mean = values.reduce(
    (sum, v, i) => sum + v * (d.weights[i] / total),
    0,
  );
  return { values, closest, mean, floor: Math.min(...values) };
}

// Cache the best assignment after deleting each incumbent. Inserting a
// replacement then costs O(n), rather than recomputing the full panel.
export function alternatives(d, panel, objective) {
  const before = score(d, panel);
  const results = [];
  if (panel.length !== d.size) return results;
  const other = objective === "mean" ? "floor" : "mean";
  const total = d.weights.reduce((a, b) => a + b);
  for (const remove of panel) {
    if (d.required.includes(remove)) continue;
    const kept = panel.filter((j) => j !== remove);
    const base = score(d, kept).values;
    for (const add of d.ids) {
      if (panel.includes(add)) continue;
      const next = [...kept, add];
      if (!allowed(d, next)) continue;
      let floor = 1,
        mean = 0;
      for (const i of d.ids) {
        const val = Math.max(base[i], d.matrix[i][add]);
        floor = Math.min(floor, val);
        mean += val * (d.weights[i] / total);
      }
      results.push({
        remove,
        add,
        next,
        floor: floor - before.floor,
        mean: mean - before.mean,
      });
    }
  }
  return results.sort(
    (a, b) =>
      b[objective] - a[objective] ||
      b[other] - a[other] ||
      a.remove - b.remove ||
      a.add - b.add,
  );
}
