"""Reproduce the paper's published ENF-UnimSafe / ENF-UnimPA accuracies, then apply our
protocol changes one at a time (review item: connect our baseline to the published one).

Published values: results_exp/exp_stream_summary.tex (mode "complete", column Acc_final).
Step 0 = the published pipeline exactly as in exp_sota_comparison.py: same River stream
constructors and lengths, min-max scaling on the WHOLE stream, published constructor
arguments (including the ones the models ignore), predict-then-update on every sample,
accuracy over all samples.
Step 1 = scaling fitted on the first 200 samples only (no future information).
Step 2 = step 1 + the 200 warm-up samples learned but not scored (our protocol).

Usage: python reproduce_published.py  -> results/reproduction.csv / .md
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from t13.core import EvolvingNeuroFuzzyUnimPA, EvolvingNeuroFuzzyUnimSafe, minmax_from_warmup, verify_baseline

OUT = Path(__file__).resolve().parent / "results"
WARMUP = 200
PUBLISHED = {  # results_exp/exp_stream_summary.tex, Acc_final
    ("ConceptDrift_Agrawal", "Safe"): 0.672, ("ConceptDrift_Agrawal", "PA"): 0.607,
    ("Agrawal_synth", "Safe"): 0.673, ("Agrawal_synth", "PA"): 0.610,
    ("Elec2_real", "Safe"): 0.591, ("Elec2_real", "PA"): 0.797,
}
# exp_sota_comparison.py lines 1215-1236 (passed verbatim; unread kwargs are ignored by the models)
SAFE_PUBLISHED = dict(max_rules=5, safe_threshold=0.07, min_firing_for_update=0.05, tau_merge=0.62,
                      drift_sensitivity=0.35)
PA_PUBLISHED = dict(max_rules=5, C=0.25, use_PA_I=True, margin_threshold=0.8, decay_rate=1e-2, tau_merge=0.68)


def streams():
    from river import datasets
    from river.datasets import synth
    return {  # exp_sota_comparison.py lines 280-320
        "ConceptDrift_Agrawal": (synth.ConceptDriftStream(stream=synth.Agrawal(seed=1),
                                 drift_stream=synth.Agrawal(seed=2), seed=42, position=2500, width=1000), 20000),
        "Agrawal_synth": (synth.Agrawal(seed=42), 20000),
        "Elec2_real": (datasets.Elec2(), 10000),
    }


def load(ds, n):
    """As load_stream_to_numpy: feature order of the first sample, labels by first appearance."""
    X, y, names = [], [], None
    for x, label in ds.take(n):
        names = names or list(x)
        X.append([float(x[f]) for f in names]); y.append(label)
    codes = {lab: i for i, lab in enumerate(dict.fromkeys(y))}
    return np.asarray(X, float), np.asarray([codes[v] for v in y], int)


def minmax_full(X):
    lo, hi = X.min(0), X.max(0)
    span = np.where(hi > lo, hi - lo, 1.0)
    return (X - lo) / span


def prequential(model, X, y):
    correct = np.zeros(len(y))
    for t in range(len(y)):
        correct[t] = int(model.predict(X[t:t + 1])[0]) == y[t]
        model.partial_fit(X[t:t + 1], y[t:t + 1])
    return correct


def main():
    verify_baseline()
    rows = []
    for name, (ds, n) in streams().items():
        X, y = load(ds, n)
        C = len(np.unique(y))
        for mname, cls, cfg in [("Safe", EvolvingNeuroFuzzyUnimSafe, SAFE_PUBLISHED),
                                ("PA", EvolvingNeuroFuzzyUnimPA, PA_PUBLISHED)]:
            acc = {}
            for step, Xs in [("0", minmax_full(X)), ("1", minmax_from_warmup(X, WARMUP))]:
                c = prequential(cls(n_features=X.shape[1], n_classes=C, **cfg), Xs, y)
                acc[step] = c.mean()
                if step == "1":
                    acc["2"] = c[WARMUP:].mean()
            rows.append({"stream": name, "model": mname, "n": n, "published": PUBLISHED[(name, mname)],
                         "step0_published_pipeline": acc["0"], "step1_warmup_scaling": acc["1"],
                         "step2_plus_warmup_not_scored": acc["2"]})
            print(rows[-1], flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "reproduction.csv", index=False)
    md = ["| stream | model | n | published | step 0: published pipeline | step 1: warm-up scaling | step 2: + warm-up not scored |",
          "|---|---|---|---|---|---|---|"]
    md += [f"| {r.stream} | {r.model} | {r.n} | {r.published:.3f} | {r.step0_published_pipeline:.3f} | "
           f"{r.step1_warmup_scaling:.3f} | {r.step2_plus_warmup_not_scored:.3f} |" for r in df.itertuples()]
    (OUT / "reproduction.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
