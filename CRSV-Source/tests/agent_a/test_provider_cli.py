import json
import os
from pathlib import Path

import httpx
import pytest

from app.agent_a import ProviderError, learn
from app.agent_a.__main__ import main
from app.agent_a.models import Proposal

EXAMPLES = Path(__file__).resolve().parents[2] / "app/agent_a/examples"
FEEDBACK = str(EXAMPLES / "feedback.json")
REPLAY = ["--replay", str(EXAMPLES / "mock_proposal.json")]
PUBLISH = ["--publish", "http://127.0.0.1:8000"]


@pytest.fixture
def no_http(monkeypatch):
    def block(*args, **kwargs):
        pytest.fail("unexpected outbound request")

    monkeypatch.setattr(httpx.Client, "send", block)


def test_replay_cli(capsys, expected, no_http):
    assert main([FEEDBACK, *REPLAY]) == 0
    captured = capsys.readouterr()
    assert json.loads(captured.out) == expected
    assert "Offline" in captured.err


def test_no_replay_publish(no_http):
    with pytest.raises(SystemExit) as exc:
        main([FEEDBACK, *REPLAY, *PUBLISH])
    assert exc.value.code == 2


def test_no_secret_no_fallback(no_http, capsys):
    assert main([FEEDBACK, "--dry-run"]) == 1
    captured = capsys.readouterr()
    assert "GEMINI_API_KEY" in captured.err
    assert not captured.out


@pytest.mark.parametrize(
    "raw,reason",
    [
        ("oops", "invalid_feedback"),
        ('{"question_id":"x","question_id":"y"}', "invalid_feedback"),
        (" " * 8193, "invalid_feedback"),
        ("[]", "invalid_feedback"),
    ],
)
def test_bad_json_is_not_published(no_http, capsys, tmp_path, raw, reason):
    path = tmp_path / "input.json"
    path.write_text(raw, encoding="utf-8")
    assert main([str(path), *PUBLISH]) == 2
    assert json.loads(capsys.readouterr().out) == {"status": "abstained", "reason": reason}


def test_valid_non_mistake_never_publishes(feedback, no_http, capsys, tmp_path):
    path = tmp_path / "sound.json"
    path.write_text(json.dumps({**feedback, "original_grade": "incorrect"}), encoding="utf-8")
    assert main([str(path), *PUBLISH]) == 2
    assert json.loads(capsys.readouterr().out)["reason"] == "sound_original_grade"


def test_injected_provider_error_is_sanitized(feedback):
    def failing_provider(_):
        raise RuntimeError("private details")

    with pytest.raises(ProviderError) as exc:
        learn(feedback, provider=failing_provider)
    assert "private details" not in str(exc.value)


@pytest.fixture
def offline_sdk(monkeypatch):
    # Exercise the real SDK serializer/decoder. Intercept HTTP before it can leave the process.
    for name in list(os.environ):
        if name.lower().endswith("_proxy") or name.startswith(("GOOGLE_", "GEMINI_")):
            monkeypatch.delenv(name)
    monkeypatch.setenv("GEMINI_API_KEY", "offline-placeholder")
    monkeypatch.setenv("AGENT_A_MODEL", "fixture-model")


@pytest.mark.parametrize("publish", [True, False])
def test_real_sdk_with_mocked_http(offline_sdk, monkeypatch, capsys, proposal, expected, publish):
    calls = []

    def intercept(self, request, **kwargs):
        assert request.method == "POST"
        calls.append(request.url.path)
        body = json.loads(request.content)
        if request.url.path == "/lessons":
            assert body == expected
            return httpx.Response(201, request=request, json={"id": 731, "status": "pending"})
        assert request.url.path.endswith("/interactions")
        assert body["model"] == ("override" if publish else "fixture-model")
        assert body["store"] is False
        assert json.loads(body["input"]) == expected["example"]
        assert body["response_format"]["schema"] == Proposal.model_json_schema()
        assert body["response_format"]["mime_type"] == "application/json"
        content = [{"type": "text", "text": json.dumps(proposal)}]
        return httpx.Response(
            200,
            request=request,
            json={
                "id": "simulated",
                "status": "completed",
                "steps": [{"type": "model_output", "content": content}],
            },
        )

    monkeypatch.setattr(httpx.Client, "send", intercept)
    options = [*PUBLISH, "--model", "override"] if publish else []
    assert main([FEEDBACK, *options]) == 0
    assert len(calls) == (2 if publish else 1)
    assert json.loads(capsys.readouterr().out) == (
        {"id": 731, "status": "pending"} if publish else expected
    )


@pytest.mark.parametrize("case", ["failure", "incomplete", "bad_rule"])
def test_model_problems_block_publish(offline_sdk, monkeypatch, capsys, case):
    calls = []

    def intercept(self, request, **kwargs):
        calls.append(request.url.path)
        if case == "failure":
            raise RuntimeError("private details")
        return httpx.Response(
            200,
            request=request,
            json={
                "id": "simulated",
                "status": "incomplete" if case == "incomplete" else "completed",
                "steps": [{"type": "model_output", "content": [{"type": "text", "text": "{}"}]}],
            },
        )

    monkeypatch.setattr(httpx.Client, "send", intercept)
    assert main([FEEDBACK, *PUBLISH]) == (2 if case == "bad_rule" else 1)
    assert len(calls) == 1 and calls[0].endswith("/interactions")
    captured = capsys.readouterr()
    assert "private details" not in captured.err
    if case == "bad_rule":
        assert json.loads(captured.out)["reason"] == "invalid_proposal"
