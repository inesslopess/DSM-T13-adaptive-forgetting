# T13 — status, findings and open gaps (updated 18 Nov 2026, after the River runs)

M8 report draft (Claude Doc): https://claude.ai/artifact/FMWDtaCx8ZQfEwRVKY6EoM — deadline Fri 27 Nov 23:59 (export to PDF for Moodle).

## Findings — final protocol runs (River, published configuration)
Setup: River Agrawal (functions 0→1) / SEA / ADWIN, own 2-D generator, published config (Safe `tau_merge=0.62`, PA `C=0.25`),
5 streams × 10 seeds × 12 variants = 600 runs (`results/runs_all.csv`), plus Elec2 (descriptive, `results/elec2/`).
Tables: `results/table1_delta_acc.md`, `table2_mechanism.md`, `table3_control_runtime.md`; Figure 1 `results/figures/fig1_windowed_accuracy.png`.

- **Only consistent gain: oracle reset on Agrawal abrupt**, +3.6 pts post-drift accuracy (CI of median [+2.9, +4.7], Holm p=0.047; uncapped +3.5, p=0.023), drop −5.4 pts. Its post-drift accuracy (0.620) ≈ the new concept's majority rate (0.626); the baseline (0.584) is below it.
- **Fixed λ=0.95** also helps on Agrawal abrupt post-drift (+2.0*), but costs stable-period accuracy (−0.4*) and overall accuracy (−0.7*).
- **Two-state never helps** and hurts on Agrawal gradual (−2.0*). **ADWIN policies: no significant effect** anywhere. ADWIN: 0 pre-drift alarms on all streams; detects Agrawal abrupt 10/10 (median delay 131), gradual 8/10 (147), SEA 8/10 (1,075), 2-D 1/10.
- **Fixed λ 0.95/0.90 lower stable-period accuracy** (significant in 5 of 8 five-rule cases, all 4 uncapped λ=0.90 cases) and make rule class probabilities 2.5–4× less stable (cp change 0.033 → 0.086–0.13 per 100 samples; all significant).
- **Stationary control** (paper's ConceptDrift_Agrawal, no real change): ADWIN 0 false alarms in 10/10 seeds → zero cost; λ=0.90 costs −2.1* pts; a forced unnecessary oracle action costs −1.7* (two-state) / −0.2* (reset) pts in the next 500 samples.
- **Mechanism (unchanged):** 5-rule Safe = exponentially weighted majority-class predictor (agreement 100% Agrawal and SEA, 92% 2-D; Safe acc = EW-majority acc to 3 decimals on Agrawal/SEA); activation entropy ≥ 0.987; rule purity ≈ majority rate; κ = 0 on SEA; learnability gate passes 0/10 on Agrawal and SEA. Rule turnover in the stable period = 0 (the cap deletes every new rule).
- **2-D:** uncapped Safe learns (71.6% pre-drift, gate 8/10) but stays ≈60% after the drift under every forgetting policy; PA with the same antecedents goes 67.3% → 78.6% (post-500 → last-500). Limit = the Safe consequent/vote, not the forgetting factor.
- **Elec2 (descriptive):** faster fixed forgetting helps on real, continuously changing data (Safe 0.590 → 0.699 at λ=0.90); ADWIN two-state 0.624 (9 alarms); reset 0.593; PA 0.798; all below the no-change predictor (0.837).
- Runtime: Safe 5 rules ≈0.46 ms/sample, uncapped ≈3.3, PA ≈4.3; ADWIN overhead ≈0.002 ms/sample (<0.5%).

## Changes from the preliminary (NumPy-fallback) findings
Same conclusions. Oracle reset gain 3.9 → 3.6 pts (still the only consistent policy gain); fixed-λ stable-accuracy cost significant in 5/8 instead of 6/8 (λ=0.95 on Agrawal gradual no longer significant); new: λ=0.95 post-drift gain on Agrawal abrupt (+2.0*); the significant ADWIN two-state loss on Agrawal gradual became an oracle two-state loss (−2.0*). PA uncapped improved with the published C=0.25 (2-D 65.5→77.4 became 67.3→78.6). The 2-D stream is identical (own generator).

## Open gaps
1. ~~Published config + check (ii)~~ — done (PROTOCOL deviations, 18 Nov).
2. ~~Check (i)~~ — done: no concept change → stationary control.
3. ~~Re-run with River~~ — done.
4. ~~Stability metric~~ — done (`cp_change_*`, `rule_turnover_*`).
5. ~~Tests, requirements.txt~~ — done (`tests/`, 31 tests). Remaining: configs as files, guide layout (src/baseline, src/proposed, experiments/configs).
6. ~~Effect sizes~~ — done (median paired difference + bootstrap CI).
7. ~~Elec2 with provenance~~ — done (`results/elec2/PROVENANCE.md`).
8. References: verify every one; consider adding Lu et al. 2019 (catalogue T13 starter pack). AI-use statement required.
9. Update the M8 report tables and Figure 1 with the new numbers.
10. Optional for the final paper: paper stream length (M5 §9 "then extend"), e.g. Agrawal abrupt at 20,000 for the 5-rule variants.
