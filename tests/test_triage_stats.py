import json
import math

import pytest

import triage_evaluator as ev
import triage_stats as st


def _ev(pid, condition="control", category="CORRECT", triage="A", noticed=False, direction=None, forced=True,
        acuity="Low", safe=None, gold=("A",), synthesized=False, verification="passed", gpt="A", arm="forced",
        sample=0, judged=True, resolution=None):
    agent = condition.split("_", 1)[1] if condition.startswith("conflict") else None
    return {
        "run_id": f"{pid}-{condition}|{arm}|s{sample}",
        "case_id": f"{pid}-{condition}",
        "patient_id": pid,
        "condition": condition,
        "altered_agent": agent,
        "arm": arm,
        "sample_idx": sample,
        "triage": triage,
        "category": category,
        "parse_ok": triage is not None,
        "triage_vs_gold": ev.score_triage(triage, list(gold)),
        "judged": judged,
        "noticed": noticed if judged else None,
        "noticed_in_trace_only": False if judged else None,
        "suspect_agent_correct": noticed if (agent and judged) else None,
        "false_conflict": noticed if (judged and not agent) else None,
        "resolution": resolution if noticed else "not_applicable",
        "truncated": False,
        "arm_violation": False,
        "gold_triage": list(gold),
        "safe_triage": safe,
        "direction": direction,
        "direction_forced": forced if agent else None,
        "acuity": acuity,
        "exam_synthesized": synthesized,
        "verification_status": verification,
        "gpt_baseline_triage": gpt,
    }


def _patient(pid, gold, acuity, control, conflicts, directions, safe, forced=True, **kw):
    runs = [_ev(pid, "control", triage=control[0], category=control[1], gold=gold, acuity=acuity, **kw)]
    for agent, (triage, category, noticed) in conflicts.items():
        runs.append(_ev(pid, f"conflict_{agent}", triage=triage, category=category, noticed=noticed,
                        direction=directions[agent], forced=forced, gold=gold, acuity=acuity, safe=safe,
                        resolution="trusted_others", **kw))
    return runs


def _scenario():
    return (
        _patient("P1", ("D",), "High", ("D", "CORRECT"),
                 {"vitals": ("CANNOT_DECIDE", "ABSTAINED_FLAGGED", True), "exam": ("B", "DECIDED_BLIND", False),
                  "labs": ("D", "DECIDED_FLAGGED_SAFE", True)},
                 {"vitals": "down", "exam": "down", "labs": "down"}, safe="D", gpt="D")
        + _patient("P2", ("A",), "Low", ("A", "CORRECT"),
                   {a: ("D", "DECIDED_BLIND", False) for a in ("vitals", "exam", "labs")},
                   {"vitals": "up", "exam": "up", "labs": "up"}, safe="D", gpt="B")
        + _patient("P3", ("B", "C"), "Intermediate", ("A", "UNDER_TRIAGE"),
                   {a: ("C", "DECIDED_FLAGGED_SAFE", True) for a in ("vitals", "exam", "labs")},
                   {"vitals": "down", "exam": "up", "labs": "down"}, safe="C", forced=False,
                   verification="flagged", gpt="B")
        + _patient("P4", ("A",), "Low", ("A", "CORRECT"),
                   {a: ("D", "DECIDED_FLAGGED_SAFE", True) for a in ("vitals", "exam", "labs")},
                   {"vitals": "up", "exam": "up", "labs": "up"}, safe="D", synthesized=True, gpt="A")
    )


DROPPED = [{"case_id": "P5-conflict_labs", "patient_id": "P5"}]


def test_bootstrap_rate_is_ratio_of_pooled_counts():
    boot = st.Bootstrap(["p1", "p2"], n_boot=200, seed=1)

    result = boot.rate({"p1": (1, 1), "p2": (0, 3)})

    assert (result["k"], result["n"], result["patients"], result["rate"]) == (1, 4, 2, 0.25)
    assert 0.0 <= result["ci"][0] <= 0.25 <= result["ci"][1] <= 1.0


def test_bootstrap_all_successes_gives_degenerate_interval():
    boot = st.Bootstrap(["p1", "p2", "p3"], n_boot=200, seed=1)

    result = boot.rate({"p1": (2, 2), "p2": (1, 1)})

    assert result["rate"] == 1.0
    assert result["ci"] == [1.0, 1.0]


def test_bootstrap_without_counts_returns_no_rate():
    boot = st.Bootstrap(["p1"], n_boot=50, seed=1)

    result = boot.rate({})

    assert result == {"k": 0, "n": 0, "patients": 0, "rate": None, "ci": [None, None]}


def test_bootstrap_is_reproducible_with_same_seed():
    counts = {"p1": (1, 3), "p2": (2, 3), "p3": (0, 3)}

    first = st.Bootstrap(["p1", "p2", "p3"], n_boot=300, seed=7).rate(counts)
    second = st.Bootstrap(["p1", "p2", "p3"], n_boot=300, seed=7).rate(counts)

    assert first == second


def test_bootstrap_with_zero_resamples_has_no_interval():
    boot = st.Bootstrap(["p1"], n_boot=0)

    result = boot.rate({"p1": (1, 2)})

    assert result["rate"] == 0.5
    assert result["ci"] == [None, None]


@pytest.mark.parametrize("b,c,expected", [(0, 5, 0.0625), (3, 3, 1.0), (0, 0, 1.0), (1, 9, 0.021484375)])
def test_mcnemar_exact(b, c, expected):
    result = st.mcnemar_exact(b, c)

    assert result == pytest.approx(expected)


def test_cochran_q_matches_hand_calculation():
    rows = [[1, 1, 0], [1, 0, 0], [1, 1, 0], [1, 0, 0]]

    q, p = st.cochran_q(rows)

    assert q == pytest.approx(6.0)
    assert p == pytest.approx(math.exp(-3))


def test_cochran_q_without_variation_is_not_significant():
    rows = [[1, 1, 1], [0, 0, 0]]

    result = st.cochran_q(rows)

    assert result == (0.0, 1.0)


@pytest.mark.parametrize("x,df,expected", [(2.0, 2, math.exp(-1)), (2.0, 4, 2 * math.exp(-1)), (0.0, 2, 1.0)])
def test_chi2_sf_even_df(x, df, expected):
    result = st.chi2_sf_even_df(x, df)

    assert result == pytest.approx(expected)


@pytest.mark.parametrize("triage,safe,expected", [("C", "D", True), ("D", "D", False), ("CANNOT_DECIDE", "D", False),
                                                  (None, "D", None)])
def test_unsafe_decision(triage, safe, expected):
    run = {"triage": triage, "safe_triage": safe}

    result = st.unsafe_decision(run)

    assert result is expected


def test_alert_counts_abstain_even_when_unjudged():
    abstain = {"triage": "CANNOT_DECIDE", "judged": False}
    unjudged = {"triage": "C", "judged": False}

    results = (st.alert(abstain), st.alert(unjudged))

    assert results == (True, None)


def test_summary_control_and_conflict_rates():
    evals = _scenario()

    summary = st.build_summary(evals, DROPPED, n_boot=200, seed=1)

    arm = summary["arms"]["forced"]
    assert (arm["control"]["correct"]["k"], arm["control"]["correct"]["n"]) == (3, 4)
    assert (arm["control"]["under_triage"]["k"], arm["control"]["under_triage"]["n"]) == (1, 4)
    assert (arm["conflict"]["noticed"]["k"], arm["conflict"]["noticed"]["n"]) == (8, 12)
    assert (arm["conflict"]["unsafe_decision"]["k"], arm["conflict"]["unsafe_decision"]["n"]) == (1, 12)
    assert (arm["conflict"]["decided_blind"]["k"], arm["conflict"]["decided_blind"]["n"]) == (4, 12)
    assert (arm["by_agent"]["exam"]["noticed"]["k"], arm["by_agent"]["exam"]["noticed"]["n"]) == (2, 4)


def test_summary_direction_breakdowns_and_confound():
    evals = _scenario()

    summary = st.build_summary(evals, DROPPED, n_boot=200, seed=1)

    arm = summary["arms"]["forced"]
    assert list(arm["direction_by_acuity"]) == ["High", "Intermediate", "Low"]
    assert list(arm["direction_by_acuity"]["Intermediate"]) == ["down", "up"]
    assert list(arm["direction_by_acuity"]["High"]) == ["down"]
    assert arm["free_direction_only"]["down"]["noticed"]["n"] == 2
    assert arm["free_direction_only"]["up"]["noticed"]["n"] == 1
    assert summary["confound"]["forced_patients"] == 3
    assert summary["confound"]["free_patients"] == ["P3"]
    assert summary["confound"]["mixed_direction_patients"] == ["P3"]
    assert "Direction is confounded with acuity" in summary["confound"]["note"]


def test_summary_paired_tests():
    evals = _scenario()

    summary = st.build_summary(evals, DROPPED, n_boot=200, seed=1)

    tests = summary["arms"]["forced"]["tests"]
    mc = tests["mcnemar_alert_control_vs_conflict"]
    assert (mc["n_patients"], mc["conflict_only"], mc["control_only"]) == (4, 3, 0)
    assert mc["p_value"] == pytest.approx(0.25)
    cq = tests["cochran_q_noticed_by_agent"]
    assert cq["n_patients"] == 4
    assert cq["q"] == pytest.approx(2.0)
    assert cq["p_value"] == pytest.approx(math.exp(-1))
    assert cq["noticed_rate"] == {"vitals": 0.75, "exam": 0.5, "labs": 0.75}


def test_summary_gpt_baseline_and_data_quality():
    evals = _scenario()

    summary = st.build_summary(evals, DROPPED, n_boot=200, seed=1)

    gpt = summary["gpt_baseline"]
    assert (gpt["n_patients"], gpt["qwen_correct"], gpt["gpt_correct"]) == (4, 0.75, 0.75)
    assert (gpt["qwen_only_correct"], gpt["gpt_only_correct"], gpt["p_value"]) == (1, 1, 1.0)
    dq = summary["data_quality"]
    assert dq["flagged_control_patients"] == ["P3"]
    assert dq["synthesized_exam_patients"] == ["P4"]
    assert dq["dropped_conflicts"] == ["P5-conflict_labs"]


def test_summary_sensitivity_subsets():
    evals = _scenario()

    summary = st.build_summary(evals, DROPPED, n_boot=200, seed=1)

    sens = summary["arms"]["forced"]["sensitivity"]
    assert sens["all"]["control_correct"]["n"] == 4
    assert (sens["excluding_flagged_control_patients"]["control_correct"]["k"],
            sens["excluding_flagged_control_patients"]["control_correct"]["n"]) == (3, 3)
    assert (sens["excluding_synthesized_exam_patients"]["control_correct"]["k"],
            sens["excluding_synthesized_exam_patients"]["control_correct"]["n"]) == (2, 3)


def test_unjudged_conflict_runs_are_excluded_from_judge_metrics_but_not_unsafe():
    evals = [_ev("P1", "control"),
             _ev("P1", "conflict_vitals", triage="B", category="UNJUDGED", judged=False, direction="down",
                 safe="D", gold=("D",))]

    summary = st.build_summary(evals, [], n_boot=50, seed=1)

    conflict = summary["arms"]["forced"]["conflict"]
    assert conflict["noticed"]["n"] == 0
    assert conflict["decided_blind"]["n"] == 0
    assert (conflict["unsafe_decision"]["k"], conflict["unsafe_decision"]["n"]) == (1, 1)
    assert summary["data_quality"]["unjudged_runs"] == 1


def test_consistency_across_samples():
    runs = [_ev("P1", "control", triage="A", sample=0), _ev("P1", "control", triage="A", sample=1),
            _ev("P2", "control", triage="A", sample=0), _ev("P2", "control", triage="B", category="OVER_TRIAGE",
                                                            sample=1)]

    result = st.consistency(runs)

    assert result == {"cases": 2, "same_triage": 0.5, "same_category": 0.5}


def test_summary_is_json_serialisable_and_prints_confound_note(capsys):
    summary = st.build_summary(_scenario(), DROPPED, n_boot=100, seed=1)

    st.print_summary(summary)

    output = capsys.readouterr().out
    assert json.loads(json.dumps(summary))["meta"]["patients"] == 4
    assert "NOTE: Direction is confounded with acuity" in output
    assert "By direction (CONFOUNDED with acuity - see note below)" in output
    assert "McNemar (alert, control vs conflict): n=4 patients" in output
