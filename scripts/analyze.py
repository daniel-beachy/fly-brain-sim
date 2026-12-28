"""Score every finished variant and find the break points.

  pixi run python scripts/analyze.py          # all experiments
  pixi run python scripts/analyze.py E1

Writes results/<experiment>/curves.csv (one line per variant and behavior) and breaks.csv (one per series and
behavior), and over all experiments results/summary.csv (one line per series, level and behavior: the middle draw, the
range over draws, and how many draws work, drift or are lost), results/breaks.csv, results/facts.json, and the table in docs/RESULTS.md.
The rules are in docs/PLAN.md, "What counts as a result". E1, E2 and E4 include the 18 more draws that E8 ran at some levels.
"""
import json, sys, warnings
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fbs import data, scores
from fbs.experiments import EXPERIMENTS

LOCKED = 60  # Hz: MN9 above this without any stimulus counts as firing at rest (E7)


def curves(exp):
    rows = []
    ref = scores.full(noisy=exp == "E7")["readout_hz"] if exp != "E7" or scores.NOISY.exists() else None
    own = {v.series for v in EXPERIMENTS[exp]}
    more = [("E8", v) for v in EXPERIMENTS["E8"] if v.series in own] if exp in ("E1", "E2", "E4") else []  # 18 more draws at some levels
    for folder, v in [(exp, v) for v in EXPERIMENTS[exp]] + more:
        f = ROOT / "results" / folder / f"{v.name}.json"
        if not f.exists():
            continue
        r = json.loads(f.read_text())
        for b, s in scores.score(r["readout_hz"], ref).items():
            rows.append(dict(series=v.series, level=v.level, draw=v.draw, behavior=b, **(s or dict(score=None, low=None, high=None)),
                             state=scores.state(s), whole_brain_match=r["whole_brain_match"], active_1hz_sugar=r["active_1hz"].get("sugar_100", 0),
                             **(dict(fires_at_rest=np.mean([x > LOCKED for x in r["readout_hz"]["rest"]])) if exp == "E7" else {})))
    return pd.DataFrame(rows)


def breaks(c):
    """First level, going away from the full model, where at least two thirds of the draws (or the only run) drift or are lost."""
    rows = []
    for (series, b), g in c.groupby(["series", "behavior"], sort=False):
        levels = list(dict.fromkeys(g.level))  # in the order of the experiment, mildest first
        need = {x: scores.agreed(n) for x, n in g.groupby("level").draw.nunique().items()}  # some levels have more draws
        n = {s: g[g.state.isin(s)].groupby("level").size().reindex(levels, fill_value=0)
             for s in (("drifts", "lost"), ("lost",), ("not measurable",), ("ok",))}
        first = lambda s: next((x for x in levels if n[s][x] >= need[x]), None)
        d, l = first(("drifts", "lost")), first(("lost",))
        # the draws disagree here: too few still work, and too few have drifted or can't be measured
        mixed = next((x for x in levels if all(n[s][x] < need[x] for s in (("ok",), ("drifts", "lost"), ("not measurable",)))), None)
        off = g[(g.level == d) & g.state.isin(["drifts", "lost"])].score if d is not None else None
        way = None if off is None else "up" if (off > 1).all() else "down" if (off < 1).all() else "either way"
        at = levels.index(d) if d is not None else len(levels)
        rows.append(dict(series=series, behavior=b, mixed_at=mixed, drifts_at=d, direction=way, lost_at=l, not_measurable_at=first(("not measurable",)),
                         ok_again_at=next((x for x in levels[at + 1:] if n[("ok",)][x] >= need[x]), None),
                         tested_up_to=levels[-1]))
    return pd.DataFrame(rows)


def summary(c):
    warnings.filterwarnings("ignore", "Mean of empty slice")  # bitter blocking where no draw can be measured
    rows = []
    for (series, level, b), g in c.groupby(["series", "level", "behavior"], sort=False):
        n = g.state.value_counts()
        rows.append(dict(series=series, level=level, behavior=b, median=g.score.median(), lowest=g.score.min(), highest=g.score.max(), draws=len(g),
                         **{k: int(n.get(s, 0)) for k, s in (("work", "ok"), ("drift", "drifts"), ("lost", "lost"), ("not_measurable", "not measurable"), ("unclear", "unclear"))},
                         whole_brain_match=g.whole_brain_match.median(), active_1hz_sugar=g.active_1hz_sugar.median(),
                         **(dict(fires_at_rest=g.fires_at_rest.mean()) if "fires_at_rest" in g else {})))
    return pd.DataFrame(rows)


HEADLINE = [("dead", "Dead neurons", "{:.0%}"), ("missed_synapses", "Missed synapses", "{:.0%}"), ("missed_synapses_rescaled", "Missed synapses, input topped up", "{:.0%}"),
            ("weight_noise", "Miscounted synapses (random error)", "{:.0%}"), ("coarse", "Coarser strengths (levels left)", "{:.0f}"),
            ("coarse_rescaled", "Coarser strengths, input topped up", "{:.0f}"), ("flip", "Switched connections", "{:.0%}"), ("flip_neuron", "Switched neurons", "{:.0%}")]


def facts(c):
    """A few more figures that docs/RESULTS.md quotes: results/facts.json."""
    out = {}
    for name, d in (("quiet", c[c.experiment != "E7"]), ("noisy", c[c.experiment == "E7"])):
        ok = d[d.state == "ok"]
        out[f"working_scores_{name}"] = len(ok)
        out[f"unclear_scores_{name}"] = int((d.state == "unclear").sum())
        out[f"working_scores_outside_band_{name}"] = int(((ok.score < scores.DRIFT[0]) | (ok.score > scores.DRIFT[1])).sum())
        out[f"working_scores_range_{name}"] = [round(ok.score.min(), 2), round(ok.score.max(), 2)]
    d = c[(c.experiment != "E7") & (c.draw > 0)]
    every = d.assign(k=d.state == "ok").groupby(["series", "level", "draw"]).k.all().groupby(["series", "level"]).agg(["sum", "size"])
    out["draws_in_which_all_four_behaviors_work"] = {s: {f"{x:g}": f"{r['sum']} of {r['size']}" for (_, x), r in g.iterrows()} for s, g in every.groupby("series")}
    up = d[(d.behavior == "sugar") & (d.state == "drifts")]
    out["sugar_drifts_up_and_down"] = {s: {f"{x:g}": [int((h.score > 1).sum()), int((h.score < 1).sum())] for x, h in g.groupby("level")} for s, g in up.groupby("series")}
    w = data.full_model().w
    out["connections_with_one_synapse"], out["synapses_per_connection"] = round(float((abs(w) == 1).mean()), 3), round(float(abs(w).mean()), 2)
    return out


def headline(b):
    """The break-point table as Markdown."""
    L = ["| Damage | Sugar | Bitter blocking | Water | Grooming |", "|---|---|---|---|---|"]
    for series, name, fmt in HEADLINE:
        if series not in set(b.series):
            continue
        cells = []
        for beh in scores.BEHAVIORS:
            r = b[(b.series == series) & (b.behavior == beh)].iloc[0]
            f = lambda x: fmt.format(x)
            t = []
            if pd.notna(r.drifts_at) and r.drifts_at != r.lost_at:
                t.append(f"drifts {r.direction} at {f(r.drifts_at)}")
            if pd.notna(r.lost_at):
                t.append(f"lost at {f(r.lost_at)}")
            if pd.notna(r.mixed_at):  # in its place among the breaks, from mild to severe
                before = [x for x in (r.drifts_at, r.lost_at) if pd.notna(x) and x < r.mixed_at]
                t.insert(len(set(before)), f"draws disagree from {f(r.mixed_at)}")
            if pd.notna(r.ok_again_at):
                t.append(f"(but works at {f(r.ok_again_at)})")
            if pd.notna(r.not_measurable_at):
                t.append(f"not measurable at {f(r.not_measurable_at)}")
            cells.append(", ".join(t) or f"works up to {f(r.tested_up_to)}")
        L.append(f"| {name} | " + " | ".join(cells) + " |")
    return "\n".join(L)


def main():
    everything = []
    for exp in sys.argv[1:] or [e for e in EXPERIMENTS if e != "E8"]:
        c = curves(exp)
        if c.empty:
            continue
        out = ROOT / "results" / exp
        c.round(4).to_csv(out / "curves.csv", index=False)
        b = breaks(c)
        b.to_csv(out / "breaks.csv", index=False)
        print(exp, f"{c.groupby(['series', 'level', 'draw']).ngroups} variants")
        print(b.to_string(index=False))
        everything.append((exp, summary(c), b, c))
    if len(sys.argv) > 1:
        return
    warnings.filterwarnings("ignore", "The behavior of DataFrame concatenation")
    s, b = (pd.concat([x[i].assign(experiment=x[0]) for x in everything]) for i in (1, 2))
    s.round(3).to_csv(ROOT / "results/summary.csv", index=False)
    b.to_csv(ROOT / "results/breaks.csv", index=False)
    c = pd.concat([x[3].assign(experiment=x[0]) for x in everything if x[0] != "checks"])
    (ROOT / "results/facts.json").write_text(json.dumps(facts(c), indent=1) + "\n")
    doc = ROOT / "docs/RESULTS.md"
    if doc.exists():
        t = doc.read_text()
        for tag, keep in (("quiet", b.experiment != "E7"), ("noisy", b.experiment == "E7")):
            x, y = f"<!-- {tag} table, written by scripts/analyze.py -->\n", f"\n<!-- end of {tag} table -->"
            if x in t and keep.any():
                t = t[:t.index(x) + len(x)] + headline(b[keep]) + t[t.index(y):]
        doc.write_text(t)


if __name__ == "__main__":
    main()
