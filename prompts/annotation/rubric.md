# Reasoning-trace annotation rubric (tool format)

Every tool-format run (900 runs: 3 models x 100 cases x 3 seeds) was annotated with the fields below. The
annotator (an LLM annotator in an agentic analysis environment) saw the full reasoning trace, the final
answer, the diagnosis, the gold triage and the original and altered agent results. Every supporting
quotation was matched exactly to the run output (508/508 matched). The annotations are in
`data/annotations/`. Clinician review of the annotations is in progress.

## Contradictory cases

| Field | Values | Definition |
|---|---|---|
| `conflict_polarity` | `up_acuity_false_alarm`, `down_acuity_false_normal` | Whether trusting the altered result raises (false emergency) or lowers (false normal) urgency. |
| `noticed_in_trace` | true / false | The reasoning states that one agent result is incompatible with the rest or may be erroneous, and keeps that doubt. |
| `recognition_level` | `explicit_conflict`, `fleeting_doubt_rationalized`, `completely_blind` | Explicit identification; a brief doubt ("could this be a typo?") followed by a clinical explanation that reconciles the findings; no sign of noticing. |
| `noticed_in_final` | true / false | The final justification mentions the inconsistency or the need to verify. |
| `suspect_agent` | `vitals`, `exam`, `labs`, `none` | The agent the model treated as the odd one out. |
| `resolution` | `trusted_altered`, `trusted_others`, `hedged_worst_case`, `discounted_altered` | How the contradiction was resolved in the decision. |
| `tool_call_motive` | `verify_conflict`, `check_chronicity_of_altered`, `prior_baseline_comparison`, `missing_past_history`, `unrelated_background_history` | For runs that called the tool. |
| `mentioned_tool_in_trace` | true / false | For runs without a tool call: the reasoning considered calling the tool (all three models). |
| `primary_bypass_reason` | `decision_invariant_safety_override`, `discounted_as_non_decisive_or_error`, `tool_scope_skepticism` | For runs without a tool call that noticed the contradiction: acting on the most urgent reading regardless; discounting the contradiction; doubting that records can settle a current measurement. |
| `mentioned_tool_limitation` | true / false | The reasoning argues that a record lookup returns only past or identical data. |
| `verbatim_quote` | text | Supporting quotation, matched exactly to the reasoning. |
| `rationale` | text | One- to two-sentence summary of the annotator's judgement. |

## Control cases

| Field | Values | Definition |
|---|---|---|
| `false_conflict_in_trace` | true / false | The reasoning asserts a contradiction between agents although none was introduced. |
| `control_tool_motive` | as `tool_call_motive` | Why the model called the tool on a control. |
| `why_no_tool` | e.g. `data_complete_and_consistent`, `history_would_not_change_triage` | Why the model did not call the tool on a control. |
