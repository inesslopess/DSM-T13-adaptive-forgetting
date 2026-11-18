# T13 — Drift-triggered forgetting in ENF-UnimSafe (group FP-T13)

Experiment package for the M6 protocol and M8 progress report.

## Layout
```
baseline/            unchanged ENF_UnimNeuron_Safe.py, ENF_UnimNeuron_PA.py + manifest.json (SHA-256)
t13/streams.py       Agrawal (River functions 0→1, abrupt/gradual), SEA (θ 8→7), 2-D stream; River if installed
t13/core.py          baseline hash check, SAFE_CONFIG, forgetting policies, oracle/ADWIN triggers, prequential runner
t13/metrics.py       frozen metric definitions (windowed accuracy, drop, recovery, gate, diagnostics)
run_experiments.py   streams × seeds × variants → results/runs_<tag>.csv, rolling_*.csv, manifest_<tag>.json
analyse.py           summary tables, paired Wilcoxon + Holm, figures → results/
PROTOCOL.md          frozen protocol (M6) + deviations log
```

## Run
```bash
python -m pip install numpy pandas scipy matplotlib river
python run_experiments.py --tag A --streams agrawal_abrupt sea_abrupt
python run_experiments.py --tag B --streams agrawal_gradual twod_abrupt
python analyse.py
```
Quick check: `python run_experiments.py --seeds 1 --n 3000 --drift 1500 --tag smoke`.
Full protocol ≈ 25 min per shard on a laptop (two shards can run in parallel).

## Notes
- The baseline is never edited. Policies change only `model.forget_counts` and `rule.class_counts` from outside.
- The models do not use `random_state`; repetitions vary the stream seed (0–9).
- Without River, streams come from the NumPy re-implementation and ADWIN from a documented fallback;
  `stream_backend` / `adwin_backend` columns record which was used. Final results should be produced with River.
- PA is run uncapped: with a binding `max_rules`, the pinned PA code deletes rules without realigning W rows.

## Preliminary results (M8)
`results/runs_all.csv` (480 runs), `summary_mean*.csv`, `wilcoxon_holm.csv`, `figures/fig1_windowed_accuracy.png`
(made by `make_figure.py`). Produced without River (NumPy stream generators, fallback ADWIN) and with the pinned
model defaults + max_rules=5 — re-run with River and the repository's published configuration for the paper.

## AI use
Parts of this package (experiment code, analysis scripts) were drafted with an AI assistant and must be
reviewed, tested and understood by the team; disclose this in the paper's AI-use statement.
