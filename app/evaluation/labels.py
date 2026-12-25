"""Independently audit the team labels. Never import this in either grader."""

from app.agent_a.algebra import parse_answer, parse_problem


def audit_labels(items):
    seen = set()
    questions = set()
    for item in items:
        case = item["id"]
        q = parse_problem(item["question"])
        questions.add(q)
        key = (q, item["answer"])
        if key in seen:
            raise ValueError("Duplicate holdout case")
        seen.add(key)
        parts = item["answer"].split("=")
        correct = parse_answer(parts[-1].strip()) == q.expand()
        # The holdout has a fixed evidence notation. Inspect both signed products,
        # independently of the mock grade parser. Fail closed on an unknown format.
        coefficient = {1: "x", -1: "-x"}.get(q.b, f"{q.b}*x")
        products = [f"({q.a})*({coefficient})", f"({q.a})*({q.c})"]
        step = len(parts) == 2
        if len(parts) > 2 or (
            step and sorted(parts[0].replace(" ", "").split("+")) != sorted(products)
        ):
            raise ValueError(f"Review product evidence in {case}")
        if item["correct"] is not correct or item["score"] != int(correct) + int(step):
            raise ValueError(f"Label disagreement in {case}")
    if not seen or len({r["id"] for r in items}) != len(seen):
        raise ValueError("Missing or repeated holdout IDs")
    return {"unique_cases": len(seen), "unique_expressions": len(questions)}
