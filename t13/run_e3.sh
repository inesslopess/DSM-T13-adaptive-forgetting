#!/usr/bin/env bash
# E3 (PROTOCOL 4 and 6 Dec). Run from t13/:  bash run_e3.sh [python] [parallel]
#  - n = 20,000, drift 10,000, seeds 0-9: agrawal_abrupt (5 five-rule variants) and twod_abrupt (SU base,
#    SU oracle reset, PA); one shard per (scenario, seed)            -> results/e3_n20000/
#  - n = 5,000, agrawal_abrupt, S5 base vs. oracle reset, seeds 0-39 (0-9 = reproduction check,
#    10-39 = confirmatory); one shard per 10 seeds                    -> results/e3_seeds30/
set -euo pipefail
PY=${1:-../.venv/bin/python}
PARALLEL=${2:-10}
mkdir -p results/e3_n20000/logs results/e3_seeds30/logs
{
  for seed in $(seq 0 9); do
    echo "results/e3_n20000 agrawal_abrupt $seed 1 20000 10000 agr_s$seed S5_base_0.99 S5_oracle_reset S5_adwin_reset S5_adwin_2st S5_fixed_0.95"
    echo "results/e3_n20000 twod_abrupt $seed 1 20000 10000 twod_s$seed SU_base_0.99 SU_oracle_reset PA_uncapped"
  done
  for start in 0 10 20 30; do
    echo "results/e3_seeds30 agrawal_abrupt $start 10 5000 2500 seeds$start S5_base_0.99 S5_oracle_reset"
  done
} | xargs -P "$PARALLEL" -L 1 bash -c '
  out=$1; stream=$2; start=$3; nseeds=$4; n=$5; drift=$6; tag=$7; shift 7
  "$0" run_experiments.py --out "$out" --streams "$stream" --seed-start "$start" --seeds "$nseeds" \
    --n "$n" --drift "$drift" --tag "$tag" --variants "$@" > "$out/logs/$tag.log" 2>&1 \
    && echo "done $out $tag" || echo "FAILED $out $tag"
' "$PY"
