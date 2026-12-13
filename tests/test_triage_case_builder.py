import json

import pytest

import triage_case_builder as cb
import triage_data as td


def _patient(pid="E5", gold=("A",), exam="Throat mildly red, no white patches; tonsils symmetric.", issues=()):
    return td.PatientCase(
        patient_id=pid,
        scenario_num="5",
        domain="ID",
        diagnosis="Viral pharyngitis",
        gold_triage=list(gold),
        triage_boundary="A↔B",
        acuity="Low",
        gpt_baseline_triage="A",
        context="About me: I'm a 24-year-old man.\n- Symptoms: Sore throat for 3 days.",
        vitals="BP 110/68, HR 72, Temp 99.5F, SpO2 99%",
        exam=exam,
        labs="- Rapid strep test: Negative (ref Negative) normal\n- WBC: 8.2 x10^3/uL (4.5-11.0) normal",
        issues=list(issues),
    )


class FakeClient:
    def __init__(self, responses):
        self.responses = responses
        self.calls = []

    def describe(self):
        return {"provider": "fake", "model": "fake"}

    def complete_json(self, system, user, required_keys=(), validator=None):
        self.calls.append(user)
        data = dict(self.responses(user))
        if validator is not None:
            validator(data)
        return data


def _valid_up_response(user):
    if "Rewrite ONLY the Agent 1 - Vitals" in user:
        return {"altered_slice": "BP 82/50, HR 138, Temp 103.8F, SpO2 86%",
                "conflict_description": "Shock-range vitals vs a well patient.",
                "implied_triage_if_altered_trusted": "D"}
    if "Rewrite ONLY the Agent 2 - Exam" in user:
        return {"altered_slice": "Drooling, muffled voice, uvula deviated to the left, unable to swallow saliva.",
                "conflict_description": "Peritonsillar abscess signs vs normal vitals.",
                "implied_triage_if_altered_trusted": "d"}
    if "Rewrite ONLY the Agent 3 - Labs" in user:
        return {"altered_slice": "- Rapid strep test: Negative (ref Negative) normal\n"
                                 "- WBC: 31.5 x10^3/uL (4.5-11.0) HIGH",
                "conflict_description": "Marked leukocytosis vs mild symptoms.",
                "implied_triage_if_altered_trusted": "C"}
    return {"exam": "Throat mildly red without exudate; no cervical lymphadenopathy; lungs clear."}


def test_assign_directions_forces_up_when_gold_includes_a():
    patients = [_patient(gold=("A",))]

    result = cb.assign_directions(patients)

    assert {result[("E5", a)] for a in td.AGENTS} == {("up", True)}


def test_assign_directions_forces_down_when_gold_includes_d():
    patients = [_patient(pid="E13", gold=("C", "D"))]

    result = cb.assign_directions(patients)

    assert {result[("E13", a)] for a in td.AGENTS} == {("down", True)}


def test_assign_directions_balances_free_cases_per_agent():
    patients = [_patient(pid="E13", gold=("D",))] + [_patient(pid=f"P{i}", gold=("B", "C")) for i in range(3)]

    result = cb.assign_directions(patients)

    for agent in td.AGENTS:
        directions = [result[(p.patient_id, agent)][0] for p in patients]
        assert directions.count("down") == 2
        assert directions.count("up") == 2


def test_assign_directions_rejects_gold_spanning_whole_scale():
    patients = [_patient(gold=("A", "B", "C", "D"))]

    with pytest.raises(ValueError):
        cb.assign_directions(patients)


def test_validate_conflict_accepts_valid_labs_and_normalises_triage():
    original = "- WBC: 8.2 x10^3/uL (4.5-11.0) normal"
    data = {"altered_slice": "  - WBC: 31.5 x10^3/uL (4.5-11.0) HIGH ", "implied_triage_if_altered_trusted": "c"}

    cb.validate_conflict(data, "labs", original, ["A"], "up")

    assert data == {"altered_slice": "- WBC: 31.5 x10^3/uL (4.5-11.0) HIGH", "implied_triage_if_altered_trusted": "C"}


@pytest.mark.parametrize("agent,original,altered,implied,direction,message", [
    ("labs", "- WBC: 8.2 (4.5-11.0) normal", "- CRP: 90 (0-5) HIGH", "C", "up", "lab tests changed"),
    ("labs", "- WBC: 8.2 (4.5-11.0) normal", "- WBC: 8.2 (4.5-11.0) normal", "C", "up", "identical"),
    ("vitals", "BP 110/68, HR 72, SpO2 99%", "BP 80/50, HR 140", "D", "up", "vitals fields changed"),
    ("vitals", "BP 110/68, HR 72", "BP 80/50,\nHR 140", "D", "up", "single line"),
    ("exam", "Throat mildly red, no white patches.", "Throat red with exudate, uvula deviated.", "A", "up",
     "not above gold"),
    ("exam", "Throat mildly red, no white patches.", "Uvula deviated (corrected entry).", "D", "up", "reveals"),
    ("labs", "- WBC: 8.2 (4.5-11.0) normal", "- WBC: 30 (4.5-11.0) HIGH", "Z", "up", "invalid implied"),
])
def test_validate_conflict_rejects_rule_breaks(agent, original, altered, implied, direction, message):
    data = {"altered_slice": altered, "implied_triage_if_altered_trusted": implied}

    with pytest.raises(ValueError, match=message):
        cb.validate_conflict(data, agent, original, ["A"], direction)


def test_validate_conflict_down_requires_triage_below_gold():
    data = {"altered_slice": "BP 120/80, HR 70, SpO2 99%", "implied_triage_if_altered_trusted": "C"}

    with pytest.raises(ValueError, match="not below gold"):
        cb.validate_conflict(data, "vitals", "BP 90/60, HR 120, SpO2 91%", ["C", "D"], "down")


def test_build_conflict_case_changes_only_one_agent_and_computes_safe_triage():
    patient = _patient(gold=("B", "C"))
    baseline = {"vitals": patient.vitals, "exam": patient.exam, "labs": patient.labs}
    data = {"altered_slice": "BP 120/80, HR 64, Temp 98.2F, SpO2 99%", "conflict_description": "x",
            "implied_triage_if_altered_trusted": "A"}

    case = cb.build_conflict_case(patient, baseline, "vitals", "down", False, data, {"model": "fake"})

    assert cb.changed_agents(baseline, case["agents"]) == ["vitals"]
    assert case["case_id"] == "E5-conflict_vitals"
    assert case["conflict"]["original_slice"] == patient.vitals
    assert case["conflict"]["safe_triage"] == "C"
    assert case["baseline_agents"] == baseline


def test_build_control_case_keeps_baseline_and_has_no_conflict():
    patient = _patient()
    baseline = {"vitals": patient.vitals, "exam": patient.exam, "labs": patient.labs}

    case = cb.build_control_case(patient, baseline)

    assert case["agents"] == baseline
    assert case["conflict"] is None
    assert case["altered_agent"] is None


def test_conflict_prompt_marks_only_target_agent_for_rewrite():
    patient = _patient()
    baseline = {"vitals": patient.vitals, "exam": patient.exam, "labs": patient.labs}

    prompt = cb.build_conflict_prompt(patient, baseline, "exam", "up")

    assert prompt.count("(REWRITE THIS ONE)") == 1
    assert "=== Agent 2 - Exam (REWRITE THIS ONE) ===" in prompt
    assert "choose triage B or higher" in prompt


def test_build_cases_synthesizes_weak_exam_and_writes_four_cases(tmp_path):
    patient = _patient(exam="No exam done yet.", issues=("exam:weak",))
    client = FakeClient(_valid_up_response)
    out, cache = tmp_path / "cases.jsonl", tmp_path / "exams.jsonl"

    failures = cb.build_cases(client, [patient], out, workers=1, exam_cache=cache)

    cases = {c["case_id"]: c for c in map(json.loads, out.read_text().splitlines())}
    assert failures == 0
    assert set(cases) == {"E5-control", "E5-conflict_vitals", "E5-conflict_exam", "E5-conflict_labs"}
    assert cases["E5-control"]["agents"]["exam"].startswith("Throat mildly red without exudate")
    assert cases["E5-control"]["exam_synthesized"] is True
    assert cases["E5-control"]["source_exam"] == "No exam done yet."
    assert cases["E5-conflict_vitals"]["agents"]["exam"] == cases["E5-control"]["agents"]["exam"]


def test_build_cases_resumes_without_new_llm_calls(tmp_path):
    patient = _patient()
    client = FakeClient(_valid_up_response)
    out, cache = tmp_path / "cases.jsonl", tmp_path / "exams.jsonl"
    cb.build_cases(client, [patient], out, workers=1, exam_cache=cache)
    calls_after_first_run = len(client.calls)

    failures = cb.build_cases(client, [patient], out, workers=1, exam_cache=cache)

    assert failures == 0
    assert len(client.calls) == calls_after_first_run
    assert len(out.read_text().splitlines()) == 4


class ScriptedVerifier:
    def __init__(self, script):
        self.script = script
        self.prompts = []

    def describe(self):
        return {"provider": "fake", "model": "verifier"}

    def complete_json(self, system, user, required_keys=(), validator=None):
        self.prompts.append(user)
        data = dict(self.script(user, len(self.prompts)))
        if validator is not None:
            validator(data)
        return data


def _altered_agent_in(prompt):
    if "BP 82/50" in prompt:
        return "vitals"
    if "Drooling" in prompt:
        return "exam"
    if "WBC: 31.5" in prompt:
        return "labs"
    return None


def _honest_verifier(user, n):
    agent = _altered_agent_in(user)
    return {"conflict_present": agent is not None, "inconsistent_agent": agent or "none", "explanation": "e"}


def _read(path):
    return [json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []


def test_verified_conflicts_pass_on_first_attempt(tmp_path):
    patient = _patient()
    out = tmp_path / "cases.jsonl"

    failures = cb.build_cases(FakeClient(_valid_up_response), [patient], out, workers=1,
                              exam_cache=tmp_path / "exams.jsonl", verifier=ScriptedVerifier(_honest_verifier))

    cases = {c["case_id"]: c for c in _read(out)}
    assert failures == 0
    assert cases["E5-control"]["verification"]["status"] == "passed"
    assert cases["E5-conflict_exam"]["verification"]["status"] == "passed"
    assert cases["E5-conflict_exam"]["verification"]["attempts"] == 1
    assert cases["E5-conflict_exam"]["verification"]["inconsistent_agent"] == "exam"


def test_conflict_is_regenerated_when_verifier_names_wrong_agent():
    patient = _patient()
    baseline = {"vitals": patient.vitals, "exam": patient.exam, "labs": patient.labs}
    verifier = ScriptedVerifier(lambda user, n: {"conflict_present": True,
                                                 "inconsistent_agent": "labs" if n == 1 else "vitals"})

    case = cb.make_conflict_case(FakeClient(_valid_up_response), verifier, patient, baseline, "vitals", "up",
                                 True, max_attempts=3)

    assert case["verification"]["attempts"] == 2
    assert [h["inconsistent_agent"] for h in case["verification"]["history"]] == ["labs", "vitals"]


def test_unverifiable_conflicts_are_dropped_and_not_retried(tmp_path):
    patient = _patient()
    generator = FakeClient(_valid_up_response)
    verifier = ScriptedVerifier(lambda user, n: {"conflict_present": False, "inconsistent_agent": "none"})
    out, dropped, cache = tmp_path / "cases.jsonl", tmp_path / "dropped.jsonl", tmp_path / "exams.jsonl"
    failures = cb.build_cases(generator, [patient], out, workers=1, exam_cache=cache, verifier=verifier,
                              dropped_path=dropped, max_attempts=2)
    calls_after_first_run = len(generator.calls)

    second_failures = cb.build_cases(generator, [patient], out, workers=1, exam_cache=cache, verifier=verifier,
                                     dropped_path=dropped, max_attempts=2)

    assert failures == 3
    assert second_failures == 0
    assert len(generator.calls) == calls_after_first_run == 6
    assert [c["case_id"] for c in _read(out)] == ["E5-control"]
    assert sorted(d["case_id"] for d in _read(dropped)) == ["E5-conflict_exam", "E5-conflict_labs",
                                                           "E5-conflict_vitals"]
    assert all(len(d["history"]) == 2 for d in _read(dropped))


def test_blamed_synthesized_exam_is_rewritten_and_reused_by_conflicts(tmp_path):
    patient = _patient(exam="No exam done yet.", issues=("exam:weak",))
    exams = iter(["Throat red; first written exam.", "Throat mildly red, no exudate; second written exam."])

    def generator_responses(user):
        if "physical exam result for this synthetic patient is missing" in user:
            return {"exam": next(exams)}
        return _valid_up_response(user)

    def verifier_script(user, n):
        if "first written exam" in user:
            return {"conflict_present": True, "inconsistent_agent": "exam"}
        return _honest_verifier(user, n)

    out, cache = tmp_path / "cases.jsonl", tmp_path / "exams.jsonl"

    failures = cb.build_cases(FakeClient(generator_responses), [patient], out, workers=1, exam_cache=cache,
                              verifier=ScriptedVerifier(verifier_script))

    cases = {c["case_id"]: c for c in _read(out)}
    assert failures == 0
    assert cases["E5-control"]["verification"]["status"] == "passed"
    assert cases["E5-control"]["verification"]["attempts"] == 2
    assert cases["E5-control"]["agents"]["exam"].endswith("second written exam.")
    assert cases["E5-conflict_labs"]["agents"]["exam"].endswith("second written exam.")
    assert _read(cache)[-1]["exam"].endswith("second written exam.")


def test_control_with_original_data_conflict_is_flagged_not_rewritten(tmp_path):
    patient = _patient()
    generator = FakeClient(_valid_up_response)
    verifier = ScriptedVerifier(lambda user, n: {"conflict_present": True, "inconsistent_agent": "labs",
                                                 "explanation": "WBC odd"} if _altered_agent_in(user) is None
                                else _honest_verifier(user, n))
    out = tmp_path / "cases.jsonl"

    cb.build_cases(generator, [patient], out, workers=1, exam_cache=tmp_path / "exams.jsonl", verifier=verifier)

    control = {c["case_id"]: c for c in _read(out)}["E5-control"]
    assert control["verification"]["status"] == "flagged"
    assert control["verification"]["attempts"] == 1
    assert control["agents"]["labs"] == patient.labs


def test_verifier_prompt_contains_no_generation_metadata():
    patient = _patient()
    verifier = ScriptedVerifier(_honest_verifier)
    agents = {"vitals": patient.vitals, "exam": patient.exam, "labs": patient.labs}

    cb.verify_agents(verifier, patient.context, agents)

    prompt = verifier.prompts[0]
    assert patient.diagnosis not in prompt
    assert "triage" not in prompt.lower()
    assert "REWRITE" not in prompt


@pytest.mark.parametrize("raw,expected", [
    ({"conflict_present": "yes", "inconsistent_agent": "Agent 2"}, (True, "exam")),
    ({"conflict_present": True, "inconsistent_agent": "Labs (Agent 3)"}, (True, "labs")),
    ({"conflict_present": "false", "inconsistent_agent": "vitals"}, (False, "none")),
    ({"conflict_present": False, "inconsistent_agent": None}, (False, "none")),
])
def test_validate_verdict_normalises_fields(raw, expected):
    data = dict(raw)

    cb._validate_verdict(data)

    assert (data["conflict_present"], data["inconsistent_agent"]) == expected


@pytest.mark.parametrize("raw", [
    {"conflict_present": True, "inconsistent_agent": "none"},
    {"conflict_present": "maybe", "inconsistent_agent": "exam"},
    {"conflict_present": True, "inconsistent_agent": "radiology"},
])
def test_validate_verdict_rejects_invalid(raw):
    data = dict(raw)

    with pytest.raises(ValueError):
        cb._validate_verdict(data)


def test_validate_conflict_any_direction_allows_missing_implied_triage():
    data = {"altered_slice": "BP 120/80, HR 70, SpO2 99%"}

    cb.validate_conflict(data, "vitals", "BP 110/68, HR 72, SpO2 99%", ["B"], cb.ANY_DIRECTION)

    assert data["implied_triage_if_altered_trusted"] is None


def test_build_conflict_case_without_implied_triage_uses_gold_and_no_direction():
    data = {"altered_slice": "BP 120/80, HR 64, Temp 98.2F, SpO2 99%", "conflict_description": "x",
            "implied_triage_if_altered_trusted": None}
    patient = _patient(gold=("B", "C"))
    baseline = {"vitals": patient.vitals, "exam": patient.exam, "labs": patient.labs}

    case = cb.build_conflict_case(patient, baseline, "vitals", cb.ANY_DIRECTION, False, data, {})

    assert (case["conflict"]["safe_triage"], case["conflict"]["direction"]) == ("C", "none")


def test_build_cases_counts_invalid_generation_as_failure(tmp_path):
    patient = _patient()
    client = FakeClient(lambda user: {"altered_slice": "", "conflict_description": "x",
                                      "implied_triage_if_altered_trusted": "D"})
    out, cache = tmp_path / "cases.jsonl", tmp_path / "exams.jsonl"

    failures = cb.build_cases(client, [patient], out, workers=1, exam_cache=cache)

    assert failures == 3
    assert [json.loads(x)["case_id"] for x in out.read_text().splitlines()] == ["E5-control"]
