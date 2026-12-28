"""Run the variants of an experiment (fbs/experiments.py), up to 3 at a time. Finished ones are skipped, so it can be restarted.

  pixi run python scripts/run_experiment.py E1            # about 20 s a variant and process
  pixi run python scripts/run_experiment.py E1 --limit 6  # only the next 6

Writes results/<experiment>/<variant>.json, and spikes per neuron to results/raw/<experiment>/ (git-ignored).
"""
import argparse, json, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fbs import battery, damage, data, sim
from fbs.experiments import EXPERIMENTS

_full = None


def _start():
    global _full
    _full = data.full_model()


def _run(exp, v):
    t = time.time()
    battery.run_variant(_full, v.name, list(v.steps), ROOT / "results" / exp, ROOT / "results/raw" / exp,
                        **(dict(trials=battery.NOISY_TRIALS, conditions=battery.NOISY, noisy=True) if exp == "E7" else {}),
                        about=dict(experiment=exp, series=v.series, level=v.level, draw=v.draw))
    return v.name, time.time() - t


def _rest(exp, v):
    """Measure the resting rate again with battery.REST_TRIALS trials in a variant that was run with fewer."""
    f = ROOT / "results" / exp / f"{v.name}.json"
    r = json.loads(f.read_text())
    old = r["readout_hz"]["rest"]
    if len(old) >= battery.REST_TRIALS:
        return v.name, 0
    t = time.time()
    got, rates = battery.run(damage.apply(_full, list(v.steps), battery.protected()), battery.NOISY_TRIALS, ["rest"])
    assert got["rest"][:len(old)] == old, f"{v.name}: the first trials should not change"
    r["readout_hz"]["rest"], r["active_1hz"]["rest"] = got["rest"], int((rates.spikes >= len(got["rest"])).sum())
    f.write_text(json.dumps(r) + "\n")
    return v.name, time.time() - t


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("experiment", choices=EXPERIMENTS)
    ap.add_argument("--jobs", type=int, default=3, choices=(1, 2, 3))
    ap.add_argument("--limit", type=int)
    ap.add_argument("--rest", action="store_true", help="E7 only: bring the resting rate of finished variants up to battery.REST_TRIALS trials")
    a = ap.parse_args()
    todo = [v for v in EXPERIMENTS[a.experiment] if not (ROOT / "results" / a.experiment / f"{v.name}.json").exists()]
    if a.rest:
        todo = EXPERIMENTS[a.experiment]
    print(f"{a.experiment}: {len(EXPERIMENTS[a.experiment])} variants, {len(todo)} to do", flush=True)
    sim.kernel()
    with ProcessPoolExecutor(a.jobs, initializer=_start) as ex:
        for f in [ex.submit(_rest if a.rest else _run, a.experiment, v) for v in todo[:a.limit]]:
            print("%s %.0f s" % f.result(), flush=True)


if __name__ == "__main__":
    main()
