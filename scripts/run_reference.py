"""Run the battery on the undamaged model and write the reference that every score is measured against.

  pixi run python scripts/run_reference.py     # results/battery_full.json and results/battery_full_rates.parquet; under a minute

Also scans the water rate, which the plan leaves open (battery.WATER_HZ).
"""
import json, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fbs import battery, data, scores, sim


def main():
    full, s = data.full_model(), data.stimuli()
    scan = {}
    for hz in range(100, 301, 20):
        c = sim.run(full, [(s["neu_water"], hz)], 2000 + hz, battery.TRIALS)[:, s["id_mn9"][0]]
        scan[hz] = [round(c.mean(), 2), round(c.std(ddof=1) / np.sqrt(len(c)), 2)]
    readouts, rates = battery.run(full)
    n = battery.TRIALS
    mean = {k: [round(np.mean(v), 2), round(np.std(v, ddof=1) / np.sqrt(n), 2)] for k, v in readouts.items()}
    active = {c: int((g.spikes >= n).sum()) for c, g in rates.groupby("condition", sort=False)}
    res = dict(variant="full", steps=[], trials=n, water_hz=battery.WATER_HZ, water_scan_mean_sem=scan,
               readout_mean_sem=mean, active_1hz=active, readout_hz=readouts)
    rates.to_parquet(scores.FULL_RATES, index=False)
    scores.FULL.write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps({k: v for k, v in res.items() if k != "readout_hz"}, indent=1))


if __name__ == "__main__":
    main()
