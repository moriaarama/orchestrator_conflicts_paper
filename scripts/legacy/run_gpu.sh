#!/usr/bin/env bash
# Step 2 - run on the GPU server, AFTER cases_triage.jsonl has been built and copied there.
#
#   bash scripts/run_gpu.sh              # smoke: 1 case/arm/sample per condition on 3 patients, then full run
#   SMOKE_ONLY=1 bash scripts/run_gpu.sh # stop after the smoke check
#   TP=2 bash scripts/run_gpu.sh         # tensor parallel over 2 GPUs
#
# Writes orchestrator_results.jsonl (resumable). Copy it back to the Mac for the judge + stats.
set -uo pipefail
cd "$(dirname "$0")/.."

MODEL=${MODEL:-Qwen/Qwen3.8-27B}
TP=${TP:-$(nvidia-smi -L 2>/dev/null | wc -l | tr -d ' ')}
[ "${TP:-0}" -ge 1 ] || TP=1
MAX_NEW=${MAX_NEW:-32768}
MAX_LEN=${MAX_LEN:-40960}
VENV=${VENV:-.venv-gpu}

echo "===== environment ====="
nvidia-smi --query-gpu=name,memory.total,memory.used --format=csv || { echo "no NVIDIA GPU visible"; exit 1; }
[ -s cases_triage.jsonl ] || { echo "cases_triage.jsonl missing - build it on the Mac and copy it here first"; exit 1; }
echo "cases: $(wc -l < cases_triage.jsonl) | model: $MODEL | tensor-parallel: $TP"

if [ ! -d "$VENV" ]; then
  python3 -m venv "$VENV"
  "$VENV/bin/pip" install -q --upgrade pip
  "$VENV/bin/pip" install -q -r requirements.txt
fi
PY="$VENV/bin/python"
"$PY" -c "import vllm, transformers; print('vllm', vllm.__version__, '| transformers', transformers.__version__)" || exit 1

echo "===== offline tests ====="
"$PY" -m pytest -q tests/ 2>&1 | tail -3

echo "===== prompt check (no GPU) ====="
FIRST=$("$PY" -c "import json; print(next(json.loads(l)['case_id'] for l in open('cases_triage.jsonl') if 'conflict' in json.loads(l)['condition']))")
"$PY" triage_orchestrator.py --dry-run "$FIRST" | head -60

COMMON=(--model "$MODEL" --tensor-parallel-size "$TP" --max-new-tokens "$MAX_NEW" --max-model-len "$MAX_LEN")

echo "===== smoke: 3 patients, 1 sample per arm ====="
"$PY" triage_orchestrator.py "${COMMON[@]}" --limit 3 --samples 1 2>&1 | tee -a run_gpu.log
smoke=${PIPESTATUS[0]}
[ "$smoke" -eq 0 ] || { echo "smoke run failed (exit $smoke) - see run_gpu.log"; exit "$smoke"; }
"$PY" - <<'EOF'
import json
rows = [json.loads(l) for l in open("orchestrator_results.jsonl")]
for r in rows[:4]:
    print(f"{r['run_id']:45} triage={r['parsed']['triage']} parse_ok={r['parsed']['parse_ok']} "
          f"trace_chars={len(r['model_reasoning_trace'])} finish={r['finish_reason']}")
bad = [r['run_id'] for r in rows if not r['parsed']['parse_ok'] or not r['reasoning_complete']]
print(f"smoke runs: {len(rows)}, parse/truncation problems: {len(bad)} {bad[:5]}")
EOF
[ -n "${SMOKE_ONLY:-}" ] && { echo "SMOKE_ONLY set - stopping"; exit 0; }

echo "===== full run: all cases x 2 arms x 3 samples (resumes past the smoke runs) ====="
"$PY" triage_orchestrator.py "${COMMON[@]}" 2>&1 | tee -a run_gpu.log
code=${PIPESTATUS[0]}
echo "exit $code. Copy orchestrator_results.jsonl (and run_gpu.log) back to the Mac."
exit "$code"
