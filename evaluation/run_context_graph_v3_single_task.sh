#!/usr/bin/env bash
set -euo pipefail
repo_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
task="${LHH_V4_SMOKE_TASK:-${LHH_V3_SMOKE_TASK:-portfolio-optimization}}"
if [[ "$task" == */* || "$task" == "." || "$task" == ".." || -z "$task" ]]; then
  echo "LHH_V4_SMOKE_TASK must be a task name, not a path" >&2
  exit 2
fi
task_file="$(mktemp)"
trap 'rm -f "$task_file"' EXIT
printf '%s\n' "$task" > "$task_file"
jobs_dir="${LHH_V4_SMOKE_OUTPUT:-${LHH_V3_SMOKE_OUTPUT:-${repo_dir}/output/context-graph-v4-single}}"
bash "${repo_dir}/evaluation/run_historical_context_21.sh" "$@" \
  --historical-context on \
  --history-config "${repo_dir}/configs/historical_context.toml" \
  --task-file "$task_file" \
  --jobs-dir "$jobs_dir" \
  --job-name "context-graph-v4-${task}-$(date +%Y%m%d-%H%M%S)" \
  --graph-time-accounting exclude
