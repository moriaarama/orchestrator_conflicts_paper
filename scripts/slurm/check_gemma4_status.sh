#!/bin/bash
cd "${REPO_DIR:-$HOME/orchestrator_conflicts_paper}"
echo "=== SQUEUE ==="
squeue -u $USER -o "%.10i %.15j %.8T %.10M %.20R"
echo "=== LATEST SLURM LOG ==="
latest=$(ls -t slurm.nlp-pro6000-2.*.out 2>/dev/null | head -n 1 || true)
if [ -n "$latest" ]; then
  echo "File: $latest"
  tail -n 30 "$latest"
fi
echo "=== OLMO-3 RESULTS COUNT & SAMPLE ==="
if [ -f data/runs/olmo-3-32b-think_tool.jsonl ]; then
  wc -l data/runs/olmo-3-32b-think_tool.jsonl
  $HOME/miniconda3/envs/med/bin/python -c '
import json
from collections import Counter
rows = [json.loads(l) for l in open("data/runs/olmo-3-32b-think_tool.jsonl")]
print("Total rows:", len(rows))
print("Triage:", Counter(r["parsed"]["triage"] for r in rows))
print("Tool called:", sum(1 for r in rows if r["parsed"]["tool_called"]))
print("Reasoning complete:", sum(1 for r in rows if r["reasoning_complete"]), "/", len(rows))
if rows:
    for r in rows[:3]:
        print("Sample:", r["run_id"], "triage:", r["parsed"]["triage"], "tool:", r["parsed"]["tool_call"], "trace_len:", len(r["model_reasoning_trace"]))
'
else
  echo "data/runs/olmo-3-32b-think_tool.jsonl not created yet"
fi
