"""Shared helpers: JSONL I/O, logging, and a provider-agnostic LLM JSON client.

The LLM client auto-detects the provider from the environment:
    ANTHROPIC_API_KEY -> Anthropic (preferred if both are set)
    OPENAI_API_KEY    -> OpenAI
Override with LLM_PROVIDER=anthropic|openai|idex and LLM_MODEL=<model-id>.

LLM_PROVIDER=idex shells out to the IDEX CLI (`idex run --format json`) and uses the session from
`idex auth login`. Each call runs in an empty temporary directory so the agent cannot touch the repo.
IDEX_BIN overrides the executable path. The CLI does not expose temperature or max_tokens.
"""

from __future__ import annotations

import json
import logging
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
from pathlib import Path
from typing import Any, Dict, Iterable, Iterator, List, Optional, Sequence, Set

DEFAULT_MODELS = {
    "anthropic": "claude-sonnet-4-5",
    "openai": "gpt-4.1",
    "idex": "",  # empty = the CLI's default model
}
IDEX_TIMEOUT_S = 600

# Errors whose class name contains one of these are never retried.
_NON_RETRYABLE_ERRORS = ("Authentication", "PermissionDenied", "NotFound", "BadRequest", "IdexAuth", "IdexFatal")

log = logging.getLogger("medbench")
_WRITE_LOCK = threading.Lock()


def setup_logging(verbose: bool = False) -> None:
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(asctime)s %(levelname)-7s %(message)s",
        datefmt="%H:%M:%S",
    )
    # Keep tqdm output readable.
    for noisy in ("httpx", "anthropic", "openai", "urllib3"):
        logging.getLogger(noisy).setLevel(logging.WARNING)


# --------------------------------------------------------------------------- #
# JSONL helpers
# --------------------------------------------------------------------------- #
def iter_jsonl(path: Path) -> Iterator[Dict[str, Any]]:
    """Yield records from a JSONL file, skipping (and logging) corrupt lines."""
    with path.open("r", encoding="utf-8") as fh:
        for lineno, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError as exc:
                log.warning("%s:%d: skipping corrupt JSON line (%s)", path, lineno, exc)


def read_jsonl(path: Path) -> List[Dict[str, Any]]:
    if not path.exists():
        raise FileNotFoundError(f"Required input file not found: {path}")
    return list(iter_jsonl(path))


def append_jsonl(path: Path, records: Iterable[Dict[str, Any]]) -> None:
    """Append records and fsync so partial progress survives crashes. Thread-safe."""
    lines = "".join(json.dumps(rec, ensure_ascii=False) + "\n" for rec in records)
    with _WRITE_LOCK:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as fh:
            fh.write(lines)
            fh.flush()
            os.fsync(fh.fileno())


def completed_ids(path: Path, key: str = "case_id") -> Set[str]:
    """IDs already present in an output file (used for resumable runs)."""
    if not path.exists():
        return set()
    return {str(r[key]) for r in iter_jsonl(path) if key in r}


# --------------------------------------------------------------------------- #
# LLM client
# --------------------------------------------------------------------------- #
class LLMError(RuntimeError):
    """Raised when the LLM call cannot produce a valid result."""


def extract_json(text: str) -> Dict[str, Any]:
    """Parse a JSON object from model output, tolerating code fences / prose."""
    text = text.strip()
    fenced = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.DOTALL)
    if fenced:
        text = fenced.group(1)
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        raise ValueError("No JSON object found in model output")
    obj = json.loads(text[start : end + 1])
    if not isinstance(obj, dict):
        raise ValueError("Top-level JSON value is not an object")
    return obj


def _collect_text(event: Any, out: List[str]) -> None:
    """Collect assistant text from one IDEX/opencode JSON event (structure-tolerant)."""
    if isinstance(event, dict):
        if event.get("type") == "text" and isinstance(event.get("text"), str):
            out.append(event["text"])
            return
        for value in event.values():
            _collect_text(value, out)
    elif isinstance(event, list):
        for value in event:
            _collect_text(value, out)


class IdexAuthError(RuntimeError):
    """The IDEX CLI is not logged in (never retried)."""


class IdexFatalError(RuntimeError):
    """An IDEX CLI error that retrying cannot fix, e.g. an unknown model (never retried)."""


_IDEX_AUTH_MARKERS = ("auth login", "not authenticated", "token expired", "unauthorized", "valid auth token")
_IDEX_FATAL_MARKERS = ("model not found", "provider not found")


def _raise_for_idex_error(message: str) -> None:
    low = message.lower()
    if any(m in low for m in _IDEX_AUTH_MARKERS):
        raise IdexAuthError(f"IDEX auth failed (run `idex auth login`, or this model may not be enabled for you): "
                            f"{message}")
    if any(m in low for m in _IDEX_FATAL_MARKERS):
        raise IdexFatalError(f"{message} - pick a model from `idex models` and pass --model / LLM_MODEL")
    raise ValueError(f"idex error: {message}")


def parse_idex_output(stdout: str) -> str:
    """Return the assistant text from `idex run --format json` output (JSON lines).

    The agent may take several steps (e.g. a tool call, then the answer); only the text of the last
    step that produced text is returned, so earlier commentary is not glued onto the JSON answer.
    Error events raise (auth / unknown model are non-retryable). If the output has no JSON lines at
    all, the raw text is returned so extract_json can still try; JSON events without text raise.
    """
    steps: List[List[str]] = [[]]
    saw_json = False
    for line in stdout.splitlines():
        line = line.strip()
        if not line.startswith(("{", "[")):
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        saw_json = True
        if isinstance(event, dict) and event.get("type") == "error":
            err = event.get("error") or {}
            data = err.get("data") if isinstance(err, dict) else None
            message = data.get("message") if isinstance(data, dict) else None
            _raise_for_idex_error(str(message or err or event))
        if isinstance(event, dict) and event.get("type") == "step_start" and steps[-1]:
            steps.append([])
        _collect_text(event, steps[-1])
    with_text = [s for s in steps if "".join(s).strip()]
    if with_text:
        return "".join(with_text[-1])
    if saw_json:
        raise ValueError("idex returned no assistant text")
    return stdout


class LLMClient:
    def __init__(
        self,
        provider: Optional[str] = None,
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        max_retries: int = 5,
    ) -> None:
        self.provider = (provider or os.getenv("LLM_PROVIDER") or self._detect_provider()).lower()
        if self.provider not in DEFAULT_MODELS:
            raise LLMError(f"Unsupported provider '{self.provider}' (use anthropic|openai|idex)")
        self.model = model or os.getenv("LLM_MODEL") or DEFAULT_MODELS[self.provider]
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.max_retries = max_retries

        if self.provider == "idex":
            self._idex = os.getenv("IDEX_BIN") or shutil.which("idex") or os.path.expanduser("~/.idex/bin/idex")
            if not os.path.exists(self._idex):
                raise LLMError("IDEX CLI not found. Install it or set IDEX_BIN, then run `idex auth login`.")
            return
        try:
            if self.provider == "anthropic":
                import anthropic

                self._client = anthropic.Anthropic()
            else:
                import openai

                self._client = openai.OpenAI()
        except ImportError as exc:
            raise LLMError(f"SDK for provider '{self.provider}' is not installed: {exc}") from exc

    @staticmethod
    def _detect_provider() -> str:
        if os.getenv("ANTHROPIC_API_KEY"):
            return "anthropic"
        if os.getenv("OPENAI_API_KEY"):
            return "openai"
        raise LLMError("No API key found. Set ANTHROPIC_API_KEY or OPENAI_API_KEY.")

    def describe(self) -> Dict[str, str]:
        return {"provider": self.provider, "model": self.model or "idex-default"}

    def _complete_idex(self, system: str, user: str) -> str:
        prompt = (f"{system}\n\n{user}\n\nDo not use any tools and do not create or edit files. "
                  "Reply with the JSON object only.")
        cmd = [self._idex, "run", "--format", "json", "-M", "architect"]
        if self.model:
            cmd += ["-m", self.model]
        with tempfile.TemporaryDirectory(prefix="idex_call_") as cwd:
            try:
                proc = subprocess.run(cmd + [prompt], cwd=cwd, capture_output=True, text=True,
                                      timeout=IDEX_TIMEOUT_S, stdin=subprocess.DEVNULL)
            except subprocess.TimeoutExpired as exc:
                raise ValueError(f"idex run timed out after {IDEX_TIMEOUT_S}s") from exc
        stderr_tail = proc.stderr.strip()[-800:]
        try:
            text = parse_idex_output(proc.stdout)
        except ValueError:
            if not stderr_tail:
                raise
            text = None
        if proc.returncode == 0 and text:
            return text  # stderr may contain log noise; a successful answer wins
        if stderr_tail:
            _raise_for_idex_error(f"idex run exited {proc.returncode}: {stderr_tail}")
        raise ValueError(f"idex run exited {proc.returncode} with no output")

    def _complete(self, system: str, user: str) -> str:
        if self.provider == "idex":
            return self._complete_idex(system, user)
        if self.provider == "anthropic":
            resp = self._client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                temperature=self.temperature,
                system=system,
                messages=[{"role": "user", "content": user}],
            )
            if getattr(resp, "stop_reason", None) == "max_tokens":
                raise ValueError("Response truncated at max_tokens")
            return "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")

        resp = self._client.chat.completions.create(
            model=self.model,
            max_tokens=self.max_tokens,
            temperature=self.temperature,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        choice = resp.choices[0]
        if choice.finish_reason == "length":
            raise ValueError("Response truncated at max_tokens")
        return choice.message.content or ""

    def complete_json(
        self,
        system: str,
        user: str,
        required_keys: Sequence[str] = (),
        validator: Optional[Any] = None,
    ) -> Dict[str, Any]:
        """Call the LLM and return a validated JSON object, retrying with backoff.

        `validator` is an optional callable(dict) that raises ValueError on bad content.
        """
        last_exc: Optional[BaseException] = None
        for attempt in range(1, self.max_retries + 1):
            try:
                data = extract_json(self._complete(system, user))
                missing = [k for k in required_keys if not data.get(k) and data.get(k) is not False]
                if missing:
                    raise ValueError(f"Missing/empty keys: {missing}")
                if validator is not None:
                    validator(data)
                return data
            except Exception as exc:  # noqa: BLE001 - SDK errors vary by provider
                if any(tag in type(exc).__name__ for tag in _NON_RETRYABLE_ERRORS):
                    raise LLMError(f"Non-retryable API error: {exc}") from exc
                last_exc = exc
                if attempt < self.max_retries:
                    wait = min(60, 2**attempt)
                    log.debug("LLM attempt %d/%d failed (%s); retrying in %ds",
                              attempt, self.max_retries, exc, wait)
                    time.sleep(wait)
        raise LLMError(f"LLM call failed after {self.max_retries} attempts: {last_exc}") from last_exc
