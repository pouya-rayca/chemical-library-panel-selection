"""Trace the coverage frontier under a chemical family cap."""

import json
from collections import Counter

import numpy as np

from .audit import audit
from .model import analyze, prepare


def farthest(data):
    sim, w = prepare(data)
    groups = data["groups"]
    cap = data.get("limits", {})
    chosen = list(data.get("required", []))
    counts = Counter(groups[i] for i in chosen)
    nearest = sim[chosen].max(0) if chosen else np.zeros(len(groups))
    while len(chosen) < data["size"]:
        valid = [
            i
            for i, g in enumerate(groups)
            if i not in chosen and counts[g] < cap.get(g, len(groups))
        ]
        node = min(valid, key=lambda i: (nearest[i], i))
        chosen.append(node)
        counts[groups[node]] += 1
        nearest = np.maximum(nearest, sim[node])
    return {"panel": chosen, "coverage": float(nearest @ w)}


def experiment():
    rings = ["c1ccccc1", "C1CCCCC1", "c1ccncc1"]
    data = {
        "smiles": [p + r for r in rings for p in ["C", "N", "O", "F"]],
        "groups": [r for r in rings for _ in range(4)],
        "limits": dict.fromkeys(rings, 2),
    }
    rows = []
    for size in range(1, 7):
        d = data | {"size": size}
        result = analyze(d)
        rows.append(
            {
                "size": size,
                "greedy": result["weighted_coverage"],
                "exact": audit(d, result)["coverage"],
                "farthest": farthest(d)["coverage"],
            }
        )
    return rows


if __name__ == "__main__":
    print(json.dumps(experiment(), sort_keys=True, allow_nan=False, indent=2))
