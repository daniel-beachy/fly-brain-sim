# Fly Brain Sim: instructions for agents

Runs the published whole-brain fruit fly model (Shiu et al., Nature 2024), degrades it step by step, and measures when its behavior stops matching the full model.

- **Project note (on Dan's Mac):** `/Users/dbeachy/Library/Mobile Documents/iCloud~md~obsidian/Documents/obsidian-vault/70 Claude/AI Projects/Fly Brain Sim.md`. Rules for it are in `AI Projects Playbook.md` in the same folder.
- **Plan and work queue:** `docs/PLAN.md` (Dan's decisions, experiments, sanity checks, and the cruise queue). Cloud runs: `docs/CLOUD.md` and `docs/cruise-log.md`.

## Setup

1. `pixi install` (or the pip route in `docs/CLOUD.md`), then `pixi run python scripts/check_setup.py`.
2. The authors' code and the connectome are in `third_party/` (see its `NOTICE.md`). Never edit it. It is rebuilt only by `scripts/fetch_vendor.sh` (clones into the git-ignored `vendor/`, needs GitHub) and `scripts/make_third_party.py`.

## Scripts

- `scripts/check_setup.py`: checks the data copy and runs 3 trials; prints PASS or FAIL.
- `scripts/run_condition.py`: one stimulus condition on the authors' unmodified `model.py`. Writes spike counts and a timing file to `results/raw/` (git-ignored). Skips a condition that is already done.
- `config/repro_runs.txt`: the reproduction conditions, one set of arguments per line. Run with `xargs -P <n> -L 1 pixi run python scripts/run_condition.py --trials 30 --out results/raw/repro < config/repro_runs.txt`.
- `scripts/compare_repro.py`: compares them with the authors' spike files and writes the small tables in `results/`.

- `scripts/compare_kernel.py`: runs the same conditions on the compiled kernel and compares every spike count.
- `scripts/run_reference.py`: the behavior battery on the undamaged model (`results/battery_full.json`). Every score is measured against it, so run it again, and every experiment too, if the battery's conditions, seeds or trials change.
- `scripts/run_experiment.py <E1 ... E8, checks>`: runs an experiment's variants, 3 at a time; skips finished ones.
- `scripts/analyze.py`, `scripts/analyze_extra.py`, `scripts/write_checks.py`, `scripts/build_site_data.py`: scores and break points (E8's extra draws count in E1, E2 and E4), sugar curves and neuron types, `results/checks.md`, and the page's data. Run them in that order after new results.
- `pixi run pytest`: before every commit that changes code.

## Experiment code (`fbs/`)

- `kernel.cpp` and `sim.py`: the simulator the experiments use. It must give the same spikes as the authors' Brian2 code; `tests/test_kernel.py` checks that. About 70 times faster than Brian2.
- `damage.py`: the kinds of damage. `experiments.py`: which levels and draws each experiment runs. `battery.py`: the stimuli and readouts. `scores.py`: scores, intervals, and when a behavior counts as drifting or lost.
- The page is `site/` (no build step). Look at it with `python3 -m http.server -d site`.

## Things that are easy to get wrong

- FlyWire IDs are larger than 2^53. Keep them as strings in JSON and JavaScript.
- `silence()` in the authors' code zeroes only a neuron's outgoing connections, though their README says incoming too.
- The authors' `results/example/sugarR.parquet` was made with 200 Hz sugar input (its stimulated neurons fire at about 197 Hz), though the code's default is now 150 Hz. Compare it with a 200 Hz run.
- numpy must stay below 2.3: Brian2 2.9 fails to import on newer releases (`ndarray.ptp` is gone).
- The raw-results archive (Edmond, doi 10.17617/3.CZODIW) sits behind a bot check. Don't try to get around it.
- One process needs about 1.5 GB of memory with the compact data (2.9 GB with the authors' original file). On 4 vCPU run at most 3 at once.
- Cloud runs can't reach other people's GitHub repos. Don't add steps that download from them.
