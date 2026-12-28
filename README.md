# Fly Brain Sim

Run the published whole-brain model of the fruit fly, make it cruder step by step, and measure when its behavior stops matching the full model.

**See the results: https://daniel-beachy.github.io/fly-brain-sim/**, or read them in [docs/RESULTS.md](docs/RESULTS.md).

In short: in a quiet brain, miss 30% of all synapses and the model stops feeding, but strengthen the remaining ones to give every neuron its original input and it still feeds on sugar with half of them missing. With one neuron in ten dead, most behaviors usually still work, but water feeding in only about half of the tries. Switching connections between exciting and inhibiting does a lot of harm: 10% is enough to upset feeding. What this says about real flies, and what it doesn't, is at the end of the results.

## The starting point

The model by Shiu et al. (Nature 2024) simulates 127,400 neurons and 14.7 million connections from the FlyWire connectome. Their sugar-feeding result is reproduced here with their unmodified model code: at the two sugar levels they published output for, the proboscis motor neuron MN9 fires within 0.5 Hz of their runs. Details, limits and cost: [docs/REPRODUCTION.md](docs/REPRODUCTION.md).

![Sugar input against MN9 firing](docs/dose_curve.png)

## Run it

The experiments, on a compiled simulator that gives the same spikes as the authors' code and is about 100 times faster (needs a C++ compiler):

```bash
pixi install
pixi run pytest                                      # about a minute
pixi run python scripts/run_experiment.py E1         # E1 to E8; E7 takes over an hour, E8 half an hour, the others 1 to 15 minutes
pixi run python scripts/analyze.py                   # scores, break points, tables
pixi run python scripts/analyze_extra.py             # more draws, sugar curves, neuron types
pixi run python scripts/build_site_data.py           # data for the page in site/
```

The reproduction of the sugar result, on the authors' unmodified code:

```bash
pixi install
pixi run python scripts/check_setup.py
xargs -P 2 -L 1 pixi run python scripts/run_condition.py --trials 30 --out results/raw/repro < config/repro_runs.txt
pixi run python scripts/compare_repro.py
pixi run python scripts/plot_dose_curve.py
```

Each process needs about 1.5 GB of memory. The 27 conditions take about 25 minutes, two at a time, on an M1 Pro. On a machine without pixi, or in the cloud, see [docs/CLOUD.md](docs/CLOUD.md).

## Credit and licences

- **Model:** Shiu, P. K. et al. A Drosophila computational brain model reveals sensorimotor processing. *Nature* 634, 210–219 (2024). Code: [philshiu/Drosophila_brain_model](https://github.com/philshiu/Drosophila_brain_model), MIT.
- **Connectome:** FlyWire; Dorkenwald et al. (2024) and Schlegel et al. (2024), *Nature*. FlyWire's own guidelines say CC BY-NC 4.0, while its Zenodo release of version 783 says CC BY 4.0. This project follows the stricter one: non-commercial, with credit. A copy of the v630 data used by the model is in `third_party/`, with its connection table stored smaller but with identical values; [third_party/NOTICE.md](third_party/NOTICE.md) says what was copied from where.
- **Neuron classes** (`results/neuron_types/neurons.csv`, only the neurons used here): FlyWire's published classification (Dorkenwald et al. and Schlegel et al., 2024), taken from the copy in [doi 10.5281/zenodo.23427197](https://doi.org/10.5281/zenodo.23427197) (Betancourt, CC BY 4.0).
- **Related work:** An, D. How sparse can a fly-brain model be? bioRxiv (2026), [aikian/flylite](https://github.com/aikian/flylite), MIT.
