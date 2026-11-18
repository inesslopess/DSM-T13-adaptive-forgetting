"""Aggregate results/runs*.csv: summary tables, paired Wilcoxon + Holm, figures."""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

R = Path(__file__).resolve().parent / "results"
FIG = R / "figures"
FIG.mkdir(parents=True, exist_ok=True)

# Shard files only: "runs_*.csv" also matches this script's own output runs_all.csv,
# which would duplicate every row on a second run.
shards = sorted(p for p in R.glob("runs_*.csv") if p.name != "runs_all.csv")
runs = pd.concat([pd.read_csv(p) for p in shards], ignore_index=True)
dup = runs.duplicated(["stream", "seed", "variant"])
if dup.any():
    raise RuntimeError(f"{dup.sum()} duplicated (stream, seed, variant) rows across {[p.name for p in shards]}")
runs.to_csv(R / "runs_all.csv", index=False)

ORDER = ["S5_base_0.99", "S5_fixed_0.95", "S5_fixed_0.90", "S5_oracle_2st", "S5_oracle_reset",
         "S5_adwin_2st", "S5_adwin_reset", "SU_base_0.99", "SU_fixed_0.90", "SU_oracle_2st",
         "SU_oracle_reset", "PA_uncapped"]
STREAMS = ["agrawal_abrupt", "agrawal_gradual", "sea_abrupt", "twod_abrupt"]   # drift streams
CONTROL = ["cda_stationary"]   # paper's ConceptDrift_Agrawal: no real change (M5 check i)

# ---------------------------------------------------------------- summary table
cols = ["acc", "bal_acc", "kappa", "majority_rate", "ewmaj_acc", "agree_ewmaj", "acc_stable",
        "acc_pre500", "acc_post500", "acc_last500", "drop", "recovery_samples", "recovery_to_final",
        "gate_pass", "alarms_pre_drift", "detection_delay", "act_entropy_pre", "purity_pre",
        "margin_pre", "cp_change_stable", "rule_turnover_stable", "cp_change_post500",
        "rule_turnover_post500", "n_alarms", "n_rules_final", "ms_per_sample", "ms_detector_per_sample",
        "ms_total_per_sample"]
g = runs.groupby(["stream", "variant"])[cols]
mean, std = g.mean(), g.std()
summary = mean.round(3).astype(str) + " ± " + std.round(3).astype(str)
summary.to_csv(R / "summary_mean_std.csv")
mean.to_csv(R / "summary_mean.csv")

# ---------------------------------------------------------------- paired tests
N_BOOT = 10_000
BOOT_RNG = np.random.default_rng(20261120)   # fixed: the CIs are reproducible


def bootstrap_median_ci(diff, level=0.95):
    """Percentile bootstrap CI of the median paired difference (resampling seeds)."""
    d = np.asarray(diff, float)
    if len(d) == 0:
        return np.nan, np.nan
    idx = BOOT_RNG.integers(0, len(d), size=(N_BOOT, len(d)))
    meds = np.median(d[idx], axis=1)
    a = (1 - level) / 2
    return float(np.quantile(meds, a)), float(np.quantile(meds, 1 - a))


def paired(metric, base, variant_prefix, streams=STREAMS, family="drift"):
    out = []
    for s in streams:
        b = runs[(runs.stream == s) & (runs.variant == base)].set_index("seed")[metric]
        for v in ORDER:
            if v == base or not v.startswith(variant_prefix):
                continue
            o = runs[(runs.stream == s) & (runs.variant == v)].set_index("seed")[metric]
            j = b.index.intersection(o.index)
            diff = (o.loc[j] - b.loc[j]).astype(float)
            ok = diff.notna()
            diff = diff[ok]
            if len(diff) < 5 or np.allclose(diff, 0):
                p = 1.0
            else:
                p = float(wilcoxon(diff, zero_method="zsplit").pvalue)
            lo, hi = bootstrap_median_ci(diff)
            out.append({"family": family, "stream": s, "metric": metric, "baseline": base, "variant": v,
                        "n_pairs": int(len(diff)), "mean_diff": float(diff.mean()) if len(diff) else np.nan,
                        "median_diff": float(diff.median()) if len(diff) else np.nan,
                        "median_ci_lo": lo, "median_ci_hi": hi, "p": p})
    return out

tests = []
for m in ["acc", "acc_stable", "acc_post500", "drop", "cp_change_stable"]:
    tests += paired(m, "S5_base_0.99", "S5_")
    tests += paired(m, "SU_base_0.99", "SU_")
# Stationary control (false-adaptation cost): its own Holm families, so it does not
# change the frozen correction of the drift-stream families. acc_post500 = the 500
# samples after the nominal switch point, where the oracle variants are forced to act.
if set(CONTROL) <= set(runs.stream):
    for m in ["acc", "acc_stable", "acc_post500", "cp_change_stable"]:
        tests += paired(m, "S5_base_0.99", "S5_", CONTROL, "control")
        tests += paired(m, "SU_base_0.99", "SU_", CONTROL, "control")
T = pd.DataFrame(tests)
# Holm correction within each (stream family, metric, baseline family)
T["p_holm"] = np.nan
for key, part in T.groupby(["family", "metric", "baseline"]):
    order = part["p"].sort_values().index
    m = len(order)
    adj, running = [], 0.0
    for k, idx in enumerate(order):
        running = max(running, min(1.0, (m - k) * part.loc[idx, "p"]))
        adj.append((idx, running))
    for idx, val in adj:
        T.loc[idx, "p_holm"] = val
T.to_csv(R / "wilcoxon_holm.csv", index=False)

# ---------------------------------------------------------------- figures
LABEL = {"S5_base_0.99": "Safe (5 rules), λ=0.99 [baseline]", "S5_fixed_0.90": "fixed λ=0.90",
         "S5_oracle_2st": "oracle two-state (0.90×500)", "S5_oracle_reset": "oracle reset",
         "S5_adwin_reset": "ADWIN reset", "SU_base_0.99": "Safe uncapped, λ=0.99",
         "SU_oracle_reset": "Safe uncapped, oracle reset", "PA_uncapped": "PA uncapped (reference)"}

fig, axes = plt.subplots(2, 2, figsize=(11, 7), sharex=True)
for ax, s in zip(axes.ravel(), STREAMS):
    roll = pd.read_csv(next(R.glob(f"rolling_{s}_*.csv")))
    for v in ["S5_base_0.99", "S5_fixed_0.90", "S5_oracle_reset", "SU_base_0.99", "PA_uncapped"]:
        ax.plot(roll["t"], roll[v], lw=1.3, label=LABEL[v])
    maj = mean.loc[(s, "S5_base_0.99"), "ewmaj_acc"]
    ax.axvline(2500, color="k", ls=":", lw=1)
    ax.set_title(s.replace("_", " "), fontsize=10)
    ax.set_ylim(0.4, 0.95)
    ax.grid(alpha=0.25)
    ax.set_ylabel("windowed accuracy (200)")
axes[1, 0].set_xlabel("sample"); axes[1, 1].set_xlabel("sample")
handles, labels = axes[0, 0].get_legend_handles_labels()
fig.legend(handles, labels, loc="lower center", ncol=3, fontsize=8, frameon=False)
fig.suptitle("Windowed accuracy around the drift (mean of 10 seeds; dotted line = drift)", fontsize=11)
fig.tight_layout(rect=(0, 0.07, 1, 0.97))
fig.savefig(FIG / "fig1_windowed_accuracy.png", dpi=200)
plt.close(fig)

# Fig 2: diagnostics — Safe vs EW-majority agreement and activation entropy
fig, ax = plt.subplots(1, 2, figsize=(10, 3.4))
x = np.arange(len(STREAMS)); w = 0.38
for i, (v, lab) in enumerate([("S5_base_0.99", "Safe, 5 rules"), ("SU_base_0.99", "Safe, uncapped")]):
    ag = [mean.loc[(s, v), "agree_ewmaj"] for s in STREAMS]
    en = [mean.loc[(s, v), "act_entropy_pre"] for s in STREAMS]
    ax[0].bar(x + (i - 0.5) * w, ag, w, label=lab)
    ax[1].bar(x + (i - 0.5) * w, en, w, label=lab)
for a, t in zip(ax, ["Agreement with EW-majority predictor", "Rule-activation entropy (1 = all rules equal)"]):
    a.set_xticks(x, [s.replace("_", "\n") for s in STREAMS], fontsize=8)
    a.set_ylim(0, 1.05); a.set_title(t, fontsize=10); a.grid(axis="y", alpha=0.25)
ax[0].legend(fontsize=8, loc="lower left")
fig.tight_layout()
fig.savefig(FIG / "fig2_diagnostics.png", dpi=200)
plt.close(fig)
print("analysis done")
