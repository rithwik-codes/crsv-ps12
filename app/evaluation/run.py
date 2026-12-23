"""Same model, same held-out answers, memory OFF then ON.
Usage: python -m app.evaluation.run [--repeats 3]
"""
import argparse
import json
import sys
from pathlib import Path

from dotenv import load_dotenv

from app.agent_b.grader import MODEL, grade_answer
from app.integration import service

HERE = Path(__file__).resolve().parent


def evaluate(items, repeats=1, grader=grade_answer):
    rows = []
    for run in range(1, repeats + 1):
        for item in items:
            row = {"run": run, "id": item["id"]}
            for arm, on in (("off", False), ("on", True)):
                try:
                    r = service.grade(item["question"], item["answer"], on, grader)
                    row[arm] = {"math_ok": r["is_correct"] == item["correct"],
                                "rubric_ok": r["score"] == item["score"],
                                "score": r["score"], "used": r["used_lesson_ids"],
                                "retrieved": r["retrieved_ids"]}
                except Exception as exc:  # recorded, never counted as a right answer
                    row[arm] = {"error": type(exc).__name__}
            rows.append(row)
    return rows


def summarise(rows):
    paired = [r for r in rows if "error" not in r["off"] and "error" not in r["on"]]
    out = {"pairs": len(paired), "failed_pairs": len(rows) - len(paired)}
    for metric in ("math_ok", "rubric_ok"):
        out[metric] = {
            "off": sum(r["off"][metric] for r in paired),
            "on": sum(r["on"][metric] for r in paired),
            "improved": [f"{r['id']}#{r['run']}" for r in paired if r["on"][metric] > r["off"][metric]],
            "worse": [f"{r['id']}#{r['run']}" for r in paired if r["on"][metric] < r["off"][metric]],
            "tied": sum(r["on"][metric] == r["off"][metric] for r in paired),
        }
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repeats", type=int, default=1)
    args = parser.parse_args()
    load_dotenv(HERE.parents[1] / ".env")
    if not any("teacher_rule" in m for m in service.shared_memory("-2*(x-3)")):
        sys.exit("No teacher rule stored. POST /policy first (see README).")
    if not any("rule_from" in m for m in service.shared_memory("-2*(x-3)")):
        sys.exit("No approved lesson. POST /learn first (see README).")
    items = json.loads((HERE / "holdout.json").read_text())
    rows = evaluate(items, args.repeats)
    report = {"model": MODEL, "summary": summarise(rows), "rows": rows}
    (HERE / "results.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report["summary"], indent=2))


if __name__ == "__main__":
    main()
