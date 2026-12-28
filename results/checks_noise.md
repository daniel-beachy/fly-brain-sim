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
