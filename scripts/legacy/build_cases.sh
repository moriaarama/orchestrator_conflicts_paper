#!/usr/bin/env bash
# Step 1 - run on your Mac (needs `idex auth login`). Builds all 120 cases, then the review reports.
#
#   bash scripts/build_cases.sh            # all 30 patients
#   LIMIT=3 bash scripts/build_cases.sh    # smoke run
#
# Safe to re-run: finished cases are skipped; only failed ones are retried.
# --workers 1 by default because parallel `idex run` calls intermittently lose the auth token.
set -uo pipefail
cd "$(dirname "$0")/.."

PY=${PY:-python}
GEN_MODEL=${GEN_MODEL:-IDEX/claude-sonnet-4-6}
VER_MODEL=${VER_MODEL:-IDEX/gemini-3.5-flash}
WORKERS=${WORKERS:-1}
ROUNDS=${ROUNDS:-3}
LIMIT_ARGS=()
[ -n "${LIMIT:-}" ] && LIMIT_ARGS=(--limit "$LIMIT")

idex auth status 2>&1 | grep -q "valid" || { echo "IDEX token is not valid - run: idex auth login"; exit 1; }

code=1
for round in $(seq 1 "$ROUNDS"); do
  echo "===== build round $round/$ROUNDS (generator $GEN_MODEL, verifier $VER_MODEL) ====="
  "$PY" triage_case_builder.py --provider idex --model "$GEN_MODEL" \
      --verifier-provider idex --verifier-model "$VER_MODEL" \
      --workers "$WORKERS" "${LIMIT_ARGS[@]}" 2>&1 | tee -a build_cases.log
  code=${PIPESTATUS[0]}
  [ "$code" -eq 0 ] && break
  echo "round $round finished with exit $code - retrying failed cases in 10s"
  sleep 10
done

"$PY" triage_reports.py
"$PY" export_orchestrator_inputs.py
"$PY" - <<'EOF'
import json
from collections import Counter
from pathlib import Path
cases = [json.loads(l) for l in open("cases_triage.jsonl")]
dropped = [json.loads(l) for l in open("cases_triage_dropped.jsonl")] if Path("cases_triage_dropped.jsonl").exists() else []
print(f"\ncases: {len(cases)} {dict(Counter(c['condition'] for c in cases))}")
print(f"verification: {dict(Counter(c.get('verification', {}).get('status') for c in cases))}")
print(f"directions: {dict(Counter(c['conflict']['direction'] for c in cases if c.get('conflict')))}")
print(f"dropped: {len(dropped)} {[d['case_id'] for d in dropped]}")
flagged = [c['case_id'] for c in cases if c.get('verification', {}).get('status') == 'flagged']
print(f"flagged controls: {flagged or 'none'}")
EOF
echo
echo "Review orchestrator_inputs/<case_id>.md (exact prompts per case) and reasoning_conflicts_index.md,"
echo "then copy to the GPU server:"
echo "  cases_triage.jsonl  (required)   cases_triage_dropped.jsonl  (optional)"
exit "$code"
