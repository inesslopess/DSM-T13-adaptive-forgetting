"""Task 1 (E1): final-campaign recovery measures from the saved per-sample results (no reruns).

Definitions: PROTOCOL.md, deviations of 4 Dec (rec_drift, rec_detect, detection share, deficit,
statistics) and 6 Dec (paired comparison for rec_detect). Functions: t13/metrics.py.

The frozen recovery columns (recovery_samples, recovery_to_final) are copied next to the new ones
for transparency; the new ones are primary.

Inputs : results/per_sample_{A,B,C}.npz, results/runs_all.csv
Outputs: results/recovery/recovery_runs.csv   one row per run (600)
         results/recovery/recovery_tests.csv  paired Wilcoxon + Holm + bootstrap CI
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

from t13.metrics import REC_MARGIN, level_last, recovery_from, recovery_measures, window_acc

sys.stdout.reconfigure(encoding="utf-8")
R = Path(__file__).resolve().parent / "results"
OUT = R / "recovery"
OUT.mkdir(exist_ok=True)
DRIFT, WARM = 2500, 200
DRIFT_STREAMS = ["agrawal_abrupt", "agrawal_gradual", "sea_abrupt", "twod_abrupt"]
CONTROL = ["cda_stationary"]
SEEDS = range(10)
BASE = {"S5": "S5_base_0.99", "SU": "SU_base_0.99"}
MIN_PAIRS = 6                     # fewer pairs: no test (smallest exact two-sided p for 5 pairs = 0.0625)
N_BOOT = 10_000
BOOT_RNG = np.random.default_rng(20261206)

runs = pd.read_csv(R / "runs_all.csv")
VARIANTS = sorted(runs.variant.unique())
ps = {}
for f in sorted(R.glob("per_sample_*.npz")):
    with np.load(f) as z:
        ps.update({k: z[k] for k in z.files})


def correct_of(s, seed, v):
    y = ps[f"y__{s}__{seed}"].astype(int)
    c = (ps[f"pred__{s}__{seed}__{v}"].astype(int) == y).astype(float)
    c[:WARM] = np.nan                 # warm-up is learned, not scored (never inside any window used here)
    return c


def family(v):
    return v.split("_")[0]           # S5, SU or PA


def trigger(v):
    return "oracle" if "oracle" in v else "adwin" if "adwin" in v else "none"


# ---------------------------------------------------------------- per-run measures
rows = []
for s in DRIFT_STREAMS + CONTROL:
    for seed in SEEDS:
        corr = {v: correct_of(s, seed, v) for v in VARIANTS}
        for v in VARIANTS:
            fam, c = family(v), corr[v]
            base = BASE.get(fam)
            level_ref = level_last(corr[base]) if base else level_last(c)   # PA: its own level
            alarms = ps[f"alarms__{s}__{seed}__{v}"]
            m = recovery_measures(c, DRIFT, alarms, level_ref, trigger(v))
            r = {"stream": s, "seed": seed, "variant": v, "family": fam, **m}
            # deficit vs the same-family baseline (PA is a reference: no deficit)
            for k in (500, 1000):
                r[f"deficit_post{k}"] = (window_acc(c, DRIFT, DRIFT + k) - window_acc(corr[base], DRIFT, DRIFT + k)
                                         if base and v != base else np.nan)
                r[f"deficit_alarm{k}"] = np.nan
            r["rec_detect_base"], r["rec_detect_base_censored"] = np.nan, np.nan
            a = m["first_alarm"]
            if trigger(v) == "adwin" and np.isfinite(a):
                a = int(a)
                # before the first post-drift alarm the ADWIN variant and the baseline are the same model
                assert np.array_equal(ps[f"pred__{s}__{seed}__{v}"][:a + 1],
                                      ps[f"pred__{s}__{seed}__{base}"][:a + 1]), (s, seed, v)
                for k in (500, 1000):
                    r[f"deficit_alarm{k}"] = window_acc(c, a, a + k) - window_acc(corr[base], a, a + k)
                if np.isfinite(m["rec_detect"]):
                    r["rec_detect_base"], r["rec_detect_base_censored"] = recovery_from(
                        corr[base], a, level_ref - REC_MARGIN)
            rows.append(r)
rec = pd.DataFrame(rows)
legacy = runs[["stream", "seed", "variant", "drop", "gate_pass", "detection_delay",
               "recovery_samples", "recovered", "recovery_to_final"]].rename(
    columns={"recovery_samples": "legacy_recovery_samples", "recovered": "legacy_recovered",
             "recovery_to_final": "legacy_recovery_to_final"})
rec = rec.merge(legacy, on=["stream", "seed", "variant"], how="left", validate="one_to_one")
assert len(rec) == 600, len(rec)
rec.to_csv(OUT / "recovery_runs.csv", index=False)


# ---------------------------------------------------------------- paired tests
def median_ci(d):
    d = np.asarray(d, float)
    if len(d) == 0:
        return np.nan, np.nan
    meds = np.median(d[BOOT_RNG.integers(0, len(d), (N_BOOT, len(d)))], axis=1)
    return float(np.quantile(meds, 0.025)), float(np.quantile(meds, 0.975))


def test_row(diff, n_censored, **key):
    diff = np.asarray(diff, float)
    n = len(diff)
    if n < MIN_PAIRS:
        p = np.nan                                   # not tested
    elif np.allclose(diff, 0):
        p = 1.0                                      # all-zero differences (PROTOCOL, 19 Nov)
    else:
        p = float(wilcoxon(diff, zero_method="zsplit").pvalue)
    lo, hi = median_ci(diff)
    return {**key, "n_pairs": n, "n_censored": n_censored,
            "mean_diff": float(diff.mean()) if n else np.nan,
            "median_diff": float(np.median(diff)) if n else np.nan,
            "median_ci_lo": lo, "median_ci_hi": hi, "p": p}


tests = []
for group, streams in (("drift", DRIFT_STREAMS), ("control", CONTROL)):
    for fam, base in BASE.items():
        for s in streams:
            b = rec[(rec.stream == s) & (rec.variant == base)].set_index("seed")
            for v in VARIANTS:
                if family(v) != fam or v == base:
                    continue
                o = rec[(rec.stream == s) & (rec.variant == v)].set_index("seed")
                key = dict(group=group, family=fam, stream=s, variant=v)
                # recovery times: variant - baseline (negative = faster); censored values enter as they are
                for metric in ("rec_drift", "rec_drift_own"):
                    ok = o[metric].notna() & b[metric].notna()
                    ncens = int((o.loc[ok, f"{metric}_censored"].astype(bool)
                                 | b.loc[ok, f"{metric}_censored"].astype(bool)).sum())
                    tests.append(test_row(o.loc[ok, metric] - b.loc[ok, metric], ncens, metric=metric, **key))
                # deficits are already paired differences (variant - baseline)
                for metric in ("deficit_post500", "deficit_post1000"):
                    d = o[metric].dropna()
                    tests.append(test_row(d, 0, metric=metric, **key))
                if trigger(v) == "adwin":
                    ok = o.rec_detect.notna()
                    ncens = int((o.loc[ok, "rec_detect_censored"].astype(bool)
                                 | o.loc[ok, "rec_detect_base_censored"].astype(bool)).sum())
                    tests.append(test_row(o.loc[ok, "rec_detect"] - o.loc[ok, "rec_detect_base"], ncens,
                                          metric="rec_detect", **key))
                    for metric in ("deficit_alarm500", "deficit_alarm1000"):
                        tests.append(test_row(o[metric].dropna(), 0, metric=metric, **key))
T = pd.DataFrame(tests)

# Holm within each (stream group, model family, metric); untested rows (p = NaN) are not in the family
T["p_holm"] = np.nan
for _, part in T.groupby(["group", "family", "metric"]):
    part = part[part.p.notna()]
    order = part.p.sort_values().index
    running = 0.0
    for k, idx in enumerate(order):
        running = max(running, min(1.0, (len(order) - k) * part.loc[idx, "p"]))
        T.loc[idx, "p_holm"] = running
T["family_size"] = T.groupby(["group", "family", "metric"]).p.transform(lambda p: p.notna().sum())
T.to_csv(OUT / "recovery_tests.csv", index=False)
print(f"{len(rec)} runs, {len(T)} tests ({T.p.isna().sum()} not tested: < {MIN_PAIRS} pairs)")


# ---------------------------------------------------------------- Table 4
SHORT = {"agrawal_abrupt": "Agrawal abrupt", "agrawal_gradual": "Agrawal gradual",
         "sea_abrupt": "SEA abrupt", "twod_abrupt": "2-D abrupt", "cda_stationary": "Stationary control"}
LABEL = {"S5_base_0.99": "baseline (λ=0.99)", "S5_fixed_0.95": "fixed λ=0.95", "S5_fixed_0.90": "fixed λ=0.90",
         "S5_oracle_2st": "oracle two-state", "S5_oracle_reset": "oracle reset",
         "S5_adwin_2st": "ADWIN two-state", "S5_adwin_reset": "ADWIN reset",
         "SU_base_0.99": "uncapped: baseline", "SU_fixed_0.90": "uncapped: fixed λ=0.90",
         "SU_oracle_2st": "uncapped: oracle two-state", "SU_oracle_reset": "uncapped: oracle reset",
         "PA_uncapped": "PA uncapped (reference)"}
ORDER = list(LABEL)


def tcell(t, scale=1.0, fmt="{:+.0f}"):
    """median paired difference [bootstrap 95% CI], * = Holm p < 0.05, n.t. = not tested."""
    if t is None or t.n_pairs == 0:
        return "–"
    if np.isnan(t.p):
        return f"n.t. ({t.n_pairs} pairs)"
    star = "*" if t.p_holm < 0.05 else ""
    f = lambda x: fmt.format(scale * x)
    return f"{f(t.median_diff)}{star} [{f(t.median_ci_lo)}, {f(t.median_ci_hi)}]"


def get_test(group, s, v, metric):
    m = T[(T.group == group) & (T.stream == s) & (T.variant == v) & (T.metric == metric)]
    return m.iloc[0] if len(m) else None


lines = ["# Table 4 — Recovery after the drift (final definitions, PROTOCOL.md 4 and 6 Dec)", "",
         "## 4a. Recovery time (samples). Finish line = same-family baseline's last-500 accuracy − 0.05", "",
         "| Stream | Variant | Detected | rec_drift median [IQR] | at floor / censored | Δ rec_drift vs base | "
         "Δ own-level (secondary) | rec_detect median | recovered before alarm | Δ rec_detect vs base from alarm | "
         "detection share median (n) |", "|" + "---|" * 11]
for s in DRIFT_STREAMS:
    for v in ORDER:
        g = rec[(rec.stream == s) & (rec.variant == v)]
        rd = g.rec_drift
        trig = trigger(v)
        det = f"{int(g.first_alarm.notna().sum())}/10" if trig == "adwin" else ("oracle" if trig == "oracle" else "–")
        rt = g.rec_detect.dropna()
        share = g.detect_share.dropna()
        lines.append("| " + " | ".join([
            SHORT[s], LABEL[v], det,
            f"{rd.median():.0f} [{rd.quantile(.25):.0f}, {rd.quantile(.75):.0f}]",
            f"{int((rd == 199).sum())} / {int(g.rec_drift_censored.sum())}",
            tcell(get_test("drift", s, v, "rec_drift")) if v not in BASE.values() and v != "PA_uncapped" else "–",
            tcell(get_test("drift", s, v, "rec_drift_own")) if v not in BASE.values() and v != "PA_uncapped" else "–",
            f"{rt.median():.0f}" + (f" ({len(rt)})" if trig == "adwin" else "") if len(rt) else "–",
            str(int(g.recovered_before_alarm.sum())) if trig == "adwin" else "–",
            tcell(get_test("drift", s, v, "rec_detect")) if trig == "adwin" else "–",
            f"{share.median():.0f} ({len(share)})" if trig == "adwin" and len(share) else "–",
        ]) + " |")
lines += ["", "Δ = median paired difference variant − baseline over seeds (negative = faster), bootstrap 95% CI, "
          "* = Holm p < 0.05 (Holm within metric × model family: S5 24 tests for rec_drift, 8 for rec_detect; SU 12). "
          "Censored values enter at their censoring value. n.t. = not tested (< 6 pairs). Recovery times have a floor "
          "of 199 (first window made only of post-reference samples). rec_detect is measured from the first post-drift "
          "ADWIN alarm and compared with the baseline's recovery from that same alarm (PROTOCOL 6 Dec); runs that "
          "recovered before the alarm have no rec_detect. Oracle variants: rec_detect = rec_drift. PA: own level, "
          "descriptive only.", "",
          "## 4b. Post-drift accuracy deficit vs. the same-family baseline (points)", "",
          "| Stream | Variant | [drift, +500) | [drift, +1,000) | [alarm, +500) | [alarm, +1,000) |", "|" + "---|" * 6]
for group, streams in (("drift", DRIFT_STREAMS), ("control", CONTROL)):
    for s in streams:
        for v in ORDER:
            if v in BASE.values() or v == "PA_uncapped":
                continue
            cells = [tcell(get_test(group, s, v, m), 100, "{:+.1f}") for m in
                     ("deficit_post500", "deficit_post1000")]
            cells += ([tcell(get_test(group, s, v, m), 100, "{:+.1f}") for m in
                       ("deficit_alarm500", "deficit_alarm1000")] if trigger(v) == "adwin" else ["–", "–"])
            lines.append(f"| {SHORT[s]} | {LABEL[v]} | " + " | ".join(cells) + " |")
lines += ["", "Positive = higher accuracy than the baseline. Median paired difference [bootstrap 95% CI], "
          "* = Holm p < 0.05 within metric × model family × stream group (drift streams: S5 24 tests, SU 12; "
          "alarm windows: S5 8 minus untested; stationary control: S5 6, SU 3). [drift, +500) is the same "
          "window as Table 1's Δpost, but Table 1 shows the mean paired difference and this table the median "
          "(e.g. oracle reset, Agrawal abrupt: mean +3.6, median +3.5). Stationary control: nominal point 2,500 (cost of an unnecessary action)."]
(R / "table4_recovery.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))

# ---------------------------------------------------------------- Figure 3: rec_drift vs rec_detect
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

FIG_V = ["S5_base_0.99", "S5_fixed_0.95", "S5_fixed_0.90", "S5_oracle_2st", "S5_oracle_reset",
         "S5_adwin_2st", "S5_adwin_reset"]
C_DRIFT, C_DETECT, INK, GRID = "#257de0", "#f47230", "#222222", "#dddddd"
jit = np.random.default_rng(3).uniform(-0.07, 0.07, 10)


def draw(figsize, k=1.0, paper=False):
    """k scales every font size; paper=True: no suptitle (the LaTeX caption replaces it)."""
    fig, axes = plt.subplots(2, 2, figsize=figsize, sharey=True)
    for ax, s in zip(axes.ravel(), DRIFT_STREAMS):
        for i, v in enumerate(FIG_V):
            g = rec[(rec.stream == s) & (rec.variant == v)].sort_values("seed")
            x = i - 0.17 if trigger(v) != "none" else i
            ax.scatter(x + jit, g.rec_drift, s=14 * k, color=C_DRIFT, alpha=0.55, lw=0, zorder=3)
            ax.hlines(g.rec_drift.median(), x - 0.15, x + 0.15, color=C_DRIFT, lw=2.2, zorder=4)
            if trigger(v) == "adwin":
                rt = g.rec_detect.dropna()
                if len(rt):
                    ax.scatter(i + 0.17 + jit[:len(rt)], rt, s=14 * k, color=C_DETECT, alpha=0.7, lw=0, zorder=3)
                    ax.hlines(rt.median(), i + 0.02, i + 0.32, color=C_DETECT, lw=2.2, zorder=4)
                ax.text(i + 0.17, 865, f"{len(rt)}/10", ha="center", fontsize=7.5 * max(k, 0.85), color="#555555")
        ax.axhline(199, color="#888888", ls=":", lw=1, zorder=1)
        ax.set_title(SHORT[s], fontsize=10.5 * k, loc="left")
        ax.set_xticks(range(len(FIG_V)), [LABEL[v].replace(" (λ=0.99)", "").replace(" ", "\n", 1) for v in FIG_V],
                      fontsize=7.5 * max(k, 0.85))
        ax.tick_params(axis="y", labelsize=10 * k)
        ax.grid(axis="y", color=GRID, lw=0.6); ax.set_axisbelow(True)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        ax.set_ylim(150, 900)
    for ax in axes[:, 0]:
        ax.set_ylabel("samples to recovery", fontsize=9.5 * k)
    axes[0, 0].text(-0.45, 172, "floor (199)", fontsize=7.5 * max(k, 0.85), color="#666666", ha="left")
    handles = [plt.Line2D([], [], color=C_DRIFT, marker="o", lw=2.2, ms=4, label="rec_drift (from the drift)"),
               plt.Line2D([], [], color=C_DETECT, marker="o", lw=2.2, ms=4,
                          label="rec_detect (from the first ADWIN alarm; n/10 = runs with a value)")]
    fig.legend(handles=handles, loc="lower center", ncol=2, fontsize=8.5 * max(k, 0.85), frameon=False)
    if paper:
        fig.tight_layout(rect=(0, 0.05, 1, 1))
    else:
        fig.suptitle("Recovery time, 5-rule Safe: dots = seeds, bars = medians; finish line = baseline's final level − 0.05",
                     fontsize=10.5)
        fig.tight_layout(rect=(0, 0.05, 1, 0.96))
    return fig


(R / "figures").mkdir(exist_ok=True)
fig = draw((10.5, 6.6))
fig.savefig(R / "figures" / "fig3_recovery.png", dpi=220)
plt.close(fig)
PF = Path(__file__).resolve().parent / "paper" / "figures"
PF.mkdir(parents=True, exist_ok=True)
fig = draw((7.16, 4.3), k=0.75, paper=True)
fig.savefig(PF / "fig3_recovery.pdf", metadata={"CreationDate": None})  # no timestamp: same bytes on every rebuild
plt.close(fig)
print("figure: results/figures/fig3_recovery.png")
