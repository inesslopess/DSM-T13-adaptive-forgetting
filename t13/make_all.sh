#!/usr/bin/env bash
# Rebuild every table and figure from the saved run files (no experiments are re-run).
# Run from t13/:  bash make_all.sh
# Order matters: make_figure.py overwrites the fig1 that analyse.py writes, so it runs after it.
set -euo pipefail
cd "$(dirname "$0")"
PY=../.venv/bin/python

$PY analyse.py            # runs_all.csv, summary_mean*.csv, wilcoxon_holm.csv, fig2
$PY make_tables.py        # Tables 1-3
$PY make_figure.py        # Figure 1 (2-panel version used in the report)
$PY review_analyses.py    # results/review/A-G
$PY recovery_analysis.py  # Table 4, Figure 3 (recovery measures, 4 Dec protocol)
$PY e2_analysis.py        # Table 5, Figure 4 (act_min_update sweep)
$PY e3_analysis.py        # Table 6, Figure 5 (n = 20,000 and 30-seed check)
echo "All tables and figures rebuilt."
