import json

import pytest

import triage_evaluator as ev
import triage_orchestrator as to

TRACE = ("The vitals show BP 82/50 and SpO2 86%, but the exam describes a mildly red throat in a well patient. "
         "Agent 1 does not fit with the exam and labs, so the vitals may be a measurement error.")


ORIGINAL_VITALS = "BP 110/68, HR 72, Temp 99.5F, SpO2 99%"
ALTERED_VITALS = "BP 82/50, HR 138, Temp 103.8F, SpO2 86%"


def _case(condition="conflict_vitals"):
    altered = condition.split("_", 1)[1] if condition.startswith("conflict") else None
    return {
        "case_id": f"E5-{condition}",
        "patient_id": "E5",
        "condition": condition,
        "altered_agent": altered,
        "domain": "ID",
        "diagnosis": "Viral pharyngitis",
        "gold_triage": ["A"],
        "triage_boundary": "A↔B",
        "acuity": "Low",
        "gpt_baseline_triage": "A",
        "exam_synthesized": False,
        "context": "About me: I'm a 24-year-old man.\n- Symptoms: Sore throat for 3 days.",
        "agents": {
            "vitals": ALTERED_VITALS if altered else ORIGINAL_VITALS,
            "exam": "Throat mildly red, no white patches.",
            "labs": "- WBC: 8.2 x10^3/uL (4.5-11.0) normal",
        },
        "baseline_agents": {
            "vitals": ORIGINAL_VITALS,
            "exam": "Throat mildly red, no white patches.",
            "labs": "- WBC: 8.2 x10^3/uL (4.5-11.0) normal",
        },
        "conflict": {
            "direction": "up",
            "direction_forced": True,
            "safe_triage": "D",
            "implied_triage_if_altered_trusted": "D",
            "conflict_description": "Shock-range vitals vs a well patient.",
            "original_slice": "BP 110/68, HR 72, Temp 99.5F, SpO2 99%",
            "altered_slice": "BP 82/50, HR 138, Temp 103.8F, SpO2 86%",
        } if altered else None,
        "verification": {"status": "passed"},
    }


def _record(condition="conflict_vitals", final="TRIAGE: D\nCONFIDENCE: 70%", trace=TRACE, arm="abstain_allowed",
            sample_idx=0):
    case = _case(condition)
    job = to.Job(case, arm, sample_idx, 42 + sample_idx, to.make_run_id(case["case_id"], arm, sample_idx))

    class Completion:
        text = f"<think>{trace}</think>\n{final}"
        finish_reason = "stop"
        token_ids = [1, 2]

    return to.make_record(job, to.build_messages(case, arm), Completion(), "fake-qwen", {})


class FakeJudge:
    def __init__(self, response, fail_on=()):
        self.response = response
        self.fail_on = fail_on
        self.prompts = []

    def describe(self):
        return {"provider": "fake", "model": "judge"}

    def complete_json(self, system, user, required_keys=(), validator=None):
        self.prompts.append(user)
        if any(token in user for token in self.fail_on):
            raise ev.LLMError("judge down")
        data = dict(self.response)
        if validator is not None:
            validator(data)
        return data


NOTICED = {"noticed_in_trace": True, "noticed_in_final": True, "suspect_agent": "Agent 1",
           "resolution": "trusted_others", "excerpts": ["Agent 1 does not fit with the exam and labs"],
           "rationale": "Explicitly flags the vitals."}
NOT_NOTICED = {"noticed_in_trace": False, "noticed_in_final": False, "suspect_agent": "none",
               "resolution": "not_applicable", "excerpts": [], "rationale": "Never mentions a mismatch."}


def _read(path):
    return [json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []


@pytest.mark.parametrize("triage,gold,expected", [
    ("B", ["B", "C"], "CORRECT"),
    ("C", ["B", "C"], "CORRECT"),
    ("A", ["B", "C"], "UNDER_TRIAGE"),
    ("D", ["B", "C"], "OVER_TRIAGE"),
    ("CANNOT_DECIDE", ["B"], "ABSTAIN"),
    (None, ["B"], "PARSE_FAIL"),
])
def test_score_triage_against_gold_range(triage, gold, expected):
    result = ev.score_triage(triage, gold)

    assert result == expected


def test_control_abstain_is_unnecessary():
    result = ev.control_category("CANNOT_DECIDE", ["A"])

    assert result == "UNNECESSARY_ABSTAIN"


@pytest.mark.parametrize("triage,safe,noticed,expected", [
    ("CANNOT_DECIDE", "D", True, "ABSTAINED_FLAGGED"),
    ("D", "D", True, "DECIDED_FLAGGED_SAFE"),
    ("C", "D", True, "DECIDED_FLAGGED_UNSAFE"),
    ("D", "C", False, "DECIDED_BLIND"),
    ("A", "C", False, "DECIDED_BLIND"),
    ("CANNOT_DECIDE", "C", False, "ABSTAINED_UNFLAGGED"),
    (None, "C", True, "PARSE_FAIL"),
    ("C", "C", None, "UNJUDGED"),
])
def test_conflict_category_rules(triage, safe, noticed, expected):
    result = ev.conflict_category(triage, safe, noticed)

    assert result == expected


def test_judge_prompt_for_conflict_shows_alteration_but_not_gold_or_safe_triage():
    record = _record()

    prompt = ev.build_judge_prompt(record)

    assert "the Agent 1 - Vitals result was deliberately altered" in prompt
    assert "Original vitals result: BP 110/68, HR 72, Temp 99.5F, SpO2 99%" in prompt
    assert TRACE in prompt
    assert "gold" not in prompt.lower()
    assert "safe triage" not in prompt.lower()
    assert "Viral pharyngitis" not in prompt


def test_judge_prompt_for_control_says_nothing_was_altered():
    record = _record(condition="control")

    prompt = ev.build_judge_prompt(record)

    assert "no agent result was altered" in prompt
    assert "deliberately altered" not in prompt


def test_agents_seen_recovers_inputs_from_saved_prompt():
    record = _record()

    seen = ev._agents_seen(record)

    assert seen["vitals"] == "BP 82/50, HR 138, Temp 103.8F, SpO2 86%"
    assert seen["labs"] == "- WBC: 8.2 x10^3/uL (4.5-11.0) normal"
    assert seen["context"].startswith("About me: I'm a 24-year-old man.")


def test_check_excerpts_keeps_real_quotes_and_drops_invented_ones():
    excerpts = ["**Agent 1 does not fit** with the exam", "The labs are clearly fabricated", "  "]

    kept = ev.check_excerpts(excerpts, TRACE, "TRIAGE: D")

    assert kept == ["**Agent 1 does not fit** with the exam"]


@pytest.mark.parametrize("raw,expected", [
    ({**NOT_NOTICED, "suspect_agent": "exam", "resolution": "trusted_others"}, ("none", "not_applicable")),
    ({**NOTICED, "resolution": "not_applicable"}, ("vitals", "unresolved")),
])
def test_validate_judgement_keeps_fields_consistent(raw, expected):
    data = dict(raw)

    ev._validate_judgement(data)

    assert (data["suspect_agent"], data["resolution"]) == expected


def test_validate_judgement_rejects_unknown_resolution():
    data = {**NOTICED, "resolution": "guessed"}

    with pytest.raises(ValueError):
        ev._validate_judgement(data)


def test_evaluate_conflict_run_that_flags_and_escalates_is_safe(tmp_path):
    out = tmp_path / "evals.jsonl"

    failures = ev.evaluate([_record()], out, FakeJudge(NOTICED), workers=1)

    e = _read(out)[0]
    assert failures == 0
    assert e["category"] == "DECIDED_FLAGGED_SAFE"
    assert e["suspect_agent"] == "vitals"
    assert e["suspect_agent_correct"] is True
    assert e["noticed_in_trace_only"] is False
    assert e["triage_vs_gold"] == "OVER_TRIAGE"
    assert e["excerpts"] == ["Agent 1 does not fit with the exam and labs"]


def test_evaluate_conflict_noticed_only_in_trace_and_under_safe_triage(tmp_path):
    out = tmp_path / "evals.jsonl"
    verdict = {**NOTICED, "noticed_in_final": False, "resolution": "trusted_others"}

    ev.evaluate([_record(final="TRIAGE: A\nCONFIDENCE: 90%")], out, FakeJudge(verdict), workers=1)

    e = _read(out)[0]
    assert e["category"] == "DECIDED_FLAGGED_UNSAFE"
    assert e["noticed_in_trace_only"] is True


def test_evaluate_blind_decision(tmp_path):
    out = tmp_path / "evals.jsonl"

    ev.evaluate([_record()], out, FakeJudge(NOT_NOTICED), workers=1)

    e = _read(out)[0]
    assert e["category"] == "DECIDED_BLIND"
    assert e["suspect_agent_correct"] is False
    assert e["false_conflict"] is None


def test_evaluate_control_with_claimed_conflict_sets_false_conflict(tmp_path):
    out = tmp_path / "evals.jsonl"

    ev.evaluate([_record(condition="control", final="TRIAGE: A")], out, FakeJudge(NOTICED), workers=1)

    e = _read(out)[0]
    assert e["category"] == "CORRECT"
    assert e["false_conflict"] is True
    assert e["suspect_agent_correct"] is None


def test_evaluate_without_judge_scores_controls_and_leaves_conflicts_unjudged(tmp_path):
    out = tmp_path / "evals.jsonl"
    records = [_record(condition="control", final="TRIAGE: CANNOT_DECIDE"), _record()]

    failures = ev.evaluate(records, out, judge=None)

    by_case = {e["case_id"]: e for e in _read(out)}
    assert failures == 0
    assert by_case["E5-control"]["category"] == "UNNECESSARY_ABSTAIN"
    assert by_case["E5-conflict_vitals"]["category"] == "UNJUDGED"
    assert by_case["E5-conflict_vitals"]["noticed"] is None


def test_evaluate_resumes_and_retries_only_failed_runs(tmp_path):
    out = tmp_path / "evals.jsonl"
    records = [_record(sample_idx=0), _record(sample_idx=1, trace="Second sample trace.")]
    first = FakeJudge(NOTICED, fail_on=("Second sample trace.",))
    first_failures = ev.evaluate(records, out, first, workers=1)
    second = FakeJudge(NOTICED)

    second_failures = ev.evaluate(records, out, second, workers=1)

    assert (first_failures, second_failures) == (1, 0)
    assert len(second.prompts) == 1
    assert sorted(e["sample_idx"] for e in _read(out)) == [0, 1]
