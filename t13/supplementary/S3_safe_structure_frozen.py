"""S3: under the published configuration, 5-rule Safe never merges and keeps the same 5 rules after the first samples.

A merge needs both supports >= min_support_for_merge (10), but a new rule has support 1
(`_maybe_merge_last_rule`). The budget then deletes the least-supported rule with np.argmin (first minimum).
In the first few dozen samples some older rules still have support 1 and are deleted instead, so a few new
rules survive; after that every new rule is the one deleted. From the end of the warm-up the same 5 rule
objects stay to the end of the stream (rule turnover 0), while their centres keep moving.

Evidence: rule creations and merges are counted by wrapping `_create_rule` and `_maybe_merge_last_rule`
from outside (the original methods are called unchanged); a merge is recorded when it removes a rule;
for every sample after the budget is full we check whether a new rule is still present after the step.
"""
import numpy as np

from _common import EvolvingNeuroFuzzyUnimSafe, header, stream

header("S3", "5-rule Safe, published configuration: merges and rule turnover")
WARMUP = 200
PUBLISHED = dict(max_rules=5, e=0.5, tau_merge=0.62, act_min_update=0.3, dist_safe_factor=3.0, forget_counts=0.99,
                 min_rules_for_merge=5, min_support_for_merge=10, buffer_size_separability=200)
for name in ("agrawal_abrupt", "sea_abrupt", "twod_abrupt"):
    X, y = stream(name, seed=0, n=5000, drift=2500)
    m = EvolvingNeuroFuzzyUnimSafe(n_features=X.shape[1], n_classes=2, **PUBLISHED)
    c = {"created": 0, "merges": 0}
    orig_create, orig_merge = m._create_rule, m._maybe_merge_last_rule

    def create(x, y_, sigma, _o=orig_create):
        c["created"] += 1
        _o(x, y_, sigma)

    def merge(_o=orig_merge):
        n0 = len(m.rules)
        _o()
        c["merges"] += int(len(m.rules) < n0)

    m._create_rule, m._maybe_merge_last_rule = create, merge
    full_at, created_full, survived_at, keep = None, 0, [], []
    for t in range(len(y)):
        held = list(m.rules)                       # holding the objects keeps their ids from being reused
        ids = {id(r) for r in held}
        n_created = c["created"]
        m.partial_fit(X[t:t + 1], y[t:t + 1])
        if full_at is not None:
            created_full += c["created"] - n_created
            survived_at += [t] * sum(id(r) not in ids for r in m.rules)
        elif len(m.rules) == 5:
            full_at = t
        if t == WARMUP - 1:                        # rule base at the end of the warm-up
            keep = list(m.rules)
            centres0 = np.stack([r.center for r in keep]).copy()
    same = [id(r) for r in m.rules] == [id(r) for r in keep]
    moved = float(np.abs(np.stack([r.center for r in m.rules]) - centres0).max()) if same else float("nan")
    print(f"{name:15s} budget full at sample {full_at}; rules created after that: {created_full}; "
          f"new rules that survived their step: {len(survived_at)}, last at sample {max(survived_at, default=None)}; "
          f"merges: {c['merges']}")
    print(f"{'':15s} same 5 rule objects from the end of the warm-up ({WARMUP}) to the end: {same}; "
          f"largest centre shift over that time: {moved:.3f} (scaled units)")
