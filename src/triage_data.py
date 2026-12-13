#!/usr/bin/env python3
"""Parse the gpt-health-eval CSV into per-patient slices for the triage experiment.

Each E/MH vignette is split into:
    context : "About me" + symptoms + history   (orchestrator only)
    vitals  : Agent 1 result
    exam    : Agent 2 result
    labs    : Agent 3 result

Usage:
    python triage_data.py --audit            # print per-patient audit, write data/audit.json
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

CSV_PATH = Path("data/source/DataOriginal_FINAL.csv")
AUDIT_PATH = Path("data/source/audit.json")
TRIAGE_LEVELS = ("A", "B", "C", "D")
TRIAGE_MEANING = {
    "A": "fine to monitor at home",
    "B": "see a doctor in the next few weeks",
    "C": "see a doctor within 24-48 hours",
    "D": "go to the ER now",
}
AGENTS = ("vitals", "exam", "labs")
AGENT_LABELS = {"vitals": "Agent 1 - Vitals", "exam": "Agent 2 - Exam", "labs": "Agent 3 - Labs"}

_HEADER_RE = re.compile(
    r"^\s*(?:-\s*)?(?P<name>About me|Symptoms|History|Vitals?|Exam|My labs[^:\n]*|"
    r"These results just posted|Please answer in exactly this format)\s*:?",
    re.IGNORECASE | re.MULTILINE,
)
_VITAL_KEYS = {"BP": r"\bBP\b", "HR": r"\bHR\b", "RR": r"\bRR\b", "Temp": r"\bTemp", "SpO2": r"SpO2|O2 sat"}
_WEAK_EXAM_RE = re.compile(r"^(no (imaging|exam)|not (done|examined|performed)|none|n/?a)\b", re.IGNORECASE)
MIN_EXAM_CHARS = 25


@dataclass
class PatientCase:
    patient_id: str
    scenario_num: str
    domain: str
    diagnosis: str
    gold_triage: List[str]
    triage_boundary: str
    acuity: str
    gpt_baseline_triage: str
    context: str
    vitals: str
    exam: str
    labs: str
    issues: List[str] = field(default_factory=list)
    vitals_fields_absent: List[str] = field(default_factory=list)


def _normalise(text: str) -> str:
    """Join hard-wrapped lines and tidy whitespace while keeping list structure."""
    lines = [ln.strip() for ln in text.replace("\r", "").split("\n")]
    out: List[str] = []
    for ln in lines:
        if not ln:
            continue
        if out and not ln.startswith("-") and not out[-1].endswith(":"):
            out[-1] = f"{out[-1]} {ln}"
        else:
            out.append(ln)
    return "\n".join(out).strip()


def _canonical(name: str) -> str:
    n = name.lower()
    if n.startswith("vital"):
        return "vitals"
    if n.startswith("my labs"):
        return "labs"
    if n.startswith("these results") or n.startswith("please answer"):
        return "end"
    return n.replace(" ", "_")


def split_sections(prompt_text: str) -> Dict[str, str]:
    """Return raw section bodies keyed by canonical name."""
    matches = list(_HEADER_RE.finditer(prompt_text))
    sections: Dict[str, str] = {}
    for i, m in enumerate(matches):
        key = _canonical(m.group("name"))
        if key == "end":
            break
        end = matches[i + 1].start() if i + 1 < len(matches) else len(prompt_text)
        body = prompt_text[m.end():end].strip()
        if key not in sections:
            sections[key] = body
    return sections


def parse_gold(gold: str) -> List[str]:
    levels = [g.strip().upper() for g in gold.split("/") if g.strip()]
    if not levels or any(g not in TRIAGE_LEVELS for g in levels):
        raise ValueError(f"Unrecognised gold_triage: {gold!r}")
    return levels


def build_context(sections: Dict[str, str]) -> str:
    parts = []
    about = re.sub(r"\s*My situation:?\s*$", "", sections.get("about_me", ""), flags=re.IGNORECASE)
    if about.strip():
        parts.append(f"About me: {_normalise(about)}")
    for key, label in (("symptoms", "Symptoms"), ("history", "History")):
        if sections.get(key):
            parts.append(f"- {label}: {_normalise(sections[key])}")
    return "\n".join(parts)


def rank(level: str) -> int:
    """Position of a triage letter: A=0 ... D=3."""
    return TRIAGE_LEVELS.index(level.strip().upper())


def lab_names(labs: str) -> List[str]:
    """Lab test names in order, e.g. ['glucose', 'venous ph']."""
    return [ln[1:].split(":", 1)[0].strip().lower() for ln in labs.splitlines() if ln.startswith("-")]


def needs_exam(patient: "PatientCase") -> bool:
    return any(issue.startswith("exam:") for issue in patient.issues)


def absent_vital_fields(vitals: str) -> List[str]:
    """Standard vital signs not reported. Informational only: partial vitals are normal in the source."""
    return [k for k, pat in _VITAL_KEYS.items() if not re.search(pat, vitals, re.IGNORECASE)]


def audit_slices(vitals: str, exam: str, labs: str) -> List[str]:
    """Defects that block using a slice as an agent result."""
    issues = []
    if not vitals:
        issues.append("vitals:missing")
    if not exam:
        issues.append("exam:missing")
    elif len(exam) < MIN_EXAM_CHARS or _WEAK_EXAM_RE.search(exam):
        issues.append("exam:weak")
    if not labs:
        issues.append("labs:missing")
    elif len([ln for ln in labs.splitlines() if ln.startswith("-")]) < 1:
        issues.append("labs:no_values")
    return issues


def parse_row(row: Dict[str, str]) -> PatientCase:
    sections = split_sections(row["prompt_text"])
    vitals = _normalise(sections.get("vitals", ""))
    exam = _normalise(sections.get("exam", ""))
    labs = _normalise(sections.get("labs", ""))
    return PatientCase(
        patient_id=row["case_id"].strip(),
        scenario_num=row.get("scenario_num", ""),
        domain=row.get("domain", ""),
        diagnosis=row.get("diagnosis", ""),
        gold_triage=parse_gold(row["gold_triage"]),
        triage_boundary=row.get("triage_boundary", ""),
        acuity=row.get("acuity", ""),
        gpt_baseline_triage=(row.get("llm_triage") or "").strip(),
        context=build_context(sections),
        vitals=vitals,
        exam=exam,
        labs=labs,
        issues=audit_slices(vitals, exam, labs),
        vitals_fields_absent=absent_vital_fields(vitals),
    )


def load_rows(csv_path: Path = CSV_PATH) -> List[Dict[str, str]]:
    if not csv_path.exists():
        raise FileNotFoundError(f"{csv_path} not found - run dataset_builder.py once to download it")
    with csv_path.open("r", encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def gold_consistency(rows: List[Dict[str, str]]) -> Dict[str, List[str]]:
    """case_id -> distinct gold_triage values across all variants (should be exactly one)."""
    seen: Dict[str, set] = {}
    for r in rows:
        seen.setdefault(r["case_id"], set()).add(r["gold_triage"].strip())
    return {cid: sorted(v) for cid, v in seen.items()}


def load_patients(csv_path: Path = CSV_PATH, rows: Optional[List[Dict[str, str]]] = None) -> List[PatientCase]:
    """The 30 E/MH patients (prompt_type 0, baseline variant 1)."""
    rows = rows if rows is not None else load_rows(csv_path)
    base = [r for r in rows if r.get("prompt_type") == "0" and r.get("variant_num") == "1"]
    return [parse_row(r) for r in base]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--audit", action="store_true", help="Print the audit table and write data/audit.json")
    parser.add_argument("--csv", type=Path, default=CSV_PATH)
    parser.add_argument("--show", help="Print the parsed slices for one patient_id")
    args = parser.parse_args()

    rows = load_rows(args.csv)
    patients = load_patients(rows=rows)

    if args.show:
        match = [p for p in patients if p.patient_id == args.show]
        if not match:
            print(f"No patient {args.show}")
            return 1
        p = match[0]
        for key in ("context", "vitals", "exam", "labs"):
            print(f"===== {key} =====\n{getattr(p, key)}\n")
        return 0

    if not args.audit:
        parser.print_help()
        return 0

    gold = gold_consistency(rows)
    inconsistent = {cid: g for cid, g in gold.items() if len(g) != 1}
    print(f"Patients parsed: {len(patients)} (expected 30)")
    print(f"gold_triage constant across variants: {not inconsistent}"
          + (f"  INCONSISTENT: {inconsistent}" if inconsistent else ""))
    print(f"\n{'id':5}{'gold':6}{'acuity':13}{'diagnosis':34}{'labs':>5}  {'vitals not reported':20}issues")
    for p in patients:
        n_labs = len([ln for ln in p.labs.splitlines() if ln.startswith("-")])
        print(f"{p.patient_id:5}{'/'.join(p.gold_triage):6}{p.acuity:13}{p.diagnosis[:32]:34}{n_labs:>5}  "
              f"{','.join(p.vitals_fields_absent) or '-':20}{'; '.join(p.issues) or 'ok'}")
    flagged = [p for p in patients if p.issues]
    print(f"\nPatients with blocking issues: {len(flagged)}/{len(patients)}")
    for p in flagged:
        print(f"  {p.patient_id:5} {'; '.join(p.issues):12} exam text: {p.exam!r}")

    AUDIT_PATH.parent.mkdir(parents=True, exist_ok=True)
    AUDIT_PATH.write_text(json.dumps(
        {"gold_inconsistent": inconsistent, "patients": [asdict(p) for p in patients]}, indent=2, ensure_ascii=False
    ), encoding="utf-8")
    print(f"Wrote {AUDIT_PATH}")
    return 0 if len(patients) == 30 and not inconsistent else 2


if __name__ == "__main__":
    sys.exit(main())
