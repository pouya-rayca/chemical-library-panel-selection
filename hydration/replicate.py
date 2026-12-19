"""Measure sensitivity to partitioning, acquisition ties and random panels."""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from .source import read
from .study import Protocol, evaluate, provenance


def aggregate(reports):
    """Collapse all held-out predictions before taking differences by seed."""
    groups = defaultdict(list)
    by_protocol = set()
    seen = set()
    for report in reports:
        protocol = report["protocol"].copy()
        seed = protocol.pop("seed")
        if seed in seen:
            raise ValueError("Repeated study seed")
        seen.add(seed)
        by_protocol.add(json.dumps(protocol, sort_keys=True))
        for regime in report["results"]:
            for row in regime["comparisons"]:
                key = (regime["threshold"], row["budget"], row["method"])
                groups[key].append(row)
    if len(seen) < 2 or len(by_protocol) != 1:
        raise ValueError("Require repeated runs under one study protocol")
    summaries = []
    for (cutoff, size, name), rows in sorted(groups.items()):
        if len(rows) != len(seen):
            raise ValueError("Missing or repeated result cells")
        deltas = np.asarray([r["paired_mae_minus_random"] for r in rows])
        summaries.append(
            {
                "threshold": cutoff,
                "budget": size,
                "method": name,
                "mean_mae": float(np.mean([r["mae"] for r in rows])),
                "mean_similarity": float(
                    np.mean([r["mean_nearest_similarity"] for r in rows])
                ),
                "mean_delta": float(deltas.mean()),
                "delta_sd": float(deltas.std(ddof=1)),
                "delta_range": [float(deltas.min()), float(deltas.max())],
                "wins": int(np.sum(deltas < 0)),
            }
        )
    return summaries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--download", action="store_true")
    source.add_argument("--input", type=Path)
    args = parser.parse_args()
    library = read(args.input)
    seeds = list(range(614, 624))
    reports = [evaluate(library, Protocol(seed=s)) for s in seeds]
    print(
        json.dumps(
            {
                "seeds": seeds,
                "records": len(library.ids),
                "source": provenance(),
                "summary": aggregate(reports),
            },
            indent=2,
            allow_nan=False,
        )
    )


if __name__ == "__main__":
    main()
