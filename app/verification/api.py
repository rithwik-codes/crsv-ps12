import os

import psycopg
from fastapi import APIRouter, HTTPException, Query
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field

from .verify import verify

router = APIRouter(prefix="/lessons", tags=["lessons"])


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")  # clients cannot send "status"


class Example(Strict):
    problem: str
    wrong: str
    correct: str


class Source(Strict):
    agent: str
    question_id: str


class Lesson(Strict):
    topic_tags: list[str] = Field(min_length=1)
    rule_text: str = Field(min_length=1, max_length=500)
    rule_from: str
    rule_to: str
    example: Example
    source: Source


class Feedback(Strict):
    helped: bool


def connect():
    # commits on success, rolls back on error
    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row,
                           client_encoding="utf8")


@router.post("", status_code=201)
def publish(lesson: Lesson):
    data = lesson.model_dump()
    data["example"] = Jsonb(data["example"])
    data["source"] = Jsonb(data["source"])
    with connect() as db:
        return db.execute(
            """INSERT INTO lessons
                 (topic_tags, rule_text, rule_from, rule_to, example, source)
               VALUES (%(topic_tags)s, %(rule_text)s, %(rule_from)s,
                       %(rule_to)s, %(example)s, %(source)s)
               RETURNING id, status""",
            data,
        ).fetchone()


@router.post("/{lesson_id}/verify")
def verify_lesson(lesson_id: int):
    with connect() as db:
        # one verification at a time, so two duplicates cannot both pass
        db.execute("SELECT pg_advisory_xact_lock(12)")
        lesson = db.execute("SELECT * FROM lessons WHERE id = %s", (lesson_id,)).fetchone()
        if lesson is None:
            raise HTTPException(404, "lesson not found")
        if lesson["status"] != "pending":
            raise HTTPException(409, f"lesson is already {lesson['status']}")
        approved = db.execute("SELECT * FROM approved_lessons ORDER BY id").fetchall()
        status, reason = verify(lesson, approved)
        db.execute(
            "UPDATE lessons SET status = %s, reject_reason = %s WHERE id = %s",
            (status, reason, lesson_id),
        )
    return {"id": lesson_id, "status": status, "reject_reason": reason}


@router.get("")
def retrieve(tags: list[str] = Query(), limit: int = Query(3, ge=1, le=20)):
    """Approved lessons only, ranked by matching tags, then confidence."""
    with connect() as db:
        return db.execute(
            """SELECT id, topic_tags, rule_text, rule_from, rule_to, example, source,
                      confidence::float AS confidence,
                      (SELECT count(*) FROM unnest(topic_tags) t
                        WHERE t = ANY(%(tags)s)) AS relevance
               FROM approved_lessons
               WHERE topic_tags && %(tags)s::text[]
               ORDER BY relevance DESC, confidence DESC, id
               LIMIT %(limit)s""",
            {"tags": tags, "limit": limit},
        ).fetchall()


def update_approved(sql, params):
    with connect() as db:
        row = db.execute(sql, params).fetchone()
    if row is None:
        raise HTTPException(404, "no approved lesson with that id")
    return row


@router.post("/{lesson_id}/feedback")
def feedback(lesson_id: int, body: Feedback):
    return update_approved(
        """UPDATE lessons SET times_used = times_used + 1,
                              times_helped = times_helped + %s
           WHERE id = %s AND status = 'approved'
           RETURNING id, times_used, times_helped""",
        (int(body.helped), lesson_id),
    )


@router.post("/{lesson_id}/retire")
def retire(lesson_id: int):
    return update_approved(
        """UPDATE lessons SET status = 'retired'
           WHERE id = %s AND status = 'approved'
           RETURNING id, status""",
        (lesson_id,),
    )
