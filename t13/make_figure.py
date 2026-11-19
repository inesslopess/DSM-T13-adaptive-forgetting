"""Figure 1 for the M8 report: windowed accuracy around the drift (mean of 10 seeds)."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

R = Path(__file__).resolve().parent / "results"
runs = pd.read_csv(R / "runs_all.csv")
panels = [
    ("agrawal_abrupt", "(a) Agrawal 0→1, abrupt — 5-rule Safe",
     [("S5_base_0.99", "Safe baseline (λ=0.99)", "#444444", "-"),
      ("S5_fixed_0.90", "fixed λ=0.90", "#999999", "--"),
      ("S5_oracle_2st", "oracle two-state", "#9ecae1", "-"),
      ("S5_oracle_reset", "oracle reset", "#2171b5", "-")]),
    ("twod_abrupt", "(b) 2-D rotation, abrupt — uncapped Safe vs PA",
     [("S5_base_0.99", "Safe, 5 rules", "#bbbbbb", "-"),
      ("SU_base_0.99", "Safe uncapped (λ=0.99)", "#444444", "-"),
      ("SU_oracle_reset", "Safe uncapped, oracle reset", "#2171b5", "-"),
      ("PA_uncapped", "PA uncapped (same antecedents)", "#e6550d", "-")]),
]
fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.7), sharey=True)
for ax, (s, title, series) in zip(axes, panels):
    roll = pd.read_csv(next(R.glob(f"rolling_{s}_*.csv")))
    for z, (v, lab, col, ls) in enumerate(series):
        ax.plot(roll["t"], roll[v], color=col, ls=ls, lw=2.2 if "reset" in v else 1.4,
                label=lab, zorder=3 if "base" in v else 2)
    pre_maj = runs[(runs.stream == s) & (runs.variant == "S5_base_0.99")]["majority_pre500"].mean()
    post_maj = runs[(runs.stream == s) & (runs.variant == "S5_base_0.99")]["majority_post500"].mean()
    ax.hlines(pre_maj, 200, 2500, colors="#888888", linestyles=":", lw=1)
    ax.hlines(post_maj, 2500, 5000, colors="#888888", linestyles=":", lw=1)
    ax.axvline(2500, color="black", lw=0.8)
    ax.text(2540, 0.86, "drift", fontsize=10)
    ax.set_title(title, fontsize=11.5, loc="left")
    ax.set_xlabel("sample", fontsize=11)
    ax.set_ylim(0.30, 0.90); ax.set_xlim(200, 5000)
    ax.grid(alpha=0.2); ax.tick_params(labelsize=10)
    ax.legend(fontsize=9, loc="lower right", frameon=False, ncol=1)
axes[0].set_ylabel("windowed accuracy (last 200)", fontsize=11)
fig.tight_layout()
fig.savefig(R / "figures" / "fig1_windowed_accuracy.png", dpi=220)
print("ok")
