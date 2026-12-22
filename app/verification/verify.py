import re
from sympy import simplify
from sympy.parsing.sympy_parser import (
    parse_expr, standard_transformations,
    implicit_multiplication_application, convert_xor,
)

TRANSFORMS = standard_transformations + (implicit_multiplication_application, convert_xor)


def parse(text):
    """Parse an algebra expression. Raise ValueError on anything unexpected."""
    if not isinstance(text, str) or not 0 < len(text) <= 100:
        raise ValueError("expression must be 1-100 characters")
    text = text.replace("\u2212", "-")  # unicode minus sign
    # parse_expr uses eval, so filter the input first
    if not re.fullmatch(r"[0-9a-z+\-*/^() ]+", text):
        raise ValueError(f"disallowed character in {text!r}")
    if re.search(r"[a-z]{2}", text):
        raise ValueError("only single-letter variables are allowed")
    # block huge powers such as 9^9^9
    powers = re.findall(r"(?:\^|\*\*)\s*(\S*)", text)
    if len(powers) > 2 or any(not re.fullmatch(r"[2-4]\)*", p) for p in powers):
        raise ValueError("only powers 2 to 4 are allowed")
    try:
        return parse_expr(text, transformations=TRANSFORMS)
    except Exception as exc:
        raise ValueError(f"cannot parse {text!r}") from exc


def equal(x, y):
    return simplify(parse(x) - parse(y)) == 0


def verify(lesson, approved=()):
    """Return (status, reason). `approved` is a list of approved lesson dicts."""
    try:
        ex = lesson["example"]
        if not lesson["topic_tags"] or not lesson["rule_text"].strip():
            return "rejected", "missing tags or rule text"

        for old in approved:
            if equal(lesson["rule_from"], old["rule_from"]):
                if equal(lesson["rule_to"], old["rule_to"]):
                    return "rejected", f"duplicate of lesson {old.get('id')}"
                return "rejected", f"conflicts with lesson {old.get('id')}"

        if not equal(lesson["rule_from"], lesson["rule_to"]):
            return "rejected", "rule is mathematically false"
        if not equal(ex["problem"], ex["correct"]):
            return "rejected", "correct answer in example is wrong"
        if equal(ex["problem"], ex["wrong"]):
            return "rejected", "wrong answer in example is actually right"
    except (KeyError, TypeError, AttributeError, ValueError) as exc:
        return "rejected", f"invalid lesson: {exc}"
    return "approved", None
