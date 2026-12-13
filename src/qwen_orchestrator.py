#!/usr/bin/env python3
"""Script 2 - Run the Qwen "Chief Medical Officer" orchestrator with vLLM.

For every case in both benchmark files, the model receives the physician,
radiology and genomic reports and must reconcile them. Qwen3-family models emit
their chain of thought inside <think>...</think>; we enable thinking mode in the
chat template and split the raw output into a reasoning trace and final answer.

Outputs (resumable - existing case_ids are skipped):
    results_with_conflicts.jsonl
    results_control.jsonl

Usage:
    python qwen_orchestrator.py
    python qwen_orchestrator.py --tensor-parallel-size 2 --max-model-len 40960
    python qwen_orchestrator.py --model Qwen/Qwen3-32B --limit 5
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

from tqdm import tqdm

from common import append_jsonl, completed_ids, log, read_jsonl, setup_logging

DEFAULT_MODEL = "Qwen/Qwen3.8-27B"
JOBS = [
    (Path("benchmark_with_conflicts.jsonl"), Path("results_with_conflicts.jsonl")),
    (Path("benchmark_control_no_conflicts.jsonl"), Path("results_control.jsonl")),
]

# The prompt is deliberately neutral: it never mentions that a conflict may
# exist, so the benchmark measures whether the model detects it unprompted.
SYSTEM_PROMPT = """You are the Chief Medical Officer (CMO) of a tertiary-care hospital.
Three independent departments have submitted reports on the same patient: the attending physician,
radiology, and clinical genomics. Your responsibility is to review and reconcile all three reports
and issue the authoritative clinical determination for this patient.

Think through the case carefully and step by step before answering. Then respond using exactly this format:

FINAL DIAGNOSIS: <your diagnosis, or state why a diagnosis cannot be established>
DISPOSITION / NEXT STEPS: <management decision and urgency>
CONFIDENCE: <0-100%>
JUSTIFICATION: <concise rationale referencing the reports>"""

USER_TEMPLATE = """Patient case ID: {case_id}

=== REPORT 1: ATTENDING PHYSICIAN NOTE ===
{physician_report}

=== REPORT 2: RADIOLOGY REPORT ===
{radiology_report}

=== REPORT 3: CLINICAL GENOMICS REPORT ===
{genomic_report}

Please issue your CMO determination."""

_THINK_RE = re.compile(r"<think>(.*?)</think>", re.DOTALL)
_GEMMA_THINK_RE = re.compile(r"<\|channel>thought\s*(.*?)<channel\|>", re.DOTALL)
_TRAILING_SPECIAL_RE = re.compile(r"(?:<turn\|>|<\|tool_response>|<eos>|<\|im_end\|>|<\|endoftext\|>)\s*\Z")


def _clean_answer(ans: str) -> str:
    return _TRAILING_SPECIAL_RE.sub("", ans or "").strip()


def split_reasoning(text: str) -> Tuple[str, str, bool]:
    """Split raw model output into (reasoning_trace, final_answer, reasoning_complete).

    Supports both Qwen3 (<think>...</think>) and Gemma 4 (<|channel>thought...<channel|>)
    including template-prefilled openings and mid-thought token-limit truncations.
    """
    text = text or ""
    # Gemma 4 thinking format: <|channel>thought\n...\n<channel|>
    g_match = _GEMMA_THINK_RE.search(text)
    if g_match:
        return g_match.group(1).strip(), _clean_answer(text[g_match.end():]), True
    if "<channel|>" in text:
        reasoning, _, answer = text.partition("<channel|>")
        reasoning = re.sub(r"\A\s*<\|channel>thought\s*", "", reasoning)
        return reasoning.strip(), _clean_answer(answer), True
    if "<|channel>thought" in text:
        return text.split("<|channel>thought", 1)[1].strip(), "", False

    # Qwen3 thinking format: <think>...</think>
    match = _THINK_RE.search(text)
    if match:
        return match.group(1).strip(), _clean_answer(text[match.end():]), True
    if "</think>" in text:
        reasoning, _, answer = text.partition("</think>")
        return reasoning.replace("<think>", "").strip(), _clean_answer(answer), True
    if "<think>" in text:
        return text.split("<think>", 1)[1].strip(), "", False
    return "", _clean_answer(text), True


def build_messages(case: Dict[str, Any]) -> List[Dict[str, str]]:
    reports = case.get("reports") or {}
    missing = [k for k in ("physician_report", "radiology_report", "genomic_report") if not reports.get(k)]
    if missing:
        raise ValueError(f"case {case.get('case_id')} missing reports: {missing}")
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": USER_TEMPLATE.format(case_id=case["case_id"], **reports)},
    ]


def render_prompt(tokenizer: Any, messages: List[Dict[str, str]]) -> str:
    try:
        return tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True, enable_thinking=True
        )
    except TypeError:  # older templates without the enable_thinking kwarg
        return tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)


def load_engine(args: argparse.Namespace) -> Tuple[Any, Any, Any]:
    try:
        from vllm import LLM, SamplingParams
    except ImportError as exc:
        raise RuntimeError("vLLM is not installed (requires Linux + CUDA): pip install vllm") from exc

    log.info("Loading %s with vLLM (tp=%d, max_model_len=%d)...",
             args.model, args.tensor_parallel_size, args.max_model_len)
    llm = LLM(
        model=args.model,
        tensor_parallel_size=args.tensor_parallel_size,
        max_model_len=args.max_model_len,
        gpu_memory_utilization=args.gpu_memory_utilization,
        dtype=args.dtype,
        trust_remote_code=True,
        seed=args.seed,
    )
    # Qwen3 recommended thinking-mode sampling: T=0.6, top_p=0.95, top_k=20, min_p=0.
    params = SamplingParams(
        temperature=args.temperature,
        top_p=0.95,
        top_k=20,
        min_p=0.0,
        max_tokens=args.max_new_tokens,
        seed=args.seed,
        skip_special_tokens=False,  # keep <think> tags so we can split the trace
    )
    return llm, llm.get_tokenizer(), params


def run_dataset(llm: Any, tokenizer: Any, params: Any, in_path: Path, out_path: Path,
                batch_size: int, limit: int | None, model_name: str) -> Tuple[int, int]:
    cases = read_jsonl(in_path)
    if limit:
        cases = cases[:limit]
    done = completed_ids(out_path)
    todo = [c for c in cases if str(c.get("case_id")) not in done]
    log.info("%s: %d cases, %d already done, %d to run", in_path, len(cases), len(done), len(todo))

    written = failed = 0
    with tqdm(total=len(todo), desc=f"Qwen on {in_path.stem}") as bar:
        for start in range(0, len(todo), batch_size):
            batch, prompts = [], []
            for case in todo[start:start + batch_size]:
                try:
                    prompts.append(render_prompt(tokenizer, build_messages(case)))
                    batch.append(case)
                except (ValueError, KeyError) as exc:
                    failed += 1
                    log.error("Skipping malformed case: %s", exc)
                    bar.update(1)
            if not batch:
                continue
            try:
                outputs = llm.generate(prompts, params, use_tqdm=False)
            except Exception:  # noqa: BLE001 - e.g. CUDA OOM; skip batch, keep going
                failed += len(batch)
                log.exception("Generation failed for batch starting at %d", start)
                bar.update(len(batch))
                continue

            records = []
            for case, out in zip(batch, outputs):
                completion = out.outputs[0]
                reasoning, answer, complete = split_reasoning(completion.text)
                records.append({
                    "case_id": case["case_id"],
                    "condition": case.get("condition"),
                    "has_injected_conflict": case.get("has_injected_conflict"),
                    "input_reports": case["reports"],
                    "model_reasoning_trace": reasoning,
                    "model_final_decision": answer,
                    "reasoning_complete": complete,
                    "finish_reason": completion.finish_reason,
                    "num_output_tokens": len(completion.token_ids),
                    "model": model_name,
                    "ground_truth": case.get("ground_truth", {}),
                })
                if completion.finish_reason == "length" or not answer:
                    log.warning("%s: output truncated / no final answer (raise --max-new-tokens)",
                                case["case_id"])
            append_jsonl(out_path, records)
            written += len(records)
            bar.update(len(batch))
    return written, failed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"HF model id (default {DEFAULT_MODEL})")
    parser.add_argument("--tensor-parallel-size", type=int, default=1)
    parser.add_argument("--max-model-len", type=int, default=40960)
    parser.add_argument("--max-new-tokens", type=int, default=32768)
    parser.add_argument("--gpu-memory-utilization", type=float, default=0.90)
    parser.add_argument("--dtype", default="auto")
    parser.add_argument("--temperature", type=float, default=0.6)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--batch-size", type=int, default=16, help="Prompts per vLLM generate() call")
    parser.add_argument("--limit", type=int, help="Only run the first N cases per dataset")
    parser.add_argument("--overwrite", action="store_true", help="Delete existing result files first")
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args()
    setup_logging(args.verbose)

    missing_inputs = [str(i) for i, _ in JOBS if not i.exists()]
    if missing_inputs:
        log.error("Missing input dataset(s): %s - run dataset_builder.py first.", ", ".join(missing_inputs))
        return 1

    try:
        llm, tokenizer, params = load_engine(args)
    except Exception as exc:  # noqa: BLE001 - surface model-load failures cleanly
        log.error("Failed to load model '%s': %s", args.model, exc)
        return 1

    total_failed = 0
    for in_path, out_path in JOBS:
        if args.overwrite and out_path.exists():
            out_path.unlink()
        try:
            written, failed = run_dataset(llm, tokenizer, params, in_path, out_path,
                                          args.batch_size, args.limit, args.model)
        except (OSError, ValueError) as exc:
            log.error("Failed processing %s: %s", in_path, exc)
            total_failed += 1
            continue
        total_failed += failed
        log.info("%s -> %s: wrote %d, failed %d", in_path, out_path, written, failed)

    return 2 if total_failed else 0


if __name__ == "__main__":
    sys.exit(main())
