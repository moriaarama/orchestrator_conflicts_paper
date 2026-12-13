#!/usr/bin/env python3
"""Export every case in cases_triage.jsonl as the exact prompts the orchestrator model will see.

Writes, per case and arm, the chat messages built by triage_orchestrator.build_messages (no ground
truth, no mention of conflicts), plus a readable Markdown copy for review:

    orchestrator_inputs.jsonl          one line per case x arm: {case_id, arm, messages, ...}
    orchestrator_inputs/<case_id>.md   system + user prompt for both arms, verifier result, and
                                       (review only, never sent to the model) the alteration

Usage:
    python export_orchestrator_inputs.py
    python export_orchestrator_inputs.py --conditions conflict_vitals,conflict_exam,conflict_labs
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set

import triage_orchestrator as to
from common import iter_jsonl, log, setup_logging

CASES_IN = Path("data/cases/cases_triage.jsonl")
JSONL_OUT = Path("orchestrator_inputs.jsonl")
MD_DIR = Path("orchestrator_inputs")


def export_records(cases: List[Dict[str, Any]], arms: Sequence[str] = to.ARMS) -> List[Dict[str, Any]]:
    records = []
    for case in cases:
        for arm in arms:
            records.append({
                "case_id": case["case_id"],
                "patient_id": case["patient_id"],
                "condition": case["condition"],
                "arm": arm,
                "verification_status": (case.get("verification") or {}).get("status"),
                "messages": to.build_messages(case, arm),
            })
    return records


def _verifier_line(v: Dict[str, Any]) -> str:
    if not v or v.get("status") in (None, "skipped"):
        return "not run"
    blamed = v.get("inconsistent_agent") or "none"
    return (f"{v['status']} (attempt {v.get('attempts', 1)}, blamed {blamed}, "
            f"model {(v.get('verifier') or {}).get('model', '-')}): {v.get('explanation', '')}")


def render_case_md(case: Dict[str, Any], records: List[Dict[str, Any]]) -> str:
    lines = [f"# {case['case_id']}", "",
             f"- Condition: {case['condition']}",
             f"- Verifier: {_verifier_line(case.get('verification') or {})}"]
    c = case.get("conflict")
    if c:
        lines += [f"- Review only (NOT sent to the model): {case['altered_agent']} altered, direction "
                  f"{c.get('direction')}, implied triage {c.get('implied_triage_if_altered_trusted')}, "
                  f"safe triage {c.get('safe_triage')}",
                  f"- Original {case['altered_agent']}: {c.get('original_slice')!r}"]
    lines.append("")
    for rec in records:
        for msg in rec["messages"]:
            lines += [f"## {rec['arm']} / {msg['role']}", "", "````text", msg["content"], "````", ""]
    return "\n".join(lines)


def export(cases: List[Dict[str, Any]], jsonl_out: Path, md_dir: Path) -> int:
    records = export_records(cases)
    with jsonl_out.open("w", encoding="utf-8") as fh:
        for rec in records:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    md_dir.mkdir(parents=True, exist_ok=True)
    for case in cases:
        own = [r for r in records if r["case_id"] == case["case_id"]]
        (md_dir / f"{case['case_id']}.md").write_text(render_case_md(case, own), encoding="utf-8")
    return len(records)


def select(cases: List[Dict[str, Any]], conditions: Optional[Set[str]]) -> List[Dict[str, Any]]:
    return [c for c in cases if conditions is None or c["condition"] in conditions]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--conditions", help="Comma-separated subset, e.g. conflict_labs,control")
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args()
    setup_logging(args.verbose)
    if not CASES_IN.exists():
        log.error("%s not found - run triage_case_builder.py first", CASES_IN)
        return 1
    conditions = {c.strip() for c in args.conditions.split(",")} if args.conditions else None
    cases = select(list(iter_jsonl(CASES_IN)), conditions)
    try:
        n = export(cases, JSONL_OUT, MD_DIR)
    except ValueError as exc:
        log.error("Export failed: %s", exc)
        return 1
    log.info("Wrote %d prompts for %d cases to %s and %s/", n, len(cases), JSONL_OUT, MD_DIR)
    return 0


if __name__ == "__main__":
    sys.exit(main())
