"""Shared helpers for the supplementary scripts: unchanged baseline classes, streams, a plain prequential loop.

The baseline files are imported from t13/baseline/ after their SHA-256 hashes are checked against
manifest.json (t13.core.verify_baseline), so every script runs the original code.
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import numpy as np

T13 = Path(__file__).resolve().parents[1]
REPO = T13.parent
sys.path.insert(0, str(T13))
sys.stdout.reconfigure(encoding="utf-8")

from t13.core import (EvolvingNeuroFuzzyUnimPA, EvolvingNeuroFuzzyUnimSafe,  # noqa: E402
                      minmax_from_warmup, verify_baseline)
from t13.streams import STREAMS  # noqa: E402

BASELINE_HASHES = verify_baseline()          # raises if a baseline file was modified


def stream(name="agrawal_abrupt", seed=0, n=3000, drift=1500, warmup=200):
    """Scaled (warm-up min-max) features and labels of one of the project streams."""
    s = STREAMS[name](seed, n, drift)
    return minmax_from_warmup(s.X, warmup), s.y.astype(int)


def prequential(model, X, y, warmup=200):
    """Test-then-train; returns the predictions after the warm-up."""
    pred = []
    for t in range(len(y)):
        if t >= warmup:
            pred.append(int(model.predict(X[t:t + 1])[0]))
        model.partial_fit(X[t:t + 1], y[t:t + 1])
    return np.asarray(pred)


def save(code, **values):
    """Write the item's key numbers to results/supplementary/<code>.json (read by make_tables.py for the paper)."""
    import json
    out = T13 / "results" / "supplementary"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{code}.json").write_text(json.dumps(values, indent=1) + "\n", encoding="utf-8")


def digest(a):
    return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()[:16]


def header(code, title):
    print(f"{code} — {title}")
    print(f"baseline commit {BASELINE_HASHES['commit'][:10]}, files verified by SHA-256")
    print("-" * 78)
