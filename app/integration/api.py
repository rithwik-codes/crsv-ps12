from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.agent_a import Feedback, ProviderError

from . import service

router = APIRouter(tags=["integration"])


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Question(Strict):
    question: str = Field(min_length=1, max_length=100)
    student_answer: str = Field(min_length=1, max_length=500)
    memory_enabled: bool = True


class Policy(Strict):
    rule_text: str = Field(min_length=1, max_length=500)


@router.post("/learn")
def learn_route(feedback: Feedback):
    try:
        return service.learn_and_verify(feedback)
    except ProviderError as exc:
        raise HTTPException(502, str(exc)) from None


@router.post("/grade")
def grade_route(body: Question):
    try:
        return service.grade(body.question, body.student_answer, body.memory_enabled)
    except Exception:  # do not leak provider errors to clients
        raise HTTPException(502, "grading failed; check the model key and quota") from None


# Demo only: there is no teacher login, so never expose this publicly.
@router.post("/policy", status_code=201)
def policy_route(body: Policy):
    return service.set_policy(body.rule_text)
