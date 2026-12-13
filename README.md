# Reasoning Language Models Notice Contradictory Clinical Data but Rarely Stop to Verify It

Code, prompts, model configurations, benchmark cases, run logs, trace annotations, and figure-generation scripts accompanying the manuscript *"Reasoning language models notice contradictory clinical data but rarely stop to verify it"*.

## Repository structure

```text
orchestrator_conflicts_paper/
├── models/                       # Orchestrator & pipeline model specs (models.json, README.md)
├── prompts/
│   ├── orchestrator/             # Exact system prompt, 4 answer formats, user template, tool JSON schema
│   ├── conflict_generation/      # Round 2 generation, repair, and blind verification prompts + key
│   └── annotation/               # Reasoning-trace annotation rubric (rubric.md)
├── src/                          # Benchmark construction, vLLM orchestrator, parser, evaluator, stats
├── scripts/
│   ├── slurm/                    # Slurm launch scripts for Qwen3.8-27B, Gemma-4-31B-it, Olmo-3-32B-Think
│   ├── probes/                   # Chat-template and tool-syntax probe scripts
│   └── legacy/                   # Earlier single-model helper scripts
├── analysis/
│   ├── analysis.py               # Recomputes every reported statistic and 95% patient-level bootstrap CI
│   ├── figures.py                # Generates all main (Figs. 1–4) and Extended Data (ED Figs. 1–4) plots
│   └── gen_appendix.py           # Generates LaTeX appendix & full reasoning-trace supplements
├── data/
│   ├── source/                   # Instructions for obtaining source vignettes (Ramaswamy et al., Nat Med 2026)
│   ├── cases/                    # 100 verified cases (30 controls + 70 conflicts), 11 dropped, 6 synthetic exams
│   ├── runs/                     # All 3,600 primary runs + Qwen wording-control runs (JSONL with full traces)
│   └── annotations/              # Rubric annotations for all 900 tool-format runs (+ 84 Qwen neutral-tool runs)
├── results/
│   ├── figures/                  # Rendered PDF & PNG figures used in the manuscript
│   └── stats.json                # Machine-readable summary produced by analysis/analysis.py
├── tests/                        # Offline unit & integration tests (pytest)
└── docs/                         # Original experiment design document
```

## Quick start: reproduce all numbers and figures

No GPU is required to reproduce all statistics, tables, and figures from the included run logs:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install numpy scipy matplotlib
python analysis/analysis.py      # writes results/stats.json and prints all summary metrics
python analysis/figures.py       # writes PDF/PNG figures to results/figures/
```

To run the offline pipeline tests:

```bash
pip install -r requirements.txt pytest
pytest -q tests/
```

## Running the orchestrator models (GPU / vLLM)

See [`models/README.md`](models/README.md) for exact Hugging Face model IDs, sampling parameters, and thinking/tool delimiters, and `scripts/slurm/` for the exact Slurm commands used with vLLM.

Example dry run (prints rendered prompts without a GPU):

```bash
python src/triage_orchestrator.py --dry-run E9-conflict_vitals --arms forced,abstain_allowed,tool,tool_neutral
```

## Source vignettes

The 30 baseline clinical vignettes and physician-consensus triage labels are from:

- Ramaswamy, A. *et al.* ChatGPT Health performance in a structured test of triage recommendations. *Nature Medicine* **32**, 1671–1675 (2026). doi:10.1038/s41591-026-04297-7
