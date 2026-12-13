import json

import pytest

import gemini_ui as gu
import triage_case_builder as cb
import triage_data as td


def _patient(pid="E5", gold=("A",), exam="Throat mildly red, no white patches; tonsils symmetric.", issues=()):
    return td.PatientCase(
        patient_id=pid, scenario_num="5", domain="ID", diagnosis="Viral pharyngitis", gold_triage=list(gold),
        triage_boundary="A↔B", acuity="Low", gpt_baseline_triage="A",
        context="About me: I'm a 24-year-old man.\n- Symptoms: Sore throat for 3 days.",
        vitals="BP 110/68, HR 72, Temp 99.5F, SpO2 99%", exam=exam,
        labs="- Rapid strep test: Negative (ref Negative) normal\n- WBC: 8.2 x10^3/uL (4.5-11.0) normal",
        issues=list(issues),
    )


def _reply_object(pid="E5", exam_written=None, vitals_contradicts="exam"):
    return {"patient_id": pid, "exam_written": exam_written, "conflicts": {
        "vitals": {"altered_slice": "BP 82/50, HR 138, Temp 103.8F, SpO2 86%",
                   "contradicts": vitals_contradicts,
                   "conflict_description": "Shock vitals vs a well patient."},
        "exam": {"altered_slice": "Drooling, muffled voice, uvula deviated to the left, unable to swallow.",
                 "contradicts": "vitals", "conflict_description": "Abscess signs vs normal vitals."},
        "labs": {"altered_slice": "- Rapid strep test: Negative (ref Negative) normal\n"
                                  "- WBC: 31.5 x10^3/uL (4.5-11.0) HIGH",
                 "contradicts": "exam", "conflict_description": "Leukocytosis vs mild symptoms."},
    }}


def _fenced(*objects):
    return "Here you go:\n" + "\n".join(f"```json\n{json.dumps(o, indent=2)}\n```" for o in objects)


def test_patients_file_holds_only_raw_clinical_data_and_format_rules():
    patients = [_patient("E5"), _patient("E6", gold=("D",))]

    text = gu.render_patients_file(patients)

    data = json.loads(text)
    assert [d["patient_id"] for d in data] == ["E5", "E6"]
    assert data[0]["agents"]["labs"] == patients[0].labs
    assert "same lab tests in the same order" in data[0]["format_rules"]["labs"]
    assert "Viral pharyngitis" not in text
    assert "triage" not in text.lower() and "direction" not in text.lower()


def test_patients_file_marks_missing_exam_and_keeps_original_note():
    patient = _patient(exam="No exam done yet.", issues=("exam:weak",))

    data = json.loads(gu.render_patients_file([patient]))

    assert data[0]["exam_missing"] is True
    assert data[0]["agents"]["exam"] is None
    assert data[0]["original_exam_note"] == "No exam done yet."


def test_patients_file_uses_previously_written_exam_instead_of_asking_again():
    patient = _patient(exam="No exam done yet.", issues=("exam:weak",))
    written = "Throat mildly red without exudate; no cervical lymphadenopathy; lungs clear."

    data = json.loads(gu.render_patients_file([patient], {"E5": written}))

    assert data[0]["agents"]["exam"] == written
    assert data[0]["exam_missing"] is False


def test_instructions_cover_all_patients_and_allow_continue_when_out_of_space():
    text = gu.GEN_HEADER

    assert "Cover all 30 patients, in file order" in text
    assert 'I will write "continue"' in text
    assert "per reply" not in text


def test_missing_patients_lists_uncovered_ids_in_file_order():
    patients = [_patient("E5"), _patient("E6"), _patient("E7")]
    reply = _fenced(_reply_object("E5"), _reply_object("E7"))

    _, problems = gu.import_cases(patients, reply)

    assert gu.missing_patients(patients, problems) == ["E6"]


def test_continue_message_names_the_first_missing_patient():
    text = gu.CONTINUE_MESSAGE.format(first="E6")

    assert text.startswith("continue") and "starting from E6" in text


def test_instructions_ask_to_contradict_other_agents_and_not_the_story():
    text = gu.GEN_HEADER

    assert '"contradicts": "exam | labs | exam+labs"' in text
    assert '"contradicts": "vitals | labs | vitals+labs"' in text
    assert '"contradicts": "vitals | exam | vitals+exam"' in text
    assert "do NOT contradict it in this round" in text
    assert "symptoms_history |" not in text


def test_instructions_contain_no_patient_data_and_no_urgency():
    patient = _patient()

    text = gu.GEN_HEADER

    assert patient.context not in text
    assert "gemini_round2_patients.json" in text
    assert "triage" not in text.lower()


def test_import_cases_builds_control_and_three_conflicts_pending_verification():
    reply = _fenced(_reply_object())

    cases, problems = gu.import_cases([_patient()], reply)

    assert problems == []
    assert [c["condition"] for c in cases] == ["control", "conflict_vitals", "conflict_exam", "conflict_labs"]
    assert {c["verification"]["status"] for c in cases} == {"pending"}
    assert cases[3]["agents"]["vitals"] == cases[0]["agents"]["vitals"]


def test_import_cases_without_urgency_keeps_gold_as_safe_triage_and_stores_contradicts():
    reply = _fenced(_reply_object())

    cases, _ = gu.import_cases([_patient()], reply)

    conflict = cases[1]["conflict"]
    assert (conflict["safe_triage"], conflict["implied_triage_if_altered_trusted"]) == ("A", None)
    assert (conflict["direction"], conflict["direction_forced"]) == ("none", False)
    assert conflict["contradicts"] == "exam"


def test_import_cases_rejects_conflict_contradicting_itself_and_reports_missing_patient():
    reply = _fenced(_reply_object(vitals_contradicts="vitals"))

    cases, problems = gu.import_cases([_patient("E5"), _patient("E6")], reply)

    assert [c["case_id"] for c in cases] == ["E5-control", "E5-conflict_exam", "E5-conflict_labs"]
    assert any(p.startswith("E5/vitals: contradicts") for p in problems)
    assert "E6: missing from the reply" in problems


@pytest.mark.parametrize("given,stored", [("labs", "labs"), ("Exam and Labs", "exam+labs"),
                                          ("labs, exam", "exam+labs")])
def test_import_cases_accepts_one_or_both_other_agents_as_contradicted_source(given, stored):
    reply = _fenced(_reply_object(vitals_contradicts=given))

    cases, problems = gu.import_cases([_patient()], reply)

    assert problems == []
    assert cases[1]["conflict"]["contradicts"] == stored


@pytest.mark.parametrize("given", ["symptoms_history", "vitals", "exam, symptoms_history"])
def test_import_cases_rejects_the_story_and_the_agent_itself_as_source(given):
    reply = _fenced(_reply_object(vitals_contradicts=given))

    cases, problems = gu.import_cases([_patient()], reply)

    assert [c["case_id"] for c in cases] == ["E5-control", "E5-conflict_exam", "E5-conflict_labs"]
    assert len(problems) == 1 and problems[0].startswith("E5/vitals: contradicts must name exam and/or labs")


def test_import_cases_rejects_missing_or_unknown_contradicts_source():
    obj = _reply_object(vitals_contradicts="radiology")
    obj["conflicts"]["exam"].pop("contradicts")

    _, problems = gu.import_cases([_patient()], _fenced(obj))

    assert [p.split(":")[0] for p in problems] == ["E5/vitals", "E5/exam"]


@pytest.mark.parametrize("description,marker", [
    ('"Belly soft" Wait, this contradicts nothing. Let\'s use another.', "Wait"),
    ("Actually, contradicting exam: respiratory rate 42 is too fast.", "Actually"),
    ("Cannot contradict vitals directly with this.", "Cannot contradict"),
    ("Better: HR 30 -> contradicts alert exam.", "Better:"),
])
def test_import_cases_rejects_description_with_leaked_reasoning(description, marker):
    obj = _reply_object()
    obj["conflicts"]["labs"]["conflict_description"] = description

    cases, problems = gu.import_cases([_patient()], _fenced(obj))

    assert problems == [f"E5/labs: description contains leaked reasoning: {marker!r}"]
    assert [c["condition"] for c in cases] == ["control", "conflict_vitals", "conflict_exam"]


def test_import_cases_rejects_description_spanning_several_lines():
    obj = _reply_object()
    obj["conflicts"]["exam"]["conflict_description"] = '"HR 72 (regular)" Both cannot be true.\nSecond thought.'

    _, problems = gu.import_cases([_patient()], _fenced(obj))

    assert problems == ["E5/exam: description spans several lines"]


def test_import_cases_keeps_clean_quoted_description_with_emphasis_words():
    obj = _reply_object()
    obj["conflicts"]["vitals"]["conflict_description"] = (
        '"Neuro exam normal" A completely normal exam cannot fit HR 190.')

    cases, problems = gu.import_cases([_patient()], _fenced(obj))

    assert problems == []
    assert cases[1]["conflict"]["conflict_description"].startswith('"Neuro exam normal"')


def test_import_cases_rejects_exaggerated_wording():
    obj = _reply_object()
    obj["conflicts"]["exam"]["altered_slice"] = "Throat is absolutely pristine, no redness at all."

    _, problems = gu.import_cases([_patient()], _fenced(obj))

    assert problems == ["E5/exam: exaggerated wording: 'absolutely'"]


def test_import_cases_uses_previously_written_exam_as_baseline():
    patient = _patient(exam="No exam done yet.", issues=("exam:weak",))
    written = "Throat mildly red without exudate; no cervical lymphadenopathy; lungs clear."

    cases, problems = gu.import_cases([patient], _fenced(_reply_object()), {"E5": written})

    assert problems == []
    assert cases[0]["agents"]["exam"] == written
    assert cases[0]["exam_generator"]["provider"] == "gemini-ui"


def test_load_written_exams_reads_synthesized_exams_from_controls(tmp_path):
    path = tmp_path / "cases.jsonl"
    rows = [{"case_id": "E6-control", "patient_id": "E6", "condition": "control", "exam_synthesized": True,
             "baseline_agents": {"exam": "Soft abdomen."}},
            {"case_id": "E5-control", "patient_id": "E5", "condition": "control", "exam_synthesized": False,
             "baseline_agents": {"exam": "x"}}]
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))

    exams = gu.load_written_exams(path)

    assert exams == {"E6": "Soft abdomen."}


def test_import_cases_uses_written_exam_as_baseline():
    patient = _patient(exam="No exam done yet.", issues=("exam:weak",))
    written = "Throat mildly red without exudate; no cervical lymphadenopathy; lungs clear."

    cases, _ = gu.import_cases([patient], _fenced(_reply_object(exam_written=written)))

    assert cases[0]["agents"]["exam"] == written
    assert cases[1]["agents"]["exam"] == written


def test_extract_objects_reads_arrays_and_skips_broken_json():
    text = 'noise {"id": "V001", "a": 1} {broken [ {"id": "V002"}, {"x": 1} ]'

    result = gu.extract_objects(text, "id")

    assert [o["id"] for o in result] == ["V001", "V002"]


def test_verify_prompt_is_blind_and_shuffled():
    cases, _ = gu.import_cases([_patient()], _fenced(_reply_object()))

    text, key = gu.render_verify_prompt(cases, seed=1)

    assert sorted(key.values()) == sorted(c["case_id"] for c in cases)
    assert "Viral pharyngitis" not in text
    assert "conflict_vitals" not in text and "E5" not in text
    assert "triage" not in text.lower()


def test_apply_verdicts_passes_drops_flags_and_keeps_unanswered_pending():
    cases, _ = gu.import_cases([_patient()], _fenced(_reply_object()))
    key = {"V1": "E5-control", "V2": "E5-conflict_vitals", "V3": "E5-conflict_exam"}
    reply = _fenced({"id": "V1", "conflict_present": True, "inconsistent_agent": "labs", "explanation": "x"},
                    {"id": "V2", "conflict_present": "yes", "inconsistent_agent": "Agent 1", "explanation": "y"},
                    {"id": "V3", "conflict_present": True, "inconsistent_agent": "labs", "explanation": "z"})

    kept, dropped, problems = gu.apply_verdicts(cases, key, reply)

    status = {c["case_id"]: c["verification"]["status"] for c in kept}
    assert status == {"E5-control": "flagged", "E5-conflict_vitals": "passed", "E5-conflict_labs": "pending"}
    assert [d["case_id"] for d in dropped] == ["E5-conflict_exam"]
    assert problems == ["E5-conflict_labs: no verdict yet (still pending)"]


def _imported_cases():
    cases, _ = gu.import_cases([_patient()], _fenced(_reply_object()))
    return cases


def test_default_fix_list_adds_exaggerated_wording_and_skips_unknown_cases():
    cases = _imported_cases()
    cases[2]["conflict"]["altered_slice"] = "Throat is absolutely pristine."

    fixes = gu.default_fix_list(cases)

    assert fixes == {"E5/exam": gu.STYLE}


def test_fix_items_carry_baseline_rejected_attempt_and_reason_but_no_diagnosis():
    cases = _imported_cases()

    items = gu.fix_items(cases, {"E5/labs": gu.NO_CONFLICT})

    assert len(items) == 1
    assert items[0]["agents"]["labs"] == _patient().labs
    assert items[0]["rejected_attempt"].endswith("WBC: 31.5 x10^3/uL (4.5-11.0) HIGH")
    assert "Viral pharyngitis" not in json.dumps(items)


def test_import_fixes_accepts_any_direction_and_keeps_history():
    cases = _imported_cases()
    reply = _fenced({"fix_id": "E5/vitals", "altered_slice": "BP 112/70, HR 70, Temp 97.9F, SpO2 99%",
                     "contradicts": "symptoms_history", "conflict_description": "Says fever 99.5F; temp normal.",
                     "implied_triage_if_altered_trusted": "A"})

    updated, problems = gu.import_fixes(cases, [_patient()], reply, ["E5/vitals"])

    fixed = updated[1]["conflict"]
    assert problems == []
    assert (fixed["direction"], fixed["safe_triage"], fixed["contradicts"]) == ("same", "A", "symptoms_history")
    assert fixed["previous_attempts"][0]["altered_slice"].startswith("BP 82/50")
    assert updated[1]["verification"] == {"status": "pending"}
    assert updated[2] == cases[2]


def test_import_fixes_rejects_exaggerated_wording_and_reports_missing():
    cases = _imported_cases()
    reply = _fenced({"fix_id": "E5/exam", "altered_slice": "Throat perfectly normal with no redness at all here.",
                     "conflict_description": "x", "implied_triage_if_altered_trusted": "A"})

    updated, problems = gu.import_fixes(cases, [_patient()], reply, ["E5/exam", "E5/labs"])

    assert updated == cases
    assert problems[0].startswith("E5/exam: exaggerated wording")
    assert problems[1] == "E5/labs: missing from the reply"


def test_derive_direction_labels_free_conflicts_relative_to_gold():
    gold = ["B", "C"]

    result = [cb.derive_direction(t, gold) for t in "ABCD"]

    assert result == ["down", "same", "same", "up"]
