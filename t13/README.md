# T13 — Drift-triggered forgetting in ENF-UnimSafe (group FP-T13)

Experiment package for the M6 protocol, the M8 progress report and the final campaign (E1–E3, Dec 2026).

## Layout
```
baseline/            unchanged ENF_UnimNeuron_Safe.py, ENF_UnimNeuron_PA.py + manifest.json (SHA-256)
t13/streams.py       Agrawal (River functions 0→1, abrupt/gradual), SEA (θ 8→7), 2-D stream, stationary control
                     (paper's ConceptDrift_Agrawal); River if installed
t13/core.py          baseline hash check, SAFE_CONFIG, forgetting policies, oracle/ADWIN triggers, prequential runner
t13/metrics.py       frozen metric definitions + final recovery measures (finish line, rec_drift, rec_detect, deficit)
t13/stats.py         paired Wilcoxon (zsplit), Holm, bootstrap CI of the median (final campaign)
run_experiments.py   streams × seeds × variants → runs_<tag>.csv, rolling_*.csv, per_sample_*.npz, manifest_<tag>.json
                     (options: --n --drift --seeds --seed-start --act-min-update --width --out)
run_e2.sh, run_e3.sh final-campaign runs (E2 act_min_update sweep; E3 n = 20,000 and 30-seed check)
analyse.py           summary tables, paired Wilcoxon + Holm + bootstrap effect sizes → results/
make_tables.py       Tables 1–3 (M8) → results/table*.{csv,md}
make_figure.py       Figure 1 → results/figures/fig1_windowed_accuracy.png
review_analyses.py   robustness analyses A–G → results/review/
recovery_analysis.py E1: Table 4, Figure 3 → results/recovery/
e2_analysis.py       E2: Table 5, Figure 4 → results/e2_actmin/
e3_analysis.py       E3: Table 6, Figure 5 → results/e3_n20000/, results/e3_seeds30/
make_all.sh          rebuilds every table and figure above from the saved runs (≈ 25 s)
supplementary/       S1–S6: reproducible evidence for observations about the baseline code (see its README)
tests/               pytest: baseline hashes, policy isolation, prequential order, metrics, recovery, settings
requirements.txt     pinned versions used for the final runs
PROTOCOL.md          frozen protocol (M6) + deviations log
```

## Run
```bash
python -m pip install -r requirements.txt
python -m pytest tests                      # 55 tests, ~10 s
python run_experiments.py --tag A --streams agrawal_abrupt sea_abrupt
python run_experiments.py --tag B --streams agrawal_gradual twod_abrupt
python run_experiments.py --tag C --streams cda_stationary
python run_elec2.py                         # Elec2, descriptive → results/elec2/
bash run_e2.sh                              # E2, 800 runs → results/e2_actmin/
bash run_e3.sh                              # E3 → results/e3_n20000/, results/e3_seeds30/
bash make_all.sh                            # all tables (1–6) and figures (1–5) from the saved runs
```
The shell scripts default to `../.venv/bin/python` (macOS/Linux); pass another interpreter as the first argument.
Every runner refuses to overwrite an existing runs file.
Quick check: `python run_experiments.py --seeds 1 --n 3000 --drift 1500 --tag smoke`.
Full protocol ≈ 25–35 min per shard on a laptop (the three shards can run in parallel).

## Notes
- The baseline is never edited. Policies change only `model.forget_counts` and `rule.class_counts` from outside.
- The models do not use `random_state`; repetitions vary the stream seed (0–9).
- Without River, streams come from the NumPy re-implementation and ADWIN from a documented fallback;
  `stream_backend` / `adwin_backend` columns record which was used. Final results should be produced with River.
- PA is run uncapped: with a binding `max_rules`, the pinned PA code deletes rules without realigning W rows.

## Results
`results/runs_all.csv` (600 runs: 5 streams × 10 seeds × 12 variants), `summary_mean*.csv`, `wilcoxon_holm.csv`
(Wilcoxon + Holm + bootstrap CIs), `table1_delta_acc.md`, `table2_mechanism.md`, `table3_control_runtime.md`,
`figures/fig1_windowed_accuracy.png`, and `elec2/` (descriptive + provenance). Final campaign: `table4_recovery.md`
(E1, recovery), `table5_actmin.md` (E2), `table6_e3.md` (E3), `figures/fig3_recovery.png`–`fig5_e3.png`.
Produced with River 0.27.0 and the repository's published configuration. **Findings, each with its number and
source table/figure: `docs/t13-status-and-gaps.md`.**

## AI use
Parts of this package (experiment code, analysis scripts) were drafted with an AI assistant and must be
reviewed, tested and understood by the team; disclose this in the paper's AI-use statement.
