import pytest

from paneldiversity.model import analyze

d = dict(smiles=["CC", "CCC", "CCCO", "O"], groups=["a", "a", "b", "b"], size=2)


def test_all():
    r = analyze(d | dict(size=4))
    assert r["weighted_coverage"] == pytest.approx(1)
    assert sum(r["gains_after_required"]) == pytest.approx(1)


def test_fixed():
    r = analyze(d | dict(required=[0], limits={"a": 1}))
    assert r["selected"][0] == 0 and 1 not in r["selected"]


@pytest.mark.parametrize(
    "options",
    [
        dict(required=[0, 0]),
        dict(limits={"a": 0, "b": 1}),
        dict(weights=[1]),
        dict(size=0),
        dict(required=[-1]),
    ],
)
def test_infeasible(options):
    with pytest.raises(ValueError):
        analyze(d | options)
