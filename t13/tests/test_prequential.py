"""Prequential order (predict -> evaluate -> learn), no future information, identical streams."""
import numpy as np
import pytest

import t13.core as core
from t13.core import OracleTrigger, minmax_from_warmup, run_one
from t13.streams import STREAMS, Stream

N, DRIFT, WARM = 600, 300, 100


def small_stream(seed=0):
    return STREAMS["twod_abrupt"](seed, N, DRIFT)


class Spy:
    """Wraps a model and records the order of predict / partial_fit calls."""
    def __init__(self, model, log):
        self._m, self.log = model, log

    def predict(self, X):
        self.log.append(("predict", X.tobytes()))
        return self._m.predict(X)

    def partial_fit(self, X, y):
        self.log.append(("fit", X.tobytes()))
        return self._m.partial_fit(X, y)

    def __getattr__(self, name):          # everything else goes to the real model
        return getattr(self._m, name)

    def __setattr__(self, name, value):
        if name in ("_m", "log"):
            object.__setattr__(self, name, value)
        else:
            setattr(self._m, name, value)


@pytest.mark.parametrize("variant", ["S5_base_0.99", "S5_oracle_reset", "PA_uncapped"])
def test_each_sample_is_predicted_before_it_is_learned(monkeypatch, variant):
    log = []
    real = core.make_model
    monkeypatch.setattr(core, "make_model", lambda *a: Spy(real(*a), log))
    s = small_stream()
    run_one(s, variant, warmup=WARM)
    X = minmax_from_warmup(s.X, WARM)
    fits = [k for k, (op, _) in enumerate(log) if op == "fit"]
    assert len(fits) == N                                  # every sample is learned once
    for t in range(N):
        x = X[t].reshape(1, -1).tobytes()
        k_fit = log.index(("fit", x))
        if t < WARM:
            assert ("predict", x) not in log                # warm-up: learned, not scored
        else:
            k_pred = log.index(("predict", x))
            assert k_pred < k_fit                          # predict first ...
            assert k_pred == k_fit - 1                     # ... immediately before its own update


def test_prediction_does_not_depend_on_current_or_future_labels():
    s = small_stream()
    base = run_one(s, "S5_base_0.99", warmup=WARM)["pred"]
    t = 400
    y2 = s.y.copy()
    y2[t:] = 1 - y2[t:]                                     # change the label at t and after
    pred2 = run_one(Stream(s.name, s.X, y2, s.drift_at, s.backend), "S5_base_0.99", warmup=WARM)["pred"]
    assert np.array_equal(base[: t + 1], pred2[: t + 1])    # predictions up to and including t unchanged


def test_scaler_uses_warmup_only():
    X = np.random.default_rng(0).normal(size=(500, 3))
    X2 = X.copy()
    X2[WARM:] *= 100.0                                      # change everything after the warm-up
    assert np.array_equal(minmax_from_warmup(X, WARM)[:WARM], minmax_from_warmup(X2, WARM)[:WARM])
    assert minmax_from_warmup(X2, WARM).min() >= 0 and minmax_from_warmup(X2, WARM).max() <= 1


def test_oracle_fires_once_at_drift_point():
    o = OracleTrigger(DRIFT)
    fired = [t for t in range(N) if o.update(t, 0.0)]
    assert fired == [DRIFT]


@pytest.mark.parametrize("name", list(STREAMS))
def test_streams_are_identical_for_the_same_seed(name):
    a, b, c = STREAMS[name](3, N, DRIFT), STREAMS[name](3, N, DRIFT), STREAMS[name](4, N, DRIFT)
    assert np.array_equal(a.X, b.X) and np.array_equal(a.y, b.y)
    assert not np.array_equal(a.X, c.X)                    # a different seed is a different stream


def test_all_variants_see_the_same_stream():
    # run_one never modifies the stream it is given
    s = small_stream()
    X0, y0 = s.X.copy(), s.y.copy()
    for v in core.VARIANTS:
        run_one(s, v, warmup=WARM)
    assert np.array_equal(s.X, X0) and np.array_equal(s.y, y0)


def test_stationary_control_has_no_concept_change():
    # Every label of the paper's ConceptDrift_Agrawal follows Agrawal function 0, before and after 2,500.
    from t13.streams import _agrawal_f0
    s = STREAMS["cda_stationary"](0, 4000, 2500)
    assert np.array_equal(_agrawal_f0(s.X), s.y)


def test_detector_time_is_measured_only_with_a_detector():
    s = small_stream()
    assert run_one(s, "S5_base_0.99", warmup=WARM)["ms_detector_per_sample"] == 0.0
    assert run_one(s, "S5_adwin_reset", warmup=WARM)["ms_detector_per_sample"] > 0.0


def test_numpy_fallback_matches_river_labels():
    river = pytest.importorskip("river")
    from river.datasets import synth
    from t13.streams import _agrawal_f0, _agrawal_f1
    for f, fn in [(0, _agrawal_f0), (1, _agrawal_f1)]:
        X, y = zip(*[(list(x.values()), yy) for x, yy in synth.Agrawal(classification_function=f, seed=1).take(2000)])
        assert np.array_equal(fn(np.array(X, float)), np.array(y))
