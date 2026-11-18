| model | stream | majority rate | Safe acc | EW-majority acc | agree EW-majority | kappa | activation entropy | rule purity | vote margin | gate passes (/10) | class-prob change / 100 samples | rules (final) | PA acc (reference) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Safe, 5 rules | Agrawal abrupt | 0.522 | 0.641 | 0.641 | 1.000 | 0.281 | 0.999 | 0.684 | 0.368 | 0 | 0.033 | 5.0 | 0.580 |
| Safe, 5 rules | Agrawal gradual | 0.522 | 0.635 | 0.635 | 1.000 | 0.269 | 0.999 | 0.658 | 0.316 | 0 | 0.034 | 5.0 | 0.573 |
| Safe, 5 rules | SEA abrupt | 0.718 | 0.718 | 0.718 | 1.000 | 0.000 | 0.997 | 0.681 | 0.361 | 0 | 0.031 | 5.0 | 0.716 |
| Safe, 5 rules | 2-D abrupt | 0.544 | 0.575 | 0.546 | 0.917 | 0.105 | 0.987 | 0.556 | 0.078 | 2 | 0.033 | 5.0 | 0.743 |
| Safe, uncapped | Agrawal abrupt | 0.522 | 0.641 | 0.641 | 0.999 | 0.281 | 0.993 | 0.682 | 0.360 | 0 | 0.033 | 59.0 | 0.580 |
| Safe, uncapped | Agrawal gradual | 0.522 | 0.635 | 0.635 | 0.999 | 0.269 | 0.993 | 0.656 | 0.309 | 0 | 0.035 | 57.4 | 0.573 |
| Safe, uncapped | SEA abrupt | 0.718 | 0.718 | 0.718 | 1.000 | 0.000 | 0.989 | 0.680 | 0.359 | 0 | 0.031 | 81.5 | 0.716 |
| Safe, uncapped | 2-D abrupt | 0.544 | 0.659 | 0.546 | 0.851 | 0.283 | 0.966 | 0.593 | 0.093 | 8 | 0.032 | 47.1 | 0.743 |

EW-majority = predicts the class with the larger exponentially weighted count (λ = 0.99), i.e. the recent class prior, ignoring x. Means over 10 seeds (whole scored stream for majority rate, accuracy and agreement; 500 pre-drift samples for entropy and purity; stable period for class-probability change). Activation entropy is normalised (1 = all rules fire equally); vote margin = gap between the two class scores of the activation-weighted vote. Gate = pre-drift accuracy ≥ majority + 0.05 and drop ≥ 0.05.
