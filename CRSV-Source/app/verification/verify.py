"""Check the distribution contract using SymPy objects, never eval on input strings."""

import re

from sympy import expand, symbols

from app.agent_a.algebra import parse_answer, parse_problem
from app.agent_a.models import DISTRIBUTE, RULE_FROM, RULE_TO

A, B, C, X = symbols("a b c x")
IDENTITY = A * (B * X + C)


def parse(text):
    """Build only bounded linear expressions and the supported symbolic rule forms."""
    if not isinstance(text, str) or not 0 < len(text) <= 100:
        raise ValueError("bad expression length")
    compact = "".join(text.replace("−", "-").split())
    if compact == RULE_FROM:
        return IDENTITY
    # Also parse common wrong proposals so conflicts can be explained to the teacher.
    match = re.fullmatch(r"a\*b\*x([+-])(a\*)?c", compact)
    if match:
        constant = A * C if match[2] else C
        return A * B * X + (constant if match[1] == "+" else -constant)
    if "(" in text:
        p = parse_problem(text)
        return p.a * (p.b * X + p.c)
    answer = parse_answer(text)
    return answer.coefficient * X + answer.constant


def equal(x, y):
    return expand(parse(x) - parse(y)) == 0


def verify(lesson, approved=()):
    """A true equation alone doesn't validate its English, scope, or example."""
    try:
        ex = lesson["example"]
        p = parse_problem(ex["problem"])
        if lesson["topic_tags"] != p.tags() or lesson["rule_text"] != DISTRIBUTE:
            return "rejected", "untrusted rule text or inconsistent topic tags"
        if "".join(lesson["rule_from"].split()) != RULE_FROM:
            return "rejected", "unsupported identity"
        for old in approved:
            if equal(lesson["rule_from"], old["rule_from"]):
                if equal(lesson["rule_to"], old["rule_to"]):
                    return "rejected", f"duplicate of lesson {old.get('id')}"
                return "rejected", f"conflicts with lesson {old.get('id')}"
        if not equal(lesson["rule_from"], lesson["rule_to"]):
            return "rejected", "rule is mathematically false"
        if "".join(lesson["rule_to"].split()) != RULE_TO.replace(" ", ""):
            return "rejected", "expected the two symbolic distribution products"
        parse_answer(ex["correct"])
        parse_answer(ex["wrong"])
        if not equal(ex["problem"], ex["correct"]):
            return "rejected", "correct answer in example is wrong"
        if equal(ex["problem"], ex["wrong"]):
            return "rejected", "wrong answer in example is actually right"
    except (KeyError, TypeError, AttributeError, ValueError):
        return "rejected", "unsupported or incomplete distribution evidence"
    return "approved", None
