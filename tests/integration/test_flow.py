"""Needs a disposable database in TEST_DATABASE_URL. Model calls are faked."""
import json
import os
from pathlib import Path

import pytest

URL = os.environ.get("TEST_DATABASE_URL")
if not URL:
    pytest.skip("set TEST_DATABASE_URL to run database tests", allow_module_level=True)

from app.evaluation.run import evaluate, summarise  # noqa: E402
from app.integration import service  # noqa: E402
from app.verification import api as store  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
EXAMPLES = ROOT / "app/agent_a/examples"


@pytest.fixture(autouse=True)
def fresh_schema(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", URL)
    monkeypatch.setenv("PGOPTIONS", "-c search_path=integration_test")
    with store.connect() as db:
        db.execute("DROP SCHEMA IF EXISTS integration_test CASCADE")
        db.execute("CREATE SCHEMA integration_test")
        db.execute((ROOT / "app/verification/schema.sql").read_text())
        db.execute((ROOT / "app/integration/policy.sql").read_text())


def fake_grader(question, answer, memory):
    return {"is_correct": True, "score": 1, "correct_answer": "", "explanation": "",
            "used_lesson_ids": [m["id"] for m in memory]}


def learn_one():
    feedback = json.loads((EXAMPLES / "feedback.json").read_text())
    proposal = (EXAMPLES / "mock_proposal.json").read_text()
    return service.learn_and_verify(feedback, provider=lambda _: proposal)


def test_approved_lesson_reaches_agent_b_only_with_memory_on():
    assert learn_one()["status"] == "approved"
    on = service.grade("-3*(2*x-5)", "-6*x-15", True, fake_grader)
    off = service.grade("-3*(2*x-5)", "-6*x-15", False, fake_grader)
    assert on["retrieved_ids"] == ["L1"] and off["retrieved_ids"] == []


def test_bad_and_pending_lessons_never_reach_agent_b():
    bad = json.loads((ROOT / "shared/lesson_example.json").read_text())
    bad["rule_to"] = "a*b*x - a*c"
    receipt = store.publish(store.Lesson.model_validate(bad))
    assert service.shared_memory("-3*(2*x-5)") == []
    assert store.verify_lesson(receipt["id"])["status"] == "rejected"
    assert service.shared_memory("-3*(2*x-5)") == []


def test_unrelated_question_gets_nothing_and_new_policy_supersedes():
    learn_one()
    service.set_policy("old rule")
    service.set_policy("new rule")
    assert service.shared_memory("4+5") == []
    assert [m.get("teacher_rule") for m in service.shared_memory("-3*(2*x-5)")] == [None, "new rule"]


def test_evaluation_counts_errors_and_ties():
    def flaky(question, answer, memory):
        if question.startswith("6*"):
            raise RuntimeError
        return fake_grader(question, answer, memory)

    items = json.loads((ROOT / "app/evaluation/holdout.json").read_text())
    summary = summarise(evaluate(items, grader=flaky))
    assert summary["failed_pairs"] == 2 and summary["pairs"] == 10
    assert summary["math_ok"]["tied"] == 10


def test_holdout_labels_match_the_algebra():
    from app.agent_a.algebra import parse_answer, parse_problem

    for item in json.loads((ROOT / "app/evaluation/holdout.json").read_text()):
        final = item["answer"].split("=")[-1].strip()
        correct = parse_answer(final) == parse_problem(item["question"]).expand()
        assert correct == item["correct"], item["id"]
        assert item["score"] == int(correct) + int("=" in item["answer"]), item["id"]


def test_http_routes(monkeypatch):
    from fastapi.testclient import TestClient

    from app.main import app

    monkeypatch.setenv("DATABASE_URL", URL)
    with TestClient(app) as api:
        assert api.post("/policy", json={"rule_text": "show both products"}).status_code == 201
