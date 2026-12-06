#!/usr/bin/env bash
# Rebuild every table and figure from the saved run files (no experiments are re-run).
# Run from t13/:  bash make_all.sh
# Order matters: make_figure.py overwrites the fig1 that analyse.py writes, so it runs after it;
# make_tables.py reads the outputs of every other script, so it runs last.
# Not run here because it replays the model (about a minute): rule_weights_check.py, which writes
# results/review/H_rule_weights.csv for make_tables.py (post-hoc diagnostic, PROTOCOL 6 Dec).
set -euo pipefail
cd "$(dirname "$0")"
PY=../.venv/bin/python

$PY analyse.py            # runs_all.csv, summary_mean*.csv, wilcoxon_holm.csv, fig2
$PY make_figure.py        # Figure 1 (2-panel version used in the report)
$PY review_analyses.py    # results/review/A-G
$PY recovery_analysis.py  # Table 4, Figure 3 (recovery measures, 4 Dec protocol)
$PY e2_analysis.py        # Table 5, Figure 4 (act_min_update sweep)
$PY e3_analysis.py        # Table 6, Figure 5 (n = 20,000 and 30-seed check)
for f in supplementary/S[12346]_*.py; do $PY "$f" > /dev/null; done   # appendix evidence -> results/supplementary/
$PY make_tables.py        # Tables 1-3 + every paper table and number (paper/tables/); needs all of the above
echo "All tables and figures rebuilt."
