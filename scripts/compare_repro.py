"""Compare our runs with the authors' published spike files and with numbers stated in the paper."""
import argparse, json
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "results/raw/repro"
REF = ROOT / "third_party/shiu2024/results/example"
S = json.loads((ROOT / "config/stimuli.json").read_text())
MN9, ABN1 = int(S["id_mn9"]), int(S["id_aBN1"])
N = 30


def wide(df):
    """neurons x trials matrix of spike counts (1 s trials, so counts are Hz)"""
    return df.pivot_table(index="flywire_id", columns="trial", values="spikes", fill_value=0).reindex(columns=range(N), fill_value=0)


def ours(name):
    return wide(pd.read_parquet(RAW / f"{name}.parquet"))


def theirs(f):
    d = pd.read_parquet(REF / f"{f}.parquet")
    return wide(d.groupby(["flywire_id", "trial"]).size().rename("spikes").reset_index())


def rate(w, i):
    v = w.loc[i].to_numpy() if i in w.index else np.zeros(N)
    return v.mean(), v.std(ddof=1) / np.sqrt(N)


def match(a, b, stim):
    """Agreement over neurons active in either run, leaving out the stimulated ones."""
    a, b = (x.mean(axis=1).drop(stim, errors="ignore") for x in (a, b))
    u = a.index.union(b.index)
    both = len(a.index.intersection(b.index))
    x, y = a.reindex(u, fill_value=0), b.reindex(u, fill_value=0)
    return dict(pearson=np.corrcoef(x, y)[0, 1], jaccard=both / len(u), mean_abs_diff_hz=(x - y).abs().mean(),
                # neurons that fire at least once per trial: the all-active set is inflated by 1-spike-in-30-trials neurons
                jaccard_1hz=len(a[a >= 1].index.intersection(b[b >= 1].index)) / len(a[a >= 1].index.union(b[b >= 1].index)))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default="results", help="folder for the tables; results/ itself holds the Mac's")
    out = ROOT / ap.parse_args().out
    out.mkdir(parents=True, exist_ok=True)
    sugar = [int(i) for i in S["neu_sugar"]]
    # sugarR.parquet was made with 200 Hz input, as the notebook text says, not the code's present 150 Hz default:
    # the stimulated neurons in it fire at about 197 Hz, and they follow their input one to one.
    pairs = {"sugar_200": "sugarR", "sugar_100": "sugarR_100Hz"}
    for i in ("720575940617937543", "720575940621754367", "720575940622695448"):
        pairs[f"sugar_100_silence_{i}"] = f"sugarR-{i}"
    rows = []
    for o, t in pairs.items():
        a, b = ours(o), theirs(t)
        (ra, ea), (rb, eb) = rate(a, MN9), rate(b, MN9)
        rows.append(dict(condition=o, mn9_ours=ra, mn9_authors=rb, diff=ra - rb, z=(ra - rb) / np.hypot(ea, eb),
                         active_ours=len(a), active_authors=len(b), spikes_ours=int(a.values.sum()),
                         spikes_authors=int(b.values.sum()), **match(a, b, sugar)))
    t1 = pd.DataFrame(rows).round(3)
    # noise floor: how well do two halves of the authors' own 30 trials agree with each other?
    b = theirs("sugarR_100Hz")
    h1, h2 = b.iloc[:, :15], b.iloc[:, 15:]
    half = match(h1[h1.sum(axis=1) > 0], h2[h2.sum(axis=1) > 0], sugar)

    curve = []
    for f in range(10, 201, 10):
        w = ours(f"sugar_{f}")
        m, e = rate(w, MN9)
        curve.append(dict(sugar_hz=f, n_active=len(w), mn9_hz=m, mn9_sem=e))
    t2 = pd.DataFrame(curve).round(3)

    bit, ce, jf, wa = ours("sugar_100_bitter_100"), ours("jonCE_100"), ours("jonF_100"), ours("water_140")
    extra = dict(mn9_sugar100=rate(ours("sugar_100"), MN9)[0], mn9_sugar100_bitter100=rate(bit, MN9)[0],
                 mn9_water140=rate(wa, MN9)[0], aBN1_jonCE100=rate(ce, ABN1)[0], aBN1_jonF100=rate(jf, ABN1)[0])
    metas = [json.loads(p.read_text()) for p in sorted(RAW.glob("*.json"))]
    cost = dict(conditions=len(metas), median_trial_s=float(np.median([x for m in metas for x in m["trial_s"][1:]])),
                median_build_s=float(np.median([m["build_s"] for m in metas])), max_peak_rss_gb=max(m["peak_rss_gb"] for m in metas))

    t1.to_csv(out / "repro_vs_authors.csv", index=False)
    t2.to_csv(out / "repro_dose_curve.csv", index=False)
    (out / "repro_summary.json").write_text(json.dumps(dict(authors_split_half=half, other_circuits=extra, cost_two_at_a_time=cost), indent=1) + "\n")
    print(t1.T.to_string()); print("authors split-half", half); print(t2.to_string()); print(extra); print(cost)


if __name__ == "__main__":
    main()
