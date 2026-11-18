"""Frozen metric definitions for T13 (see PROTOCOL.md)."""
from __future__ import annotations

import numpy as np

ROLL = 200          # windowed-accuracy window
PRE = 500           # pre-drift evaluation window
POST = 500          # first post-drift window
LATE = 500          # last window of the stream
RECOVERY_RATIO = 0.95
SUSTAIN = 30
GATE_MARGIN = 0.05  # learnability gate: pre-drift acc >= majority + 0.05 and drop >= 0.05


def rolling(correct, w=ROLL):
    c = np.cumsum(np.insert(correct, 0, 0.0))
    out = np.full(len(correct), np.nan)
    for i in range(len(correct)):
        lo = max(0, i - w + 1)
        out[i] = (c[i + 1] - c[lo]) / (i + 1 - lo)
    return out


def kappa(y, p):
    po = np.mean(y == p)
    pe = sum(np.mean(y == k) * np.mean(p == k) for k in (0, 1))
    return float((po - pe) / (1 - pe)) if pe < 1 else 0.0


def balanced_acc(y, p):
    rec = [np.mean(p[y == k] == k) for k in (0, 1) if np.any(y == k)]
    return float(np.mean(rec))


def rule_stability(snapshots, start, end):
    """Rule and class-probability stability between consecutive checkpoints in [start, end].

    For each pair of consecutive snapshots (t0, t1) with start <= t0 < t1 <= end:
      - class-probability change: total-variation distance 0.5 * sum|p_r(t1) - p_r(t0)|
        for every rule r present at both checkpoints, averaged with weights = support at t1
        (0 = rule's class distribution unchanged, 1 = completely changed);
      - rule turnover: share of the rules at t1 that did not exist at t0.
    Returns the means over all pairs (NaN if fewer than two checkpoints or no shared rules).
    """
    snaps = [(t, s) for t, s in snapshots if start <= t <= end]
    changes, turnovers = [], []
    for (t0, a), (t1, b) in zip(snaps, snaps[1:]):
        if not b:
            continue
        turnovers.append(sum(k not in a for k in b) / len(b))
        shared = [k for k in b if k in a]
        if shared:
            tv = np.array([0.5 * np.abs(b[k][0] - a[k][0]).sum() for k in shared])
            w = np.array([b[k][1] for k in shared])
            changes.append(float((tv * w).sum() / w.sum()))
    return (float(np.mean(changes)) if changes else np.nan,
            float(np.mean(turnovers)) if turnovers else np.nan)


def summarise(res, drift_at, warmup):
    y, pred = res["y"], res["pred"]
    n = len(y)
    s = slice(warmup, n)
    ys, ps = y[s], pred[s]
    correct = (ps == ys).astype(float)        # index 0 == stream position `warmup`
    d = drift_at - warmup
    roll = rolling(correct)
    pre_w = float(correct[d - ROLL:d].mean())
    maj_pre = float(max(ys[d - PRE:d].mean(), 1 - ys[d - PRE:d].mean()))
    maj_post = float(max(ys[d:d + POST].mean(), 1 - ys[d:d + POST].mean()))
    post_roll = roll[d:]
    t_min = int(np.nanargmin(post_roll))
    pmin = float(post_roll[t_min])
    drop = max(0.0, pre_w - pmin)
    target = RECOVERY_RATIO * pre_w
    # Recovery is searched only after the post-drift minimum (otherwise the
    # rolling window, still full of pre-drift samples, counts as "recovered").
    # Undefined (NaN) when there is no meaningful drop; censored at stream end.
    if drop < GATE_MARGIN:
        rec, recovered = np.nan, False
    else:
        rec, recovered = float(len(post_roll)), False
        for t in range(t_min, len(post_roll) - SUSTAIN + 1):
            if np.all(post_roll[t:t + SUSTAIN] >= target):
                rec, recovered = float(t), True
                break
    # Secondary definition: time to reach 95% of the model's OWN final level
    # (mean accuracy over the last 500 samples). Needed because a new concept
    # can have a different achievable accuracy (e.g. a different class prior).
    final_level = float(correct[-LATE:].mean())
    if drop < GATE_MARGIN:
        rec_final = np.nan
    else:
        rec_final = float(len(post_roll))
        for t in range(t_min, len(post_roll) - SUSTAIN + 1):
            if np.all(post_roll[t:t + SUSTAIN] >= RECOVERY_RATIO * final_level):
                rec_final = float(t)
                break
    alarms = np.asarray(res["alarms"], int)
    pre_alarms = int(np.sum(alarms < drift_at))
    post = alarms[alarms >= drift_at]
    delay = float(post[0] - drift_at) if len(post) else np.nan
    ent, pur, mar = res["ent"][s], res["pur"][s], res["mar"][s]
    ew = res["ew_pred"][s]
    agree = (ew == ps).astype(float)
    # Stability in the stable period (warm-up end .. drift) and, for contrast,
    # in the first POST samples after the drift.
    snaps = res.get("snapshots", [])
    cp_stable, turn_stable = rule_stability(snaps, warmup, drift_at)
    cp_post, turn_post = rule_stability(snaps, drift_at, drift_at + POST)
    return {
        "ewmaj_acc": float(np.mean(ew == ys)),
        "agree_ewmaj": float(agree.mean()),
        "agree_ewmaj_pre500": float(agree[d - PRE:d].mean()),
        "agree_ewmaj_post500": float(agree[d:d + POST].mean()),
        "acc": float(correct.mean()),
        "bal_acc": balanced_acc(ys, ps),
        "kappa": kappa(ys, ps),
        "majority_rate": float(max(ys.mean(), 1 - ys.mean())),
        "acc_stable": float(correct[:d].mean()),
        "acc_pre500": float(correct[d - PRE:d].mean()),
        "acc_post500": float(correct[d:d + POST].mean()),
        "acc_last500": float(correct[-LATE:].mean()),
        "majority_pre500": maj_pre,
        "majority_post500": maj_post,
        "pre_window_acc": pre_w,
        "min_post_rolling": pmin,
        "drop": drop,
        "recovery_samples": rec,
        "recovered": recovered,
        "recovery_to_final": rec_final,
        "gate_pass": bool(pre_w >= maj_pre + GATE_MARGIN and drop >= GATE_MARGIN),
        "alarms_pre_drift": pre_alarms,
        "detection_delay": delay,
        "n_alarms": int(len(alarms)),
        "act_entropy_pre": float(np.nanmean(ent[d - PRE:d])) if np.isfinite(ent).any() else np.nan,
        "act_entropy_post": float(np.nanmean(ent[d:d + POST])) if np.isfinite(ent).any() else np.nan,
        "purity_pre": float(np.nanmean(pur[d - PRE:d])) if np.isfinite(pur).any() else np.nan,
        "purity_post": float(np.nanmean(pur[d:d + POST])) if np.isfinite(pur).any() else np.nan,
        "margin_pre": float(np.nanmean(mar[d - PRE:d])) if np.isfinite(mar).any() else np.nan,
        "margin_post": float(np.nanmean(mar[d:d + POST])) if np.isfinite(mar).any() else np.nan,
        "cp_change_stable": cp_stable,
        "rule_turnover_stable": turn_stable,
        "cp_change_post500": cp_post,
        "rule_turnover_post500": turn_post,
        "n_rules_final": res["n_rules"],
        "ms_per_sample": res["ms_per_sample"],
        "ms_detector_per_sample": res["ms_detector_per_sample"],
        "ms_total_per_sample": res["ms_per_sample"] + res["ms_detector_per_sample"],
    }, roll
