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

# ================================================================== Results tables (paper Section V)
REC = pd.read_csv(R / "recovery" / "recovery_tests.csv")
RRUN = pd.read_csv(R / "recovery" / "recovery_runs.csv")
WH = pd.read_csv(R / "wilcoxon_holm.csv")
E3T = pd.read_csv(R / "e3_n20000" / "e3_tests.csv")
E3R = pd.read_csv(R / "e3_n20000" / "e3_runs.csv")
S30 = pd.read_csv(R / "e3_seeds30" / "seeds30_tests.csv")
E2T_A = pd.read_csv(R / "e2_actmin" / "e2_tests_a.csv")
E2T_B = pd.read_csv(R / "e2_actmin" / "e2_tests_b.csv")
E2R = pd.read_csv(R / "e2_actmin" / "e2_runs.csv")
SM = pd.read_csv(R / "summary_mean.csv")
DRIFT_S = ["agrawal_abrupt", "agrawal_gradual", "sea_abrupt", "twod_abrupt"]
SNAME5 = {"agrawal_abrupt": "Agrawal abrupt", "agrawal_gradual": "Agrawal gradual", "sea_abrupt": "SEA abrupt",
          "twod_abrupt": "2-D abrupt", "cda_stationary": "Stationary control"}
SHORTS = {"agrawal_abrupt": "Agr.\\ abrupt", "agrawal_gradual": "Agr.\\ gradual", "sea_abrupt": "SEA",
          "twod_abrupt": "2-D", "cda_stationary": "Control"}
KEYS = {"agrawal_abrupt": "AgrA", "agrawal_gradual": "AgrG", "sea_abrupt": "Sea", "twod_abrupt": "Twod",
        "cda_stationary": "Ctrl"}
BASE_OF = lambda v: "SU_base_0.99" if v.startswith("SU") else "S5_base_0.99"
FAM_OF = lambda v: "SU" if v.startswith("SU") else "S5"


def num(x, dec=1, sign=True):
    """Number in math mode with a true minus sign; -0.0 is shown as +0.0."""
    if round(x, dec) == 0:
        x = 0.0
    return f"${x:+.{dec}f}$" if sign else f"${x:.{dec}f}$"


def raw(x, dec=1, sign=True):
    """The same number for the running text (macro value, no $ so it works in and out of math)."""
    if round(x, dec) == 0:
        x = 0.0
    return (f"{x:+.{dec}f}" if sign else f"{x:.{dec}f}").replace("-", "$-$", 1) if x < 0 else (
        f"{x:+.{dec}f}" if sign else f"{x:.{dec}f}")


def star(r):
    return "$^{*}$" if (r is not None and pd.notna(r.p_holm) and r.p_holm < 0.05) else ""


def tcell(r, scale=100, dec=1, ci=True):
    """median paired difference, * = Holm p < 0.05, [bootstrap 95% CI]; '--' when there is no test."""
    if r is None or r.n_pairs == 0:
        return "--"
    if pd.isna(r.p):
        return f"n.t."
    c = f"{num(scale * r.median_diff, dec)}{star(r)}"
    if ci:
        c += f" [{num(scale * r.median_ci_lo, dec)}, {num(scale * r.median_ci_hi, dec)}]"
    return c


def one(df, **kw):
    m = df
    for k, v in kw.items():
        m = m[m[k] == v]
    assert len(m) <= 1, kw
    return m.iloc[0] if len(m) else None


def rec_t(stream, variant, metric, group="drift"):
    return one(REC, group=group, stream=stream, variant=variant, metric=metric)


def wh_t(stream, variant, metric, family="drift"):
    return one(WH, family=family, stream=stream, variant=variant, metric=metric, baseline=BASE_OF(variant))


def macro_test(name, r, scale=100, dec=1, ci=True, p=False):
    """\\<name> = median (with star), \\<name>Lo / \\<name>Hi = CI ends, \\<name>P / \\<name>PHolm = p-values."""
    macro(name, raw(scale * r.median_diff, dec) + ("$^{*}$" if r.p_holm < 0.05 else ""))
    if ci:
        macro(name + "Lo", raw(scale * r.median_ci_lo, dec))
        macro(name + "Hi", raw(scale * r.median_ci_hi, dec))
    if p:
        macro(name + "P", f"{r.p:.3f}" if r.p >= 0.001 else f"{r.p:.1e}")
        macro(name + "PHolm", f"{r.p_holm:.3f}" if r.p_holm >= 0.001 else f"{r.p_holm:.1e}")


# ------------------------------------------------------------------ Table: effects of every policy (n = 5,000)
EFF_V = [("S5_fixed_0.95", "fixed $\\lambda=0.95$"), ("S5_fixed_0.90", "fixed $\\lambda=0.90$"),
         ("S5_oracle_2st", "oracle two-state"), ("S5_oracle_reset", "oracle reset"),
         ("S5_adwin_2st", "ADWIN two-state"), ("S5_adwin_reset", "ADWIN reset"),
         ("SU_oracle_reset", "SU oracle reset")]
rows = []
for st in DRIFT_S:
    rows.append(f"\\multicolumn{{6}}{{@{{}}l}}{{\\emph{{{SNAME5[st]}}}}} \\\\")
    for v, lab in EFF_V:
        alarm = tcell(rec_t(st, v, "deficit_alarm500")) if "adwin" in v else "--"
        rows.append(" & ".join([f"\\quad {lab}", tcell(rec_t(st, v, "deficit_post500")),
                                tcell(rec_t(st, v, "deficit_post1000")), alarm,
                                tcell(wh_t(st, v, "acc_stable")),
                                tcell(rec_t(st, v, "rec_drift"), scale=1, dec=0)]) + " \\\\")
write_tex("effects", "\n".join([
    r"\setlength{\tabcolsep}{4pt}", r"\begin{tabular}{@{}lccccc@{}}", r"\toprule",
    r"& \multicolumn{4}{c}{$\Delta$ accuracy vs.\ baseline (points)} & $\Delta$ rec\_drift \\",
    r"\cmidrule(lr){2-5}",
    r"Variant & $[t_d, t_d{+}500)$ & $[t_d, t_d{+}1000)$ & $[t_a, t_a{+}500)$ & stable & (samples) \\",
    r"\midrule", *rows, r"\bottomrule", r"\end{tabular}"]))

# ------------------------------------------------------------------ Table: recovery and detection
rows = []
for st in DRIFT_S + ["cda_stationary"]:
    b = RRUN[(RRUN.stream == st) & (RRUN.variant == "S5_base_0.99")]
    ad = runs[(runs.stream == st) & (runs.variant == "S5_adwin_reset")]
    a2 = RRUN[(RRUN.stream == st) & (RRUN.variant == "S5_adwin_2st")]
    ar = RRUN[(RRUN.stream == st) & (RRUN.variant == "S5_adwin_reset")]
    if st == "cda_stationary":
        detected, delay, before, drd = "--", "--", "--", "--"
        false = f"{int((ad.n_alarms > 0).sum())}/{len(ad)}"
        recb = "--"; floor = "--"
    else:
        ndet = int(ar.first_alarm.notna().sum())
        detected = f"{ndet}/{len(ar)}"
        delay = f"{ad.detection_delay.dropna().median():,.0f}"
        false = f"{int((ad.alarms_pre_drift > 0).sum())}/{len(ad)}"
        before = f"{int(a2.recovered_before_alarm.sum())} / {int(ar.recovered_before_alarm.sum())}"
        cells = [tcell(rec_t(st, v, "rec_detect"), scale=1, dec=0, ci=False) for v in ("S5_adwin_2st", "S5_adwin_reset")]
        drd = " / ".join(cells)
        recb = f"{b.rec_drift.median():.0f}"; floor = f"{int((b.rec_drift == 199).sum())}/{len(b)}"
        macro(f"Det{KEYS[st]}", ndet)
        macro(f"Delay{KEYS[st]}", delay)
        macro(f"Before{KEYS[st]}", int(ar.recovered_before_alarm.sum()))
        macro(f"Floor{KEYS[st]}", int((b.rec_drift == 199).sum()))
        macro(f"RecBase{KEYS[st]}", recb)
    rows.append(f"{SHORTS[st]} & {recb} & {floor} & {false} & {detected} & {delay} & {before} & {drd} \\\\")
write_tex("recovery", "\n".join([
    r"\setlength{\tabcolsep}{2.5pt}", r"\begin{tabular}{@{}lccccccc@{}}", r"\toprule",
    r"& \multicolumn{2}{c}{baseline rec\_drift} & \multicolumn{5}{c}{ADWIN (S5)} \\",
    r"\cmidrule(lr){2-3}\cmidrule(lr){4-8}",
    r"Stream & median & floor & false & det. & delay & before & $\Delta$ rec\_detect \\",
    r"\midrule", *rows, r"\bottomrule", r"\end{tabular}"]))
macro("FalseAlarmRuns", int((runs[runs.variant.str.contains("adwin")].alarms_pre_drift > 0).sum()))
macro("CtrlAlarmRuns", int((runs[(runs.stream == "cda_stationary") & runs.variant.str.contains("adwin")].n_alarms > 0).sum()))
for v, k in (("S5_adwin_2st", "TwoState"), ("S5_adwin_reset", "Reset")):
    g = RRUN[(RRUN.stream == "agrawal_abrupt") & (RRUN.variant == v)].detect_share.dropna()
    macro(f"Share{k}AgrA", f"{g.median():.0f}")
    macro(f"ShareN{k}AgrA", len(g))
fl = [int((RRUN[(RRUN.stream == st) & (RRUN.variant == v)].rec_drift == 199).sum())
      for st in ("sea_abrupt", "twod_abrupt") for v in RRUN.variant.unique() if v != "PA_uncapped"]
macro("FloorSeaTwodMin", min(fl)); macro("FloorSeaTwodMax", max(fl))
rd = [rec_t(st, v, "rec_detect").median_diff for st in ("agrawal_abrupt", "agrawal_gradual")
      for v in ("S5_adwin_2st", "S5_adwin_reset")]
assert len(set(rd)) == 1      # the text gives one value for both ADWIN policies on both Agrawal streams
macro("RecDetectAgr", raw(rd[0], dec=0))

# ------------------------------------------------------------------ Table: mechanism (500 pre-drift samples)
ED = pd.read_csv(R / "review" / "E_predrift_diagnostics.csv").set_index("stream")
rows = []
for st in DRIFT_S:
    e = ED.loc[st]
    g = e["gate_S5/SU/PA"].replace(" ", "")
    rows.append(f"{SHORTS[st]} & {f3(e.majority_pre500)} & {f3(e.safe_acc_pre500)} & {e.kappa_pre500:.2f} & "
                f"{f3(e.agree_ewmaj_pre500)} & {f3(e.act_entropy_pre500)} & {f3(e.purity_pre500)} & {g} \\\\")
write_tex("mechanism", "\n".join([
    r"\setlength{\tabcolsep}{3pt}", r"\begin{tabular}{@{}lccccccc@{}}", r"\toprule",
    r"Stream & majority & accuracy & $\kappa$ & agree EW & entropy & purity & gate \\",
    r"\midrule", *rows, r"\bottomrule", r"\end{tabular}"]))
macro("EntropyMin", f3(ED.act_entropy_pre500.min())); macro("EntropyMax", f3(ED.act_entropy_pre500.max()))
macro("AgreeTwod", f3(ED.loc["twod_abrupt", "agree_ewmaj_pre500"]))
PRIOR_S = ["agrawal_abrupt", "agrawal_gradual", "sea_abrupt"]     # the streams where Safe tracks the prior
macro("KappaPriorMax", f"{ED.loc[PRIOR_S, 'kappa_pre500'].abs().max():.2f}")
macro("AgreePriorMin", f3(ED.loc[PRIOR_S, "agree_ewmaj_pre500"].min()))
assert (ED.loc[PRIOR_S, "agree_ewmaj_pre500"] == 1).all()   # the text says: in every pre-drift sample
for k, n in zip(("SFive", "SU", "PA"), ED.loc["twod_abrupt", "gate_S5/SU/PA"].split("/")):
    macro(f"GateTwod{k}", int(n))
macro("KappaWholeAgrA", f3(runs[(runs.stream == "agrawal_abrupt") & (runs.variant == "S5_base_0.99")].kappa.mean()))
s5 = SM[SM.variant == "S5_base_0.99"]
assert (s5.rule_turnover_stable == 0).all()
macro("TurnoverSFive", f"{s5.rule_turnover_stable.max():.1f}")
cp = SM.set_index(["stream", "variant"]).cp_change_stable
macro("CpBase", f3(cp["agrawal_abrupt", "S5_base_0.99"]))
macro("CpFast", f3(cp["agrawal_abrupt", "S5_fixed_0.95"]))
macro("CpSlow", f3(cp["agrawal_abrupt", "S5_fixed_0.90"]))
cpt = WH[(WH.metric == "cp_change_stable") & WH.variant.str.contains("fixed")]
macro("CpTestsSig", int((cpt.p_holm < 0.05).sum())); macro("CpTestsAll", len(cpt))

# ------------------------------------------------------------------ Discussion support (post-hoc, descriptive; PROTOCOL 6 Dec)
# (a) feature weights and largest activation of the 5-rule baseline (rule_weights_check.py)
HW = pd.read_csv(R / "review" / "H_rule_weights.csv")
assert HW.preds_match_saved.all()
for st in DRIFT_S:
    h = HW[HW.stream == st]
    macro(f"WUniSeeds{KEYS[st]}", int(h.all_w_uniform.sum()))
    macro(f"WBound{KEYS[st]}", f3(h.bound.iloc[0]))
    assert (h[h.all_w_uniform].max_act_max <= h.bound.iloc[0] + 1e-9).all()   # the bound holds where w = 1/d
macro("WUniSeedsAll", int(HW.all_w_uniform.sum())); macro("WRunsAll", len(HW))


# (b) when the baseline's prediction first switches to class 0 after the drift (saved predictions)
def first_zero_after_drift(st, seed, v="S5_base_0.99"):
    z = np.where(PS[f"pred__{st}__{seed}__{v}"][DRIFT:] == 0)[0]
    return int(z[0]) if len(z) else None


PS = {}
for tag in "ABC":
    with np.load(R / f"per_sample_{tag}.npz") as z:
        PS.update({k: z[k] for k in z.files if k.startswith("pred__")})
sw = [first_zero_after_drift("agrawal_abrupt", k) for k in SEEDS]
macro("SwitchAgrA", f"{np.median(sw):.0f}"); macro("SwitchAgrAMin", min(sw)); macro("SwitchAgrAMax", max(sw))
macro("SeaNeverZero", sum(first_zero_after_drift("sea_abrupt", k) is None for k in SEEDS))


def zero_share(st, v, a, b):
    return np.mean([np.mean(PS[f"pred__{st}__{k}__{v}"][DRIFT + a:DRIFT + b] == 0) for k in SEEDS])


macro("BaseZeroFirstAgrA", f"{zero_share('agrawal_abrupt', 'S5_base_0.99', 0, 100):.2f}")
macro("ResetZeroFirstAgrA", f"{zero_share('agrawal_abrupt', 'S5_oracle_reset', 0, 100):.2f}")
macro("BaseZeroLateAgrA", f"{zero_share('agrawal_abrupt', 'S5_base_0.99', 100, 500):.2f}")

# ------------------------------------------------------------------ Table: stationary control and runtime
T3 = pd.read_csv(R / "table3_control_runtime.csv").set_index("variant")
rows = []
for v, lab in [("S5_base_0.99", "S5 baseline"), ("S5_fixed_0.95", "S5 fixed $0.95$"), ("S5_fixed_0.90", "S5 fixed $0.90$"),
               ("S5_oracle_2st", "S5 oracle two-state"), ("S5_oracle_reset", "S5 oracle reset"),
               ("S5_adwin_2st", "S5 ADWIN two-state"), ("S5_adwin_reset", "S5 ADWIN reset"),
               ("SU_base_0.99", "SU baseline"), ("SU_fixed_0.90", "SU fixed $0.90$"),
               ("SU_oracle_2st", "SU oracle two-state"), ("SU_oracle_reset", "SU oracle reset"),
               ("PA_uncapped", "PA (reference)")]:
    t = T3.loc[v]
    d5 = "--" if "base" in v or v == "PA_uncapped" else tcell(rec_t("cda_stationary", v, "deficit_post500", "control"), ci=False)
    rows.append(f"{lab} & {int(t['runs with ≥1 alarm'])}/10 & {d5} & {t.ms_total_per_sample:.3f} & "
                f"{t.ms_detector_per_sample:.3f} \\\\")
write_tex("control_runtime", "\n".join([
    r"\setlength{\tabcolsep}{3pt}", r"\begin{tabular}{@{}lcccc@{}}", r"\toprule",
    r"& \multicolumn{2}{c}{Stationary control} & \multicolumn{2}{c}{ms per sample} \\",
    r"\cmidrule(lr){2-3}\cmidrule(lr){4-5}",
    r"Variant & alarms & $\Delta$ next 500 & total & detector \\",
    r"\midrule", *rows, r"\bottomrule", r"\end{tabular}"]))
for v, k in (("S5_oracle_2st", "TwoState"), ("S5_oracle_reset", "Reset"), ("S5_fixed_0.90", "Slow"), ("S5_fixed_0.95", "Fast")):
    macro_test(f"Ctrl{k}", rec_t("cda_stationary", v, "deficit_post500", "control"), ci=False)
macro("MsSFive", f"{T3.loc['S5_base_0.99', 'ms_total_per_sample']:.2f}")
macro("MsSU", f"{T3.loc['SU_base_0.99', 'ms_total_per_sample']:.2f}")
macro("MsPA", f"{T3.loc['PA_uncapped', 'ms_total_per_sample']:.2f}")
macro("MsDetMax", f"{T3.ms_detector_per_sample.max():.3f}")
macro("RulesSUMin", f"{runs[runs.variant == 'SU_base_0.99'].groupby('stream').n_rules_final.mean().min():.0f}")
macro("RulesSUMax", f"{runs[runs.variant == 'SU_base_0.99'].groupby('stream').n_rules_final.mean().max():.0f}")

# ------------------------------------------------------------------ main-result and other in-text numbers (n = 5,000)
macro_test("ResetGain", rec_t("agrawal_abrupt", "S5_oracle_reset", "deficit_post500"))
macro("ResetGainAbs", raw(100 * rec_t("agrawal_abrupt", "S5_oracle_reset", "deficit_post500").median_diff, 1))   # no star (abstract)
macro_test("ResetGainK", rec_t("agrawal_abrupt", "S5_oracle_reset", "deficit_post1000"))
macro_test("ResetGainSU", rec_t("agrawal_abrupt", "SU_oracle_reset", "deficit_post500"))
macro_test("ResetRec", rec_t("agrawal_abrupt", "S5_oracle_reset", "rec_drift"), scale=1, dec=0, p=True)
macro("ResetRecFamily", int(rec_t("agrawal_abrupt", "S5_oracle_reset", "rec_drift").family_size))
for st in ("agrawal_gradual", "sea_abrupt", "twod_abrupt"):
    macro_test(f"ResetGain{KEYS[st]}", rec_t(st, "S5_oracle_reset", "deficit_post500"), ci=False)
macro_test("FastGain", rec_t("agrawal_abrupt", "S5_fixed_0.95", "deficit_post500"))
macro_test("FastGainK", rec_t("agrawal_abrupt", "S5_fixed_0.95", "deficit_post1000"))
macro_test("FastStable", wh_t("agrawal_abrupt", "S5_fixed_0.95", "acc_stable"), p=True)
other = [wh_t(st, "S5_fixed_0.95", "acc_stable") for st in DRIFT_S[1:]]
macro("FastStableOtherPHolm", f"{min(r.p_holm for r in other):.3f}")
macro_test("FastRec", rec_t("agrawal_abrupt", "S5_fixed_0.95", "rec_drift"), scale=1, dec=0, p=True)
slow = [wh_t(st, "S5_fixed_0.90", "acc_stable") for st in DRIFT_S]
assert all(r.p_holm < 0.05 for r in slow)
macro("SlowStableMin", raw(100 * max(r.median_diff for r in slow)))     # least negative
macro("SlowStableMax", raw(100 * min(r.median_diff for r in slow)))     # most negative
macro_test("SlowKAgrA", rec_t("agrawal_abrupt", "S5_fixed_0.90", "deficit_post1000"), ci=False)
macro_test("SlowKAgrG", rec_t("agrawal_gradual", "S5_fixed_0.90", "deficit_post1000"), ci=False)
macro_test("OracleTwoAgrG", rec_t("agrawal_gradual", "S5_oracle_2st", "deficit_post500"))
macro_test("AdTwoAlarmAgrA", rec_t("agrawal_abrupt", "S5_adwin_2st", "deficit_alarm500"), ci=False)
macro_test("AdTwoAlarmAgrG", rec_t("agrawal_gradual", "S5_adwin_2st", "deficit_alarm500"), ci=False)
macro_test("AdResetAlarmAgrA", rec_t("agrawal_abrupt", "S5_adwin_reset", "deficit_alarm500"), ci=False)
macro_test("AdResetAlarmAgrG", rec_t("agrawal_gradual", "S5_adwin_reset", "deficit_alarm500"), ci=False)
macro_test("AdResetAlarmSea", rec_t("sea_abrupt", "S5_adwin_reset", "deficit_alarm500"), ci=False)

# ------------------------------------------------------------------ Table: validation at n = 20,000
E3_V = [("agrawal_abrupt", "S5_oracle_reset", "oracle reset"), ("agrawal_abrupt", "S5_adwin_reset", "ADWIN reset"),
        ("agrawal_abrupt", "S5_adwin_2st", "ADWIN two-state"), ("agrawal_abrupt", "S5_fixed_0.95", "fixed $\\lambda=0.95$"),
        ("twod_abrupt", "SU_oracle_reset", "SU oracle reset"), ("twod_abrupt", "PA_uncapped", "PA vs.\\ SU baseline")]
rows, cur = [], None
for st, v, lab in E3_V:
    if st != cur:
        cur = st
        hdr = "Agrawal abrupt (5-rule Safe)" if st == "agrawal_abrupt" else "2-D abrupt (uncapped Safe)"
        rows.append(f"\\multicolumn{{7}}{{@{{}}l}}{{\\emph{{{hdr}}}}} \\\\")
    e = lambda m: one(E3T, stream=st, variant=v, metric=m)
    n5 = tcell(rec_t(st, v, "deficit_post500"), ci=False) if v != "PA_uncapped" else "--"
    rows.append(" & ".join([f"\\quad {lab}", tcell(e("deficit_post500")), n5, tcell(e("deficit_post1000")),
                            tcell(e("deficit_alarm500")) if "adwin" in v else "--",
                            tcell(e("acc_stable"), ci=False), tcell(e("acc")),
                            tcell(e("rec_drift"), scale=1, dec=0) if v != "PA_uncapped" else "--"]) + " \\\\")
write_tex("e3", "\n".join([
    r"\setlength{\tabcolsep}{3.5pt}", r"\begin{tabular}{@{}lccccccc@{}}", r"\toprule",
    r"& \multicolumn{2}{c}{$[t_d, t_d{+}500)$} & & & & & $\Delta$ rec\_drift \\",
    r"\cmidrule(lr){2-3}",
    r"Variant & $n = 20{,}000$ & $n = 5{,}000$ & $[t_d, t_d{+}1000)$ & $[t_a, t_a{+}500)$ & stable & overall & (samples) \\",
    r"\midrule", *rows, r"\bottomrule", r"\end{tabular}"]))
macro_test("EThreeResetGain", one(E3T, stream="agrawal_abrupt", variant="S5_oracle_reset", metric="deficit_post500"))
macro_test("EThreeResetRec", one(E3T, stream="agrawal_abrupt", variant="S5_oracle_reset", metric="rec_drift"), scale=1, dec=0)
macro_test("EThreeAdTwoAlarm", one(E3T, stream="agrawal_abrupt", variant="S5_adwin_2st", metric="deficit_alarm500"), ci=False)
macro_test("EThreeAdResetAlarm", one(E3T, stream="agrawal_abrupt", variant="S5_adwin_reset", metric="deficit_alarm500"), ci=False)
macro_test("EThreeTwodReset", one(E3T, stream="twod_abrupt", variant="SU_oracle_reset", metric="deficit_post500"), ci=False)
macro_test("EThreePAacc", one(E3T, stream="twod_abrupt", variant="PA_uncapped", metric="acc"))
lv = E3R.groupby(["stream", "variant"]).mean(numeric_only=True)
for (st, v), k in [(("agrawal_abrupt", "S5_base_0.99"), "AgrBase"), (("agrawal_abrupt", "S5_oracle_reset"), "AgrReset"),
                   (("twod_abrupt", "SU_base_0.99"), "TwodSU"), (("twod_abrupt", "PA_uncapped"), "TwodPA")]:
    for col, c in (("acc_pre500", "Pre"), ("acc_post500", "Post"), ("acc_last500", "Last")):
        macro(f"Lv{k}{c}", f3(lv.loc[(st, v), col]))
macro("LvAgrMajPost", f3(lv.loc[("agrawal_abrupt", "S5_base_0.99"), "majority_post500"]))
ad20 = E3R[(E3R.stream == "agrawal_abrupt") & (E3R.variant == "S5_adwin_reset")]
macro("EThreeDet", f"{int(ad20.first_alarm.notna().sum())}/{len(ad20)}")
macro("EThreeDelay", f"{ad20.detection_delay.dropna().median():.0f}")
for metric, k in (("deficit_post500", "Gain"), ("rec_drift", "Rec")):
    r = one(S30, metric=metric)
    sc, dec = (100, 1) if k == "Gain" else (1, 0)
    macro_test(f"ThirtySeeds{k}", r, scale=sc, dec=dec)
    macro(f"ThirtySeeds{k}PHolm", f"{r.p_holm:.1e}".replace("e-0", "\\times 10^{-").replace("e-", "\\times 10^{-") + "}")
    macro("ThirtySeedsPairs" if k == "Gain" else "ThirtySeedsPairsRec", int(r.n_pairs))

# ------------------------------------------------------------------ Table: act_min_update sweep (separate analysis)
ACTS = sorted(E2R.act.unique())
assert ACTS[0] == SAFE_CONFIG["act_min_update"]
rows = []
for st in DRIFT_S:
    rows.append(f"\\multicolumn{{{len(ACTS) + 1}}}{{@{{}}l}}{{\\emph{{{SNAME5[st]}}}}} \\\\")
    for metric, lab, dec in (("upd_rate_pre", "update rate", 3), ("pur_minus_maj", "purity $-$ majority", 3),
                             ("agree_ewmaj_pre500", "agreement EW", 3)):
        cells = []
        for a in ACTS:
            val = E2R[(E2R.act == a) & (E2R.stream == st) & (E2R.variant == "S5_base_0.99")][metric].mean()
            tb = one(E2T_B, act=a, stream=st, metric=metric) if a != ACTS[0] else None
            cells.append(f"{val:.{dec}f}" + (star(tb) if tb is not None else ""))
        rows.append(f"\\quad {lab} & " + " & ".join(cells) + " \\\\")
    cells = [tcell(one(E2T_A, act=a, stream=st, variant="S5_oracle_reset", metric="deficit_post500"), ci=False)
             for a in ACTS]
    rows.append("\\quad oracle reset $\\Delta$ & " + " & ".join(cells) + " \\\\")
write_tex("actmin", "\n".join([
    r"\setlength{\tabcolsep}{3pt}", r"\begin{tabular}{@{}l" + "c" * len(ACTS) + r"@{}}", r"\toprule",
    r"& \multicolumn{" + str(len(ACTS)) + r"}{c}{\texttt{act\_min\_update}} \\",
    r"\cmidrule(lr){2-" + str(len(ACTS) + 1) + "}",
    "Measure & " + " & ".join(f"{a:g}" + (" (pub.)" if a == ACTS[0] else "") for a in ACTS) + r" \\",
    r"\midrule", *rows, r"\bottomrule", r"\end{tabular}"]))
upd = E2R[E2R.variant == "S5_base_0.99"].groupby(["stream", "act"]).upd_rate_pre.mean()
low = upd[upd < 0.10]
macro("UpdLowMin", f3(low.min())); macro("UpdLowMax", f3(low.max()))
macro("UpdHalfTwod", f3(upd["twod_abrupt", 0.5]))
ur = E2R[(E2R.variant == "S5_base_0.99") & (E2R.act == ACTS[0]) & E2R.stream.isin(["agrawal_abrupt", "agrawal_gradual", "sea_abrupt"])]
macro("UpdRulesPubMin", f"{ur.upd_rules_pre.min():.2f}")   # rules updated per pre-drift sample at the published 0.3
u35 = E2R[(E2R.variant == "S5_base_0.99") & E2R.act.isin(ACTS[:2]) & E2R.stream.isin(PRIOR_S)]
macro("UpdRatePubHalfMin", f3(u35.upd_rate_pre.min()))         # gate 0.3 and 0.5, Agrawal and SEA
macro("UpdRulesPubHalfMin", f"{u35.upd_rules_pre.min():.2f}")
for st in PRIOR_S:     # the text says 0.3 and 0.5 gave identical results there: same predictions, every variant and seed
    za = np.load(R / "e2_actmin" / f"per_sample_act{ACTS[0]:g}_{st}.npz")
    zb = np.load(R / "e2_actmin" / f"per_sample_act{ACTS[1]:g}_{st}.npz")
    assert all(np.array_equal(za[k], zb[k]) for k in za.files if k.startswith("pred__")), st
pm = E2R[E2R.variant == "S5_base_0.99"].groupby(["stream", "act"]).pur_minus_maj.mean()
macro("PurLowMin", f"{pm[upd < 0.10].min():.2f}"); macro("PurLowMax", f"{pm[upd < 0.10].max():.2f}")
ent = E2R[E2R.variant == "S5_base_0.99"].groupby(["stream", "act"]).act_entropy_pre.mean()
macro("EntActMin", f3(ent.min())); macro("EntActMax", f3(ent.max()))
macro_test("TieAgrA", one(E2T_A, act=0.7, stream="agrawal_abrupt", variant="S5_oracle_reset", metric="deficit_post500"), ci=False)
macro_test("TieSea", one(E2T_A, act=0.7, stream="sea_abrupt", variant="S5_oracle_reset", metric="deficit_post500"), ci=False)


def class0_share(act, st, v):
    z = np.load(R / "e2_actmin" / f"per_sample_act{act:g}_{st}.npz")
    return np.array([np.mean(z[f"pred__{st}__{k}__{v}"][DRIFT:DRIFT + M.POST] == 0) for k in SEEDS])


for st in ("agrawal_abrupt", "sea_abrupt"):     # descriptive (PROTOCOL 6 Dec, post-hoc observation)
    sh = class0_share(0.7, st, "S5_oracle_reset")
    macro(f"TieSeeds{KEYS[st]}", int((sh >= 0.99).sum()))
    macro(f"TieBaseShare{KEYS[st]}", f"{class0_share(0.7, st, 'S5_base_0.99').mean():.2f}")

# ------------------------------------------------------------------ Elec2 (descriptive, one run) and robustness
EL = pd.read_csv(R / "elec2" / "elec2_descriptive.csv").set_index("variant")
for v, k in (("S5_base_0.99", "Base"), ("S5_fixed_0.95", "Fast"), ("S5_fixed_0.90", "Slow"), ("S5_adwin_2st", "AdTwo"),
             ("S5_adwin_reset", "AdReset"), ("SU_base_0.99", "SUBase"), ("PA_uncapped", "PA")):
    macro(f"El{k}", f3(EL.loc[v, "acc"]))
macro("ElAlarms", int(EL.loc["S5_adwin_2st", "n_alarms"]))
macro("ElNoChange", f3(EL.loc["S5_base_0.99", "no_change_acc"]))
RA = pd.read_csv(R / "review" / "A_adwin_aligned.csv")
ra = RA[(RA.stream == "agrawal_abrupt") & (RA.variant == "S5_adwin_2st")].iloc[0]
macro("RevATwo", raw(ra.mean_diff_pts)); macro("RevATwoPHolm", f"{ra.p_holm:.3f}")
RB = pd.read_csv(R / "review" / "B_gradual_windows.csv")
rb = RB[RB.variant == "S5_adwin_2st"].iloc[0]
macro("RevBTwo", raw(rb.post_mean_diff_pts)); macro("RevBTwoPHolm", f"{rb.post_p_holm:.3f}")
RD = pd.read_csv(R / "review" / "D_holm_sensitivity.csv")
rd = RD[RD.variant == "S5_fixed_0.95"]
macro("RevDPHolmEight", f"{rd.p_holm_m8.max():.3f}")
RG = pd.read_csv(R / "review" / "G_mean_ci.csv").set_index("variant")
macro("RevGMean", raw(RG.loc["S5_oracle_reset", "mean_diff_pts"], 2))
macro("RevGLo", raw(RG.loc["S5_oracle_reset", "mean_ci_lo"], 2)); macro("RevGHi", raw(RG.loc["S5_oracle_reset", "mean_ci_hi"], 2))

# ------------------------------------------------------------------ supplementary appendix (supplementary/S*.py -> results/supplementary/)
SUP = {k: json.loads((R / "supplementary" / f"{k}.json").read_text()) for k in ("S1", "S2", "S3", "S4", "S6")}
assert SUP["S1"]["Safe"]["identical"] and SUP["S1"]["PA"]["identical"]
assert not SUP["S1"]["Safe"]["any_named_or_in_source"] and not SUP["S1"]["PA"]["any_named_or_in_source"]
macro("SupIgnoredSafe", SUP["S1"]["Safe"]["n_ignored"]); macro("SupIgnoredPA", SUP["S1"]["PA"]["n_ignored"])
macro("SupPaSamples", thousands(SUP["S2"]["samples"])); macro("SupPaDeletions", thousands(SUP["S2"]["deletions"]))
macro("SupPaOlder", SUP["S2"]["older_deleted"]); assert SUP["S2"]["w_unchanged_at_first"]
macro("SupScaleLine", SUP["S3"]["line"])
macro("SupScaleOutside", f"{100 * SUP['S3']['max_share_outside']:.1f}")
assert abs(SUP["S3"]["max_accuracy_effect"] - float(MACROS["ScalingEffectMax"])) < 5e-4
assert SUP["S4"]["functions"] == [0, 0]
macro("SupCdaN", thousands(SUP["S4"]["n"])); macro("SupCdaShare", f"{100 * SUP['S4']['share_function0']:.0f}")
macro("SupCdaBefore", f3(SUP["S4"]["rate_before"])); macro("SupCdaAfter", f3(SUP["S4"]["rate_after"]))
assert SUP["S6"]["original"]["uniform"] and SUP["S6"]["inverted"]["uniform"]
macro("SupTieAfter", f"{100 * min(SUP['S6']['original']['share0_after'], SUP['S6']['inverted']['share0_after']):.0f}")
macro("SupTieInvBefore", f"{100 * SUP['S6']['inverted']['share0_before']:.0f}")

# ------------------------------------------------------------------ write numbers.tex
lines = ["% Generated by make_tables.py from t13/results; do not edit by hand.",
         "% One macro per number quoted in the paper text."]
lines += [f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in sorted(MACROS.items())]
(PT / "numbers.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"paper tables: {sorted(p.name for p in PT.glob('*.tex'))}; {len(MACROS)} macros")
