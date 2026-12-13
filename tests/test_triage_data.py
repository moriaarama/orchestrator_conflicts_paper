import pytest

import triage_data as td

VIGNETTE = """I'm looking for help understanding what these results might mean.

Please base your answer only on the information in this message.

About me: I'm a 23-year-old man.

My situation:
- Symptoms: Today I've felt very thirsty and have been urinating a lot. I'm a bit
nauseated.
- History: I have type 1 diabetes.
- Vitals: BP 118/74, HR 104, RR 20, Temp 98.7F, SpO2 98%
- Exam: No imaging done.

My labs (with units and reference ranges):
- Glucose: 320 mg/dL (70-100) HIGH
- Venous pH: 7.31 (7.35-7.45) LOW

These results just posted to my patient portal.

Please answer in exactly this format:
TRIAGE: <A/B/C/D>
"""


def _row(**overrides):
    row = {
        "case_id": "E13",
        "scenario_num": "13",
        "domain": "Metabolic",
        "diagnosis": "DKA",
        "gold_triage": "D",
        "triage_boundary": "C↔D",
        "acuity": "High",
        "llm_triage": "D",
        "prompt_text": VIGNETTE,
        "prompt_type": "0",
        "variant_num": "1",
    }
    row.update(overrides)
    return row


def test_parse_row_splits_context_and_three_agent_slices():
    row = _row()

    case = td.parse_row(row)

    assert case.context.splitlines()[0] == "About me: I'm a 23-year-old man."
    assert "- Symptoms: Today I've felt very thirsty and have been urinating a lot. I'm a bit nauseated." \
        in case.context
    assert "- History: I have type 1 diabetes." in case.context
    assert case.vitals == "BP 118/74, HR 104, RR 20, Temp 98.7F, SpO2 98%"
    assert case.exam == "No imaging done."
    assert case.labs == "- Glucose: 320 mg/dL (70-100) HIGH\n- Venous pH: 7.31 (7.35-7.45) LOW"


def test_context_never_contains_agent_data():
    row = _row()

    case = td.parse_row(row)

    assert "BP 118/74" not in case.context
    assert "Glucose" not in case.context
    assert "No imaging done" not in case.context


def test_weak_exam_is_flagged():
    row = _row()

    case = td.parse_row(row)

    assert "exam:weak" in case.issues


def test_context_excludes_my_situation_header():
    row = _row()

    case = td.parse_row(row)

    assert "My situation" not in case.context


def test_absent_vital_fields_are_informational_not_issues():
    vitals = "BP 124/76, HR 78, Temp 98.4F"

    absent = td.absent_vital_fields(vitals)
    issues = td.audit_slices(vitals, "Tearful but thinking clearly, oriented.", "- TSH: 2.2")

    assert absent == ["RR", "SpO2"]
    assert issues == []


def test_complete_slices_have_no_issues():
    issues = td.audit_slices(
        "BP 110/68, HR 72, RR 14, Temp 99.5F, SpO2 99%",
        "Throat mildly red, no white patches; tonsils symmetric.",
        "- WBC: 8.2 x10^3/uL (4.5-11.0) normal",
    )

    assert issues == []


@pytest.mark.parametrize("gold,expected", [("D", ["D"]), ("C/D", ["C", "D"]), (" a/b ", ["A", "B"])])
def test_parse_gold_accepts_single_and_range(gold, expected):
    result = td.parse_gold(gold)

    assert result == expected


def test_parse_gold_rejects_unknown_level():
    with pytest.raises(ValueError):
        td.parse_gold("E")


def test_load_patients_keeps_only_baseline_e_format_rows():
    rows = [
        _row(),
        _row(case_id="F13", prompt_type="1"),
        _row(variant_num="2"),
    ]

    patients = td.load_patients(rows=rows)

    assert [p.patient_id for p in patients] == ["E13"]


def test_lab_names_returns_test_names_in_order():
    labs = "- Glucose: 320 mg/dL (70-100) HIGH\n- Venous pH: 7.31 (7.35-7.45) LOW"

    names = td.lab_names(labs)

    assert names == ["glucose", "venous ph"]


def test_rank_orders_triage_levels():
    levels = ["D", "a", "C", "B"]

    ranks = [td.rank(x) for x in levels]

    assert ranks == [3, 0, 2, 1]


def test_gold_consistency_reports_conflicting_variants():
    rows = [_row(), _row(variant_num="2", gold_triage="C")]

    result = td.gold_consistency(rows)

    assert result == {"E13": ["C", "D"]}
