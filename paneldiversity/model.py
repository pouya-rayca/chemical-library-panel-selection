"""Lazy greedy optimization for a capacitated facility location objective."""

import heapq
from collections import Counter

import numpy as np
from rdkit import Chem, DataStructs
from rdkit.Chem import rdFingerprintGenerator


def prepare(data):
    generator = rdFingerprintGenerator.GetMorganGenerator(
        radius=2, fpSize=2048, includeChirality=True
    )
    seen = set()
    fps = []
    for text in data["smiles"]:
        m = Chem.MolFromSmiles(text)
        if not m or len(Chem.GetMolFrags(m)) != 1:
            raise ValueError("invalid molecule")
        key = Chem.MolToSmiles(m)
        if key in seen:
            raise ValueError("duplicate structure")
        seen.add(key)
        fps.append(generator.GetFingerprint(m))
    n = len(fps)
    groups = data["groups"]
    cap = data.get("limits", {})
    k = data["size"]
    fixed = data.get("required", [])
    w = np.asarray(data.get("weights", np.ones(n)), float)
    if (
        len(groups) != n
        or w.shape != (n,)
        or not np.isfinite(w).all()
        or np.any(w <= 0)
    ):
        raise ValueError("invalid weights or groups")
    if (
        type(k) != int
        or not 1 <= k <= n
        or len(fixed) > k
        or len(set(fixed)) != len(fixed)
        or any(type(i) != int or not 0 <= i < n for i in fixed)
    ):
        raise ValueError("invalid panel constraints")
    if any(g not in groups or type(c) != int or c < 0 for g, c in cap.items()):
        raise ValueError("invalid cap")
    counts = Counter(groups[i] for i in fixed)
    if (
        any(counts[g] > c for g, c in cap.items())
        or sum(min(c, cap.get(g, n)) for g, c in Counter(groups).items()) < k
    ):
        raise ValueError("infeasible panel")
    sim = np.asarray([DataStructs.BulkTanimotoSimilarity(f, fps) for f in fps])
    return sim, w / w.sum()


def analyze(data):
    sim, w = prepare(data)
    selected = list(data.get("required", []))
    k = data["size"]
    groups = data["groups"]
    cap = data.get("limits", {})
    count = Counter(groups[i] for i in selected)
    best = sim[selected].max(0) if selected else np.zeros(len(w))

    def gain(i):
        return float(np.maximum(sim[i] - best, 0) @ w)

    queue = [(-gain(i), i, len(selected)) for i in range(len(w)) if i not in selected]
    heapq.heapify(queue)
    gains = []
    while len(selected) < k:
        neg, i, stamp = heapq.heappop(queue)
        g = groups[i]
        if count[g] >= cap.get(g, k):
            continue
        if stamp != len(selected):
            heapq.heappush(queue, (-gain(i), i, len(selected)))
            continue
        selected.append(i)
        count[g] += 1
        gains.append(-neg)
        best = np.maximum(best, sim[i])
    assigned = np.array(selected)[sim[selected].argmax(axis=0)]
    return {
        "selected": selected,
        "weighted_coverage": float(best @ w),
        "gains_after_required": gains,
        "representative": assigned.tolist(),
        "similarity": best.tolist(),
    }
