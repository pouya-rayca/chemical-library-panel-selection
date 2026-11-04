from paneldiversity.experiment import experiment, farthest


def test_frontier():
    rows = experiment()
    for r in rows:
        assert max(r["greedy"], r["farthest"]) <= r["exact"] + 1e-12
    assert all(a["exact"] <= b["exact"] for a, b in zip(rows, rows[1:]))


def test_forbidden_group():
    r = farthest(dict(smiles=["C", "O"], groups=["a", "b"], limits={"a": 0}, size=1))
    assert r["panel"] == [1]
