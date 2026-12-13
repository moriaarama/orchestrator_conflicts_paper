# Orchestrator models

All three orchestrators are open-weight reasoning models, served with vLLM and run with their native chat
template, thinking mode and tool-calling syntax. Each case was run with three seeds (42, 43, 44) in each
of four answer formats (see `prompts/orchestrator/`).

| Model | Hugging Face id | Developer | Temperature | top-p | top-k | Max new tokens | GPUs (tensor parallel) |
|---|---|---|---|---|---|---|---|
| Qwen3.8-27B | `Qwen/Qwen3.8-27B` | Alibaba Qwen Team | 0.6 | 0.95 | 20 | 32,768 | 1 |
| Gemma-4-31B-it | `google/gemma-4-31B-it` | Google DeepMind | 1.0 | 0.95 | 64 | 20,480 | 2 |
| Olmo-3-32B-Think | `allenai/Olmo-3-32B-Think` | Allen Institute for AI | 0.6 | 0.95 | 20 | 20,480 | 2 |

`min_p = 0`, prefix caching on, default bfloat16 weights, NVIDIA RTX PRO 6000 GPUs. The machine-readable
version is [`models.json`](models.json).

| Model | Thinking delimiter | Tool-call syntax |
|---|---|---|
| Qwen3.8-27B | `<think>...</think>` | `<tool_call>{json}</tool_call>` |
| Gemma-4-31B-it | thought channel | `<\|tool_call>call:name{...}<tool_call\|>` |
| Olmo-3-32B-Think | `<think>...</think>` | `<function_calls>name(...)</function_calls>` (tool declared in the system message; see `prompts/orchestrator/olmo3_tool_instruction.txt`) |

## Other models used in the pipeline

| Role | Model | Interface |
|---|---|---|
| Contradiction generation and the 6 synthetic baseline exams | Gemini 3.1 Pro | Gemini web interface (`src/gemini_ui.py`, prompts in `prompts/conflict_generation/`) |
| Blind verification of every case | Gemini (fresh session) | Gemini web interface |
| Reasoning-trace annotation (tool format) | LLM annotator (clinician review in progress) | agentic analysis environment; rubric in `prompts/annotation/rubric.md` |
