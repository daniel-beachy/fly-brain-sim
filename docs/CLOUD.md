# Running in the cloud

For a run on a Linux machine with no Mac and no one to ask. Written for the cloud machines Claude's scheduled tasks use: 4 vCPU, 16 GB of memory, 30 GB of disk. What to work on: the cruise queue in [PLAN.md](PLAN.md), and the log in [cruise-log.md](cruise-log.md).

**Status (2026-12-21):** C0 ran setup A on a cloud machine and `check_setup.py` passed with the same numbers as the Mac; see "Measured in the cloud" below. Everything else here was measured on the Mac.

## What can and can't be reached

From a cloud test on 2026-12-19: other people's GitHub repos and their releases are blocked (403), so the repo carries everything the model needs in `third_party/`. codex.flywire.ai, doi.org and nature.com answered. On 2026-12-21 (C0) conda.anaconda.org, pypi.org and pixi.sh answered, and the pixi installer's download from pixi's own GitHub releases went through.

## Setup

Try A; if its first command fails, use B. Both give the same versions and the same result on the Mac.

**A. pixi** (installs Python and a C++ compiler from conda-forge, so nothing else is needed):

```bash
curl -fsSL https://pixi.sh/install.sh | bash   # downloads from pixi's GitHub releases; worked in the cloud on 2026-12-21
export PATH="$HOME/.pixi/bin:$PATH"
pixi install                                    # 21 s in the cloud; .pixi/ takes 2.4 GB on Linux
pixi run python scripts/check_setup.py
```

**B. pip** (needs Python 3.11 or newer and a C++ compiler, `g++ --version`):

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements-cloud.txt           # 25 s on the Mac
python scripts/check_setup.py
```

With B, replace `pixi run python` by `python` in every command in this repo. If neither works, log the error in cruise-log.md and mark C0 blocked.

`check_setup.py` checks the data copy against `config/third_party.sha256`, runs 3 trials of sugar at 100 Hz, and prints PASS or FAIL. On the Mac: MN9 66.3 Hz, 352 neurons at 1 Hz or more. The cloud should give MN9 within 58 to 76 Hz; exact equality with the Mac isn't expected across machines.

If Brian2 fails to import with `ndarray has no attribute ptp`, numpy is 2.3 or newer: it must stay below 2.3.

## Measured in the cloud

C0, 2026-12-21, one scheduled cloud run.

| | Cloud |
|---|---|
| Machine | 4 vCPU (Intel Xeon @ 2.10 GHz), 15.7 GB of memory, no swap; Linux 6.18, glibc 2.39 |
| Network | conda.anaconda.org, pypi.org and pixi.sh answered (HTTP 206, about 0.1 to 0.2 s); the pixi installer's GitHub release download worked |
| Setup that worked | **A (pixi 0.87.0)**, first try; B was not needed and not tried |
| Install | pixi installer 4 s; `pixi install` 21 s; `.pixi/` is 2.4 GB |
| Versions | Python 3.11.18, numpy 2.2.6, brian2 2.9.0, g++ from the pixi environment (GCC 15.3) |
| `check_setup.py`, first run | **PASS**: MN9 66.3 Hz, 352 neurons at 1 Hz or more (identical to the Mac). 89 s in all |
| Build the network | 7.9 s the first time, 1.1 s after |
| First trial on a new machine | 64 s (about 58 s of C++ compile, cached after) |
| One trial of 1 simulated second | 5.5 to 5.8 s alone (Mac 3.1 s: about 1.8 times slower) |
| Peak memory per process | 1.51 GB first run, 1.21 GB warm |
| `check_setup.py`, second run | PASS, same numbers, 21 s in all |

Trials ran one process at a time; running 3 at once was not measured here (C1 will show it). At 5.6 s a trial, expect a battery (80 trials) to take about 8 minutes per process, so roughly 20 batteries an hour with 3 processes, half the Mac estimate above.

No setup step was wrong on Linux. The only differences from the Mac: the environment is twice as large on disk, and the pixi installer edits `~/.bashrc`, so in a non-interactive shell the `export PATH` line is needed.

## Where the data is

Everything is in `third_party/`, copied from pinned commits (see [third_party/NOTICE.md](../third_party/NOTICE.md)). Never edit it.

| File | What |
|---|---|
| `third_party/shiu2024/model.py` | The authors' model code, unchanged (MIT) |
| `third_party/shiu2024/2023_03_23_completeness_630_final.csv` | The 127,400 neurons, in model order; the index is the FlyWire ID |
| `third_party/shiu2024/connectivity_630_compact.parquet` | The 14,687,178 connections: presynaptic index, postsynaptic index, signed synapse count. Same values as the authors' 87 MB file, 44 MB |
| `third_party/shiu2024/results/example/` | The authors' own spike files, for comparison |
| `third_party/flylite/` | `flylite`'s code and result tables (MIT), for the comparison in C3 |
| `config/stimuli.json` | Which neurons each stimulus drives and which neurons are read out; FlyWire IDs as strings |

FlyWire IDs are larger than 2^53: keep them as strings in JSON and JavaScript, and as int64 in pandas.

## How long it takes and how much memory

Measured on the Mac (M1 Pro). The cloud is about 1.8 times slower (C0).

| | Mac |
|---|---|
| Build the network | 1.5 to 2 s; 10 s the first time |
| First trial on a new machine | about 40 s more, compiling the C++ code once (cached after) |
| One trial of 1 simulated second | 3.1 s alone, 3.3 s with two at once |
| Peak memory per process | 1.2 to 1.6 GB with the compact data (2.9 GB with the authors' original file) |
| One battery (8 conditions × 10 trials) | about 5 minutes per process |

**Does it fit in 16 GB?** Yes, easily: memory is not the limit. CPU is: run at most 3 simulations at once on 4 vCPU, leaving one core for the agent. Expected throughput is about 20 batteries an hour with 3 at once (from C0's single-process timing; C1 will measure it).

Disk: about 0.1 GB of repo, 2.4 GB of environment on Linux (1.2 GB on the Mac), and results of a few MB per experiment.

## Running

One condition (writes a parquet of spike counts and a JSON of settings and timings; skips a condition whose JSON already exists, so a cut-off run can be restarted):

```bash
pixi run python scripts/run_condition.py --name sugar_100 --rate 100 --seed 101 --trials 10 --out results/raw/test
```

Many conditions, 3 at a time, one set of arguments per line in a file:

```bash
xargs -P 3 -L 1 pixi run python scripts/run_condition.py --trials 30 --out results/raw/repro < config/repro_runs.txt
```

Run long batches in the background with a log (`> results/raw/batch.log 2>&1 &`) and check the log instead of waiting in the foreground. Commit results tables and summaries, not `results/raw/` (git-ignored); if a raw file is needed later, keep it under 5 MB and put it in `results/`.

**The experiments don't use Brian2** (from C2 on). `fbs/kernel.cpp` does the same calculation about 70 times faster: about 0.08 s a trial for a quiet brain, so a battery of 8 conditions at 30 trials takes about 20 s, not 20 minutes. It needs a C++ compiler (`g++`), which it calls once per machine. The estimates above are for Brian2.

## Testing

- `pixi run python scripts/check_setup.py`: the machine can run the model.
- `pixi run python scripts/compare_repro.py`: after the reproduction batch, compares with the authors' spike files (C1).
- `pixi run pytest`: run before every commit that changes code. `tests/test_kernel.py` compares the compiled kernel with Brian2 and takes most of the time (about a minute and a half on a new machine, for the compiling).

## Rules for a run

- Commit and push after every meaningful step; a run can be cut off at any time.
- Never edit `third_party/`. Experiment code copies what it needs from `model.py` into `fbs/`.
- No data file over 50 MB in git; no new downloads from GitHub.
- Write a line in `docs/cruise-log.md` at the start (a lock) and at the end of each run, in the format the log's header gives.
- Keep the decisions in PLAN.md. If an experiment can't be done as written, do the closest version, say so in the results, and move on.
