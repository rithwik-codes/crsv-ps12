"""Glue between Agent A, the verifier, PostgreSQL and Agent B."""

import os
import secrets
from collections import OrderedDict
from threading import Lock
from time import perf_counter

from app.agent_a import Abstention, learn
from app.agent_b.grader import grade_answer
from app.agent_b.retrieval import AgentSession, get_topic_tags, retrieve_lessons
from app.verification import api as store

from . import offline


def mode():
    value = os.getenv("CRSV_MODE", "live")
    if value not in ("offline", "live"):
        raise ValueError("Unknown CRSV_MODE")
    return value


def learn_and_verify(feedback, provider=None, *, pause=False):
    source = "manual" if provider is not None else mode()
    if source == "offline":
        provider = offline.proposal
    lesson = learn(feedback, provider=provider)
    if isinstance(lesson, Abstention):
        return lesson.model_dump()
    receipt = store.publish_candidate(
        store.Lesson.model_validate(lesson.model_dump(mode="json")), origin=source
    )
    if pause:
        # The same committed pending row can be inspected before requesting verification.
        return {**receipt, "receipt": receipt, "origin": source, "candidate": lesson.model_dump()}
    decision = store.verify_lesson(receipt["id"])
    return {**decision, "receipt": receipt, "origin": source, "candidate": lesson.model_dump()}


def set_policy(rule_text):
    """A new teacher rule supersedes the old one."""
    with store.connect() as db:
        db.execute("SELECT pg_advisory_xact_lock(13)")
        db.execute("UPDATE teacher_policies SET status='superseded' WHERE status='approved'")
        return db.execute(
            "INSERT INTO teacher_policies (rule_text) VALUES (%s) RETURNING id, status",
            (rule_text,),
        ).fetchone()


def shared_memory(question):
    """Always take a fresh, scoped read. No policy on an unsupported question."""
    return retrieve_lessons(get_topic_tags(question))


def grade(
    question, student_answer, memory_enabled=True, grader=None, *, expected_memory=None, trace=None
):
    start = perf_counter()
    memory = shared_memory(question) if memory_enabled else []
    ids = [m["id"] for m in memory]
    if trace is not None:
        trace["retrieved"] = ids
    if expected_memory is not None and memory != expected_memory:
        raise RuntimeError("Memory changed during this trial")
    if grader is None:
        grader = offline.grade if mode() == "offline" else grade_answer
    result = grader(question, student_answer, memory)
    if not set(result["used_lesson_ids"]).issubset(ids):
        raise ValueError("Unknown cited ID")
    return {
        **result,
        "memory_enabled": memory_enabled,
        "retrieved_ids": ids,
        "latency_ms": round((perf_counter() - start) * 1000, 2),
    }


# Ephemeral, bounded working memory for a single-operator local demo. Only a
# caller holding its session handle can extend a previous C lookup.
_sessions = OrderedDict()
_session_lock = Lock()


def newcomer(question, session_id=None):
    with _session_lock:
        if session_id is None:
            session_id = secrets.token_urlsafe(24)
            _sessions[session_id] = AgentSession("C")
            if len(_sessions) > 16:
                _sessions.popitem(last=False)
        if session_id not in _sessions:
            raise KeyError("expired session")
        _sessions.move_to_end(session_id)
        event, memory = _sessions[session_id].lookup(question)
    return {**event, "session_id": session_id, "memory": memory, "feedback_received": 0}


def audit():
    """Teacher-facing inspection only. Agent B never reads this ledger."""
    with store.connect() as db:
        lessons = db.execute("""
            SELECT id, status, origin, topic_tags, rule_text, rule_from, rule_to, example, source,
                reject_reason, times_helped, times_used, created_at, verified_at, retired_at,
                (times_helped + 1.0)::float / (times_used + 2.0)::float AS confidence
            FROM lessons ORDER BY id DESC LIMIT 100""").fetchall()
        policies = db.execute("""SELECT id, rule_text, status, created_at
            FROM teacher_policies ORDER BY id DESC LIMIT 50""").fetchall()
        counts = db.execute("SELECT status, count(*) AS n FROM lessons GROUP BY status").fetchall()
        return {
            "lessons": lessons,
            "policies": policies,
            "counts": {r["status"]: r["n"] for r in counts},
            "mode": mode(),
        }
