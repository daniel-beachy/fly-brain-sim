import pandas as pd

from scripts.analyze import breaks


def curve(states, draws=(1, 2, 3)):
    """states: one string per level, one letter per draw: o ok, d drifts, l lost, n not measurable"""
    full = dict(o="ok", d="drifts", l="lost", n="not measurable")
    return pd.DataFrame([dict(series="x", behavior="sugar", level=i + 1, draw=d, state=full[c], score=dict(o=1, d=0.5, l=0, n=None)[c])
                         for i, s in enumerate(states) for d, c in zip(draws, s)])


def test_two_of_three_draws_are_needed():
    b = breaks(curve(["ooo", "doo", "ddo", "ldo", "llo"])).iloc[0]
    assert (b.drifts_at, b.lost_at) == (3, 5)


def test_single_run_and_never_breaking():
    b = breaks(curve(["o", "o"], draws=(0,))).iloc[0]
    assert pd.isna(b.drifts_at) and pd.isna(b.lost_at) and b.tested_up_to == 2
    assert breaks(curve(["o", "l"], draws=(0,))).iloc[0].drifts_at == 2


def test_recovery_is_reported():
    b = breaks(curve(["ddd", "ooo", "nnn"])).iloc[0]
    assert (b.drifts_at, b.ok_again_at, b.not_measurable_at) == (1, 2, 3)


def test_disagreeing_draws_are_mixed():
    b = breaks(curve(["ooo", "odn", "ddd"])).iloc[0]
    assert (b.mixed_at, b.drifts_at) == (2, 3)
    assert pd.isna(breaks(curve(["ooo", "ood"])).iloc[0].mixed_at)


def test_levels_with_more_draws_need_more_of_them():
    more = lambda s: curve(["o" * 0, s], draws=range(1, len(s) + 1))
    c = pd.concat([curve(["ooo"]), more("dddddo"), curve(["", "", "ddo"])])
    assert breaks(c).iloc[0].drifts_at == 2
    c = pd.concat([curve(["ooo"]), more("dddooo"), curve(["", "", "ddo"])])
    assert (breaks(c).iloc[0].mixed_at, breaks(c).iloc[0].drifts_at) == (2, 3)
