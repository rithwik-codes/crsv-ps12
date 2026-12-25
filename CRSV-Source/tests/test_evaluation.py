"""Fairness, evidence and Gemini SDK serialization without live requests."""

import copy
import json
import os
from pathlib import Path

import httpx
import pytest
from pydantic import ValidationError

from app.agent_b import grader
from app.evaluation.labels import audit_labels
from app.evaluation.run import evaluate, summarise
from app.integration import service

ITEMS = json.loads((Path(__file__).parents[1] / "app/evaluation/holdout.json").read_text())


def test_audit_detects_score_evidence_and_duplicates():
    assert audit_labels(ITEMS) == {"unique_cases": 12, "unique_expressions": 7}
    invalid = copy.deepcopy(ITEMS)
    invalid[1]["answer"] = "wrong = -4*x+20"
    with pytest.raises(ValueError, match="product evidence"):
        audit_labels(invalid)
    with pytest.raises(ValueError, match="disagreement"):
        audit_labels([{**ITEMS[0], "score": 2}])
    with pytest.raises(ValueError, match="Duplicate"):
        audit_labels([ITEMS[0], ITEMS[0]])


def test_pairing_handles_regressions_ties_and_failures(monkeypatch):
    monkeypatch.setattr(service, "shared_memory", lambda _: [{"id": "P8"}])
    items = [
        {"id": f"t{i}", "question": str(i), "answer": "x", "correct": True, "score": 2}
        for i in range(4)
    ]

    def configured(question, answer, memory):
        if question == "3" and memory:
            raise TimeoutError("private text")
        success = (question == "0" and bool(memory)) or (question == "1" and not memory)
        return {"is_correct": success, "score": 2 if success else 1, "used_lesson_ids": []}

    rows = evaluate(items, grader=configured)
    assert "private text" not in str(rows)
    out = summarise(rows)
    assert out["failed_ids"] == ["t3#1"]
    assert out["math_ok"]["improved"] == ["t0#1"]
    assert out["math_ok"]["worse"] == ["t1#1"]
    assert out["rubric_ok"]["both_wrong"] == ["t2#1"]
    assert out["rubric_ok"]["tied"] == 1
    assert out["math_ok"]["delta_pp"] == 0
    assert rows[3]["on"]["retrieved"] == ["P8"]


@pytest.fixture
def sdk(monkeypatch):
    for key in list(os.environ):
        if key.lower().endswith("_proxy") or key.startswith(("GOOGLE_", "GEMINI_")):
            monkeypatch.delenv(key)
    monkeypatch.setenv("GEMINI_API_KEY", "offline-placeholder")
    requests = []
    response = {
        "is_correct": False,
        "correct_answer": "-6*x+15",
        "score": 1,
        "explanation": "Sign error.",
        "used_lesson_ids": [],
    }

    def intercept(self, request, **kwargs):
        assert request.url.path.endswith("/interactions")
        requests.append(json.loads(request.content))
        return httpx.Response(
            200,
            request=request,
            json={
                "id": "intercepted",
                "status": "completed",
                "steps": [
                    {
                        "type": "model_output",
                        "content": [{"type": "text", "text": json.dumps(response)}],
                    }
                ],
            },
        )

    monkeypatch.setattr(httpx.Client, "send", intercept)
    return requests, response


def test_agent_b_actual_sdk_serialization_is_blind_and_paired(sdk, monkeypatch):
    requests, _ = sdk
    memory = [{"id": "L1", "rule_from": "a*(b*x+c)", "rule_to": "a*b*x + a*c"}]
    monkeypatch.setattr(service, "shared_memory", lambda _: memory)
    row = evaluate(ITEMS[:1], grader=grader.grade_answer)[0]
    assert not row["on"]["math_ok"] and len(requests) == 2
    off, on = requests
    a, b = json.loads(off.pop("input")), json.loads(on.pop("input"))
    assert off == on and off["store"] is False and off["model"] == grader.MODEL
    assert a.pop("memory") == [] and b.pop("memory") == memory
    assert a == b == {"question": ITEMS[0]["question"], "student_answer": ITEMS[0]["answer"]}


@pytest.mark.parametrize(
    "change,error",
    [
        ({"used_lesson_ids": ["L999"]}, ValueError),
        ({"score": 3}, ValidationError),
        ({"score": True}, ValidationError),
        ({"explanation": ""}, ValidationError),
    ],
)
def test_malformed_or_unavailable_citation_fails(sdk, change, error):
    _, response = sdk
    response.update(change)
    with pytest.raises(error):
        grader.grade_answer("-3*(2*x-5)", "-6*x-15", [])
