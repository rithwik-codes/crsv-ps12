"""Use the same canonical topic parser and approved PostgreSQL view in both entry points."""

import json
import os
import sys
from dataclasses import dataclass, field
from time import perf_counter

from app.agent_a.algebra import Unsupported, parse_problem
from app.verification import api as store


def get_topic_tags(question):
    try:
        return parse_problem(question).tags()
    except Unsupported:
        return []


def retrieve_lessons(tags):
    """Match all tags of a candidate to the question, then rank the eligible rows."""
    if not tags:
        return []
    with store.connect() as db:
        db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        lessons = store.ranked(db, tags, 3, require_scope=True)
        memory = [
            {
                "id": f"L{r['id']}",
                "rule_text": r["rule_text"],
                "rule_from": r["rule_from"],
                "rule_to": r["rule_to"],
                "example": r["example"],
                "confidence": r["confidence"],
                "relevance": r["relevance"],
            }
            for r in lessons
            if r["origin"] in {"manual", os.getenv("CRSV_MODE", "live")}
        ]
        memory += [
            {"id": f"P{r['id']}", "teacher_rule": r["rule_text"]}
            for r in db.execute(
                "SELECT id, rule_text FROM teacher_policies WHERE status='approved'"
            )
        ]
    return memory


def agent_b(question, student_answer, memory_enabled=True):
    tags = get_topic_tags(question)
    return {
        "agent": "agent_b",
        "question": question,
        "student_answer": student_answer,
        "memory_enabled": memory_enabled,
        "topic_tags": tags,
        "retrieved_lessons": retrieve_lessons(tags) if memory_enabled else [],
    }


@dataclass
class AgentSession:
    """Private working history. Never reuse cached lesson text or include it in OFF runs."""

    name: str
    history: list[dict] = field(default_factory=list, init=False)

    def lookup(self, question):
        start = perf_counter()
        memory = retrieve_lessons(get_topic_tags(question))
        ids = [r["id"] for r in memory]
        previous = {item for entry in self.history for item in entry["retrieved_ids"]}
        event = {
            "agent": self.name,
            "question": question,
            "prior_lookups": len(self.history),
            "seen_again": [item for item in ids if item in previous],
            "retrieved_ids": ids,
            "latency_ms": round(1000 * (perf_counter() - start), 2),
        }
        self.history.append(event)
        del self.history[:-32]
        return event, memory


def run_tests():
    """Vaishnav's four original scenarios with one isolated fake store."""
    from unittest.mock import patch

    def fake(tags):
        return [{"id": "L001"}] if {"distributive-property", "negative-sign"} <= set(tags) else []

    with patch.object(sys.modules[__name__], "retrieve_lessons", fake):
        for q, answer, on, expected in [
            ("-3(2x-5)", "-6x-15", True, ["L001"]),
            ("-3(2x-5)", "-6x-15", False, []),
            ("4+5", "9", True, []),
            ("3(x+5)", "3x+15", True, []),
        ]:
            assert [r["id"] for r in agent_b(q, answer, on)["retrieved_lessons"]] == expected
    print("All 4 Agent B scenarios passed (mock store).")


if __name__ == "__main__":
    if "--test" in sys.argv:
        run_tests()
    else:
        from app.integration.service import grade

        print(
            json.dumps(
                grade(
                    input("Enter algebra question: "),
                    input("Enter student answer: "),
                    input("Enable memory? (yes/no): ").lower() == "yes",
                ),
                indent=2,
            )
        )
