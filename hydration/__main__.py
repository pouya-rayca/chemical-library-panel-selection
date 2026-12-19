"""Run the pinned FreeSolv benchmark with no external model weights."""

import argparse
import json
from pathlib import Path

from .source import read
from .study import Protocol, evaluate, provenance


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument(
        "--download", action="store_true", help="Fetch the versioned table into memory"
    )
    source.add_argument(
        "--input", type=Path, help="Local copy of the exact source table"
    )
    parser.add_argument("--seed", type=int, default=614)
    parser.add_argument(
        "--details",
        action="store_true",
        help="Include IDs, panel orders and predictions",
    )
    args = parser.parse_args()
    result = evaluate(
        read(args.input), Protocol(seed=args.seed), retain_predictions=args.details
    )
    print(json.dumps({"source": provenance(), **result}, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
