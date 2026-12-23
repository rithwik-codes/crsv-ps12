"""Establish a real grading mistake before asking a model for a lesson."""

from pydantic import ValidationError

from .algebra import Linear, Unsupported, parse_answer, parse_problem
from .models import (
    DISTRIBUTE,
    RULE_FROM,
    RULE_TO,
    Abstention,
    Example,
    Feedback,
    Lesson,
    Proposal,
    Source,
    read_json,
)
from .provider import GeminiProvider, Provider, ProviderError


def _error_in(wrong: Linear, correct: Linear) -> str:
    if wrong.coefficient == correct.coefficient:
        return "constant"
    if wrong.constant == correct.constant:
        return "x_coefficient"
    return "both"


def _verified_rule(proposal: Proposal, wrong: Linear, correct: Linear) -> bool:
    if proposal.error_in != _error_in(wrong, correct):
        return False
    if "".join(proposal.rule_from.split()) != RULE_FROM:
        return False

    # Signed symbols carry their own signs. Compare the exact two products,
    # allowing reordering but preserving repeated factors. Never evaluate model text.
    terms = "".join(proposal.rule_to.split()).split("+")
    products = sorted(sorted(term.split("*")) for term in terms)
    return products == [["a", "b", "x"], ["a", "c"]]


def learn(feedback: Feedback | dict, *, provider: Provider | None = None) -> Lesson | Abstention:
    """Return a candidate or an explicit abstention. Never publish as a side effect."""
    try:
        data = Feedback.model_validate(feedback)
    except ValidationError:
        return Abstention(reason="invalid_feedback")
    try:
        problem = parse_problem(data.problem)
    except Unsupported:
        return Abstention(reason="unsupported_problem")
    try:
        student = parse_answer(data.student_answer)
        correction = parse_answer(data.corrected_answer)
        grader = parse_answer(data.original_grader_answer) if data.original_grader_answer else None
    except Unsupported:
        return Abstention(reason="unsupported_answer")

    truth = problem.expand()
    actual = "correct" if student == truth else "incorrect"
    if data.original_grade == actual:
        return Abstention(reason="sound_original_grade")
    if data.teacher_correction != actual or correction != truth:
        return Abstention(reason="unsupported_correction")

    # A false rejection needs the grader's own erroneous solution. Never invent one.
    wrong = student if actual == "incorrect" else grader
    if wrong is None or wrong == truth:
        return Abstention(reason="missing_wrong_example")
    example = Example(problem=problem.render(), wrong=wrong.render(), correct=truth.render())

    extract = provider if provider is not None else GeminiProvider()
    try:
        raw = extract(example)
    except ProviderError:
        raise
    except Exception:  # noqa: BLE001 - sanitize arbitrary provider errors at the boundary
        raise ProviderError("Extraction failed. Check model access and connectivity.") from None
    try:
        proposal = Proposal.model_validate(read_json(raw))
    except ValueError:
        return Abstention(reason="invalid_proposal")
    if not _verified_rule(proposal, wrong, truth):
        return Abstention(reason="invalid_proposal")

    # Render this verified operation in one canonical form for duplicate detection.
    return Lesson(
        topic_tags=problem.tags(),
        rule_text=DISTRIBUTE,
        rule_from=RULE_FROM,
        rule_to=RULE_TO,
        example=example,
        source=Source(agent="A", question_id=data.question_id),
    )
