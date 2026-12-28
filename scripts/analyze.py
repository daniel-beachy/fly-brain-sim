"""Score every finished variant and find the break points.

  pixi run python scripts/analyze.py          # all experiments
  pixi run python scripts/analyze.py E1

Writes results/<experiment>/curves.csv (one line per variant and behavior) and breaks.csv (one per series and
behavior). The rules are in docs/PLAN.md, "What counts as a result".
"""
import json, sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fbs import scores
from fbs.experiments import EXPERIMENTS


def curves(exp):
    rows = []
    ref = scores.full(noisy=exp == "E7")["readout_hz"] if exp != "E7" or scores.NOISY.exists() else None
    for v in EXPERIMENTS[exp]:
        f = ROOT / "results" / exp / f"{v.name}.json"
        if not f.exists():
            continue
        r = json.loads(f.read_text())
        for b, s in scores.score(r["readout_hz"], ref).items():
            rows.append(dict(series=v.series, level=v.level, draw=v.draw, behavior=b, **(s or dict(score=None, low=None, high=None)),
                             state=scores.state(s), whole_brain_match=r["whole_brain_match"], active_1hz_sugar=r["active_1hz"].get("sugar_100", 0)))
    return pd.DataFrame(rows)


def breaks(c):
    """First level, going away from the full model, where at least two thirds of the draws (or the only run) drift or are lost."""
    rows = []
    for (series, b), g in c.groupby(["series", "behavior"], sort=False):
        need = scores.agreed(g.draw.nunique())
        levels = list(dict.fromkeys(g.level))  # in the order of the experiment, mildest first
        n = {s: g[g.state.isin(s)].groupby("level").size().reindex(levels, fill_value=0)
             for s in (("drifts", "lost"), ("lost",), ("not measurable",), ("ok",))}
        first = lambda s: next((x for x in levels if n[s][x] >= need), None)
        d, l = first(("drifts", "lost")), first(("lost",))
        # the draws disagree here: too few still work, and too few have drifted or can't be measured
        mixed = next((x for x in levels if all(n[s][x] < need for s in (("ok",), ("drifts", "lost"), ("not measurable",)))), None)
        at = levels.index(d) if d is not None else len(levels)
        rows.append(dict(series=series, behavior=b, mixed_at=mixed, drifts_at=d, lost_at=l, not_measurable_at=first(("not measurable",)),
                         ok_again_at=next((x for x in levels[at + 1:] if n[("ok",)][x] >= need), None),
                         tested_up_to=levels[-1]))
    return pd.DataFrame(rows)


def main():
    for exp in sys.argv[1:] or EXPERIMENTS:
        c = curves(exp)
        if c.empty:
            continue
        out = ROOT / "results" / exp
        c.round(4).to_csv(out / "curves.csv", index=False)
        b = breaks(c)
        b.to_csv(out / "breaks.csv", index=False)
        print(exp, f"{c.groupby(['series', 'level', 'draw']).ngroups} of {len(EXPERIMENTS[exp])} variants")
        print(b.to_string(index=False))


if __name__ == "__main__":
    main()
