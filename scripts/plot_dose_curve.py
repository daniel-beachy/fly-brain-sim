"""Draw docs/dose_curve.png from results/repro_dose_curve.csv and results/repro_vs_authors.csv."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
INK, MUTED, GRID, BLUE, ORANGE = "#191919", "#666666", "#e6e6e6", "#257de0", "#f47230"
plt.rcParams.update({"font.family": "sans-serif", "font.size": 11, "text.color": INK, "axes.labelcolor": MUTED,
                     "xtick.color": MUTED, "ytick.color": MUTED})
d = pd.read_csv(ROOT / "results/repro_dose_curve.csv")
a = pd.read_csv(ROOT / "results/repro_vs_authors.csv").set_index("condition")["mn9_authors"]

fig, ax = plt.subplots(figsize=(8, 4.6), dpi=160)
ax.plot(d.sugar_hz, d.mn9_hz, color=BLUE, lw=2, marker="o", ms=6, mec="white", mew=1.2, label="Our runs", zorder=3)
ax.plot([100, 200], [a["sugar_100"], a["sugar_200"]], ls="none", marker="D", ms=11, mfc="none", mec=ORANGE, mew=2,
        label="The authors' published output", zorder=4)
ax.set(xlim=(0, 210), ylim=(0, 105), xlabel="Sugar signal: firing rate of the 21 sugar-sensing neurons (Hz)",
       ylabel="Feeding response: MN9 firing rate (Hz)")
ax.grid(axis="y", color=GRID, lw=1)
ax.set_axisbelow(True)
ax.spines[["top", "right", "left"]].set_visible(False)
ax.spines["bottom"].set_color("#cccccc")
ax.tick_params(length=0)
ax.legend(frameon=False, loc="lower right")
fig.suptitle("The simulated fly starts to eat once sugar is strong enough", x=0.01, ha="left", fontsize=14, weight="bold")
fig.tight_layout()
fig.savefig(ROOT / "docs/dose_curve.png")
