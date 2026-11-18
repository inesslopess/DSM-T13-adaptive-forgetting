"""Tables 1 and 2 for the M8 report, built from results/ (run analyse.py first).

Table 1 — change vs the baseline, per stream: mean paired difference in accuracy
          (percentage points) in the first 500 post-drift samples and in the stable
          period, with the bootstrap 95% CI of the median difference; * = Holm p < 0.05.
Table 2 — mechanism diagnostics of the two Safe baselines (mean over 10 seeds).
Table 3 — false-adaptation cost on the stationary control (paper's ConceptDrift_Agrawal)
          and runtime per sample including detector overhead (M5 §11).

Outputs: results/table{1,2,3}_*.{csv,md}
"""
import sys
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")   # Windows consoles default to cp1252 (no Δ, ≥)

R = Path(__file__).resolve().parent / "results"
runs = pd.read_csv(R / "runs_all.csv")
T_all = pd.read_csv(R / "wilcoxon_holm.csv")
T = T_all[T_all.family == "drift"]

STREAMS = ["agrawal_abrupt", "agrawal_gradual", "sea_abrupt", "twod_abrupt"]
SHORT = {"agrawal_abrupt": "Agrawal abrupt", "agrawal_gradual": "Agrawal gradual",
         "sea_abrupt": "SEA abrupt", "twod_abrupt": "2-D abrupt"}
ROWS = [("S5_fixed_0.95", "fixed λ=0.95"), ("S5_fixed_0.90", "fixed λ=0.90"),
        ("S5_oracle_2st", "oracle two-state"), ("S5_oracle_reset", "oracle reset"),
        ("S5_adwin_2st", "ADWIN two-state"), ("S5_adwin_reset", "ADWIN reset"),
        ("SU_fixed_0.90", "uncapped: fixed λ=0.90"), ("SU_oracle_2st", "uncapped: oracle two-state"),
        ("SU_oracle_reset", "uncapped: oracle reset")]
METRICS = [("acc_post500", "post"), ("acc_stable", "stable")]


def cell(row):
    star = "*" if row.p_holm < 0.05 else ""
    return (f"{100 * row.mean_diff:+.1f}{star} "
            f"[{100 * row.median_ci_lo:+.1f}, {100 * row.median_ci_hi:+.1f}]")


# ------------------------------------------------------------------ Table 1
t1, t1_md = [], []
for v, label in ROWS:
    rec, md = {"variant": v, "label": label}, [label]
    for s in STREAMS:
        for m, tag in METRICS:
            r = T[(T.stream == s) & (T.variant == v) & (T.metric == m)].iloc[0]
            rec[f"{s}_{tag}_mean_diff"] = r.mean_diff
            rec[f"{s}_{tag}_median_ci"] = f"[{r.median_ci_lo:.4f}, {r.median_ci_hi:.4f}]"
            rec[f"{s}_{tag}_p_holm"] = r.p_holm
            md.append(cell(r))
    t1.append(rec)
    t1_md.append(md)
pd.DataFrame(t1).to_csv(R / "table1_delta_acc.csv", index=False)

head = ["Variant (vs its own baseline)"] + [f"{SHORT[s]} Δ{tag}" for s in STREAMS for _, tag in METRICS]
lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
lines += ["| " + " | ".join(r) + " |" for r in t1_md]
note = ("Δ = mean paired difference vs. the baseline (S5_base_0.99 for 5-rule rows, SU_base_0.99 for "
        "uncapped rows) in accuracy points; [ ] = bootstrap 95% CI of the median paired difference; "
        "post = first 500 samples after the drift, stable = samples 200–2,500; "
        "* = Wilcoxon signed-rank, Holm-adjusted p < 0.05 (10 seeds).")
(R / "table1_delta_acc.md").write_text("\n".join(lines) + "\n\n" + note + "\n", encoding="utf-8")

# ------------------------------------------------------------------ Table 2
cols = {"majority_rate": "majority rate", "acc": "Safe acc", "ewmaj_acc": "EW-majority acc",
        "agree_ewmaj": "agree EW-majority",
        "kappa": "kappa", "act_entropy_pre": "activation entropy", "purity_pre": "rule purity",
        "margin_pre": "vote margin",
        "gate_pass": "gate passes (/10)", "cp_change_stable": "class-prob change / 100 samples",
        "n_rules_final": "rules (final)"}
t2 = []
for v, vlabel in [("S5_base_0.99", "Safe, 5 rules"), ("SU_base_0.99", "Safe, uncapped")]:
    for s in STREAMS:
        g = runs[(runs.stream == s) & (runs.variant == v)]
        rec = {"model": vlabel, "stream": SHORT[s]}
        for c, lab in cols.items():
            rec[lab] = int(g[c].sum()) if c == "gate_pass" else g[c].mean()
        rec["PA acc (reference)"] = runs[(runs.stream == s) & (runs.variant == "PA_uncapped")]["acc"].mean()
        t2.append(rec)
t2 = pd.DataFrame(t2)
t2.to_csv(R / "table2_mechanism.csv", index=False)
fmt = t2.copy()
for c in fmt.columns[2:]:
    if c == "rules (final)":
        fmt[c] = fmt[c].map(lambda x: f"{x:.1f}")
    elif c != "gate passes (/10)":
        fmt[c] = fmt[c].map(lambda x: f"{x:.3f}")
md = ["| " + " | ".join(fmt.columns) + " |", "|" + "---|" * len(fmt.columns)]
md += ["| " + " | ".join(str(x) for x in r) + " |" for r in fmt.itertuples(index=False)]
note2 = ("EW-majority = predicts the class with the larger exponentially weighted count (λ = 0.99), "
         "i.e. the recent class prior, ignoring x. "
         "Means over 10 seeds (whole scored stream for majority rate, accuracy and agreement; "
         "500 pre-drift samples for entropy and purity; stable period for class-probability change). "
         "Activation entropy is normalised (1 = all rules fire equally); vote margin = gap between the two class scores of the activation-weighted vote. Gate = pre-drift accuracy ≥ "
         "majority + 0.05 and drop ≥ 0.05.")
(R / "table2_mechanism.md").write_text("\n".join(md) + "\n\n" + note2 + "\n", encoding="utf-8")
# ------------------------------------------------------------------ Table 3
C = T_all[(T_all.family == "control")]
ctrl = runs[runs.stream == "cda_stationary"]
t3 = []
if len(ctrl):
    for v in ["S5_base_0.99", "S5_fixed_0.95", "S5_fixed_0.90", "S5_oracle_2st", "S5_oracle_reset",
              "S5_adwin_2st", "S5_adwin_reset", "SU_base_0.99", "SU_fixed_0.90", "SU_oracle_2st",
              "SU_oracle_reset", "PA_uncapped"]:
        g = ctrl[ctrl.variant == v]
        rec = {"variant": v, "acc": g.acc.mean(), "acc_sd": g.acc.std(),
               "false alarms / run": g.n_alarms.mean(), "runs with ≥1 alarm": int((g.n_alarms > 0).sum()),
               "class-prob change / 100": g.cp_change_stable.mean()}
        for m, lab in [("acc", "Δacc"), ("acc_post500", "Δacc after nominal point")]:
            r = C[(C.variant == v) & (C.metric == m)]
            rec[lab] = (f"{100 * r.mean_diff.iloc[0]:+.1f}{'*' if r.p_holm.iloc[0] < 0.05 else ''}"
                        if len(r) else "—")
        for s_ in ["ms_per_sample", "ms_detector_per_sample", "ms_total_per_sample"]:
            rec[s_] = runs[runs.variant == v][s_].mean()          # all streams
        t3.append(rec)
    t3 = pd.DataFrame(t3)
    t3.to_csv(R / "table3_control_runtime.csv", index=False)
    f3 = t3.copy()
    for c in f3.columns:
        if f3[c].dtype.kind == "f":
            f3[c] = f3[c].map(lambda x: "—" if pd.isna(x) else f"{x:.3f}")
    md3 = ["| " + " | ".join(f3.columns) + " |", "|" + "---|" * len(f3.columns)]
    md3 += ["| " + " | ".join(str(x) for x in r) + " |" for r in f3.itertuples(index=False)]
    note3 = ("Stationary control: paper's ConceptDrift_Agrawal (function 0 before and after; 10 seeds). "
             "Every alarm is false; the oracle variants are forced to act at the nominal point 2,500, so "
             "'Δacc after nominal point' is the cost of an unnecessary forgetting action. Δ in accuracy "
             "points vs. the same-family baseline, * = Holm p < 0.05 (control family). Runtime: mean over "
             "all five streams, ms per sample; detector = ADWIN update + policy action.")
    (R / "table3_control_runtime.md").write_text("\n".join(md3) + "\n\n" + note3 + "\n", encoding="utf-8")
    print((R / "table3_control_runtime.md").read_text(encoding="utf-8"))
print((R / "table1_delta_acc.md").read_text(encoding="utf-8"))
print((R / "table2_mechanism.md").read_text(encoding="utf-8"))
