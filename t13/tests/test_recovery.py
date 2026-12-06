"""Final-campaign recovery measures (PROTOCOL.md, 4 Dec and 6 Dec): synthetic curves with known answers."""
import numpy as np

from t13.metrics import level_last, recovery_from, recovery_measures, window_acc

DRIFT = 400


def stream(post, n=1500, pre=1.0):
    """0/1 correctness: `pre` before DRIFT, then the list `post`, then 1s until n."""
    c = np.full(n, float(pre))
    post = np.asarray(post, float)
    c[DRIFT:DRIFT + len(post)] = post
    c[DRIFT + len(post):] = 1.0
    return c


def naive_recovery(correct, ref, finish, w=200, sustain=30):
    """Direct transcription of the definition, used as an independent check."""
    seg = correct[ref:]
    for t in range(w - 1, len(seg) - sustain + 1):
        if all(seg[t + k - w + 1:t + k + 1].mean() >= finish - 1e-9 for k in range(sustain)):
            return float(t), False
    return float(len(seg)), True


def test_known_answer_after_a_dip():
    # 100 wrong, then right: the window ending at t holds t-99 correct -> (t-99)/200 >= 0.80 from t = 259
    assert recovery_from(stream([0] * 100), DRIFT, 0.80) == (259.0, False)


def test_pre_drift_samples_never_enter_the_window():
    # Pre-drift all correct, so a trailing window would call this "recovered" at t = 0.
    # 300 wrong, then right: (t-299)/200 >= 0.80 from t = 459.
    assert recovery_from(stream([0] * 300), DRIFT, 0.80) == (459.0, False)


def test_floor_when_criterion_already_holds():
    # No drop at all: the value is the floor 199 (no "undefined if drop < 0.05" any more)
    assert recovery_from(stream([]), DRIFT, 0.80) == (199.0, False)


def test_censored_when_never_reached():
    c = np.ones(1500); c[DRIFT:] = 0.0
    assert recovery_from(c, DRIFT, 0.80) == (1100.0, True)       # samples from ref to stream end


def test_censored_when_too_little_stream_is_left():
    c = np.ones(1500)
    assert recovery_from(c, 1500 - 220, 0.5) == (220.0, True)    # 220 < 200 + 30 - 1 samples
    assert recovery_from(c, 1500 - 229, 0.5) == (199.0, False)   # exactly enough


def test_a_short_crossing_does_not_count():
    # 120 right then 300 wrong: windows at t = 199..201 are >= 0.59, then fall -> not 30 in a row.
    post = [1] * 120 + [0] * 300
    t, cens = recovery_from(stream(post), DRIFT, 0.59)
    assert t > 201 and not cens
    assert (t, cens) == naive_recovery(stream(post), DRIFT, 0.59)


def test_matches_naive_definition_on_random_curves():
    rng = np.random.default_rng(0)
    for p in (0.3, 0.6, 0.75):
        c = (rng.random(1500) < p).astype(float)
        c[900:] = (rng.random(600) < 0.85).astype(float)          # improves late
        for finish in (0.55, 0.7, 0.8):
            assert recovery_from(c, DRIFT, finish) == naive_recovery(c, DRIFT, finish)


def test_float_rounding_of_the_finish_line():
    # level 0.65 - 0.05 is not exactly 0.6 in floating point; 120/200 correct must still pass
    c = np.ones(1500); c[DRIFT:] = np.tile([1] * 3 + [0] * 2, 220)
    assert recovery_from(c, DRIFT, 0.65 - 0.05)[1] is False


def test_adwin_alarm_after_recovery_start_gives_detect_and_share():
    c = stream([0] * 100)
    m = recovery_measures(c, DRIFT, [DRIFT + 50], level_ref=0.85, trigger="adwin")
    assert m["rec_drift"] == 259.0
    # from the alarm: 50 wrong then right -> (t-49)/200 >= 0.80 from t = 209
    assert m["rec_detect"] == 209.0 and m["rec_detect_censored"] is False
    assert m["detect_share"] == 50.0 and m["recovered_before_alarm"] is False


def test_adwin_recovered_before_alarm():
    c = stream([])                                    # recovered at the floor, drift + 199
    m = recovery_measures(c, DRIFT, [DRIFT + 300], level_ref=0.85, trigger="adwin")
    assert m["recovered_before_alarm"] is True
    assert np.isnan(m["rec_detect"]) and np.isnan(m["detect_share"])


def test_adwin_without_post_drift_alarm_and_pre_drift_alarms_ignored():
    c = stream([0] * 100)
    m = recovery_measures(c, DRIFT, [DRIFT - 100], level_ref=0.85, trigger="adwin")
    assert np.isnan(m["first_alarm"]) and np.isnan(m["rec_detect"])
    assert m["recovered_before_alarm"] is False and m["rec_drift"] == 259.0


def test_alarm_exactly_at_the_drift_counts_as_post_drift():
    m = recovery_measures(stream([0] * 100), DRIFT, [DRIFT], level_ref=0.85, trigger="adwin")
    assert m["first_alarm"] == DRIFT and m["rec_detect"] == 259.0 and m["detect_share"] == 0.0


def test_censored_detect_gives_no_share():
    c = np.ones(1500); c[DRIFT:] = 0.0
    m = recovery_measures(c, DRIFT, [DRIFT + 100], level_ref=0.85, trigger="adwin")
    assert m["rec_drift_censored"] and m["rec_detect_censored"]
    assert m["rec_detect"] == 1000.0 and np.isnan(m["detect_share"])


def test_oracle_detect_equals_drift():
    m = recovery_measures(stream([0] * 100), DRIFT, [], level_ref=0.85, trigger="oracle")
    assert m["rec_detect"] == m["rec_drift"] == 259.0 and m["detect_share"] == 0.0


def test_untriggered_variant_has_no_detect():
    m = recovery_measures(stream([0] * 100), DRIFT, [], level_ref=0.85, trigger="none")
    assert np.isnan(m["rec_detect"]) and np.isnan(m["detect_share"])


def test_own_level_secondary_measure():
    # Last 500 samples: 3 of 5 right -> own level 0.6, finish 0.55; reference level 0.85 is never reached
    c = np.ones(1500); c[DRIFT:] = np.tile([1, 1, 1, 0, 0], 220)
    m = recovery_measures(c, DRIFT, [], level_ref=0.85, trigger="none")
    assert np.isclose(m["level_own"], 0.6) and np.isclose(level_last(c), 0.6)
    assert m["rec_drift_censored"] is True
    assert m["rec_drift_own"] == 199.0 and m["rec_drift_own_censored"] is False


def test_window_acc_and_past_end():
    c = np.r_[np.zeros(100), np.ones(100)]
    assert window_acc(c, 50, 150) == 0.5
    assert np.isnan(window_acc(c, 150, 250))
