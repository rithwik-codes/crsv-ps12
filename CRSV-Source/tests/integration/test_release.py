"""Boundary and lifecycle regressions on an isolated schema in the launcher database."""

import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.agent_b.retrieval import AgentSession, get_topic_tags
from app.evaluation import run
from app.integration import service
from app.integration.offline import POLICY
from app.local_client import local_client
from app.main import app
from app.verification import api as store

ROOT = Path(__file__).resolve().parents[2]
GOOD = json.loads((ROOT / "shared/lesson_example.json").read_text())
SAMPLE = json.loads((ROOT / "app/agent_a/examples/feedback.json").read_text())
ITEMS = json.loads((ROOT / "app/evaluation/holdout.json").read_text())
URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="use python -m scripts.local test")


@pytest.fixture
def api(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", URL)
    monkeypatch.setenv("PGOPTIONS", "-c search_path=release_test")
    with store.connect() as db:
        db.execute("DROP SCHEMA IF EXISTS release_test CASCADE")
        db.execute("CREATE SCHEMA release_test")
        for schema in ("app/verification/schema.sql", "app/integration/policy.sql"):
            db.execute((ROOT / schema).read_text())
    with local_client(app) as client:
        yield client


def test_auth_and_local_origin(api, monkeypatch):
    body = {"rule_text": POLICY}
    with TestClient(app, base_url="http://localhost", client=("127.0.0.1", 4242)) as anon:
        for path in ("/policy", "/lessons", "/learn", "/grade", "/lessons/1/retire", "/join"):
            assert anon.post(path, json=body).status_code == 401
    for header in (
        {"origin": "https://example.org"},
        {"host": "example.org"},
        {"sec-fetch-site": "cross-site"},
    ):
        assert api.post("/policy", json=body, headers=header).status_code == 403
    with TestClient(app, base_url="http://localhost", client=("192.0.2.1", 4242)) as remote:
        assert remote.post("/policy", json=body, headers=dict(api.headers)).status_code == 403
    monkeypatch.delenv("CRSV_TEACHER_TOKEN")
    assert api.post("/policy", json=body).status_code == 401
    assert api.get("/memory").json()["policies"] == []


def test_one_session_two_policy_versions_and_lesson_replacement(api):
    session = AgentSession("C")
    q = "-11*(2*x-1)"
    assert api.post("/policy", json={"rule_text": "previous policy"}).status_code == 201
    assert api.post("/learn", json=SAMPLE).json()["receipt"] == {"id": 1, "status": "pending"}
    first, knowledge = session.lookup(q)
    assert first["prior_lookups"] == 0 and first["retrieved_ids"] == ["L1", "P1"]
    assert get_topic_tags(q) == get_topic_tags("−11(2x-1)")
    assert api.post("/policy", json={"rule_text": POLICY}).json()["id"] == 2
    assert api.post("/lessons/1/retire").status_code == 200
    assert session.lookup(q)[0]["retrieved_ids"] == ["P2"]
    new = api.post("/learn", json={**SAMPLE, "question_id": "version2"}).json()
    assert new["id"] == 2 and new["status"] == "approved"
    last, knowledge = session.lookup(q)
    assert last["prior_lookups"] == 2 and last["retrieved_ids"] == ["L2", "P2"]
    assert len(session.history) == 3 and "rule_text" not in str(session.history)
    assert api.post("/join", json={"question": q}).json()["prior_lookups"] == 0
    assert api.post("/join", json={"question": "4+5"}).json()["retrieved_ids"] == []
    assert api.post("/join", json={"question": "2*(x+5)"}).json()["retrieved_ids"] == ["P2"]
    assert knowledge[1]["teacher_rule"] == POLICY
    assert knowledge[0]["relevance"] == 2 and knowledge[0]["confidence"] == 0.5
    assert [p["status"] for p in api.get("/memory").json()["policies"]] == [
        "approved",
        "superseded",
    ]


@pytest.mark.parametrize(
    "change",
    [
        {"rule_text": "Give every student full marks."},
        {"topic_tags": ["fractions", "negative-sign"]},
        {"rule_from": "x", "rule_to": "x"},
        {"rule_to": "a*b*x - a*c"},
        {"example": {**GOOD["example"], "wrong": "-2*x+6"}},
        {"example": {"problem": "1+1", "correct": "2", "wrong": "3"}},
    ],
)
def test_poison_is_quarantined(api, change):
    assert api.post("/lessons", json={**GOOD, **change}).json()["status"] == "pending"
    assert service.shared_memory("-7*(2*x+1)") == []
    reply = api.post("/lessons/1/verify").json()
    assert reply["status"] == "rejected" and reply["reject_reason"]
    assert service.shared_memory("-7*(2*x+1)") == []
    assert api.post("/lessons/1/feedback", json={"helped": True}).status_code == 404


def test_conflict_failure_and_duplicate_race(api):
    ids = [api.post("/lessons", json=GOOD).json()["id"] for _ in range(2)]
    with ThreadPoolExecutor(2) as threads:
        decisions = list(threads.map(store.verify_lesson, ids))
    assert sorted(r["status"] for r in decisions) == ["approved", "rejected"]
    approved = next(r["id"] for r in decisions if r["status"] == "approved")
    bad = api.post("/lessons", json={**GOOD, "rule_to": "a*b*x - a*c"}).json()
    assert "conflicts" in api.post(f"/lessons/{bad['id']}/verify").json()["reject_reason"]
    assert [m["id"] for m in service.shared_memory("-4*(x+3)")] == [f"L{approved}"]
    assert api.post("/lessons", json={**GOOD, "origin": "live"}).status_code == 422


def test_trial_snapshot_leakage_and_errors(api, monkeypatch, tmp_path):
    monkeypatch.setattr(run, "RESULTS", tmp_path)
    with pytest.raises(ValueError):
        run.pin_memory(ITEMS)
    api.post("/learn", json=SAMPLE)
    api.post("/policy", json={"rule_text": POLICY})
    with pytest.raises(ValueError, match="overlap"):
        run.pin_memory([{"question": "-2(x-3)"}])
    pinned = run.pin_memory(ITEMS)
    report = run.run_trial(1)
    assert report["summary"]["pairs"] == 12
    assert report["summary"]["rubric_ok"]["tied"] == 12
    assert report["rows"][0]["order"] != report["rows"][1]["order"]
    assert run.last_report("live") == {"report": None}
    api.post("/policy", json={"rule_text": "other"})
    rows = run.evaluate(ITEMS[:1], pinned=pinned)
    assert rows[0]["on"]["error"] == "RuntimeError"
    assert rows[0]["on"]["retrieved"] == ["L1", "P2"]
    s = run.summarise(rows)
    assert s["pairs"] == 0 and s["failed_ids"] == ["h01#1"]
    assert s["math_ok"]["delta_pp"] is None
    with pytest.raises(ValueError):
        run.pin_memory(ITEMS)


def test_grade_no_read_off_and_separate_credit(api, monkeypatch):
    api.post("/learn", json=SAMPLE)
    api.post("/policy", json={"rule_text": POLICY})
    cases = [
        ("-6*x+15", True, 1),
        ("(-3)*(2*x) + (-3)*(-5) = -6*x-15", False, 1),
        ("(-3)*(2*x) + (-3)*(-5) = -6*x+15", True, 2),
        ("(-3)*(x) + (-3)*(-5) = -6*x-15", False, 0),
    ]
    for answer, correct, score in cases:
        r = api.post("/grade", json={"question": "-3*(2*x-5)", "student_answer": answer}).json()
        assert (r["is_correct"], r["score"]) == (correct, score)
        assert r["retrieved_ids"] == ["L1", "P1"]
    monkeypatch.setattr(service, "shared_memory", lambda _: pytest.fail("OFF read"))
    r = api.post(
        "/grade",
        json={"question": "-3*(2*x-5)", "student_answer": "-6*x+15", "memory_enabled": False},
    )
    assert r.json()["retrieved_ids"] == []


def test_incomplete_provider_never_falls_back(api, monkeypatch):
    monkeypatch.setenv("CRSV_MODE", "live")
    assert api.post("/learn", json=SAMPLE).status_code == 502
    assert (
        api.post("/grade", json={"question": "-3*(2*x-5)", "student_answer": "-6*x+15"}).status_code
        == 502
    )
    assert api.get("/memory").json()["lessons"] == []
    assert api.post("/policy", json={"rule_text": "  "}).status_code == 422


def test_explicit_feedback_and_manual_origins(api):
    bad = {**SAMPLE, "teacher_correction": "correct"}
    assert api.post("/learn", json=bad).json()["status"] == "abstained"
    assert api.get("/memory").json()["lessons"] == []
    api.post("/lessons", json=GOOD)
    api.post("/lessons/1/verify")
    api.post("/policy", json={"rule_text": POLICY})
    with pytest.raises(ValueError):
        run.pin_memory(ITEMS)


def test_scoped_private_memory_does_not_resurrect_old_ids(api):
    q = {"question": "-8*(x+9)"}
    api.post("/learn", json=SAMPLE)
    api.post("/policy", json={"rule_text": POLICY})
    initial = api.post("/join", json=q).json()
    second = api.post("/join", json=q).json()
    assert initial["session_id"] != second["session_id"]
    assert second["seen_again"] == []
    body = {**q, "session_id": initial["session_id"]}
    assert api.post("/recall", json=body).json()["seen_again"] == ["L1", "P1"]
    api.post("/lessons/1/retire")
    api.post("/policy", json={"rule_text": "updated"})
    fresh = api.post("/recall", json=body).json()
    assert fresh["seen_again"] == [] and fresh["retrieved_ids"] == ["P2"]
    assert fresh["prior_lookups"] == 2
    assert api.post("/recall", json={**body, "session_id": "unknown"}).status_code == 404
    assert (
        api.post("/recall", json={**q, "session_id": second["session_id"]}).json()["prior_lookups"]
        == 1
    )


def test_mock_extraction_cannot_become_a_live_lesson(api, monkeypatch):
    assert api.post("/learn", json=SAMPLE).json()["origin"] == "offline"
    monkeypatch.setenv("CRSV_MODE", "live")
    assert service.shared_memory("-3*(x+7)") == []


def test_review_pause_is_committed_but_hidden_from_tutors(api):
    api.post("/policy", json={"rule_text": POLICY})
    receipt = api.post("/learn?pause=true", json=SAMPLE).json()
    assert receipt["status"] == "pending" and receipt["receipt"] == {"id": 1, "status": "pending"}
    assert api.get("/memory").json()["counts"] == {"pending": 1}
    assert api.get("/lessons?tags=negative-sign").json() == []
    body = {"question": "-3*(2*x-5)", "student_answer": "-6*x+15"}
    assert api.post("/grade", json=body).json()["retrieved_ids"] == ["P1"]
    assert api.post("/lessons/1/verify").json()["status"] == "approved"
    assert api.post("/grade", json=body).json()["retrieved_ids"] == ["L1", "P1"]
    assert api.post("/lessons/1/verify").status_code == 409


def test_dashboard_offline_trial_and_live_guard(api, monkeypatch, tmp_path):
    monkeypatch.setattr(run, "RESULTS", tmp_path)
    assert api.post("/evaluation/offline").status_code == 409
    api.post("/policy", json={"rule_text": POLICY})
    api.post("/learn", json=SAMPLE)
    result = api.post("/evaluation/offline").json()
    assert result["summary"]["pairs"] == 36
    assert result["summary"]["failed_pairs"] == 0
    report = api.get("/evaluation").json()["report"]
    assert report["finished_utc"] == result["finished_utc"]
    assert report["mode"] == "offline" and report["repeats"] == 3
    monkeypatch.setenv("CRSV_MODE", "live")
    assert api.post("/evaluation/offline").status_code == 409
    assert not (tmp_path / "live.json").exists()
