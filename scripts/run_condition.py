"""Run one stimulus condition on the authors' unmodified model (third_party/shiu2024/model.py).

The network is built once and every trial restarts from the same stored state, instead of being rebuilt
for each trial as the authors' run_exp does. Only the random Poisson input differs between trials.

  python scripts/run_condition.py --name sugar100 --exc neu_sugar --rate 100 --trials 30 --seed 1
"""
import argparse, json, platform, resource, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHIU = ROOT / "third_party/shiu2024"
sys.path.insert(0, str(SHIU))

import numpy as np
import pandas as pd
import brian2
from brian2 import Hz, Network, ms
import model as M


def peak_gb():
    r = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return r / (1e9 if sys.platform == "darwin" else 1e6)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--exc", default="neu_sugar")
    ap.add_argument("--rate", type=float, required=True)
    ap.add_argument("--exc2", default="")
    ap.add_argument("--rate2", type=float, default=0)
    ap.add_argument("--silence", default="", help="comma list of FlyWire IDs")
    ap.add_argument("--trials", type=int, default=30)
    ap.add_argument("--t-ms", type=float, default=1000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--target", default="cython", choices=["cython", "numpy"])
    ap.add_argument("--out", default="results/raw")
    a = ap.parse_args()

    out = ROOT / a.out
    out.mkdir(parents=True, exist_ok=True)
    if (out / f"{a.name}.json").exists():
        print("skip", a.name)
        return
    brian2.prefs.codegen.target = a.target
    brian2.seed(a.seed)
    stim = json.loads((ROOT / "config/stimuli.json").read_text())
    comp = SHIU / "2023_03_23_completeness_630_final.csv"
    conn = SHIU / "connectivity_630_compact.parquet"  # same values as the authors' file, smaller
    ids = pd.read_csv(comp, index_col=0).index.to_numpy()
    idx = {int(f): i for i, f in enumerate(ids)}
    params = dict(M.default_params, r_poi=a.rate * Hz, r_poi2=a.rate2 * Hz)

    t0 = time.time()
    neu, syn, mon = M.create_model(comp, conn, params)
    pois, neu = M.poi(neu, [idx[int(i)] for i in stim[a.exc]],
                      [idx[int(i)] for i in stim[a.exc2]] if a.exc2 else [], params)
    syn = M.silence([idx[int(i)] for i in a.silence.split(",") if i], syn)
    net = Network(neu, syn, mon, *pois)
    net.store()
    t_build = time.time() - t0

    rows, t_trials = [], []
    for t in range(a.trials):
        t1 = time.time()
        net.restore()
        net.run(a.t_ms * ms)
        c = np.bincount(np.asarray(mon.i), minlength=len(ids))
        nz = np.flatnonzero(c)
        rows.append(pd.DataFrame({"trial": t, "flywire_id": ids[nz], "spikes": c[nz]}))
        t_trials.append(round(time.time() - t1, 2))
    pd.concat(rows).to_parquet(out / f"{a.name}.parquet", index=False)
    meta = dict(vars(a), build_s=round(t_build, 1), trial_s=t_trials, peak_rss_gb=round(peak_gb(), 2),
                brian2=brian2.__version__, numpy=np.__version__, machine=platform.platform())
    (out / f"{a.name}.json").write_text(json.dumps(meta, indent=1) + "\n")
    print(json.dumps(meta))


if __name__ == "__main__":
    main()
