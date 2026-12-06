# T13 — final findings and open gaps (updated 6 Dec 2026, final)

This file is the source for the paper and the slides. Each finding is written as **claim → number → where it comes from**.
Every number below is produced by a script (`bash make_all.sh` from `t13/` rebuilds all tables and figures from the
saved runs, byte-identical to the committed files). Definitions: `PROTOCOL.md` §1–8 (frozen M6) and its deviations log
(18 Nov, 4 Dec, 6 Dec). Claims are conditional on the tested configuration (published ENF-UnimSafe/PA settings,
River Agrawal/SEA, our 2-D stream, one drift per stream); they do not say adaptive forgetting is useless in general.

Notation: "points" = accuracy percentage points; `*` = Holm p < 0.05; [a, b] = bootstrap 95% CI of the median paired
difference over seeds. S5 = 5-rule Safe, SU = uncapped Safe, PA = uncapped ENF-UnimPA.

## Answer to the research question
**No drift-triggered policy shortened ENF-UnimSafe's recovery in our runs.** With ADWIN as the trigger, neither the
reset nor the two-state policy beat the published fixed λ = 0.99. Only an **oracle** reset (applied exactly at the
drift) helped, and only on Agrawal abrupt. There it gained +3.5 points over the 500 samples after the drift and
recovered 34–49 samples sooner, with no stable-period cost. **What limits recovery:**
(1) at the published 5-rule budget, Safe behaves as an exponentially weighted majority-class predictor, so forgetting
can only move it toward the new majority rate;
(2) ADWIN's alarm comes about 130 samples after the drift, by which time the oracle reset's advantage is no longer
reachable from the alarm;
(3) on a stream where the antecedents are informative (2-D), the limit is Safe's consequent/vote, not the forgetting
factor, since PA with the same antecedents recovers.

## 1. Main result: the oracle reset gain on Agrawal abrupt is real and robust
| Claim | Number | Source |
|---|---|---|
| Oracle reset raises post-drift accuracy (n = 5,000, 10 seeds) | mean +3.6* [+2.9, +4.7] over [drift, +500); median +3.5* | Table 1; Table 4b |
| The gain shrinks but remains over 1,000 samples | +1.8* [+1.5, +2.4] | Table 4b |
| No stable-period cost | Δ stable accuracy +0.00 | Table 1; Table 6b |
| It holds at the paper's stream length (n = 20,000, drift at 10,000) | +3.5* [+2.8, +5.2]; +1.8* over 1,000; overall acc +0.1* | Table 6b, Fig. 5 |
| It holds with 30 new seeds (10–39, confirmatory) | +4.2 [+3.5, +4.7], Holm p = 3.4e-6 | Table 6c |
| Faster recovery, measured as time to the finish line | Δ rec_drift −47 samples at n = 5,000 (n.s. after Holm over 24 tests, p_holm = 0.19); −49* at n = 20,000; −34* [−49, −24] with 30 seeds | Table 4a; 6b; 6c |
| Same gain without the rule cap | uncapped: +3.5* (Table 1), Δ rec_drift −47 | Table 1; Table 4a |
| The gain is reaching the new majority, not learning the new concept | post-500 accuracy 0.620 vs. new-concept majority rate 0.626; baseline 0.582 | Table 6a |

## 2. Faster fixed forgetting buys early gains with a lasting stability cost
| Claim | Number | Source |
|---|---|---|
| λ = 0.95 helps right after the drift on Agrawal abrupt | +2.0* (mean, Table 1); +2.2* (median, 4b); +1.8* at n = 20,000 | Table 1; 4b; 6b |
| …but the gain is gone after 1,000 samples | −0.1 [−0.4, +0.8]; n = 20,000: −0.1 | Table 4b; 6b |
| …and it costs stable-period and overall accuracy | stable −0.4* (n = 5,000), −0.39* (n = 20,000); overall −1.0* at n = 20,000 | Table 1; 6b |
| λ = 0.90 is worse | over [drift, +1,000): −2.2* (Agrawal abrupt), −2.9* (gradual); stable −2.3* | Table 4b; Table 1 |
| Faster forgetting makes rule class probabilities 2.5–4× less stable | cp change 0.033 → 0.087 (λ = 0.95) / 0.124 (λ = 0.90) per 100 samples, stable period (all significant) | `summary_mean.csv`, `wilcoxon_holm.csv` (cp_change_stable) |

## 3. ADWIN-triggered policies do not help
| Claim | Number | Source |
|---|---|---|
| ADWIN is reliable on Agrawal | 0 alarms before the drift on every stream; detects Agrawal abrupt 10/10 (median delay 131; 135 at n = 20,000), gradual 8/10 (147) | `runs_all.csv` (alarms_pre_drift, detection_delay); Table 6a |
| …and slow or blind elsewhere | SEA 8/10 (delay 1,075), 2-D 1/10 | `runs_all.csv` |
| ADWIN reset: no effect | [drift, +500) +0.0; [alarm, +500) −0.2 (n.s.); n = 20,000: −0.4 (n.s.) | Table 4b; 6b |
| ADWIN two-state hurts after its alarm | [alarm, +500) −3.0* (Agrawal abrupt), −3.8* (gradual); −3.6* at n = 20,000 | Table 4b; 6b |
| Oracle two-state never helps | Agrawal gradual −2.0* (Table 1), −1.4* (4b median) | Table 1; 4b |
| Measured from the alarm, the policies recover no faster than the baseline measured from the same alarm | Δ rec_detect +0 on Agrawal abrupt and gradual | Table 4a |
| On SEA, recovery is finished before ADWIN fires | 8 of 8 detected seeds recovered before the alarm | Table 4a |
| On Agrawal abrupt, part of recovery precedes the alarm | 3/10 seeds recovered before it; in the other 7 the part before the alarm is ≈ 99 samples (two-state) / 63 (reset) | Table 4a |

## 4. Unnecessary actions have a cost (stationary control)
The paper's ConceptDrift_Agrawal has no real concept change (supplementary S4), so it is used as a control.
| Claim | Number | Source |
|---|---|---|
| ADWIN never fires there, so it costs nothing | 0 false alarms, 10/10 seeds; Δ = 0.0 | Table 3; Table 4b |
| A forced action at a nominal point costs accuracy | over the next 500 samples: oracle two-state −1.8*, oracle reset −0.2*, fixed λ = 0.90 −1.9* | Table 4b |

## 5. Why forgetting has so little room: the mechanism
| Claim | Number | Source |
|---|---|---|
| 5-rule Safe = exponentially weighted (EW) majority-class predictor | agreement with EW-majority 100% on Agrawal and SEA (92% on 2-D); same accuracy to 3 decimals | Table 2; Table 5a (act 0.3) |
| The rules do not specialise | activation entropy ≥ 0.987; rule purity ≈ majority rate; κ = 0.00 in the 500 pre-drift samples on Agrawal and SEA (and over the whole SEA stream); learnability gate passes 0/10 | Table 2; Table 5a |
| The cap removes every new rule | rule turnover in the stable period = 0 | Table 2 |
| Recovery time is limited by resolution on most streams | most Safe rec_drift values sit at the 199-sample floor on SEA and 2-D (6–10 of 10 seeds per variant) | Table 4a, Fig. 3 |
| On 2-D, Safe learns but cannot follow the drift | uncapped Safe 0.723 (pre-500) → 0.621 (post-500) → 0.617 (last-500) at n = 20,000; forgetting does not change this (oracle reset −1.3*) | Table 6a, 6b, Fig. 5 |
| PA with the same antecedents recovers | PA 0.871 → 0.673 → 0.851; PA vs. uncapped Safe overall +14.7* [+14.1, +16.6] | Table 6a, 6b |

## 6. E2: `act_min_update` is a cliff, not a dial
Safe updates a rule's class counts only if activation clears a threshold. We swept it from the published 0.3 to 0.9
to test whether more selective updates let rules specialise.
| Claim | Number | Source |
|---|---|---|
| 0.3 and 0.5 are identical | update rate 1.000, 5.00 rules updated per sample, same accuracy | Table 5a |
| From 0.7 (0.8 on 2-D), updates almost stop | update rate 0.024–0.095 (Agrawal, SEA), 0.063–0.094 (2-D) | Table 5a, Fig. 4 |
| Activations stay uniform at every value, so the gate is all-or-nothing | activation entropy 0.987–0.999, unchanged | Table 5a |
| The purity rise is an artefact | purity − majority +0.29 to +0.46 only where rules stop updating (they keep their one-hot initial counts) | Table 5a |
| The large reset effects at high act are a tie-break artefact | after a reset with no updates, all counts are zero, the vote ties and `np.argmax` returns class 0: +22.4 on Agrawal (class 0 is the new majority), −50.8* on SEA (class 0 is the minority) | Table 5b note; supplementary S6 |
| Reading (HANDOFF §9): `act_min_update` does not drive the mechanism | → future work: activation locality / rule width | Table 5 |

## 7. Other results (M8, unchanged)
- **Elec2 (descriptive, real data):** faster fixed forgetting helps on continuously changing data (Safe 0.590 → 0.699
  at λ = 0.90); ADWIN two-state 0.624 (9 alarms); reset 0.593; PA 0.798; all below the no-change predictor (0.837).
  `results/elec2/`.
- **Runtime:** Safe 5 rules ≈ 0.46 ms/sample, uncapped ≈ 3.3, PA ≈ 4.3; ADWIN adds ≈ 0.002 ms/sample (< 0.5%). Table 3.
- **Reproduction of published accuracies:** `results/reproduction.md`; warm-up-only scaling changes accuracy by ≤ 0.002.

## 7b. Robustness checks (supplementary, `results/review/`, `review_analyses.py`)
| Claim | Number | Source |
|---|---|---|
| ADWIN two-state loss holds when aligned on the alarm (mean, Holm over 8 tests) | Agrawal abrupt −2.5 points, p_holm = 0.031; ADWIN reset −1.1 (n.s.) | `review/A_adwin_aligned.md` |
| Agrawal gradual results hold with windows outside the transition | ADWIN two-state −2.4* post; no stable-period effect | `review/B_gradual_windows.md` |
| Stable-period costs survive a less conservative Holm (8 instead of 24 tests) | e.g. λ = 0.95 Agrawal abrupt −0.43, p_holm 0.047 → 0.016 | `review/D_holm_sensitivity.md` |
| The oracle reset gain also holds as a mean with its own CI | +3.62 [+2.76, +4.50] (5 rules), +3.48 [+2.68, +4.36] (uncapped) | `review/G_mean_ci.md` |

## 7c. Surprising observations (worth a sentence each in the paper)
1. **A detector-triggered reset gives nothing, even though the oracle reset helps.** With an alarm about 130 samples
   late, ADWIN reset is +0.0 (Table 4b, 6b). The benefit of forgetting is concentrated right at the drift.
2. **Faster fixed forgetting "recovers" but to a lower level.** Under the frozen M8 recovery measure (95% of the
   pre-drift level), λ = 0.95 seemed far *slower* than the baseline (median 2,393.5 vs. 421.5 samples; only 6/10 vs. 9/10 seeds recovered at all,
   `review/C_recovery.md`),
   because its level is lower. This paradox motivated the final finish-line definition (PROTOCOL 4 Dec), under
   which λ = 0.95 is 33 samples faster (Table 4a).
3. **On SEA, recovery is over before ADWIN even fires** (8/8 detected seeds, Table 4a), so detection-triggered
   policies cannot act in time on that stream.
4. **The model's gain after the drift is a prior shift, not learning:** oracle reset reaches 0.620 vs. the new
   majority rate 0.626 (Table 6a); the 5-rule model agrees 100% with an EW-majority predictor (Table 2).
5. **`act_min_update` 0.3 and 0.5 give identical runs,** and from 0.7 learning nearly stops (Table 5a): with uniform
   activations (entropy ≈ 0.99) the threshold is either always met or almost never met.
6. **Tie-break artefact:** with all-zero counts the model always predicts class 0 (supplementary S6). This alone
   produces +22.4 points on Agrawal and −50.8 on SEA at high act (Table 5b). Without checking the update rate
   it would look like a large forgetting effect.
7. **The paper's drift stream (ConceptDrift_Agrawal) has no concept change** (supplementary S4), so we used it as a
   stationary control; there, any forced action costs accuracy (Table 4b).
8. **Uncapped Safe on 2-D never climbs back, even with 10,000 post-drift samples** (post-500 0.621, last-500 0.617
   at n = 20,000, Table 6a), while PA with the same antecedents climbs back to 0.851.

## 8. Things to explain in the paper (supplementary material, `supplementary/README.md`)
S1 drift-related constructor arguments are ignored (so they are left out); S2 PA with `max_rules` misaligns weight rows
(so PA runs uncapped); S3 the published pipeline scales on the whole stream (so we fit on the warm-up only);
S4 ConceptDrift_Agrawal has no concept change (so it is the stationary control); S5 paper says damped RLS, code keeps
forgotten class counts (the code is the reference); S6 the all-zero tie-break returns class 0 (explains E2 at high act).

## 9. Limitations to state
- One drift per stream; four synthetic streams plus Elec2 (descriptive). The 2-D stream is our own generator.
- 10 seeds (30 for the confirmatory check); Holm within families makes recovery-time differences hard to detect
  at n = 5,000 (Agrawal abrupt oracle reset: p = 0.008 raw, 0.19 after Holm over 24 tests).
- The recovery measure has a 199-sample floor (first window made only of post-drift samples), so fast recoveries tie.
- Only ADWIN (δ = 0.002) as the detector; the oracle is an upper bound, not a deployable policy.
- Environment: scipy 1.17.1 on macOS (pinned 1.18.1 not available for Python 3.11); p-values reproduce exactly.

## 10. Open gaps
1. ~~Published config, checks (i)/(ii), River, stability metric, tests, effect sizes, Elec2 provenance~~ — done (M8).
2. ~~Recovery measure with a proper finish line (E1)~~ — done (Table 4, Fig. 3).
3. ~~E2 `act_min_update` sweep~~ — done (Table 5, Fig. 4).
4. ~~E3 validation at n = 20,000 and 30-seed check~~ — done (Table 6, Fig. 5).
5. ~~Supplementary evidence for code observations~~ — done (`supplementary/`, S1–S6).
6. References: verify every one; consider adding Lu et al. 2019 (catalogue T13 starter pack). AI-use statement required.
7. Write the final paper (IEEE template) and slides from this file; run `Paper_Checklist.md` before submitting.
8. Optional: repository layout as in the course guide (src/baseline, src/proposed, experiments/configs).
