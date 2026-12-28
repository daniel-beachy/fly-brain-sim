"""Compare the compiled kernel's background activity with Brian2 and with flylite's published calibration.

With noise the two cannot give the same spikes (their random numbers differ), so this compares statistics: spontaneous
rates over 300 ms at the three noise levels flylite calibrated, and MN9 with sugar at 100 Hz and the noise used in E7.

  pixi run python scripts/check_noise.py brian 1     # one Brian2 seed; run seeds 1 to 3, up to 3 at once (about a minute each)
  pixi run python scripts/check_noise.py compare     # then this: writes results/noise_check.csv and results/checks_noise.md
"""
import json, sys, time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fbs import battery, damage, data, sim
from fbs.experiments import NOISE

RAW = ROOT / "results/raw/noise"
SIGMAS = (2.5, 3.0, 3.5)
SEEDS = (1, 2, 3)
KERNEL_SEEDS = range(11, 31)


def stats(c, ms):
    r = c / ms * 1000
    return dict(mean_hz=r.mean(), active=(c > 0).mean(), p90=np.percentile(r, 90), p99=np.percentile(r, 99), max=r.max())


def brian(seed):
    """flylite's equations (third_party/flylite/run_flylite.py, build_network) on the authors' network."""
    import brian2
    from brian2 import Hz, Network, mV, ms
    sys.path.insert(0, str(data.SHIU))
    import model as M
    brian2.prefs.codegen.target = "cython"
    brian2.seed(seed)
    comp, conn = data.SHIU / "2023_03_23_completeness_630_final.csv", data.SHIU / "connectivity_630_compact.parquet"
    eqs = """dv/dt = (v_0 - v + g) / t_mbr + sigma * xi * t_mbr**-0.5 : volt (unless refractory)
             dg/dt = -g / tau : volt (unless refractory)
             rfc : second"""
    Group = M.NeuronGroup
    M.NeuronGroup = lambda **k: Group(**{**k, "method": "euler"})
    out = {}
    for sigma, t, sugar in [(s, 300, False) for s in SIGMAS] + [(NOISE, 1000, True)]:
        p = dict(M.default_params, eqs=eqs, sigma=sigma * mV, r_poi=100 * Hz)
        neu, syn, mon = M.create_model(comp, conn, p)
        pois, neu = M.poi(neu, [int(i) for i in data.stimuli()["neu_sugar"]] if sugar else [], [], p)
        t0 = time.time()
        Network(neu, syn, mon, *pois).run(t * ms)
        c = np.bincount(np.asarray(mon.i), minlength=len(neu))
        out[f"{sigma}_{t}"] = dict(stats(c, t), mn9=float(c[data.stimuli()["id_mn9"][0]]), seconds=round(time.time() - t0, 1))
    RAW.mkdir(parents=True, exist_ok=True)
    (RAW / f"brian_{seed}.json").write_text(json.dumps(out) + "\n")
    print(json.dumps(out, indent=1))


def compare():
    full = data.full_model()
    B = [json.loads((RAW / f"brian_{s}.json").read_text()) for s in SEEDS]
    fly = {r["sigma_mV"]: r for r in map(json.loads, (ROOT / "third_party/flylite/results/noise_calib_log.txt").read_text(encoding="utf-8-sig").splitlines()) if r}
    rows = []
    for s in SIGMAS:
        m = damage.apply(full, [dict(kind="neuron", sigma=s)], [])
        K = [stats(sim.run(m, [], seed, 1, 300)[0], 300) for seed in KERNEL_SEEDS]
        for who, xs in (("kernel", K), ("Brian2", [b[f"{s}_300"] for b in B])):
            rows += [dict(sigma_mV=s, ms=300, simulator=who, runs=len(xs), quantity=q, mean=np.mean([x[q] for x in xs]), sd=np.std([x[q] for x in xs], ddof=1))
                     for q in ("mean_hz", "active", "p90", "p99", "max")]
        if s in fly:
            rows += [dict(sigma_mV=s, ms=300, simulator="flylite", runs=1, quantity=q, mean=fly[s][k]) for q, k in
                     (("mean_hz", "mean_rate_Hz"), ("active", "frac_active"), ("p90", "p90"), ("p99", "p99"), ("max", "max"))]
    m = damage.apply(full, [dict(kind="neuron", sigma=NOISE)], [])
    c = sim.run(m, [(data.stimuli()["neu_sugar"], 100)], 41, 10)
    for who, xs in (("kernel", [dict(stats(x, 1000), mn9=x[data.stimuli()["id_mn9"][0]]) for x in c]), ("Brian2", [b[f"{NOISE}_1000"] for b in B])):
        rows += [dict(sigma_mV=NOISE, ms=1000, simulator=who, runs=len(xs), quantity=q, mean=np.mean([x[q] for x in xs]), sd=np.std([x[q] for x in xs], ddof=1))
                 for q in ("mn9", "mean_hz", "active", "p90", "p99", "max")]
    t = pd.DataFrame(rows).round(4)
    t.to_csv(ROOT / "results/noise_check.csv", index=False)
    w = t.pivot_table(index=["sigma_mV", "ms", "quantity"], columns="simulator", values=["mean", "sd"], sort=False)
    # the kernel's own runs say how far one run strays; a Brian2 mean of 3 runs should fall within 4 standard errors
    lines, ok = [], True
    for (s, dur, q), r in w.iterrows():
        k, sd, b = r[("mean", "kernel")], r[("sd", "kernel")], r[("mean", "Brian2")]
        f = r.get(("mean", "flylite"), np.nan)
        if q in ("mean_hz", "active", "mn9"):
            n = len(KERNEL_SEEDS) if dur == 300 else 10
            z = (b - k) / (sd * np.sqrt(1 / len(SEEDS) + 1 / n))
            ok &= abs(z) < 4
            name = {"mean_hz": "Mean rate (Hz)", "active": "Share of neurons that fired", "mn9": "MN9 (Hz)"}[q]
            lines.append(f"| {s:g} mV, {dur} ms{', sugar 100 Hz' if dur == 1000 else ''} | {name} | {k:.3f} ± {sd:.3f} | {b:.3f} | {'' if np.isnan(f) else format(f, '.3f')} | {z:+.1f} |")
    md = ["## 8. Background activity: " + ("**pass**" if ok else "**FAIL**"), "",
          "With noise the kernel and Brian2 draw different random numbers, so this compares averages. The kernel's column gives the mean and the spread "
          f"between runs ({len(KERNEL_SEEDS)} runs of 300 ms, 10 of 1 s), Brian2's the mean of {len(SEEDS)}. `flylite` published one run per level "
          "([table](noise_check.csv)). The last column is how many standard errors apart kernel and Brian2 are; under 4 counts as a match.", "",
          "| Noise | Quantity | Kernel | Brian2 | `flylite` | Apart |", "|---|---|---|---|---|---|", *lines, ""]
    (ROOT / "results/checks_noise.md").write_text("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    brian(int(sys.argv[2])) if sys.argv[1] == "brian" else compare()
