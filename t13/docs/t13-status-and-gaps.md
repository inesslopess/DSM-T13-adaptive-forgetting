# T13 — status, findings and open gaps (18 Nov 2026)

M8 report draft (Claude Doc): https://claude.ai/artifact/FMWDtaCx8ZQfEwRVKY6EoM — deadline Fri 27 Nov 23:59 (export to PDF for Moodle).

## Findings so far
Setup: NumPy re-implementations of Agrawal/SEA (no River), fallback ADWIN, pinned model defaults + max_rules=5. 4 streams × 10 seeds × 12 variants = 480 runs. **Must be re-run with River and the repository's published configuration.**
- Only significant gain: oracle reset on Agrawal abrupt, +3.9 pts post-drift accuracy (Holm p=0.047). ADWIN-triggered policies: no significant gain; 0 pre-drift alarms; no detection on the 2-D stream.
- Fixed λ 0.95/0.90 lower stable-period accuracy (significant in 6 of 8 cases).
- Mechanism: 5-rule Safe predictions = exponentially weighted majority-class predictor (agreement 100% Agrawal and SEA, 92% 2-D); activation entropy ≥ 0.987; rule purity ≈ majority rate; learnability gate fails on Agrawal and SEA.
- Uncapped Safe on 2-D learns (71.6% pre-drift) but stays ≈60% after the drift under every forgetting policy; PA with the same antecedents recovers 65.5% → 77.4%. Limit = the Safe consequent/vote, not the forgetting factor.

## Open gaps (from the Project Guide and Topics Catalogue)
1. Published config + M5 check (ii) `drift_sensitivity`: read `exp_sota_comparison.py` / `exp_ablation.py`; put the values in `SAFE_CONFIG` (t13/core.py) and log the change in PROTOCOL.md.
2. M5 check (i): does the paper's ConceptDrift_Agrawal contain a real concept change, or only a seed change?
3. Re-run with River (Agrawal, SEA, ADWIN). Backends are recorded per row.
4. T13 metric missing: **rule/class-probability stability during stable periods** (catalogue T13 + M5 §11). Add to metrics and re-run.
5. Guide §11.2: tests for the modified component (policies change only `forget_counts`/`class_counts`; baseline hash; predict-before-learn order), `requirements.txt`, configs as files, no hard-coded paths. Optional §11.1 layout: src/baseline, src/proposed, experiments/configs, tests/.
6. Guide §10: effect sizes (median paired difference + bootstrap CI) next to Wilcoxon/Holm.
7. Guide §8.4: a real stream (Elec2, descriptive) with data provenance (§11.3).
8. References: verify every one; consider adding Lu et al. 2019 (catalogue T13 starter pack). AI-use statement required.
9. After re-running: update the M8 report tables and Figure 1 with the new numbers.
