| stream | variant | drop_ge_0.05 | recovered | median_recovery | median_recovery_to_final |
|---|---|---|---|---|---|
| agrawal_abrupt | S5_base_0.99 | 10 | 9 | 421.500 | 274.000 |
| agrawal_abrupt | S5_fixed_0.95 | 10 | 6 | 2393.500 | 1611.000 |
| agrawal_abrupt | S5_fixed_0.90 | 10 | 6 | 2024.500 | 1450.500 |
| agrawal_abrupt | S5_oracle_2st | 10 | 8 | 946.000 | 335.500 |
| agrawal_abrupt | S5_oracle_reset | 10 | 6 | 2384.000 | 1173.000 |
| agrawal_abrupt | S5_adwin_2st | 10 | 8 | 848.500 | 325.500 |
| agrawal_abrupt | S5_adwin_reset | 10 | 9 | 421.500 | 273.500 |
| agrawal_gradual | S5_base_0.99 | 9 | 9 | 326.000 | 357.000 |
| agrawal_gradual | S5_fixed_0.95 | 9 | 8 | 303.000 | 353.000 |
| agrawal_gradual | S5_fixed_0.90 | 9 | 8 | 296.000 | 340.000 |
| agrawal_gradual | S5_oracle_2st | 10 | 10 | 341.500 | 430.000 |
| agrawal_gradual | S5_oracle_reset | 10 | 10 | 289.500 | 355.500 |
| agrawal_gradual | S5_adwin_2st | 9 | 9 | 318.000 | 392.000 |
| agrawal_gradual | S5_adwin_reset | 10 | 10 | 311.000 | 373.500 |
| sea_abrupt | S5_base_0.99 | 2 | 1 | 2086.500 | 2131.500 |
| sea_abrupt | S5_fixed_0.95 | 2 | 1 | 1905.000 | 1914.500 |
| sea_abrupt | S5_fixed_0.90 | 3 | 3 | 1711.000 | 1804.000 |
| sea_abrupt | S5_oracle_2st | 3 | 2 | 1673.000 | 1763.000 |
| sea_abrupt | S5_oracle_reset | 2 | 1 | 2086.500 | 2131.500 |
| sea_abrupt | S5_adwin_2st | 2 | 1 | 2086.500 | 2131.500 |
| sea_abrupt | S5_adwin_reset | 2 | 1 | 2086.500 | 2131.500 |
| twod_abrupt | S5_base_0.99 | 5 | 4 | 1466.000 | 2024.000 |
| twod_abrupt | S5_fixed_0.95 | 3 | 3 | 507.000 | 540.000 |
| twod_abrupt | S5_fixed_0.90 | 5 | 5 | 924.000 | 1025.000 |
| twod_abrupt | S5_oracle_2st | 5 | 4 | 540.000 | 564.000 |
| twod_abrupt | S5_oracle_reset | 5 | 4 | 1466.000 | 2024.000 |
| twod_abrupt | S5_adwin_2st | 5 | 4 | 1466.000 | 2024.000 |
| twod_abrupt | S5_adwin_reset | 5 | 4 | 1466.000 | 2024.000 |

Recovery time (samples after the drift until windowed accuracy stays >= 95% of the pre-drift level for 30 samples, searched after the post-drift minimum; censored at the stream end = 2,500). Defined only when the drop >= 0.05. recovery_to_final uses the run's own final level instead.
