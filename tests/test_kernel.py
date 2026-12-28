"""Sanity check 1: the experiment code gives exactly the spikes of the authors' Brian2 code with the same seed."""
import json, subprocess, sys

import numpy as np
import pandas as pd
import pytest

from fbs import battery, damage, data, sim

SCRIPT = data.ROOT / "scripts/run_condition.py"


def brian_counts(tmp_path, *args, trials=2, t_ms=300, conn=None):
    """Spike counts from the authors' model.py, through run_condition.py."""
    code = f"import sys, runpy, pathlib; sys.argv = sys.argv[1:]; runpy.run_path(sys.argv[0], run_name='__main__')"
    if conn is not None:  # the same script on another connection table
        code = ("import sys, runpy; sys.path.insert(0, %r); import model; f = model.create_model; "
                "model.create_model = lambda c, _, p: f(c, %r, p); sys.argv = sys.argv[1:]; "
                "runpy.run_path(sys.argv[0], run_name='__main__')" % (str(data.SHIU), str(conn)))
    subprocess.run([sys.executable, "-c", code, str(SCRIPT), "--name", "x", "--trials", str(trials), "--t-ms", str(t_ms),
                    "--out", str(tmp_path), *args], check=True, capture_output=True)
    d = pd.read_parquet(tmp_path / "x.parquet")
    c = np.zeros((trials, len(data.ids())), int)
    c[d.trial, pd.Index(data.ids()).get_indexer(d.flywire_id)] = d.spikes
    return c


@pytest.fixture(scope="module")
def full():
    return data.full_model()


def test_two_stimuli_match_brian(full, tmp_path):
    a = brian_counts(tmp_path, "--exc", "neu_sugar", "--rate", "100", "--exc2", "neu_bitter", "--rate2", "100", "--seed", "7")
    s = data.stimuli()
    b = sim.run(full, [(s["neu_sugar"], 100), (s["neu_bitter"], 100)], 7, 2, 300)
    assert a.sum() > 1000
    np.testing.assert_array_equal(a, b)


def test_damaged_network_matches_brian(full, tmp_path):
    """A network with dead neurons, rescaled input, switched signs and uneven weights."""
    m = damage.apply(full, [dict(kind="dead", fraction=0.05, draw=1), dict(kind="rescale"),
                            dict(kind="flip", fraction=0.01, draw=1), dict(kind="weight_noise", cv=0.25, draw=1)],
                     battery.protected())
    conn = tmp_path / "damaged.parquet"
    pd.DataFrame({"Presynaptic_Index": m.pre, "Postsynaptic_Index": m.post, "Excitatory x Connectivity": m.w}).to_parquet(conn)
    a = brian_counts(tmp_path, "--exc", "neu_JON_CE", "--rate", "100", "--seed", "8", conn=conn)
    b = sim.run(m, [(data.stimuli()["neu_JON_CE"], 100)], 8, 2, 300)
    assert a.sum() > 1000
    np.testing.assert_array_equal(a, b)
