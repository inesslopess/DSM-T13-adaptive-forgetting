"""Supplementary analyses added after the M8 draft review (19 Nov 2026). Logged in PROTOCOL.md.

They do NOT replace the frozen primary analysis (analyse.py); they check whether its
conclusions depend on the evaluation windows or on the multiple-testing family.

  A. ADWIN aligned to detection: accuracy of each ADWIN variant vs. the baseline over the
     500 samples after ADWIN's first post-drift alarm (until that alarm both are identical).
  B. Gradual drift with per-drift-type windows: stable = [200, 2,250), post = [2,750, 3,250),
     i.e. outside the sigmoid transition (new-concept probability 0.12 → 0.88 between 2,250 and 2,750).
  C. Recovery time (frozen metric, already computed): median and number of runs that recover.
  D. Holm sensitivity: the stable-accuracy family without the 16 tests that are zero by construction.
  E. Pre-drift diagnostics (all columns on the same 500 pre-drift samples), incl. kappa.
  F. 2-D stream, uncapped Safe: every forgetting policy and PA.

Inputs: results/per_sample_*.npz, runs_all.csv, wilcoxon_holm.csv. Output: results/review/.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

from t13.metrics import kappa

sys.stdout.reconfigure(encoding="utf-8")
R = Path(__file__).resolve().parent / "results"
OUT = R / "review"
OUT.mkdir(exist_ok=True)
DRIFT, N, WARM, W = 2500, 5000, 200, 500
STREAMS = ["agrawal_abrupt", "agrawal_gradual", "sea_abrupt", "twod_abrupt"]
SEEDS = range(10)
BOOT = np.random.default_rng(20261119)

ps = {}
for f in sorted(R.glob("per_sample_*.npz")):
    with np.load(f) as z:
        ps.update({k: z[k] for k in z.files})
runs = pd.read_csv(R / "runs_all.csv")
T = pd.read_csv(R / "wilcoxon_holm.csv")


def y_of(s, seed):
    return ps[f"y__{s}__{seed}"].astype(int)


def pred(s, seed, v):
    return ps[f"pred__{s}__{seed}__{v}"].astype(int)


def p_wilcoxon(d):
    d = np.asarray(d, float)
    if len(d) < 5 or np.allclose(d, 0):
        return 1.0
    return float(wilcoxon(d, zero_method="zsplit").pvalue)


def median_ci(d):
    d = np.asarray(d, float)
    if len(d) == 0:
        return np.nan, np.nan
    m = np.median(d[BOOT.integers(0, len(d), (10_000, len(d)))], 1)
    return float(np.quantile(m, 0.025)), float(np.quantile(m, 0.975))


def holm(p):
    p = np.asarray(p, float)
    order, adj, run = np.argsort(p), np.empty(len(p)), 0.0
    for k, i in enumerate(order):
        run = max(run, min(1.0, (len(p) - k) * p[i]))
        adj[i] = run
    return adj


def md_table(df, path, note):
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in df.itertuples(index=False):
        lines.append("| " + " | ".join(f"{x:.3f}" if isinstance(x, float) else str(x) for x in r) + " |")
    (OUT / path).write_text("\n".join(lines) + "\n\n" + note + "\n", encoding="utf-8")
    print(f"\n== {path}\n" + "\n".join(lines))


# ---------------------------------------------------------------- A. ADWIN aligned to detection
rows = []
for s in STREAMS:
    for v in ["S5_adwin_2st", "S5_adwin_reset"]:
        diffs, delays = [], []
        for seed in SEEDS:
            al = ps[f"alarms__{s}__{seed}__{v}"]
            post = al[al >= DRIFT]
            if len(post) == 0:
                continue
            td = int(post[0]); hi = min(td + W, N)
            y = y_of(s, seed)
            a_v = np.mean(pred(s, seed, v)[td:hi] == y[td:hi])
            a_b = np.mean(pred(s, seed, "S5_base_0.99")[td:hi] == y[td:hi])
            assert np.array_equal(pred(s, seed, v)[:td + 1], pred(s, seed, "S5_base_0.99")[:td + 1])
            diffs.append(a_v - a_b); delays.append(td - DRIFT)
        lo, hi_ = median_ci(diffs)
        rows.append({"stream": s, "variant": v, "runs_detected": len(diffs),
                     "median_delay": float(np.median(delays)) if delays else np.nan,
                     "mean_diff_pts": 100 * float(np.mean(diffs)) if diffs else np.nan,
                     "ci_lo_pts": 100 * lo, "ci_hi_pts": 100 * hi_, "p": p_wilcoxon(diffs)})
A = pd.DataFrame(rows); A["p_holm"] = holm(A.p)
A.to_csv(OUT / "A_adwin_aligned.csv", index=False)
md_table(A, "A_adwin_aligned.md",
         "Accuracy difference (points) vs. S5_base over [first post-drift alarm, +500), runs where ADWIN "
         "detected the drift; before the alarm both variants make identical predictions (asserted). "
         "Wilcoxon needs >= 5 pairs (else p = 1); Holm over these 8 tests.")

# ---------------------------------------------------------------- B. gradual, per-drift-type windows
STABLE, POST = (WARM, 2250), (2750, 3250)
rows = []
for base, fam in [("S5_base_0.99", "S5_"), ("SU_base_0.99", "SU_")]:
    for v in sorted({x for x in runs.variant if x.startswith(fam) and x != base}):
        rec = {"baseline": base, "variant": v}
        for tag, (a, b) in [("stable", STABLE), ("post", POST)]:
            d = []
            for seed in SEEDS:
                y = y_of("agrawal_gradual", seed)
                d.append(np.mean(pred("agrawal_gradual", seed, v)[a:b] == y[a:b])
                         - np.mean(pred("agrawal_gradual", seed, base)[a:b] == y[a:b]))
            lo, hi_ = median_ci(d)
            rec.update({f"{tag}_mean_diff_pts": 100 * float(np.mean(d)), f"{tag}_ci_lo": 100 * lo,
                        f"{tag}_ci_hi": 100 * hi_, f"{tag}_p": p_wilcoxon(d)})
        rows.append(rec)
B = pd.DataFrame(rows)
for tag in ["stable", "post"]:
    B[f"{tag}_p_holm"] = np.nan
    for base in B.baseline.unique():
        m = B.baseline == base
        B.loc[m, f"{tag}_p_holm"] = holm(B.loc[m, f"{tag}_p"])
B.to_csv(OUT / "B_gradual_windows.csv", index=False)
md_table(B[["baseline", "variant", "stable_mean_diff_pts", "stable_p_holm", "post_mean_diff_pts", "post_p_holm"]],
         "B_gradual_windows.md",
         "Agrawal gradual with windows outside the transition: stable = [200, 2,250), post = [2,750, 3,250). "
         "Mean paired difference (points) vs. the same-family baseline; Holm within family and window.")

# ---------------------------------------------------------------- C. recovery time
rows = []
for s in STREAMS:
    for v in ["S5_base_0.99", "S5_fixed_0.95", "S5_fixed_0.90", "S5_oracle_2st", "S5_oracle_reset",
              "S5_adwin_2st", "S5_adwin_reset"]:
        g = runs[(runs.stream == s) & (runs.variant == v)]
        defined = g.recovery_samples.notna()
        rows.append({"stream": s, "variant": v, "drop_ge_0.05": int(defined.sum()),
                     "recovered": int(g.recovered.sum()),
                     "median_recovery": float(g.recovery_samples.median()) if defined.any() else np.nan,
                     "median_recovery_to_final": float(g.recovery_to_final.median()) if defined.any() else np.nan})
C = pd.DataFrame(rows)
C.to_csv(OUT / "C_recovery.csv", index=False)
md_table(C, "C_recovery.md",
         "Recovery time (samples after the drift until windowed accuracy stays >= 95% of the pre-drift level "
         "for 30 samples, searched after the post-drift minimum; censored at the stream end = 2,500). "
         "Defined only when the drop >= 0.05. recovery_to_final uses the run's own final level instead.")

# ---------------------------------------------------------------- D. Holm sensitivity
part = T[(T.family == "drift") & (T.metric == "acc_stable") & (T.baseline == "S5_base_0.99")].copy()
part["structural_zero"] = part.variant.str.contains("oracle|adwin")
red = part[~part.structural_zero].copy()
red["p_holm_m8"] = holm(red.p)
D = red[["stream", "variant", "mean_diff", "p", "p_holm", "p_holm_m8"]].copy()
D["mean_diff"] = 100 * D["mean_diff"]
D.to_csv(OUT / "D_holm_sensitivity.csv", index=False)
md_table(D, "D_holm_sensitivity.md",
         "Stable-period accuracy, 5-rule family: frozen Holm over 24 tests (p_holm) vs. Holm over the 8 tests "
         "that are not zero by construction (p_holm_m8).")

# ---------------------------------------------------------------- E. pre-drift diagnostics
rows = []
for s in STREAMS:
    g = runs[(runs.stream == s) & (runs.variant == "S5_base_0.99")]
    k = [kappa(y_of(s, seed)[DRIFT - W:DRIFT], pred(s, seed, "S5_base_0.99")[DRIFT - W:DRIFT]) for seed in SEEDS]
    gates = {v: int(runs[(runs.stream == s) & (runs.variant == v)].gate_pass.sum())
             for v in ["S5_base_0.99", "SU_base_0.99", "PA_uncapped"]}
    rows.append({"stream": s, "majority_pre500": g.majority_pre500.mean(), "safe_acc_pre500": g.acc_pre500.mean(),
                 "kappa_pre500": float(np.mean(k)), "agree_ewmaj_pre500": g.agree_ewmaj_pre500.mean(),
                 "act_entropy_pre500": g.act_entropy_pre.mean(), "purity_pre500": g.purity_pre.mean(),
                 "gate_S5/SU/PA": f"{gates['S5_base_0.99']} / {gates['SU_base_0.99']} / {gates['PA_uncapped']}"})
E = pd.DataFrame(rows)
E.to_csv(OUT / "E_predrift_diagnostics.csv", index=False)
md_table(E, "E_predrift_diagnostics.md", "All columns over the 500 samples before the drift (mean of 10 seeds).")

# ---------------------------------------------------------------- F. 2-D uncapped, all policies
g = runs[runs.stream == "twod_abrupt"]
F = (g[g.variant.str.startswith("SU_") | (g.variant == "PA_uncapped")]
     .groupby("variant")[["acc_pre500", "acc_post500", "acc_last500"]].mean().reset_index())
F.to_csv(OUT / "F_twod_uncapped.csv", index=False)
md_table(F, "F_twod_uncapped.md", "2-D stream: uncapped Safe under every policy and PA (mean of 10 seeds).")
# ---------------------------------------------------------------- G. mean-difference CI (2nd review, 19 Nov)
# Table 1 reports the MEAN paired difference; analyse.py's CI is for the MEDIAN. Give both for the headline result.
rng = np.random.default_rng(0)
rows = []
for base, v in [("S5_base_0.99", "S5_oracle_reset"), ("SU_base_0.99", "SU_oracle_reset")]:
    g = runs[runs.stream == "agrawal_abrupt"].set_index(["variant", "seed"]).acc_post500
    d = 100 * (g[v] - g[base]).to_numpy()
    m = d[rng.integers(0, len(d), (10_000, len(d)))].mean(1)
    rows.append({"variant": v, "mean_diff_pts": d.mean(), "mean_ci_lo": np.quantile(m, 0.025),
                 "mean_ci_hi": np.quantile(m, 0.975), "median_diff_pts": float(np.median(d))})
G = pd.DataFrame(rows)
G.to_csv(OUT / "G_mean_ci.csv", index=False)
md_table(G, "G_mean_ci.md", "Agrawal abrupt, early post-drift accuracy: mean paired difference with a percentile-bootstrap "
         "95% CI of the mean (10,000 resamples of the 10 seed differences, RNG seed 0).")
print("\nreview analyses done")
