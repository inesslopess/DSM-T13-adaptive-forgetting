"""Elec2 (real stream): descriptive run, protocol §3 ("Elec2 descriptive only").

One real stream in its original order, so there are no seeds to repeat over, no known drift
point (no oracle variants) and no significance tests: we report what each variant does.
Data provenance is written to results/elec2/PROVENANCE.md.

Usage:  python run_elec2.py            (first 10,000 samples, as the paper's "complete" mode)
        python run_elec2.py --n 2000   (quick check)
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from t13.core import run_one, verify_baseline, SAFE_CONFIG, PA_CONFIG
from t13.metrics import balanced_acc, kappa, rolling, rule_stability
from t13.streams import Stream

OUT = Path(__file__).resolve().parent / "results" / "elec2"
VARIANTS = ["S5_base_0.99", "S5_fixed_0.95", "S5_fixed_0.90", "S5_adwin_2st", "S5_adwin_reset",
            "SU_base_0.99", "SU_fixed_0.90", "PA_uncapped"]
WARMUP = 200


def load_elec2(n):
    """First n rows of River's Elec2, all 8 features in River's order (as exp_sota_comparison.py)."""
    from river import datasets
    ds = datasets.Elec2()
    X, y, names = [], [], None
    for x, label in ds.take(n):
        names = names or list(x)
        X.append([float(x[f]) for f in names])
        y.append(int(label))            # True = price went UP = 1 (the paper encodes by first appearance;
                                        # accuracy does not depend on which class is called 1)
    csv = Path(ds.path)
    prov = {"source": "river.datasets.Elec2", "url": ds.url, "file": csv.name,
            "sha256": hashlib.sha256(csv.read_bytes()).hexdigest(), "rows_in_file": ds.n_samples,
            "rows_used": len(y), "features": names, "label": "1 = NSW price went up vs. 24 h moving average"}
    return np.asarray(X, float), np.asarray(y, int), prov


def describe(res, y, warmup):
    s = slice(warmup, len(y))
    ys, ps = y[s], res["pred"][s]
    correct = (ps == ys).astype(float)
    no_change = (y[warmup - 1:-1] == ys)               # predict the previous label
    cp, turn = rule_stability(res.get("snapshots", []), warmup, len(y))
    return {"acc": correct.mean(), "bal_acc": balanced_acc(ys, ps), "kappa": kappa(ys, ps),
            "majority_rate": max(ys.mean(), 1 - ys.mean()),
            "no_change_acc": no_change.mean(),
            "ewmaj_acc": np.mean(res["ew_pred"][s] == ys),
            "agree_ewmaj": np.mean(res["ew_pred"][s] == ps),
            "n_alarms": len(res["alarms"]),
            "act_entropy": np.nanmean(res["ent"][s]) if np.isfinite(res["ent"][s]).any() else np.nan,
            "purity": np.nanmean(res["pur"][s]) if np.isfinite(res["pur"][s]).any() else np.nan,
            "cp_change": cp, "rule_turnover": turn, "n_rules_final": res["n_rules"],
            "ms_total_per_sample": res["ms_per_sample"] + res["ms_detector_per_sample"]}, rolling(correct)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=10_000)
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    X, y, prov = load_elec2(args.n)
    # drift_at = n: no known drift point (only the oracle trigger would use it, and it is not run)
    stream = Stream("elec2", X, y, drift_at=len(y), backend="river-real")
    rows, rolls = [], {}
    for v in VARIANTS:
        res = run_one(stream, v, warmup=WARMUP)
        d, roll = describe(res, y, WARMUP)
        rows.append({"variant": v, "adwin_backend": res["adwin_backend"], **d})
        rolls[v] = roll
        print(f"{v:16s} acc={d['acc']:.3f}  alarms={d['n_alarms']}", flush=True)
    pd.DataFrame(rows).to_csv(OUT / "elec2_descriptive.csv", index=False)
    r = pd.DataFrame(rolls)
    r.insert(0, "t", np.arange(WARMUP, len(y)))
    r.to_csv(OUT / "rolling_elec2.csv", index=False)
    manifest = {"baseline": verify_baseline(), "safe_config": SAFE_CONFIG, "pa_config": PA_CONFIG,
                "warmup": WARMUP, "variants": VARIANTS, "data": prov}
    (OUT / "manifest_elec2.json").write_text(json.dumps(manifest, indent=2))
    (OUT / "PROVENANCE.md").write_text(
        "# Elec2 — data provenance\n\n"
        f"- Obtained with `river.datasets.Elec2()` (River {__import__('river').__version__}), "
        f"downloaded from {prov['url']} and unzipped to `{prov['file']}`.\n"
        f"- SHA-256 of `{prov['file']}`: `{prov['sha256']}` ({prov['rows_in_file']} rows).\n"
        "- Origin: Australian New South Wales electricity market, 7 May 1996 – 5 Dec 1998, one row per "
        "30 minutes (Harries 1999, SPLICE-2 report); the normalised version distributed by Gama et al. (2004) "
        "and used throughout the stream-mining literature.\n"
        f"- Used: the first {prov['rows_used']} rows in original order (the paper's `complete` length for "
        f"Elec2), all features `{', '.join(prov['features'])}`, as in `exp_sota_comparison.py`.\n"
        f"- Label: {prov['label']}.\n"
        "- Preprocessing: min-max scaling fitted on the first 200 rows (warm-up), clipped to [0, 1] "
        "(protocol §4). Warm-up rows are learned, not scored.\n"
        "- Caveat: Elec2 labels are strongly autocorrelated, so a no-change predictor is a strong reference "
        "(Žliobaitė 2013); it is reported next to every variant.\n"
        "- Caveat: `date` increases monotonically, so with warm-up-only scaling it is clipped to 1 after "
        "the warm-up (constant feature). The paper scales on the whole stream, which uses future "
        "information; we keep the no-future-information rule.\n", encoding="utf-8")
    print(f"saved to {OUT}")


if __name__ == "__main__":
    main()
