# Reproducing the sugar-feeding result

2026-12-19 · Shiu et al. (Nature 2024), run on a Mac (M1 Pro, 16 GB) with the authors' unmodified `model.py`, FlyWire version 630, Brian2 2.9.0. Each condition is 30 trials of 1 simulated second.

## The result

In a real fly, sugar on the mouthparts makes it extend its proboscis to eat. In the model, 21 sugar-sensing neurons are switched on, and the readout is MN9, a motor neuron that extends the proboscis.

### Against the authors' own output files

Their repo holds the spikes from five of their runs. The random input differs between runs, so an exact match is not expected.

| Condition | MN9, ours (Hz) | MN9, authors (Hz) | Neurons active, ours | Authors | Correlation across neurons |
|---|---|---|---|---|---|
| Sugar 200 Hz | 92.9 | 93.3 | 450 | 448 | 0.9999 |
| Sugar 100 Hz | 66.6 | 67.0 | 408 | 404 | 0.9998 |
| Sugar 100 Hz, sugar neuron ...7543 silenced | 64.9 | 63.3 | 408 | 414 | 0.999 |
| Sugar 100 Hz, sugar neuron ...4367 silenced | 68.8 | 66.9 | 393 | 402 | 1.000 |
| Sugar 100 Hz, downstream neuron ...5448 silenced | 72.0 | 71.2 | 408 | 413 | 1.000 |

- No MN9 difference is larger than 1.4 standard errors.
- The correlation leaves out the 21 stimulated neurons. The two halves of the authors' own 100 Hz run correlate at 0.999 with each other, so our runs agree with theirs as well as theirs agree with themselves.
- Most mismatches in which neurons are active come from neurons that fire only a few times in 30 trials. Among neurons firing at 1 Hz or more, the two sets overlap 99%.

### Against numbers stated in the paper

| Statement | Paper | Ours |
|---|---|---|
| Neurons active at 10 Hz sugar | 45 | 42 |
| Neurons active at 200 Hz sugar | 455 | 450 |
| MN9 at 100 Hz sugar, as a share of its maximum | roughly 80% | 72% of its 200 Hz rate |

The last row does not match well. The authors' own files also give 72% (67.0 of 93.3 Hz), so the gap is between the paper's wording and its published output, or the paper uses another definition of maximum. It is not caused by this run.

### Other circuits, checked for direction only

We have no published number for these at the same settings, so they show only that the effects go the way the paper reports.

| Condition | Readout | Rate (Hz) | Paper's finding |
|---|---|---|---|
| Sugar 100 + bitter 100 Hz | MN9 | 4.9, down from 66.6 | Bitter suppresses feeding |
| Antenna neurons JON-CE, 100 Hz | aBN1 (grooming) | 25.8 | Activates it |
| Antenna neurons JON-F, 100 Hz | aBN1 (grooming) | 0.9 | Does not activate it |
| Water 140 Hz | MN9 | 3.4 | Water also drives feeding, weakly at this level |

## What this does not show

- It shows the published model runs the same here. It does not test whether the model is right about real flies. The paper did that: 91% of 164 testable predictions held.
- The full raw output behind the paper's figures is in an archive that blocks automated downloads, so only the five runs in the repo were compared neuron by neuron.
- The model has no activity without input, no hormones or neuromodulators, and identical neurons apart from their wiring. The authors list these limits.

## Notes for later experiments

- **MN9 switches on steeply.** It is silent up to 20 Hz of sugar, reaches 5 Hz at 40, 38 Hz at 60, and then flattens. A degraded model could look fine at 100 Hz and still have lost sensitivity, so experiments should test several sugar levels. flylite tested only 100 Hz.
- **Trial noise:** at 100 Hz, MN9 varies by about 4 Hz between trials, so 10 trials pin the mean to within about 1.4 Hz (one standard error).
- **One of the authors' files is labelled ambiguously.** `sugarR.parquet` was made with 200 Hz input (its stimulated neurons fire at 197 Hz), although the code's default is now 150 Hz.

## Cost

| | Measured |
|---|---|
| Wall time per simulated second | 3.1–3.2 s alone, 3.3 s with two processes |
| Building the network | 2 s, or 11 s on the first run |
| Compiling, once per machine | about 45 s |
| Peak memory per process | 2.9 GB at most with the authors' original connection file; 1.2 to 1.6 GB with the compact copy in `third_party/` (added 2026-12-20) |
| Disk | 0.4 GB of code and data, 1.2 GB environment, under 1 MB of results |

Estimate for the cloud machine (4 CPUs, 16 GB; not tested): 3 processes at once fit comfortably, which gives roughly 200 conditions of 10 trials an hour if its cores are half as fast as the Mac's.
