# Supplementary material: observations about the baseline code (group FP-T13)

These are potential inconsistencies between the UnimNeuron repository (pinned commit `668ab69`), its published experiment scripts and the paper, each with a reproducible example. The list keeps only the items T13 had to address directly: each one changed a protocol decision or is needed to explain a result. The wording is descriptive: each item states what the code does and how T13 handles it.

Every script imports the **unchanged** baseline files from `t13/baseline/` after checking their SHA-256 hashes against `manifest.json`. Each runs in a few seconds and prints its evidence. Run from `t13/`:

```bash
../.venv/bin/python supplementary/S1_ignored_kwargs.py
```

(On Windows: `..\.venv\Scripts\python.exe supplementary\S1_ignored_kwargs.py`.)

| # | Observation | Evidence (script output) | How T13 addressed it |
|---|---|---|---|
| S1 | The published scripts pass `safe_threshold`, `min_firing_for_update`, `drift_sensitivity` (Safe) and `use_PA_I`, `margin_threshold`, `decay_rate` (PA). The constructors accept them through `**kwargs` and never read them, so no drift-related setting is active. | [S1_ignored_kwargs.py](S1_ignored_kwargs.py): none is a named parameter or appears in the source. Prediction hashes are identical without them, with the published values and with extreme values (Safe and PA). | M5 check (ii). They are left out of `SAFE_CONFIG` / `PA_CONFIG`, with no effect on predictions (PROTOCOL, 18 Nov). |
| S2 | ENF-UnimPA with `max_rules`: `_create_rule` (line ~200) deletes the least-supported rule with `np.argmin`, which returns the first minimum, so an older rule can be deleted. `_ensure_W_dim` (line ~134) only adds or removes rows at the end. The rules after the deleted one then read the weight row of the rule before them. | [S2_pa_budget_rows.py](S2_pa_budget_rows.py): Agrawal, 3,000 samples, 2,651 deletions, 7 of them of an older rule. At the first one, every later rule reads its predecessor's row and W is unchanged. | PA runs uncapped (PROTOCOL §2), as approved by the instructor. |
| S3 | The published pipeline min-max scales each stream on all its samples (`exp_sota_comparison.py` line 1204), so future minima and maxima enter the features. | [S3_whole_stream_scaling.py](S3_whole_stream_scaling.py): warm-up vs. whole-stream ranges on Agrawal_synth (up to 1.5% of later samples fall outside the warm-up range). Accuracy effect of warm-up-only scaling ≤ 0.002 (`results/reproduction.csv`). | Scaler fitted on the 200-sample warm-up, clipped to [0, 1] (PROTOCOL §4), as approved by the instructor. |
| S4 | ConceptDrift_Agrawal, as built in `exp_sota_comparison.py`, joins two Agrawal generators with the same classification function (0). Only the input seed changes. | [S4_cda_no_concept_change.py](S4_cda_no_concept_change.py): both generators use function 0, and 100% of 20,000 labels follow it. Class-1 rate 0.678 before vs. 0.671 after the switch point. | M5 check (i). Used only as a stationary control (`cda_stationary`, PROTOCOL §3). |
| S5 | The paper describes the Safe consequent as damped RLS (Sec. IV-B, Eq. 12); the code keeps exponentially forgotten class counts per rule. Also: per-rule online feature weights (paper) vs. one global vector copied only into new rules (code); a safe bound on antecedent updates (paper, Eq. 11) vs. gates on the consequent only (code); "least relevant" vs. least-supported rule removed. | [S5_paper_vs_code.md](S5_paper_vs_code.md): line-by-line references, checked against the paper PDF (6 Dec 2026). | The repository implementation is the reference (confirmed by the instructor); λ is the decay of these counts. |
| S6 | When every rule's class counts are zero, each rule contributes [0.5, 0.5], the vote is tied and `np.argmax` returns class 0 whatever the input. | [S6_tie_break_class0.py](S6_tie_break_class0.py): after zeroing the counts, 100% class 0, also for a model trained on inverted labels. | Explains the large effects of the reset at `act_min_update` ≥ 0.7 in E2 (Table 5 note). |

`_common.py` holds the shared helpers: hash-checked imports, the project streams, a plain test-then-train loop, and `save()`, which writes each script's key numbers to `results/supplementary/S*.json`. `make_tables.py` reads those files for the paper's appendix, and `make_all.sh` runs the five scripts before it.
