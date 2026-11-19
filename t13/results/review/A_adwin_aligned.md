| stream | variant | runs_detected | median_delay | mean_diff_pts | ci_lo_pts | ci_hi_pts | p | p_holm |
|---|---|---|---|---|---|---|---|---|
| agrawal_abrupt | S5_adwin_2st | 10 | 131.000 | -2.548 | -3.800 | -1.739 | 0.004 | 0.031 |
| agrawal_abrupt | S5_adwin_reset | 10 | 131.000 | -1.101 | -0.600 | 0.000 | 0.086 | 0.430 |
| agrawal_gradual | S5_adwin_2st | 8 | 147.000 | -3.775 | -5.000 | -2.600 | 0.008 | 0.055 |
| agrawal_gradual | S5_adwin_reset | 8 | 147.000 | 0.000 | -0.200 | 0.200 | 1.000 | 1.000 |
| sea_abrupt | S5_adwin_2st | 8 | 1075.000 | -0.375 | -0.800 | 0.000 | 0.031 | 0.188 |
| sea_abrupt | S5_adwin_reset | 8 | 1075.000 | -0.100 | -0.400 | 0.000 | 0.500 | 1.000 |
| twod_abrupt | S5_adwin_2st | 1 | 2435.000 | -1.538 | -1.538 | -1.538 | 1.000 | 1.000 |
| twod_abrupt | S5_adwin_reset | 1 | 2435.000 | -4.615 | -4.615 | -4.615 | 1.000 | 1.000 |

Accuracy difference (points) vs. S5_base over [first post-drift alarm, +500), runs where ADWIN detected the drift; before the alarm both variants make identical predictions (asserted). Wilcoxon needs >= 5 pairs (else p = 1); Holm over these 8 tests.
