import pytest

from paneldiversity.audit import audit
from paneldiversity.model import analyze


@pytest.mark.parametrize("k", [1, 2, 3])
def test_certificate(k):
    d = {
        "smiles": ["CO", "CCO", "CC", "C"],
        "groups": list("aabb"),
        "size": k,
        "limits": {"a": 1},
        "required": [1],
    }
    r = audit(d, analyze(d))
    assert r["greedy_gap"] >= -1e-12
    assert r["feasible_panels"] == [1, 2, 1][k - 1]


def test_budget():
    assert audit({"groups": ["g"] * 20, "size": 10}, {})["status"] == "skipped"
