import copy, json, os
from pathlib import Path

import psycopg
import pytest

URL = os.environ.get("TEST_DATABASE_URL")
if not URL:
    pytest.skip("set TEST_DATABASE_URL to run database tests", allow_module_level=True)

# tests use their own schema, so real lessons are never touched
os.environ["DATABASE_URL"] = URL
os.environ["PGOPTIONS"] = "-c search_path=ps12_test"

from fastapi.testclient import TestClient
from app.main import app

ROOT = Path(__file__).parent.parent
GOOD = json.loads((ROOT / "shared" / "lesson_example.json").read_text())
client = TestClient(app)


@pytest.fixture(autouse=True)
def fresh_db():
    with psycopg.connect(URL) as db:
        db.execute("DROP SCHEMA IF EXISTS ps12_test CASCADE")
        db.execute("CREATE SCHEMA ps12_test")
        db.execute((ROOT / "app" / "verification" / "schema.sql").read_text())


def publish(lesson=GOOD):
    return client.post("/lessons", json=lesson).json()["id"]


def check(lesson_id):
    return client.post(f"/lessons/{lesson_id}/verify").json()


def retrieved(tag="negative-sign"):
    return [x["id"] for x in client.get("/lessons", params={"tags": tag}).json()]


def test_end_to_end():
    lesson_id = publish()
    assert retrieved() == []  # pending is hidden
    assert check(lesson_id)["status"] == "approved"
    assert retrieved() == [lesson_id]
    assert retrieved("fractions") == []  # unrelated topic


def test_bad_lesson_never_reaches_agent_b():
    bad = copy.deepcopy(GOOD)
    bad["rule_to"] = "a*b*x - a*c"
    lesson_id = publish(bad)
    assert retrieved() == []
    assert check(lesson_id)["status"] == "rejected"
    assert retrieved() == []


def test_duplicate_rejected():
    first, second = publish(), publish()
    check(first)
    assert "duplicate" in check(second)["reject_reason"]
    assert retrieved() == [first]


def test_retired_is_hidden():
    lesson_id = publish()
    check(lesson_id)
    assert client.post(f"/lessons/{lesson_id}/retire").status_code == 200
    assert retrieved() == []
    assert client.post(f"/lessons/{lesson_id}/verify").status_code == 409


def test_client_cannot_set_status():
    assert client.post("/lessons", json={**GOOD, "status": "approved"}).status_code == 422


def test_feedback_changes_confidence():
    lesson_id = publish()
    check(lesson_id)
    client.post(f"/lessons/{lesson_id}/feedback", json={"helped": True})
    row = client.get("/lessons", params={"tags": "negative-sign"}).json()[0]
    assert row["confidence"] == pytest.approx(2 / 3)
