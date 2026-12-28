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
    assert s["score"] < 0.8 and s["high"] > 0.8 and s["low"] > 0.2 and scores.state(s) == "ok"


def test_interval_reaching_into_lost_is_unclear():
    assert scores.state(dict(score=0.9, low=0.1, high=1.3)) == "unclear"
    assert scores.state(dict(score=0.9, low=0.3, high=6)) == "unclear"
    assert scores.state(dict(score=0.5, low=0.1, high=0.7)) == "drifts"


def test_resting_rate_is_taken_off():
    noisy = {**FULL, "rest": [5] * 30}
    s = scores.score({**noisy, "sugar_100": [5] * 30, "water": [28.5] * 30}, noisy)
    assert s["sugar"]["score"] == 0 and s["bitter"] is None and np.isclose(s["water"]["score"], 23.5 / 47)


def test_one_locked_trial_does_not_decide_a_noisy_score():
    noisy = {**FULL, "rest": [2] * 30}
    assert scores.score({**noisy, "water": [52] * 29 + [500]}, noisy)["water"]["score"] == 1
