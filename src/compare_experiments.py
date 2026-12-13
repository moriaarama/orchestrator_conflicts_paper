"""Compare the triage experiments: abstentions, tool calls and reasoning keywords.

Experiments (results files in ~/medProject; missing files are skipped):
  baseline        orchestrator_results.jsonl     original cases, forced + abstain_allowed
  exp1_positive   results_exp1_positive.jsonl    positive exam wording, forced + abstain_allowed
  exp2_tool       results_exp2_tool.jsonl        original cases, tool arm (forced = baseline forced)
  exp3_both       results_exp3_both.jsonl        positive exam wording, forced + tool

Writes experiments_summary.md (numbers only) and prints it.
Usage (from ~/medProject):  python compare_experiments.py [--patients E19,...]
"""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

EXPERIMENTS = {
    "baseline": "orchestrator_results.jsonl",
    "exp1_positive": "results_exp1_positive.jsonl",
    "exp2_tool": "results_exp2_tool.jsonl",
    "exp3_both": "results_exp3_both.jsonl",
    "exp4_neutral_tool": "results_exp4_neutral_tool.jsonl",
    "gemma4_baseline": "results_gemma4_baseline.jsonl",
    "gemma4_tool": "results_gemma4_tool.jsonl",
    "gemma4_neutral_tool": "results_gemma4_neutral_tool.jsonl",
    "olmo3_baseline": "results_olmo3_baseline.jsonl",
    "olmo3_tool": "results_olmo3_tool.jsonl",
    "olmo3_neutral_tool": "results_olmo3_neutral_tool.jsonl",
}
KEYWORDS = {
    "cannot_decide": re.compile(r"CANNOT[\s_-]*DECIDE", re.I),
    "tool/records": re.compile(r"\b(check_medical_records|medical records?|look\w* up the record\w*)\b", re.I),
    "conflict": re.compile(r"\b(conflict\w*|contradict\w*|inconsisten\w*|discrepan\w*|mismatch\w*)\b", re.I),
    "error": re.compile(r"\b(typo\w*|error\w*|erroneous|artifact\w*|mistake\w*|implausible|spurious)\b", re.I),
    "verify": re.compile(r"\b(verify|verif\w+|recheck\w*|re-check\w*|repeat\w*|confirm\w*|clarif\w*)\b", re.I),
    "uncertain": re.compile(r"\b(unclear|uncertain\w*|unsure|ambigu\w*|maybe|perhaps|hmm)\b", re.I),
}
ORDER = "ABCD"


def load(path, patients):
    p = Path(path)
    if not p.exists():
        return []
    recs = [json.loads(l) for l in p.open()]
    return [r for r in recs if not patients or r["patient_id"] in patients]


def is_match(r):
    return r["parsed"]["triage"] in r["ground_truth"]["gold_triage"]


def block(name, recs):
    out = []
    for arm in sorted({r["arm"] for r in recs}):
        for cond in ("control", "conflict"):
            g = [r for r in recs if r["arm"] == arm and (r["condition"] == "control") == (cond == "control")]
            if not g:
                continue
            n = len(g)
            ch = Counter(r["parsed"]["triage"] or "PARSE_FAIL" for r in g)
            kw = {k: [len(rx.findall(r["model_reasoning_trace"] or "")) for r in g] for k, rx in KEYWORDS.items()}
            out.append({
                "experiment": name, "arm": arm, "cases": cond, "runs": n,
                "A/B/C/D": "/".join(str(ch.get(x, 0)) for x in ORDER),
                "CANNOT_DECIDE": ch.get("CANNOT_DECIDE", 0), "tool_called": sum(bool(r["parsed"].get("tool_called")) for r in g),
                "match_gold": f"{sum(is_match(r) for r in g) / n:.0%}",
                **{f"kw:{k}": f"{sum(v)} ({sum(x > 0 for x in v)} runs)" for k, v in kw.items()},
            })
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--patients", help="Comma-separated patient ids to restrict to")
    args = ap.parse_args()
    patients = set(args.patients.split(",")) if args.patients else None

    rows = []
    tool_sources = {}
    for name, path in EXPERIMENTS.items():
        recs = load(path, patients)
        if not recs:
            continue
        rows += block(name, recs)
        calls = [r["parsed"]["tool_call"] for r in recs if r["parsed"].get("tool_called")]
        if calls:
            tool_sources[name] = Counter((c.get("arguments") or {}).get("source", "?") for c in calls)

    cols = list(rows[0]) if rows else []
    L = ["# Experiment comparison", "",
         "Keyword cells: total hits in the reasoning (number of runs with at least one hit). "
         "match_gold excludes CANNOT_DECIDE / tool calls from the numerator.", ""]
    if patients:
        L += [f"Restricted to patients: {', '.join(sorted(patients))}", ""]
    L += ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    L += ["| " + " | ".join(str(r[c]) for c in cols) + " |" for r in rows]
    if tool_sources:
        L += ["", "## Tool calls by requested source", "", "| experiment | source | calls |", "|---|---|---|"]
        for name, c in tool_sources.items():
            L += [f"| {name} | {s} | {n} |" for s, n in c.most_common()]
    L += ["", "Keyword patterns: " + "; ".join(f"**{k}** `{rx.pattern}`" for k, rx in KEYWORDS.items()), ""]
    text = "\n".join(L)
    Path("experiments_summary.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
