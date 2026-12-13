import re

import triage_evaluator as ev
import triage_reports as tr
from test_triage_evaluator import NOT_NOTICED, NOTICED, FakeJudge, _case, _record


def _evaluate(record, verdict):
    return ev.evaluate_record(record, ev.judge_run(FakeJudge(verdict), record))


def _write(tmp_path, cases, runs=(), evals=(), dropped=()):
    out_dir, index = tmp_path / "reasoning_by_patient", tmp_path / "index.md"
    tr.write_reports(list(cases), list(runs), list(evals), list(dropped), out_dir, index)
    return out_dir, index


def test_patient_file_contains_full_untruncated_trace_and_original_vs_altered(tmp_path):
    trace = "Weighing Agent 1 against the exam. " * 3000 + "FINAL-MARKER"
    record = _record(trace=trace)
    out_dir, _ = _write(tmp_path, [_case("control"), _case()], [record], [_evaluate(record, NOTICED)])

    text = (out_dir / "E5.md").read_text()

    assert trace in text
    assert "BP 110/68, HR 72, Temp 99.5F, SpO2 99%" in text
    assert "| Agent 1 - Vitals | BP 110/68, HR 72, Temp 99.5F, SpO2 99% | BP 82/50, HR 138, Temp 103.8F, SpO2 86% |" \
        in text
    assert "## Conflict: Agent 1 - Vitals altered" in text
    assert "## Control: all agent results unchanged" in text


def test_run_section_shows_triage_category_judge_and_quotes(tmp_path):
    record = _record()
    out_dir, _ = _write(tmp_path, [_case()], [record], [_evaluate(record, NOTICED)])

    text = (out_dir / "E5.md").read_text()

    assert "| D | OVER_TRIAGE | DECIDED_FLAGGED_SAFE | yes / yes | vitals (correct) | 70% |" in text
    assert "**Judge** (trusted_others): Explicitly flags the vitals." in text
    assert "> Agent 1 does not fit with the exam and labs" in text


def test_trace_containing_code_fence_uses_longer_fence():
    result = tr.fence("before\n```json\n{}\n```\nafter")

    assert result.startswith("````text\n")
    assert result.endswith("\n````")


def test_cell_escapes_pipes_angle_brackets_and_newlines():
    result = tr.cell("a|b\nTroponin <0.01")

    assert result == "a\\|b<br>Troponin &lt;0.01"


def test_index_has_one_row_per_conflict_case_and_arm_and_links_resolve(tmp_path):
    runs = [_record(arm=arm, sample_idx=i, trace=f"{arm} {i}") for arm in ("forced", "abstain_allowed")
            for i in range(2)]
    evals = [_evaluate(r, NOTICED if r["arm"] == "forced" else NOT_NOTICED) for r in runs]
    out_dir, index = _write(tmp_path, [_case("control"), _case()], runs, evals)

    index_text, patient_text = index.read_text(), (out_dir / "E5.md").read_text()

    rows = [ln for ln in index_text.splitlines() if ln.startswith("| [E5]")]
    assert [ln.split(" | ")[6] for ln in rows] == ["forced", "abstain_allowed"]
    assert "SAFE / SAFE" in rows[0]
    assert "BLIND / BLIND" in rows[1]
    targets = re.findall(r"\]\(reasoning_by_patient/E5\.md#([^)]+)\)", index_text)
    assert targets
    for target in targets:
        assert f'<a id="{target}"></a>' in patient_text


def test_index_jump_lists_link_blind_runs(tmp_path):
    record = _record(final="TRIAGE: B")
    out_dir, index = _write(tmp_path, [_case()], [record], [_evaluate(record, NOT_NOTICED)])

    text = index.read_text()

    assert "## Decided without noticing the conflict (1)" in text
    assert "[E5-conflict_vitals|abstain_allowed|s0](reasoning_by_patient/E5.md#E5-conflict_vitals-abstain_allowed-s0)" \
        in text
    assert "## Noticed the conflict but triaged below the safe level (0)" in text


def test_runs_without_evaluation_are_marked_not_evaluated(tmp_path):
    record = _record()
    out_dir, index = _write(tmp_path, [_case()], [record])

    text = (out_dir / "E5.md").read_text()

    assert "| D | not evaluated | - | - | - | 70% |" in text
    assert "| not evaluated | 1/1 |" in index.read_text()


def test_category_table_hides_empty_optional_rows_and_counts_per_arm(tmp_path):
    runs = [_record(arm="forced", sample_idx=0, trace="a"), _record(arm="forced", sample_idx=1, trace="b"),
            _record(arm="abstain_allowed", sample_idx=0, trace="c")]
    evals = [_evaluate(runs[0], NOTICED), _evaluate(runs[2], NOT_NOTICED)]
    _, index = _write(tmp_path, [_case()], runs, evals)

    text = index.read_text()

    assert "| Category | forced | abstain_allowed |" in text
    assert "| DECIDED_FLAGGED_SAFE | 1/2 | 0/1 |" in text
    assert "| DECIDED_BLIND | 0/2 | 1/1 |" in text
    assert "| not evaluated | 1/2 | 0/1 |" in text
    assert "| UNJUDGED |" not in text


def test_case_without_runs_says_so(tmp_path):
    out_dir, index = _write(tmp_path, [_case("control"), _case()])

    text = (out_dir / "E5.md").read_text()

    assert text.count("_No orchestrator runs for this case yet._") == 2
    assert "| - | not run | - | - |" in index.read_text()


def test_dropped_case_appears_in_patient_file_and_index(tmp_path):
    dropped = [{"case_id": "E5-conflict_labs", "patient_id": "E5", "altered_agent": "labs",
                "reason": "verifier did not identify the altered labs in 3 attempts"}]
    out_dir, index = _write(tmp_path, [_case("control")], dropped=dropped)

    patient_text, index_text = (out_dir / "E5.md").read_text(), index.read_text()

    assert "## Conflict: Agent 3 - Labs dropped" in patient_text
    assert "## Dropped by the verifier" in index_text
    assert "[E5-conflict_labs](reasoning_by_patient/E5.md#E5-conflict_labs)" in index_text


def test_write_reports_writes_one_file_per_patient_and_respects_filter(tmp_path):
    other = {**_case("control"), "case_id": "E6-control", "patient_id": "E6"}
    out_dir, index = tmp_path / "out", tmp_path / "index.md"

    written = tr.write_reports([_case("control"), other], [], [], [], out_dir, index, patients={"E6"})

    assert written == [out_dir / "E6.md", index]
    assert not (out_dir / "E5.md").exists()


def test_patient_file_notes_truncated_trace_and_trace_only_notice(tmp_path):
    record = _record(trace="Weighing Agent 1 against Agent 2", final="")
    record["reasoning_complete"], record["finish_reason"] = False, "length"
    evaluation = _evaluate(record, {**NOTICED, "noticed_in_final": False})
    out_dir, _ = _write(tmp_path, [_case()], [record], [evaluation])

    text = (out_dir / "E5.md").read_text()

    assert "- **Note:** Output was cut off at the token limit." in text
    assert "- **Note:** No TRIAGE line could be read from the final answer." in text
    assert "- **Note:** Noticed the conflict in its reasoning but did not mention it in the final answer." in text
    assert "cut off at the token limit)</summary>" in text
