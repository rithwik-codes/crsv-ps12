"""Local input and proposal types are separate from Guru's wire contract."""

import json
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .algebra import MAX_LENGTH, parse_answer, parse_problem

QuestionId = Annotated[str, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")]
Expression = Annotated[str, Field(min_length=1, max_length=MAX_LENGTH)]
Grade = Literal["correct", "incorrect"]

RULE_FROM = "a*(b*x+c)"
RULE_TO = "a*b*x + a*c"
# Only this verified transformation has an English rendering in this MVP.
DISTRIBUTE = "Multiply the outside number, including its sign, by every term inside the brackets."


class Strict(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        frozen=True,
        revalidate_instances="always",
        hide_input_in_errors=True,
    )


class Feedback(Strict):
    question_id: QuestionId
    problem: Expression
    student_answer: Expression
    original_grade: Grade
    teacher_correction: Grade
    corrected_answer: Expression
    original_grader_answer: Expression | None = None


class Proposal(Strict):
    """Only these three fields can come from the model."""

    rule_from: Expression
    rule_to: Expression
    error_in: Literal["x_coefficient", "constant", "both"]


class Example(Strict):
    problem: Expression
    wrong: Expression
    correct: Expression


class Source(Strict):
    agent: Literal["A"]
    question_id: QuestionId


class Lesson(Strict):
    topic_tags: list[str]
    rule_text: Literal[DISTRIBUTE]
    rule_from: Literal[RULE_FROM]
    rule_to: Literal[RULE_TO]
    example: Example
    source: Source

    @model_validator(mode="after")
    def check_example(self) -> Self:
        # Check again at the publishing boundary, even for a deserialized lesson.
        ex = self.example
        problem = parse_problem(ex.problem)
        correct = problem.expand()
        wrong = parse_answer(ex.wrong)
        if self.topic_tags != problem.tags() or wrong == correct:
            raise ValueError("inconsistent tags or no mathematical error")
        if (ex.problem, ex.wrong, ex.correct) != (
            problem.render(),
            wrong.render(),
            correct.render(),
        ):
            raise ValueError("expected canonical expressions and a correct expansion")
        return self


class Receipt(Strict):
    id: int = Field(gt=0, le=2_147_483_647)
    status: Literal["pending"]


class Abstention(Strict):
    status: Literal["abstained"] = "abstained"
    reason: Literal[
        "invalid_feedback",
        "unsupported_problem",
        "unsupported_answer",
        "sound_original_grade",
        "unsupported_correction",
        "missing_wrong_example",
        "invalid_proposal",
    ]


def read_json(raw: str | bytes) -> object:
    """Reject ambiguous duplicate keys, including in nested input objects."""

    def unique(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError("duplicate JSON key")
            obj[key] = value
        return obj

    if not isinstance(raw, (str, bytes)) or len(raw) > 8192:
        raise ValueError("expected small JSON document")
    try:
        return json.loads(raw, object_pairs_hook=unique)
    except RecursionError:
        raise ValueError("excessive JSON nesting") from None
