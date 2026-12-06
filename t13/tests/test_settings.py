"""Configurable run settings (Task 2, PROTOCOL 4 Dec): defaults must equal the frozen protocol."""
import numpy as np

from t13.core import SAFE_CONFIG, make_model, run_one
from t13.streams import GRADUAL_WIDTH, STREAMS


def test_act_min_update_default_and_override():
    assert make_model("safe", 2, 5).act_min_update == 0.3 == SAFE_CONFIG["act_min_update"]
    assert make_model("safe", 2, 5, 0.7).act_min_update == 0.7
    assert SAFE_CONFIG["act_min_update"] == 0.3            # the override does not leak into the config


def test_explicit_published_act_gives_identical_predictions():
    s = STREAMS["twod_abrupt"](0, 1200, 600)
    a = run_one(s, "S5_oracle_reset", warmup=200)["pred"]
    b = run_one(s, "S5_oracle_reset", warmup=200, act_min_update=0.3)["pred"]
    assert np.array_equal(a, b)


def test_act_min_update_changes_safe_predictions_only_through_the_model():
    s = STREAMS["twod_abrupt"](0, 1200, 600)
    a = run_one(s, "S5_base_0.99", warmup=200)["pred"]
    b = run_one(s, "S5_base_0.99", warmup=200, act_min_update=0.9)["pred"]
    assert not np.array_equal(a, b)
    assert np.array_equal(a[:200], b[:200])                 # warm-up is never predicted (-1)


def test_gradual_width_default_is_frozen_and_abrupt_ignores_width():
    assert GRADUAL_WIDTH == 500
    g = STREAMS["agrawal_gradual"]
    assert np.array_equal(g(0, 3000, 1500).y, g(0, 3000, 1500, 500).y)
    assert not np.array_equal(g(0, 3000, 1500).y, g(0, 3000, 1500, 100).y)
    t = STREAMS["twod_abrupt"]
    assert np.array_equal(t(0, 3000, 1500).X, t(0, 3000, 1500, 100).X)


def test_stream_length_and_drift_position():
    s = STREAMS["agrawal_abrupt"](0, 6000, 4000)
    assert len(s.y) == 6000 and s.drift_at == 4000


def test_update_count_matches_the_models_own_gate():
    """n_updated equals the number of rules passing Safe's gates in _safe_update_consequents.

    Activations depend on centres, widths and feature weights, not on class counts, so after
    partial_fit they equal the ones the update used, except when the feature weights are
    refreshed (every 50th sample), which is skipped.
    """
    from t13.core import count_updated
    s = STREAMS["twod_abrupt"](0, 700, 400)
    X = np.clip((s.X - s.X[:200].min(0)) / (s.X[:200].max(0) - s.X[:200].min(0)), 0, 1)
    totals = {}
    for act in (0.3, 0.7, 0.9):
        m = make_model("safe", 2, 5, act)
        checked, total = 0, 0
        for t in range(600):
            x, y = X[t], int(s.y[t])
            before = {id(r): (r, r.class_counts.copy()) for r in m.rules}
            m.partial_fit(x.reshape(1, -1), np.asarray([y]))
            got = count_updated(before, m.rules, y)
            total += got
            if t == 0 or m.K % 50 == 0:
                continue
            acts, dists = m._compute_rule_activations_and_dists(x)
            mx = acts.max()
            expected = 0 if mx < act else sum(
                a >= 0.5 * act * mx and d <= m.dist_safe_factor * r.sigma for r, a, d in zip(m.rules, acts, dists))
            assert got == expected, (act, t)
            checked += 1
        assert checked > 500
        totals[act] = total
    assert totals[0.3] >= totals[0.9]                          # a higher gate never updates more here
    res = run_one(s, "S5_base_0.99", warmup=200, act_min_update=0.3)
    assert np.isfinite(res["n_updated"]).all()
    assert np.isnan(run_one(s, "PA_uncapped", warmup=200)["n_updated"]).all()


def test_update_count_on_a_hand_made_rule_base():
    from types import SimpleNamespace as R
    from t13.core import count_updated
    a = R(class_counts=np.array([3.0, 1.0])); b = R(class_counts=np.array([0.0, 2.0]))
    before = {id(a): (a, a.class_counts.copy()), id(b): (b, b.class_counts.copy())}
    a.class_counts = a.class_counts * 0.99; a.class_counts[1] += 0.4    # a updated, b not
    new_plain = R(class_counts=np.array([0.0, 1.0]))                    # created, not updated (y = 1)
    new_upd = R(class_counts=np.array([0.0, 1.5]))                      # created and updated
    assert count_updated(before, [a, b, new_plain], 1) == 1
    assert count_updated(before, [a, b, new_plain, new_upd], 1) == 2
