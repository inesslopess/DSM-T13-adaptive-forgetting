# T13 — Frozen experimental protocol (M6, 20 Nov 2026)

Group FP-T13. Topic T13 — Adaptive forgetting after drift.
**Research question.** Can a drift-triggered forgetting policy shorten the recovery of ENF-UnimSafe after concept drift, compared with the published fixed forgetting factor (0.99), without lowering accuracy during stable periods? If it cannot, what limits recovery?

Nothing below is changed after results are seen. Any later change is logged in "Deviations" with its date and reason.

## 1. Baseline
- `ENF_UnimNeuron_Safe.py` from the course repository, commit `668ab69f…`, imported **unchanged** (SHA-256 checked at every run by `t13.core.verify_baseline`).
- Configuration (`t13/core.py: SAFE_CONFIG`): max_rules=5, e=0.5, act_min_update=0.3, dist_safe_factor=3.0, forget_counts=0.99, tau_merge=0.7, min_rules_for_merge=5, min_support_for_merge=10, buffer_size_separability=200. **To confirm against the repository's published configuration** (M5 check (ii)); if it differs, the repository values replace these before the final runs.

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
- `agrawal_abrupt`: Agrawal function 0 → 2, abrupt.
- `agrawal_gradual`: same, sigmoid transition, width 500.
- `sea_abrupt`: SEA θ=8 → θ=7, noise 0 (unequal class sizes).
- `twod_abrupt`: 2-D Gaussian inputs, linear boundary rotates (Week 9 concept family), 2% label noise.
- Backend: River when installed; otherwise the NumPy re-implementation in `t13/streams.py` (recorded per run). **Final runs use River.**
- Paper's ConceptDrift_Agrawal and Elec2: added after M5 checks (i)–(iii); Elec2 descriptive only.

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
- Resources: final rule count, ms per sample (predict + update, excluding diagnostics).

## 7. Evaluation checkpoints
Per run: stable segment, [2,000, 2,500), [2,500, 3,000), [4,500, 5,000); windowed accuracy at every sample.

## 8. Statistics
Paired Wilcoxon signed-rank test across the 10 seeds, each variant vs. its own baseline (S5_base_0.99 or SU_base_0.99), per stream and metric (acc, acc_stable, acc_post500, drop); Holm correction within each metric × baseline family (all streams and variants of that family together, e.g. 24 tests for the five-rule family); mean ± std and median paired differences reported. α = 0.05.

## Deviations log
- 18 Nov: recovery is searched after the post-drift minimum (the first definition counted the still-pre-drift rolling window as recovery). Secondary "recovery to own final level" added because concepts with different class priors have different reachable accuracy. Both decided before full results.
