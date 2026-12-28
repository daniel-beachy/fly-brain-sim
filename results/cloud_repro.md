# The sugar result, reproduced in the cloud

2026-12-28 · All 27 conditions of `config/repro_runs.txt`, 30 trials each, with the authors' unmodified `model.py` on a 4 vCPU Linux cloud machine, 3 processes at a time. The Mac run is described in [docs/REPRODUCTION.md](../docs/REPRODUCTION.md).

**Sanity check 3 passes.** The cloud run is not just close to the Mac run: the tables are the same to the last digit, down to the total number of spikes. With the same seed, both machines give the same simulation.

| Condition | MN9, cloud (Hz) | MN9, Mac (Hz) | MN9, authors (Hz) | Cloud against authors, standard errors | Correlation across neurons |
|---|---|---|---|---|---|
| Sugar 200 Hz | 92.9 | 92.9 | 93.3 | −0.3 | 1.000 |
| Sugar 100 Hz | 66.6 | 66.6 | 67.0 | −0.3 | 1.000 |
| Sugar 100 Hz, sugar neuron ...7543 silenced | 64.9 | 64.9 | 63.3 | 1.3 | 0.999 |
| Sugar 100 Hz, sugar neuron ...4367 silenced | 68.8 | 68.8 | 66.9 | 1.4 | 1.000 |
| Sugar 100 Hz, downstream neuron ...5448 silenced | 72.0 | 72.0 | 71.2 | 0.7 | 1.000 |

- The curve of MN9 against sugar level (20 levels) and the other circuits (bitter, water, grooming) also equal the Mac's.
- **Cost:** 6.8 s a trial (median) with 3 processes at once, against 5.6 s alone; 1.6 GB of memory at most per process; about 45 minutes in all.

Tables: [cloud/repro_vs_authors.csv](cloud/repro_vs_authors.csv), [cloud/repro_dose_curve.csv](cloud/repro_dose_curve.csv), [cloud/repro_summary.json](cloud/repro_summary.json). Made by `scripts/compare_repro.py --out results/cloud`.
