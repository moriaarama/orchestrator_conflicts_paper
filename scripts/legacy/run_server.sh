#!/usr/bin/env bash
# Runs on the GPU server, inside the unpacked gpu_bundle folder (built on the Mac by make_gpu_bundle.py).
#
#   bash run_server.sh smoke   # 3 patients, 1 sample per arm: checks the model loads and the output parses
#   bash run_server.sh full    # every case x 2 prompt arms x 3 samples (resumes; safe to re-run)
#
# Python environment (first match wins):
#   * an ACTIVE conda env (conda activate <name>)  -> uses that env's python; installs requirements-gpu.txt into
#     it if vllm / transformers / tqdm are missing (set INSTALL=0 to only check and not install)
#   * VENV=system                                  -> the python3 on PATH, nothing is created
#   * otherwise                                    -> a virtualenv in .venv-gpu (created and filled on first run)
#
# Other environment variables (all optional):
#   MODEL=Qwen/Qwen3.8-27B   TP=<gpus, default: all visible>   MAX_NEW=32768   MAX_LEN=40960
#
# Long runs: start inside tmux, or with  nohup bash run_server.sh full > run_server.out 2>&1 &
set -uo pipefail
cd "$(dirname "$0")"

MODE=${1:-smoke}
case "$MODE" in
  smoke|full) ;;
  *) echo "usage: bash run_server.sh smoke|full"; exit 2 ;;
esac

MODEL=${MODEL:-Qwen/Qwen3.8-27B}
TP=${TP:-$(nvidia-smi -L 2>/dev/null | wc -l | tr -d ' ')}
[ "${TP:-0}" -ge 1 ] || TP=1
MAX_NEW=${MAX_NEW:-32768}
MAX_LEN=${MAX_LEN:-40960}
INSTALL=${INSTALL:-1}
VENV=${VENV:-}
if [ -z "$VENV" ]; then
  if [ -n "${CONDA_PREFIX:-}" ]; then VENV=conda; else VENV=.venv-gpu; fi
fi

echo "===== environment ====="
nvidia-smi --query-gpu=name,memory.total,memory.used --format=csv || { echo "no NVIDIA GPU visible"; exit 1; }
[ -s cases_triage.jsonl ] || { echo "cases_triage.jsonl is missing in $(pwd)"; exit 1; }
echo "mode: $MODE | cases: $(wc -l < cases_triage.jsonl) | model: $MODEL | tensor-parallel: $TP"

case "$VENV" in
  conda)
    PY="$CONDA_PREFIX/bin/python"
    [ -x "$PY" ] || { echo "no python in the conda env $CONDA_PREFIX"; exit 1; }
    echo "python: conda env $CONDA_PREFIX ($("$PY" --version 2>&1))"
    ;;
  system)
    PY=python3
    echo "python: $(command -v python3) ($(python3 --version 2>&1))"
    ;;
  *)
    if [ ! -d "$VENV" ]; then
      python3 -m venv "$VENV" || { echo "could not create the virtualenv $VENV"; exit 1; }
      "$VENV/bin/pip" install -q --upgrade pip
      "$VENV/bin/pip" install -q -r requirements-gpu.txt || { echo "pip install failed"; exit 1; }
    fi
    PY="$VENV/bin/python"
    echo "python: virtualenv $VENV"
    ;;
esac

CHECK="import vllm, transformers, tqdm; print('vllm', vllm.__version__, '| transformers', transformers.__version__)"
if ! "$PY" -c "$CHECK" >/dev/null 2>&1; then
  if [ "$INSTALL" = "1" ]; then
    echo "vllm / transformers / tqdm are missing for $PY - installing requirements-gpu.txt (this can take several minutes)"
    "$PY" -m pip install -r requirements-gpu.txt || { echo "pip install failed - see the messages above"; exit 1; }
  else
    echo "vllm / transformers / tqdm are missing for $PY and INSTALL=0: run  $PY -m pip install -r requirements-gpu.txt"
    exit 1
  fi
fi
"$PY" -c "$CHECK" || { echo "vllm / transformers / tqdm still cannot be imported by $PY"; exit 1; }

echo "===== prompt check (no GPU needed) ====="
FIRST=$("$PY" -c "import json; print(next(json.loads(l)['case_id'] for l in open('cases_triage.jsonl') if 'conflict' in json.loads(l)['condition']))")
"$PY" triage_orchestrator.py --dry-run "$FIRST" | head -60

COMMON=(--model "$MODEL" --tensor-parallel-size "$TP" --max-new-tokens "$MAX_NEW" --max-model-len "$MAX_LEN")

report() {
  "$PY" - <<'EOF'
import json
rows = [json.loads(l) for l in open("orchestrator_results.jsonl")]
for r in rows[:4]:
    print(f"{r['run_id']:45} triage={r['parsed']['triage']} parse_ok={r['parsed']['parse_ok']} "
          f"trace_chars={len(r['model_reasoning_trace'])} finish={r['finish_reason']}")
bad = [r['run_id'] for r in rows if not r['parsed']['parse_ok'] or not r['reasoning_complete']]
print(f"runs saved: {len(rows)}, parse/truncation problems: {len(bad)} {bad[:5]}")
EOF
}

if [ "$MODE" = "smoke" ]; then
  echo "===== smoke: 3 patients, 1 sample per arm ====="
  "$PY" triage_orchestrator.py "${COMMON[@]}" --limit 3 --samples 1 2>&1 | tee -a run_server.log
  code=${PIPESTATUS[0]}
  [ "$code" -eq 0 ] || { echo "smoke run failed (exit $code) - see run_server.log"; exit "$code"; }
  report
  echo "Smoke finished. If 'parse/truncation problems' is 0, start the full run:  bash run_server.sh full"
  exit 0
fi

echo "===== full run: all cases x 2 arms x 3 samples (skips runs that already exist) ====="
"$PY" triage_orchestrator.py "${COMMON[@]}" 2>&1 | tee -a run_server.log
code=${PIPESTATUS[0]}
report
echo "exit $code. Copy orchestrator_results.jsonl and run_server.log back to the Mac."
exit "$code"
