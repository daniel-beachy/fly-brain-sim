import pandas as pd
import pytest

from fbs.experiments import DRAWS, EXPERIMENTS
from scripts.analyze_extra import verdict, wilson


def test_new_draws_repeat_the_old_damage():
    """E8 may differ from E1, E2 and E4 only in the draw, and never reuses one of their draws."""
    bare = lambda v: [{k: x for k, x in s.items() if k != "draw"} for s in v.steps]
    old = {(v.series, v.level): bare(v) for e in ("E1", "E2", "E4") for v in EXPERIMENTS[e]}
    seen = set()
    for v in EXPERIMENTS["E8"]:
        assert old[v.series, v.level] == bare(v) and v.steps[0]["draw"] == v.draw and v.draw not in DRAWS
        seen.add(v.name)
    assert len(seen) == len(EXPERIMENTS["E8"]) == 19 * 18


def states(ok=0, drifts=0, lost=0, nm=0):
    return pd.Series(["ok"] * ok + ["drifts"] * drifts + ["lost"] * lost + ["not measurable"] * nm)


@pytest.mark.parametrize("counts, expected", [
    (dict(ok=18, drifts=9), "works"), (dict(ok=17, drifts=10), "mixed"), (dict(ok=9, drifts=10, lost=8), "drifts"),
    (dict(ok=1, drifts=8, lost=18), "lost"), (dict(lost=9, nm=18), "not measurable"), (dict(ok=6, drifts=3), "works")])
def test_two_thirds_of_the_draws_decide(counts, expected):
    assert verdict(states(**counts)) == expected


def test_wilson_interval():
    lo, hi = wilson(5, 10)  # the textbook value: 0.237 to 0.763
    assert (round(lo, 3), round(hi, 3)) == (0.237, 0.763)
