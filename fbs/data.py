"""The connectome and the stimuli, as arrays."""
import json
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from .sim import Model

ROOT = Path(__file__).resolve().parents[1]
SHIU = ROOT / "third_party/shiu2024"


@lru_cache
def ids():
    """FlyWire IDs (int64) in model order."""
    return pd.read_csv(SHIU / "2023_03_23_completeness_630_final.csv", index_col=0).index.to_numpy()


@lru_cache
def stimuli():
    """Name -> model indices, from config/stimuli.json."""
    at = {int(f): i for i, f in enumerate(ids())}
    d = json.loads((ROOT / "config/stimuli.json").read_text())
    return {k: np.array([at[int(i)] for i in (v if isinstance(v, list) else [v])]) for k, v in d.items()}


def full_model():
    """The undamaged model. The order of connections within a neuron is the table's."""
    d = pd.read_parquet(SHIU / "connectivity_630_compact.parquet")
    pre = d["Presynaptic_Index"].to_numpy()
    o = np.argsort(pre, kind="stable")
    return Model(len(ids()), pre[o].astype(np.int32), d["Postsynaptic_Index"].to_numpy()[o].astype(np.int32),
                 d["Excitatory x Connectivity"].to_numpy()[o].astype(np.float64))
