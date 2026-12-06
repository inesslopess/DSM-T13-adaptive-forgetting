# Table 4 — Recovery after the drift (final definitions, PROTOCOL.md 4 and 6 Dec)

## 4a. Recovery time (samples). Finish line = same-family baseline's last-500 accuracy − 0.05

| Stream | Variant | Detected | rec_drift median [IQR] | at floor / censored | Δ rec_drift vs base | Δ own-level (secondary) | rec_detect median | recovered before alarm | Δ rec_detect vs base from alarm | detection share median (n) |
|---|---|---|---|---|---|---|---|---|---|---|
| Agrawal abrupt | baseline (λ=0.99) | – | 256 [222, 306] | 2 / 0 | – | – | – | – | – | – |
| Agrawal abrupt | fixed λ=0.95 | – | 199 [199, 259] | 6 / 0 | -33 [-56, -7] | -44 [-65, -14] | – | – | – | – |
| Agrawal abrupt | fixed λ=0.90 | – | 215 [199, 301] | 4 / 0 | -18 [-36, +0] | -48 [-79, -14] | – | – | – | – |
| Agrawal abrupt | oracle two-state | oracle | 222 [200, 301] | 3 / 0 | -18 [-32, +0] | -18 [-32, +0] | 222 | – | – | – |
| Agrawal abrupt | oracle reset | oracle | 199 [199, 247] | 7 / 0 | -47 [-57, -14] | -47 [-57, -14] | 199 | – | – | – |
| Agrawal abrupt | ADWIN two-state | 10/10 | 286 [226, 307] | 2 / 0 | +0 [+0, +21] | +0 [-6, +21] | 199 (7) | 3 | +0 [+0, +0] | 99 (7) |
| Agrawal abrupt | ADWIN reset | 10/10 | 255 [217, 310] | 2 / 0 | +0 [+0, +6] | +0 [-0, +6] | 199 (7) | 3 | +0 [+0, +13] | 63 (7) |
| Agrawal abrupt | uncapped: baseline | – | 256 [220, 306] | 2 / 0 | – | – | – | – | – | – |
| Agrawal abrupt | uncapped: fixed λ=0.90 | – | 222 [199, 289] | 4 / 0 | -17 [-45, -6] | -46 [-68, -13] | – | – | – | – |
| Agrawal abrupt | uncapped: oracle two-state | oracle | 240 [200, 289] | 3 / 0 | -11 [-33, -4] | -11 [-29, -4] | 240 | – | – | – |
| Agrawal abrupt | uncapped: oracle reset | oracle | 199 [199, 254] | 6 / 0 | -47 [-52, -13] | -47 [-52, -13] | 199 | – | – | – |
| Agrawal abrupt | PA uncapped (reference) | – | 199 [199, 199] | 8 / 0 | – | – | – | – | – | – |
| Agrawal gradual | baseline (λ=0.99) | – | 331 [252, 342] | 0 / 0 | – | – | – | – | – | – |
| Agrawal gradual | fixed λ=0.95 | – | 320 [260, 379] | 2 / 0 | -2 [-14, +35] | -41* [-130, -28] | – | – | – | – |
| Agrawal gradual | fixed λ=0.90 | – | 371 [309, 474] | 1 / 0 | +50 [-4, +206] | -33 [-97, +52] | – | – | – | – |
| Agrawal gradual | oracle two-state | oracle | 371 [309, 474] | 0 / 0 | +50 [-2, +132] | +50 [-2, +151] | 371 | – | – | – |
| Agrawal gradual | oracle reset | oracle | 317 [242, 378] | 1 / 0 | -2 [-26, +14] | -2 [-26, +14] | 317 | – | – | – |
| Agrawal gradual | ADWIN two-state | 8/10 | 346 [312, 430] | 0 / 0 | +22 [+0, +190] | +22 [+0, +190] | 199 (8) | 0 | +0 [+0, +272] | 104 (8) |
| Agrawal gradual | ADWIN reset | 8/10 | 330 [252, 348] | 0 / 0 | +0 [-0, +8] | +0 [-0, +8] | 199 (8) | 0 | +0 [+0, +0] | 100 (8) |
| Agrawal gradual | uncapped: baseline | – | 329 [254, 344] | 0 / 0 | – | – | – | – | – | – |
| Agrawal gradual | uncapped: fixed λ=0.90 | – | 347 [305, 471] | 1 / 0 | +41 [-24, +200] | -40 [-86, +50] | – | – | – | – |
| Agrawal gradual | uncapped: oracle two-state | oracle | 347 [305, 471] | 0 / 0 | +41 [-24, +142] | +41 [-24, +142] | 347 | – | – | – |
| Agrawal gradual | uncapped: oracle reset | oracle | 316 [217, 380] | 3 / 0 | -5 [-32, +12] | -5 [-28, +12] | 316 | – | – | – |
| Agrawal gradual | PA uncapped (reference) | – | 298 [236, 350] | 2 / 0 | – | – | – | – | – | – |
| SEA abrupt | baseline (λ=0.99) | – | 199 [199, 204] | 7 / 0 | – | – | – | – | – | – |
| SEA abrupt | fixed λ=0.95 | – | 199 [199, 204] | 7 / 0 | +0 [+0, +0] | +0 [+0, +0] | – | – | – | – |
| SEA abrupt | fixed λ=0.90 | – | 199 [199, 207] | 7 / 0 | +0 [+0, +6] | +0 [+0, +6] | – | – | – | – |
| SEA abrupt | oracle two-state | oracle | 199 [199, 207] | 7 / 0 | +0 [+0, +6] | +0 [+0, +6] | 199 | – | – | – |
| SEA abrupt | oracle reset | oracle | 199 [199, 204] | 7 / 0 | +0 [+0, +0] | +0 [+0, +0] | 199 | – | – | – |
| SEA abrupt | ADWIN two-state | 8/10 | 199 [199, 204] | 7 / 0 | +0 [+0, +0] | +0 [+0, +0] | – | 8 | – | – |
| SEA abrupt | ADWIN reset | 8/10 | 199 [199, 204] | 7 / 0 | +0 [+0, +0] | +0 [+0, +0] | – | 8 | – | – |
| SEA abrupt | uncapped: baseline | – | 199 [199, 204] | 7 / 0 | – | – | – | – | – | – |
| SEA abrupt | uncapped: fixed λ=0.90 | – | 199 [199, 206] | 7 / 0 | +0 [+0, +0] | +0 [+0, +0] | – | – | – | – |
| SEA abrupt | uncapped: oracle two-state | oracle | 199 [199, 206] | 7 / 0 | +0 [+0, +0] | +0 [+0, +0] | 199 | – | – | – |
| SEA abrupt | uncapped: oracle reset | oracle | 199 [199, 204] | 7 / 0 | +0 [+0, +0] | +0 [+0, +0] | 199 | – | – | – |
| SEA abrupt | PA uncapped (reference) | – | 199 [199, 219] | 7 / 0 | – | – | – | – | – | – |
| 2-D abrupt | baseline (λ=0.99) | – | 199 [199, 199] | 8 / 0 | – | – | – | – | – | – |
| 2-D abrupt | fixed λ=0.95 | – | 199 [199, 205] | 7 / 0 | +0 [+0, +4] | +0 [+0, +0] | – | – | – | – |
| 2-D abrupt | fixed λ=0.90 | – | 199 [199, 229] | 6 / 0 | +0 [+0, +7] | +0 [-13, +0] | – | – | – | – |
| 2-D abrupt | oracle two-state | oracle | 199 [199, 226] | 6 / 0 | +0 [+0, +5] | +0 [+0, +5] | 199 | – | – | – |
| 2-D abrupt | oracle reset | oracle | 199 [199, 218] | 7 / 0 | +0 [+0, +0] | +0 [+0, +0] | 199 | – | – | – |
| 2-D abrupt | ADWIN two-state | 1/10 | 199 [199, 199] | 8 / 0 | +0 [+0, +0] | +0 [+0, +0] | – | 1 | – | – |
| 2-D abrupt | ADWIN reset | 1/10 | 199 [199, 199] | 8 / 0 | +0 [+0, +0] | +0 [+0, +0] | – | 1 | – | – |
| 2-D abrupt | uncapped: baseline | – | 199 [199, 199] | 9 / 0 | – | – | – | – | – | – |
| 2-D abrupt | uncapped: fixed λ=0.90 | – | 199 [199, 199] | 10 / 0 | +0 [+0, +0] | +0 [+0, +0] | – | – | – | – |
| 2-D abrupt | uncapped: oracle two-state | oracle | 199 [199, 199] | 10 / 0 | +0 [+0, +0] | +0 [+0, +0] | 199 | – | – | – |
| 2-D abrupt | uncapped: oracle reset | oracle | 199 [199, 199] | 8 / 0 | +0 [+0, +0] | +0 [+0, +0] | 199 | – | – | – |
| 2-D abrupt | PA uncapped (reference) | – | 880 [841, 1002] | 0 / 0 | – | – | – | – | – | – |

Δ = median paired difference variant − baseline over seeds (negative = faster), bootstrap 95% CI, * = Holm p < 0.05 (Holm within metric × model family: S5 24 tests for rec_drift, 8 for rec_detect; SU 12). Censored values enter at their censoring value. n.t. = not tested (< 6 pairs). Recovery times have a floor of 199 (first window made only of post-reference samples). rec_detect is measured from the first post-drift ADWIN alarm and compared with the baseline's recovery from that same alarm (PROTOCOL 6 Dec); runs that recovered before the alarm have no rec_detect. Oracle variants: rec_detect = rec_drift. PA: own level, descriptive only.

## 4b. Post-drift accuracy deficit vs. the same-family baseline (points)

| Stream | Variant | [drift, +500) | [drift, +1,000) | [alarm, +500) | [alarm, +1,000) |
|---|---|---|---|---|---|
| Agrawal abrupt | fixed λ=0.95 | +2.2* [+0.8, +2.9] | -0.1 [-0.4, +0.8] | – | – |
| Agrawal abrupt | fixed λ=0.90 | +0.2 [-1.2, +1.0] | -2.2* [-2.8, -1.0] | – | – |
| Agrawal abrupt | oracle two-state | -0.3 [-1.2, +0.2] | -0.2 [-0.6, +0.1] | – | – |
| Agrawal abrupt | oracle reset | +3.5* [+2.9, +4.7] | +1.8* [+1.5, +2.4] | – | – |
| Agrawal abrupt | ADWIN two-state | -1.7 [-2.5, +0.0] | -1.4 [-1.9, +0.0] | -3.0* [-3.8, -2.0] | -1.7* [-1.9, -1.0] |
| Agrawal abrupt | ADWIN reset | +0.0 [-0.6, +0.0] | -0.1 [-0.3, +0.0] | -0.2 [-0.6, +0.0] | -0.1 [-0.3, +0.0] |
| Agrawal abrupt | uncapped: fixed λ=0.90 | -0.3 [-1.5, +0.6] | -2.5* [-3.1, -1.3] | – | – |
| Agrawal abrupt | uncapped: oracle two-state | -0.5 [-1.6, -0.1] | -0.3 [-0.9, -0.1] | – | – |
| Agrawal abrupt | uncapped: oracle reset | +3.3* [+2.6, +4.6] | +1.7* [+1.3, +2.4] | – | – |
| Agrawal gradual | fixed λ=0.95 | -0.9 [-1.4, +0.8] | -1.3 [-1.8, -0.4] | – | – |
| Agrawal gradual | fixed λ=0.90 | -2.1* [-4.0, -0.8] | -2.9* [-4.0, -2.5] | – | – |
| Agrawal gradual | oracle two-state | -1.4* [-3.8, -0.6] | -0.7* [-1.9, -0.4] | – | – |
| Agrawal gradual | oracle reset | -0.1 [-1.4, +1.8] | -0.1 [-0.6, +0.9] | – | – |
| Agrawal gradual | ADWIN two-state | -2.0 [-3.2, +0.0] | -1.7 [-2.3, -0.7] | -3.8* [-5.0, -2.6] | -1.9* [-2.5, -1.3] |
| Agrawal gradual | ADWIN reset | +0.0 [-0.1, +0.1] | +0.0 [-0.1, +0.1] | +0.0 [-0.2, +0.2] | +0.0 [-0.1, +0.1] |
| Agrawal gradual | uncapped: fixed λ=0.90 | -1.9* [-4.2, -1.0] | -3.0* [-4.3, -2.4] | – | – |
| Agrawal gradual | uncapped: oracle two-state | -1.6* [-4.0, -0.8] | -0.9* [-2.0, -0.5] | – | – |
| Agrawal gradual | uncapped: oracle reset | +0.2 [-1.4, +1.8] | +0.1 [-0.7, +0.9] | – | – |
| SEA abrupt | fixed λ=0.95 | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | – | – |
| SEA abrupt | fixed λ=0.90 | -0.4 [-0.8, -0.1] | -0.4 [-0.6, -0.2] | – | – |
| SEA abrupt | oracle two-state | -0.4 [-0.8, -0.2] | -0.2 [-0.5, -0.1] | – | – |
| SEA abrupt | oracle reset | -0.2 [-0.6, +0.0] | -0.1 [-0.3, +0.0] | – | – |
| SEA abrupt | ADWIN two-state | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | -0.4 [-0.8, +0.0] | -0.2 [-0.4, -0.1] |
| SEA abrupt | ADWIN reset | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | +0.0 [-0.4, +0.0] | +0.0 [-0.2, +0.0] |
| SEA abrupt | uncapped: fixed λ=0.90 | -0.2 [-0.4, +0.0] | -0.3* [-0.4, -0.1] | – | – |
| SEA abrupt | uncapped: oracle two-state | -0.2 [-0.4, +0.0] | -0.1 [-0.3, +0.0] | – | – |
| SEA abrupt | uncapped: oracle reset | -0.2 [-0.3, +0.0] | -0.1 [-0.2, +0.0] | – | – |
| 2-D abrupt | fixed λ=0.95 | -0.9* [-1.4, -0.6] | -0.8 [-1.0, -0.4] | – | – |
| 2-D abrupt | fixed λ=0.90 | -2.4* [-3.3, -1.2] | -2.3* [-3.2, -1.3] | – | – |
| 2-D abrupt | oracle two-state | -2.3 [-3.1, -0.8] | -1.3 [-1.6, -0.5] | – | – |
| 2-D abrupt | oracle reset | -0.2 [-0.6, +0.0] | -0.1 [-0.3, +0.0] | – | – |
| 2-D abrupt | ADWIN two-state | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | – | – |
| 2-D abrupt | ADWIN reset | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | – | – |
| 2-D abrupt | uncapped: fixed λ=0.90 | -1.3 [-4.0, +0.4] | +0.5 [-1.3, +1.3] | – | – |
| 2-D abrupt | uncapped: oracle two-state | -0.9 [-3.2, +1.0] | +0.2 [-1.3, +0.7] | – | – |
| 2-D abrupt | uncapped: oracle reset | -1.8 [-3.4, -0.3] | -0.9 [-1.7, -0.2] | – | – |
| Stationary control | fixed λ=0.95 | -0.2* [-0.6, -0.1] | -0.3* [-0.6, -0.2] | – | – |
| Stationary control | fixed λ=0.90 | -1.9* [-2.3, -1.1] | -2.0* [-2.6, -1.4] | – | – |
| Stationary control | oracle two-state | -1.8* [-2.3, -1.0] | -1.0* [-1.2, -0.6] | – | – |
| Stationary control | oracle reset | -0.2* [-0.4, -0.1] | -0.1* [-0.2, -0.1] | – | – |
| Stationary control | ADWIN two-state | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | – | – |
| Stationary control | ADWIN reset | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | – | – |
| Stationary control | uncapped: fixed λ=0.90 | -2.3* [-2.8, -1.3] | -2.3* [-2.8, -1.5] | – | – |
| Stationary control | uncapped: oracle two-state | -2.2* [-2.8, -1.3] | -1.1* [-1.5, -0.7] | – | – |
| Stationary control | uncapped: oracle reset | -0.2* [-0.4, +0.0] | -0.1* [-0.2, +0.0] | – | – |

Positive = higher accuracy than the baseline. Median paired difference [bootstrap 95% CI], * = Holm p < 0.05 within metric × model family × stream group (drift streams: S5 24 tests, SU 12; alarm windows: S5 8 minus untested; stationary control: S5 6, SU 3). [drift, +500) is the same window as Table 1's Δpost, but Table 1 shows the mean paired difference and this table the median (e.g. oracle reset, Agrawal abrupt: mean +3.6, median +3.5). Stationary control: nominal point 2,500 (cost of an unnecessary action).
