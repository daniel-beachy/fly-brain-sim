# Sanity checks

Written by `scripts/write_checks.py` from the result files. The checks are defined in [docs/PLAN.md](../docs/PLAN.md).

## 1. Same code, same answer: **pass**

The experiments run on a compiled kernel (`fbs/kernel.cpp`), not on Brian2. Over the 27 reproduction conditions, 810 trials and 7,282,329 spikes, 0 trials differ from the authors' code in the spike count of any neuron ([table](cloud/kernel_vs_brian.csv)). Median time per trial: 0.06 s against 6.6 s. `tests/test_kernel.py` repeats this on a short run and on a damaged network.

## 2. Level 0 is the full model: tested

`tests/test_damage.py` checks for every kind of damage that level 0 leaves every connection and every number as it was.

## 3. Cloud matches Mac and authors: **pass**

Over the 5 conditions with published spike files, the largest MN9 difference from the authors is 1.4 standard errors and the lowest correlation over neurons is 0.999. MN9 differs from the Mac run by at most 0.00 Hz. Details: [cloud_repro.md](cloud_repro.md).

## 4. Weight per synapse, down and up 20%: **pass**

MN9 at sugar 100 Hz, against `flylite`'s figures. Within 0.1 of the full rate counts as a match.

| Weight | Ours, 30 trials (Hz) | `flylite`, 3 trials (Hz) |
|---|---|---|
| x 0.8 | 34.2 | 35.7 |
| x 1 | 68.7 | 68.3 |
| x 1.2 | 77.7 | 81.0 |

## 5. Positive control, shuffled connections: **pass**

Every neuron keeps its number of connections, but who is connected to whom is random. Every behavior should be lost.

| Behavior | Draw 1 | Draw 2 | Draw 3 |
|---|---|---|---|
| sugar | 0.00 | 0.00 | 0.00 |
| bitter | not measurable | not measurable | not measurable |
| water | 0.00 | 0.00 | 0.00 |
| grooming | 0.00 | 0.00 | 0.00 |

## 6. Against `flylite`: **all within 0.1**

Sugar feeding score (full model = 1) after removing weak or random connections, quiet brain. `flylite`'s k keeps connections with *more than* k synapses. It ran 3 trials, so its own scores carry an error of several hundredths.

| Connections kept | Share | Ours, 3 trials | Ours, 30 trials | `flylite` | Difference (30 trials) |
|---|---|---|---|---|---|
| More than 1 synapses | 50.3% | 1.07 | 0.98 | 1.04 | -0.06 |
| More than 2 synapses | 32.5% | 1.09 | 0.98 | 1.04 | -0.05 |
| More than 3 synapses | 23.3% | 0.98 | 0.93 | 0.90 | +0.03 |
| More than 5 synapses | 14.1% | 0.99 | 0.89 | 0.95 | -0.06 |
| More than 10 synapses | 6.1% | 0.79 | 0.80 | 0.79 | +0.02 |
| More than 20 synapses | 2.2% | 0.22 | 0.15 | 0.11 | +0.04 |
| Random 50% (mean of 3 draws) | 50.0% | 0.01 | 0.01 | 0.09 | -0.07 |
| Grooming, more than 2 synapses | 32.5% | 0.62 | 0.62 | 0.55 | +0.07 |

## 7. Spread

Every score in `results/E*/curves.csv` has a 95% interval from resampling trials, and random damage lists its 3 draws separately.

## 8. Background activity: **pass**

With noise the kernel and Brian2 draw different random numbers, so this compares averages. Each column gives the mean, the spread between runs and (in brackets) the number of runs. `flylite` published one run per level ([table](noise_check.csv)). The last column is the p value of a rank test between kernel and Brian2 runs; above 0.01 counts as a match. At 2.5 mV the whole network starts firing at a random moment, or not at all within 300 ms, so single runs differ a lot there.

| Noise | Quantity | Kernel | Brian2 | `flylite` | p |
|---|---|---|---|---|---|
| 2.5 mV, 300 ms | Mean rate (Hz) | 1.196 ± 1.159 (90) | 1.018 ± 1.229 (9) | 0.024 | 0.64 |
| 2.5 mV, 300 ms | Share of neurons that fired | 0.056 ± 0.037 (90) | 0.048 ± 0.040 (9) | 0.007 | 0.56 |
| 3 mV, 300 ms | Mean rate (Hz) | 3.362 ± 0.346 (90) | 3.325 ± 0.341 (27) |  | 0.62 |
| 3 mV, 300 ms | Share of neurons that fired | 0.146 ± 0.002 (90) | 0.146 ± 0.002 (27) |  | 0.77 |
| 3 mV, 1000 ms, sugar 100 Hz | Mean rate (Hz) | 4.093 ± 0.106 (90) | 4.074 ± 0.098 (27) |  | 0.26 |
| 3 mV, 1000 ms, sugar 100 Hz | Share of neurons that fired | 0.268 ± 0.002 (90) | 0.268 ± 0.002 (27) |  | 0.98 |
| 3 mV, 1000 ms, sugar 100 Hz | MN9 (Hz) | 31.122 ± 7.256 (90) | 32.519 ± 6.835 (27) |  | 0.29 |
| 3.5 mV, 300 ms | Mean rate (Hz) | 4.300 ± 0.148 (90) | 4.331 ± 0.169 (9) | 4.295 | 0.41 |
| 3.5 mV, 300 ms | Share of neurons that fired | 0.259 ± 0.002 (90) | 0.258 ± 0.002 (9) | 0.256 | 0.28 |

**Locking.** In some damaged networks MN9 fires strongly (above 60 Hz) without any stimulus. With 5% of the connections switched (draw 1), 3 mV of noise and no stimulus, it does so in 16 of 30 kernel trials and in 3 of 12 Brian2 trials (p = 0.17), so it belongs to the model and not to the kernel.
