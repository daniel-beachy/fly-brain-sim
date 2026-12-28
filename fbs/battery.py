"""The behavior battery (docs/PLAN.md): which stimuli are given, what is read out, and one variant's result files."""
import json, time
from pathlib import Path

import numpy as np
import pandas as pd

from . import damage, data, scores, sim

TRIALS = 30
WATER_HZ = 260
# name -> (list of (stimulated neurons, Hz), readout neuron, seed). Every variant gets the same seeds as the full model.
CONDITIONS = {
    "sugar_100": ([("neu_sugar", 100)], "id_mn9", 1001),
    "sugar_40": ([("neu_sugar", 40)], "id_mn9", 1002),
    "sugar_60": ([("neu_sugar", 60)], "id_mn9", 1003),
    "sugar_200": ([("neu_sugar", 200)], "id_mn9", 1004),
    "sugar_100_bitter_100": ([("neu_sugar", 100), ("neu_bitter", 100)], "id_mn9", 1005),
    "water": ([("neu_water", WATER_HZ)], "id_mn9", 1006),
    "jonCE_100": ([("neu_JON_CE", 100)], "id_aBN1", 1007),
    "jonF_100": ([("neu_JON_F", 100)], "id_aBN1", 1008),
}


# With background activity (E7): only what a score needs, plus "rest", because MN9 then fires a little without any stimulus.
NOISY_TRIALS = 10
REST_TRIALS = 30  # more at rest: a few trials there fire strongly, and the resting rate goes into every feeding score
NOISY = ["rest", "sugar_100", "sugar_100_bitter_100", "water", "jonCE_100", "jonF_100"]
CONDITIONS_ALL = {**CONDITIONS, "rest": ([], "id_mn9", 1009)}


def protected():
    """Neurons that damage must leave alone: everything the battery stimulates or reads out."""
    s = data.stimuli()
    names = {n for g, r, _ in CONDITIONS.values() for n in [x for x, _ in g] + [r]}
    return np.unique(np.concatenate([s[n] for n in names]))


def run(model, trials=TRIALS, conditions=CONDITIONS):
    """Readouts per trial (Hz), and spikes per neuron summed over trials for every condition."""
    s = data.stimuli()
    readouts, rates = {}, []
    for name in conditions:
        groups, readout, seed = CONDITIONS_ALL[name]
        n = max(trials, REST_TRIALS) if name == "rest" else trials
        c = sim.run(model, [(s[g], hz) for g, hz in groups], seed, n)
        readouts[name] = c[:, s[readout][0]].tolist()
        tot = c.sum(axis=0)
        nz = np.flatnonzero(tot)
        rates.append(pd.DataFrame({"condition": name, "neuron": nz.astype(np.int32), "spikes": tot[nz]}))
    return readouts, pd.concat(rates, ignore_index=True)


def run_variant(full, name, steps, out, raw, trials=TRIALS, about=None, conditions=CONDITIONS, noisy=False):
    """Run one variant and write raw/<name>.parquet and out/<name>.json. Skips a variant whose JSON exists."""
    out, raw = Path(out), Path(raw)
    f = out / f"{name}.json"
    if f.exists():
        return False
    t0 = time.time()
    m = damage.apply(full, steps, protected())
    readouts, rates = run(m, trials, conditions)
    raw.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    rates.to_parquet(raw / f"{name}.parquet", index=False)
    active = {c: int((g.spikes >= len(readouts[c])).sum()) for c, g in rates.groupby("condition", sort=False)}
    res = dict(variant=name, **(about or {}), steps=steps, trials=trials, water_hz=WATER_HZ, connections=len(m.w),
               active_1hz=active, whole_brain_match=scores.whole_brain_match(rates, trials, noisy), readout_hz=readouts,
               seconds=round(time.time() - t0, 1))
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(res) + "\n")
    tmp.replace(f)
    return True
