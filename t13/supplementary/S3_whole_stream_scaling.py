"""S3: the published pipeline min-max scales every stream on the WHOLE stream before the prequential loop.

`exp_sota_comparison.py` calls `min_max_scale(X_raw)` (line ~1204) on all samples; the minimum and maximum
of future samples therefore enter the features the model sees at time t. A streaming protocol can only use
past data; T13 fits the scaler on the 200-sample warm-up and clips to [0, 1] (PROTOCOL §4).

Evidence: (1) per-feature min/max of the warm-up vs. the whole stream for the paper's Agrawal_synth stream
(river Agrawal(seed=42), 20,000 samples) and the share of later samples outside the warm-up range;
(2) the accuracy effect, from results/reproduction.csv (reproduce_published.py): at most 0.002.
"""
import numpy as np
import pandas as pd
from river.datasets import synth

from _common import REPO, T13, header, save

header("S3", "whole-stream min-max scaling in the published pipeline")
line = next(i for i, l in enumerate((REPO / "exp_sota_comparison.py").read_text(encoding="utf-8").splitlines(), 1)
            if "min_max_scale(X_raw)" in l)
print(f"exp_sota_comparison.py line {line}: X, _, _ = min_max_scale(X_raw)   (all samples at once)\n")

rows = list(synth.Agrawal(seed=42).take(20000))
names = list(rows[0][0])
X = np.array([[x[k] for k in names] for x, _ in rows], float)
W = 200
lo_w, hi_w, lo_a, hi_a = X[:W].min(0), X[:W].max(0), X.min(0), X.max(0)
outside = ((X[W:] < lo_w) | (X[W:] > hi_w)).mean(0)
print(f"Agrawal_synth (seed 42), 20,000 samples: warm-up = first {W}")
print(f"{'feature':12s} {'warm-up min':>12s} {'warm-up max':>12s} {'stream min':>12s} {'stream max':>12s} "
      f"{'later outside':>14s}")
for k, n in enumerate(names):
    print(f"{n:12s} {lo_w[k]:12.1f} {hi_w[k]:12.1f} {lo_a[k]:12.1f} {hi_a[k]:12.1f} {100 * outside[k]:13.1f}%")

rep = pd.read_csv(T13 / "results" / "reproduction.csv")
rep["effect"] = (rep.step1_warmup_scaling - rep.step0_published_pipeline).abs()
print("\nAccuracy effect of warm-up-only scaling (results/reproduction.csv, reproduce_published.py):")
for r in rep.itertuples():
    print(f"   {r.stream:22s} {r.model:4s} published pipeline {r.step0_published_pipeline:.4f}  "
          f"warm-up scaling {r.step1_warmup_scaling:.4f}  |difference| {r.effect:.4f}")
print(f"largest |difference|: {rep.effect.max():.4f}")
save("S3", line=line, max_share_outside=float(outside.max()), max_accuracy_effect=float(rep.effect.max()))
