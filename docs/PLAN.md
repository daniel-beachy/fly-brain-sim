# Plan

**Question:** how crude can a whole-brain emulation of the fruit fly get before it stops behaving like the full model? The full model is Shiu et al. (Nature 2024), run unchanged on the FlyWire v630 connectome (127,400 neurons, 14.7 million connections). Every experiment damages or simplifies one thing, re-runs the same set of behaviors, and records the point where the behavior stops matching.

**Status (2026-12-20):** the sugar-feeding result is reproduced on the Mac ([REPRODUCTION.md](REPRODUCTION.md)). Dan approved this plan's direction on 2026-12-20. The work below runs in the cloud from 2026-12-26 to 2027-01-02, with no input from Dan. How to run it there: [CLOUD.md](CLOUD.md).

**Update (2026-12-28):** the experiments are done and written up in [RESULTS.md](RESULTS.md); progress is in [cruise-log.md](cruise-log.md). Where the work differs from this plan (own simulator, 9 draws and 27 near the break points, how noisy runs are scored), the reasons are under "For the owner" there.

## Decisions (Dan, 2026-12-20)

1. **What it becomes:** an interactive page with a slider per kind of damage, showing how each behavior holds up, built on precomputed results (no simulation in the browser). A short written summary sits on the same page.
2. **What to damage first:** what `flylite` (An, bioRxiv 2026) did not test: coarser connection strengths, simpler neurons, dead neurons, connections switched between exciting and inhibiting, and errors like those in a connectome reconstruction. A few of `flylite`'s own tests are repeated as a check.
3. **Behaviors:** four: sugar feeding, bitter blocking feeding, water feeding, antennal grooming.
4. **Brain state:** a quiet brain first (as in the paper), then the key tests again with background activity.
5. **Repo:** public on GitHub, with a lossless 44 MB copy of the v630 connection table, so cloud runs need no download from other people's repos.

## The behavior battery

Every model variant runs this battery. Each line is one stimulus condition; 10 trials of 1 s each unless a milestone says otherwise. "Full" means the unmodified model with the same seeds.

| Behavior | Stimulus | Readout | Score (full model = 1) |
|---|---|---|---|
| Sugar feeding | 21 sugar taste neurons at 100 Hz | MN9 rate (proboscis motor neuron) | MN9 / full MN9 |
| Sugar sensitivity | sugar at 40, 60 and 200 Hz | MN9 rate at each | reported as a curve; not scored |
| Bitter blocking | sugar 100 Hz plus 21 bitter neurons at 100 Hz | suppression = 1 − MN9(sugar+bitter) / MN9(sugar) | suppression / full suppression (full is about 0.93) |
| Water feeding | 18 water neurons (rate chosen in C2) | MN9 rate | MN9 / full MN9 |
| Grooming | 70 JON-CE neurons at 100 Hz, and separately 60 JON-F neurons at 100 Hz | aBN1 rate | (aBN1 JON-CE − aBN1 JON-F) / the same for full (full is about 25 Hz) |
| Whole-brain match (secondary) | sugar 100 Hz | rates of every neuron active in the full model | Pearson correlation with full |

That is 8 conditions per variant (the whole-brain match reuses the sugar 100 Hz run), about 5 minutes of computing per variant in one process. Water at 140 Hz gives only 3.4 Hz in MN9 in the full model, too little to score: C2 picks the water rate.

## What counts as a result

- For each kind of damage, and each behavior, a curve of score against damage level, with the spread over trials and over random draws of the damage.
- **Two break points per curve:** "drifts" is the first level where the score leaves 0.8 to 1.25, and "lost" is the first level where it falls below 0.2 (or rises above 5). A break point counts only if the 95% interval of the score is also outside the band, and it holds for at least 2 of 3 random draws.
- **The headline** is the table of break points: which kind of damage the model tolerates most, and which behavior fails first. A behavior that never breaks over the tested range is a result too ("survives up to X").
- Every number on the page links back to a results file in `results/`, made by a script in `scripts/`.

## Experiments

Levels are starting points; a run may add levels where a curve changes fast. Random damage uses 3 draws per level (seeds in the run config). Stimulated neurons and readout neurons are never removed or changed, so a break means the circuit between them failed.

| Id | Damage | Levels | Why it is interesting |
|---|---|---|---|
| E1 | **Dead neurons:** remove a random fraction of neurons (both their incoming and outgoing connections) | 0.5, 1, 2, 5, 10, 20, 35, 50% | Neuron loss, as in ageing or injury; `flylite` removed connections, never whole neurons |
| E2 | **Sign flips:** switch a random fraction of connections between exciting and inhibiting | 0.1, 0.5, 1, 2, 5, 10, 25% | Neurotransmitter identity is predicted by a classifier with errors; how much does a wrong guess cost? |
| E2b | **Transmitter flips by neuron:** switch the sign of every outgoing connection of a random fraction of neurons | 0.1, 0.5, 1, 2, 5, 10% | The realistic version of E2: a whole neuron's transmitter is misclassified |
| E3 | **Coarser strengths:** round each connection's synapse count into fewer levels, keeping the total weight per neuron | 16, 8, 4, 2 levels (log-spaced), then 1 (sign only) | How much detail of the connectome's weights does behavior need? |
| E4 | **Reconstruction errors:** (a) drop each single synapse with probability p; (b) multiply each weight by random noise | (a) p = 0.05, 0.1, 0.2, 0.3, 0.5; (b) noise of 10, 25, 50, 100% | Real connectomes miss synapses and miscount them; (a) is not the same as `flylite`'s edge removal |
| E5 | **Simpler neurons:** remove one feature at a time: synaptic delay, refractory period, the synaptic filter (input jumps straight into voltage); and a coarser time step | delay 0; refractory 0; filter off; time step 0.1 (default), 0.2, 0.5, 1 ms | Each is a cost a cheaper simulator would cut |
| E6 | **Parameter changes the authors didn't test:** membrane time constant, threshold, delay, refractory period | ×0.5, ×0.75, ×1.25, ×1.5 each | Sensitivity of the model to its own assumed numbers |
| E7 | **Background activity:** add noise to every neuron (as `flylite`: σ about 3 mV, calibrated in C9) and repeat E1 to E4 at the levels around each break point | as found | A real brain is never quiet; `flylite` found noise makes the model more fragile |

For E1, E4a and E3 (which lower the total input some neurons get), also run a **rescaled** version that keeps each neuron's total input weight, so "less drive" can be told apart from "wrong wiring".

## Sanity checks

These go in `results/checks.md` as they are done; a failed check stops the experiment that depends on it.

1. **Same code, same answer:** the experiment code with no damage gives spike counts identical to `scripts/run_condition.py` with the same seed (exact equality on the same machine).
2. **Level 0 is the full model** for every kind of damage.
3. **Cloud matches Mac:** C1's reproduction agrees with the Mac and with the authors' spike files as well as the Mac run did (MN9 within 2 standard errors; correlation over neurons 0.999 or more).
4. **The authors' own robustness test:** weight per synapse ×0.8 and ×1.2 give MN9 near 35.7 and 81.0 Hz at sugar 100 Hz (`flylite`'s figures for the full model).
5. **A positive control:** a degree-preserving shuffle of the connections (`flylite`'s `dp`) should lose every behavior (`flylite`: score 0). If it doesn't, the battery can't detect failure.
6. **`flylite` comparison** (C3), quiet brain, sugar 100 Hz, 3 trials as they did, then 10: keeping only connections with 10 or more synapses (6.1% of connections) gives a score near 0.79; 20 or more (2.2%) near 0.11; removing 50% of connections at random near 0.09; grooming specificity at "2 or more synapses" near 14.7 / 26.7 = 0.55. Agreement within 0.1 counts as a match; a bigger gap is reported, not hidden.
7. **Spread:** every scored point reports its 95% interval; random damage reports all 3 draws.

## The page

Static site in `site/`, published with GitHub Pages from `main`. Plain words for a curious reader who isn't a neuroscientist.

- Top: one paragraph on what the model is and what was done, and the headline table of break points.
- One panel per kind of damage: a slider steps through the levels; four meters show each behavior's score (full = 1) with its interval; a small curve shows the whole range, with the break points marked.
- A short "how this was done" section and credits (Shiu et al., FlyWire, `flylite`), with the non-commercial terms of the data.
- Data comes from one `site/data/results.json` written by `scripts/build_site_data.py`. FlyWire IDs stay strings.
- Checked in headless Chromium at 390 px and 1280 px wide, light and dark, before it is published.

## Cruise queue

One item at a time, in order. C2, C4, C5, C7 and C9 take two runs each, logged as C2a, C2b and so on: for C2, (a) model builder, battery and tests, (b) water rate and the full-model reference; for the others, split the variants in half. A run takes the first item not marked done in [cruise-log.md](cruise-log.md), follows [CLOUD.md](CLOUD.md), and logs the result. An item that fails twice is marked blocked, and the run moves to the next item that doesn't depend on it. Commit and push after every meaningful step.

| Id | Item | Done when |
|---|---|---|
| C0 | **Cloud setup:** `pixi install`, then `scripts/check_setup.py`. Record install time, build time, time per trial, peak memory and the machine in CLOUD.md under "Measured in the cloud". | `check_setup.py` prints PASS in the cloud, and the measurements are committed. |
| C1 | **Reproduce the sugar result in the cloud:** all 27 conditions of `config/repro_runs.txt`, 30 trials, 3 processes at a time; then `compare_repro.py`. Write `results/cloud_repro.md`: cloud against Mac against authors. | Sanity check 3 passes. If it fails, find out why before anything else (versions, compiler, seeds). |
| C2 | **Experiment code:** a package `fbs/` with a model builder that takes a list of damage steps (copying the authors' `create_model`, never editing `third_party/`), the battery runner, the scores, and a results format (one parquet per variant plus a JSON summary). Choose the water rate (full-model MN9 of 15 Hz or more, from 100 to 300 Hz). If none reaches 15 Hz, use the best one, say so in the results, and carry on. Run the full-model battery at 30 trials as the reference. Tests in `tests/` with `pytest`. | Sanity checks 1 and 2 pass as tests; `results/battery_full.json` committed. |
| C3 | **`flylite` check and positive control:** edge removal by strength and at random, and the degree-preserving shuffle. | Sanity checks 4, 5 and 6 recorded in `results/checks.md`. If check 1, 2, 3 or 5 fails, stop the experiments and find out why. If 4 or 6 fails, record it and continue. |
| C4 | **E1 dead neurons**, plus the rescaled version. | Curves and break points in `results/E1/`. |
| C5 | **E2 and E2b sign flips.** | `results/E2/`. |
| C6 | **E3 coarser strengths**, plus rescaled. | `results/E3/`. |
| C7 | **E4 reconstruction errors**, plus rescaled for E4a. | `results/E4/`. |
| C8 | **E5 simpler neurons and E6 parameters.** | `results/E5/`, `results/E6/`. |
| C9 | **E7 background activity:** calibrate the noise so the quiet full model's spontaneous rates match `flylite`'s noisy state, re-run the full battery, then E1 to E4 near their break points. | `results/E7/`, with the noisy full battery as its reference. |
| C10 | **Analysis:** `scripts/analyze.py` builds the break-point table and the curves from all results; `docs/RESULTS.md` says in plain words what was found, how sure, and what it does not show. | Every number in RESULTS.md comes from a file the script writes; checks.md is complete; a fresh subagent reads RESULTS.md alone and lists every claim the tables don't support, and those are fixed. |
| C11 | **The page:** `site/` and `scripts/build_site_data.py`, published with GitHub Pages. Write the Pages workflow too (`.github/workflows/pages.yml`); Pages is already on. | Live link works; screenshots at both widths and both themes look right; README links it. |
| C12 | **Extra, if usage is left:** more draws where break points are close calls; the sugar curve (40, 60, 200 Hz) under each damage at its break point; a summary of which neuron types the dead-neuron runs hit hardest. | Each extra adds its own results folder and a line in RESULTS.md. |

Things a cloud run must not do: edit `third_party/` (rebuild it with `scripts/make_third_party.py` only on a machine that can reach GitHub), add data over 50 MB to git, run more than 3 simulations at once, or change the decisions above. The vault note is updated from the Mac after Jan 2.
