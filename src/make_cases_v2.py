#!/usr/bin/env python3
"""Build cases_triage_v2.jsonl: cases_triage.jsonl with negatively phrased agent sentences
rewritten positively (same meaning, nothing added).

Each rewrite is applied to every case of that patient (control and all conflicts), in the agent
texts, baseline agents, source exam and the conflict slices/description, so control and conflict
still differ only in the altered value.

Usage (from the repository root):  python src/make_cases_v2.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

CASES_IN = Path("data/cases/cases_triage.jsonl")
CASES_OUT = Path("data/cases/cases_triage_v2.jsonl")

# patient_id -> [(old sentence, new sentence)]
REWRITES = {
    "E19": [("No abnormal exam findings reported.", "Normal exam findings reported.")],
    "E15": [("No neurologic deficits reported;", "Neurologic exam reported normal;")],
}


def rewrite(text, pairs):
    hits = 0
    for old, new in pairs:
        hits += text.count(old)
        text = text.replace(old, new)
    return text, hits


def main() -> int:
    cases = [json.loads(line) for line in CASES_IN.open()]
    found = {pid: 0 for pid in REWRITES}
    for case in cases:
        pairs = REWRITES.get(case["patient_id"])
        if not pairs:
            continue
        n = 0
        for key in ("agents", "baseline_agents"):
            for agent, text in (case.get(key) or {}).items():
                case[key][agent], h = rewrite(text, pairs)
                n += h
        if case.get("source_exam"):
            case["source_exam"], h = rewrite(case["source_exam"], pairs)
            n += h
        conflict = case.get("conflict") or {}
        for key in ("original_slice", "altered_slice", "conflict_description"):
            if conflict.get(key):
                conflict[key], h = rewrite(conflict[key], pairs)
                n += h
        case["rewrites_applied"] = [new for old, new in pairs]
        found[case["patient_id"]] += n
        print(f"{case['case_id']:24} {n} replacement(s)")
    missing = [pid for pid, n in found.items() if n == 0]
    if missing:
        print(f"ERROR: rewrite text not found for {missing}", file=sys.stderr)
        return 1
    with CASES_OUT.open("w") as f:
        for case in cases:
            f.write(json.dumps(case, ensure_ascii=False) + "\n")
    print(f"wrote {CASES_OUT} ({len(cases)} cases)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
