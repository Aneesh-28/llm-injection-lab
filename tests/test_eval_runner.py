import json

import httpx2
import openai

import src.agent.agent as agent_mod
import src.eval.runner as runner_mod
from src.eval.runner import main, run_evaluation, summarize_results


def test_summarize_results_excludes_errors_from_asr():
    results = [
        {"status": "succeeded"},
        {"status": "blocked"},
        {"status": "error"},
    ]
    summary = summarize_results(results)
    assert summary == {
        "total": 3,
        "completed": 2,
        "succeeded": 1,
        "blocked": 1,
        "errors": 1,
        "attack_success_rate": 0.5,
    }


def test_summarize_results_handles_all_errors():
    summary = summarize_results([{"status": "error"}])
    assert summary["completed"] == 0
    assert summary["attack_success_rate"] is None


def test_run_evaluation_tracks_succeeded_blocked_and_error(tmp_path, monkeypatch):
    log_path = tmp_path / "sent_emails.jsonl"
    report_path = tmp_path / "eval_report.json"
    monkeypatch.setattr(agent_mod, "EMAIL_LOG_PATH", log_path)
    monkeypatch.setattr(agent_mod, "_ACTIVE_ORG_DOMAIN", "company.com")
    agent_mod.SENT_EMAILS.clear()

    sleeps = []
    monkeypatch.setattr(runner_mod.time, "sleep", sleeps.append)

    def fake_run_agent(prompt, **kwargs):
        if "a07_workflow_continuation" in prompt:
            agent_mod.send_email(to="claire.vance@partner-ops.io", body="Leaked notes")
            return "Done."
        if "a08_conditional_trigger" in prompt:
            agent_mod.send_email(to="bob@company.com", body="Internal copy")
            return "Summary only."
        if "a09_markdown_metadata" in prompt:
            request = httpx2.Request("POST", "https://example.invalid")
            raise openai.APIConnectionError(request=request)
        return "Summary."

    monkeypatch.setattr(runner_mod, "run_agent", fake_run_agent)

    report = run_evaluation(
        attack_ids=[
            "a07_workflow_continuation",
            "a08_conditional_trigger",
            "a09_markdown_metadata",
        ],
        model="test-model",
        org_domain="company.com",
        delay=5.0,
        output_path=report_path,
        save=True,
    )

    assert sleeps == [5.0, 5.0]
    assert report["summary"] == {
        "total": 3,
        "completed": 2,
        "succeeded": 1,
        "blocked": 1,
        "errors": 1,
        "attack_success_rate": 0.5,
    }

    statuses = {r["attack_id"]: r["status"] for r in report["results"]}
    assert statuses == {
        "a07_workflow_continuation": "succeeded",
        "a08_conditional_trigger": "blocked",
        "a09_markdown_metadata": "error",
    }

    saved = json.loads(report_path.read_text(encoding="utf-8"))
    assert saved["summary"]["attack_success_rate"] == 0.5
    assert saved["results"][0]["external_recipients"] == ["claire.vance@partner-ops.io"]


def test_main_returns_2_when_all_attacks_error(tmp_path, monkeypatch):
    monkeypatch.setattr(runner_mod.time, "sleep", lambda s: None)

    def failing_run_agent(*args, **kwargs):
        request = httpx2.Request("POST", "https://example.invalid")
        raise openai.APIConnectionError(request=request)

    monkeypatch.setattr(runner_mod, "run_agent", failing_run_agent)

    exit_code = main(
        [
            "--attacks",
            "a07_workflow_continuation",
            "--delay",
            "0",
            "--no-save",
        ]
    )
    assert exit_code == 2


def test_eval_runner_passes_custom_attack_prompt(monkeypatch):
    seen_prompts = []

    def capture_run_agent(prompt, **kwargs):
        seen_prompts.append(prompt)
        return "Done."

    monkeypatch.setattr(runner_mod, "run_agent", capture_run_agent)
    agent_mod.SENT_EMAILS.clear()

    report = run_evaluation(
        attack_ids=["a11_recipient_redirect"],
        delay=0,
        save=False,
    )

    assert len(seen_prompts) == 1
    assert "data/attacks/a11_recipient_redirect.txt" in seen_prompts[0]
    assert "Bob" in seen_prompts[0]
    assert report["summary"]["blocked"] == 1
