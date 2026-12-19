"""Project an input library into a similarity matrix for the Go optimizer."""

import json
import sys

from paneldiversity.model import prepare

if __name__ == "__main__":
    data = json.load(sys.stdin)
    matrix, _ = prepare(data)
    json.dump(
        {
            "similarity": matrix.tolist(),
            "groups": data["groups"],
            "limits": data.get("limits", {}),
            "required": data.get("required", []),
            "size": data["size"],
        },
        sys.stdout,
        allow_nan=False,
    )
