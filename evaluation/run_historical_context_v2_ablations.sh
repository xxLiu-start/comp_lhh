#!/usr/bin/env bash
# Common arguments/models/tasks/concurrency/budgets, separate task/run graphs.
set -euo pipefail
repo_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
run_id="${LHH_V2_RUN_ID:-v2-ablation-$(date +%Y%m%d-%H%M%S)-$$}"
output_dir="${LHH_V2_OUTPUT:-${repo_dir}/output/historical-context-v2/${run_id}}"
for group in A_original B_existing_graph C_v2_construction D_v2_active E_v2_cross_role F_full_v2; do
  mode=on
  if [[ "$group" == A_original ]]; then mode=off; fi
  bash "${repo_dir}/evaluation/run_historical_context_21.sh" "$@" \
    --historical-context "$mode" \
    --history-config "${repo_dir}/configs/historical_context_v2/${group}.toml" \
    --jobs-dir "${output_dir}/${group}" --job-name "${run_id}-${group}"
done
