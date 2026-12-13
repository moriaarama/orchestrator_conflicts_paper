# Prompts

## `orchestrator/`: what the three orchestrator models received

Every format uses the same system prompt and user message. They differ only in the answer block inserted
at `{format}` in the system prompt. No format says that agent results may disagree.

| File | Used in |
|---|---|
| `system_prompt.txt` | all formats (`{format}` is replaced by one of the four blocks below) |
| `format_1_forced.txt` | Forced: must choose a triage level A-D |
| `format_2_cannot_decide.txt` | Cannot-decide: may answer `CANNOT_DECIDE` (code name `abstain_allowed`) |
| `format_3_tool_only_if_needed.txt` | Tool: may call `check_medical_records` "only if you need to" (code name `tool`) |
| `format_4_tool_neutral.txt` | Neutral tool: either triage or call the tool (code name `tool_neutral`) |
| `user_message_template.txt` | all formats: narrative plus the three agent results |
| `tool_check_medical_records.json` | tool and neutral-tool formats; passed through the chat template's `tools=` argument |
| `olmo3_tool_instruction.txt` | appended to the system prompt for Olmo-3-32B-Think only, whose template reads `functions` from the system message |

The tool is fictive: a call ends the run and is logged, never answered. The prompts are copied from
`src/triage_orchestrator.py`, which is the code that produced every run.

## `conflict_generation/`: how the contradictions were made and checked

| File | Role |
|---|---|
| `gemini_round2_instructions.md` | Instruction to Gemini 3.1 Pro: write the 6 missing exams, then rewrite each agent result (vitals, exam, labs) so that it directly contradicts another agent |
| `gemini_fix_instructions.md` | Repair instruction for candidates rejected at screening |
| `verifier_prompt_with_records.md` | Blind verifier prompt plus all 111 shuffled, unlabelled records (30 controls, 81 candidates) given to a fresh Gemini session |
| `verifier_key.json` | Maps verifier record ids (V001-V111) back to case ids |

## `annotation/`

| File | Role |
|---|---|
| `rubric.md` | Fields used to annotate the reasoning traces of the tool format |
