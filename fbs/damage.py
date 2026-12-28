"""Kinds of damage. A variant is a list of steps, each a dict with a "kind" and its settings, applied in order.

Random damage takes a "draw" number. Within one draw the levels are nested: every neuron that is dead at 5% is also
dead at 10%, so a curve over levels follows one growing injury and not a new one at each level. The exception is
drop_synapses, where every level is a new random choice.
Stimulated and readout neurons (battery.protected) are never removed or switched as a whole neuron. Damage
to connections (flip, drop_synapses, weight_noise) can hit theirs too.
"""
from dataclasses import fields

import numpy as np

from .sim import Model, Neuron

SALT = {"dead": 11, "flip": 12, "flip_neuron": 13, "drop_synapses": 14, "weight_noise": 15, "keep_random": 16, "shuffle": 17}


def _rng(kind, draw):
    return np.random.default_rng([SALT[kind], int(draw)])


def _pick(rng, candidates, fraction):
    """The same random order for every fraction, cut at the requested length."""
    o = rng.permutation(candidates)
    return o[:int(round(fraction * len(o)))]


def _keep(m, mask):
    return m.but(pre=m.pre[mask], post=m.post[mask], w=m.w[mask])


def input_weight(m):
    """Total absolute synapse count that each neuron receives."""
    return np.bincount(m.post, weights=np.abs(m.w), minlength=m.n)


def dead(m, protected, fraction, draw):
    gone = np.zeros(m.n, bool)
    gone[_pick(_rng("dead", draw), np.setdiff1d(np.arange(m.n), protected), fraction)] = True
    return _keep(m, ~(gone[m.pre] | gone[m.post]))


def flip(m, protected, fraction, draw):
    w = m.w.copy()
    w[_pick(_rng("flip", draw), len(w), fraction)] *= -1
    return m.but(w=w)


def flip_neuron(m, protected, fraction, draw):
    """Only neurons that have outgoing connections count towards the fraction."""
    s = np.zeros(m.n, bool)
    s[_pick(_rng("flip_neuron", draw), np.setdiff1d(np.unique(m.pre), protected), fraction)] = True
    return m.but(w=np.where(s[m.pre], -m.w, m.w))


def drop_synapses(m, protected, p, draw):
    """Every single synapse is missed with probability p."""
    w = _rng("drop_synapses", draw).binomial(np.abs(m.w).astype(np.int64), 1 - p) * np.sign(m.w)
    return _keep(m.but(w=w), w != 0)


def weight_noise(m, protected, cv, draw):
    """Multiply every weight by its own random factor: lognormal, mean 1, standard deviation cv. Signs stay."""
    s2 = np.log1p(cv * cv)
    return m.but(w=m.w * np.exp(np.sqrt(s2) * _rng("weight_noise", draw).standard_normal(len(m.w)) - s2 / 2))


def coarse(m, protected, levels):
    """Only `levels` different strengths are left. The range from 1 to the largest synapse count is cut into that many
    parts of equal width on a log scale, and every connection gets the mean count of its part, so the total weight of
    the whole network is kept (add "rescale" to keep it per neuron too). Signs stay; levels=0 changes nothing."""
    if levels == 0:
        return m
    a = np.abs(m.w)
    part = np.minimum((np.log(a) / np.log(a.max()) * levels + 1e-12).astype(int), levels - 1)
    count = np.maximum(np.bincount(part, minlength=levels), 1)
    return m.but(w=np.sign(m.w) * (np.bincount(part, weights=a, minlength=levels) / count)[part])


def keep_strong(m, protected, at_least):
    return _keep(m, np.abs(m.w) >= at_least)


def keep_random(m, protected, fraction, draw):
    mask = np.zeros(len(m.w), bool)
    mask[_pick(_rng("keep_random", draw), len(m.w), fraction)] = True
    return _keep(m, mask)


def shuffle(m, protected, draw):
    """Every neuron keeps its number of incoming and outgoing connections; who is connected to whom is random."""
    return m.but(post=_rng("shuffle", draw).permutation(m.post))


def scale_weights(m, protected, factor):
    return m.but(w=m.w * factor)


def neuron(m, protected, **changes):
    """Change the numbers every neuron shares; see sim.Neuron for their names and units."""
    return m.but(neuron=Neuron(**{**{f.name: getattr(m.neuron, f.name) for f in fields(Neuron)}, **changes}))


KINDS = {f.__name__: f for f in (dead, flip, flip_neuron, drop_synapses, weight_noise, coarse, keep_strong,
                                 keep_random, shuffle, scale_weights, neuron)}


def apply(full: Model, steps, protected) -> Model:
    """The damaged model. The step {"kind": "rescale"} gives every neuron back the total input weight it had in `full`."""
    m = full
    for s in steps:
        s = dict(s)
        kind = s.pop("kind")
        if kind == "rescale":
            now = input_weight(m)
            f = np.divide(input_weight(full), now, out=np.ones(m.n), where=now > 0)
            m = m.but(w=m.w * f[m.post])
        else:
            m = KINDS[kind](m, protected, **s)
    return m
