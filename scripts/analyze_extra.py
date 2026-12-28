"""The three extras of docs/PLAN.md, C12. Run scripts/analyze.py first.

  pixi run python scripts/analyze_extra.py                    # everything, from files in the repo
  pixi run python scripts/analyze_extra.py --collect CLASSES  # after a new E8 run: gather its raw spikes first

1. More draws: results/E8/more_draws.csv (the first 9 draws, the 18 new ones, and all 27, level by level) and
   break_points.csv (where each behavior breaks with 9 and with 27 draws); facts.json, a few figures the text quotes.
2. The sugar curve: results/sugar_curve/curve.csv (MN9 at 40, 60, 100 and 200 Hz under each kind of damage).
3. Neuron types: results/neuron_types/ (what the dead-neuron runs do to the neurons that survive, by class and type).

CLASSES is a folder with fafb_classification.csv.gz and fafb_cell_types.csv.gz from doi 10.5281/zenodo.23427197 (CC BY 4.0;
FlyWire's published neuron classes). Only the classes of the neurons used here are kept in the repo.
"""
import argparse, hashlib, json, sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from analyze import curves
from fbs import battery, damage, data, scores
from fbs.experiments import DRAWS, EXPERIMENTS

OUT = ROOT / "results"
FIRST = {"dead": "E1", "dead_rescaled": "E1", "flip": "E2", "flip_neuron": "E2", "missed_synapses": "E4", "missed_synapses_rescaled": "E4", "weight_noise": "E4"}
CURVES = [("undamaged", 0, "None"), ("missed_synapses", 0.2, "20% of synapses missed"), ("threshold_higher", 1.25, "Threshold 25% further away"),
          ("dead", 0.35, "35% of neurons dead"), ("dead_rescaled", 0.35, "35% of neurons dead, input topped up"), ("flip", 0.1, "10% of connections switched"),
          ("flip_neuron", 0.2, "20% of neurons switched"), ("weight_noise", 1, "Strengths off by 100%")]  # the rows shown in docs/RESULTS.md
STIMULI = {"sugar_100": "neu_sugar", "water": "neu_water", "jonCE_100": "neu_JON_CE"}
MD5 = {"fafb_classification.csv.gz": "ab631fe049b8988aa99aaf9753997150", "fafb_cell_types.csv.gz": "bebc5a6c8f160c805e9f5adbe9c9ac46"}


def verdict(states):
    """The rule of the page: what at least two thirds of the draws say, or "mixed"."""
    need, n = scores.agreed(len(states)), states.value_counts()
    count = lambda *s: sum(int(n.get(x, 0)) for x in s)
    for name, c in (("not measurable", count("not measurable")), ("lost", count("lost")), ("drifts", count("drifts", "lost")), ("works", count("ok"))):
        if c >= need:
            return name
    return "mixed"


def wilson(k, n, z=1.96):
    """95% interval of a share."""
    p, d = k / n, 1 + z * z / n
    m, h = (p + z * z / (2 * n)) / d, z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return m - h, m + h


def more_draws():
    new = curves("E8")
    new.round(4).to_csv(OUT / "E8/curves.csv", index=False)
    old = pd.concat([pd.read_csv(OUT / e / "curves.csv") for e in ("E1", "E2", "E4")])
    old = old[old.draw.isin(DRAWS)]
    rows = []
    for (s, x, b), g in new.groupby(["series", "level", "behavior"], sort=False):
        a = old[(old.series == s) & (old.level == x) & (old.behavior == b)]
        assert len(a) == 9 and not set(a.draw) & set(g.draw)
        both = pd.concat([a, g])
        off = both.state.isin(["drifts", "lost"])
        lo, hi = wilson(off.sum(), len(both))
        n = both.state.value_counts()
        rows.append(dict(series=s, level=x, behavior=b, draws=len(both), first_9=verdict(a.state), new_18=verdict(g.state) if len(g) == 18 else None, all_27=verdict(both.state),
                         works=int(n.get("ok", 0)), drifts_up=int(((both.state == "drifts") & (both.score > 1)).sum()), drifts_down=int(((both.state == "drifts") & (both.score < 1)).sum()),
                         lost=int(n.get("lost", 0)), not_measurable=int(n.get("not measurable", 0)), unclear=int(n.get("unclear", 0)),
                         median=both.score.median(), broken=off.mean(), broken_low=lo, broken_high=hi,
                         broken_first_9=a.state.isin(["drifts", "lost"]).mean(), broken_new_18=g.state.isin(["drifts", "lost"]).mean()))
    m = pd.DataFrame(rows)
    m.round(3).to_csv(OUT / "E8/more_draws.csv", index=False)

    # Break points: the new verdict where there are 27 draws, the old one at the other levels.
    rows = []
    with_new = {(r.series, r.level, r.behavior): r.all_27 for r in m.itertuples()}
    for s, e in FIRST.items():
        levels = list(dict.fromkeys(v.level for v in EXPERIMENTS[e] if v.series == s))
        for b in scores.BEHAVIORS:
            before = {x: verdict(old[(old.series == s) & (old.level == x) & (old.behavior == b)].state) for x in levels}
            after = {x: with_new.get((s, x, b), before[x]) for x in levels}
            r = dict(series=s, behavior=b)
            for name, v in (("9", before), ("27", after)):
                first = lambda *k: next((x for x in levels if v[x] in k), None)
                r |= {f"mixed_at_{name}": first("mixed"), f"drifts_at_{name}": first("drifts", "lost"), f"lost_at_{name}": first("lost"), f"not_measurable_at_{name}": first("not measurable")}
            rows.append(r)
    pd.DataFrame(rows).to_csv(OUT / "E8/break_points.csv", index=False)
    return m


def sugar_curve():
    """MN9 against sugar strength, at the level where sugar feeding first drifts and at the harshest level tested."""
    hz = {"40": "sugar_40", "60": "sugar_60", "100": "sugar_100", "200": "sugar_200"}
    ref = scores.full()["readout_hz"]
    b = pd.read_csv(OUT / "breaks.csv")
    b = b[(b.behavior == "sugar") & (~b.experiment.isin(["E7", "checks"]))]
    rows = [dict(series="undamaged", level=0, at="", draws=1, **{f"mn9_{h}": np.mean(ref[c]) for h, c in hz.items()})]
    for r in b.itertuples():
        which = {}
        if pd.notna(r.drifts_at):
            which[r.drifts_at] = "sugar drifts"
        which.setdefault(r.tested_up_to, "harshest tested")
        for x, at in which.items():
            vs = [(e, v) for e in (r.experiment, "E8") for v in EXPERIMENTS[e] if v.series == r.series and v.level == x]
            d = [json.loads((OUT / e / f"{v.name}.json").read_text())["readout_hz"] for e, v in vs]
            y = pd.DataFrame([{h: np.mean(j[c]) for h, c in hz.items()} for j in d])
            rel = y / [np.mean(ref[c]) for c in hz.values()]
            rows.append(dict(series=r.series, level=x, at=at, draws=len(y), **{f"mn9_{h}": y[h].median() for h in hz}, **{f"lowest_{h}": y[h].min() for h in hz},
                             **{f"highest_{h}": y[h].max() for h in hz}, **{f"share_{h}": rel[h].median() for h in hz}, silent_at_40=int((y["40"] < 1).sum()), silent_at_200=int((y["200"] < 1).sum())))
    out = OUT / "sugar_curve"
    out.mkdir(exist_ok=True)
    t = pd.DataFrame(rows)
    t.round(3).to_csv(out / "curve.csv", index=False)
    doc = ROOT / "docs/RESULTS.md"
    text = doc.read_text()
    x, y = "<!-- sugar table, written by scripts/analyze_extra.py -->\n", "\n<!-- end of sugar table -->"
    if x in text:
        L = ["| Damage | Sugar 40 Hz | 60 Hz | 100 Hz | 200 Hz |", "|---|---|---|---|---|"]
        for s, level, name in CURVES:
            r = t[(t.series == s) & (t.level == level)].iloc[0]
            L.append(f"| {name} | " + " | ".join(f"{r[f'mn9_{h}']:.0f}" for h in hz) + " |")
        doc.write_text(text[:text.index(x) + len(x)] + "\n".join(L) + text[text.index(y):])
    return t


def details():
    """A few figures that docs/RESULTS.md quotes, draw by draw: results/E8/facts.json."""
    ref = {k: np.mean(v) for k, v in scores.full()["readout_hz"].items()}

    def draws(series, level):
        c = pd.read_csv(OUT / FIRST[series] / "curves.csv")
        c = c[(c.series == series) & (c.level == level)].pivot(index="draw", columns="behavior", values=["state", "score"])
        name = {v.draw: OUT / e / f"{v.name}.json" for e in (FIRST[series], "E8") for v in EXPERIMENTS[e] if (v.series, v.level) == (series, level)}
        hz = pd.DataFrame({d: {k: np.mean(v) for k, v in json.loads(name[d].read_text())["readout_hz"].items()} for d in c.index}).T
        return c, hz

    out = {}
    for s in ("dead", "missed_synapses"):
        c, hz = draws(s, 0.35 if s == "dead" else 0.2)
        bad = c["state"].grooming.isin(["drifts", "lost"]) & (c["score"].grooming < 1)
        out[f"grooming_{s}"] = dict(draws=len(hz), score_fell=int(bad.sum()), right_touch_kept_median_all=round((hz.jonCE_100 / ref["jonCE_100"]).median(), 2),
                                    fell_with_right_touch_below_80_percent=int((hz.jonCE_100[bad] < 0.8 * ref["jonCE_100"]).sum()), fell_with_wrong_touch_above_5_hz=int((hz.jonF_100[bad] > 5).sum()),
                                    wrong_touch_hz_median_where_fell=round(hz.jonF_100[bad].median(), 1), wrong_touch_hz_undamaged=round(ref["jonF_100"], 1))
    for s, x in (("dead_rescaled", 0.35), ("weight_noise", 1.0)):
        c, hz = draws(s, x)
        h = hz.sugar_40[c["state"].sugar == "ok"]
        out[f"mn9_at_40_hz_where_sugar_works_{s}"] = dict(draws=len(hz), sugar_works=len(h), lowest=round(h.min(), 1), median=round(h.median(), 1), highest=round(h.max(), 1), undamaged=round(ref["sugar_40"], 1))
    for s, x in (("dead", 0.35), ("missed_synapses", 0.2), ("flip", 0.1), ("flip_neuron", 0.2)):
        out[f"mn9_at_200_hz_{s}"] = dict(zip(("quarter", "median", "three_quarters"), draws(s, x)[1].sugar_200.quantile([.25, .5, .75]).round(1).tolist()))
    (OUT / "E8/facts.json").write_text(json.dumps(out, indent=1) + "\n")


def collect(classes):
    """Spikes in the dead-neuron runs of E8, and the class of every neuron that fires at 1 Hz or more in any of them."""
    for f, md5 in MD5.items():
        assert hashlib.md5((classes / f).read_bytes()).hexdigest() == md5, f"{f} is not the published file"
    full = pd.read_parquet(scores.FULL_RATES)
    parts = [full.assign(level=0.0, draw=0)]
    for v in EXPERIMENTS["E8"]:
        if v.series == "dead":
            parts.append(pd.read_parquet(OUT / "raw/E8" / f"{v.name}.parquet").assign(level=v.level, draw=v.draw))
    s = pd.concat(parts, ignore_index=True)
    s = s[s.condition.isin(STIMULI)]
    keep = s[s.spikes >= battery.TRIALS].groupby("condition").neuron.unique()
    s = pd.concat([s[(s.condition == c) & s.neuron.isin(k)] for c, k in keep.items()])
    out = OUT / "neuron_types"
    out.mkdir(exist_ok=True)
    s.astype({"condition": "category", "spikes": np.int32, "level": np.float32, "draw": np.int8}).to_parquet(out / "spikes.parquet", index=False, compression="zstd")
    n = np.unique(s.neuron)
    c = pd.read_csv(classes / "fafb_classification.csv.gz").set_index("root_id").reindex(data.ids()[n])
    t = pd.read_csv(classes / "fafb_cell_types.csv.gz").set_index("root_id").reindex(data.ids()[n])
    pd.DataFrame(dict(neuron=n, flywire_id=data.ids()[n].astype(str), super_class=c.super_class.values, sub_class=c.sub_class.values, side=c.side.values,
                      cell_type=t.primary_type.values)).to_csv(out / "neurons.csv", index=False)


def neuron_types():
    """How much of their normal firing the surviving neurons keep, by class and by cell type.

    A removed neuron is silent by definition, so it is left out, and so are the stimulated neurons. "kept" is the firing of a group's
    survivors in one draw over the firing of the same neurons in the undamaged model.
    """
    out = OUT / "neuron_types"
    s = pd.read_parquet(out / "spikes.parquet").astype({"condition": str})
    s["level"] = s.level.astype(float).round(3)
    info = pd.read_csv(out / "neurons.csv", dtype=str).astype({"neuron": int}).set_index("neuron")
    info["super_class"] = info.super_class.fillna("no match")
    st, prot, T = data.stimuli(), battery.protected(), battery.TRIALS
    pool = np.setdiff1d(np.arange(len(data.ids())), prot)
    order = {d: damage._rng("dead", d).permutation(pool) for d in sorted(set(s.draw) - {0})}
    by_class, by_neuron, new = [], [], []
    for cond, stim in STIMULI.items():
        c = s[s.condition == cond]
        base = c[c.level == 0].set_index("neuron").spikes / T
        base = base[(base >= 1) & ~base.index.isin(st[stim])]
        for (x, d), g in c[c.level > 0].groupby(["level", "draw"]):
            gone = order[d][:int(round(x * len(pool)))]
            assert not g.neuron.isin(gone).any(), "a removed neuron fired"
            rate = g.set_index("neuron").spikes / T
            live = base[~base.index.isin(gone)]
            f = pd.DataFrame(dict(condition=cond, level=x, draw=d, base=live, rate=rate.reindex(live.index, fill_value=0.0), super_class=info.super_class.reindex(live.index), cell_type=info.cell_type.reindex(live.index)))
            by_neuron.append(f.rename_axis("neuron").reset_index())
            fresh = rate[(rate >= 1) & ~rate.index.isin(base.index) & ~rate.index.isin(st[stim])]
            new.append(dict(condition=cond, level=x, draw=d, newly_active=len(fresh), **info.super_class.reindex(fresh.index).value_counts().to_dict()))
    a = pd.concat(by_neuron, ignore_index=True)
    a["silenced"] = a.rate < 0.2 * a.base
    a["band"] = pd.cut(a.base, [0, 5, 20, np.inf], labels=["1 to 5 Hz", "5 to 20 Hz", "over 20 Hz"], right=False).astype(str)

    def table(d, keys):
        g = d.groupby(["condition", "level", "draw", *keys]).agg(base=("base", "sum"), rate=("rate", "sum"), silenced=("silenced", "mean"), n=("base", "size")).reset_index()
        g["kept"] = g.rate / g.base
        t = g.groupby(["condition", "level", *keys]).agg(draws=("draw", "nunique"), survivors=("n", "mean"), kept=("kept", "median"), kept_low=("kept", lambda v: v.quantile(.25)),
                                                          kept_high=("kept", lambda v: v.quantile(.75)), silenced=("silenced", "mean")).reset_index()
        return t

    everyone, by_rate = a.assign(super_class="all"), dict(band="all rates")
    size = lambda d, keys: d.drop_duplicates(["condition", "neuron"]).groupby(["condition", *keys]).agg(neurons=("neuron", "size"), base_hz=("base", "mean")).reset_index()
    keys = ["super_class", "band"]
    classes = pd.concat([table(d, keys).merge(size(d, keys), on=["condition", *keys]) for d in (everyone.assign(**by_rate), a.assign(**by_rate), everyone, a)])
    classes = classes.sort_values(["condition", "level", "band", "neurons"], ascending=[True, True, True, False])
    classes.round(3).to_csv(out / "by_class.csv", index=False)
    # Class against class within the same draw: in how many draws did the first keep less than the second?
    k = a.groupby(["condition", "level", "draw", "super_class"])[["rate", "base"]].sum()
    k = (k.rate / k.base).unstack()
    pairs = [("motor", "central"), ("descending", "central"), ("motor", "descending")]
    pd.DataFrame([dict(condition=c, level=x, lower=p, higher=q, draws=len(g), draws_lower=int((g[p] < g[q]).sum()), median_difference=(g[p] - g[q]).median())
                  for p, q in pairs for (c, x), g in k[[p, q]].dropna().groupby(level=["condition", "level"])]).round(3).to_csv(out / "class_against_class.csv", index=False)
    typed = a[a.cell_type.notna()]
    types = typed.groupby(["condition", "level", "draw", "cell_type", "super_class"]).agg(base=("base", "sum"), rate=("rate", "sum")).reset_index()
    types["kept"] = types.rate / types.base
    t = types.groupby(["condition", "level", "cell_type", "super_class"]).agg(draws=("draw", "nunique"), kept=("kept", "median"), silenced_draws=("kept", lambda v: int((v < 0.2).sum())),
                                                                              boosted_draws=("kept", lambda v: int((v > 1.25).sum()))).reset_index()
    members = typed.drop_duplicates(["condition", "neuron"]).groupby(["condition", "cell_type"]).agg(neurons=("neuron", "size"), base_hz=("base", "mean")).reset_index()
    t = t.merge(members, on=["condition", "cell_type"]).sort_values(["condition", "level", "kept"])
    t.round(3).to_csv(out / "by_type.csv", index=False)
    pd.DataFrame(new).fillna(0).round(3).to_csv(out / "newly_active.csv", index=False)
    return classes, t, a


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--collect", type=Path, metavar="CLASSES")
    a = ap.parse_args()
    if a.collect:
        collect(a.collect)
    pd.set_option("display.width", 220, "display.max_columns", 40, "display.max_rows", 200)
    print(more_draws().round(2).to_string(index=False))
    details()
    print(sugar_curve().round(2).iloc[:, :8].to_string(index=False))
    print(neuron_types()[0].query("band == 'all rates'").round(2).to_string(index=False))


if __name__ == "__main__":
    main()
