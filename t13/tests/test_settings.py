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
