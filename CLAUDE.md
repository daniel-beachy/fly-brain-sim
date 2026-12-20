# Fly Brain Sim: instructions for agents

Runs the published whole-brain fruit fly model (Shiu et al., Nature 2024), degrades it step by step, and measures when its behavior stops matching the full model.

- **Project note (on Dan's Mac):** `/Users/dbeachy/Library/Mobile Documents/iCloud~md~obsidian/Documents/obsidian-vault/70 Claude/AI Projects/Fly Brain Sim.md`. Rules for it are in `AI Projects Playbook.md` in the same folder.
- **Plan and work queue:** `docs/PLAN.md`, once Dan has answered the opening questions. Build nothing past the first reproduction before that.

## Setup

1. `pixi install`
2. `./scripts/fetch_vendor.sh` clones the authors' code and data at pinned commits into `vendor/`. Never edit `vendor/`, never commit it.

## Scripts

- `scripts/run_condition.py`: one stimulus condition on the authors' unmodified `model.py`. Writes spike counts and a timing file to `results/raw/` (git-ignored). Skips a condition that is already done.
- `config/repro_runs.txt`: the reproduction conditions, one set of arguments per line. Run with `xargs -P <n> -L 1 pixi run python scripts/run_condition.py --trials 30 --out results/raw/repro < config/repro_runs.txt`.
- `scripts/compare_repro.py`: compares them with the authors' spike files and writes the small tables in `results/`.

## Things that are easy to get wrong

- FlyWire IDs are larger than 2^53. Keep them as strings in JSON and JavaScript.
- `silence()` in the authors' code zeroes only a neuron's outgoing connections, though their README says incoming too.
- The authors' `results/example/sugarR.parquet` was made with 200 Hz sugar input (its stimulated neurons fire at about 197 Hz), though the code's default is now 150 Hz. Compare it with a 200 Hz run.
- numpy must stay below 2.3: Brian2 2.9 fails to import on newer releases (`ndarray.ptp` is gone).
- The raw-results archive (Edmond, doi 10.17617/3.CZODIW) sits behind a bot check. Don't try to get around it.
- One process needs about 3 GB of memory.
