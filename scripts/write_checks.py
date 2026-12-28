"""Write results/checks.md, the sanity checks of docs/PLAN.md, from the result files. No number in it is typed by hand.

  pixi run python scripts/write_checks.py
"""
import json, sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fbs import scores

FLY = ROOT / "third_party/flylite/results"
CHECKS = ROOT / "results/checks"


def variant(name):
    f = CHECKS / f"{name}.json"
    return json.loads(f.read_text()) if f.exists() else None


def first(readouts, n):
    return {k: v[:n] for k, v in readouts.items()}


def sugar(names, n):
    """Mean score over draws on the first n trials, against the full model's first n."""
    return np.mean([scores.score(first(variant(v)["readout_hz"], n), first(scores.full()["readout_hz"], n))["sugar"]["score"] for v in names])


def verdict(ok):
    return "**pass**" if ok else "**FAIL**"


def main():
    L = ["# Sanity checks", "", "Written by `scripts/write_checks.py` from the result files. The checks are defined in [docs/PLAN.md](../docs/PLAN.md).", ""]

    k = pd.read_csv(ROOT / "results/cloud/kernel_vs_brian.csv")
    bad = int(k.trials_that_differ.sum())
    L += ["## 1. Same code, same answer: " + verdict(bad == 0), "",
          f"The experiments run on a compiled kernel (`fbs/kernel.cpp`), not on Brian2. Over the {len(k)} reproduction conditions, "
          f"{int(k.trials.sum())} trials and {int(k.spikes_brian.sum()):,} spikes, {bad} trials differ from the authors' code in the spike count of any neuron "
          f"([table](cloud/kernel_vs_brian.csv)). Median time per trial: {k.kernel_s_per_trial.median():.2f} s against {k.brian_s_per_trial.median():.1f} s. "
          "`tests/test_kernel.py` repeats this on a short run and on a damaged network.", "",
          "## 2. Level 0 is the full model: tested", "",
          "`tests/test_damage.py` checks for every kind of damage that level 0 leaves every connection and every number as it was.", ""]

    f = ROOT / "results/cloud/repro_vs_authors.csv"
    c, m = pd.read_csv(f), pd.read_csv(ROOT / "results/repro_vs_authors.csv")
    ok = (c.z.abs() <= 2).all() and (c.pearson >= 0.999).all()
    L += ["## 3. Cloud matches Mac and authors: " + verdict(ok), "",
          f"Over the {len(c)} conditions with published spike files, the largest MN9 difference from the authors is {c.z.abs().max():.1f} standard errors and the lowest "
          f"correlation over neurons is {c.pearson.min():.3f}. MN9 differs from the Mac run by at most {(c.mn9_ours - m.mn9_ours).abs().max():.2f} Hz. "
          "Details: [cloud_repro.md](cloud_repro.md).", ""]

    a, b = (np.mean(variant(f"weight_scale_{x}")["readout_hz"]["sugar_100"]) for x in (0.8, 1.2))
    w8, w12 = (float(pd.read_csv(FLY / f"phaseF_{x}_summary.csv").query("k == 0").sugar100__readout_full.iloc[0]) for x in ("w08", "w12"))
    full = np.mean(scores.full()["readout_hz"]["sugar_100"])
    ok4 = abs(a - w8) / full <= 0.1 and abs(b - w12) / full <= 0.1
    L += ["## 4. Weight per synapse, down and up 20%: " + verdict(ok4), "",
          "MN9 at sugar 100 Hz, against `flylite`'s figures. Within 0.1 of the full rate counts as a match.", "",
          "| Weight | Ours, 30 trials (Hz) | `flylite`, 3 trials (Hz) |", "|---|---|---|",
          f"| x 0.8 | {a:.1f} | {w8:.1f} |", f"| x 1 | {full:.1f} | {float(pd.read_csv(FLY / 'phaseA_summary.csv').query('noise == 0').sugar100__readout_full.iloc[0]):.1f} |",
          f"| x 1.2 | {b:.1f} | {w12:.1f} |", ""]

    sh = [variant(f"shuffle_1_d{d}") for d in (1, 2, 3)]
    sc = [scores.score(v["readout_hz"]) for v in sh]
    show = lambda s: "not measurable" if s is None else f"{s['score']:.2f}"
    ok5 = all(scores.state(s[b]) in ("lost", "not measurable") for s in sc for b in scores.BEHAVIORS)
    L += ["## 5. Positive control, shuffled connections: " + verdict(ok5), "",
          "Every neuron keeps its number of connections, but who is connected to whom is random. Every behavior should be lost.", "",
          "| Behavior | Draw 1 | Draw 2 | Draw 3 |", "|---|---|---|---|"]
    L += [f"| {b} | " + " | ".join(show(s[b]) for s in sc) + " |" for b in scores.BEHAVIORS] + [""]

    A = pd.read_csv(FLY / "phaseA_summary.csv").query("noise == 0")
    B = pd.read_csv(FLY / "phaseB_summary.csv").query("noise == 0 and task == 'groom' and method == 'mag' and k == 2").iloc[0]
    mag = lambda k: float(A.query(f"method == 'mag' and k == {k}").sugar100__readout_ratio.iloc[0])
    rows = [(f"More than {k} synapses", [f"keep_strong_{k + 1}"], mag(k)) for k in (1, 2, 3, 5, 10, 20)]
    rows += [("Random 50% (mean of 3 draws)", [f"keep_random_0.5_d{d}" for d in (1, 2, 3)], float(A.query("method == 'rand' and k == 1").sugar100__readout_ratio.mean()))]
    T = [(label, variant(v[0])["connections"] / 14687178, sugar(v, 3), sugar(v, 30), f) for label, v, f in rows]
    g = variant("keep_strong_3")["readout_hz"]
    gs = lambda n: scores.score(first(g, n), first(scores.full()["readout_hz"], n))["grooming"]["score"]
    T += [("Grooming, more than 2 synapses", variant("keep_strong_3")["connections"] / 14687178, gs(3), gs(30), float(B.specificity / B.specificity_full))]
    miss = [t for t in T if abs(t[3] - t[4]) > 0.1]
    L += ["## 6. Against `flylite`: " + ("**all within 0.1**" if not miss else f"**{len(T) - len(miss)} of {len(T)} within 0.1**"), "",
          "Sugar feeding score (full model = 1) after removing weak or random connections, quiet brain. `flylite`'s k keeps connections with *more than* k synapses. "
          "It ran 3 trials, so its own scores carry an error of several hundredths.", "",
          "| Connections kept | Share | Ours, 3 trials | Ours, 30 trials | `flylite` | Difference (30 trials) |", "|---|---|---|---|---|---|"]
    L += [f"| {l} | {s:.1%} | {x:.2f} | {y:.2f} | {f:.2f} | {y - f:+.2f}{'' if abs(y - f) <= 0.1 else ' (over 0.1)'} |" for l, s, x, y, f in T]
    L += ["", "## 7. Spread", "", "Every score in `results/E*/curves.csv` has a 95% interval from resampling trials, and random damage lists its 3 draws separately.", ""]
    extra = ROOT / "results/checks_noise.md"  # written with E7
    if extra.exists():
        L += [extra.read_text().rstrip(), ""]
    (ROOT / "results/checks.md").write_text("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
