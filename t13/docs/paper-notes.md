# Paper notes: tables, figures and what the paper must explain (group FP-T13)

All files are under `t13/results/`. Rebuild every one from the saved runs with `bash make_all.sh` (from `t13/`,
about 25 s). Findings with their numbers: `docs/t13-status-and-gaps.md`. Definitions: `PROTOCOL.md` + deviations log.

## Tables
| File | What it shows | Made by |
|---|---|---|
| `table1_delta_acc.{md,csv}` | Δ accuracy vs. the same-family baseline, after the drift ([drift, +500)) and in the stable period, for every policy × stream (n = 5,000, 10 seeds). **Mean** paired difference, CI of the median, Holm | `make_tables.py` (from `wilcoxon_holm.csv`) |
| `table2_mechanism.{md,csv}` | Why Safe behaves as it does: majority rate, agreement with the EW-majority predictor, κ, activation entropy, purity, gate passes, class-probability change, rules, PA reference | `make_tables.py` |
| `table3_control_runtime.{md,csv}` | Stationary control (ConceptDrift_Agrawal): false alarms, cost of each policy; runtime (ms/sample, ADWIN overhead) | `make_tables.py` |
| `table4_recovery.md` | E1. (a) recovery time `rec_drift` / `rec_detect` to the finish line, floor/censoring counts, recovered-before-alarm, detection share. (b) accuracy deficit over [drift, +500/+1,000) and [alarm, +500/+1,000). **Median** paired differences | `recovery_analysis.py` → also `recovery/recovery_{runs,tests}.csv` |
| `table5_actmin.md` | E2. (a) mechanism at each `act_min_update` (update rate, purity, entropy, agreement). (b) policy effects at each act value | `e2_analysis.py` → also `e2_actmin/e2_tests_{a,b}.csv` |
| `table6_e3.md` | E3. (a) levels at n = 20,000; (b) differences vs. baseline at n = 20,000 next to n = 5,000; (c) 30-seed confirmatory check | `e3_analysis.py` → also `e3_n20000/e3_tests.csv`, `e3_seeds30/seeds30_tests.csv` |
| `summary_mean.csv`, `summary_mean_std.csv`, `wilcoxon_holm.csv`, `runs_all.csv` | All per-variant means/SDs, all frozen M8 tests, all 600 runs (incl. `detection_delay`, `alarms_pre_drift`, `cp_change_stable`) | `analyse.py` |
| `review/A–G_*.md` | Robustness: ADWIN aligned on the alarm (A), gradual windows outside the transition (B), frozen M8 recovery (C), Holm sensitivity (D), pre-drift diagnostics (E), 2-D uncapped levels (F), mean with its own CI (G) | `review_analyses.py` |
| `reproduction.md` | Our runs vs. the published accuracies (scaling effect ≤ 0.002) | `reproduce_published.py` (a run, not in `make_all.sh`) |
| `elec2/elec2_descriptive.csv`, `elec2/PROVENANCE.md` | Elec2, descriptive only | `run_elec2.py` (a run, not in `make_all.sh`) |

## Figures (`results/figures/`)
| File | What it shows | Made by |
|---|---|---|
| `fig1_windowed_accuracy.png` | Windowed accuracy (200) over the stream, mean of 10 seeds. (a) Agrawal abrupt, 5-rule Safe: baseline, λ = 0.90, oracle two-state, oracle reset, dotted majority rates. (b) 2-D: 5-rule and uncapped Safe, uncapped oracle reset, PA | `make_figure.py` (must run after `analyse.py`, which writes an older 4-panel fig1 with the same name) |
| `fig2_diagnostics.png` | Agreement with the EW-majority predictor and activation entropy, per stream, 5-rule vs. uncapped | `analyse.py` |
| `fig3_recovery.png` | Recovery time per seed (dots) and median (bars), 5-rule Safe, per stream; 199 floor marked | `recovery_analysis.py` |
| `fig4_actmin.png` | E2 vs. `act_min_update`: (a) update rate, (b) purity − majority, (c) EW-majority agreement, (d) oracle-reset gain; median and IQR; tie-break note | `e2_analysis.py` |
| `fig5_e3.png` | E3 at n = 20,000: (a) Agrawal abrupt, (b) zoom on 9,500–11,500, (c) 2-D uncapped Safe vs. PA; dotted majority rates | `e3_analysis.py` |

Suggested use: main text = Table 1 (or 4b), Table 4a, Table 6, Fig. 1, Fig. 3, Fig. 5; mechanism = Table 2 / Fig. 2;
E2 = Table 5 / Fig. 4 (could be condensed to a paragraph + Fig. 4); review A–G and Table 3 = appendix or one line each.

## Caveats and decisions the paper must explain
**Setup decisions**
1. **Baseline untouched.** Policies act only through `model.forget_counts` and each rule's `class_counts`
   (SHA-256 manifest, `tests/test_baseline.py`).
2. **Warm-up-only scaling** (no future information); the published pipeline scales on the whole stream.
   Accuracy effect ≤ 0.002 (supplementary S3, `reproduction.md`). Approved by the instructor.
3. **PA runs uncapped**: with `max_rules`, the pinned PA code deletes rules without realigning weight rows
   (supplementary S2). Approved by the instructor.
4. **Published configuration only**; drift-related constructor arguments in the published scripts are ignored by the
   code (supplementary S1), so they are left out.
5. **The consequent is exponentially forgotten class counts, not damped RLS** as the paper says (supplementary S5);
   λ = `forget_counts` is the decay of these counts. The code is the reference (confirmed by the instructor).
6. **ConceptDrift_Agrawal is a stationary control**, not a drift stream: both halves use function 0 (supplementary S4).
7. **Agrawal functions River 0 → 1** (age → age + salary); our 2-D stream is our own generator.
8. **Seeds vary the stream**, not the model (models ignore `random_state`); every variant of a (stream, seed) sees
   the identical stream. The n = 20,000 streams are new streams, not extensions of the n = 5,000 ones.

**Measurement decisions**
9. **Recovery finish line** = same-family baseline's last-500 accuracy − 0.05, held 30 samples; window 200, so the
   floor is 199 and fast recoveries tie. Why not the M8 measure: it compared against the pre-drift level, which a
   lower-level policy never reaches (λ = 0.95 looked slower: `review/C_recovery.md`). PA uses its own level, so its
   recovery times are descriptive only.
10. **Gradual drift point** = centre of the transition (2,500); alarms counted from there.
11. **`rec_detect` comparison**: the baseline has no alarms, so it is measured from the ADWIN run's alarm on the same
    stream and seed (PROTOCOL 6 Dec).
12. **Oracle = upper bound**, not a deployable policy; it tells us how much a perfect detector could give.

**Statistics decisions**
13. Paired Wilcoxon (`zsplit`), Holm within each metric × model family (× stream group), bootstrap CI of the median.
    No test with fewer than 6 pairs. Recovery-time differences at n = 5,000 do not survive Holm over 24 tests
    (oracle reset p = 0.008 raw, 0.19 Holm); the 30-seed confirmatory check (new seeds 10–39) does (3.4e-6).
14. **Table 1 shows the mean, Tables 4–6 the median** of the same per-seed differences (+3.6 vs. +3.5 for the main
    result). Say which one each table uses.
15. E2 is corrected within each act value, not across them; read it as a trend.

**Interpretation caveats**
16. **Tie-break artefact** (supplementary S6): with all-zero counts the vote ties and `np.argmax` returns class 0.
    The large reset effects at `act_min_update` ≥ 0.7 (+22.4 Agrawal, −50.8 SEA) are this artefact, not learning.
    Recorded after the runs (PROTOCOL 6 Dec, post-hoc entry).
17. Purity above the majority rate at high act means rules stopped learning (one-hot initial counts), not that they
    specialised; read it with the update rate.
18. Claims are conditional on the tested configuration; never claim adaptive forgetting is useless in general.
19. Environment: M8 runs on Windows / Python 3.13 / scipy 1.18.1; final campaign on macOS / Python 3.11 / scipy 1.17.1.
    Predictions and p-values reproduce exactly (PROTOCOL 6 Dec).
20. AI-use statement: parts of the code and analysis scripts were drafted with an AI assistant and reviewed by the team.
