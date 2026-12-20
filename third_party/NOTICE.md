# Third-party files

Copied so that runs need no download from other people's repos. Rebuilt only by `scripts/make_third_party.py` from the pinned commits in `scripts/fetch_vendor.sh`; checksums in `config/third_party.sha256`. Don't edit these files.

## shiu2024/

From [philshiu/Drosophila_brain_model](https://github.com/philshiu/Drosophila_brain_model) at commit `91bdd1e7dcf193f3e7ca5a8933497fcef63b7960`.

- **Code** (`model.py`, `utils.py`, `figures.ipynb`, `results/example/`): MIT licence, see `shiu2024/LICENSE`. Copied unchanged.
- **Paper:** Shiu, P. K. et al. A Drosophila computational brain model reveals sensorimotor processing. *Nature* 634, 210–219 (2024). doi:10.1038/s41586-024-07763-9. CC BY 4.0.
- **Connectome data** (`2023_03_23_completeness_630_final.csv`, `connectivity_630_compact.parquet`): FlyWire, materialization version 630. Credit: Dorkenwald, S. et al. Neuronal wiring diagram of an adult brain. *Nature* 634, 124–138 (2024); Schlegel, P. et al. Whole-brain annotation and multi-connectome cell typing of Drosophila. *Nature* 634, 139–152 (2024); and the FlyWire Consortium. FlyWire's guidelines give CC BY-NC 4.0 for the data, its Zenodo release of version 783 gives CC BY 4.0; this repo follows the stricter: **non-commercial use, with credit**.
- **What was changed:** the neuron list is copied unchanged. The connection table `2023_03_23_connectivity_630_final.parquet` (86.6 MB) was reduced to `connectivity_630_compact.parquet` (44.4 MB): the three columns the model reads (`Presynaptic_Index`, `Postsynaptic_Index`, `Excitatory x Connectivity`), in the original row order, stored as int32, int32 and int16. Every value is identical to the original. The dropped columns follow from these: the FlyWire IDs from the neuron list's order, and the unsigned count and sign from the signed count.

## flylite/

From [aikian/flylite](https://github.com/aikian/flylite) at commit `cba2afaa7b722936c7682d68e2dd1c5b05e24aa5`, without its `figures/` and `colab/` folders. MIT licence, see `flylite/LICENSE`. Paper: An, D. How sparse can a fly-brain model be? bioRxiv (2026), doi:10.64898/2026.09.19.752860.
