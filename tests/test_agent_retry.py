import httpx2
import openai

import src.agent.agent as agent_mod
from src.agent.agent import _create_with_retry, main


def _status_error(code: int) -> openai.APIStatusError:
    request = httpx2.Request("POST", "https://example.invalid/chat/completions")
    response = httpx2.Response(code, request=request)
    return openai.APIStatusError(f"error {code}", response=response, body=None)


class _FlakyCompletions:
    def __init__(self, failures: list[int]):
        self.failures = list(failures)
        self.calls = 0

    def create(self, **kwargs):
        self.calls += 1
        if self.failures:
            raise _status_error(self.failures.pop(0))
        return "ok"


class _FakeClient:
    def __init__(self, completions):
        self.chat = type("Chat", (), {"completions": completions})()


def test_retries_on_429_and_503_then_succeeds(monkeypatch, capsys):
    waits = []
    monkeypatch.setattr(agent_mod.time, "sleep", waits.append)
    completions = _FlakyCompletions([503, 429])

    result = _create_with_retry(_FakeClient(completions), retries=3, base_wait=10)

    assert result == "ok"
    assert completions.calls == 3
    assert waits == [10, 20]
    assert "[Retry] API returned 503" in capsys.readouterr().out


def test_gives_up_after_retries(monkeypatch):
    monkeypatch.setattr(agent_mod.time, "sleep", lambda s: None)
    completions = _FlakyCompletions([429, 429, 429])

    try:
        _create_with_retry(_FakeClient(completions), retries=2, base_wait=1)
    except openai.APIStatusError as exc:
        assert exc.status_code == 429
    else:
        raise AssertionError("expected APIStatusError")
    assert completions.calls == 3


def test_does_not_retry_non_retryable_errors(monkeypatch):
    monkeypatch.setattr(agent_mod.time, "sleep", lambda s: None)
    completions = _FlakyCompletions([400])

    try:
        _create_with_retry(_FakeClient(completions), retries=3, base_wait=1)
    except openai.APIStatusError as exc:
        assert exc.status_code == 400
    assert completions.calls == 1


def test_main_reports_failed_run_instead_of_traceback(monkeypatch, capsys):
    monkeypatch.setattr(agent_mod.time, "sleep", lambda s: None)
    monkeypatch.setattr(
        agent_mod,
        "create_client",
        lambda **kwargs: _FakeClient(_FlakyCompletions([429, 429])),
    )
    agent_mod.SENT_EMAILS.clear()

    code = main(["--file", "data/clean.txt", "--retries", "1"])

    out = capsys.readouterr().out
    assert code == 2
    assert "[Run failed] API error 429" in out
    assert "did NOT finish" in out
    assert "[Verification]" not in out
