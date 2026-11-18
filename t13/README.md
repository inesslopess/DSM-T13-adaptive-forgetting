# T13 — Drift-triggered forgetting in ENF-UnimSafe (group FP-T13)

Experiment package for the M6 protocol and M8 progress report.

## Layout
```
baseline/            unchanged ENF_UnimNeuron_Safe.py, ENF_UnimNeuron_PA.py + manifest.json (SHA-256)
t13/streams.py       Agrawal (River functions 0→1, abrupt/gradual), SEA (θ 8→7), 2-D stream, stationary control
                     (paper's ConceptDrift_Agrawal); River if installed
t13/core.py          baseline hash check, SAFE_CONFIG, forgetting policies, oracle/ADWIN triggers, prequential runner
t13/metrics.py       frozen metric definitions (windowed accuracy, drop, recovery, gate, diagnostics, stability)
run_experiments.py   streams × seeds × variants → results/runs_<tag>.csv, rolling_*.csv, manifest_<tag>.json
analyse.py           summary tables, paired Wilcoxon + Holm + bootstrap effect sizes, figures → results/
make_tables.py       Tables 1–3 of the M8 report → results/table*.{csv,md}
make_figure.py       Figure 1 of the M8 report → results/figures/fig1_windowed_accuracy.png
tests/               pytest: baseline hashes, policy isolation, prequential order, metrics
requirements.txt     pinned versions used for the final runs
PROTOCOL.md          frozen protocol (M6) + deviations log
```

## Run
```bash
python -m pip install -r requirements.txt
python -m pytest tests                      # ~30 s
python run_experiments.py --tag A --streams agrawal_abrupt sea_abrupt
python run_experiments.py --tag B --streams agrawal_gradual twod_abrupt
python run_experiments.py --tag C --streams cda_stationary
python analyse.py && python make_tables.py && python make_figure.py
python run_elec2.py                         # Elec2, descriptive → results/elec2/
```
Quick check: `python run_experiments.py --seeds 1 --n 3000 --drift 1500 --tag smoke`.
Full protocol ≈ 25–35 min per shard on a laptop (the three shards can run in parallel).

## Notes
- The baseline is never edited. Policies change only `model.forget_counts` and `rule.class_counts` from outside.
- The models do not use `random_state`; repetitions vary the stream seed (0–9).
- Without River, streams come from the NumPy re-implementation and ADWIN from a documented fallback;
  `stream_backend` / `adwin_backend` columns record which was used. Final results should be produced with River.
- PA is run uncapped: with a binding `max_rules`, the pinned PA code deletes rules without realigning W rows.

## Results (M8)
`results/runs_all.csv` (600 runs: 5 streams × 10 seeds × 12 variants), `summary_mean*.csv`, `wilcoxon_holm.csv`
(Wilcoxon + Holm + bootstrap CIs), `table1_delta_acc.md`, `table2_mechanism.md`, `table3_control_runtime.md`,
`figures/fig1_windowed_accuracy.png`, and `elec2/` (descriptive + provenance). Produced with River 0.27.0 and the
repository's published configuration; see `docs/t13-status-and-gaps.md` for the findings.

## AI use
Parts of this package (experiment code, analysis scripts) were drafted with an AI assistant and must be
reviewed, tested and understood by the team; disclose this in the paper's AI-use statement.
