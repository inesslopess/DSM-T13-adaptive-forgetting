# Table 6 — E3: validation at 20,000 samples (drift at 10,000) and the 30-seed power check

## 6a. Levels (mean over 10 seeds, n = 20,000)

| Stream | Variant | acc | stable | pre-500 | post-500 | last-500 | majority pre / post | rules | alarms before drift | detected (median delay) |
|---|---|---|---|---|---|---|---|---|---|---|
| agrawal abrupt | baseline (λ=0.99) | 0.643 | 0.673 | 0.677 | 0.582 | 0.612 | 0.677 / 0.626 | 5 | – | – |
| agrawal abrupt | oracle reset | 0.644 | 0.673 | 0.677 | 0.620 | 0.612 | 0.677 / 0.626 | 5 | – | – |
| agrawal abrupt | ADWIN reset | 0.643 | 0.673 | 0.677 | 0.583 | 0.612 | 0.677 / 0.626 | 5 | 0 | 10/10 (135) |
| agrawal abrupt | ADWIN two-state | 0.642 | 0.673 | 0.677 | 0.570 | 0.612 | 0.677 / 0.626 | 5 | 0 | 10/10 (135) |
| agrawal abrupt | fixed λ=0.95 | 0.633 | 0.668 | 0.674 | 0.602 | 0.595 | 0.677 / 0.626 | 5 | – | – |
| twod abrupt | uncapped: baseline | 0.658 | 0.713 | 0.723 | 0.621 | 0.617 | 0.518 / 0.585 | 62 | – | – |
| twod abrupt | uncapped: oracle reset | 0.658 | 0.713 | 0.723 | 0.606 | 0.617 | 0.518 / 0.585 | 62 | – | – |
| twod abrupt | PA uncapped | 0.810 | 0.830 | 0.871 | 0.673 | 0.851 | 0.518 / 0.585 | 62 | – | – |

## 6b. Differences vs. the same-family baseline (median paired difference [bootstrap 95% CI])

| Stream | Variant | [drift, +500), n = 20,000 | same at n = 5,000 (Table 4b) | [drift, +1,000) | stable acc. | acc | Δ rec_drift (samples) | rec_drift median (censored) | [alarm, +500) |
|---|---|---|---|---|---|---|---|---|---|
| agrawal abrupt | oracle reset | +3.5* [+2.8, +5.2] | +3.5* [+2.9, +4.7] | +1.8* [+1.4, +2.6] | +0.00 [+0.00, +0.00] | +0.1* [+0.1, +0.1] | -49* [-67, -26] | 199 (0) | – |
| agrawal abrupt | ADWIN reset | +0.0 [-0.2, +0.2] | +0.0 [-0.6, +0.0] | +0.0 [-0.1, +0.1] | +0.00 [+0.00, +0.00] | -0.0 [-0.0, +0.0] | +0 [-3, +0] | 264 (0) | -0.4 [-0.8, +0.0] |
| agrawal abrupt | ADWIN two-state | -0.7 [-3.0, +0.0] | -1.7 [-2.5, +0.0] | -0.7 [-1.9, +0.0] | +0.00 [+0.00, +0.00] | -0.1* [-0.1, -0.1] | +0 [+0, +14] | 272 (0) | -3.6* [-4.6, -2.7] |
| agrawal abrupt | fixed λ=0.95 | +1.8* [+0.8, +3.4] | +2.2* [+0.8, +2.9] | -0.1 [-0.4, +0.6] | -0.39* [-0.56, -0.34] | -1.0* [-1.1, -0.9] | -33* [-50, -15] | 215 (0) | – |
| agrawal abrupt | baseline (λ=0.99) (reference) | – | – | – | – | – | – | 267 (0) | – |
| twod abrupt | uncapped: oracle reset | -1.3* [-2.8, -0.4] | -1.8 [-3.4, -0.3] | -0.7* [-1.4, -0.2] | +0.00 [+0.00, +0.00] | -0.0* [-0.1, -0.0] | +0 [+0, +0] | 199 (0) | – |
| twod abrupt | PA uncapped | +5.6* [+0.5, +9.6] | – | +8.2* [+4.6, +9.5] | +10.54* [+9.24, +14.73] | +14.7* [+14.1, +16.6] | – | 3243 (0) | – |
| twod abrupt | uncapped: baseline (reference) | – | – | – | – | – | – | 199 (0) | – |

Accuracy differences in points. * = Holm p < 0.05 within metric × scenario (Agrawal: 4 tests, 2 for ADWIN-only metrics; 2-D: 2 tests, 1 for rec_drift). 2-D: PA is compared with uncapped Safe on accuracy only; its rec_drift is to its own final level (descriptive). Full results: results/e3_n20000/e3_tests.csv.

## 6c. 30-seed power check (Agrawal abrupt, n = 5,000, seeds 10–39; oracle reset vs. baseline)

| Metric | pairs | censored | median difference [95% CI] | p | Holm p (2 tests) |
|---|---|---|---|---|---|
| deficit_post500 | 30 | 0 | +4.2 [+3.5, +4.7] | 1.7e-06 | 3.4e-06 |
| rec_drift | 30 | 0 | -34 [-49, -24] | 2.9e-06 | 3.4e-06 |

Seeds 0–9 of this campaign reproduce runs_all.csv exactly (timing excepted) and are not part of the test.
