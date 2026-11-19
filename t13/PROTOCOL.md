# T13 — Frozen experimental protocol (M6, 20 Nov 2026)

Group FP-T13. Topic T13 — Adaptive forgetting after drift.
**Research question.** Can a drift-triggered forgetting policy shorten the recovery of ENF-UnimSafe after concept drift, compared with the published fixed forgetting factor (0.99), without lowering accuracy during stable periods? If it cannot, what limits recovery?

Nothing below is changed after results are seen. Any later change is logged in "Deviations" with its date and reason.

## 1. Baseline
- `ENF_UnimNeuron_Safe.py` from the course repository, commit `668ab69f…`, imported **unchanged** (SHA-256 checked at every run by `t13.core.verify_baseline`).
- Configuration (`t13/core.py: SAFE_CONFIG`) = the repository's published configuration (`exp_sota_comparison.py`, `exp_ablation.py`), confirmed 18 Nov (see Deviations): max_rules=5, e=0.5, act_min_update=0.3, dist_safe_factor=3.0, forget_counts=0.99, tau_merge=0.62, min_rules_for_merge=5, min_support_for_merge=10, buffer_size_separability=200. PA reference (`PA_CONFIG`): C=0.25, uncapped.

## 2. Variants (all policies act from outside the model)
| ID | Model | Policy | Trigger |
|---|---|---|---|
| S5_base_0.99 | Safe, 5 rules | fixed λ=0.99 | — (baseline) |
| S5_fixed_0.95 / 0.90 | Safe, 5 rules | fixed faster λ (control 1) | — |
| S5_oracle_2st | Safe, 5 rules | λ=0.90 for 500 samples, then 0.99 | oracle (true drift point) |
| S5_oracle_reset | Safe, 5 rules | all rules' class_counts set to 0 once | oracle |
| S5_adwin_2st / reset | Safe, 5 rules | as above | ADWIN on 0/1 prequential error, δ=0.002 |
| SU_* | Safe, uncapped | base / fixed 0.90 / oracle 2-state / oracle reset | diagnostic condition |
| PA_uncapped | ENF-UnimPA, uncapped | — | reference (uncapped because of the PA budget/W-row bug) |

## 3. Streams (one drift, n=5,000, drift at t=2,500)
- `agrawal_abrupt`: Agrawal function 0 → 1 in River's numbering (age only → age + salary), abrupt. (Written "0 → 2" in M5/M6; see Deviations, 18 and 19 Nov.)
- `agrawal_gradual`: same, sigmoid transition, width 500.
- `sea_abrupt`: SEA θ=8 → θ=7, noise 0 (unequal class sizes).
- `twod_abrupt`: 2-D Gaussian inputs, linear boundary rotates (Week 9 concept family), 2% label noise.
- Backend: River when installed; otherwise the NumPy re-implementation in `t13/streams.py` (recorded per run). **Final runs use River.**
- Paper's ConceptDrift_Agrawal and Elec2: added after M5 checks (i)–(iii); Elec2 descriptive only. Check (i) result: ConceptDrift_Agrawal has **no concept change** (both sub-streams use function 0; only the seed differs) → stationary control only.
- `cda_stationary` (stationary control, M5 §9/§11): the paper's construction `ConceptDriftStream(Agrawal(seed=s) → Agrawal(seed=s+10,000), seed=s, position=2,500, width=1,000)`, n=5,000, seeds s=0–9, all variants. Every alarm is a false alarm; oracle variants act at the nominal point 2,500, which measures the cost of an unnecessary forgetting action. Analysed as its own Holm family (does not alter the drift-stream families).

## 4. Stream order, preprocessing, warm-up
- Chronological order; no shuffling.
- Warm-up = first 200 samples: learned, not scored.
- Min-max scaling fitted on the warm-up only, clipped to [0,1] (no future information).

## 5. Seeds and repetitions
The models are deterministic (`random_state` is not used by the code), so repetitions vary the **stream generator seed**: seeds 0–9. Every variant sees the identical sample sequence for a given (stream, seed).

## 6. Metrics
- Predictive: prequential accuracy, balanced accuracy, Cohen's κ, the majority-class rate; accuracy in the stable part (200–2,500), the 500 samples before the drift, the 500 after, and the last 500.
- Drift response: windowed accuracy (window 200); drop = pre-drift windowed accuracy − post-drift minimum; recovery time = samples from the drift until windowed accuracy stays ≥ 95% of the pre-drift level for 30 consecutive samples, searched after the minimum (censored at stream end); secondary recovery = same but relative to the model's own final level (last 500). Recovery is undefined when the drop < 0.05.
- **Learnability gate:** a recovery comparison is interpreted only when pre-drift windowed accuracy ≥ pre-drift majority rate + 0.05 **and** drop ≥ 0.05.
- Detector: alarms before the drift (false adaptations), detection delay of the first alarm after the drift.
- Mechanism diagnostics (Safe): normalised rule-activation entropy, support-weighted rule purity, vote margin; agreement of Safe's predictions with an exponentially weighted majority-class predictor (λ=0.99) — the test of the alternative explanation in M5 §5.
- Resources: final rule count, ms per sample (predict + update, excluding diagnostics), plus detector overhead (ADWIN update + policy action) reported separately and as a total (`ms_detector_per_sample`, `ms_total_per_sample`; added 18 Nov, M5 §11).
- Rule / class-probability stability (Safe; added 18 Nov, see Deviations): snapshots of every rule's class probabilities and support every 100 samples from the end of the warm-up (before learning that sample). Between consecutive snapshots: *class-probability change* = support-weighted mean total-variation distance ½·Σ|p_r(t₁) − p_r(t₀)| over rules present at both (0 = unchanged, 1 = completely changed); *rule turnover* = share of rules at t₁ that did not exist at t₀. Averaged over the stable period [200, 2,500] (`cp_change_stable`, `rule_turnover_stable`) and, for contrast, over [2,500, 3,000] (`*_post500`).

## 7. Evaluation checkpoints
Per run: stable segment, [2,000, 2,500), [2,500, 3,000), [4,500, 5,000); windowed accuracy at every sample.

## 8. Statistics
Paired Wilcoxon signed-rank test across the 10 seeds, each variant vs. its own baseline (S5_base_0.99 or SU_base_0.99), per stream and metric (acc, acc_stable, acc_post500, drop); Holm correction within each metric × baseline family (all streams and variants of that family together, e.g. 24 tests for the five-rule family); mean ± std and median paired differences reported. α = 0.05. Effect size (added 18 Nov): median paired difference with a percentile-bootstrap 95% CI (10,000 resamples of the 10 seed-level differences, fixed RNG seed). `cp_change_stable` is tested as its own family.

## Deviations log
- 18 Nov (before the River runs) — **published configuration** (M5 check ii). The published scripts build Safe with `max_rules=5, safe_threshold=0.07, min_firing_for_update=0.05, tau_merge=0.62, drift_sensitivity=0.35` and PA with `max_rules=5, C=0.25, use_PA_I=True, margin_threshold=0.8, decay_rate=1e-2, tau_merge=0.68`. Both constructors end in `**kwargs` that is never read, so `safe_threshold`, `min_firing_for_update`, `drift_sensitivity`, `use_PA_I`, `margin_threshold`, `decay_rate` are silently ignored: **`drift_sensitivity` is not active** in the repository implementation. Changes: Safe `tau_merge` 0.70 → 0.62 (verified to give identical predictions on all four streams, capped and uncapped, because merges need support ≥ 10); PA `C` 1.0 → 0.25 (changes PA predictions). PA stays uncapped (W-row bug).
- 18 Nov — **Agrawal function numbering.** River numbers Agrawal functions from 0 (0 = age; 1 = age + salary; 2 = age + education level). Our M5/M6 "0 → 2" and the NumPy fallback meant the age + salary function, i.e. River **0 → 1**; the fallback also had labels inverted (accuracy-invariant) and `hvalue` used (9 − zipcode) instead of River's (8 − zipcode). We keep the concept that the preliminary results used (River 0 → 1) and fixed the fallback to match River exactly (100% label agreement checked). Running River with function 2 would have silently changed the experiment.
- 18 Nov — **Preprocessing** (not a change, recorded for transparency): the published scripts min-max scale on the whole stream (uses future information). We keep warm-up-only scaling, as frozen in §4.
- 18 Nov (before the River runs) — **Added metrics** that the M5 proposal (§11) and the T13 catalogue entry require but the M6 code lacked: rule / class-probability stability (§6) and effect sizes (§8). Additions only; no existing metric or test changed, and adding the `cp_change_stable` family does not change the Holm correction of the other families.
- 18 Nov (before the River runs) — **M5 alignment audit.** Two M5 commitments were missing from the M6 code and are added: (a) the stationary control `cda_stationary` (M5 §9 "stationary control for false-adaptation cost", §11 "alarms during stable periods and their effect on accuracy"); (b) runtime including detector overhead (M5 §11). Vote margin (M5 §6) and κ are now reported in Table 2. Bug fix in `analyse.py`: the shard glob `runs_*.csv` also matched its own output `runs_all.csv`, duplicating every row from the second run on; it now reads shard files only and aborts on duplicated (stream, seed, variant) rows. The preliminary M8 numbers came from a first run and were not affected.
- 19 Nov — **Result of the supplementary analyses** (recorded, no protocol change yet): the re-run reproduced all 600 summaries exactly (timing columns excepted). The frozen recovery time is not comparable between policies when the post-drift dip is shallow: recovery is searched after the post-drift minimum, and for the oracle reset that minimum falls at a median of ≈ 1,075 samples after the drift. For the final paper we will add a recovery time measured from the drift / detection point (to be logged as a deviation before it is computed).
- 19 Nov (after the River results; prompted by a review of the M8 draft) — **Supplementary analyses**, in `review_analyses.py`, reported as supplementary next to the unchanged primary analysis: (A) ADWIN variants compared with the baseline over the 500 samples after ADWIN's first post-drift alarm (the fixed post-500 window can end before a late detection, e.g. SEA median delay 1,075); (B) Agrawal gradual with windows outside the sigmoid transition (stable [200, 2,250), post [2,750, 3,250)); (C) recovery time (frozen metric) reported explicitly; (D) Holm sensitivity of the stable-accuracy family without the 16 tests that are zero by construction; (E) diagnostics all on the 500 pre-drift samples, incl. κ; (F) all uncapped policies on 2-D. To make (A)/(B) possible, `run_experiments.py` now also saves per-sample predictions; the protocol was re-run unchanged (models are deterministic; summaries must be identical). Baseline reproduction (`reproduce_published.py`): the published pipeline reproduces all six published Safe/PA accuracies to three decimals; our scaling/warm-up changes move them by ≤ 0.002.
- 18 Nov (before the Elec2 run) — **Elec2 design** (`run_elec2.py`, descriptive only, M5 §9): first 10,000 rows of `river.datasets.Elec2` in original order (the paper's `complete` length), all 8 features as in `exp_sota_comparison.py`, warm-up scaling as §4. One run (a real stream has one order; the models are deterministic), so no seeds and no significance tests. No known drift point → variants without the oracle: S5 base/fixed 0.95/fixed 0.90/ADWIN two-state/ADWIN reset, SU base/fixed 0.90, PA. A no-change predictor (previous label) is reported as the standard Elec2 reference. Provenance (URL, SHA-256) in `results/elec2/PROVENANCE.md`.
- 18 Nov — **Check (i):** ConceptDrift_Agrawal (`Agrawal(seed=1)` → `Agrawal(seed=2)`, both function 0): all 20,000 labels follow function 0; class-1 rate 0.678 before vs 0.670 after. No real concept change → used only as a stationary control.
- 18 Nov: recovery is searched after the post-drift minimum (the first definition counted the still-pre-drift rolling window as recovery). Secondary "recovery to own final level" added because concepts with different class priors have different reachable accuracy. Both decided before full results.
- 19 Nov — **Correction to the 18 Nov Agrawal entry** (wording only, no change to any run). The old code numbered functions from 0 like River (`f_old=0, f_new=2`), so "1-based numbering" was an inaccurate explanation. What happened: the NumPy fallback that produced the M5/M6 preliminary results implemented the age + salary rule under the name `_agrawal_f2`, i.e. a mislabelled River function 1. We kept that concept (River 0 → 1); River's function 2 (age + education level) was never run.
- 19 Nov — **Clarification of §8 (no change).** `scipy.stats.wilcoxon(zero_method="zsplit")`, default method: exact p-values when no paired differences are zero or tied, otherwise the normal approximation with zero differences split between ranks; all-zero differences give p = 1. With n = 10 the smallest exact two-sided p is 2/2¹⁰; the approximation gives p ≥ 0.005. The M8 report labels analyses A, B and D of `review_analyses.py` as post-hoc sensitivity analyses.
