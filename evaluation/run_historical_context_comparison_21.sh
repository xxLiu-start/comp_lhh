#!/usr/bin/env bash
# Sequential paired evaluation: original LHH first, then graph-enabled LHH.
set -euo pipefail
repo_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
run_id="${LHH_COMPARISON_RUN_ID:-comparison-$(date +%Y%m%d-%H%M%S)-$$}"
output_dir="${LHH_COMPARISON_OUTPUT:-${repo_dir}/output/historical-context-comparison-21/${run_id}}"
runner="${repo_dir}/evaluation/run_historical_context_21.sh"

bash "$runner" "$@" \
  --historical-context off \
  --jobs-dir "${output_dir}/original" \
  --job-name "${run_id}-original"

bash "$runner" "$@" \
  --historical-context on \
  --jobs-dir "${output_dir}/graph" \
  --job-name "${run_id}-graph"
