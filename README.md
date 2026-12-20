# Fly Brain Sim

Run the published whole-brain model of the fruit fly, make it cruder step by step, and measure when its behavior stops matching the full model.

**Status (2026-12-19):** the first result is reproduced. The experiments are not designed yet.

## What has been done

The model by Shiu et al. (Nature 2024) simulates 127,400 neurons and 14.7 million connections from the FlyWire connectome. Their sugar-feeding result is reproduced here with their unmodified model code: at the two sugar levels they published output for, the proboscis motor neuron MN9 fires within 0.5 Hz of their runs. Details, limits and cost: [docs/REPRODUCTION.md](docs/REPRODUCTION.md).

![Sugar input against MN9 firing](docs/dose_curve.png)

## Run it

```bash
pixi install
./scripts/fetch_vendor.sh
xargs -P 2 -L 1 pixi run python scripts/run_condition.py --trials 30 --out results/raw/repro < config/repro_runs.txt
pixi run python scripts/compare_repro.py
pixi run python scripts/plot_dose_curve.py
```

Each process needs about 3 GB of memory. The 27 conditions take about 25 minutes, two at a time, on an M1 Pro.

## Credit and licences

- **Model:** Shiu, P. K. et al. A Drosophila computational brain model reveals sensorimotor processing. *Nature* 634, 210–219 (2024). Code: [philshiu/Drosophila_brain_model](https://github.com/philshiu/Drosophila_brain_model), MIT.
- **Connectome:** FlyWire; Dorkenwald et al. (2024) and Schlegel et al. (2024), *Nature*. FlyWire's own guidelines say CC BY-NC 4.0, while its Zenodo release of version 783 says CC BY 4.0. This project follows the stricter one: non-commercial, with credit. The connectome is downloaded from the authors' repo and not copied here.
- **Related work:** An, D. How sparse can a fly-brain model be? bioRxiv (2026), [aikian/flylite](https://github.com/aikian/flylite), MIT.
