"""Task 3 (E2): act_min_update sweep, analysed separately from the main campaign.

Definitions: PROTOCOL.md 4 Dec (E2 settings, recovery measures) and 6 Dec (update rate,
rec_detect comparison, E2 metrics). Run after `bash run_e2.sh`.

Comparisons
  (a) each variant vs. the base at the same act value; Holm per metric x act value
      (not corrected across act values: the sweep is read as a trend);
  (b) the base at each act value vs. the published base (0.3); Holm per metric (16 tests).

Inputs : results/e2_actmin/{runs,per_sample}_act*.npz|csv, results/runs_all.csv (reproduction check)
Outputs: results/e2_actmin/{e2_runs,e2_tests_a,e2_tests_b}.csv, results/table5_actmin.md,
         results/figures/fig4_actmin.png
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from t13.metrics import REC_MARGIN, kappa, level_last, recovery_from, recovery_measures, window_acc
from t13.stats import add_holm, paired_row

sys.stdout.reconfigure(encoding="utf-8")
R = Path(__file__).resolve().parent / "results"
E2 = R / "e2_actmin"
DRIFT, WARM, PRE = 2500, 200, 500
STREAMS = ["agrawal_abrupt", "agrawal_gradual", "sea_abrupt", "twod_abrupt"]
ACTS = [0.3, 0.5, 0.7, 0.8, 0.9]
BASE = "S5_base_0.99"
VARS = ["S5_oracle_reset", "S5_oracle_2st", "S5_adwin_reset"]
RNG = np.random.default_rng(20261207)

runs = pd.concat([pd.read_csv(p) for p in sorted(E2.glob("runs_act*.csv"))], ignore_index=True)
assert len(runs) == 800 and not runs.duplicated(["act_min_update", "stream", "seed", "variant"]).any(), len(runs)
ps = {}
for f in sorted(E2.glob("per_sample_act*.npz")):
    act = f.stem.split("_")[2].removeprefix("act")
    with np.load(f) as z:
        ps.update({(act, k): z[k] for k in z.files})

# ---------------------------------------------------------------- reproduction check (act = 0.3)
frozen = pd.read_csv(R / "runs_all.csv")
skip = {"ms_per_sample", "ms_detector_per_sample", "ms_total_per_sample"}
cols = [c for c in frozen.columns if c in runs.columns and c not in skip | {"stream", "seed", "variant"}]
m = runs[runs.act_min_update == 0.3].merge(frozen, on=["stream", "seed", "variant"], suffixes=("", "_f"))
assert len(m) == 160
for c in cols:
    a, b = m[c], m[c + "_f"]
    same = (a == b) | (a.isna() & b.isna()) | np.isclose(pd.to_numeric(a, errors="coerce"),
                                                          pd.to_numeric(b, errors="coerce"), rtol=0, atol=1e-12)
    assert same.all(), f"act=0.3 does not reproduce runs_all.csv in column {c}"
print(f"reproduction: act=0.3 matches runs_all.csv in {len(cols)} columns x 160 runs")


# ---------------------------------------------------------------- per-run measures
def arrays(act, s, seed, v):
    key = f"{act:g}"
    y = ps[(key, f"y__{s}__{seed}")].astype(int)
    p = ps[(key, f"pred__{s}__{seed}__{v}")].astype(int)
    c = (p == y).astype(float)
    c[:WARM] = np.nan
    return y, p, c, ps[(key, f"alarms__{s}__{seed}__{v}")]


rows = []
for act in ACTS:
    for s in STREAMS:
        for seed in range(10):
            yb, pb, cb, _ = arrays(act, s, seed, BASE)
            L = level_last(cb)
            for v in [BASE] + VARS:
                y, p, c, al = arrays(act, s, seed, v)
                trig = "oracle" if "oracle" in v else "adwin" if "adwin" in v else "none"
                r = {"act": act, "stream": s, "seed": seed, "variant": v,
                     **recovery_measures(c, DRIFT, al, L, trig),
                     "kappa_pre500": kappa(y[DRIFT - PRE:DRIFT], p[DRIFT - PRE:DRIFT])}
                for k in (500, 1000):
                    r[f"deficit_post{k}"] = (window_acc(c, DRIFT, DRIFT + k) - window_acc(cb, DRIFT, DRIFT + k)
                                             if v != BASE else np.nan)
                r["rec_detect_base"] = r["rec_detect_base_censored"] = np.nan
                if trig == "adwin" and np.isfinite(r["rec_detect"]):
                    a = int(r["first_alarm"])
                    assert np.array_equal(p[:a + 1], pb[:a + 1])
                    r["rec_detect_base"], r["rec_detect_base_censored"] = recovery_from(cb, a, L - REC_MARGIN)
                rows.append(r)
per = pd.DataFrame(rows)
keep = ["act_min_update", "stream", "seed", "variant", "acc", "acc_stable", "acc_pre500", "acc_post500", "drop",
        "majority_pre500", "purity_pre", "agree_ewmaj_pre500", "act_entropy_pre", "upd_rate_pre", "upd_rules_pre",
        "upd_rate_post", "gate_pass", "n_alarms", "detection_delay"]
E = per.merge(runs[keep].rename(columns={"act_min_update": "act"}), on=["act", "stream", "seed", "variant"],
              validate="one_to_one")
E["pur_minus_maj"] = E.purity_pre - E.majority_pre500
E.to_csv(E2 / "e2_runs.csv", index=False)


def col(act, s, v, metric):
    return E[(E.act == act) & (E.stream == s) & (E.variant == v)].set_index("seed")[metric]


# ---------------------------------------------------------------- (a) variant vs base at the same act
A = []
for act in ACTS:
    for s in STREAMS:
        for v in VARS:
            key = dict(act=act, stream=s, variant=v)
            for metric in ("deficit_post500", "deficit_post1000"):
                A.append(paired_row(col(act, s, v, metric).dropna(), RNG, metric=metric, **key))
            for metric in ("drop", "acc_stable"):
                A.append(paired_row(col(act, s, v, metric) - col(act, s, BASE, metric), RNG, metric=metric, **key))
            o, b = col(act, s, v, "rec_drift"), col(act, s, BASE, "rec_drift")
            nc = int((col(act, s, v, "rec_drift_censored") | col(act, s, BASE, "rec_drift_censored")).sum())
            A.append(paired_row(o - b, RNG, nc, metric="rec_drift", **key))
            if v == "S5_adwin_reset":
                g = E[(E.act == act) & (E.stream == s) & (E.variant == v)].dropna(subset=["rec_detect"])
                nc = int((g.rec_detect_censored.astype(bool) | g.rec_detect_base_censored.astype(bool)).sum())
                A.append(paired_row(g.rec_detect - g.rec_detect_base, RNG, nc, metric="rec_detect", **key))
TA = add_holm(pd.DataFrame(A), ["metric", "act"])
TA.to_csv(E2 / "e2_tests_a.csv", index=False)

# ---------------------------------------------------------------- (b) base(act) vs base(0.3)
B = []
for metric in ("pur_minus_maj", "agree_ewmaj_pre500", "kappa_pre500", "act_entropy_pre", "upd_rate_pre",
               "acc", "acc_stable", "acc_pre500"):
    for act in ACTS[1:]:
        for s in STREAMS:
            d = (col(act, s, BASE, metric) - col(0.3, s, BASE, metric)).dropna()
            B.append(paired_row(d, RNG, metric=metric, act=act, stream=s))
TB = add_holm(pd.DataFrame(B), ["metric"])
TB.to_csv(E2 / "e2_tests_b.csv", index=False)
print(f"(a) {len(TA)} tests, (b) {len(TB)} tests")

# ---------------------------------------------------------------- Table 5
SHORT = {"agrawal_abrupt": "Agrawal abrupt", "agrawal_gradual": "Agrawal gradual",
         "sea_abrupt": "SEA abrupt", "twod_abrupt": "2-D abrupt"}


def star_b(act, s, metric):
    if act == 0.3:
        return ""
    r = TB[(TB.act == act) & (TB.stream == s) & (TB.metric == metric)].iloc[0]
    return "*" if r.p_holm < 0.05 else ""


def cell_a(act, s, v, metric, scale=100, fmt="{:+.1f}"):
    r = TA[(TA.act == act) & (TA.stream == s) & (TA.variant == v) & (TA.metric == metric)]
    if not len(r) or r.iloc[0].n_pairs == 0:
        return "–"
    r = r.iloc[0]
    if np.isnan(r.p):
        return f"n.t. ({r.n_pairs})"
    f = lambda x: fmt.format(scale * x)
    return f"{f(r.median_diff)}{'*' if r.p_holm < 0.05 else ''} [{f(r.median_ci_lo)}, {f(r.median_ci_hi)}]"


lines = ["# Table 5 — E2: `act_min_update` sweep (5-rule Safe; 0.3 = published baseline)", "",
         "## 5a. Mechanism, base variant, 500 pre-drift samples (mean over 10 seeds)", "",
         "| Stream | act | majority | accuracy | κ | purity − majority | EW-majority agreement | activation entropy "
         "| update rate | rules updated / sample | gate passes |", "|" + "---|" * 11]
for s in STREAMS:
    for act in ACTS:
        g = E[(E.act == act) & (E.stream == s) & (E.variant == BASE)]
        lines.append("| " + " | ".join([
            SHORT[s], f"{act:g}", f"{g.majority_pre500.mean():.3f}", f"{g.acc_pre500.mean():.3f}{star_b(act, s, 'acc_pre500')}",
            f"{g.kappa_pre500.mean():.2f}{star_b(act, s, 'kappa_pre500')}",
            f"{g.pur_minus_maj.mean():+.3f}{star_b(act, s, 'pur_minus_maj')}",
            f"{g.agree_ewmaj_pre500.mean():.3f}{star_b(act, s, 'agree_ewmaj_pre500')}",
            f"{g.act_entropy_pre.mean():.3f}{star_b(act, s, 'act_entropy_pre')}",
            f"{g.upd_rate_pre.mean():.3f}{star_b(act, s, 'upd_rate_pre')}", f"{g.upd_rules_pre.mean():.2f}",
            f"{int(g.gate_pass.sum())}/10"]) + " |")
lines += ["", "* = differs from act 0.3 on the same stream (paired Wilcoxon, Holm over 16 tests per metric). "
          "Update rate = share of samples where Safe updated at least one rule's class counts. Purity is read "
          "together with the update rate: rules that are never updated keep one-hot counts (purity 1).", "",
          "## 5b. Effects vs. the base at the same act value (median paired difference [bootstrap 95% CI])", "",
          "| Stream | act | oracle reset: [drift, +500) | oracle reset: [drift, +1,000) | oracle two-state: [drift, +500) "
          "| ADWIN reset: [drift, +500) | oracle reset: stable acc. | oracle reset: Δ rec_drift (samples) |",
          "|" + "---|" * 8]
for s in STREAMS:
    for act in ACTS:
        lines.append("| " + " | ".join([
            SHORT[s], f"{act:g}", cell_a(act, s, "S5_oracle_reset", "deficit_post500"),
            cell_a(act, s, "S5_oracle_reset", "deficit_post1000"), cell_a(act, s, "S5_oracle_2st", "deficit_post500"),
            cell_a(act, s, "S5_adwin_reset", "deficit_post500"), cell_a(act, s, "S5_oracle_reset", "acc_stable"),
            cell_a(act, s, "S5_oracle_reset", "rec_drift", 1, "{:+.0f}")]) + " |")
lines += ["", "Accuracy differences in points. * = Holm p < 0.05 within metric × act value (12 tests; 4 for "
          "rec_detect), not corrected across act values. Full results: results/e2_actmin/e2_tests_{a,b}.csv. "
          "At act ≥ 0.7 (Agrawal, SEA) and ≥ 0.8 (2-D) Safe updates class counts in under 10% of samples, so "
          "after the oracle reset the rules keep all-zero counts, every rule votes 50/50 and `np.argmax` returns "
          "class 0 (replay of seed 0 at act 0.7: tied vote in 100% of the 500 post-reset samples on Agrawal and "
          "SEA). The large ± effects there are this tie-break, not faster learning: class 0 is the new majority on "
          "Agrawal (class-1 rate 0.68 → 0.37) and the minority on SEA (0.67 → 0.75)."]
(R / "table5_actmin.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))

# ---------------------------------------------------------------- Figure 4
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

COLORS = {"agrawal_abrupt": "#257de0", "agrawal_gradual": "#f47230", "sea_abrupt": "#00b894", "twod_abrupt": "#f2a600"}
MARK = {"agrawal_abrupt": "o", "agrawal_gradual": "s", "sea_abrupt": "^", "twod_abrupt": "D"}
panels = [("upd_rate_pre", BASE, "(a) update rate (pre-drift)", 1),
          ("pur_minus_maj", BASE, "(b) purity − majority rate", 1),
          ("agree_ewmaj_pre500", BASE, "(c) agreement with EW-majority", 1),
          ("deficit_post500", "S5_oracle_reset", "(d) oracle-reset gain, first 500 (points)", 100)]
def draw(figsize, k=1.0, paper=False):
    """k scales every font size; paper=True: no suptitle, shorter axis label, note points to S6."""
    fig, axes = plt.subplots(1, 4, figsize=figsize)
    for ax, (metric, v, title, scale) in zip(axes, panels):
        for s in STREAMS:
            g = E[(E.stream == s) & (E.variant == v)].groupby("act")[metric]
            # median and interquartile range: seeds split into groups at high act values, so mean ± sd
            # would run outside the possible range
            med, lo, hi = scale * g.median(), scale * g.quantile(0.25), scale * g.quantile(0.75)
            ax.errorbar(med.index, med.values, yerr=[med.values - lo.values, hi.values - med.values],
                        color=COLORS[s], marker=MARK[s], ms=5 * min(1, k + 0.15), lw=1.8 * min(1, k + 0.15),
                        capsize=2, label=SHORT[s])
        if metric in ("pur_minus_maj", "deficit_post500"):
            ax.axhline(0, color="#888888", lw=0.8, ls=":")
        ax.set_title(title.replace(", first 500 (points)", " (points)") if paper else title, fontsize=10 * k, loc="left")
        ax.set_xticks(ACTS, [f"{a:g}" for a in ACTS])
        ax.tick_params(labelsize=10 * k)
        ax.set_xlabel("act_min_update" if paper else "act_min_update (0.3 = published)", fontsize=9 * k)
        ax.grid(color="#dddddd", lw=0.6); ax.set_axisbelow(True)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, fontsize=9 * k, frameon=False)
    if not paper:                       # paper: the caption explains the tie-break artefact
        axes[3].text(0.03, 0.97, "act ≥ 0.7: tie-break artefact,\nnot learning (see Table 5)",
                     transform=axes[3].transAxes, ha="left", va="top", fontsize=7.5, color="#555555")
    if paper:
        fig.tight_layout(rect=(0, 0.1, 1, 1))
    else:
        fig.suptitle("E2: act_min_update sweep, 5-rule Safe (median and interquartile range over 10 seeds)", fontsize=11)
        fig.tight_layout(rect=(0, 0.08, 1, 0.94))
    return fig


fig = draw((13, 3.6))
fig.savefig(R / "figures" / "fig4_actmin.png", dpi=220)
plt.close(fig)
PF = Path(__file__).resolve().parent / "paper" / "figures"
PF.mkdir(parents=True, exist_ok=True)
fig = draw((7.16, 2.35), k=0.68, paper=True)
fig.savefig(PF / "fig4_actmin.pdf", metadata={"CreationDate": None})  # no timestamp: same bytes on every rebuild
plt.close(fig)
print("figure: results/figures/fig4_actmin.png")
