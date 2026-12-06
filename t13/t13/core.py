"""T13 core: unchanged baseline models, forgetting policies, triggers, prequential runner.

The original model files in ../baseline are imported unchanged (SHA-256 checked).
Policies act only through the public attributes the Safe model already exposes:
`forget_counts` (float) and each rule's `class_counts` (array).
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / "baseline"


# --------------------------------------------------------------------------
# Baseline integrity
# --------------------------------------------------------------------------

def verify_baseline() -> dict:
    manifest = json.loads((BASELINE / "manifest.json").read_text())
    out = {"commit": manifest["commit"]}
    for name in ("ENF_UnimNeuron_Safe.py", "ENF_UnimNeuron_PA.py"):
        digest = hashlib.sha256((BASELINE / name).read_bytes()).hexdigest()
        expected = manifest["files"][name]["sha256"]
        if digest != expected:
            raise RuntimeError(f"Baseline file modified: {name}")
        out[name] = digest
    return out


sys.path.insert(0, str(BASELINE))
from ENF_UnimNeuron_Safe import EvolvingNeuroFuzzyUnimSafe  # noqa: E402
from ENF_UnimNeuron_PA import EvolvingNeuroFuzzyUnimPA  # noqa: E402

# Configuration used for every Safe/PA run = the repository's published
# configuration (exp_sota_comparison.py / exp_ablation.py), restricted to the
# arguments the model code actually reads. The published scripts also pass
# safe_threshold, min_firing_for_update, drift_sensitivity (Safe) and use_PA_I,
# margin_threshold, decay_rate (PA); the constructors swallow them in **kwargs
# and never read them, so they are omitted here (no effect on predictions).
# Published differences from the defaults: Safe tau_merge=0.62 (no effect: merges
# need support >= 10 and a new rule has support 1) and PA C=0.25.
# PA stays uncapped (max_rules=None) instead of the published 5: W-row bug.
SAFE_CONFIG = dict(max_rules=5, e=0.5, alpha_add=0.3, tau_merge=0.62, act_min_update=0.3,
                   dist_safe_factor=3.0, forget_counts=0.99, min_rules_for_merge=5,
                   min_support_for_merge=10, buffer_size_separability=200)
PA_CONFIG = dict(max_rules=None, e=0.5, act_min_update=0.3, dist_safe_factor=3.0, C=0.25)


# --------------------------------------------------------------------------
# Drift detectors (trigger sources)
# --------------------------------------------------------------------------

class OracleTrigger:
    """Fires once at the known drift point (best case)."""
    def __init__(self, drift_at: int):
        self.drift_at = int(drift_at)

    def update(self, t: int, error: float) -> bool:
        return t == self.drift_at


class ADWINTrigger:
    """ADWIN on the prequential 0/1 error.

    Uses river.drift.ADWIN when River is installed. Otherwise a compact exact
    ADWIN-style fallback: keeps the last `max_window` errors, every `clock`
    steps tests every split point (step `clock`) with the Bifet & Gavalda (2007)
    cut threshold eps = sqrt(2/m * var * ln(2/d')) + 2/(3m) ln(2/d'), d' = delta/n,
    and drops the older part when the test fires.
    """
    def __init__(self, delta: float = 0.002, clock: int = 32, max_window: int = 3000):
        self.delta, self.clock, self.max_window = float(delta), int(clock), int(max_window)
        self.backend = "fallback"
        if importlib.util.find_spec("river") is not None:
            from river.drift import ADWIN
            self._river = ADWIN(delta=self.delta, clock=self.clock)
            self.backend = "river"
        else:
            self._river = None
            self.window: list[float] = []
            self._steps = 0

    def update(self, t: int, error: float) -> bool:
        if self._river is not None:
            self._river.update(error)
            return bool(self._river.drift_detected)
        self.window.append(float(error))
        if len(self.window) > self.max_window:
            self.window.pop(0)
        self._steps += 1
        if self._steps % self.clock or len(self.window) < 2 * self.clock:
            return False
        w = np.asarray(self.window)
        n = len(w)
        csum = np.cumsum(w)
        var = float(w.var())
        dprime = self.delta / math.log(max(n, 2))
        detected = False
        cut_at = 0
        for i in range(self.clock, n - self.clock + 1, self.clock):
            n0, n1 = i, n - i
            mu0, mu1 = csum[i - 1] / n0, (csum[-1] - csum[i - 1]) / n1
            m = 1.0 / (1.0 / n0 + 1.0 / n1)
            ln = math.log(2.0 / dprime)
            eps = math.sqrt(2.0 / m * var * ln) + 2.0 / (3.0 * m) * ln
            if abs(mu0 - mu1) > eps:
                detected, cut_at = True, i
        if detected:
            self.window = self.window[cut_at:]
        return detected


# --------------------------------------------------------------------------
# Forgetting policies (applied from outside the model)
# --------------------------------------------------------------------------

@dataclass
class Policy:
    kind: str = "fixed"          # fixed | twostate | reset
    base: float = 0.99
    fast: float = 0.90
    duration: int = 500
    _until: int = -1
    events: list = field(default_factory=list)

    def start(self, model):
        if hasattr(model, "forget_counts"):
            model.forget_counts = self.base

    def on_trigger(self, model, t):
        self.events.append(t)
        if self.kind == "twostate":
            self._until = t + self.duration
            model.forget_counts = self.fast
        elif self.kind == "reset":
            for r in model.rules:
                r.class_counts[:] = 0.0

    def step(self, model, t):
        if self.kind == "twostate" and self._until >= 0 and t >= self._until:
            model.forget_counts = self.base
            self._until = -1


# --------------------------------------------------------------------------
# Variants
# --------------------------------------------------------------------------

VARIANTS = {
    # name: (model, max_rules, policy kwargs, trigger)
    "S5_base_0.99":   ("safe", 5, dict(kind="fixed", base=0.99), None),
    "S5_fixed_0.95":  ("safe", 5, dict(kind="fixed", base=0.95), None),
    "S5_fixed_0.90":  ("safe", 5, dict(kind="fixed", base=0.90), None),
    "S5_oracle_2st":  ("safe", 5, dict(kind="twostate"), "oracle"),
    "S5_oracle_reset": ("safe", 5, dict(kind="reset"), "oracle"),
    "S5_adwin_2st":   ("safe", 5, dict(kind="twostate"), "adwin"),
    "S5_adwin_reset": ("safe", 5, dict(kind="reset"), "adwin"),
    "SU_base_0.99":   ("safe", None, dict(kind="fixed", base=0.99), None),
    "SU_fixed_0.90":  ("safe", None, dict(kind="fixed", base=0.90), None),
    "SU_oracle_2st":  ("safe", None, dict(kind="twostate"), "oracle"),
    "SU_oracle_reset": ("safe", None, dict(kind="reset"), "oracle"),
    "PA_uncapped":    ("pa", None, dict(kind="fixed"), None),
}


def make_model(kind, n_features, max_rules, act_min_update=None):
    """Build a baseline model with the published configuration.

    act_min_update (Safe only; E2 sweep, PROTOCOL 4 Dec): None keeps the published 0.3.
    It is a constructor argument the Safe code reads, so the model file stays unchanged.
    """
    if kind == "safe":
        cfg = dict(SAFE_CONFIG, max_rules=max_rules)
        if act_min_update is not None:
            cfg["act_min_update"] = float(act_min_update)
        return EvolvingNeuroFuzzyUnimSafe(n_features=n_features, n_classes=2, **cfg)
    cfg = dict(PA_CONFIG, max_rules=max_rules)
    return EvolvingNeuroFuzzyUnimPA(n_features=n_features, n_classes=2, **cfg)


# --------------------------------------------------------------------------
# Diagnostics (read-only)
# --------------------------------------------------------------------------

def safe_diagnostics(model, x):
    """Normalised activation entropy, support-weighted rule purity, vote margin."""
    acts, _ = model._compute_rule_activations_and_dists(x)
    R = len(acts)
    if R == 0 or acts.sum() <= 0:
        return np.nan, np.nan, np.nan
    q = acts / acts.sum()
    ent = float(-(q * np.log(q + 1e-12)).sum() / math.log(R)) if R > 1 else 0.0
    probs = np.stack([r.class_probs() for r in model.rules])
    sup = np.asarray([r.support for r in model.rules], float)
    purity = float((probs.max(1) * sup).sum() / sup.sum())
    agg = np.sort(q @ probs)
    margin = float(agg[-1] - agg[-2])
    return ent, purity, margin


def count_updated(before, rules, y):
    """Number of rules whose class_counts the last partial_fit updated (read-only diagnostic).

    before: {id(rule): (rule, class_counts copy)} taken just before partial_fit. Holding the
    rule objects keeps their ids from being reused by a rule created during partial_fit
    (same reason as in rule_snapshot). A rule that existed before counts if its counts
    changed; a rule created by this sample counts only if its counts differ from the
    one-hot counts it was created with.
    """
    k = 0
    for r in rules:
        if id(r) in before:
            k += int(not np.array_equal(before[id(r)][1], r.class_counts))
        else:
            onehot = np.zeros_like(r.class_counts); onehot[y] = 1.0
            k += int(not np.array_equal(onehot, r.class_counts))
    return k


CHECKPOINT_EVERY = 100   # samples between rule snapshots (stability metric, PROTOCOL §6)


def rule_snapshot(model):
    """{rule identity: (class probabilities, support)} for the current Safe rule base.

    Rules are identified by object identity (id), not list position, because the
    max_rules deletion removes rules from the middle of the list. The rule object
    itself is kept as the third element so it stays alive: Python may otherwise
    reuse a deleted rule's id for a new rule, which would look like the same rule.
    """
    return {id(r): (r.class_probs().copy(), float(r.support), r) for r in model.rules}


# --------------------------------------------------------------------------
# Prequential run
# --------------------------------------------------------------------------

def minmax_from_warmup(X, warmup):
    lo, hi = X[:warmup].min(0), X[:warmup].max(0)
    span = np.where(hi > lo, hi - lo, 1.0)
    return np.clip((X - lo) / span, 0.0, 1.0)


def run_one(stream, variant: str, warmup: int = 200, adwin_delta: float = 0.002,
            act_min_update: Optional[float] = None):
    kind, max_rules, pol_kw, trig = VARIANTS[variant]
    X = minmax_from_warmup(stream.X, warmup)
    y = stream.y
    n, d = X.shape
    model = make_model(kind, d, max_rules, act_min_update)
    policy = Policy(**pol_kw)
    policy.start(model)
    trigger = OracleTrigger(stream.drift_at) if trig == "oracle" else (
        ADWINTrigger(delta=adwin_delta) if trig == "adwin" else None)

    pred = np.full(n, -1, int)
    ent = np.full(n, np.nan); pur = np.full(n, np.nan); mar = np.full(n, np.nan)
    # Reference predictor for the "alternative explanation": an exponentially
    # weighted majority class with the baseline forgetting factor 0.99.
    ew_counts = np.zeros(2)
    ew_pred = np.full(n, -1, int)
    alarms = []
    snapshots = []            # (t, rule_snapshot) every CHECKPOINT_EVERY samples, Safe only
    n_updated = np.full(n, np.nan)   # rules whose class_counts the sample updated (Safe; PROTOCOL 6 Dec)
    t_model = 0.0             # predict + partial_fit
    t_det = 0.0               # trigger update + policy action
    for t in range(n):
        if kind == "safe" and t >= warmup and (t - warmup) % CHECKPOINT_EVERY == 0:
            snapshots.append((t, rule_snapshot(model)))           # state before sample t (read-only)
        x, yt = X[t], int(y[t])
        if t >= warmup:
            ew_pred[t] = int(np.argmax(ew_counts))
            t0 = time.perf_counter()
            yh = int(model.predict(x.reshape(1, -1))[0])          # PREDICT (past state only)
            t_model += time.perf_counter() - t0
            pred[t] = yh
            if kind == "safe":
                ent[t], pur[t], mar[t] = safe_diagnostics(model, x)
            err = float(yh != yt)                                  # EVALUATE
            if trigger is not None:
                t0 = time.perf_counter()
                fired = trigger.update(t, err)                     # detector overhead (timed)
                if fired:
                    alarms.append(t)
                    policy.on_trigger(model, t)
                t_det += time.perf_counter() - t0
        policy.step(model, t)
        before = {id(r): (r, r.class_counts.copy()) for r in model.rules} if kind == "safe" else None
        t0 = time.perf_counter()
        model.partial_fit(x.reshape(1, -1), np.asarray([yt]))      # LEARN
        t_model += time.perf_counter() - t0
        if kind == "safe":
            n_updated[t] = count_updated(before, model.rules, yt)
        ew_counts *= 0.99
        ew_counts[yt] += 1.0
    return dict(pred=pred, y=y, ew_pred=ew_pred, ent=ent, pur=pur, mar=mar, alarms=alarms,
                n_updated=n_updated,
                snapshots=snapshots,
                n_rules=int(model.n_rules_), ms_per_sample=1000 * t_model / n,
                ms_detector_per_sample=1000 * t_det / n,
                adwin_backend=getattr(trigger, "backend", ""))
