"""Scores of a variant against the full model, with 95% intervals (docs/PLAN.md, "The behavior battery")."""
import json
from functools import lru_cache

import numpy as np
import pandas as pd

from . import data

FULL = data.ROOT / "results/battery_full.json"
FULL_RATES = data.ROOT / "results/battery_full_rates.parquet"
NOISY = data.ROOT / "results/battery_noisy.json"  # the undamaged model with background activity: E7's reference
NOISY_RATES = data.ROOT / "results/battery_noisy_rates.parquet"
BEHAVIORS = ["sugar", "bitter", "water", "grooming"]
DRIFT, LOST = (0.8, 1.25), (0.2, 5.0)
MIN_SUGAR = 0.2  # below this share of the full MN9 rate there is no feeding left for bitter to block


@lru_cache
def full(noisy=False):
    return json.loads((NOISY if noisy else FULL).read_text())


def _values(r):
    """Raw behavior values from mean readouts, given as arrays (one entry per resample).

    "rest" is MN9 without any stimulus. It is taken off the feeding readouts; in a quiet brain it is 0 and not run.
    """
    rest = r.get("rest", 0)
    with np.errstate(divide="ignore", invalid="ignore"):
        return {"sugar": r["sugar_100"] - rest, "water": r["water"] - rest, "grooming": r["jonCE_100"] - r["jonF_100"],
                "bitter": 1 - (r["sugar_100_bitter_100"] - rest) / (r["sugar_100"] - rest)}


def _resample(readouts, rng, n):
    """The typical trial of every condition, first as measured and then for n resamples.

    That is the mean in a quiet brain, and the median with background activity (known by its "rest" condition): there MN9
    now and then locks into firing at about 100 Hz for a whole trial, and one such trial would decide the mean.
    """
    typical = np.median if "rest" in readouts else np.mean
    out = {}
    for c, x in readouts.items():
        x = np.asarray(x, float)
        out[c] = np.concatenate([[typical(x)], typical(x[rng.integers(0, len(x), (n, len(x)))], axis=1)])
    return out


def score(readouts, ref=None, n=4000, seed=0):
    """Behavior -> score, low, high. The interval resamples the trials of both the variant and the full model.

    Bitter blocking is None when MN9 answers sugar at less than 20% of the full rate.
    """
    rng = np.random.default_rng(seed)
    a, b = _values(_resample(readouts, rng, n)), _values(_resample(ref or full()["readout_hz"], rng, n))
    out = {}
    for k in BEHAVIORS:
        if k == "bitter" and a["sugar"][0] < MIN_SUGAR * b["sugar"][0]:
            out[k] = None
            continue
        s = a[k] / b[k]
        ok = s[np.isfinite(s)]
        lo, hi = np.percentile(ok, [2.5, 97.5])
        out[k] = dict(score=float(s[0]), low=float(lo), high=float(hi))
    return out


def state(s):
    """'ok', 'drifts', 'lost', 'unclear' or 'not measurable'.

    Drifting and losing count only if the whole interval is outside the band. If neither is shown but the interval still
    reaches into the lost range, the runs can't tell, and it is not called working.
    """
    if s is None:
        return "not measurable"
    if (s["score"] < LOST[0] and s["high"] < LOST[0]) or (s["score"] > LOST[1] and s["low"] > LOST[1]):
        return "lost"
    if (s["score"] < DRIFT[0] and s["high"] < DRIFT[0]) or (s["score"] > DRIFT[1] and s["low"] > DRIFT[1]):
        return "drifts"
    return "unclear" if s["low"] < LOST[0] or s["high"] > LOST[1] else "ok"


def agreed(draws):
    """How many draws must agree before a level counts: two thirds (2 of 3, 6 of 9); 1 when nothing is random."""
    return -(-2 * draws // 3)


def whole_brain_match(rates, trials, noisy=False):
    """Correlation with the full model at sugar 100 Hz over the neurons active there, without the stimulated ones."""
    f = NOISY_RATES if noisy else FULL_RATES
    if not f.exists():
        return None
    reference = pd.read_parquet(f)
    a, b = (d[d.condition == "sugar_100"].set_index("neuron").spikes for d in (rates, reference))
    b = b.drop(data.stimuli()["neu_sugar"], errors="ignore")
    x = a.reindex(b.index, fill_value=0).to_numpy(float) / trials
    if x.std() == 0:
        return 0.0
    return float(np.corrcoef(x, b)[0, 1])
