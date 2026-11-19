| variant | acc | acc_sd | false alarms / run | runs with ≥1 alarm | class-prob change / 100 | Δacc | Δacc after nominal point | ms_per_sample | ms_detector_per_sample | ms_total_per_sample |
|---|---|---|---|---|---|---|---|---|---|---|
| S5_base_0.99 | 0.677 | 0.005 | 0.000 | 0 | 0.034 | — | — | 0.538 | 0.000 | 0.538 |
| S5_fixed_0.95 | 0.673 | 0.007 | 0.000 | 0 | 0.093 | -0.4* | -0.4* | 0.539 | 0.000 | 0.539 |
| S5_fixed_0.90 | 0.656 | 0.008 | 0.000 | 0 | 0.130 | -2.1* | -1.8* | 0.608 | 0.000 | 0.608 |
| S5_oracle_2st | 0.675 | 0.005 | 1.000 | 10 | 0.034 | -0.2* | -1.7* | 0.689 | 0.001 | 0.690 |
| S5_oracle_reset | 0.677 | 0.006 | 1.000 | 10 | 0.034 | -0.0* | -0.2* | 0.773 | 0.001 | 0.774 |
| S5_adwin_2st | 0.677 | 0.005 | 0.000 | 0 | 0.034 | +0.0 | +0.0 | 0.722 | 0.004 | 0.725 |
| S5_adwin_reset | 0.677 | 0.005 | 0.000 | 0 | 0.034 | +0.0 | +0.0 | 0.559 | 0.002 | 0.562 |
| SU_base_0.99 | 0.677 | 0.005 | 0.000 | 0 | 0.034 | — | — | 3.893 | 0.000 | 3.893 |
| SU_fixed_0.90 | 0.654 | 0.008 | 0.000 | 0 | 0.131 | -2.3* | -2.2* | 3.952 | 0.000 | 3.952 |
| SU_oracle_2st | 0.675 | 0.005 | 1.000 | 10 | 0.034 | -0.2* | -2.0* | 8.150 | 0.001 | 8.151 |
| SU_oracle_reset | 0.677 | 0.006 | 1.000 | 10 | 0.034 | -0.0* | -0.2* | 4.322 | 0.001 | 4.323 |
| PA_uncapped | 0.613 | 0.008 | 0.000 | 0 | — | — | — | 5.614 | 0.000 | 5.614 |

Stationary control: paper's ConceptDrift_Agrawal (function 0 before and after; 10 seeds). Every alarm is false; the oracle variants are forced to act at the nominal point 2,500, so 'Δacc after nominal point' is the cost of an unnecessary forgetting action. Δ in accuracy points vs. the same-family baseline, * = Holm p < 0.05 (control family). Runtime: mean over all five streams, ms per sample; detector = ADWIN update + policy action.
