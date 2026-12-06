#!/usr/bin/env bash
# E2: act_min_update sweep (PROTOCOL 4 and 6 Dec). 5 act values x 4 streams x 4 variants x 10 seeds = 800 runs.
# One shard per (act value, stream), PARALLEL shards at a time. Run from t13/:  bash run_e2.sh [python] [parallel]
set -euo pipefail
PY=${1:-../.venv/bin/python}
PARALLEL=${2:-10}
OUT=results/e2_actmin
mkdir -p "$OUT/logs"
for act in 0.3 0.5 0.7 0.8 0.9; do
  for s in agrawal_abrupt agrawal_gradual sea_abrupt twod_abrupt; do
    echo "$act $s"
  done
done | xargs -P "$PARALLEL" -L 1 bash -c '
  "$0" run_experiments.py --act-min-update "$1" --streams "$2" \
    --variants S5_base_0.99 S5_oracle_reset S5_oracle_2st S5_adwin_reset \
    --out '"$OUT"' --tag "act$1_$2" > '"$OUT"'/logs/act$1_$2.log 2>&1 && echo "done act=$1 $2" || echo "FAILED act=$1 $2"
' "$PY"
