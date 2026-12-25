"""Synthetic fixtures only. Never load a team's environment file."""

import json
from pathlib import Path

import pytest

from app.agent_a import Lesson, learn

ROOT = Path(__file__).resolve().parents[2]
EXAMPLES = ROOT / "app" / "agent_a" / "examples"


@pytest.fixture(autouse=True)
def isolated(monkeypatch):
    for name in (
        "GEMINI_API_KEY",
        "GOOGLE_API_KEY",
        "AGENT_A_MODEL",
        "DATABASE_URL",
        "TEST_DATABASE_URL",
        "PGOPTIONS",
    ):
        monkeypatch.delenv(name, raising=False)


@pytest.fixture
def feedback():
    return json.loads((EXAMPLES / "feedback.json").read_text(encoding="utf-8"))


@pytest.fixture
def proposal():
    return json.loads((EXAMPLES / "mock_proposal.json").read_text(encoding="utf-8"))


@pytest.fixture
def expected():
    return json.loads((ROOT / "shared" / "lesson_example.json").read_text(encoding="utf-8"))


@pytest.fixture
def lesson(feedback, proposal):
    candidate = learn(feedback, provider=lambda _: json.dumps(proposal))
    assert isinstance(candidate, Lesson)
    return candidate
