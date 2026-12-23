"""Glue between Agent A, the verifier, PostgreSQL and Agent B."""
from app.agent_a import Abstention, learn
from app.agent_a.algebra import Unsupported, parse_problem
from app.agent_b.grader import grade_answer
from app.verification import api as store


def learn_and_verify(feedback, provider=None):
    lesson = learn(feedback, provider=provider)
    if isinstance(lesson, Abstention):
        return lesson.model_dump()
    receipt = store.publish(store.Lesson.model_validate(lesson.model_dump(mode="json")))
    return store.verify_lesson(receipt["id"])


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
    """Approved knowledge relevant to this question. Unrelated questions get nothing."""
    try:
        tags = parse_problem(question).tags()
    except Unsupported:
        return []
    memory = [
        {"id": f"L{r['id']}", "rule_text": r["rule_text"], "rule_from": r["rule_from"],
         "rule_to": r["rule_to"], "example": r["example"]}
        for r in store.retrieve(tags=tags, limit=3)
    ]
    with store.connect() as db:
        memory += [
            {"id": f"P{r['id']}", "teacher_rule": r["rule_text"]}
            for r in db.execute("SELECT id, rule_text FROM teacher_policies WHERE status='approved'")
        ]
    return memory


def grade(question, student_answer, memory_enabled=True, grader=grade_answer):
    memory = shared_memory(question) if memory_enabled else []
    result = grader(question, student_answer, memory)
    return {**result, "memory_enabled": memory_enabled,
            "retrieved_ids": [m["id"] for m in memory]}
