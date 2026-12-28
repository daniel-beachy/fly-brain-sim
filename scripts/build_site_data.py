"""Write site/data/results.json from the scored results. Run scripts/analyze.py first.

  pixi run python scripts/build_site_data.py
"""
import json, sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fbs import scores

pct = lambda x: f"{x * 100:g}%"
# panel: title, what it means, how a level reads, and its lines: (experiment, series, name of the line)
PANELS = [
    dict(id="dead", title="Dead neurons", unit="of the neurons removed", fmt=pct,
         text="Neurons picked at random are gone, with every connection they had.",
         series=[("E1", "dead", "As damaged"), ("E1", "dead_rescaled", "Input topped up"), ("E7", "dead", "With background activity")]),
    dict(id="missed", title="Missed synapses", unit="of the synapses missed", fmt=pct,
         text="Every single synapse is overlooked with this probability, as when a brain is traced from microscope images.",
         series=[("E4", "missed_synapses", "As damaged"), ("E4", "missed_synapses_rescaled", "Input topped up"), ("E7", "missed_synapses", "With background activity")]),
    dict(id="noise", title="Miscounted synapses", unit="random error in every connection's strength", fmt=pct,
         text="Every connection's strength is off by a random factor of this typical size. No connection is lost.",
         series=[("E4", "weight_noise", "As damaged"), ("E7", "weight_noise", "With background activity")]),
    dict(id="coarse", title="Coarser strengths", unit="different strengths left", fmt=lambda x: f"{x:g}",
         text="Instead of a synapse count, every connection gets one of a few standard strengths.",
         series=[("E3", "coarse", "As damaged"), ("E3", "coarse_rescaled", "Input topped up"), ("E7", "coarse", "With background activity")]),
    dict(id="flip", title="Switched connections", unit="of the connections switched", fmt=pct,
         text="Connections picked at random change from exciting to inhibiting, or the other way round.",
         series=[("E2", "flip", "As damaged"), ("E7", "flip", "With background activity")]),
    dict(id="flip_neuron", title="Switched neurons", unit="of the neurons switched", fmt=pct,
         text="Whole neurons change sign: everything they excited they now inhibit, as when a neuron's transmitter is misjudged.",
         series=[("E2", "flip_neuron", "As damaged"), ("E7", "flip_neuron", "With background activity")]),
]
PARAMS = [("membrane", "Membrane time constant", "20 ms"), ("threshold", "Distance to the firing threshold", "7 mV"),
          ("delay", "Delay between neurons", "1.8 ms"), ("refractory", "Rest after a spike", "2.2 ms")]
SIMPLER = [("no_delay", 1, "No delay between neurons"), ("no_refractory", 1, "No rest after a spike"),
           ("no_filter", 1, "Input arrives as a jump, not a wave"), ("time_step", 0.2, "Time step 0.2 ms (normal: 0.1)"),
           ("time_step", 0.5, "Time step 0.5 ms"), ("time_step", 1, "Time step 1 ms")]


def table(exp, kind):
    f = ROOT / "results" / exp / f"{kind}.csv"
    return pd.read_csv(f) if f.exists() else None


def points(c, series, level):
    """behavior -> what the page shows at one level: the median draw, the widest interval over all draws, and the agreed state."""
    out = {}
    for b in scores.BEHAVIORS:
        g = c[(c.series == series) & (c.level == level) & (c.behavior == b)]
        if g.empty:
            return None
        n = len(g)
        need = scores.agreed(n)
        lost, off, nm = (g.state == "lost").sum(), g.state.isin(["drifts", "lost"]).sum(), (g.state == "not measurable").sum()
        ok = (g.state == "ok").sum()
        state = "not measurable" if nm >= need else "lost" if lost >= need else "drifts" if off >= need else "ok" if ok >= need else "mixed"
        v = g.dropna(subset=["score"])
        out[b] = dict(state=state, counts=[int(ok), int(off - lost), int(lost), int(nm), int((g.state == "unclear").sum())], draws=[None if np.isnan(x) else round(x, 3) for x in g.score])
        if len(v) and state != "not measurable":
            out[b].update(score=round(v.score.median(), 3), low=round(v.low.min(), 3), high=round(v.high.max(), 3))
    return out


def breaks(b, series, fmt):
    out = {}
    for r in b[b.series == series].itertuples():
        f = lambda x: None if pd.isna(x) else fmt(x)
        out[r.behavior] = dict(mixed=f(r.mixed_at), drifts=f(r.drifts_at), lost=f(r.lost_at), not_measurable=f(r.not_measurable_at),
                               ok_again=f(r.ok_again_at), tested=fmt(r.tested_up_to))
    return out


def main():
    full = scores.full()
    m = full["readout_mean_sem"]
    out = dict(full=dict(trials=full["trials"], water_hz=full["water_hz"], mn9_sugar=m["sugar_100"][0], mn9_bitter=m["sugar_100_bitter_100"][0],
                         mn9_water=m["water"][0], abn1_ce=m["jonCE_100"][0], abn1_f=m["jonF_100"][0]), panels=[], params=[], simpler=[])
    for p in PANELS:
        lines, levels = [], []
        for exp, s, name in p["series"]:
            c, b = table(exp, "curves"), table(exp, "breaks")
            if c is None or s not in set(c.series):
                continue
            own = list(dict.fromkeys(c[c.series == s].level))
            levels += [x for x in own if x not in levels]
            lines.append(dict(name=name, file=f"results/{exp}/curves.csv", breaks=breaks(b, s, p["fmt"]), at={x: points(c, s, x) for x in own}))
        levels.sort(reverse=p["id"] == "coarse")
        for l in lines:
            l["points"] = [l["at"].get(x) for x in levels]
            del l["at"]
        out["panels"].append(dict(id=p["id"], title=p["title"], text=p["text"], unit=p["unit"], levels=[p["fmt"](x) for x in levels], lines=lines))
    c = table("E6", "curves")
    for key, name, normal in PARAMS:
        out["params"].append(dict(id=key, name=name, normal=normal, levels=["×0.5", "×0.75", "×1.25", "×1.5"], points=[
            points(c, f"{key}_{'lower' if f < 1 else 'higher'}", f) for f in (0.5, 0.75, 1.25, 1.5)]))
    c = table("E5", "curves")
    out["simpler"] = [dict(name=n, points=points(c, s, l)) for s, l, n in SIMPLER]
    f = ROOT / "site/data/results.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(out, separators=(",", ":")) + "\n")
    print(f, f.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
