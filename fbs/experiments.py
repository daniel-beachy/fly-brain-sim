"""The variants of every experiment in docs/PLAN.md.

A variant has a series (one curve), a level (its place on the curve, 0 = undamaged for most), a draw (0 when nothing
is random) and its damage steps. Series that change a number both ways are split into "lower" and "higher".
"""
from dataclasses import dataclass

DRAWS = tuple(range(1, 10))
MORE_DRAWS = tuple(range(10, 28))  # E8: with the first nine, 27 per level
NOISE = 3.0  # mV, the background activity of E7


@dataclass(frozen=True)
class Variant:
    series: str
    level: float
    draw: int
    steps: tuple

    @property
    def name(self):
        return f"{self.series}_{self.level:g}" + (f"_d{self.draw}" if self.draw else "")


def _random(series, kind, key, levels, rescaled=False, draws=DRAWS):
    out = [Variant(series, x, d, ({"kind": kind, key: x, "draw": d},)) for x in levels for d in draws]
    if rescaled:
        out += [Variant(series + "_rescaled", v.level, v.draw, v.steps + ({"kind": "rescale"},)) for v in out]
    return out


def _coarse():
    v = [Variant("coarse", n, 0, ({"kind": "coarse", "levels": n},)) for n in (16, 8, 4, 2, 1)]
    return v + [Variant("coarse_rescaled", x.level, 0, x.steps + ({"kind": "rescale"},)) for x in v]


def _simpler():
    one = {"no_delay": dict(t_dly=0.0), "no_refractory": dict(t_rfc=0.0), "no_filter": dict(filter=False)}
    return [Variant(k, 1, 0, ({"kind": "neuron", **c},)) for k, c in one.items()] + \
           [Variant("time_step", dt, 0, ({"kind": "neuron", "dt": dt},)) for dt in (0.2, 0.5, 1.0)]


def _parameters():
    base = {"membrane": lambda f: dict(t_mbr=20.0 * f), "threshold": lambda f: dict(v_th=-52.0 + 7.0 * f),
            "delay": lambda f: dict(t_dly=1.8 * f), "refractory": lambda f: dict(t_rfc=2.2 * f)}
    return [Variant(f"{k}_{'lower' if f < 1 else 'higher'}", f, 0, ({"kind": "neuron", **g(f)},))
            for k, g in base.items() for f in (0.75, 0.5, 1.25, 1.5)]


def _with_noise():
    """E7: E1 to E4 again with background activity, at levels around the quiet brain's break points. 3 draws, because each
    variant takes about 3 minutes. First draws come first, so an interrupted run still covers every level."""
    levels = {"dead": (0.1, 0.2, 0.35, 0.5), "flip": (0.02, 0.05, 0.1, 0.25), "flip_neuron": (0.05, 0.1, 0.2, 0.35), "coarse": (8, 4, 2, 1),
              "missed_synapses": (0.1, 0.2, 0.3, 0.5), "missed_synapses_rescaled": (0.5,), "weight_noise": (0.25, 0.5, 1.0)}
    quiet = {(v.series, v.level, v.draw): v for e in ("E1", "E2", "E3", "E4") for v in EXPERIMENTS[e]}
    out = [quiet[s, x, d] for s, xs in levels.items() for x in xs for d in (0, 1, 2, 3) if (s, x, d) in quiet]
    return sorted((Variant(v.series, v.level, v.draw, v.steps + ({"kind": "neuron", "sigma": NOISE},)) for v in out), key=lambda v: v.draw)


def _more_draws():
    """E8: 18 new draws in a quiet brain at the levels where E1, E2 and E4 change their verdict or were one or two draws
    away from it. The levels were chosen before any of these ran. Draws are the outer loop, so an interrupted run
    still covers every level."""
    r = lambda *a: _random(*a, draws=MORE_DRAWS)
    top_up = lambda vs: [Variant(v.series + "_rescaled", v.level, v.draw, v.steps + ({"kind": "rescale"},)) for v in vs]
    out = r("dead", "dead", "fraction", (0.1, 0.2, 0.35)) + top_up(r("dead", "dead", "fraction", (0.05, 0.1, 0.2))) + \
        r("flip", "flip", "fraction", (0.05, 0.1, 0.25)) + r("flip_neuron", "flip_neuron", "fraction", (0.1, 0.2, 0.35)) + \
        r("missed_synapses", "drop_synapses", "p", (0.1, 0.2)) + top_up(r("missed_synapses", "drop_synapses", "p", (0.3, 0.5))) + \
        r("weight_noise", "weight_noise", "cv", (0.25, 0.5, 1.0))
    return sorted(out, key=lambda v: v.draw)


def _checks():
    """Sanity checks 4 to 6: the authors' weight test, flylite's edge removal, and the shuffle that must fail.

    flylite's "k" keeps connections with more than k synapses, so its 10 is at_least=11 here.
    """
    return [Variant("weight_scale", f, 0, ({"kind": "scale_weights", "factor": f},)) for f in (0.8, 1.2)] + \
           [Variant("keep_strong", k + 1, 0, ({"kind": "keep_strong", "at_least": k + 1},)) for k in (1, 2, 3, 5, 10, 20)] + \
           [Variant("keep_random", 0.5, d, ({"kind": "keep_random", "fraction": 0.5, "draw": d},)) for d in (1, 2, 3)] + \
           [Variant("shuffle", 1, d, ({"kind": "shuffle", "draw": d},)) for d in (1, 2, 3)]


EXPERIMENTS = {
    "checks": _checks(),
    "E1": _random("dead", "dead", "fraction", (0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.35, 0.5), rescaled=True),
    "E2": _random("flip", "flip", "fraction", (0.001, 0.005, 0.01, 0.02, 0.05, 0.1, 0.25)) +
          _random("flip_neuron", "flip_neuron", "fraction", (0.001, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.35)),
    "E3": _coarse(),
    "E4": _random("missed_synapses", "drop_synapses", "p", (0.05, 0.1, 0.2, 0.3, 0.5), rescaled=True) +
          _random("weight_noise", "weight_noise", "cv", (0.1, 0.25, 0.5, 1.0)),
    "E5": _simpler(),
    "E6": _parameters(),
}
EXPERIMENTS["E7"] = _with_noise()
EXPERIMENTS["E8"] = _more_draws()
