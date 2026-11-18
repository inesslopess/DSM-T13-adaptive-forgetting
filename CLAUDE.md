# CLAUDE.md — group FP-T13 (Data Stream Mining, NOVA IMS)

Topic T13 — Adaptive Forgetting After Drift, on the UnimNeuron-EvolvingNF baseline.
Research question: can a drift-triggered forgetting policy shorten ENF-UnimSafe's recovery after concept drift,
compared with the published fixed `forget_counts = 0.99`, without lowering stable-period accuracy? If not, what limits recovery?

## Where things are
- Repo root = upstream clone (pdecampossouza/UnimNeuron-EvolvingNF). Our work lives in `t13/`.
- Remotes: `origin` = team repo github.com/inesslopess/DSM-T13-adaptive-forgetting (private);
  `upstream` = professor's repo (push disabled). Single branch `main` (upstream history + our commits).
- Read first: `t13/PROTOCOL.md` (frozen M6 protocol), `t13/docs/t13-status-and-gaps.md` (findings + open gaps = task list),
  `t13/docs/baseline-code-audit.md` (what the baseline code really does), `t13/HANDOFF_PROMPT.md` (task order).
- Code: `t13/t13/{core,metrics,streams}.py`, `t13/run_experiments.py`, `t13/analyse.py`, `t13/make_figure.py`.
- Python: always `.venv\Scripts\python.exe` (venv at repo root, Python 3.13). Run scripts from `t13/`.

## Hard rules
- NEVER edit `ENF_UnimNeuron_Safe.py` / `ENF_UnimNeuron_PA.py` (root or `t13/baseline/`). Policies act from outside,
  only via `model.forget_counts` and each rule's `class_counts`. `t13/baseline/manifest.json` holds SHA-256 hashes
  (root copies differ only by CRLF from git autocrlf; their git blob SHAs match the manifest).
- Prequential test-then-train: predict → evaluate → learn. No future information (scaler fitted on warm-up only).
- Identical stream for every variant of a (stream, seed); repetitions vary the stream seed 0–9 (models ignore random_state).
- Report mean ± std over seeds, paired Wilcoxon + Holm, and effect sizes.
- PA runs uncapped (its max_rules deletion misaligns W rows).
- PROTOCOL.md is frozen: any change goes in its "Deviations log" with date and reason — never silently.

## How to work with me (Inês)
- I must explain every line in an oral defence: explain each change and why, in plain terms.
- Do the tasks in order and stop to show results after each one.
- Small commits with clear messages (history is assessed individually). Don't push without asking.
- Code was partly AI-drafted; this is disclosed in our AI-use statement.
- Deadline: M8 report Fri 27 Nov 2026 23:59.
