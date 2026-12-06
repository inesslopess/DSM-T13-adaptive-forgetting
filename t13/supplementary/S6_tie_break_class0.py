"""S6: when every rule's class counts are zero, ENF-UnimSafe predicts class 0 whatever the input.

`class_probs()` returns a uniform distribution for a rule whose counts sum to 0, so the activation-weighted
vote in `_predict_one` is exactly tied and `np.argmax` returns the first class, 0. Counts become all zero
after an external reset (the T13 reset policy); they stay zero while no rule passes the update gate, which
at act_min_update >= 0.7 is most samples (T13 E2, Table 5). `_predict_one` also returns 0 when there are no rules.

Evidence: a model is trained on a stream, its counts are set to zero from outside, and it predicts the next
500 inputs without learning; the same is repeated with the labels inverted (1 - y) during training.
"""
import numpy as np

from _common import EvolvingNeuroFuzzyUnimSafe, header, save, stream

header("S6", "tied vote after all class counts are zero -> class 0")
RESULT = {}
X, y = stream("agrawal_abrupt", seed=0, n=3000, drift=1500)
for label, ytrain in (("original labels", y), ("inverted labels", 1 - y)):
    m = EvolvingNeuroFuzzyUnimSafe(n_features=X.shape[1], n_classes=2, max_rules=5, tau_merge=0.62)
    for t in range(2000):
        m.partial_fit(X[t:t + 1], ytrain[t:t + 1])
    before = m.predict(X[2000:2500])
    for r in m.rules:
        r.class_counts[:] = 0.0
    after = m.predict(X[2000:2500])
    probs = np.stack([r.class_probs() for r in m.rules])
    print(f"{label:16s} share predicted 0 before zeroing: {np.mean(before == 0):.2f}; after: {np.mean(after == 0):.2f}; "
          f"rule class probabilities after zeroing all equal to [0.5, 0.5]: {np.allclose(probs, 0.5)}")
    RESULT[label.split()[0]] = dict(share0_before=float(np.mean(before == 0)), share0_after=float(np.mean(after == 0)),
                                    uniform=bool(np.allclose(probs, 0.5)))
empty = EvolvingNeuroFuzzyUnimSafe(n_features=X.shape[1], n_classes=2)
print(f"model with no rules predicts: {set(empty.predict(X[:100]).tolist())}")
save("S6", **RESULT)
print("Consequence in T13: after a reset, predictions are class 0 until rules are updated again; this helps when\n"
      "class 0 is the new majority (Agrawal, class-1 rate 0.68 -> 0.37) and hurts when it is the minority (SEA).")
