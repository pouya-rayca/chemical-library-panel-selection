"""Generate a portable explorer dataset using the repository's two optimizers."""

import argparse
import json
import subprocess
from pathlib import Path

from paneldiversity.model import analyze, prepare

ROOT = Path(__file__).resolve().parents[1]


def build(data):
    matrix, _ = prepare(data)
    study = {
        "similarity": matrix.tolist(),
        "groups": data["groups"],
        "limits": data.get("limits", {}),
        "required": data.get("required", []),
        "size": data["size"],
    }
    result = subprocess.run(
        ["go", "run", "./science"],
        check=False,
        input=json.dumps(study, allow_nan=False),
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if result.returncode:
        raise SystemExit(result.stderr)
    return {
        **study,
        "solver": json.loads(result.stdout),
        "labels": data["smiles"],
        "weights": data.get("weights", [1] * len(data["smiles"])),
        "greedy": analyze(data)["selected"],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    print(
        json.dumps(build(json.loads(args.input.read_text())), indent=2, allow_nan=False)
    )
