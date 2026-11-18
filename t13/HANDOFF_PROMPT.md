I'm a member of group FP-T13 (Data Stream Mining, NOVA IMS, Prof. Paulo Souza). Our project is topic T13 — Adaptive Forgetting After Drift — on the UnimNeuron-EvolvingNF baseline (github.com/pdecampossouza/UnimNeuron-EvolvingNF). This repository is our team's clone. Help me continue the project; I'll need to explain every line in an oral defence, so explain what you change and why.

## Research question (from our M5 proposal, approved)
Can a drift-triggered forgetting policy shorten ENF-UnimSafe's recovery after concept drift, compared with the published fixed forgetting factor (forget_counts = 0.99), without lowering accuracy during stable periods? If it cannot, what limits recovery?

## Read first
1. `t13/PROTOCOL.md` — our frozen experimental protocol (M6). Do not change it silently: any change goes in its "Deviations log" with a date and reason.
2. `t13/docs/t13-status-and-gaps.md` — findings so far and the list of open gaps (this is the task list).
3. `t13/docs/baseline-code-audit.md` — what ENF_UnimNeuron_Safe.py / _PA.py actually do (differs from the paper in places).
4. `t13/README.md`, then `t13/t13/core.py`, `t13/t13/metrics.py`, `t13/t13/streams.py`, `t13/run_experiments.py`, `t13/analyse.py`.
5. The repository's own `README.md`, `exp_sota_comparison.py` and `exp_ablation.py` (they hold the published configuration).

## Hard rules (course requirements)
- Never edit the baseline files `ENF_UnimNeuron_Safe.py` / `ENF_UnimNeuron_PA.py`. Policies act from outside (only `model.forget_counts` and each rule's `class_counts`). `t13/baseline/` holds hash-checked copies.
- Prequential test-then-train: predict, then evaluate, then learn. No future information (the scaler is fitted on the warm-up only).
- Every variant sees the identical stream for a given (stream, seed). Repetitions vary the stream seed (0–9), because the models ignore random_state.
- Report variability (mean ± std over seeds), paired Wilcoxon with Holm correction, plus effect sizes.
- Run PA uncapped (its max_rules deletion misaligns the W rows).

## Tasks, in order (stop and show me results after each)
1. Find the published Safe configuration in the repo's experiment scripts; compare it with `SAFE_CONFIG` in `t13/t13/core.py`; tell me the differences before changing anything. Also check whether `drift_sensitivity` is used anywhere (M5 check ii) and whether the paper's ConceptDrift_Agrawal stream has a real concept change (M5 check i).
2. Set up the environment (`pip install numpy pandas scipy matplotlib river`), write `requirements.txt`, and add `tests/` with basic tests: the baseline hash check, that the reset/two-state policies change only forget_counts/class_counts at the right times, and that prediction happens before learning.
3. Add the missing T13 metric — rule/class-probability stability during the stable period (e.g. mean change of each rule's class probabilities between checkpoints) — and effect sizes (median paired difference + bootstrap 95% CI) in `analyse.py`. Log both in PROTOCOL.md.
4. Re-run the full protocol with River (two shards: `--tag A --streams agrawal_abrupt sea_abrupt`, `--tag B --streams agrawal_gradual twod_abrupt`), then `python analyse.py` and `python make_figure.py`. Confirm `stream_backend`/`adwin_backend` say river.
5. Compare the new numbers with the findings in `t13-status-and-gaps.md` and tell me what changed. Then produce updated Table 1 (Δ post-drift / Δ stable accuracy vs baseline per stream, * = Holm p<0.05), Table 2 (majority rate, Safe accuracy, agreement with the EW-majority predictor, activation entropy, purity, gate passes) and Figure 1 so I can update the M8 report.
6. Later: add Elec2 (descriptive, with data provenance) and organise the repo toward the guide's layout (src/baseline, src/proposed, experiments/configs, results/, tests/).

Work in small commits with clear messages (our repository history counts for individual assessment). Code in this folder was drafted with an AI assistant; we disclose that in our AI-use statement.
