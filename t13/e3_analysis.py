"""Task 4 (E3): 20,000-sample validation of the main findings, and the 30-seed power check.

Definitions: PROTOCOL.md 4 Dec (E3 settings, recovery measures), 6 Dec (rec_detect comparison,
E3 analysis details). Run after `bash run_e3.sh`.

Inputs : results/e3_n20000/, results/e3_seeds30/, results/runs_all.csv,
         results/recovery/recovery_tests.csv (n = 5,000 values shown for comparison)
Outputs: results/e3_n20000/{e3_runs,e3_tests}.csv, results/e3_seeds30/{seeds30_runs,seeds30_tests}.csv,
         results/table6_e3.md, results/figures/fig5_e3.png
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from t13.metrics import REC_MARGIN, level_last, recovery_from, recovery_measures, window_acc
from t13.stats import add_holm, paired_row

sys.stdout.reconfigure(encoding="utf-8")
R = Path(__file__).resolve().parent / "results"
D20, D30 = R / "e3_n20000", R / "e3_seeds30"
WARM = 200
RNG = np.random.default_rng(20261208)
SCEN = {"agrawal_abrupt": ("S5_base_0.99", ["S5_oracle_reset", "S5_adwin_reset", "S5_adwin_2st", "S5_fixed_0.95"]),
        "twod_abrupt": ("SU_base_0.99", ["SU_oracle_reset", "PA_uncapped"])}
LABEL = {"S5_base_0.99": "baseline (λ=0.99)", "S5_fixed_0.95": "fixed λ=0.95", "S5_oracle_reset": "oracle reset",
         "S5_adwin_2st": "ADWIN two-state", "S5_adwin_reset": "ADWIN reset", "SU_base_0.99": "uncapped: baseline",
         "SU_oracle_reset": "uncapped: oracle reset", "PA_uncapped": "PA uncapped"}
SKIP = {"ms_per_sample", "ms_detector_per_sample", "ms_total_per_sample"}


def load(folder):
    runs = pd.concat([pd.read_csv(p) for p in sorted(folder.glob("runs_*.csv"))], ignore_index=True)
    assert not runs.duplicated(["stream", "seed", "variant"]).any()
    ps = {}
    for f in sorted(folder.glob("per_sample_*.npz")):
        with np.load(f) as z:
            ps.update({k: z[k] for k in z.files})
    return runs, ps


def correct_of(ps, s, seed, v):
    y = ps[f"y__{s}__{seed}"].astype(int)
    c = (ps[f"pred__{s}__{seed}__{v}"].astype(int) == y).astype(float)
    c[:WARM] = np.nan
    return c


def measures(ps, s, seed, base, variants, drift):
    """Per-run recovery measures and deficits (as recovery_analysis.py), for one (stream, seed)."""
    cb = correct_of(ps, s, seed, base)
    L = level_last(cb)
    out = []
    for v in [base] + variants:
        c = correct_of(ps, s, seed, v)
        trig = "oracle" if "oracle" in v else "adwin" if "adwin" in v else "none"
        level = level_last(c) if v == "PA_uncapped" else L          # PA: own level (reference only)
        r = {"stream": s, "seed": seed, "variant": v,
             **recovery_measures(c, drift, ps[f"alarms__{s}__{seed}__{v}"], level, trig)}
        for k in (500, 1000):
            r[f"deficit_post{k}"] = window_acc(c, drift, drift + k) - window_acc(cb, drift, drift + k) if v != base else np.nan
            r[f"deficit_alarm{k}"] = np.nan
        r["rec_detect_base"] = r["rec_detect_base_censored"] = np.nan
        a = r["first_alarm"]
        if trig == "adwin" and np.isfinite(a):
            a = int(a)
            assert np.array_equal(ps[f"pred__{s}__{seed}__{v}"][:a + 1], ps[f"pred__{s}__{seed}__{base}"][:a + 1])
            for k in (500, 1000):
                r[f"deficit_alarm{k}"] = window_acc(c, a, a + k) - window_acc(cb, a, a + k)
            if np.isfinite(r["rec_detect"]):
                r["rec_detect_base"], r["rec_detect_base_censored"] = recovery_from(cb, a, L - REC_MARGIN)
        out.append(r)
    return out


# ================================================================ Part A: n = 20,000
runs20, ps20 = load(D20)
assert len(runs20) == 80 and (runs20.n == 20000).all() and (runs20.drift_at == 10000).all(), len(runs20)
DRIFT20 = 10000
rows = []
for s, (base, variants) in SCEN.items():
    for seed in range(10):
        rows += measures(ps20, s, seed, base, variants, DRIFT20)
E = pd.DataFrame(rows).merge(
    runs20[["stream", "seed", "variant", "acc", "acc_stable", "acc_pre500", "acc_post500", "acc_last500", "drop",
            "majority_pre500", "majority_post500", "cp_change_stable", "gate_pass", "alarms_pre_drift",
            "detection_delay", "n_rules_final", "ms_per_sample"]],
    on=["stream", "seed", "variant"], validate="one_to_one")
E.to_csv(D20 / "e3_runs.csv", index=False)

tests = []
for s, (base, variants) in SCEN.items():
    b = E[(E.stream == s) & (E.variant == base)].set_index("seed")
    for v in variants:
        o = E[(E.stream == s) & (E.variant == v)].set_index("seed")
        key = dict(stream=s, variant=v)
        for m in ("acc", "acc_stable", "drop"):
            tests.append(paired_row(o[m] - b[m], RNG, metric=m, **key))
        for m in ("deficit_post500", "deficit_post1000"):
            tests.append(paired_row(o[m].dropna(), RNG, metric=m, **key))
        if v != "PA_uncapped":                                      # PA: recovery and stability descriptive only
            tests.append(paired_row((o.cp_change_stable - b.cp_change_stable).dropna(), RNG, metric="cp_change_stable", **key))
            nc = int((o.rec_drift_censored | b.rec_drift_censored).sum())
            tests.append(paired_row(o.rec_drift - b.rec_drift, RNG, nc, metric="rec_drift", **key))
        if "adwin" in v:
            g = o.dropna(subset=["rec_detect"])
            nc = int((g.rec_detect_censored.astype(bool) | g.rec_detect_base_censored.astype(bool)).sum())
            tests.append(paired_row(g.rec_detect - g.rec_detect_base, RNG, nc, metric="rec_detect", **key))
            for m in ("deficit_alarm500", "deficit_alarm1000"):
                tests.append(paired_row(o[m].dropna(), RNG, metric=m, **key))
T20 = add_holm(pd.DataFrame(tests), ["stream", "metric"])
T20.to_csv(D20 / "e3_tests.csv", index=False)

# ================================================================ Part B: 30-seed power check (n = 5,000)
runs30, ps30 = load(D30)
assert len(runs30) == 80 and sorted(runs30.seed.unique()) == list(range(40))
frozen = pd.read_csv(R / "runs_all.csv")
cols = [c for c in frozen.columns if c in runs30.columns and c not in SKIP | {"stream", "seed", "variant"}]
m = runs30[runs30.seed < 10].merge(frozen, on=["stream", "seed", "variant"], suffixes=("", "_f"))
assert len(m) == 20
for c in cols:
    a, f = m[c], m[c + "_f"]
    ok = (a == f) | (a.isna() & f.isna()) | np.isclose(pd.to_numeric(a, errors="coerce"),
                                                        pd.to_numeric(f, errors="coerce"), rtol=0, atol=1e-12)
    assert ok.all(), f"seeds 0-9 do not reproduce runs_all.csv in column {c}"
print(f"30-seed check: seeds 0-9 reproduce runs_all.csv ({len(cols)} columns x 20 runs)")
rows = []
for seed in range(10, 40):
    rows += measures(ps30, "agrawal_abrupt", seed, "S5_base_0.99", ["S5_oracle_reset"], 2500)
S = pd.DataFrame(rows)
S.to_csv(D30 / "seeds30_runs.csv", index=False)
b = S[S.variant == "S5_base_0.99"].set_index("seed"); o = S[S.variant == "S5_oracle_reset"].set_index("seed")
T30 = add_holm(pd.DataFrame([
    paired_row(o.deficit_post500, RNG, metric="deficit_post500", variant="S5_oracle_reset"),
    paired_row(o.rec_drift - b.rec_drift, RNG, int((o.rec_drift_censored | b.rec_drift_censored).sum()),
               metric="rec_drift", variant="S5_oracle_reset")]), ["variant"])
T30.to_csv(D30 / "seeds30_tests.csv", index=False)

# ================================================================ Table 6
T5k = pd.read_csv(R / "recovery" / "recovery_tests.csv")
T5k = T5k[T5k.group == "drift"]


def fmt(r, scale, f):
    if r is None or r.n_pairs == 0:
        return "–"
    if np.isnan(r.p):
        return f"n.t. ({r.n_pairs})"
    g = lambda x: f.format(scale * x)
    return f"{g(r.median_diff)}{'*' if r.p_holm < 0.05 else ''} [{g(r.median_ci_lo)}, {g(r.median_ci_hi)}]"


def get(T, s, v, metric):
    q = T[(T.stream == s) & (T.variant == v) & (T.metric == metric)]
    return q.iloc[0] if len(q) else None


lines = ["# Table 6 — E3: validation at 20,000 samples (drift at 10,000) and the 30-seed power check", "",
         "## 6a. Levels (mean over 10 seeds, n = 20,000)", "",
         "| Stream | Variant | acc | stable | pre-500 | post-500 | last-500 | majority pre / post | rules | "
         "alarms before drift | detected (median delay) |", "|" + "---|" * 11]
for s, (base, variants) in SCEN.items():
    for v in [base] + variants:
        g = E[(E.stream == s) & (E.variant == v)]
        det = (f"{int(g.first_alarm.notna().sum())}/10 ({g.detection_delay.median():.0f})" if "adwin" in v else "–")
        lines.append("| " + " | ".join([
            s.replace("_", " "), LABEL[v], f"{g.acc.mean():.3f}", f"{g.acc_stable.mean():.3f}",
            f"{g.acc_pre500.mean():.3f}", f"{g.acc_post500.mean():.3f}", f"{g.acc_last500.mean():.3f}",
            f"{g.majority_pre500.mean():.3f} / {g.majority_post500.mean():.3f}", f"{g.n_rules_final.mean():.0f}",
            f"{g.alarms_pre_drift.sum()}" if "adwin" in v else "–", det]) + " |")
lines += ["", "## 6b. Differences vs. the same-family baseline (median paired difference [bootstrap 95% CI])", "",
          "| Stream | Variant | [drift, +500), n = 20,000 | same at n = 5,000 (Table 4b) | [drift, +1,000) | stable acc. "
          "| acc | Δ rec_drift (samples) | rec_drift median (censored) | [alarm, +500) |", "|" + "---|" * 10]
for s, (base, variants) in SCEN.items():
    for v in variants:
        g = E[(E.stream == s) & (E.variant == v)]
        lines.append("| " + " | ".join([
            s.replace("_", " "), LABEL[v], fmt(get(T20, s, v, "deficit_post500"), 100, "{:+.1f}"),
            fmt(get(T5k, s, v, "deficit_post500"), 100, "{:+.1f}") if v != "PA_uncapped" else "–",
            fmt(get(T20, s, v, "deficit_post1000"), 100, "{:+.1f}"), fmt(get(T20, s, v, "acc_stable"), 100, "{:+.2f}"),
            fmt(get(T20, s, v, "acc"), 100, "{:+.1f}"), fmt(get(T20, s, v, "rec_drift"), 1, "{:+.0f}"),
            f"{g.rec_drift.median():.0f} ({int(g.rec_drift_censored.sum())})",
            fmt(get(T20, s, v, "deficit_alarm500"), 100, "{:+.1f}") if "adwin" in v else "–"]) + " |")
    g = E[(E.stream == s) & (E.variant == base)]
    lines.append(f"| {s.replace('_', ' ')} | {LABEL[base]} (reference) | – | – | – | – | – | – | "
                 f"{g.rec_drift.median():.0f} ({int(g.rec_drift_censored.sum())}) | – |")
lines += ["", "Accuracy differences in points. * = Holm p < 0.05 within metric × scenario (Agrawal: 4 tests, 2 for "
          "ADWIN-only metrics; 2-D: 2 tests, 1 for rec_drift). 2-D: PA is compared with uncapped Safe on accuracy "
          "only; its rec_drift is to its own final level (descriptive). Full results: results/e3_n20000/e3_tests.csv.",
          "", "## 6c. 30-seed power check (Agrawal abrupt, n = 5,000, seeds 10–39; oracle reset vs. baseline)", "",
          "| Metric | pairs | censored | median difference [95% CI] | p | Holm p (2 tests) |", "|---|---|---|---|---|---|"]
for r in T30.itertuples():
    scale, f = (100, "{:+.1f}") if r.metric.startswith("deficit") else (1, "{:+.0f}")
    lines.append(f"| {r.metric} | {r.n_pairs} | {r.n_censored} | {scale * r.median_diff:{f[2:-1]}} "
                 f"[{scale * r.median_ci_lo:{f[2:-1]}}, {scale * r.median_ci_hi:{f[2:-1]}}] | {r.p:.2g} | {r.p_holm:.2g} |")
lines += ["", "Seeds 0–9 of this campaign reproduce runs_all.csv exactly (timing excepted) and are not part of the test."]
(R / "table6_e3.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))

# ================================================================ Figure 5
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

STYLE = {"S5_base_0.99": ("#444444", 1.6), "S5_fixed_0.95": ("#f2a600", 1.3), "S5_oracle_reset": ("#257de0", 2.2),
         "S5_adwin_reset": ("#00b894", 1.3), "S5_adwin_2st": ("#f47230", 1.3), "SU_base_0.99": ("#444444", 1.6),
         "SU_oracle_reset": ("#257de0", 2.2), "PA_uncapped": ("#f47230", 1.6)}
panels = [("agrawal_abrupt", (WARM, 20000), "(a) Agrawal 0→1 abrupt, 5-rule Safe"),
          ("agrawal_abrupt", (9500, 11500), "(b) same, zoom on the drift"),
          ("twod_abrupt", (WARM, 20000), "(c) 2-D rotation abrupt, uncapped Safe vs PA")]


def draw(figsize, k=1.0, paper=False):
    """k scales every font size; paper=True: no suptitle (the LaTeX caption replaces it)."""
    fig, axes = plt.subplots(1, 3, figsize=figsize, sharey=True, gridspec_kw={"width_ratios": [1.2, 1, 1.2]})
    for ax, (s, xlim, title) in zip(axes, panels):
        base, variants = SCEN[s]
        rolls = [pd.read_csv(p) for p in sorted(D20.glob(f"rolling_{s}_*.csv"))]
        t = rolls[0]["t"]
        for v in variants + [base]:                                  # baseline drawn last, on top
            col, lw = STYLE[v]
            ax.plot(t, np.mean([r[v] for r in rolls], axis=0), color=col,
                    lw=(lw if v != base else 1.1) * min(1, k + 0.2), label=LABEL[v], zorder=3 if v == base else 2)
        g = E[(E.stream == s) & (E.variant == base)]
        ax.hlines(g.majority_pre500.mean(), WARM, DRIFT20, colors="#888888", linestyles=":", lw=1)
        ax.hlines(g.majority_post500.mean(), DRIFT20, 20000, colors="#888888", linestyles=":", lw=1)
        ax.axvline(DRIFT20, color="black", lw=0.8)
        ax.set_title(title, fontsize=10.5 * k, loc="left")
        ax.set_xlabel("sample", fontsize=10 * k); ax.set_xlim(*xlim); ax.set_ylim(0.2 if paper else 0.3, 0.9)
        ax.set_xticks(np.arange(xlim[0], xlim[1] + 1, 1000 if paper else 500) if xlim[0] != WARM
                      else [5000, 10000, 15000, 20000])
        ax.tick_params(labelsize=10 * k)
        ax.grid(color="#dddddd", lw=0.6); ax.set_axisbelow(True)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        if xlim[0] == WARM:
            h, l = ax.get_legend_handles_labels()
            order = [l.index(LABEL[base])] + [i for i in range(len(l)) if l[i] != LABEL[base]]
            loc, ncol = ("lower right", 1) if paper else ("lower left", 1)
            ax.legend([h[i] for i in order], [l[i] for i in order], fontsize=8 * max(k, 0.85), loc=loc,
                      frameon=False, ncol=ncol, columnspacing=0.8)
    axes[0].set_ylabel("windowed accuracy (last 200)", fontsize=10 * k)
    if paper:
        fig.tight_layout()
    else:
        fig.suptitle("E3: n = 20,000, drift at 10,000 (mean of 10 seeds; dotted = majority-class rate)", fontsize=11)
        fig.tight_layout(rect=(0, 0, 1, 0.94))
    return fig


fig = draw((14, 4.0))
fig.savefig(R / "figures" / "fig5_e3.png", dpi=220)
plt.close(fig)
PF = Path(__file__).resolve().parent / "paper" / "figures"
PF.mkdir(parents=True, exist_ok=True)
fig = draw((7.16, 2.85), k=0.66, paper=True)
fig.savefig(PF / "fig5_e3.pdf", metadata={"CreationDate": None})  # no timestamp: same bytes on every rebuild
plt.close(fig)
print("figure: results/figures/fig5_e3.png")
