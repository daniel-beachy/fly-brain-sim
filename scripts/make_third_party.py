"""Build third_party/ (committed) from the pinned clones in vendor/ (git-ignored).

Cloud runs can't download from other people's GitHub repos, so the repo carries a copy of what the
model needs. Everything is copied byte for byte except the connection table, which is re-encoded
smaller without changing any value the model reads. Run on a machine that can reach GitHub:

  ./scripts/fetch_vendor.sh && pixi run python scripts/make_third_party.py
"""
import hashlib, shutil, subprocess
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
V = ROOT / "vendor"
T = ROOT / "third_party"
COLS = ["Presynaptic_Index", "Postsynaptic_Index", "Excitatory x Connectivity"]


def copy(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def main():
    s, f = V / "Drosophila_brain_model", V / "flylite"
    for name in ["model.py", "utils.py", "LICENSE", "Readme.md", "figures.ipynb",
                 "2023_03_23_completeness_630_final.csv"]:
        copy(s / name, T / "shiu2024" / name)
    for p in sorted((s / "results/example").glob("*.parquet")):
        copy(p, T / "shiu2024/results/example" / p.name)
    for rel in subprocess.run(["git", "-C", str(f), "ls-files"], capture_output=True, text=True,
                              check=True).stdout.split():
        if not rel.startswith(("figures/", "colab/")):
            copy(f / rel, T / "flylite" / rel)

    # Connection table: keep the three columns the model reads, in the original row order, as
    # int32/int32/int16. The dropped columns follow from these (IDs from the neuron list's order,
    # Connectivity and Excitatory from the signed weight), checked here before writing.
    c = pd.read_parquet(s / "2023_03_23_connectivity_630_final.parquet")
    ids = pd.read_csv(s / "2023_03_23_completeness_630_final.csv", index_col=0).index.to_numpy()
    w = c["Excitatory x Connectivity"].to_numpy()
    assert (ids[c.Presynaptic_Index] == c.Presynaptic_ID).all()
    assert (ids[c.Postsynaptic_Index] == c.Postsynaptic_ID).all()
    assert (w == c.Connectivity * c.Excitatory).all() and np.abs(w).max() < 2**15
    d = pd.DataFrame({COLS[0]: c[COLS[0]].astype("int32"), COLS[1]: c[COLS[1]].astype("int32"),
                      COLS[2]: w.astype("int16")})
    out = T / "shiu2024/connectivity_630_compact.parquet"
    d.to_parquet(out, index=False, compression="zstd", compression_level=19)
    back = pd.read_parquet(out)
    assert all((back[k].to_numpy() == c[k].to_numpy()).all() for k in COLS), "copy differs"
    print(f"connections: {len(back):,} rows, {out.stat().st_size / 1e6:.1f} MB, identical values")

    lines = [f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(ROOT)}"
             for p in sorted(T.rglob("*")) if p.is_file() and p.name != "NOTICE.md"]
    (ROOT / "config/third_party.sha256").write_text("\n".join(lines) + "\n")
    print(f"{len(lines)} files, checksums in config/third_party.sha256")


if __name__ == "__main__":
    main()
