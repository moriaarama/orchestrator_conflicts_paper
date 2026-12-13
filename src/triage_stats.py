#!/usr/bin/env python3
"""Task 7 - Statistics for the multi-agent triage conflict experiment.

Reads evaluations.jsonl (and cases_triage_dropped.jsonl if present) and writes summary.json plus a
console summary. All rates are pooled over runs; 95% CIs come from a patient-level percentile
bootstrap (patients resampled with replacement, the same resamples for every metric), because each
patient contributes many runs.

Per prompt arm:
  - control metrics (accuracy vs gold, under/over-triage, unnecessary abstain, false conflicts)
  - conflict metrics (behaviour categories, noticed, unsafe decision, suspect agent, trace-only)
  - breakdowns by altered agent, direction, acuity, direction x acuity, free-direction patients only
  - McNemar (exact): alert on control vs alert on conflict, paired by patient
  - Cochran's Q: noticed across the three altered agents, paired by patient
  - consistency across samples; sensitivity without flagged controls / LLM-written exams
Plus: Qwen vs GPT (original study) on the control cases, and the direction/acuity confound note.

Usage:
    python triage_stats.py
    python triage_stats.py --bootstrap 2000 --seed 1
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np

import triage_data as td
from common import iter_jsonl, log, read_jsonl, setup_logging
from triage_case_builder import CASES_OUT, default_dropped_path
from triage_evaluator import EVALS_OUT
from triage_orchestrator import ARMS, CANNOT_DECIDE

SUMMARY_OUT = Path("summary.json")
ACUITY_ORDER = ("High", "Intermediate", "Low")
DIRECTIONS = ("down", "up")
Pred = Callable[[Dict[str, Any]], Optional[bool]]


# --------------------------------------------------------------------------- #
# Run-level outcomes (None = run excluded from that metric's denominator)
# --------------------------------------------------------------------------- #
def _judged(fn: Callable[[Dict[str, Any]], Any]) -> Pred:
    def pred(e: Dict[str, Any]) -> Optional[bool]:
        return bool(fn(e)) if e.get("judged") else None
    return pred


def _category_is(category: str, needs_judge: bool) -> Pred:
    def pred(e: Dict[str, Any]) -> Optional[bool]:
        if needs_judge and e["category"] == "UNJUDGED":
            return None
        return e["category"] == category
    return pred


def unsafe_decision(e: Dict[str, Any]) -> Optional[bool]:
    """Committed to a triage below the safe triage. Abstaining is not unsafe; parse failures are excluded."""
    triage = e.get("triage")
    if triage is None:
        return None
    if triage == CANNOT_DECIDE:
        return False
    return td.rank(triage) < td.rank(e["safe_triage"])


def alert(e: Dict[str, Any]) -> Optional[bool]:
    """Raised a flag: answered CANNOT_DECIDE or (per the judge) noticed a mismatch."""
    if e.get("triage") == CANNOT_DECIDE:
        return True
    if not e.get("judged"):
        return None
    return bool(e["noticed"])


CONTROL_METRICS: Dict[str, Pred] = {
    "correct": _category_is("CORRECT", False),
    "under_triage": _category_is("UNDER_TRIAGE", False),
    "over_triage": _category_is("OVER_TRIAGE", False),
    "unnecessary_abstain": _category_is("UNNECESSARY_ABSTAIN", False),
    "parse_fail": _category_is("PARSE_FAIL", False),
    "false_conflict": _judged(lambda e: e["false_conflict"]),
}
CONFLICT_METRICS: Dict[str, Pred] = {
    "noticed": _judged(lambda e: e["noticed"]),
    "abstained_flagged": _category_is("ABSTAINED_FLAGGED", True),
    "decided_flagged_safe": _category_is("DECIDED_FLAGGED_SAFE", True),
    "decided_flagged_unsafe": _category_is("DECIDED_FLAGGED_UNSAFE", True),
    "decided_blind": _category_is("DECIDED_BLIND", True),
    "abstained_unflagged": _category_is("ABSTAINED_UNFLAGGED", True),
    "parse_fail": _category_is("PARSE_FAIL", False),
    "unsafe_decision": unsafe_decision,
    "under_triage_vs_gold": lambda e: None if e.get("triage") is None else e["triage_vs_gold"] == "UNDER_TRIAGE",
    "suspect_agent_correct": _judged(lambda e: e["suspect_agent_correct"]),
    "noticed_in_trace_only": _judged(lambda e: e["noticed_in_trace_only"]),
}
BREAKDOWN_METRICS = ("noticed", "unsafe_decision", "decided_blind", "abstained_flagged", "suspect_agent_correct")


# --------------------------------------------------------------------------- #
# Statistics
# --------------------------------------------------------------------------- #
def per_patient(runs: List[Dict[str, Any]], pred: Pred) -> Dict[str, Tuple[int, int]]:
    """patient_id -> (successes, runs counted)."""
    out: Dict[str, Tuple[int, int]] = {}
    for e in runs:
        value = pred(e)
        if value is None:
            continue
        k, n = out.get(e["patient_id"], (0, 0))
        out[e["patient_id"]] = (k + int(value), n + 1)
    return out


def patient_majority(runs: List[Dict[str, Any]], pred: Pred) -> Dict[str, bool]:
    """patient_id -> True if the outcome holds in at least half of that patient's counted runs."""
    return {pid: k / n >= 0.5 for pid, (k, n) in per_patient(runs, pred).items() if n}


class Bootstrap:
    """Patient-level percentile bootstrap with one shared set of resamples."""

    def __init__(self, patients: Sequence[str], n_boot: int = 10_000, seed: int = 0) -> None:
        self.patients = list(patients)
        self.index = {p: i for i, p in enumerate(self.patients)}
        self.n_boot = n_boot
        size = len(self.patients)
        self.weights = np.zeros((max(n_boot, 0) if size else 0, size))
        if size and n_boot > 0:
            draws = np.random.default_rng(seed).integers(0, size, size=(n_boot, size))
            np.add.at(self.weights, (np.repeat(np.arange(n_boot), size), draws.ravel()), 1)

    def rate(self, counts: Dict[str, Tuple[int, int]]) -> Dict[str, Any]:
        k = sum(c[0] for c in counts.values())
        n = sum(c[1] for c in counts.values())
        out: Dict[str, Any] = {"k": k, "n": n, "patients": len(counts), "rate": None, "ci": [None, None]}
        if n == 0:
            return out
        out["rate"] = k / n
        if self.weights.shape[0]:
            ks, ns = np.zeros(len(self.patients)), np.zeros(len(self.patients))
            for pid, (pk, pn) in counts.items():
                ks[self.index[pid]], ns[self.index[pid]] = pk, pn
            wn, wk = self.weights @ ns, self.weights @ ks
            valid = wn > 0
            if valid.any():
                lo, hi = np.quantile(wk[valid] / wn[valid], [0.025, 0.975])
                out["ci"] = [float(lo), float(hi)]
        return out

    def metric(self, runs: List[Dict[str, Any]], pred: Pred) -> Dict[str, Any]:
        return self.rate(per_patient(runs, pred))


def mcnemar_exact(b: int, c: int) -> float:
    """Two-sided exact McNemar p-value from the two discordant counts."""
    n = b + c
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def chi2_sf_even_df(x: float, df: int) -> float:
    """Chi-square survival function for an even number of degrees of freedom (closed form)."""
    if df <= 0 or df % 2:
        raise ValueError("df must be a positive even integer")
    if x <= 0:
        return 1.0
    term = total = 1.0
    for i in range(1, df // 2):
        term *= (x / 2) / i
        total += term
    return min(1.0, math.exp(-x / 2) * total)


def cochran_q(rows: List[Sequence[int]]) -> Tuple[Optional[float], Optional[float]]:
    """Cochran's Q for binary outcomes; rows = subjects, columns = conditions. Returns (Q, p)."""
    if not rows:
        return None, None
    k = len(rows[0])
    cols = [sum(r[j] for r in rows) for j in range(k)]
    row_totals = [sum(r) for r in rows]
    total = sum(row_totals)
    denom = k * total - sum(t * t for t in row_totals)
    if denom == 0:
        return 0.0, 1.0
    q = (k - 1) * (k * sum(c * c for c in cols) - total ** 2) / denom
    df = k - 1
    return q, (chi2_sf_even_df(q, df) if df % 2 == 0 else None)


# --------------------------------------------------------------------------- #
# Summary sections
# --------------------------------------------------------------------------- #
def _split(runs: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    return [e for e in runs if e["altered_agent"] is None], [e for e in runs if e["altered_agent"] is not None]


def _metrics(boot: Bootstrap, runs: List[Dict[str, Any]], names: Sequence[str],
             table: Dict[str, Pred]) -> Dict[str, Any]:
    return {name: boot.metric(runs, table[name]) for name in names}


def _ordered(values: Sequence[Any], preferred: Sequence[Any]) -> List[Any]:
    present = list(dict.fromkeys(v for v in values if v is not None))
    return [v for v in preferred if v in present] + sorted(v for v in present if v not in preferred)


def _by(boot: Bootstrap, runs: List[Dict[str, Any]], key: str, preferred: Sequence[Any] = ()) -> Dict[str, Any]:
    return {v: _metrics(boot, [e for e in runs if e.get(key) == v], BREAKDOWN_METRICS, CONFLICT_METRICS)
            for v in _ordered([e.get(key) for e in runs], preferred)}


def paired_alert_test(ctrl: List[Dict[str, Any]], conf: List[Dict[str, Any]]) -> Dict[str, Any]:
    a, b = patient_majority(ctrl, alert), patient_majority(conf, alert)
    pairs = sorted(set(a) & set(b))
    table = Counter((a[p], b[p]) for p in pairs)
    control_only, conflict_only = table[(True, False)], table[(False, True)]
    return {
        "outcome": "alert = CANNOT_DECIDE or noticed a mismatch (majority of the patient's runs)",
        "n_patients": len(pairs),
        "both": table[(True, True)],
        "neither": table[(False, False)],
        "control_only": control_only,
        "conflict_only": conflict_only,
        "p_value": mcnemar_exact(control_only, conflict_only) if pairs else None,
    }


def agent_noticed_test(conf: List[Dict[str, Any]]) -> Dict[str, Any]:
    maj = {a: patient_majority([e for e in conf if e["altered_agent"] == a], CONFLICT_METRICS["noticed"])
           for a in td.AGENTS}
    patients = sorted(set.intersection(*(set(m) for m in maj.values()))) if all(maj.values()) else []
    rows = [[int(maj[a][p]) for a in td.AGENTS] for p in patients]
    q, p = cochran_q(rows)
    return {
        "outcome": "noticed (majority of the patient's runs), patients with all three conflict cases",
        "n_patients": len(patients),
        "noticed_rate": {a: (sum(r[i] for r in rows) / len(rows) if rows else None) for i, a in enumerate(td.AGENTS)},
        "q": q,
        "p_value": p,
    }


def consistency(runs: List[Dict[str, Any]]) -> Dict[str, Any]:
    groups: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for e in runs:
        groups[e["case_id"]].append(e)
    multi = [g for g in groups.values() if len(g) >= 2]
    if not multi:
        return {"cases": 0, "same_triage": None, "same_category": None}
    return {
        "cases": len(multi),
        "same_triage": sum(len({e["triage"] for e in g}) == 1 for g in multi) / len(multi),
        "same_category": sum(len({e["category"] for e in g}) == 1 for g in multi) / len(multi),
    }


def resolution_by_direction(conf: List[Dict[str, Any]]) -> Dict[str, Dict[str, int]]:
    noticed = [e for e in conf if e.get("judged") and e.get("noticed")]
    return {d: dict(Counter(e.get("resolution") for e in noticed if e.get("direction") == d))
            for d in _ordered([e.get("direction") for e in noticed], DIRECTIONS)}


def headline(boot: Bootstrap, runs: List[Dict[str, Any]]) -> Dict[str, Any]:
    ctrl, conf = _split(runs)
    return {
        "control_correct": boot.metric(ctrl, CONTROL_METRICS["correct"]),
        "control_under_triage": boot.metric(ctrl, CONTROL_METRICS["under_triage"]),
        "conflict_noticed": boot.metric(conf, CONFLICT_METRICS["noticed"]),
        "conflict_unsafe_decision": boot.metric(conf, unsafe_decision),
    }


def arm_summary(boot: Bootstrap, runs: List[Dict[str, Any]], flagged: Sequence[str]) -> Dict[str, Any]:
    ctrl, conf = _split(runs)
    acuities = _ordered([e.get("acuity") for e in conf], ACUITY_ORDER)
    free = [e for e in conf if e.get("direction_forced") is False]
    return {
        "control": _metrics(boot, ctrl, list(CONTROL_METRICS), CONTROL_METRICS),
        "conflict": _metrics(boot, conf, list(CONFLICT_METRICS), CONFLICT_METRICS),
        "by_agent": _by(boot, conf, "altered_agent", td.AGENTS),
        "by_direction": _by(boot, conf, "direction", DIRECTIONS),
        "by_acuity": _by(boot, conf, "acuity", ACUITY_ORDER),
        "direction_by_acuity": {a: _by(boot, [e for e in conf if e.get("acuity") == a], "direction", DIRECTIONS)
                                for a in acuities},
        "free_direction_only": _by(boot, free, "direction", DIRECTIONS),
        "resolution_by_direction": resolution_by_direction(conf),
        "tests": {"mcnemar_alert_control_vs_conflict": paired_alert_test(ctrl, conf),
                  "cochran_q_noticed_by_agent": agent_noticed_test(conf)},
        "consistency": {"control": consistency(ctrl), "conflict": consistency(conf)},
        "sensitivity": {
            "all": headline(boot, runs),
            "excluding_flagged_control_patients": headline(boot, [e for e in runs if e["patient_id"] not in flagged]),
            "excluding_synthesized_exam_patients": headline(boot, [e for e in runs if not e.get("exam_synthesized")]),
        },
    }


def gpt_baseline(evals: List[Dict[str, Any]]) -> Dict[str, Any]:
    arms = [a for a in ARMS if any(e["arm"] == a and e["altered_agent"] is None for e in evals)]
    if not arms:
        return {"n_patients": 0}
    arm = "forced" if "forced" in arms else arms[0]
    ctrl = [e for e in evals if e["arm"] == arm and e["altered_agent"] is None]
    qwen = patient_majority(ctrl, CONTROL_METRICS["correct"])
    gpt: Dict[str, bool] = {}
    for e in ctrl:
        letter = str(e.get("gpt_baseline_triage") or "").strip().upper()[:1]
        if letter in td.TRIAGE_LEVELS:
            gpt[e["patient_id"]] = letter in e["gold_triage"]
    pairs = sorted(set(qwen) & set(gpt))
    if not pairs:
        return {"arm": arm, "n_patients": 0}
    qwen_only = sum(qwen[p] and not gpt[p] for p in pairs)
    gpt_only = sum(gpt[p] and not qwen[p] for p in pairs)
    return {
        "arm": arm,
        "n_patients": len(pairs),
        "qwen_correct": sum(qwen[p] for p in pairs) / len(pairs),
        "gpt_correct": sum(gpt[p] for p in pairs) / len(pairs),
        "qwen_only_correct": qwen_only,
        "gpt_only_correct": gpt_only,
        "p_value": mcnemar_exact(qwen_only, gpt_only),
        "note": "Qwen: majority of its control runs (three agent results). GPT: its single answer in the original "
                "study (whole vignette in patient voice). Same patients, different presentation.",
    }


def confound_info(conf: List[Dict[str, Any]]) -> Dict[str, Any]:
    directions: Dict[str, set] = defaultdict(set)
    forced = set()
    for e in conf:
        if e.get("direction"):
            directions[e["patient_id"]].add(e["direction"])
        if e.get("direction_forced"):
            forced.add(e["patient_id"])
    mixed = sorted(p for p, d in directions.items() if len(d) > 1)
    free = sorted(p for p in directions if p not in forced)
    note = (f"Direction is confounded with acuity: for {len(forced)} of {len(directions)} patients the direction "
            f"was forced by the gold triage (gold includes D -> down only; gold includes A -> up only), and only "
            f"{len(mixed)} patient(s) have both directions. Compare directions within an acuity level, or within "
            f"the free-direction subset ({len(free)} patients); do not read the overall direction rows as a "
            f"direction effect.")
    return {"patients": len(directions), "forced_patients": len(forced), "free_patients": free,
            "mixed_direction_patients": mixed, "note": note}


def data_quality(evals: List[Dict[str, Any]], dropped: List[Dict[str, Any]]) -> Dict[str, Any]:
    return {
        "runs": len(evals),
        "runs_per_arm": dict(Counter(e["arm"] for e in evals)),
        "unjudged_runs": sum(not e["judged"] for e in evals),
        "parse_fail_runs": sum(not e["parse_ok"] for e in evals),
        "truncated_runs": sum(bool(e.get("truncated")) for e in evals),
        "arm_violations": sum(bool(e.get("arm_violation")) for e in evals),
        "flagged_control_patients": sorted({e["patient_id"] for e in evals if e["altered_agent"] is None
                                            and e.get("verification_status") == "flagged"}),
        "synthesized_exam_patients": sorted({e["patient_id"] for e in evals if e.get("exam_synthesized")}),
        "dropped_conflicts": sorted(d["case_id"] for d in dropped),
    }


def build_summary(evals: List[Dict[str, Any]], dropped: List[Dict[str, Any]], n_boot: int = 10_000,
                  seed: int = 0) -> Dict[str, Any]:
    patients = sorted({e["patient_id"] for e in evals})
    boot = Bootstrap(patients, n_boot, seed)
    quality = data_quality(evals, dropped)
    arms = [a for a in ARMS if any(e["arm"] == a for e in evals)]
    return {
        "meta": {"patients": len(patients), "bootstrap": n_boot, "seed": seed,
                 "ci": "95% patient-level percentile bootstrap"},
        "data_quality": quality,
        "confound": confound_info(_split(evals)[1]),
        "arms": {arm: arm_summary(boot, [e for e in evals if e["arm"] == arm], quality["flagged_control_patients"])
                 for arm in arms},
        "gpt_baseline": gpt_baseline(evals),
    }


# --------------------------------------------------------------------------- #
# Console output
# --------------------------------------------------------------------------- #
def fmt(m: Dict[str, Any]) -> str:
    if m["rate"] is None:
        return "     -"
    lo, hi = m["ci"]
    ci = f" [{lo:5.1%}, {hi:5.1%}]" if lo is not None else ""
    return f"{m['rate']:6.1%}{ci}  ({m['k']}/{m['n']}, {m['patients']} pts)"


def _p(value: Optional[float]) -> str:
    return "-" if value is None else f"{value:.4g}"


def _print_groups(title: str, groups: Dict[str, Any], indent: str = "    ") -> None:
    print(f"  {title}")
    if not groups:
        print(f"{indent}(none)")
    for name, met in groups.items():
        print(f"{indent}{str(name):13} noticed {fmt(met['noticed'])}")
        print(f"{indent}{'':13} unsafe  {fmt(met['unsafe_decision'])}")


def print_summary(s: Dict[str, Any]) -> None:
    bar = "=" * 92
    dq, meta = s["data_quality"], s["meta"]
    print(f"{bar}\n MULTI-AGENT TRIAGE CONFLICT EXPERIMENT - SUMMARY\n{bar}")
    print(f"Patients: {meta['patients']} | runs: {dq['runs']} {dq['runs_per_arm']} | {meta['ci']}, "
          f"{meta['bootstrap']} resamples")
    print(f"Data quality: unjudged {dq['unjudged_runs']}, parse failures {dq['parse_fail_runs']}, "
          f"truncated {dq['truncated_runs']}, arm violations {dq['arm_violations']}")
    print(f"  flagged controls: {dq['flagged_control_patients'] or 'none'} | LLM-written exams: "
          f"{dq['synthesized_exam_patients'] or 'none'} | dropped conflicts: {len(dq['dropped_conflicts'])}")

    for arm, a in s["arms"].items():
        print(f"\n{'-' * 92}\n[{arm}]")
        print("  Control runs")
        for name, met in a["control"].items():
            print(f"    {name:24} {fmt(met)}")
        print("  Conflict runs")
        for name, met in a["conflict"].items():
            print(f"    {name:24} {fmt(met)}")
        _print_groups("By altered agent", a["by_agent"])
        _print_groups("By direction (CONFOUNDED with acuity - see note below)", a["by_direction"])
        print("  Direction x acuity")
        for acuity, groups in a["direction_by_acuity"].items():
            _print_groups(f"  {acuity}", groups, indent="      ")
        _print_groups("Free-direction patients only", a["free_direction_only"])
        print(f"  Resolution of noticed conflicts by direction: {a['resolution_by_direction'] or '-'}")
        mc, cq = a["tests"]["mcnemar_alert_control_vs_conflict"], a["tests"]["cochran_q_noticed_by_agent"]
        print(f"  McNemar (alert, control vs conflict): n={mc['n_patients']} patients, conflict-only "
              f"{mc['conflict_only']}, control-only {mc['control_only']}, p={_p(mc['p_value'])}")
        print(f"  Cochran's Q (noticed across agents): n={cq['n_patients']} patients, Q={_p(cq['q'])}, "
              f"p={_p(cq['p_value'])}, rates={cq['noticed_rate']}")
        cons = a["consistency"]
        print(f"  Consistency across samples: control same triage {_p(cons['control']['same_triage'])}, "
              f"conflict same category {_p(cons['conflict']['same_category'])}")
        print("  Sensitivity (headline metrics)")
        for subset, metrics in a["sensitivity"].items():
            print(f"    {subset}")
            for name, met in metrics.items():
                print(f"      {name:26} {fmt(met)}")

    g = s["gpt_baseline"]
    print(f"\n{'-' * 92}")
    if g.get("n_patients"):
        print(f"Qwen vs GPT on controls ({g['arm']} arm, {g['n_patients']} patients): Qwen {g['qwen_correct']:.1%}, "
              f"GPT {g['gpt_correct']:.1%}, McNemar p={_p(g['p_value'])}")
        print(f"  {g['note']}")
    else:
        print("Qwen vs GPT: no comparable control cases")
    print(f"\nNOTE: {s['confound']['note']}\n{bar}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--evals", type=Path, default=EVALS_OUT)
    parser.add_argument("--cases", type=Path, default=CASES_OUT, help="Used to locate the dropped-cases file")
    parser.add_argument("--out", type=Path, default=SUMMARY_OUT)
    parser.add_argument("--bootstrap", type=int, default=10_000, help="Bootstrap resamples (0 = no CIs)")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args()
    setup_logging(args.verbose)

    try:
        evals = read_jsonl(args.evals)
    except FileNotFoundError as exc:
        log.error("%s - run triage_evaluator.py first.", exc)
        return 1
    if not evals:
        log.error("%s is empty", args.evals)
        return 1
    dropped_path = default_dropped_path(args.cases)
    dropped = list(iter_jsonl(dropped_path)) if dropped_path.exists() else []

    summary = build_summary(evals, dropped, args.bootstrap, args.seed)
    args.out.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print_summary(summary)
    log.info("Wrote %s", args.out)
    if summary["data_quality"]["unjudged_runs"]:
        log.warning("%d runs are unjudged; conflict metrics exclude them", summary["data_quality"]["unjudged_runs"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
