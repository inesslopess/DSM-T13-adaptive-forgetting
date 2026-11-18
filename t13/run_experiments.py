"""Run the frozen T13 protocol: streams x seeds x variants, prequential.

Usage:
    python run_experiments.py                  # full protocol
    python run_experiments.py --seeds 2 --n 3000 --variants S5_base_0.99 S5_oracle_reset   # quick check

Outputs (results/):
    runs.csv              one row per (stream, seed, variant) with all metrics
    rolling_<stream>.csv  windowed accuracy per sample (mean over seeds) per variant
    manifest.json         baseline hashes, config, stream backends, versions
"""
from __future__ import annotations

import argparse
import json
import platform
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from t13.core import PA_CONFIG, SAFE_CONFIG, VARIANTS, run_one, verify_baseline
from t13.metrics import summarise
from t13.streams import RIVER, STREAMS

OUT = Path(__file__).resolve().parent / "results"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=10)
    ap.add_argument("--n", type=int, default=5000)
    ap.add_argument("--drift", type=int, default=2500)
    ap.add_argument("--warmup", type=int, default=200)
    ap.add_argument("--streams", nargs="*", default=list(STREAMS))
    ap.add_argument("--variants", nargs="*", default=list(VARIANTS))
    ap.add_argument("--tag", default="", help="suffix for output files (parallel shards)")
    args = ap.parse_args()
    tag = f"_{args.tag}" if args.tag else ""

    OUT.mkdir(exist_ok=True)
    manifest = {
        "baseline": verify_baseline(),
        "safe_config": SAFE_CONFIG, "pa_config": PA_CONFIG,
        "seeds": list(range(args.seeds)), "n": args.n, "drift_at": args.drift, "warmup": args.warmup,
        "river_installed": RIVER, "python": sys.version.split()[0], "platform": platform.platform(),
        "numpy": np.__version__, "pandas": pd.__version__, "variants": args.variants, "streams": args.streams,
    }
    rows, rolls = [], {}
    # Per-sample record of every run (labels, predictions, alarms), so any window
    # or alignment can be recomputed later without re-running the models.
    per_sample = {}
    t_start = time.time()
    for sname in args.streams:
        for seed in range(args.seeds):
            stream = STREAMS[sname](seed, args.n, args.drift)
            per_sample[f"y__{sname}__{seed}"] = stream.y.astype(np.int8)
            for v in args.variants:
                res = run_one(stream, v, warmup=args.warmup)
                per_sample[f"pred__{sname}__{seed}__{v}"] = res["pred"].astype(np.int8)
                per_sample[f"alarms__{sname}__{seed}__{v}"] = np.asarray(res["alarms"], np.int32)
                summary, roll = summarise(res, stream.drift_at, args.warmup)
                rows.append({"stream": sname, "seed": seed, "variant": v,
                             "stream_backend": stream.backend, "adwin_backend": res["adwin_backend"],
                             **summary})
                rolls.setdefault((sname, v), []).append(roll)
            print(f"{sname} seed {seed} done ({time.time() - t_start:.0f}s)", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / f"runs{tag}.csv", index=False)
    np.savez_compressed(OUT / f"per_sample{tag}.npz", **per_sample)
    for sname in args.streams:
        frame = pd.DataFrame({v: np.nanmean(np.vstack(rolls[(sname, v)]), 0) for v in args.variants})
        frame.insert(0, "t", np.arange(args.warmup, args.warmup + len(frame)))
        frame.to_csv(OUT / f"rolling_{sname}{tag}.csv", index=False)
    manifest["runtime_s"] = round(time.time() - t_start, 1)
    (OUT / f"manifest{tag}.json").write_text(json.dumps(manifest, indent=2))
    print(f"saved {len(df)} runs to {OUT}")


if __name__ == "__main__":
    main()
