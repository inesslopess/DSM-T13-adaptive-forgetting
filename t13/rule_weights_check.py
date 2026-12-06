"""Post-hoc read-only diagnostic (6 Dec 2026, logged in PROTOCOL.md): feature weights and
largest activation of the 5-rule Safe baseline before the drift.

Why: the mechanism diagnostics show near-uniform rule activations, and the act_min_update
sweep shows updates stopping at 0.7 (Agrawal, SEA) and 0.8 (2-D). The baseline code suggests
one reason: a rule copies the current feature weights only when it is created, and before the
first separability refresh (sample 50) these are w_j = 1/d. With e = 0.5, eq. (1) then gives
h_j = a_j/d + (1 - 1/d)/2, which lies in [0.5 - 1/(2d), 0.5 + 1/(2d)], and so does the unimum
of the h_j. If the surviving rules keep w = 1/d, no activation can exceed 0.5 + 1/(2d)
(0.556 for d = 9, 0.667 for d = 3, 0.750 for d = 2).

What it does: replays S5_base_0.99 (published configuration, no policy) exactly as run_one does
(warm-up-only scaling, predict before learn from t = 200) on the four drift streams, seeds 0-9,
up to the drift (t < 2,500). It never changes the model; it only reads model.rules and the
activations the model computes for prediction. Check: the replayed predictions must equal the
saved ones in per_sample_*.npz.

Output: results/review/H_rule_weights.csv (one row per stream x seed) and .md (per stream).
Run from t13/:  ../.venv/bin/python rule_weights_check.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from t13.core import make_model, minmax_from_warmup, verify_baseline
from t13.streams import STREAMS

sys.stdout.reconfigure(encoding="utf-8")
R = Path(__file__).resolve().parent / "results"
OUT = R / "review"
DRIFT, N, WARM, W, WIDTH = 2500, 5000, 200, 500, 500
NAMES = ["agrawal_abrupt", "agrawal_gradual", "sea_abrupt", "twod_abrupt"]

verify_baseline()                                   # SHA-256 of the unchanged baseline files
saved = {}
for f in sorted(R.glob("per_sample_*.npz")):
    with np.load(f) as z:
        saved.update({k: z[k] for k in z.files if k.startswith("pred__") and k.endswith("__S5_base_0.99")})

rows = []
for name in NAMES:
    for seed in range(10):
        stream = STREAMS[name](seed, N, DRIFT, WIDTH)
        X = minmax_from_warmup(stream.X, WARM)
        y = stream.y
        d = X.shape[1]
        model = make_model("safe", d, 5)
        pred = np.full(DRIFT, -1, int)
        max_act = np.full(DRIFT, np.nan)
        for t in range(DRIFT):
            if t >= WARM:
                acts, _ = model._compute_rule_activations_and_dists(X[t])   # read-only
                max_act[t] = acts.max()
                pred[t] = int(model.predict(X[t:t + 1])[0])
            model.partial_fit(X[t:t + 1], np.asarray([int(y[t])]))
        ref = saved[f"pred__{name}__{seed}__S5_base_0.99"][WARM:DRIFT]
        assert np.array_equal(pred[WARM:DRIFT], ref), f"replay differs from saved run: {name} {seed}"
        uniform = [bool(np.allclose(r.w, 1.0 / d)) for r in model.rules]
        m = max_act[DRIFT - W:DRIFT]                # the 500 pre-drift samples (as Table VIII)
        rows.append({
            "stream": name, "seed": seed, "d": d, "n_rules": model.n_rules_,
            "rules_w_uniform": int(sum(uniform)), "all_w_uniform": all(uniform),
            "bound": 0.5 + 0.5 / d, "max_act_max": float(m.max()), "max_act_min": float(m.min()),
            "share_ge_05": float(np.mean(m >= 0.5)), "share_ge_07": float(np.mean(m >= 0.7)),
            "share_ge_08": float(np.mean(m >= 0.8)), "preds_match_saved": True,
        })
        print(f"{name} seed {seed}: {sum(uniform)}/{model.n_rules_} rules with w = 1/d, "
              f"max activation {m.max():.3f} (bound {0.5 + 0.5 / d:.3f})", flush=True)

df = pd.DataFrame(rows)
df.to_csv(OUT / "H_rule_weights.csv", index=False)
g = df.groupby("stream", sort=False).agg(
    d=("d", "first"), bound=("bound", "first"), seeds_all_w_uniform=("all_w_uniform", "sum"),
    max_act_max_in_those=("max_act_max", lambda s: s[df.loc[s.index, "all_w_uniform"]].max()),
    share_ge_07_mean=("share_ge_07", "mean"), share_ge_08_mean=("share_ge_08", "mean"))
g = g.reset_index()
lines = ["| " + " | ".join(g.columns) + " |", "|" + "---|" * len(g.columns)]
for r in g.itertuples(index=False):
    lines.append("| " + " | ".join(f"{x:.3f}" if isinstance(x, float) else str(x) for x in r) + " |")
(OUT / "H_rule_weights.md").write_text(
    "# H. Feature weights and largest activation, 5-rule Safe baseline, 500 pre-drift samples\n\n"
    + "\n".join(lines) + "\n\nPost-hoc read-only diagnostic (PROTOCOL, 6 Dec). seeds_all_w_uniform: seeds (of 10) "
    "in which all five rules at the drift still have the initial weights 1/d. bound = 0.5 + 1/(2d), the largest "
    "activation such a rule can reach. Replayed predictions equal the saved ones in every run.\n", encoding="utf-8")
print(g.to_string())
