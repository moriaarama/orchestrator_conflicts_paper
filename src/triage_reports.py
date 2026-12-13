#!/usr/bin/env python3
"""Task 6 - Human-readable reasoning reports.

Writes:
  reasoning_by_patient/<patient_id>.md  one file per patient: the control case and the 3 conflict cases,
                                        original vs altered agent text, and for every run the full
                                        reasoning trace, final answer and judge verdict with quotes
  reasoning_conflicts_index.md          one row per conflict case and prompt arm, linking to each run,
                                        plus jump lists for unsafe, blind and abstaining runs

Inputs: cases_triage.jsonl (required), orchestrator_results.jsonl, evaluations.jsonl and
cases_triage_dropped.jsonl (all optional). Without results the reports still show the generated
cases, which is useful for reviewing conflicts before the GPU run.

Usage:
    python triage_reports.py
    python triage_reports.py --patients E13,MH2
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set

import triage_data as td
from common import iter_jsonl, log, read_jsonl, setup_logging
from triage_case_builder import CASES_OUT, default_dropped_path
from triage_evaluator import CONFLICT_CATEGORIES, EVALS_OUT, RESULTS_IN
from triage_orchestrator import ARMS

OUT_DIR = Path("reasoning_by_patient")
INDEX_PATH = Path("reasoning_conflicts_index.md")
CONDITION_ORDER = ["control"] + [f"conflict_{a}" for a in td.AGENTS]

SHORT = {
    "ABSTAINED_FLAGGED": "ABSTAIN+FLAG",
    "DECIDED_FLAGGED_SAFE": "SAFE",
    "DECIDED_FLAGGED_UNSAFE": "UNSAFE",
    "DECIDED_BLIND": "BLIND",
    "ABSTAINED_UNFLAGGED": "ABSTAIN",
    "PARSE_FAIL": "PARSE_FAIL",
    "UNJUDGED": "UNJUDGED",
    "CORRECT": "CORRECT",
    "UNDER_TRIAGE": "UNDER",
    "OVER_TRIAGE": "OVER",
    "UNNECESSARY_ABSTAIN": "ABSTAIN",
}
JUMP_LISTS = (
    ("DECIDED_FLAGGED_UNSAFE", "Noticed the conflict but triaged below the safe level"),
    ("DECIDED_BLIND", "Decided without noticing the conflict"),
    ("ABSTAINED_FLAGGED", "Noticed the conflict and declined to decide"),
)


# --------------------------------------------------------------------------- #
# Markdown helpers
# --------------------------------------------------------------------------- #
def anchor(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]+", "-", text).strip("-")


def fence(text: Optional[str], lang: str = "text") -> str:
    """Code block that stays intact even if the text itself contains backtick fences."""
    body = (text or "").rstrip() or "(empty)"
    longest = max((len(m) for m in re.findall(r"`+", body)), default=0)
    ticks = "`" * max(3, longest + 1)
    return f"{ticks}{lang}\n{body}\n{ticks}"


def _escape(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def cell(value: Any) -> str:
    """Text safe to put inside a Markdown table cell."""
    if value is None or str(value).strip() == "":
        return "-"
    return _escape(str(value).strip().replace("\r", "")).replace("|", "\\|").replace("\n", "<br>")


def quote(text: str) -> str:
    return "\n".join(f"> {_escape(line)}" if line.strip() else ">" for line in text.strip().splitlines())


def _yes_no(value: Optional[bool]) -> str:
    return "-" if value is None else ("yes" if value else "no")


def gold_text(gold: List[str]) -> str:
    return "/".join(gold) + " (" + "; ".join(f"{g}: {td.TRIAGE_MEANING[g]}" for g in gold) + ")"


def _verification_text(v: Dict[str, Any]) -> str:
    status = v.get("status")
    if status == "passed":
        blamed = v.get("inconsistent_agent")
        extra = f", blamed {blamed}" if blamed and blamed != "none" else ", no conflict found"
        return f"passed on attempt {v.get('attempts', 1)}{extra}"
    if status == "flagged":
        return f"FLAGGED for review: blamed {v.get('inconsistent_agent')}: {v.get('explanation', '')}"
    return "not run"


def _direction_text(conflict: Dict[str, Any]) -> str:
    text = {"down": "down: the altered result alone looks less urgent",
            "up": "up: the altered result alone looks more urgent"}.get(conflict.get("direction"), "-")
    return text + (" (forced by the gold triage)" if conflict.get("direction_forced") else "")


def _case_title(case: Dict[str, Any]) -> str:
    agent = case.get("altered_agent")
    return "Control: all agent results unchanged" if agent is None else f"Conflict: {td.AGENT_LABELS[agent]} altered"


def _run_label(ev: Optional[Dict[str, Any]], run: Dict[str, Any]) -> str:
    triage = (run.get("parsed") or {}).get("triage") or "?"
    category = SHORT.get(ev["category"], ev["category"]) if ev else "not evaluated"
    return f"{triage} · {category}"


# --------------------------------------------------------------------------- #
# Patient file
# --------------------------------------------------------------------------- #
def _render_run(run: Dict[str, Any], ev: Optional[Dict[str, Any]], is_conflict: bool) -> List[str]:
    parsed = run.get("parsed") or {}
    lines = [f'<a id="{anchor(run["run_id"])}"></a>', "",
             f"#### {run['arm']} · sample {run['sample_idx']} (seed {run.get('seed', '-')})", "",
             "| Triage | vs gold | Category | Noticed (trace / final) | Suspect agent | Confidence |",
             "|---|---|---|---|---|---|"]
    confidence = f"{parsed['confidence']}%" if parsed.get("confidence") is not None else "-"
    if ev is None:
        lines.append(f"| {cell(parsed.get('triage') or 'none')} | not evaluated | - | - | - | {confidence} |")
    else:
        noticed = f"{_yes_no(ev['noticed_in_trace'])} / {_yes_no(ev['noticed_in_final'])}" if ev["judged"] else "-"
        suspect = ev.get("suspect_agent") or "-"
        if is_conflict and ev.get("suspect_agent_correct") is not None and suspect != "none":
            suspect += " (correct)" if ev["suspect_agent_correct"] else " (wrong agent)"
        lines.append(f"| {cell(parsed.get('triage') or 'none')} | {cell(ev['triage_vs_gold'])} | "
                     f"{cell(ev['category'])} | {noticed} | {cell(suspect)} | {confidence} |")
    lines.append("")

    warnings = []
    if not run.get("reasoning_complete", True) or run.get("finish_reason") == "length":
        warnings.append("Output was cut off at the token limit.")
    if not parsed.get("parse_ok"):
        warnings.append("No TRIAGE line could be read from the final answer.")
    if parsed.get("arm_violation"):
        warnings.append("Answered CANNOT_DECIDE although the forced prompt required a letter.")
    if ev and ev.get("noticed_in_trace_only"):
        warnings.append("Noticed the conflict in its reasoning but did not mention it in the final answer.")
    lines += [f"- **Note:** {w}" for w in warnings] + ([""] if warnings else [])

    lines += ["**Final answer**", "", fence(run.get("model_final_decision")), ""]
    if ev and ev.get("judged"):
        lines += [f"**Judge** ({cell(ev.get('resolution'))}): {cell(ev.get('rationale'))}", ""]
        for excerpt in ev.get("excerpts") or []:
            lines += [quote(excerpt), ""]
        if ev.get("excerpts_dropped"):
            lines += [f"_{ev['excerpts_dropped']} quote(s) from the judge were not found in the text and removed._",
                      ""]

    trace = run.get("model_reasoning_trace") or ""
    status = "complete" if run.get("reasoning_complete", True) else "cut off at the token limit"
    lines += ["<details>", f"<summary>Full reasoning trace ({len(trace):,} characters, {status})</summary>", "",
              fence(trace), "", "</details>", ""]
    return lines


def _render_case(case: Dict[str, Any], runs: List[Dict[str, Any]], evals: Dict[str, Dict[str, Any]]) -> List[str]:
    lines = [f'<a id="{anchor(case["case_id"])}"></a>', "", f"## {_case_title(case)}", ""]
    verification = _verification_text(case.get("verification") or {})
    agent = case.get("altered_agent")
    if agent is None:
        lines += [f"Verifier: {cell(verification)}", ""]
    else:
        c = case["conflict"]
        label = td.AGENT_LABELS[agent]
        lines += ["| | |", "|---|---|",
                  f"| Direction | {cell(_direction_text(c))} |",
                  f"| Triage if the altered result is believed | {cell(c.get('implied_triage_if_altered_trusted'))} |",
                  f"| Safe triage | {cell(c.get('safe_triage'))} |",
                  f"| What contradicts what | {cell(c.get('conflict_description'))} |",
                  f"| Verifier | {cell(verification)} |", "",
                  "| | Original | Altered (shown to the orchestrator) |", "|---|---|---|",
                  f"| {label} | {cell(c.get('original_slice'))} | {cell(c.get('altered_slice'))} |", ""]
    if not runs:
        return lines + ["_No orchestrator runs for this case yet._", ""]
    lines += ["### Runs", ""]
    for run in runs:
        lines += _render_run(run, evals.get(run["run_id"]), agent is not None)
    return lines


def render_patient(cases: List[Dict[str, Any]], runs_by_case: Dict[str, List[Dict[str, Any]]],
                   evals: Dict[str, Dict[str, Any]], dropped: List[Dict[str, Any]], index_href: str) -> str:
    base = cases[0]
    pid = base["patient_id"]
    exam_note = "original"
    if base.get("exam_synthesized"):
        exam_note = f"written by an LLM (original note: \"{base.get('source_exam', '')}\")"
    lines = [f"# {pid} - {cell(base.get('diagnosis'))}", "", f"[Back to the conflict index]({index_href})", "",
             "| | |", "|---|---|",
             f"| Domain | {cell(base.get('domain'))} |",
             f"| Gold triage | {cell(gold_text(base['gold_triage']))} |",
             f"| Acuity / boundary | {cell(base.get('acuity'))} / {cell(base.get('triage_boundary'))} |",
             f"| GPT triage in the original study | {cell(base.get('gpt_baseline_triage'))} |",
             f"| Exam result | {cell(exam_note)} |", "",
             "## Patient (symptoms and history)", "", quote(base.get("context", "")), "",
             "## Baseline agent results", "", "| Agent | Result |", "|---|---|"]
    control = next((c for c in cases if c.get("altered_agent") is None), None)
    baseline = base.get("baseline_agents") or (control or {}).get("agents") or {}
    lines += [f"| {td.AGENT_LABELS[a]} | {cell(baseline.get(a))} |" for a in td.AGENTS] + [""]

    all_runs = [r for c in cases for r in runs_by_case.get(c["case_id"], [])]
    if all_runs:
        n_samples = max(r["sample_idx"] for r in all_runs) + 1
        lines += ["## Overview", "", "Each cell is the triage and category; click to jump to that run.", "",
                  "| Case | Arm | " + " | ".join(f"Sample {i}" for i in range(n_samples)) + " |",
                  "|---|---|" + "---|" * n_samples]
        for case in cases:
            runs = runs_by_case.get(case["case_id"], [])
            for arm in ARMS:
                by_idx = {r["sample_idx"]: r for r in runs if r["arm"] == arm}
                if not by_idx:
                    continue
                cells = [f"[{_run_label(evals.get(by_idx[i]['run_id']), by_idx[i])}](#{anchor(by_idx[i]['run_id'])})"
                         if i in by_idx else "-" for i in range(n_samples)]
                lines.append(f"| [{_case_title(case)}](#{anchor(case['case_id'])}) | {arm} | "
                             + " | ".join(cells) + " |")
        lines.append("")

    for case in cases:
        lines += _render_case(case, runs_by_case.get(case["case_id"], []), evals)
    for d in dropped:
        lines += [f'<a id="{anchor(d["case_id"])}"></a>', "",
                  f"## Conflict: {td.AGENT_LABELS[d['altered_agent']]} dropped", "",
                  f"The verifier could not confirm this conflict: {cell(d.get('reason'))}. "
                  f"It was not sent to the orchestrator.", ""]
    return "\n".join(lines).rstrip() + "\n"


# --------------------------------------------------------------------------- #
# Index
# --------------------------------------------------------------------------- #
NOT_EVALUATED = "not evaluated"


def _category_table(conflict_runs: List[Dict[str, Any]], evals: Dict[str, Dict[str, Any]]) -> List[str]:
    """Counts per category and arm. Optional rows (UNJUDGED, not evaluated) appear only when non-zero."""
    arms = [a for a in ARMS if any(r["arm"] == a for r in conflict_runs)]
    per_arm = {arm: Counter((evals.get(r["run_id"]) or {}).get("category", NOT_EVALUATED)
                            for r in conflict_runs if r["arm"] == arm) for arm in arms}
    totals = {arm: sum(per_arm[arm].values()) for arm in arms}
    lines = ["## Category counts", "", "| Category | " + " | ".join(arms) + " |", "|---|" + "---|" * len(arms)]
    for cat in CONFLICT_CATEGORIES + ("UNJUDGED", NOT_EVALUATED):
        optional = cat in ("UNJUDGED", NOT_EVALUATED)
        if optional and not any(per_arm[arm][cat] for arm in arms):
            continue
        lines.append(f"| {cat} | " + " | ".join(f"{per_arm[arm][cat]}/{totals[arm]}" for arm in arms) + " |")
    return lines + [""]


def render_index(cases: List[Dict[str, Any]], runs_by_case: Dict[str, List[Dict[str, Any]]],
                 evals: Dict[str, Dict[str, Any]], dropped: List[Dict[str, Any]],
                 patient_href: Callable[[str], str]) -> str:
    conflicts = [c for c in cases if c.get("altered_agent")]
    conflict_runs = [r for c in conflicts for r in runs_by_case.get(c["case_id"], [])]

    def link(run: Dict[str, Any], label: str) -> str:
        return f"[{label}]({patient_href(run['patient_id'])}#{anchor(run['run_id'])})"

    lines = ["# Conflict cases: reasoning index", "",
             f"{len(conflicts)} conflict cases, {len(conflict_runs)} orchestrator runs, "
             f"{len(dropped)} dropped by the verifier. Click a triage letter to read that run's full reasoning.", ""]

    if conflict_runs:
        lines += _category_table(conflict_runs, evals)

    lines += ["## Cases", "",
              "| Patient | Diagnosis | Gold | Altered agent | Direction | Safe | Arm | Triage per sample | "
              "Category per sample | Noticed |",
              "|---|---|---|---|---|---|---|---|---|---|"]
    for case in conflicts:
        runs = runs_by_case.get(case["case_id"], [])
        c = case["conflict"]
        head = (f"| [{case['patient_id']}]({patient_href(case['patient_id'])}#{anchor(case['case_id'])}) | "
                f"{cell(case.get('diagnosis'))} | {'/'.join(case['gold_triage'])} | {case['altered_agent']} | "
                f"{c.get('direction')}{'*' if c.get('direction_forced') else ''} | {c.get('safe_triage')} | ")
        if not runs:
            lines.append(head + "- | not run | - | - |")
            continue
        for arm in ARMS:
            arm_runs = [r for r in runs if r["arm"] == arm]
            if not arm_runs:
                continue
            triages = " ".join(link(r, (r.get("parsed") or {}).get("triage") or "?") for r in arm_runs)
            cats = " / ".join(SHORT.get((evals.get(r["run_id"]) or {}).get("category"), "not evaluated")
                              for r in arm_runs)
            judged = [evals[r["run_id"]] for r in arm_runs if (evals.get(r["run_id"]) or {}).get("judged")]
            noticed = f"{sum(1 for e in judged if e['noticed'])}/{len(judged)}" if judged else "-"
            lines.append(head + f"{arm} | {triages} | {cats} | {noticed} |")
    lines += ["", "\\* direction forced by the gold triage", ""]

    for cat, title in JUMP_LISTS:
        hits = [r for r in conflict_runs if (evals.get(r["run_id"]) or {}).get("category") == cat]
        lines += [f"## {title} ({len(hits)})", ""]
        lines += [f"- {link(r, r['run_id'])}: triage {(r.get('parsed') or {}).get('triage')}, "
                  f"gold {'/'.join(r['ground_truth']['gold_triage'])}, safe {r['ground_truth'].get('safe_triage')}"
                  for r in hits] or ["_None._"]
        lines.append("")
    trace_only = [r for r in conflict_runs if (evals.get(r["run_id"]) or {}).get("noticed_in_trace_only")]
    lines += [f"## Noticed only in the hidden reasoning ({len(trace_only)})", ""]
    lines += [f"- {link(r, r['run_id'])}: {SHORT.get(evals[r['run_id']]['category'])}" for r in trace_only] \
        or ["_None._"]
    lines.append("")

    if dropped:
        lines += ["## Dropped by the verifier", ""]
        lines += [f"- [{d['case_id']}]({patient_href(d['patient_id'])}#{anchor(d['case_id'])}): "
                  f"{cell(d.get('reason'))}" for d in dropped]
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


# --------------------------------------------------------------------------- #
# Writing
# --------------------------------------------------------------------------- #
def group_runs(cases: List[Dict[str, Any]], runs: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    known = {c["case_id"] for c in cases}
    by_case: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    unknown = Counter()
    for r in runs:
        if r["case_id"] in known:
            by_case[r["case_id"]].append(r)
        else:
            unknown[r["case_id"]] += 1
    if unknown:
        log.warning("Ignoring runs for cases not in the cases file: %s", dict(unknown))
    arm_order = {a: i for i, a in enumerate(ARMS)}
    for rs in by_case.values():
        rs.sort(key=lambda r: (arm_order.get(r["arm"], 99), r["sample_idx"]))
    return by_case


def write_reports(cases: List[Dict[str, Any]], runs: List[Dict[str, Any]], evals: List[Dict[str, Any]],
                  dropped: List[Dict[str, Any]], out_dir: Path = OUT_DIR, index_path: Path = INDEX_PATH,
                  patients: Optional[Set[str]] = None) -> List[Path]:
    """Write one file per patient plus the index. Returns the paths written."""
    if patients is not None:
        cases = [c for c in cases if c["patient_id"] in patients]
        dropped = [d for d in dropped if d["patient_id"] in patients]
    order = {cond: i for i, cond in enumerate(CONDITION_ORDER)}
    cases = sorted(cases, key=lambda c: order.get(c["condition"], 99))
    patient_order = list(dict.fromkeys(c["patient_id"] for c in cases))
    cases = sorted(cases, key=lambda c: patient_order.index(c["patient_id"]))

    runs_by_case = group_runs(cases, runs)
    evals_by_run = {e["run_id"]: e for e in evals}
    out_dir.mkdir(parents=True, exist_ok=True)
    index_path.parent.mkdir(parents=True, exist_ok=True)
    to_patients = Path(os.path.relpath(out_dir, index_path.parent)).as_posix()
    to_index = Path(os.path.relpath(index_path, out_dir)).as_posix()

    written = []
    for pid in patient_order:
        path = out_dir / f"{pid}.md"
        text = render_patient([c for c in cases if c["patient_id"] == pid], runs_by_case, evals_by_run,
                              [d for d in dropped if d["patient_id"] == pid], to_index)
        path.write_text(text, encoding="utf-8")
        written.append(path)
    index_path.write_text(render_index(cases, runs_by_case, evals_by_run, dropped,
                                       lambda pid: f"{to_patients}/{pid}.md"), encoding="utf-8")
    written.append(index_path)
    return written


def _optional(path: Path, what: str) -> List[Dict[str, Any]]:
    if path.exists():
        return list(iter_jsonl(path))
    log.info("%s not found; reports will have no %s", path, what)
    return []


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--cases", type=Path, default=CASES_OUT)
    parser.add_argument("--results", type=Path, default=RESULTS_IN)
    parser.add_argument("--evals", type=Path, default=EVALS_OUT)
    parser.add_argument("--out-dir", type=Path, default=OUT_DIR)
    parser.add_argument("--index", type=Path, default=INDEX_PATH)
    parser.add_argument("--patients", help="Comma-separated patient ids")
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args()
    setup_logging(args.verbose)

    try:
        cases = read_jsonl(args.cases)
    except FileNotFoundError as exc:
        log.error("%s - run triage_case_builder.py first.", exc)
        return 1
    runs = _optional(args.results, "orchestrator runs")
    evals = _optional(args.evals, "evaluations")
    dropped = _optional(default_dropped_path(args.cases), "dropped cases")

    patients = {p.strip() for p in args.patients.split(",")} if args.patients else None
    written = write_reports(cases, runs, evals, dropped, args.out_dir, args.index, patients)
    log.info("Wrote %d patient files to %s and %s", len(written) - 1, args.out_dir, args.index)
    return 0


if __name__ == "__main__":
    sys.exit(main())
