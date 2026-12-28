"""Run the battery on the undamaged model and write the reference that every score is measured against.

  pixi run python scripts/run_reference.py     # results/battery_full.json, battery_noisy.json and spikes per neuron (.parquet); about 5 minutes

Also scans the water rate, which the plan leaves open (battery.WATER_HZ).
"""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fbs import battery, damage, data, scores, sim
from fbs.experiments import NOISE


def main():
    full, s = data.full_model(), data.stimuli()
    scan = {}
    for hz in range(100, 301, 20):
        c = sim.run(full, [(s["neu_water"], hz)], 2000 + hz, battery.TRIALS)[:, s["id_mn9"][0]]
        scan[hz] = [round(c.mean(), 2), round(c.std(ddof=1) / np.sqrt(len(c)), 2)]
    write(full, battery.CONDITIONS, scores.FULL, scores.FULL_RATES, water_scan_mean_sem=scan)
    noisy = damage.apply(full, [dict(kind="neuron", sigma=NOISE)], [])
    write(noisy, battery.NOISY, scores.NOISY, scores.NOISY_RATES, noise_mV=NOISE)


def write(model, conditions, out, out_rates, **more):
    n = battery.TRIALS
    sim.kernel()
    with ProcessPoolExecutor(3) as ex:
        parts = list(ex.map(battery.run, [model] * len(conditions), [n] * len(conditions), [[c] for c in conditions]))
    readouts = {c: r[c] for (r, _), c in zip(parts, conditions)}
    rates = pd.concat([x for _, x in parts], ignore_index=True)
    mean = {k: [round(np.mean(v), 2), round(np.std(v, ddof=1) / np.sqrt(n), 2)] for k, v in readouts.items()}
    active = {c: int((g.spikes >= n).sum()) for c, g in rates.groupby("condition", sort=False)}
    res = dict(variant="full", steps=[], trials=n, water_hz=battery.WATER_HZ, **more, readout_mean_sem=mean, readout_median={k: float(np.median(v)) for k, v in readouts.items()},
               trials_above_60hz={k: sum(x > 60 for x in v) for k, v in readouts.items()}, active_1hz=active, readout_hz=readouts)
    rates.to_parquet(out_rates, index=False)
    out.write_text(json.dumps(res, indent=1) + "\n")
    print(out.name, json.dumps(mean))


if __name__ == "__main__":
    main()
