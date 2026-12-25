"""Deterministic system checks. No Gemini, no holdout reads and no claim of AI lift."""

import json
import re

from sympy import expand

from app.agent_a.algebra import parse_answer, parse_problem
from app.agent_a.models import RULE_FROM, RULE_TO
from app.verification.verify import A, B, C, parse

POLICY = (
    "Give 1 point for the correct final result and 1 point, independently, "
    "for showing both distribution products."
)


def proposal(example):
    """An explicit mock of the three Gemini fields for this single supported family."""
    bad, good = parse_answer(example.wrong), parse_answer(example.correct)
    error = (
        "constant"
        if bad.coefficient == good.coefficient
        else "x_coefficient"
        if bad.constant == good.constant
        else "both"
    )
    return json.dumps({"rule_from": RULE_FROM, "rule_to": RULE_TO, "error_in": error})


def shows_products(work, p):
    # Narrow evidence format: (a)*(b*x) + (a)*(c), either order, optional implicit '*'.
    term = r"\(([+-]?\d+)\)\*?\(([+-]?(?:\d+\*?)?x|[+-]?\d+)\)"
    match = re.fullmatch(term + r"\+" + term, "".join(work.replace("−", "-").split()))
    if not match:
        return False
    left, x, right, y = match.groups()
    if "x" in y:
        x, y = y, x
    return (
        int(left) == int(right) == p.a
        and "x" in x
        and "x" not in y
        and parse_answer(x).coefficient == p.b
        and int(y) == p.c
    )


def grade(question, student_answer, lessons):
    """The same two-point reference rule is available on both sides for plumbing checks."""
    p = parse_problem(question)
    expected = expand(parse(question))
    used = []
    for lesson in lessons:
        if "teacher_rule" in lesson:
            if lesson["teacher_rule"] != POLICY:
                raise ValueError("Unsupported offline policy")
        else:
            via_rule = parse(lesson["rule_to"]).subs({A: p.a, B: p.b, C: p.c})
            if expand(via_rule - expected) != 0:
                raise ValueError("Stored rule disagrees with independent expansion")
        used.append(lesson["id"])
    work, _, final = student_answer.rpartition("=")
    if "=" in work:
        raise ValueError("Unsupported work format")
    parse_answer(final.strip())
    correct = bool(expand(parse(final.strip()) - expected) == 0)
    step = shows_products(work, p)
    answer = p.expand().render()
    reason = (
        f"Result {int(correct)}/1. Both products {int(step)}/1. "
        f"{p.a} × {p.b}x = {p.a * p.b}x and {p.a} × {p.c} = {p.a * p.c}."
    )
    return {
        "is_correct": correct,
        "correct_answer": answer,
        "score": int(correct) + int(step),
        "explanation": reason,
        "used_lesson_ids": used,
    }
