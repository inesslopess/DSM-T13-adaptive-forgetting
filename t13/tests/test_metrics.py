"""Rule / class-probability stability metric."""
import numpy as np

from t13.core import CHECKPOINT_EVERY, run_one
from t13.metrics import rule_stability, summarise
from t13.streams import STREAMS


def snap(**rules):
    """rules: name -> (probs, support); names stand in for rule identities."""
    return {k: (np.asarray(p, float), float(s), None) for k, (p, s) in rules.items()}


def test_unchanged_rules_give_zero_change_and_turnover():
    s = snap(a=([0.7, 0.3], 10), b=([0.2, 0.8], 5))
    assert rule_stability([(0, s), (100, s), (200, s)], 0, 200) == (0.0, 0.0)


def test_change_is_support_weighted_total_variation():
    s0 = snap(a=([1.0, 0.0], 1), b=([0.5, 0.5], 1))
    s1 = snap(a=([0.0, 1.0], 3), b=([0.5, 0.5], 1))     # a flips completely (TV=1), b unchanged
    change, turnover = rule_stability([(0, s0), (100, s1)], 0, 100)
    assert np.isclose(change, (1.0 * 3 + 0.0 * 1) / 4)
    assert turnover == 0.0


def test_new_rules_count_as_turnover_not_change():
    s0 = snap(a=([0.5, 0.5], 1))
    s1 = snap(a=([0.5, 0.5], 2), c=([1.0, 0.0], 1))      # c is new
    change, turnover = rule_stability([(0, s0), (100, s1)], 0, 100)
    assert change == 0.0 and turnover == 0.5


def test_window_limits_and_too_few_checkpoints():
    s = snap(a=([0.5, 0.5], 1))
    assert np.isnan(rule_stability([(0, s)], 0, 100)[0])
    assert np.isnan(rule_stability([(0, s), (500, s)], 0, 100)[0])   # 2nd checkpoint outside


def test_run_produces_stability_and_reset_raises_post_drift_change():
    st = STREAMS["twod_abrupt"](0, 1500, 800)
    out = {}
    for v in ("S5_base_0.99", "S5_oracle_reset", "PA_uncapped"):
        res = run_one(st, v, warmup=200)
        out[v] = summarise(res, st.drift_at, 200)[0]
    base = out["S5_base_0.99"]
    assert 0.0 <= base["cp_change_stable"] <= 1.0 and 0.0 <= base["rule_turnover_stable"] <= 1.0
    # oracle reset acts at the drift: identical before it, more class-probability change after it
    assert out["S5_oracle_reset"]["cp_change_stable"] == base["cp_change_stable"]
    assert out["S5_oracle_reset"]["cp_change_post500"] > base["cp_change_post500"]
    assert np.isnan(out["PA_uncapped"]["cp_change_stable"])           # Safe-only metric
    assert len(run_one(st, "S5_base_0.99", warmup=200)["snapshots"]) == (1500 - 200) // CHECKPOINT_EVERY
