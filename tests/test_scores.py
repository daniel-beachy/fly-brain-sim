import numpy as np

from fbs import scores

FULL = {"sugar_100": [66, 65, 67] * 10, "sugar_100_bitter_100": [5, 4, 6] * 10, "water": [50, 52, 54] * 10,
        "jonCE_100": [25, 26, 24] * 10, "jonF_100": [0, 1, 0] * 10}


def test_full_scores_one():
    for k, s in scores.score(FULL, FULL).items():
        assert s["score"] == 1 and s["low"] < 1 < s["high"], k
        assert scores.state(s) == "ok"


def test_lost_and_not_measurable():
    s = scores.score({**FULL, "sugar_100": [0] * 30}, FULL)
    assert s["sugar"]["score"] == 0 and scores.state(s["sugar"]) == "lost"
    assert s["bitter"] is None and scores.state(s["bitter"]) == "not measurable"


def test_hand_worked_values():
    s = scores.score({**FULL, "sugar_100": [33] * 30, "sugar_100_bitter_100": [33] * 30, "jonF_100": [12.5] * 30}, FULL)
    assert s["sugar"]["score"] == 0.5 and scores.state(s["sugar"]) == "drifts"
    assert s["bitter"]["score"] == 0 and scores.state(s["bitter"]) == "lost"
    assert np.isclose(s["grooming"]["score"], 12.5 / (25 - 1 / 3))


def test_wide_interval_does_not_count():
    s = scores.score({**FULL, "water": [0, 80] * 15}, FULL)["water"]
    assert s["score"] < 0.8 and s["high"] > 0.8 and scores.state(s) == "ok"
