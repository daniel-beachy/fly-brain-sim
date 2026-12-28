"""Sanity check 2: level 0 of every kind of damage is the full model; and each kind does what it says."""
from math import erfc

import numpy as np
import pytest

from fbs import battery, damage, data, sim
from fbs.sim import Model


@pytest.fixture(scope="module")
def full():
    return data.full_model()


@pytest.fixture(scope="module")
def prot():
    return battery.protected()


def same(a, b):
    return all(np.array_equal(getattr(a, k), getattr(b, k)) for k in ("pre", "post", "w")) and a.neuron == b.neuron


@pytest.mark.parametrize("step", [
    dict(kind="dead", fraction=0, draw=1), dict(kind="flip", fraction=0, draw=1), dict(kind="flip_neuron", fraction=0, draw=1),
    dict(kind="drop_synapses", p=0, draw=1), dict(kind="weight_noise", cv=0, draw=1), dict(kind="coarse", levels=0), dict(kind="keep_strong", at_least=1),
    dict(kind="keep_random", fraction=1, draw=1), dict(kind="scale_weights", factor=1), dict(kind="neuron"), dict(kind="rescale")],
    ids=lambda s: s["kind"])
def test_level_zero_is_the_full_model(full, prot, step):
    assert same(damage.apply(full, [step], prot), full)


def test_dead_neurons(full, prot):
    lost = {}
    for f in (0.05, 0.2):
        m = damage.apply(full, [dict(kind="dead", fraction=f, draw=2)], prot)
        k = np.isin(np.arange(full.n), np.union1d(m.pre, m.post))
        lost[f] = np.setdiff1d(np.union1d(full.pre, full.post), np.flatnonzero(k))
        assert len(m.w) / len(full.w) == pytest.approx((1 - f) ** 2, abs=0.04)
        assert len(np.intersect1d(np.union1d(m.pre, m.post), prot)) == len(np.intersect1d(np.union1d(full.pre, full.post), prot))
    assert np.isin(lost[0.05], lost[0.2]).all()  # levels are nested within a draw


def test_flips(full, prot):
    m = damage.apply(full, [dict(kind="flip", fraction=0.1, draw=1)], prot)
    assert (m.w != full.w).mean() == pytest.approx(0.1, abs=1e-6) and np.array_equal(np.abs(m.w), np.abs(full.w))
    m = damage.apply(full, [dict(kind="flip_neuron", fraction=0.1, draw=1)], prot)
    ch = np.unique(full.pre[m.w != full.w])
    assert len(ch) == pytest.approx(0.1 * len(np.unique(full.pre)), rel=0.01) and not np.isin(ch, prot).any()
    assert (m.w[np.isin(full.pre, ch)] == -full.w[np.isin(full.pre, ch)]).all()


def test_drop_noise_and_draws(full, prot):
    m = damage.apply(full, [dict(kind="drop_synapses", p=0.3, draw=1)], prot)
    assert np.abs(m.w).sum() / np.abs(full.w).sum() == pytest.approx(0.7, abs=0.001)
    m = damage.apply(full, [dict(kind="weight_noise", cv=0.5, draw=1)], prot)
    r = m.w / full.w
    assert r.min() > 0 and r.mean() == pytest.approx(1, abs=0.001) and r.std() == pytest.approx(0.5, abs=0.002)
    assert not same(m, damage.apply(full, [dict(kind="weight_noise", cv=0.5, draw=2)], prot))


def test_coarse(full, prot):
    for n in (1, 2, 4, 16):
        m = damage.apply(full, [dict(kind="coarse", levels=n)], prot)
        assert 1 <= len(np.unique(np.abs(m.w))) <= n and np.array_equal(np.sign(m.w), np.sign(full.w))
        assert np.abs(m.w).sum() / np.abs(full.w).sum() == pytest.approx(1)
    m = damage.apply(Model(3, np.array([0, 0, 1, 1]), np.array([1, 2, 0, 2]), np.array([1.0, -3.0, 20.0, 100.0])),
                     [dict(kind="coarse", levels=2)], prot)
    assert m.w.tolist() == [2, -2, 60, 60]  # the cut is at 10, the middle of 1 to 100 on a log scale


def test_shuffle_keeps_degrees(full, prot):
    m = damage.apply(full, [dict(kind="shuffle", draw=1)], prot)
    assert np.array_equal(np.bincount(m.post, minlength=m.n), np.bincount(full.post, minlength=m.n))
    assert np.array_equal(m.pre, full.pre) and not np.array_equal(m.post, full.post)


def test_rescale_restores_input(full, prot):
    m = damage.apply(full, [dict(kind="dead", fraction=0.2, draw=1), dict(kind="rescale")], prot)
    now, was = damage.input_weight(m), damage.input_weight(full)
    np.testing.assert_allclose(now[now > 0], was[now > 0])


def test_neuron_settings():
    """One neuron pushes another: delay, refractory period, threshold and the missing filter do what they say."""
    def spikes(**kw):
        m = damage.apply(Model(2, np.array([0]), np.array([1]), np.array([200.0])), [dict(kind="neuron", **kw)], np.array([]))
        return sim.run(m, [(np.array([0]), 150)], 1, 5)[:, 1].sum()
    base = spikes()
    assert base > 100
    assert spikes(v_th=-40) < base < spikes(v_th=-49)
    assert spikes(t_rfc=20) < base
    assert spikes(filter=False) > 0
    with pytest.raises(TypeError):
        spikes(no_such_setting=1)


def test_noise():
    """Unconnected noisy neurons: silent at 0 mV, more spikes with more noise; and the random numbers are normal."""
    m = Model(20000, np.empty(0, int), np.empty(0, int), np.empty(0))
    rate = lambda **k: sim.run(damage.apply(m, [dict(kind="neuron", **k)], np.array([])), [], 3, 1).mean()
    assert rate(sigma=0.0) == 0
    a, b = rate(sigma=3.0), rate(sigma=4.0)
    assert 0 < a < b
    x = sim.normals(1, 25_600_000)
    n = len(x)
    assert abs(x.mean()) < 4 / n ** 0.5 and x.var() == pytest.approx(1, abs=4 * (2 / n) ** 0.5)
    for at in (0.5, 1, 2, 3, 4):  # share beyond a value, against the normal curve, both sides
        want = 0.5 * erfc(at / 2 ** 0.5)
        for side in (x > at, x < -at):
            assert side.mean() == pytest.approx(want, abs=4 * (want / n) ** 0.5 + 1e-7)
    y = x[:25_600_000 // 256 * 256].reshape(-1, 256)  # no link between the numbers drawn together or one after the other
    assert abs((y[:, :128] * y[:, 128:]).mean()) < 4 / (n / 2) ** 0.5 and abs((x[1:] * x[:-1]).mean()) < 4 / n ** 0.5
    assert abs((y[1:] * y[:-1]).mean()) < 4 / n ** 0.5
