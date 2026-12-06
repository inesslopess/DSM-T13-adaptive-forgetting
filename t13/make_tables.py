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


# ================================================================== Paper (LaTeX) outputs
# Every table of the IEEE paper and every number quoted in its text is written here from the
# saved results, so that no result value is typed by hand:
#   paper/tables/<name>.tex  -> \input{tables/<name>} in paper/main.tex
#   paper/tables/numbers.tex -> one \newcommand per number used in the running text
# Settings (configuration, protocol constants) are read from the code, so they cannot drift from it.
# Needs the outputs of recovery_analysis.py, e2_analysis.py, e3_analysis.py (make_all.sh runs this last).
import inspect
import json
import re

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from t13 import metrics as M                                      # noqa: E402
from t13.core import SAFE_CONFIG, PA_CONFIG, VARIANTS, Policy, ADWINTrigger, run_one  # noqa: E402,F401
from t13.streams import STREAMS as BUILDERS, GRADUAL_WIDTH        # noqa: E402

PT = HERE / "paper" / "tables"
PT.mkdir(parents=True, exist_ok=True)
MACROS = {}


def macro(name, value):
    """Register a number for the paper text as \\<name> (letters only: LaTeX macro names)."""
    assert re.fullmatch(r"[A-Za-z]+", name), name
    assert name not in MACROS, f"duplicate macro {name}"
    MACROS[name] = str(value)


def write_tex(name, body):
    (PT / f"{name}.tex").write_text(
        f"% Generated by make_tables.py from t13/results; do not edit by hand.\n{body}\n", encoding="utf-8")


def f3(x):
    return f"{x:.3f}"


def thousands(x):
    return f"{int(x):,}"


def ps_y(stream, seed):
    """Saved labels of one (stream, seed) at n = 5,000 (per_sample_{A,B,C}.npz)."""
    for tag in "ABC":
        z = np.load(R / f"per_sample_{tag}.npz")
        k = f"y__{stream}__{seed}"
        if k in z.files:
            return z[k]
    raise KeyError(stream)


DRIFT, N, WARM = 2500, 5000, 200          # frozen protocol (PROTOCOL §3-4); checked against the manifest
man_A = json.loads((R / "manifest_A.json").read_text())
assert (man_A["drift_at"], man_A["n"], man_A["warmup"]) == (DRIFT, N, WARM)
SEEDS = man_A["seeds"]
CONF = sorted(k for t in (10, 20, 30) for k in
              json.loads((R / "e3_seeds30" / f"manifest_seeds{t}.json").read_text())["seeds"])

# ------------------------------------------------------------------ variants
POLICY_TXT = {"fixed": lambda kw: rf"fixed $\lambda={kw['base']:.2f}$",
              "twostate": lambda kw: rf"${Policy().fast:.2f}$ for {Policy().duration}, then ${Policy().base:.2f}$",
              "reset": lambda kw: r"all class counts $\leftarrow 0$"}
VLABEL = {"S5_base_0.99": "S5 baseline", "S5_fixed_0.95": r"S5 fixed $0.95$", "S5_fixed_0.90": r"S5 fixed $0.90$",
          "S5_oracle_2st": "S5 oracle two-state", "S5_oracle_reset": "S5 oracle reset",
          "S5_adwin_2st": "S5 ADWIN two-state", "S5_adwin_reset": "S5 ADWIN reset",
          "SU_base_0.99": "SU baseline", "SU_fixed_0.90": r"SU fixed $0.90$",
          "SU_oracle_2st": "SU oracle two-state", "SU_oracle_reset": "SU oracle reset",
          "PA_uncapped": "PA (reference)"}
TRIG = {"oracle": "oracle", "adwin": "ADWIN"}
rows = []
for v, (kind, max_rules, kw, trig) in VARIANTS.items():
    model = ("Safe" if kind == "safe" else "PA") + (f", {max_rules} rules" if max_rules else ", uncapped")
    pol = "PA consequent (no forgetting factor)" if kind == "pa" else POLICY_TXT[kw["kind"]](kw)
    rows.append(f"{VLABEL[v]} & {model} & {pol} & {TRIG.get(trig, '--')} \\\\")
write_tex("variants", "\n".join([
    r"\setlength{\tabcolsep}{3pt}", r"\begin{tabular}{@{}llp{2.6cm}l@{}}", r"\toprule",
    r"Variant & Model & Forgetting policy & Trigger \\", r"\midrule", *rows, r"\bottomrule", r"\end{tabular}"]))

# ------------------------------------------------------------------ hyperparameters
adwin_sig = inspect.signature(ADWINTrigger.__init__).parameters
run_sig = inspect.signature(run_one).parameters
hp = [(r"\multicolumn{2}{@{}l}{\emph{ENF-UnimSafe (published configuration)}}", None),
      (r"\texttt{max\_rules} (S5 / SU)", f"{SAFE_CONFIG['max_rules']} / none"),
      (r"neutral element $e$", SAFE_CONFIG["e"]),
      (r"\texttt{act\_min\_update}", SAFE_CONFIG["act_min_update"]),
      (r"\texttt{dist\_safe\_factor}", SAFE_CONFIG["dist_safe_factor"]),
      (r"\texttt{forget\_counts} $\lambda$", SAFE_CONFIG["forget_counts"]),
      (r"\texttt{tau\_merge}", SAFE_CONFIG["tau_merge"]),
      (r"merge: min.\ rules / min.\ support",
       f"{SAFE_CONFIG['min_rules_for_merge']} / {SAFE_CONFIG['min_support_for_merge']}"),
      (r"separability buffer (samples)", SAFE_CONFIG["buffer_size_separability"]),
      (r"\multicolumn{2}{@{}l}{\emph{ENF-UnimPA (reference)}}", None),
      (r"\texttt{C} / \texttt{max\_rules}", f"{PA_CONFIG['C']} / none"),
      (r"$e$ / \texttt{act\_min\_update}", f"{PA_CONFIG['e']} / {PA_CONFIG['act_min_update']}"),
      (r"\texttt{dist\_safe\_factor}", PA_CONFIG["dist_safe_factor"]),
      (r"\multicolumn{2}{@{}l}{\emph{Forgetting policies and trigger (ours)}}", None),
      (r"fixed $\lambda$", ", ".join(sorted({f"{kw['base']:.2f}" for _, _, kw, _ in VARIANTS.values()
                                             if kw["kind"] == "fixed" and "base" in kw}, reverse=True))),
      (r"two-state $\lambda_{\mathrm{fast}}$ / duration", f"{Policy().fast:.2f} / {Policy().duration} samples"),
      (r"ADWIN $\delta$ / clock", f"{adwin_sig['delta'].default} / {adwin_sig['clock'].default}"),
      (r"\multicolumn{2}{@{}l}{\emph{Protocol (ours)}}", None),
      (r"warm-up (learned, not scored)", f"{run_sig['warmup'].default} samples"),
      (r"window / recovery hold", f"{M.ROLL} / {M.SUSTAIN} samples"),
      (r"finish-line margin", M.REC_MARGIN),
      (r"gradual drift width", f"{GRADUAL_WIDTH} samples"),
      (r"seeds", f"{SEEDS[0]}--{SEEDS[-1]} (confirmatory: {CONF[0]}--{CONF[-1]})")]
assert run_sig["warmup"].default == WARM
body = [r"\begin{tabular}{@{}lr@{}}", r"\toprule", r"Parameter & Value \\", r"\midrule"]
for k, val in hp:
    body.append(f"{k} \\\\" if val is None else f"{k} & {val} \\\\")
write_tex("hyperparameters", "\n".join(body + [r"\bottomrule", r"\end{tabular}"]))

# ------------------------------------------------------------------ streams
STREAM_TXT = {
    "agrawal_abrupt": ("Agrawal, abrupt", "function 0 $\\to$ 1 (age $\\to$ age + salary)"),
    "agrawal_gradual": ("Agrawal, gradual", f"as above, sigmoid of width {GRADUAL_WIDTH}"),
    "sea_abrupt": ("SEA, abrupt", r"threshold $\theta$: $8 \to 7$"),
    "twod_abrupt": ("2-D, abrupt", r"linear boundary rotates; 2\% label noise"),
    "cda_stationary": ("Stationary control", r"none: function 0 in both halves"),
}
rows = []
for s, (label, change) in STREAM_TXT.items():
    d = BUILDERS[s](0, 50, 25).X.shape[1]                        # feature count from the generator itself
    pre = np.mean([ps_y(s, k)[DRIFT - M.PRE:DRIFT].mean() for k in SEEDS])
    post = np.mean([ps_y(s, k)[DRIFT:DRIFT + M.POST].mean() for k in SEEDS])
    key = re.sub(r"[^A-Za-z]", "", s.title())
    macro(f"PrePos{key}", f"{pre:.2f}")
    macro(f"PostPos{key}", f"{post:.2f}")
    rows.append(f"{label} & {d} & {change} & {pre:.2f} / {post:.2f} \\\\")
write_tex("streams", "\n".join([
    r"\setlength{\tabcolsep}{3pt}", r"\begin{tabular}{@{}lcp{2.7cm}c@{}}", r"\toprule",
    r"Stream & $d$ & Concept change at $t = 2{,}500$ & $P(y{=}1)$ before / after \\", r"\midrule",
    *rows, r"\bottomrule", r"\end{tabular}"]))

# ------------------------------------------------------------------ reproduction of the published accuracies
rep = pd.read_csv(R / "reproduction.csv")
SNAME = {"ConceptDrift_Agrawal": "ConceptDrift\\_Agrawal", "Agrawal_synth": "Agrawal", "Elec2_real": "Elec2"}
rows = [f"{SNAME[r.stream]} & {r.model} & {thousands(r.n)} & {r.published:.3f} & "
        f"{r.step0_published_pipeline:.3f} & {r.step1_warmup_scaling:.3f} & "
        f"{r.step2_plus_warmup_not_scored:.3f} \\\\" for r in rep.itertuples()]
write_tex("reproduction", "\n".join([
    r"\setlength{\tabcolsep}{3.5pt}", r"\begin{tabular}{@{}llrcccc@{}}", r"\toprule",
    r"Stream & Model & $n$ & Paper & (0) & (1) & (2) \\", r"\midrule",
    *rows, r"\bottomrule", r"\end{tabular}"]))
step0_dev = (rep.step0_published_pipeline.round(3) - rep.published).abs().max()
ours_dev = max((rep[c].round(3) - rep.published).abs().max()
               for c in ["step1_warmup_scaling", "step2_plus_warmup_not_scored"])
assert step0_dev == 0, "published pipeline no longer reproduces the paper to 3 decimals"
macro("ScalingEffectMax", f"{ours_dev:.3f}")

# ------------------------------------------------------------------ frozen (M8) recovery measure, why it was replaced
C_rec = pd.read_csv(R / "review" / "C_recovery.csv")
cr = C_rec[C_rec.stream == "agrawal_abrupt"].set_index("variant")
macro("FrozenRecBase", f"{cr.loc['S5_base_0.99', 'median_recovery']:,.1f}")
macro("FrozenRecFast", f"{cr.loc['S5_fixed_0.95', 'median_recovery']:,.1f}")
macro("FrozenRecoveredBase", int(cr.loc["S5_base_0.99", "recovered"]))
macro("FrozenRecoveredFast", int(cr.loc["S5_fixed_0.95", "recovered"]))

# ------------------------------------------------------------------ environments (from the run manifests)
man_E3 = json.loads((R / "e3_n20000" / "manifest_agr_s0.json").read_text())
def env_text(m):
    """'Python x.y.z, <OS>' from a run manifest (platform.platform() string)."""
    plat = m["platform"]
    os_ = "Windows 11" if plat.startswith("Windows-11") else ("macOS (arm64)" if plat.startswith("macOS") and "arm64" in plat
                                                               else plat)
    return f"Python {m['python']}, {os_}"


macro("EnvMeight", env_text(man_A))
macro("EnvFinal", env_text(man_E3))
macro("NumpyVersion", man_A["numpy"])
macro("PandasVersion", man_A["pandas"])
macro("NSeeds", len(SEEDS))

# ------------------------------------------------------------------ write numbers.tex
lines = ["% Generated by make_tables.py from t13/results; do not edit by hand.",
         "% One macro per number quoted in the paper text."]
lines += [f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in sorted(MACROS.items())]
(PT / "numbers.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"paper tables: {sorted(p.name for p in PT.glob('*.tex'))}; {len(MACROS)} macros")
