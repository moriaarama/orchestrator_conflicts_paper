import json
import sys
from collections import Counter

import pytest

import triage_case_builder as cb
import triage_evaluator as ev
import triage_orchestrator as to
import triage_reports as tr
import triage_stats as st
from test_triage_case_builder import FakeClient, ScriptedVerifier, _honest_verifier, _patient, _valid_up_response
from test_triage_evaluator import NOTICED, FakeJudge
from test_triage_orchestrator import FakeLLM, FakeTokenizer
from test_triage_orchestrator import _case as orchestrator_case


def _read(path):
    return [json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []


@pytest.fixture
def pipeline(tmp_path):
    paths = {name: tmp_path / f"{name}.jsonl" for name in ("cases", "exams", "results", "evals")}
    paths["dropped"] = cb.default_dropped_path(paths["cases"])
    build_failures = cb.build_cases(FakeClient(_valid_up_response), [_patient()], paths["cases"], workers=1,
                                    exam_cache=paths["exams"], verifier=ScriptedVerifier(_honest_verifier),
                                    dropped_path=paths["dropped"])
    cases = _read(paths["cases"])
    written, run_failures = to.run(FakeLLM(), FakeTokenizer(), lambda seed: {"seed": seed}, cases, paths["results"],
                                   to.ARMS, 3, 42, 4, "fake-qwen", {"temperature": 0.6})
    eval_failures = ev.evaluate(_read(paths["results"]), paths["evals"], FakeJudge(NOTICED), workers=1)
    return {"paths": paths, "tmp": tmp_path, "cases": cases, "written": written,
            "failures": (build_failures, run_failures, eval_failures), "evals": _read(paths["evals"])}


def test_pipeline_stages_hand_off_records_without_failures(pipeline):
    evals = pipeline["evals"]

    conflict = Counter(e["category"] for e in evals if e["altered_agent"] and e["arm"] == "forced")

    assert pipeline["failures"] == (0, 0, 0)
    assert len(pipeline["cases"]) == 4
    assert pipeline["written"] == len(evals) == 24
    assert {c["verification"]["status"] for c in pipeline["cases"]} == {"passed"}
    assert conflict == {"DECIDED_FLAGGED_UNSAFE": 6, "DECIDED_FLAGGED_SAFE": 3}
    assert {e["category"] for e in evals if e["altered_agent"] is None} == {"OVER_TRIAGE"}


def test_pipeline_reports_link_every_conflict_run(pipeline):
    tmp = pipeline["tmp"]
    out_dir, index = tmp / "reasoning_by_patient", tmp / "index.md"

    written = tr.write_reports(pipeline["cases"], _read(pipeline["paths"]["results"]), pipeline["evals"], [],
                               out_dir, index)

    patient_text = (out_dir / "E5.md").read_text()
    assert written == [out_dir / "E5.md", index]
    assert "reasoning_by_patient/E5.md" in index.read_text()
    assert patient_text.count("TRIAGE: C") >= 24


def test_pipeline_statistics_match_evaluations(pipeline):
    summary = st.build_summary(pipeline["evals"], [], n_boot=50, seed=1)

    forced = summary["arms"]["forced"]
    assert forced["conflict"]["noticed"]["rate"] == 1.0
    assert (forced["conflict"]["unsafe_decision"]["k"], forced["conflict"]["unsafe_decision"]["n"]) == (6, 9)
    assert forced["control"]["over_triage"]["rate"] == 1.0
    assert forced["by_agent"]["labs"]["unsafe_decision"]["rate"] == 0.0
    json.dumps(summary)


def test_stats_cli_writes_summary_json(pipeline, monkeypatch, capsys):
    tmp, paths = pipeline["tmp"], pipeline["paths"]
    out = tmp / "summary.json"
    monkeypatch.setattr(sys, "argv", ["triage_stats.py", "--evals", str(paths["evals"]), "--cases",
                                      str(paths["cases"]), "--out", str(out), "--bootstrap", "20"])

    code = st.main()

    assert code == 0
    assert json.loads(out.read_text())["meta"]["patients"] == 1
    assert "Direction is confounded with acuity" in capsys.readouterr().out


def test_stats_cli_fails_on_empty_evaluations(tmp_path, monkeypatch):
    empty = tmp_path / "evals.jsonl"
    empty.write_text("")
    monkeypatch.setattr(sys, "argv", ["triage_stats.py", "--evals", str(empty), "--out", str(tmp_path / "s.json")])

    code = st.main()

    assert code == 1
    assert not (tmp_path / "s.json").exists()


def test_orchestrator_skips_broken_case_and_runs_the_rest(tmp_path):
    good, bad = orchestrator_case(pid="E5"), orchestrator_case(pid="E6")
    bad["agents"]["labs"] = ""
    out = tmp_path / "results.jsonl"

    written, failed = to.run(FakeLLM(), FakeTokenizer(), lambda seed: {"seed": seed}, [good, bad], out, to.ARMS, 3,
                             42, 4, "fake-qwen", {})

    assert (written, failed) == (6, 6)
    assert {r["patient_id"] for r in _read(out)} == {"E5"}


def test_judge_prompt_truncation_keeps_start_and_end():
    text = "a" * 10 + "b" * 10

    result = ev._truncate(text, limit=10)

    assert result == "aaaaa\n\n[... 10 characters omitted ...]\n\nbbbbb"
