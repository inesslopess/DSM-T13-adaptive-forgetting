# H. Feature weights and largest activation, 5-rule Safe baseline, 500 pre-drift samples

| stream | d | bound | seeds_all_w_uniform | max_act_max_in_those | share_ge_07_mean | share_ge_08_mean |
|---|---|---|---|---|---|---|
| agrawal_abrupt | 9 | 0.556 | 9 | 0.556 | 0.095 | 0.041 |
| agrawal_gradual | 9 | 0.556 | 9 | 0.556 | 0.096 | 0.041 |
| sea_abrupt | 3 | 0.667 | 9 | 0.667 | 0.045 | 0.035 |
| twod_abrupt | 2 | 0.750 | 7 | 0.750 | 0.797 | 0.094 |

Post-hoc read-only diagnostic (PROTOCOL, 6 Dec). seeds_all_w_uniform: seeds (of 10) in which all five rules at the drift still have the initial weights 1/d. bound = 0.5 + 1/(2d), the largest activation such a rule can reach. Replayed predictions equal the saved ones in every run.
