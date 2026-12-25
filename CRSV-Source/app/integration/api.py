from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.agent_a import Feedback, ProviderError
from app.agent_b.grader import MODEL

from . import offline, service

router = APIRouter(tags=["integration"])


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)


class Lookup(Strict):
    question: str = Field(min_length=1, max_length=100)


class Revisit(Lookup):
    session_id: str = Field(min_length=1, max_length=64)


class Question(Lookup):
    student_answer: str = Field(min_length=1, max_length=500)
    memory_enabled: bool = True


class Policy(Strict):
    rule_text: str = Field(min_length=1, max_length=500)


@router.post("/learn")
def learn_route(feedback: Feedback, pause: bool = False):
    try:
        return service.learn_and_verify(feedback, pause=pause)
    except ProviderError:
        raise HTTPException(502, "Extraction failed. Check Gemini access and quota.") from None


@router.post("/grade")
def grade_route(body: Question):
    try:
        return service.grade(body.question, body.student_answer, body.memory_enabled)
    except Exception:  # noqa: BLE001 - provider errors must stay private
        if service.mode() == "offline":
            raise HTTPException(
                422, "Use a distribution problem, expanded answer and the demo rubric."
            ) from None
        raise HTTPException(
            502, "Grading failed. Check model access, response and quota."
        ) from None


@router.post("/policy", status_code=201)
def policy_route(body: Policy):
    return service.set_policy(body.rule_text)


@router.post("/join")
def join(body: Lookup):
    return service.newcomer(body.question)


@router.post("/recall")
def recall(body: Revisit):
    try:
        return service.newcomer(body.question, body.session_id)
    except KeyError:
        raise HTTPException(404, "Session expired. Start Agent C again.") from None


@router.get("/memory")
def memory():
    return {
        **service.audit(),
        "model": MODEL if service.mode() == "live" else "Symbolic check",
        "suggested_policy": offline.POLICY,
    }


@router.get("/evaluation")
def evaluation():
    from app.evaluation.run import last_report

    return last_report(service.mode())


@router.post("/access")
def access():
    """The loopback and operator middleware validates the header first."""
    return {"authorized": True}


@router.post("/evaluation/offline")
def run_offline():
    """Run the same fixed trial as the CLI. Never start billable calls from this control."""
    from app.evaluation.run import run_trial

    if service.mode() != "offline":
        raise HTTPException(409, "Live trials require the explicit local CLI.")
    try:
        report = run_trial(3)
    except ValueError:
        raise HTTPException(
            409, "Save the two-point policy and verify the original demo lesson first."
        ) from None
    return {"finished_utc": report["finished_utc"], "summary": report["summary"]}
