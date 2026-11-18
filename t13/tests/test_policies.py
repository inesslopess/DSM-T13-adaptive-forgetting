"""Forgetting policies change only forget_counts / class_counts, and only at the right times."""
import copy

import numpy as np
import pytest

from t13.core import Policy, make_model

RULE_FIELDS = ("center", "sigma", "support", "w")   # everything in a rule except class_counts


def trained_safe(n=300, seed=0):
    """A 5-rule Safe model after n samples of a simple 2-D stream."""
    rng = np.random.default_rng(seed)
    m = make_model("safe", 2, 5)
    for _ in range(n):
        x = rng.random((1, 2))
        m.partial_fit(x, np.array([int(x[0, 0] > 0.5)]))
    assert m.n_rules_ > 0 and any(r.class_counts.sum() > 0 for r in m.rules)
    return m


def snapshot(m):
    """Deep copy of the model state, excluding the two attributes policies may change."""
    state = {k: copy.deepcopy(v) for k, v in vars(m).items() if k not in ("forget_counts", "rules")}
    rules = [{f: copy.deepcopy(getattr(r, f)) for f in RULE_FIELDS} for r in m.rules]
    return state, rules


def assert_same(a, b):
    def eq(x, y):
        if isinstance(x, np.ndarray):
            return np.array_equal(x, y)
        if isinstance(x, np.random.Generator):               # compare RNG state, not identity
            return x.bit_generator.state == y.bit_generator.state
        if isinstance(x, (list, tuple)):
            return len(x) == len(y) and all(eq(i, j) for i, j in zip(x, y))
        if isinstance(x, dict):
            return x.keys() == y.keys() and all(eq(x[k], y[k]) for k in x)
        if hasattr(x, "__dict__"):
            return eq(vars(x), vars(y))
        return x == y
    assert eq(a, b)


def test_fixed_policy_sets_rate_and_never_changes_it():
    m = trained_safe()
    p = Policy(kind="fixed", base=0.95)
    p.start(m)
    assert m.forget_counts == 0.95
    for t in range(1000):
        p.step(m, t)
        assert m.forget_counts == 0.95


@pytest.mark.parametrize("trigger_t", [0, 2500])
def test_twostate_switches_for_exactly_duration_samples(trigger_t):
    m = trained_safe()
    p = Policy(kind="twostate", base=0.99, fast=0.90, duration=500)
    p.start(m)
    counts_before = [r.class_counts.copy() for r in m.rules]
    rates = {}
    for t in range(trigger_t - 5 if trigger_t else 0, trigger_t + 520):
        if t == trigger_t:
            p.on_trigger(m, t)
        p.step(m, t)              # same order as run_one: trigger, step, then learn
        rates[t] = m.forget_counts
    for t, r in rates.items():
        expected = 0.90 if trigger_t <= t < trigger_t + 500 else 0.99
        assert r == expected, (t, r)
    # two-state only changes the rate; it never edits the counts itself
    assert all(np.array_equal(a, r.class_counts) for a, r in zip(counts_before, m.rules))


def test_twostate_retrigger_extends_fast_period():
    m = trained_safe()
    p = Policy(kind="twostate", duration=500)
    p.start(m)
    p.on_trigger(m, 100)
    p.on_trigger(m, 400)          # a second alarm while still fast
    for t in range(100, 1000):
        p.step(m, t)
        assert m.forget_counts == (0.90 if t < 900 else 0.99)


def test_reset_clears_counts_only_at_trigger():
    m = trained_safe()
    p = Policy(kind="reset")
    p.start(m)
    for t in range(10):
        p.step(m, t)
    assert any(r.class_counts.sum() > 0 for r in m.rules)   # nothing happens without a trigger
    p.on_trigger(m, 10)
    assert all(np.all(r.class_counts == 0.0) for r in m.rules)
    assert m.forget_counts == 0.99                          # the rate is untouched
    assert p.events == [10]


@pytest.mark.parametrize("kind", ["fixed", "twostate", "reset"])
def test_policy_touches_nothing_else(kind):
    m = trained_safe()
    p = Policy(kind=kind)
    p.start(m)
    before = snapshot(m)
    n_rules = m.n_rules_
    p.on_trigger(m, 50)
    for t in range(50, 700):
        p.step(m, t)
    assert m.n_rules_ == n_rules
    assert_same(before, snapshot(m))
