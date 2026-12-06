"""Shared statistics for the final campaigns (PROTOCOL §8 and the 4 Dec deviation).

Same rules as recovery_analysis.py: paired two-sided Wilcoxon (zero_method="zsplit"),
no test with fewer than MIN_PAIRS pairs, p = 1 when all differences are zero, Holm
within a family of tested rows, percentile-bootstrap 95% CI of the median difference.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

MIN_PAIRS = 6          # smallest exact two-sided p for 5 pairs is 0.0625
N_BOOT = 10_000


def median_ci(d, rng, n_boot=N_BOOT):
    d = np.asarray(d, float)
    if len(d) == 0:
        return np.nan, np.nan
    meds = np.median(d[rng.integers(0, len(d), (n_boot, len(d)))], axis=1)
    return float(np.quantile(meds, 0.025)), float(np.quantile(meds, 0.975))


def paired_row(diff, rng, n_censored=0, **key):
    """One test: paired differences (variant - reference) -> dict with p (NaN = not tested)."""
    diff = np.asarray(diff, float)
    n = len(diff)
    if n < MIN_PAIRS:
        p = np.nan
    elif np.allclose(diff, 0):
        p = 1.0
    else:
        p = float(wilcoxon(diff, zero_method="zsplit").pvalue)
    lo, hi = median_ci(diff, rng)
    return {**key, "n_pairs": n, "n_censored": n_censored,
            "mean_diff": float(diff.mean()) if n else np.nan,
            "median_diff": float(np.median(diff)) if n else np.nan,
            "median_ci_lo": lo, "median_ci_hi": hi, "p": p}


def add_holm(T: pd.DataFrame, family_cols) -> pd.DataFrame:
    """Holm-adjusted p within each family; untested rows (p = NaN) are not part of a family."""
    T = T.copy()
    T["p_holm"] = np.nan
    for _, part in T.groupby(family_cols):
        part = part[part.p.notna()]
        running = 0.0
        for k, idx in enumerate(part.p.sort_values().index):
            running = max(running, min(1.0, (len(part) - k) * part.loc[idx, "p"]))
            T.loc[idx, "p_holm"] = running
    T["family_size"] = T.groupby(family_cols).p.transform(lambda p: p.notna().sum())
    return T
