"""Run the variants of an experiment (fbs/experiments.py), up to 3 at a time. Finished ones are skipped, so it can be restarted.

  pixi run python scripts/run_experiment.py E1            # about 20 s a variant and process
  pixi run python scripts/run_experiment.py E1 --limit 6  # only the next 6

Writes results/<experiment>/<variant>.json, and spikes per neuron to results/raw/<experiment>/ (git-ignored).
"""
import argparse, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fbs import battery, data, sim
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


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("experiment", choices=EXPERIMENTS)
    ap.add_argument("--jobs", type=int, default=3, choices=(1, 2, 3))
    ap.add_argument("--limit", type=int)
    a = ap.parse_args()
    todo = [v for v in EXPERIMENTS[a.experiment] if not (ROOT / "results" / a.experiment / f"{v.name}.json").exists()]
    print(f"{a.experiment}: {len(EXPERIMENTS[a.experiment])} variants, {len(todo)} to do", flush=True)
    sim.kernel()
    with ProcessPoolExecutor(a.jobs, initializer=_start) as ex:
        for f in [ex.submit(_run, a.experiment, v) for v in todo[:a.limit]]:
            print("%s %.0f s" % f.result(), flush=True)


if __name__ == "__main__":
    main()
