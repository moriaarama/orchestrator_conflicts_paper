import json
import subprocess
from types import SimpleNamespace

import pytest

import common


def _events(*texts):
    lines = ['{"type":"step_start","part":{"type":"step-start"}}']
    lines += [json.dumps({"type": "text", "part": {"type": "text", "text": t}}) for t in texts]
    lines.append('{"type":"step_finish","part":{"type":"step-finish"}}')
    return "\n".join(lines)


@pytest.fixture
def idex_client(tmp_path, monkeypatch):
    fake_bin = tmp_path / "idex"
    fake_bin.write_text("#!/bin/sh\n")
    monkeypatch.setenv("IDEX_BIN", str(fake_bin))
    monkeypatch.delenv("LLM_MODEL", raising=False)
    return common.LLMClient(provider="idex", max_retries=2)


def _fake_run(stdout="", stderr="", returncode=0, calls=None):
    def run(cmd, **kwargs):
        if calls is not None:
            calls.append((cmd, kwargs))
        return SimpleNamespace(stdout=stdout, stderr=stderr, returncode=returncode)
    return run


def test_parse_idex_output_returns_only_last_step_with_text():
    stdout = "\n".join([
        '{"type":"step_start","part":{"type":"step-start"}}',
        json.dumps({"type": "text", "part": {"type": "text", "text": "Let me check the files first."}}),
        '{"type":"step_finish","part":{"type":"step-finish","reason":"tool-calls"}}',
        '{"type":"step_start","part":{"type":"step-start"}}',
        json.dumps({"type": "text", "part": {"type": "text", "text": '{"ok": true}'}}),
        '{"type":"step_finish","part":{"type":"step-finish","reason":"stop"}}',
    ])

    result = common.parse_idex_output(stdout)

    assert result == '{"ok": true}'


def test_parse_idex_output_joins_text_parts_from_json_events():
    stdout = "banner line\n" + _events('{"ok": ', "true}")

    result = common.parse_idex_output(stdout)

    assert result == '{"ok": true}'


def test_parse_idex_output_falls_back_to_raw_text():
    result = common.parse_idex_output('plain {"ok": true}')

    assert result == 'plain {"ok": true}'


def test_idex_complete_json_runs_cli_in_temp_dir_without_model_flag(idex_client, monkeypatch):
    calls = []
    monkeypatch.setattr(common.subprocess, "run", _fake_run(stdout=_events('{"exam": "Lungs clear."}'), calls=calls))

    data = idex_client.complete_json("system text", "user text", required_keys=("exam",))

    cmd, kwargs = calls[0]
    assert data == {"exam": "Lungs clear."}
    assert cmd[1:6] == ["run", "--format", "json", "-M", "architect"]
    assert "-m" not in cmd
    assert cmd[-1].startswith("system text\n\nuser text")
    assert "medProject" not in kwargs["cwd"]
    assert idex_client.describe() == {"provider": "idex", "model": "idex-default"}


def test_idex_passes_model_when_set(tmp_path, monkeypatch):
    fake_bin = tmp_path / "idex"
    fake_bin.write_text("")
    monkeypatch.setenv("IDEX_BIN", str(fake_bin))
    calls = []
    monkeypatch.setattr(common.subprocess, "run", _fake_run(stdout=_events('{"a": 1}'), calls=calls))
    client = common.LLMClient(provider="idex", model="anthropic/claude-sonnet-4-5", max_retries=1)

    client.complete_json("s", "u")

    assert calls[0][0][6:8] == ["-m", "anthropic/claude-sonnet-4-5"]


def test_idex_not_logged_in_fails_fast_without_retry(idex_client, monkeypatch):
    calls = []
    monkeypatch.setattr(common.subprocess, "run",
                        _fake_run(stderr="Not authenticated. Run idex auth login", returncode=1, calls=calls))

    with pytest.raises(common.LLMError, match="auth login"):
        idex_client.complete_json("s", "u")

    assert len(calls) == 1


def test_idex_timeout_is_retried_then_fails(idex_client, monkeypatch):
    def run(cmd, **kwargs):
        raise subprocess.TimeoutExpired(cmd, 1)
    monkeypatch.setattr(common.subprocess, "run", run)
    monkeypatch.setattr(common.time, "sleep", lambda s: None)

    with pytest.raises(common.LLMError, match="timed out"):
        idex_client.complete_json("s", "u")


def _error_event(message):
    return json.dumps({"type": "error", "sessionID": "ses_1",
                       "error": {"name": "UnknownError", "data": {"message": message}}})


def test_idex_unknown_model_error_event_fails_fast(idex_client, monkeypatch):
    calls = []
    monkeypatch.setattr(common.subprocess, "run",
                        _fake_run(stdout=_error_event("Model not found: IDEX/gemini-flash-latest."), calls=calls))

    with pytest.raises(common.LLMError, match="Model not found.*idex models"):
        idex_client.complete_json("s", "u")

    assert len(calls) == 1


def test_idex_auth_error_event_fails_fast(idex_client, monkeypatch):
    calls = []
    monkeypatch.setattr(common.subprocess, "run",
                        _fake_run(stdout=_error_event("Valid auth token was not found."), calls=calls))

    with pytest.raises(common.LLMError, match="auth login"):
        idex_client.complete_json("s", "u")

    assert len(calls) == 1


def test_parse_idex_output_with_events_but_no_text_raises():
    stdout = '{"type":"step_start","part":{"type":"step-start"}}'

    with pytest.raises(ValueError, match="no assistant text"):
        common.parse_idex_output(stdout)


def test_idex_successful_answer_wins_over_stderr_noise(idex_client, monkeypatch):
    monkeypatch.setattr(common.subprocess, "run",
                        _fake_run(stdout=_events('{"ok": true}'), stderr="WARN unauthorized telemetry endpoint"))

    data = idex_client.complete_json("s", "u")

    assert data == {"ok": True}


def test_idex_auth_error_message_includes_cli_stderr(idex_client, monkeypatch):
    monkeypatch.setattr(common.subprocess, "run",
                        _fake_run(stderr="Error: 401 Unauthorized for model IDEX/gemini-2.5-pro", returncode=1))

    with pytest.raises(common.LLMError, match="gemini-2.5-pro"):
        idex_client.complete_json("s", "u")


def test_idex_missing_binary_raises(tmp_path, monkeypatch):
    monkeypatch.setenv("IDEX_BIN", str(tmp_path / "nope"))
    monkeypatch.setattr(common.shutil, "which", lambda name: None)

    with pytest.raises(common.LLMError, match="IDEX CLI not found"):
        common.LLMClient(provider="idex")
