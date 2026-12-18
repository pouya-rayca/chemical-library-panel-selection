"""Enumerate combinations after fixing the mandatory members. Skip the search explicitly when the unconstrained count exceeds 50,000. A reported gap of zero certifies optimality only for the supplied finite instance."""

from collections import Counter
from itertools import combinations
from math import comb

from .model import prepare


def audit(data, result):
    fixed = tuple(data.get("required", []))
    groups = data["groups"]
    rest = sorted(set(range(len(groups))) - set(fixed))
    k = data["size"] - len(fixed)
    total = comb(len(rest), k)
    if total > 50000:
        return {"status": "skipped", "combinations": total}
    sim, w = prepare(data)
    best = -1
    checked = 0
    for extra in combinations(rest, k):
        indices = list(fixed + extra)
        counts = Counter(groups[i] for i in indices)
        if any(counts[g] > n for g, n in data.get("limits", {}).items()):
            continue
        checked += 1
        score = float(sim[indices].max(0) @ w)
        if score > best:
            best, panel = score, indices
    return {
        "status": "optimal",
        "panel": panel,
        "coverage": best,
        "greedy_gap": best - result["weighted_coverage"],
        "feasible_panels": checked,
    }
