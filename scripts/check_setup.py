"""Quick check that this machine can run the model: data copy intact, model builds, sugar drives MN9.

  pixi run python scripts/check_setup.py

Runs the 100 Hz sugar condition for 3 trials (15 s once compiled, about a minute the first time; up to 3 GB of memory) and prints PASS or FAIL.
On the Mac where the reproduction was done this gave MN9 = 66.3 Hz over these 3 trials (66.6 over 30) and 352 neurons at 1 Hz or more.
"""
import hashlib, json, shutil, subprocess, sys, tempfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def main():
    bad = []
    for line in (ROOT / "config/third_party.sha256").read_text().split("\n"):
        if line:
            h, rel = line.split("  ", 1)
            p = ROOT / rel
            if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest() != h:
                bad.append(rel)
    print("data copy:", "intact" if not bad else f"{len(bad)} files missing or changed: {bad[:5]}")

    out = Path(tempfile.mkdtemp())
    r = subprocess.run([sys.executable, str(ROOT / "scripts/run_condition.py"), "--name", "check",
                        "--rate", "100", "--seed", "101", "--trials", "3", "--out", str(out)],
                       capture_output=True, text=True)
    if r.returncode:
        print(r.stdout[-2000:], r.stderr[-4000:])
        print("FAIL: the model did not run")
        sys.exit(1)
    meta = json.loads((out / "check.json").read_text())
    d = pd.read_parquet(out / "check.parquet")
    mn9 = int(json.loads((ROOT / "config/stimuli.json").read_text())["id_mn9"])
    rate = d[d.flywire_id == mn9].spikes.sum() / 3
    active = d.groupby("flywire_id").spikes.sum().div(3).ge(1).sum()
    print(f"MN9 {rate:.1f} Hz (expect 58 to 76), {active} neurons at 1 Hz or more (Mac gave 352)")
    print(f"build {meta['build_s']} s, trials {meta['trial_s']} s, peak memory {meta['peak_rss_gb']} GB")
    print(f"brian2 {meta['brian2']}, numpy {meta['numpy']}, {meta['machine']}")
    shutil.rmtree(out)
    ok = not bad and 58 <= rate <= 76
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
