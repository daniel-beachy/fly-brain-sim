"""Sanity check 1: run the conditions of config/repro_runs.txt on the compiled kernel and compare them with the
Brian2 output in results/raw/repro, spike count by spike count (every neuron, every trial). About a minute.

  pixi run python scripts/compare_kernel.py     # writes results/cloud/kernel_vs_brian.csv
"""
import json, sys, time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fbs import data, sim


def main():
    full, s, at = data.full_model(), data.stimuli(), pd.Index(data.ids())
    sim.kernel()
    rows = []
    for f in sorted((ROOT / "results/raw/repro").glob("*.json")):
        a = json.loads(f.read_text())
        off = at.get_indexer([int(i) for i in a["silence"].split(",") if i])
        m = full.but(w=np.where(np.isin(full.pre, off), 0.0, full.w))
        groups = [(s[a["exc"]], a["rate"])] + ([(s[a["exc2"]], a["rate2"])] if a["exc2"] else [])
        t = time.time()
        ours = sim.run(m, groups, a["seed"], a["trials"], a["t_ms"])
        t = time.time() - t
        d = pd.read_parquet(f.with_suffix(".parquet"))
        brian = np.zeros_like(ours)
        brian[d.trial, at.get_indexer(d.flywire_id)] = d.spikes
        rows.append(dict(condition=a["name"], trials=a["trials"], spikes_brian=int(brian.sum()), spikes_kernel=int(ours.sum()),
                         trials_that_differ=int((ours != brian).any(axis=1).sum()),
                         brian_s_per_trial=round(float(np.median(a["trial_s"][1:])), 2), kernel_s_per_trial=round(t / a["trials"], 3)))
    r = pd.DataFrame(rows)
    out = ROOT / "results/cloud"
    out.mkdir(exist_ok=True)
    r.to_csv(out / "kernel_vs_brian.csv", index=False)
    print(r.to_string(index=False))
    sys.exit(int(r.trials_that_differ.sum() > 0))


if __name__ == "__main__":
    main()
