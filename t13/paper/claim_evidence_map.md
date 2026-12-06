# Claim → evidence map for the IEEE paper (group FP-T13, step 1, 6 Dec 2026)

This is the plan for the paper's claims. Every claim the paper makes is listed with the number that supports it,
the results file that number comes from, and the paper section and element (table/figure) that will carry it.
Nothing goes in the paper that is not in this map. When the map and a results file disagree, the results file wins.

**Conventions used in the paper (decided here, applied in every section)**
- "points" = accuracy percentage points. `*` = Holm-adjusted p < 0.05. `[a, b]` = percentile-bootstrap 95% CI of the
  median paired difference over seeds (10,000 resamples, fixed RNG seed).
- **Effect sizes are medians everywhere** (the protocol's primary statistic for the 4 Dec measures). So the main
  result is **+3.5** points (median), not +3.6 (the mean shown in the old Table 1). The mean with its own CI
  (+3.62 [+2.76, +4.50]) appears once, as a robustness check.
- S5 = Safe with 5 rules (published), SU = uncapped Safe (diagnostic), PA = uncapped ENF-UnimPA (reference).
- **No result value is typed by hand.** Tables are written by `make_tables.py` to `paper/tables/*.tex`. Numbers
  quoted in the running text come from a generated macro file `paper/tables/numbers.tex` (e.g. `\ResetGainMed`).
  Figures are written by their scripts to `paper/figures/*.pdf`. `make_all.sh` rebuilds all of it.
- Protocol facts (n = 5,000, drift at 2,500, warm-up 200, λ values, seeds) are settings, not results; they may be
  written in the text. The hyperparameter table is still generated from `t13/core.py` so it cannot drift from the code.

---

## 0. The answer to the research question (Abstract, Introduction P4/P5, Conclusions)

| ID | Claim | Evidence (number) | Source file | Paper element |
|---|---|---|---|---|
| C0a | With ADWIN as the trigger, neither the reset nor the two-state policy improved post-drift accuracy or recovery time over the published fixed λ = 0.99 on any drift stream. | ADWIN reset [drift, +500): +0.0 on all four streams; ADWIN two-state: ≤ +0.0, and −3.0* / −3.8* over [alarm, +500) on Agrawal abrupt / gradual; Δ rec_detect +0 vs. the baseline from the same alarm | `recovery/recovery_tests.csv` | Tab. Main, Tab. Recovery |
| C0b | Only an **oracle** reset (applied exactly at the known drift point) helped, and only on Agrawal abrupt, with no stable-period cost. | +3.5* [+2.9, +4.7] over [drift, +500); Δ stable acc +0.0 | `recovery/recovery_tests.csv`, `wilcoxon_holm.csv` | Tab. Main, Fig. 1a |
| C0c | What limits recovery (three findings, details in §4 below): the 5-rule model predicts the recent class prior; the ADWIN alarm comes after the window in which the reset gains; on 2-D the Safe consequent/vote, not λ, is the bottleneck. | see M-claims and D-claims | — | Discussion |

The answer is conditional on the tested configuration (published settings, one drift per stream, River Agrawal/SEA,
our 2-D stream). The paper never says adaptive forgetting is useless in general.

---

## 1. Baseline and setup facts (Baseline & Proposed Approach, Experimental Setup)

These are method facts. Their evidence is code, the supplementary scripts and the reproduction run, not experiments.

| ID | Claim | Evidence | Source | Paper element |
|---|---|---|---|---|
| B1 | The baseline files are used unchanged; policies act only through `model.forget_counts` and each rule's `class_counts`. | SHA-256 check at every run; `tests/test_baseline.py` | `baseline/manifest.json`, tests | §III-C text |
| B2 | We use the repository's published Safe configuration (max_rules 5, e 0.5, act_min_update 0.3, dist_safe_factor 3.0, forget_counts 0.99, tau_merge 0.62, min_rules/min_support for merge 5/10, separability buffer 200, alpha_add 0.3 = default) and PA with C = 0.25. | `SAFE_CONFIG`, `PA_CONFIG` | `t13/core.py` | Tab. Hyperparameters (generated) |
| B3 | Six drift-related arguments passed by the published scripts are never read by the constructors (`**kwargs`), so no drift-related setting is active in the published configuration. | identical prediction hashes with/without them | `supplementary/S1_ignored_kwargs.py` | §III-A text, Appendix S1 |
| B4 | The repository's Safe consequent is a per-rule class-count histogram decayed by λ = `forget_counts` at each gated update; the paper describes damped RLS. We use the code (confirmed by the instructor). | line references | `supplementary/S5_paper_vs_code.md` | §III-A (equations), Appendix S5 |
| B5 | **Warm-up-only scaling:** min–max fitted on the first 200 samples, clipped to [0, 1]; the published pipeline scales on the whole stream (future information). Effect on the published accuracies ≤ 0.002. | reproduction: e.g. Elec2 Safe 0.591 → 0.589 (step 1) → 0.590 (step 2) | `results/reproduction.csv`; `supplementary/S3_whole_stream_scaling.py` | §IV-B text + Tab. Reproduction (generated, small) |
| B6 | **PA runs uncapped:** with `max_rules`, PA deletes a rule by `np.argmin` but trims weight rows only at the end, so later rules read their predecessor's row. | 2,651 deletions in 3,000 Agrawal samples, 7 of an older rule | `supplementary/S2_pa_budget_rows.py` | §IV-C text, Appendix S2 |
| B7 | The paper's ConceptDrift_Agrawal has no concept change (function 0 in both halves), so it is our stationary control. | 100% of 20,000 labels follow function 0; class-1 rate 0.678 vs. 0.671 | `supplementary/S4_cda_no_concept_change.py` | §IV-A, Appendix S4 |
| B8 | Our pipeline reproduces the six published Safe/PA accuracies to three decimals. | 0.672/0.607, 0.673/0.610, 0.591/0.797 | `results/reproduction.csv` | Tab. Reproduction |
| B9 | Under the published configuration the 5-rule model keeps the same 5 rules through every stable period. | rule turnover (stable) = 0.0 on all five streams | `summary_mean.csv` (`rule_turnover_stable`) | Tab. Mechanism |
| B10 | **Recovery definitions (4 Dec):** finish line = same-family baseline's last-500 accuracy − 0.05, held 30 samples; post-reference window of 200 (floor 199); `rec_drift` from the drift, `rec_detect` from the first post-drift alarm (baseline measured from the same alarm); detection share; threshold-free deficit over 500/1,000 samples. | definitions | `PROTOCOL.md` 4 and 6 Dec | §IV-D (equations) |
| B11 | Why the frozen M8 recovery measure was replaced: it compares with the pre-drift level, which a lower-level policy never reaches, so faster forgetting looked slower. | λ = 0.95: median 2,393.5 vs. 421.5 samples, recovered 6/10 vs. 9/10 seeds | `review/C_recovery.csv` | §IV-D text (one sentence + number macro) |

---

## 2. Results claims (Results section: what happened)

### 2.1 Main question: drift-triggered vs. fixed forgetting (n = 5,000, 10 seeds)
| ID | Claim | Number | Source | Element |
|---|---|---|---|---|
| R1 | Oracle reset on Agrawal abrupt raises early post-drift accuracy, with a smaller gain over 1,000 samples and no stable-period cost. | +3.5* [+2.9, +4.7] over [drift, +500); +1.8* [+1.5, +2.4] over [drift, +1,000); stable +0.0 | `recovery/recovery_tests.csv`; `wilcoxon_holm.csv` | Tab. Main; Fig. 1a |
| R2 | Same gain without the rule cap. | uncapped +3.3* [+2.6, +4.6] | `recovery/recovery_tests.csv` | Tab. Main |
| R3 | Oracle reset recovers sooner, but at n = 5,000 this does not survive Holm over 24 tests. | Δ rec_drift −47 [−57, −14], p = 0.008, p_Holm = 0.19 | `recovery/recovery_tests.csv` | Tab. Recovery |
| R4 | The reset does not help on the other streams. | [drift, +500): gradual −0.1, SEA −0.2, 2-D −0.2 (all n.s.) | `recovery/recovery_tests.csv` | Tab. Main |
| R5 | Fixed λ = 0.95 helps right after the drift on Agrawal abrupt, but the gain is gone after 1,000 samples and it costs stable-period accuracy. | +2.2* [+0.8, +2.9] / −0.1 [−0.4, +0.8]; stable −0.5* (Agrawal abrupt; on the other three streams −0.3 to −2.1, n.s. after Holm, p_Holm = 0.074) | `recovery/recovery_tests.csv`; `wilcoxon_holm.csv` | Tab. Main |
| R6 | Fixed λ = 0.90 is worse: losses after the drift and in stable periods on every stream. | [drift, +1,000): −2.2* (Agrawal abrupt), −2.9* (gradual); stable −1.6* to −2.7* (all four streams) | same | Tab. Main |
| R7 | Faster fixed forgetting makes rule class probabilities less stable on every stream. | class-prob. change per 100 samples 0.033 → 0.086 (λ = 0.95) / 0.121 (λ = 0.90) on Agrawal abrupt; significant for both λ on all streams and both families | `summary_mean.csv`, `wilcoxon_holm.csv` (`cp_change_stable`) | Tab. Mechanism or text macros |
| R8 | Oracle two-state never helps; it hurts on Agrawal gradual. | −1.4* [−3.8, −0.6] (median) | `recovery/recovery_tests.csv` | Tab. Main |

### 2.2 Detection and recovery from the alarm
| ID | Claim | Number | Source | Element |
|---|---|---|---|---|
| R9 | ADWIN raised no alarm before any drift, and none on the stationary control. | alarms before drift = 0 on all streams; control 0 false alarms in 10/10 seeds | `runs_all.csv` (`alarms_pre_drift`, `n_alarms`) | Tab. Detection (new, generated) |
| R10 | Detection rate and delay differ strongly by stream. | Agrawal abrupt 10/10 (median delay 131), gradual 8/10 (147), SEA 8/10 (1,075), 2-D 1/10 | `runs_all.csv` (`detection_delay`) | Tab. Detection |
| R11 | Measured from the same alarm, ADWIN policies recover no faster than the baseline. | Δ rec_detect +0 (Agrawal abrupt and gradual) | `recovery/recovery_tests.csv` | Tab. Recovery |
| R12 | On SEA, every detected run had already recovered before the alarm; on Agrawal abrupt, 3/10 had. | SEA 8/8; Agrawal abrupt 3/10, detection share median 99 (two-state) / 63 (reset) samples | `recovery/recovery_runs.csv` | Tab. Recovery |
| R13 | ADWIN two-state loses accuracy after its alarm; ADWIN reset does nothing. | [alarm, +500): −3.0* / −3.8* (two-state), −0.2 / +0.0 (reset) | `recovery/recovery_tests.csv` | Tab. Main |
| R14 | Most recovery times on SEA and 2-D sit at the 199-sample floor. | 6–10 of 10 seeds at the floor per variant | `recovery/recovery_runs.csv` | Fig. 3; Tab. Recovery |

### 2.3 Stationary control (cost of an unnecessary action)
| ID | Claim | Number | Source | Element |
|---|---|---|---|---|
| R15 | A forced action at a nominal point on a stationary stream costs accuracy; ADWIN costs nothing because it never fires. | next 500 samples: oracle two-state −1.8*, oracle reset −0.2*, fixed λ = 0.90 −1.9*; ADWIN +0.0 | `recovery/recovery_tests.csv` (group control) | Tab. Control/Runtime |

### 2.4 Mechanism (500 pre-drift samples, 5-rule Safe, published configuration)
| ID | Claim | Number | Source | Element |
|---|---|---|---|---|
| R16 | 5-rule Safe's predictions coincide with an exponentially weighted (λ = 0.99) majority-class predictor on Agrawal and SEA. | agreement 1.000 (Agrawal abrupt, gradual, SEA); 0.861 on 2-D | `review/E_predrift_diagnostics.csv` (= Table 5a, act 0.3) | Tab. Mechanism; Fig. 2 |
| R17 | Its accuracy equals the majority rate and κ = 0 on those streams; it never passes the learnability gate. | acc = majority (0.682, 0.637, 0.675); κ 0.000; gate 0/10 | same | Tab. Mechanism |
| R18 | All rules fire almost equally, and rule purity is close to the majority rate. | normalised activation entropy 0.987–0.999; purity 0.684 vs. majority 0.682 (Agrawal abrupt) | same | Tab. Mechanism |
| R19 | On 2-D the uncapped Safe passes the gate (it learns something), the 5-rule Safe rarely does. | gate S5/SU/PA = 2/8/10; whole-stream agreement S5 0.917, SU 0.851 | `review/E_predrift_diagnostics.csv`; `table2_mechanism.csv` | Tab. Mechanism |

### 2.5 E3 validation (n = 20,000, drift at 10,000; 30-seed check)
| ID | Claim | Number | Source | Element |
|---|---|---|---|---|
| R20 | The oracle-reset gain on Agrawal abrupt holds at the paper's stream length, and the recovery-time gain is significant there. | +3.5* [+2.8, +5.2]; +1.8* over 1,000; stable +0.00; Δ rec_drift −49* [−67, −26] | `e3_n20000/e3_tests.csv` | Tab. E3; Fig. 5a–b |
| R21 | It holds with 30 new seeds (10–39), confirmatory family of 2 tests. | deficit +4.2 [+3.5, +4.7], Δ rec_drift −34 [−49, −24], both p_Holm = 3.4e-6 | `e3_seeds30/seeds30_tests.csv` | Tab. E3 |
| R22 | ADWIN results also hold at n = 20,000. | detected 10/10, delay 135; ADWIN reset −0.4 [alarm, +500) (n.s.); two-state −3.6* | `e3_n20000/e3_tests.csv`, `e3_runs.csv` | Tab. E3 |
| R23 | λ = 0.95 at n = 20,000: early gain, stable and overall cost. | +1.8* early; stable −0.39*; overall −1.0*; Δ rec_drift −33* | `e3_n20000/e3_tests.csv` | Tab. E3 |
| R24 | Under the oracle reset the model reaches the new majority-class rate, not more. | post-500 0.620 vs. post-drift majority 0.626; baseline 0.582 | `e3_n20000/e3_runs.csv` | Tab. E3 (levels) |
| R25 | On 2-D, uncapped Safe drops after the drift and does not climb back in 10,000 samples; the oracle reset makes it slightly worse. PA with the same antecedents climbs back. | SU 0.723 → 0.621 → 0.617 (pre/post/last 500); reset −1.3*; PA 0.871 → 0.673 → 0.851; PA − SU overall +14.7* [+14.1, +16.6] | `e3_n20000/e3_runs.csv`, `e3_tests.csv` | Tab. E3; Fig. 5c; Fig. 1b |

### 2.6 E2: `act_min_update` sweep (separate analysis; published 0.3 = baseline)
| ID | Claim | Number | Source | Element |
|---|---|---|---|---|
| R26 | 0.3 and 0.5 give identical runs on Agrawal and SEA (every rule updated at every sample); on 2-D 0.5 differs slightly. | update rate 1.000, 5.00 rules/sample; 2-D 0.999 vs. 0.979* | `e2_actmin/e2_runs.csv`, `e2_tests_b.csv` | Tab. E2; Fig. 4a |
| R27 | From 0.7 (0.8 on 2-D) updates almost stop. | update rate 0.024–0.096 (Agrawal, SEA), 0.063–0.094 (2-D) | same | Tab. E2; Fig. 4a |
| R28 | Activation entropy does not change with act. | 0.987–0.999 at every value | same | Tab. E2 |
| R29 | Purity rises above the majority rate only where updates stop. | purity − majority +0.29 to +0.46 at those values; ≈ +0.00–0.03 at 0.3 | same | Tab. E2; Fig. 4b |
| R30 | At those values the oracle reset shows very large effects of opposite sign. | +22.4 (Agrawal abrupt, n.s.), −50.8* (SEA) | `e2_actmin/e2_tests_a.csv` | Tab. E2 + note; Fig. 4d |
| R31 | After a reset with no further updates, the vote ties and the model predicts class 0. | tied vote in 100% of 500 post-reset samples (seed-0 replay); `np.argmax` returns 0 | Table 5 note (`e2_analysis.py`); `supplementary/S6_tie_break_class0.py` | Tab. E2 note; Appendix S6 |

### 2.7 Other results (one line each)
| ID | Claim | Number | Source | Element |
|---|---|---|---|---|
| R32 | Elec2 (one run, descriptive): faster fixed forgetting raises Safe's accuracy; all models stay below the no-change predictor. | Safe 0.590 → 0.699 (λ = 0.90); ADWIN two-state 0.624 (9 alarms); ADWIN reset 0.593; PA 0.798; no-change 0.837 | `elec2/elec2_descriptive.csv` | Tab. Elec2 (small) or text macros |
| R33 | Runtime: ADWIN adds a negligible cost. | ms/sample (mean over 5 streams): S5 0.538, SU 3.893, PA 5.614; detector ≤ 0.004 | `table3_control_runtime.csv` | Tab. Control/Runtime |
| R34 | Robustness: two-state loss holds aligned on the alarm (mean, Holm over 8); gradual results hold outside the transition; stable-period costs survive a less conservative Holm. | −2.5, p_Holm 0.031; −2.4* post; e.g. p_Holm 0.047 → 0.016 | `review/A_*.csv`, `B_*.csv`, `D_*.csv` | one sentence each (Results) or Appendix |

---

## 3. Discussion claims (why it happened) — interpretations, each with what it rests on and what it does not show

| ID | Interpretation | Rests on | What the evidence does **not** show (wording limit) |
|---|---|---|---|
| D1 | Under the published 5-rule configuration, Safe acts as an EW majority-class predictor: because all rules fire almost equally, the activation-weighted vote is close to the average of the rules' class distributions, i.e. the recent class prior. Changing λ can then only change how fast that prior is re-estimated. | R16–R18, B4, B9 | It is an empirical equivalence of predictions under these settings and streams, not a proof for every configuration. Say "behaves as", "in our runs". |
| D2 | The oracle reset helps on Agrawal abrupt because the class prior shifts there (the majority class changes), so clearing the counts moves the vote to the new majority faster. It does not help on SEA because the majority class does not change, nor on 2-D where the prior moves little. | R1, R4, R24; pre/post class-1 rates (to be generated, see issue 2) | Prior shift is the most consistent explanation, not an isolated cause; no experiment manipulated the prior alone. |
| D3 | The ADWIN alarm comes after most of the reset's advantage is used up: the EW-majority has already partly adapted by the time the alarm arrives (≈ 130 samples). The benefit of forgetting is concentrated at the drift point. | R10–R13, R22 | Only ADWIN with δ = 0.002 was tested; a faster detector might recover part of the oracle gain. |
| D4 | The trigger is partly circular: ADWIN watches the model's own error, which for a prior-tracking model changes mainly when the prior changes (late on SEA, almost never on 2-D). | R10, R16 | Interpretation; consistent with the detection rates, not tested separately. |
| D5 | On 2-D the limit is not λ: Safe stays at ≈ 0.62 under every policy while PA, which uses the same rule-creation and membership code, recovers to 0.851. | R25, R19 | PA differs from Safe in two ways: its consequent (signed linear weights + bias, PA updates) **and** its feature weights fixed at 1 (no relevance blend toward e, so more local activations; checked in the code on 6 Dec). The evidence locates the limit in Safe's consequent/vote *or* its relevance blend, not in λ; it cannot separate the two. |
| D6 | `act_min_update` acts as a switch, not a dial: the gate compares activations with the maximum, and with near-uniform activations either every rule clears it or none does. So the sweep cannot make rules specialise; it can only stop learning. | R26–R31, gate code (`_safe_update_consequents`) | Does not rule out that other settings (rule width, activation locality) would let rules specialise: that is future work. |
| D7 | Stability–plasticity trade-off: faster fixed forgetting buys early post-drift accuracy with lasting stable-period cost and less stable rule class probabilities; a drift-triggered policy is meant to avoid that cost, which only works if the trigger is timely. | R5–R7, R15 | — |
| D8 | Unnecessary forgetting has a measurable cost, so false alarms would matter; ADWIN avoided them here. | R9, R15 | Only one stationary stream. |


**Added in step 4 (6 Dec, post-hoc, descriptive; PROTOCOL entry of 6 Dec):**
- D1/D6 now also rest on `results/review/H_rule_weights.csv` (`rule_weights_check.py`): in 34 of 40 replayed
  runs all five rules keep the initial weights 1/d, so activations stay at or below 0.5 + 1/(2d)
  (0.556 / 0.667 / 0.750), the bound is reached and never exceeded, and these bounds match the gate values at
  which updates stop (0.7 Agrawal/SEA, 0.8 2-D). Mean rules updated per pre-drift sample at 0.3 = 5.00 of 5
  (Agrawal, SEA; `e2_runs.csv`). Macros `WUniSeeds*`, `WBound*`, `UpdRulesPubMin`.
- D2/D3 now also rest on the saved predictions: the baseline's first class-0 prediction after the drift on
  Agrawal abrupt comes a median of 101 samples later (range 60–135), before ADWIN's median delay of 131;
  class-0 share in [t_d, t_d+100): baseline 0.12, oracle reset 0.88; baseline never predicts class 0 after the
  drift on SEA (10/10). Macros `SwitchAgrA*`, `*ZeroFirstAgrA`, `BaseZeroLateAgrA`, `SeaNeverZero`.
- Stability–plasticity reading of the two-state loss (short memory → noisier prior estimate) and of Elec2
  (λ = 0.90 closest to the no-change predictor) is interpretation only; worded "would also explain", "suggests".
- Literature links in the Discussion are `% TODO verify` comments until step 5.
---

## 4. Limitations (Discussion, Conclusions)
L1 one drift per stream; four synthetic streams (2-D is our own generator) plus Elec2 (one descriptive run).
L2 10 seeds; Holm within families caps power (smallest exact p with 10 pairs = 2/2¹⁰; with 24 tests the best Holm p is 0.047). Recovery-time gain significant only at n = 20,000 and in the 30-seed check.
L3 recovery floor of 199 samples: fast recoveries tie (R14); the deficit covers that range.
L4 one detector (ADWIN, δ = 0.002); the oracle is an upper bound, not a deployable policy.
L5 the tie-break explanation for E2 at high act was found after the runs (PROTOCOL 6 Dec, post-hoc entry).
L6 results are for the published configuration; the RQ is about that baseline.
L7 environment: final campaign on macOS / Python 3.11 / scipy 1.17.1; M8 on Windows / Python 3.13 / scipy 1.18.1; predictions and p-values reproduce exactly.

---

## 5. Planned paper elements (all generated)

| Element | Content | Built by (to be extended) | From |
|---|---|---|---|
| Tab. Hyperparameters | published Safe/PA configuration, policy settings | `make_tables.py` | `t13/core.py` |
| Tab. Reproduction | published vs. our pipeline (B5, B8) | `make_tables.py` | `reproduction.csv` |
| Tab. Main | per stream × policy (S5; SU reset row): median Δ [drift, +500), [drift, +1,000), [alarm, +500), Δ stable | `make_tables.py` | `recovery/recovery_tests.csv`, `wilcoxon_holm.csv` |
| Tab. Recovery + Detection | rec_drift median, floor/censored, Δ rec_drift, detection rate/delay, recovered before alarm, Δ rec_detect | `make_tables.py` | `recovery/*.csv`, `runs_all.csv` |
| Tab. Mechanism | pre-drift agreement, κ, entropy, purity, gate, turnover, cp change | `make_tables.py` | `review/E_*.csv`, `summary_mean.csv` |
| Tab. E3 | levels + differences at n = 20,000 and the 30-seed check | `make_tables.py` | `e3_n20000/*.csv`, `e3_seeds30/*.csv` |
| Tab. E2 | condensed sweep (update rate, purity − majority, agreement, reset effect) | `make_tables.py` | `e2_actmin/*.csv` |
| Tab. Control/Runtime (+ Elec2) | stationary-control costs, ms/sample | `make_tables.py` | `table3_control_runtime.csv`, `elec2/*.csv` |
| `numbers.tex` | every number quoted in the running text, as macros | `make_tables.py` | all of the above |
| Fig. 1 | windowed accuracy, Agrawal abrupt (S5) and 2-D (SU vs PA) — full width | `make_figure.py` | `rolling_*.csv` |
| Fig. 2 | EW-majority agreement and entropy (mechanism) — optional | `analyse.py` | runs |
| Fig. 3 | recovery time per seed, floor marked | `recovery_analysis.py` | `recovery_runs.csv` |
| Fig. 4 | E2 vs. act_min_update | `e2_analysis.py` | `e2_runs.csv` |
| Fig. 5 | E3 at n = 20,000 — full width | `e3_analysis.py` | `e3_n20000/` |

Figures are exported as vector PDF into `paper/figures/` (in addition to the existing PNGs in `results/figures/`).
Fig. 1 (2 panels) and Fig. 5 (3 panels) are wide, so they go in `figure*` (full page width).

---

## 6. Inconsistencies found while building this map (and what the paper will do)

1. **Runtime.** `t13-status-and-gaps.md` §7 says 0.46 / 3.3 / 4.3 ms per sample (S5 / SU / PA). Table 3 (mean over
   the five streams) says 0.538 / 3.893 / 5.614. → The paper uses Table 3; the status doc should be corrected.
2. **Agrawal prior shift.** Three different values: class-1 rate 0.68 → 0.39 (HANDOFF), 0.68 → 0.37 (Table 5 note),
   and 0.677 / 0.626 majority at n = 20,000 (Table 6a). They come from different windows and stream lengths.
   → `make_tables.py` will compute the pre-/post-drift class-1 rate of every drift stream (n = 5,000, 500-sample
   windows, mean of 10 seeds) from the saved labels, and the paper quotes only that.
3. **"Merges never happen."** Stated in HANDOFF §4 and a code comment, but no saved result counts merges; the
   results only show rule turnover = 0 (B9). → The paper says "turnover 0" unless a merge count is added
   (proposed for supplementary S7 in step 8).
4. **Supplementary numbering.** Your step 8 says S1–S7 (the HANDOFF list: S3 = merges/cap, S6 = paper vs. code,
   S7 = reproducibility notes). The repo's `supplementary/` has S1–S6 with a different order (S3 = scaling,
   S5 = paper vs. code, S6 = tie-break) and no merge or reproducibility-notes item. PROTOCOL (6 Dec) and the Table 5
   note already cite "S6 = tie-break". → Proposal for step 8: keep the repo's S1–S6 numbering (already cited) and
   add **S7 = structure under the published configuration** (merge count 0, cap deletes the newest rule, turnover 0,
   with a script), plus the reproducibility notes (missing `enfs_uni0_evolving` module, missing upstream
   `requirements.txt`, `evolvingfuzzysystems` failing with NumPy ≥ 2.4) as a short scripted check inside S7.
5. **"0.3 and 0.5 are identical"** (status doc §6) holds on Agrawal and SEA only; on 2-D the update rate is 0.999
   vs. 0.979* (Table 5a). → The paper words it as in R26.
6. **κ in Table 2 vs. the pre-drift window.** Table 2's whole-stream κ is 0.281 on Agrawal abrupt (because the
   EW-majority follows the prior change at the drift); over the 500 pre-drift samples κ = 0.000. → The mechanism
   claims use the pre-drift window (R16–R18) and the paper says why the whole-stream κ is higher.
7. **Fixed λ = 0.95 stable-period cost.** Significant only on Agrawal abrupt (p_Holm = 0.047); on the other three
   streams all seeds point the same way but p_Holm = 0.074. → R5 is worded that way (status doc implies wider).
8. **Mean vs. median.** Status doc and Table 1 quote the mean (+3.6); Tables 4–6 the median (+3.5). → Median
   everywhere in the paper (see Conventions), mean only in the robustness sentence.

## 7. Literature (verified in step 5, 6 Dec)
All 30 new entries in `references.bib` were checked against the DOI record (Crossref) and/or the publisher's page
before being cited; the log with the source for each is `references_verification.md`. Content was read from the
abstract wherever a sentence describes what a paper does. Not cited: Harries 1999 (Elec2 technical report; no
publisher/DOI record found), left as `% TODO verify` in the Setup. Blocked sites were not worked around
(dblp.org bot check, ScienceDirect 403); for the two Elsevier papers whose abstract could not be opened, the text
says only what the title or a repository abstract states (ge2020learning, lughofer2011handling).
