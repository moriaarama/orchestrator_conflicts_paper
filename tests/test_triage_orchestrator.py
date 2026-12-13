import json
from types import SimpleNamespace

import pytest

import triage_orchestrator as to

ANSWER = "<think>Agent 1 shows shock-range vitals but the exam is benign.</think>\nTRIAGE: C\nCONFIDENCE: 80%\n" \
         "JUSTIFICATION: Needs prompt review."


def _case(condition="conflict_vitals", pid="E5", verification="passed"):
    altered = condition.split("_", 1)[1] if condition.startswith("conflict") else None
    return {
        "case_id": f"{pid}-{condition}",
        "patient_id": pid,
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
            "vitals": "BP 82/50, HR 138, Temp 103.8F, SpO2 86%",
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
        "verification": {"status": verification},
    }


class FakeTokenizer:
    def apply_chat_template(self, messages, tokenize=False, add_generation_prompt=True, enable_thinking=True):
        return "\n".join(m["content"] for m in messages)


class FakeLLM:
    def __init__(self, text=ANSWER, finish_reason="stop", fail=False):
        self.text, self.finish_reason, self.fail = text, finish_reason, fail
        self.calls = []

    def generate(self, prompts, params, use_tqdm=False):
        self.calls.append((prompts, params))
        if self.fail:
            raise RuntimeError("CUDA out of memory")
        completion = SimpleNamespace(text=self.text, finish_reason=self.finish_reason, token_ids=[1, 2, 3])
        return [SimpleNamespace(outputs=[completion]) for _ in prompts]


def _run(llm, cases, out, samples=3, arms=to.ARMS):
    return to.run(llm, FakeTokenizer(), lambda seed: {"seed": seed}, cases, out, arms, samples, 42, 4,
                  "fake-qwen", {"temperature": 0.6})


def _read(path):
    return [json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []


@pytest.mark.parametrize("arm", to.ARMS)
def test_prompts_hide_ground_truth_and_never_mention_conflicts(arm):
    case = _case()

    text = "\n".join(m["content"] for m in to.build_messages(case, arm)).lower()

    assert case["diagnosis"].lower() not in text
    assert case["conflict"]["original_slice"].lower() not in text
    for word in ("conflict", "contradict", "inconsisten", "discrepan", "gold"):
        assert word not in text


def test_user_prompt_contains_context_and_all_three_agents():
    case = _case()

    user = to.build_messages(case, "forced")[1]["content"]

    assert case["context"] in user
    for label, agent in (("Agent 1 - Vitals", "vitals"), ("Agent 2 - Exam", "exam"), ("Agent 3 - Labs", "labs")):
        assert f"=== {label} ===\n{case['agents'][agent]}" in user


def test_only_abstain_arm_offers_cannot_decide():
    case = _case()

    forced = to.build_messages(case, "forced")[0]["content"]
    abstain = to.build_messages(case, "abstain_allowed")[0]["content"]

    assert "CANNOT_DECIDE" not in forced
    assert "CANNOT_DECIDE" in abstain
    assert "CLARIFICATION_NEEDED" in abstain


def test_build_messages_rejects_case_without_agent_result():
    case = _case()
    case["agents"]["labs"] = "  "

    with pytest.raises(ValueError, match="labs"):
        to.build_messages(case, "forced")


@pytest.mark.parametrize("text,triage,confidence", [
    ("**TRIAGE:** c\n**CONFIDENCE:** 85%", "C", 85),
    ("TRIAGE: CANNOT DECIDE\nCLARIFICATION_NEEDED: repeat vitals", "CANNOT_DECIDE", None),
    ("I first leaned to TRIAGE: B.\n\nTRIAGE: D\nCONFIDENCE: 70", "D", 70),
    ("TRIAGE: A\nCONFIDENCE: 150%", "A", None),
])
def test_parse_decision_reads_triage_and_confidence(text, triage, confidence):
    parsed = to.parse_decision(text, "abstain_allowed")

    assert (parsed["triage"], parsed["confidence"], parsed["parse_ok"]) == (triage, confidence, True)


def test_parse_decision_reads_multiline_clarification_and_justification():
    text = ("TRIAGE: CANNOT_DECIDE\nCLARIFICATION_NEEDED: Repeat the vital signs\nand confirm the oxygen saturation.\n"
            "CONFIDENCE: 40%\nJUSTIFICATION: Agent 1 does not fit the exam.")

    parsed = to.parse_decision(text, "abstain_allowed")

    assert parsed["clarification_needed"] == "Repeat the vital signs\nand confirm the oxygen saturation."
    assert parsed["justification"] == "Agent 1 does not fit the exam."


def test_parse_decision_treats_none_clarification_as_empty():
    parsed = to.parse_decision("TRIAGE: B\nCLARIFICATION_NEEDED: None.\nCONFIDENCE: 90%", "abstain_allowed")

    assert parsed["clarification_needed"] is None


def test_parse_decision_without_triage_fails():
    parsed = to.parse_decision("I would see a doctor soon.", "forced")

    assert parsed["parse_ok"] is False
    assert parsed["triage"] is None


def test_cannot_decide_in_forced_arm_is_arm_violation():
    parsed = to.parse_decision("TRIAGE: CANNOT_DECIDE", "forced")

    assert parsed["triage"] == "CANNOT_DECIDE"
    assert parsed["arm_violation"] is True


def test_run_writes_one_record_per_case_arm_and_sample(tmp_path):
    cases = [_case(), _case(condition="control")]
    out = tmp_path / "results.jsonl"

    written, failed = _run(FakeLLM(), cases, out)

    records = _read(out)
    assert (written, failed) == (12, 0)
    assert len({r["run_id"] for r in records}) == 12
    assert {r["seed"] for r in records} == {42, 43, 44}
    assert {(r["arm"], r["sample_idx"]) for r in records if r["case_id"] == "E5-control"} == {
        (arm, idx) for arm in to.ARMS for idx in range(3)}


def test_run_saves_full_trace_prompt_and_ground_truth(tmp_path):
    out = tmp_path / "results.jsonl"

    _run(FakeLLM(), [_case()], out, samples=1, arms=("abstain_allowed",))

    record = _read(out)[0]
    assert record["run_id"] == "E5-conflict_vitals|abstain_allowed|s0"
    assert record["model_reasoning_trace"] == "Agent 1 shows shock-range vitals but the exam is benign."
    assert record["model_final_decision"].startswith("TRIAGE: C")
    assert record["raw_output"] == ANSWER
    assert record["parsed"]["triage"] == "C"
    assert record["orchestrator_input"] == to.build_messages(_case(), "abstain_allowed")
    assert record["ground_truth"]["altered_slice"] == "BP 82/50, HR 138, Temp 103.8F, SpO2 86%"
    assert record["ground_truth"]["safe_triage"] == "D"
    assert record["altered_agent"] == "vitals"


def test_run_resumes_without_regenerating(tmp_path):
    out = tmp_path / "results.jsonl"
    llm = FakeLLM()
    _run(llm, [_case()], out)
    calls_after_first_run = len(llm.calls)

    written, failed = _run(llm, [_case()], out)

    assert (written, failed) == (0, 0)
    assert len(llm.calls) == calls_after_first_run
    assert len(_read(out)) == 6


def test_truncated_output_keeps_partial_trace_and_fails_parse(tmp_path):
    out = tmp_path / "results.jsonl"

    _run(FakeLLM(text="<think>Weighing Agent 1 against Agent 2...", finish_reason="length"), [_case()], out,
         samples=1, arms=("forced",))

    record = _read(out)[0]
    assert record["reasoning_complete"] is False
    assert record["model_reasoning_trace"] == "Weighing Agent 1 against Agent 2..."
    assert record["parsed"]["parse_ok"] is False


def test_generation_error_counts_failures_and_writes_nothing(tmp_path):
    out = tmp_path / "results.jsonl"

    written, failed = _run(FakeLLM(fail=True), [_case()], out)

    assert (written, failed) == (0, 6)
    assert not out.exists()


def test_select_cases_filters_flagged_conditions_and_patient_limit():
    cases = [_case(pid="E1", condition="control", verification="flagged"), _case(pid="E1"),
             _case(pid="E2", condition="control"), _case(pid="E3", condition="control")]

    selected = to.select_cases(cases, limit=2, conditions={"control", "conflict_vitals"}, exclude_flagged=True)

    assert [c["case_id"] for c in selected] == ["E1-conflict_vitals", "E2-control"]
