"""Compare the compiled kernel's background activity with Brian2 and with flylite's published calibration.

With noise the two cannot give the same spikes (their random numbers differ), so this compares statistics: spontaneous
rates over 300 ms at the three noise levels flylite calibrated, and MN9 with sugar at 100 Hz and the noise used in E7.

  pixi run python scripts/check_noise.py brian 1     # one Brian2 seed; run seeds 1 to 27, up to 3 at once (about a minute each)
  pixi run python scripts/check_noise.py locking 1   # one Brian2 trial of a damaged network; run seeds 1 to 12
  pixi run python scripts/check_noise.py compare     # then this: writes results/noise_check.csv and results/checks_noise.md
"""
import json, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import fisher_exact, mannwhitneyu

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fbs import battery, damage, data, sim
from fbs.experiments import NOISE

RAW = ROOT / "results/raw/noise"
SIGMAS = (2.5, 3.0, 3.5)
SEEDS = tuple(range(1, 10))
MORE_SEEDS = tuple(range(10, 28))  # these skip the other noise levels
KERNEL_SEEDS = range(100, 190)
SUGAR_TRIALS = 90


def stats(c, ms):
    r = c / ms * 1000
    return dict(mean_hz=r.mean(), active=(c > 0).mean(), p90=np.percentile(r, 90), p99=np.percentile(r, 99), max=r.max())


def locking(seed):
    """One Brian2 trial of a damaged network in which the kernel's MN9 often locks into constant firing (E7, 5% of connections switched, draw 1), without a stimulus."""
    m = damage.apply(data.full_model(), [dict(kind="flip", fraction=0.05, draw=1)], battery.protected())
    RAW.mkdir(parents=True, exist_ok=True)
    conn = RAW / f"flip_{seed}.parquet"
    pd.DataFrame({"Presynaptic_Index": m.pre, "Postsynaptic_Index": m.post, "Excitatory x Connectivity": m.w}).to_parquet(conn)
    brian(seed, conn, [(NOISE, 1000, False)], "locking")
    conn.unlink()


def brian(seed, conn=data.SHIU / "connectivity_630_compact.parquet", runs=None, name="brian"):
    """flylite's equations (third_party/flylite/run_flylite.py, build_network) on the authors' network."""
    import brian2
    from brian2 import Hz, Network, mV, ms
    sys.path.insert(0, str(data.SHIU))
    import model as M
    brian2.prefs.codegen.target = "cython"
    brian2.seed(seed)
    comp = data.SHIU / "2023_03_23_completeness_630_final.csv"
    eqs = """dv/dt = (v_0 - v + g) / t_mbr + sigma * xi * t_mbr**-0.5 : volt (unless refractory)
             dg/dt = -g / tau : volt (unless refractory)
             rfc : second"""
    Group = M.NeuronGroup
    M.NeuronGroup = lambda **k: Group(**{**k, "method": "euler"})
    out = {}
    for sigma, t, sugar in runs or [(s, 300, False) for s in (SIGMAS if seed in SEEDS else (NOISE,))] + [(NOISE, 1000, True)]:
        p = dict(M.default_params, eqs=eqs, sigma=sigma * mV, r_poi=100 * Hz)
        neu, syn, mon = M.create_model(comp, conn, p)
        pois, neu = M.poi(neu, [int(i) for i in data.stimuli()["neu_sugar"]] if sugar else [], [], p)
        t0 = time.time()
        Network(neu, syn, mon, *pois).run(t * ms)
        c = np.bincount(np.asarray(mon.i), minlength=len(neu))
        out[f"{sigma}_{t}"] = dict(stats(c, t), mn9=float(c[data.stimuli()["id_mn9"][0]]), seconds=round(time.time() - t0, 1))
    RAW.mkdir(parents=True, exist_ok=True)
    (RAW / f"{name}_{seed}.json").write_text(json.dumps(out) + "\n")
    print(json.dumps(out, indent=1))


_full = None


def _kernel_run(job):
    neuron, seed = job
    return stats(sim.run(_full.but(neuron=neuron), [], seed, 1, 300)[0], 300)


def _sugar_runs(job):
    neuron, seed = job
    return sim.run(_full.but(neuron=neuron), [(data.stimuli()["neu_sugar"], 100)], seed, 10)


def _locking_runs(job):
    return sim.run(job[0], [], job[1], 10)


def compare():
    global _full
    _full = full = data.full_model()
    sim.kernel()
    pool, runs = ProcessPoolExecutor(3), {}
    B = [json.loads((RAW / f"brian_{s}.json").read_text()) for s in SEEDS + MORE_SEEDS]
    fly = {r["sigma_mV"]: r for r in map(json.loads, (ROOT / "third_party/flylite/results/noise_calib_log.txt").read_text(encoding="utf-8-sig").splitlines()) if r}
    rows = []
    for s in SIGMAS:
        m = damage.apply(full, [dict(kind="neuron", sigma=s)], [])
        K = list(pool.map(_kernel_run, [(m.neuron, seed) for seed in KERNEL_SEEDS]))
        X = [b[f"{s}_300"] for b in B if f"{s}_300" in b]
        runs[s, 300] = K, X
        for who, xs in (("kernel", K), ("Brian2", X)):
            rows += [dict(sigma_mV=s, ms=300, simulator=who, runs=len(xs), quantity=q, mean=np.mean([x[q] for x in xs]), sd=np.std([x[q] for x in xs], ddof=1))
                     for q in ("mean_hz", "active", "p90", "p99", "max")]
        if s in fly:
            rows += [dict(sigma_mV=s, ms=300, simulator="flylite", runs=1, quantity=q, mean=fly[s][k]) for q, k in
                     (("mean_hz", "mean_rate_Hz"), ("active", "frac_active"), ("p90", "p90"), ("p99", "p99"), ("max", "max"))]
    m = damage.apply(full, [dict(kind="neuron", sigma=NOISE)], [])
    c = np.concatenate(list(pool.map(_sugar_runs, [(m.neuron, seed) for seed in range(41, 41 + SUGAR_TRIALS // 10)])))
    runs[NOISE, 1000] = [dict(stats(x, 1000), mn9=x[data.stimuli()["id_mn9"][0]]) for x in c], [b[f"{NOISE}_1000"] for b in B if f"{NOISE}_1000" in b]
    for who, xs in zip(("kernel", "Brian2"), runs[NOISE, 1000]):
        rows += [dict(sigma_mV=NOISE, ms=1000, simulator=who, runs=len(xs), quantity=q, mean=np.mean([x[q] for x in xs]), sd=np.std([x[q] for x in xs], ddof=1))
                 for q in ("mn9", "mean_hz", "active", "p90", "p99", "max")]
    t = pd.DataFrame(rows).round(4)
    t.to_csv(ROOT / "results/noise_check.csv", index=False)
    w = t.pivot_table(index=["sigma_mV", "ms", "quantity"], columns="simulator", values=["mean", "sd"], sort=False)
    # A rank test, because the runs are not spread evenly: activity starts at a random moment, or not at all in 300 ms.
    lines, ok = [], True
    for (s, dur, q), r in w.iterrows():
        k, sd, b = r[("mean", "kernel")], r[("sd", "kernel")], r[("mean", "Brian2")]
        f = r.get(("mean", "flylite"), np.nan)
        if q in ("mean_hz", "active", "mn9"):
            K, X = ([x[q] for x in xs] for xs in runs[s, dur])
            p = mannwhitneyu(K, X).pvalue
            ok &= p > 0.01
            name = {"mean_hz": "Mean rate (Hz)", "active": "Share of neurons that fired", "mn9": "MN9 (Hz)"}[q]
            lines.append(f"| {s:g} mV, {dur} ms{', sugar 100 Hz' if dur == 1000 else ''} | {name} | {k:.3f} ± {sd:.3f} ({len(K)}) | {b:.3f} ± {np.std(X, ddof=1):.3f} ({len(X)}) | {'' if np.isnan(f) else format(f, '.3f')} | {p:.2f} |")
    # locking: MN9 above 60 Hz for the trial, in a damaged network
    m = damage.apply(full, [dict(kind="flip", fraction=0.05, draw=1), dict(kind="neuron", sigma=NOISE)], battery.protected())
    k = np.concatenate(list(pool.map(_locking_runs, [(m, seed) for seed in (61, 62, 63)])))[:, data.stimuli()["id_mn9"][0]]
    x = [json.loads(f.read_text())[f"{NOISE}_1000"]["mn9"] for f in sorted(RAW.glob("locking_*.json"))]
    p = fisher_exact([[sum(k > 60), sum(k <= 60)], [sum(i > 60 for i in x), sum(i <= 60 for i in x)]]).pvalue
    ok &= p > 0.01
    lock = [f"**Locking.** In some damaged networks MN9 fires strongly (above 60 Hz) without any stimulus. With 5% of the connections switched (draw 1), {NOISE:g} mV of noise "
            f"and no stimulus, it does so in {sum(k > 60)} of {len(k)} kernel trials and in {sum(i > 60 for i in x)} of {len(x)} Brian2 trials (p = {p:.2f}), "
            "so it belongs to the model and not to the kernel.", ""]
    md = ["## 8. Background activity: " + ("**pass**" if ok else "**FAIL**"), "",
          "With noise the kernel and Brian2 draw different random numbers, so this compares averages. Each column gives the mean, the spread "
          "between runs and (in brackets) the number of runs. `flylite` published one run per level "
          "([table](noise_check.csv)). The last column is the p value of a rank test between kernel and Brian2 runs; above 0.01 counts as a match. "
          "At 2.5 mV the whole network starts firing at a random moment, or not at all within 300 ms, so single runs differ a lot there.", "",
          "| Noise | Quantity | Kernel | Brian2 | `flylite` | p |", "|---|---|---|---|---|---|", *lines, "", *lock]
    (ROOT / "results/checks_noise.md").write_text("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    {"brian": brian, "locking": locking}[sys.argv[1]](int(sys.argv[2])) if len(sys.argv) > 2 else compare()
