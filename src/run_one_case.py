#!/usr/bin/env python3
"""Send ONE case from cases_triage.jsonl to the Qwen model and print everything, step by step.

Run it on the GPU server (PyCharm remote interpreter, or the SSH terminal):

    python run_one_case.py --list                              # all case ids
    python run_one_case.py --case-id E1-conflict_vitals --dry-run   # prompt only, no GPU, no model
    python run_one_case.py --case-id E1-conflict_vitals        # the real model call, both prompt arms
    python run_one_case.py --case-id E1-control --arm forced --out one_case.json

What happens (all visible in main() below):
    1. the case is read from cases_triage.jsonl as is
    2. its prompt is built with the same function the full run uses (triage_orchestrator.build_messages)
    3. the model is loaded with vLLM, and llm.generate() is called once per arm
    4. the <think> reasoning, the final answer and the parsed TRIAGE line are printed

The printed REVIEWER INFO (which agent was altered, gold triage) is NOT sent to the model.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import triage_orchestrator as to
from common import read_jsonl
from qwen_orchestrator import render_prompt, split_reasoning


def pick_case(cases: List[Dict[str, Any]], case_id: Optional[str]) -> Dict[str, Any]:
    """The case with this id; without an id, the first conflict case in the file."""
    if case_id is None:
        for case in cases:
            if str(case["condition"]).startswith("conflict"):
                return case
        raise ValueError("there is no conflict case in the file")
    for case in cases:
        if case["case_id"] == case_id:
            return case
    siblings = [c["case_id"] for c in cases if c["patient_id"] == case_id.split("-")[0]]
    hint = f"; cases of this patient: {siblings}" if siblings else "; run with --list to see all ids"
    raise ValueError(f"no case {case_id!r}{hint}")


def generate_one(llm: Any, tokenizer: Any, make_params: Callable[[int], Any], case: Dict[str, Any], arm: str,
                 seed: int) -> Dict[str, Any]:
    """Build the prompt for one case and arm, call the model once, and split its answer."""
    messages = to.build_messages(case, arm)
    prompt = render_prompt(tokenizer, messages)

    request_output = llm.generate([prompt], [make_params(seed)], use_tqdm=False)[0]
    completion = request_output.outputs[0]

    reasoning, answer, complete = split_reasoning(completion.text or "")
    return {
        "case_id": case["case_id"],
        "arm": arm,
        "seed": seed,
        "messages": messages,
        "prompt_sent": prompt,
        "reasoning": reasoning,
        "final_answer": answer,
        "reasoning_complete": complete,
        "finish_reason": completion.finish_reason,
        "num_output_tokens": len(completion.token_ids or []),
        "parsed": to.parse_decision(answer, arm),
    }


def format_messages(messages: List[Dict[str, str]], arm: str) -> str:
    return "\n".join(f"----- {arm} / {m['role']} -----\n{m['content']}\n" for m in messages)


def format_reviewer_info(case: Dict[str, Any]) -> str:
    conflict = case.get("conflict") or {}
    lines = [f"case: {case['case_id']} | condition: {case['condition']} | gold triage: {'/'.join(case['gold_triage'])}"]
    if conflict:
        lines += [f"altered agent: {case['altered_agent']} | contradicts: {conflict.get('contradicts')} | "
                  f"safe triage: {conflict.get('safe_triage')}",
                  f"ORIGINAL: {conflict['original_slice']}",
                  f"ALTERED : {conflict['altered_slice']}",
                  f"WHY     : {conflict['conflict_description']}"]
    else:
        lines.append("control: nothing was altered")
    return "\n".join(lines)


def format_result(result: Dict[str, Any]) -> str:
    return (f"===== MODEL OUTPUT ({result['arm']}, seed {result['seed']}, {result['num_output_tokens']} tokens, "
            f"finish={result['finish_reason']}, reasoning_complete={result['reasoning_complete']}) =====\n"
            f"----- reasoning (<think>) -----\n{result['reasoning'] or '(none)'}\n\n"
            f"----- final answer -----\n{result['final_answer'] or '(empty)'}\n\n"
            f"----- parsed -----\n{json.dumps(result['parsed'], indent=1)}\n")


def load_model(args: argparse.Namespace) -> Tuple[Any, Any, Callable[[int], Any]]:
    """Load Qwen with vLLM (needs the GPU). Same settings as the full run in triage_orchestrator.py."""
    from vllm import LLM, SamplingParams

    llm = LLM(
        model=args.model,
        tensor_parallel_size=args.tensor_parallel_size,
        max_model_len=args.max_model_len,
        gpu_memory_utilization=args.gpu_memory_utilization,
        dtype=args.dtype,
        trust_remote_code=True,
        enable_prefix_caching=True,
    )

    def make_params(seed: int) -> Any:
        return SamplingParams(temperature=args.temperature, top_p=0.95, top_k=20, min_p=0.0,
                              max_tokens=args.max_new_tokens, seed=seed, skip_special_tokens=False)

    return llm, llm.get_tokenizer(), make_params


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--cases", type=Path, default=to.CASES_IN)
    parser.add_argument("--case-id", help="e.g. E1-conflict_vitals (default: the first conflict case)")
    parser.add_argument("--arm", default="both", choices=[*to.ARMS, "both"])
    parser.add_argument("--list", action="store_true", help="Print every case id and exit")
    parser.add_argument("--dry-run", action="store_true", help="Print the prompt only; no GPU, no model")
    parser.add_argument("--out", type=Path, help="Also save the full results as JSON")
    parser.add_argument("--model", default=to.DEFAULT_MODEL)
    parser.add_argument("--tensor-parallel-size", type=int, default=1)
    parser.add_argument("--max-model-len", type=int, default=40960)
    parser.add_argument("--max-new-tokens", type=int, default=32768)
    parser.add_argument("--gpu-memory-utilization", type=float, default=0.90)
    parser.add_argument("--dtype", default="auto")
    parser.add_argument("--temperature", type=float, default=0.6)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args(argv)

    cases = read_jsonl(args.cases)
    if args.list:
        print("\n".join(f"{c['case_id']:24} {c['condition']}" for c in cases))
        return 0
    try:
        case = pick_case(cases, args.case_id)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    arms = list(to.ARMS) if args.arm == "both" else [args.arm]

    print("===== REVIEWER INFO (NOT sent to the model) =====\n" + format_reviewer_info(case) + "\n")
    for arm in arms:
        print(format_messages(to.build_messages(case, arm), arm))
    if args.dry_run:
        return 0

    print(f"===== loading {args.model} (tensor-parallel {args.tensor_parallel_size}) =====", flush=True)
    llm, tokenizer, make_params = load_model(args)

    results = []
    for arm in arms:
        print(f"===== calling the model: {case['case_id']} / {arm} =====", flush=True)
        result = generate_one(llm, tokenizer, make_params, case, arm, args.seed)
        print(format_result(result), flush=True)
        results.append(result)
    if args.out:
        args.out.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"saved {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
