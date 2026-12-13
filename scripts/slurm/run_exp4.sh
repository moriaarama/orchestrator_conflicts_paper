#!/bin/bash
set -euo pipefail
cd "${REPO_DIR:-$HOME/orchestrator_conflicts_paper}"
rm -rf Users
source ~/miniconda3/etc/profile.d/conda.sh
conda activate med
python src/triage_orchestrator.py --dry-run E1-control --arms tool_neutral > /dev/null
sbatch run.bash --arms tool_neutral --out data/runs/qwen3.8-27b_tool-neutral.jsonl
squeue -u $USER
