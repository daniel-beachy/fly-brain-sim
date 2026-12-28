"""Build a (possibly damaged) model and run trials on the compiled kernel in kernel.cpp.

The kernel gives the same spike counts as the authors' Brian2 code with the same seed (tests/test_kernel.py and
results/checks.md), about 20 times faster.
"""
import ctypes, hashlib, os, subprocess, tempfile
from dataclasses import dataclass, field, replace
from functools import lru_cache
from math import exp, log, sqrt
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
FLAGS = ["-O3", "-ffast-math", "-fno-finite-math-only", "-march=native", "-std=c++17", "-shared", "-fPIC"]


class _Params(ctypes.Structure):
    _fields_ = [(k, ctypes.c_double) for k in ("g_decay", "v_const", "v_g", "v_v", "v_0", "v_th", "v_rst", "kick", "noise")] + \
               [("poi_one", ctypes.c_double * 2), ("poi_two", ctypes.c_double * 2)] + \
               [(k, ctypes.c_int32) for k in ("delay", "refractory", "steps", "direct")]


@lru_cache
def kernel():
    """Compile kernel.cpp once per machine and source version, and load it."""
    src = HERE / "kernel.cpp"
    cpu = [x for x in Path("/proc/cpuinfo").read_text().split("\n") if x.startswith("flags")][:1] if os.path.exists("/proc/cpuinfo") else []
    tag = hashlib.sha256(src.read_bytes() + " ".join(FLAGS + cpu).encode()).hexdigest()[:16]
    lib = HERE / "_build" / f"kernel_{tag}.so"
    if not lib.exists():
        lib.parent.mkdir(exist_ok=True)
        tmp = tempfile.mktemp(dir=lib.parent, suffix=".so")
        subprocess.run([os.environ.get("CXX", "g++"), *FLAGS, str(src), "-o", tmp], check=True)
        os.replace(tmp, lib)  # safe when several processes compile at once
    lib = ctypes.CDLL(str(lib))
    lib.normals.argtypes = [ctypes.c_uint64, ctypes.c_int64, ctypes.c_void_p]
    f = lib.run_trial
    f.restype = ctypes.c_int64
    p = ctypes.c_void_p
    f.argtypes = [p, ctypes.c_int32, p, p, p, ctypes.c_int32, p, p, p, ctypes.c_int64, ctypes.c_uint64, p, p]
    return f, lib.normals


@dataclass(frozen=True)
class Neuron:
    """The numbers in the authors' default_params, in ms and mV."""
    v_0: float = -52.0
    v_rst: float = -52.0
    v_th: float = -45.0
    t_mbr: float = 20.0
    tau: float = 5.0
    t_rfc: float = 2.2
    t_dly: float = 1.8
    w_syn: float = 0.275
    f_poi: float = 250.0
    dt: float = 0.1
    sigma: float = 0.0  # background noise in mV, as in flylite: v gets sigma * sqrt(dt / t_mbr) * a normal number per step
    filter: bool = True  # False: a spike moves v at once by the total push it would have given through the filter


@dataclass
class Model:
    """Neurons 0..n-1 and their connections: pre, post and signed synapse count, sorted by pre."""
    n: int
    pre: np.ndarray
    post: np.ndarray
    w: np.ndarray
    neuron: Neuron = field(default_factory=Neuron)

    def but(self, **kw):
        return replace(self, **kw)


def _steps(t, dt):
    return int((t + 1e-3 * dt) / dt)


def coefficients(p: Neuron, rates, t_ms):
    """Per-step numbers, written as Brian2 writes them (volts and seconds) so that rounding agrees too."""
    mV = ms = 0.001
    v_0, tau, t_mbr, dt = p.v_0 * mV, p.tau * ms, p.t_mbr * ms, p.dt * ms
    l1, l3, l6 = -dt / tau, tau / (t_mbr - tau), -dt / t_mbr
    c = _Params(g_decay=exp(l1), v_const=v_0 - v_0 * exp(l6),
                v_g=l3 * (-exp(dt / t_mbr) + exp(dt / tau)) * exp(l6) * exp(l1), v_v=exp(l6),
                v_0=v_0, v_th=p.v_th * mV, v_rst=p.v_rst * mV, kick=p.w_syn * mV * p.f_poi,
                delay=int(p.t_dly / p.dt + 0.5 + 1e-9), refractory=_steps(p.t_rfc, p.dt), steps=int(round(t_ms / p.dt)),
                direct=not p.filter)
    if p.sigma:
        c.noise = p.sigma * mV * sqrt(dt / t_mbr)
        c.g_decay, c.v_const, c.v_g, c.v_v = 1 - dt / tau, v_0 * dt / t_mbr, dt / t_mbr, 1 - dt / t_mbr
    for h, r in enumerate(rates):  # Brian2's binomial sampler with n = 1, its constants printed to 15 decimals
        P = r * dt
        q = 1.0 - P
        one = float(f"{exp(log(q)):.15f}")
        c.poi_one[h] = one
        c.poi_two[h] = float(f"{P:.15f}") * one / float(f"{q:.15f}")
    return c


def stim_order(k):
    """Brian2 runs its k input objects in the order of their names: poissoninput, poissoninput_1, poissoninput_10, ..."""
    return np.array(sorted(range(k), key=lambda i: f"poissoninput_{i}" if i else "poissoninput"), dtype=np.int64)


def run(model: Model, groups, seed, trials, t_ms=1000.0):
    """Run trials with random input to `groups`, a list of one or two (neuron indices, rate in Hz).

    Returns spike counts, an int32 array of shape (trials, n).
    """
    if model.neuron.t_mbr == model.neuron.tau:
        raise ValueError("t_mbr equal to tau needs another formula")
    f = kernel()[0]
    groups = [(np.asarray(g, dtype=np.int64), float(r)) for g, r in groups if len(g)]
    stim = np.concatenate([g for g, _ in groups]) if groups else np.empty(0, dtype=np.int64)
    grp = np.repeat(np.arange(len(groups)), [len(g) for g, _ in groups])
    if len(np.unique(stim)) != len(stim):
        raise ValueError("a neuron is stimulated twice")
    o = stim_order(len(stim))
    stim, grp = stim[o].astype(np.int32), grp[o].astype(np.int32)
    p = model.neuron
    c = coefficients(p, [r for _, r in groups], t_ms)
    if np.any(np.diff(model.pre) < 0):
        raise ValueError("connections must be sorted by presynaptic neuron")
    ptr = np.searchsorted(model.pre, np.arange(model.n + 1)).astype(np.int64)
    post = np.ascontiguousarray(model.post, dtype=np.int32)
    w = np.ascontiguousarray(model.w, dtype=np.float64) * (p.w_syn * 0.001)
    if not p.filter:
        w = w * (p.tau / p.t_mbr)
    rng = np.random.RandomState(seed)
    left = np.empty(0)
    counts = np.zeros((trials, model.n), dtype=np.int32)
    awake = ctypes.c_int32()
    for t in range(trials):
        need = len(stim) * c.steps + 1000
        u = np.concatenate([left, rng.rand(max(0, need - len(left)))])
        used = f(ctypes.byref(c), model.n, ptr.ctypes.data, post.ctypes.data, w.ctypes.data, len(stim),
                 stim.ctypes.data, grp.ctypes.data, u.ctypes.data, len(u), seed * 100003 + t, counts[t].ctypes.data, ctypes.byref(awake))
        if used < 0:
            raise RuntimeError("ran out of random numbers")
        left = u[used:]
    return counts


def normals(seed, m):
    """The kernel's normal random numbers, for the tests."""
    x = np.empty(-(-m // 256) * 256, dtype=np.float32)
    kernel()[1](seed, len(x), x.ctypes.data)
    return x[:m].astype(float)
