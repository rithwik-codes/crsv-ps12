"""Counterbalanced OFF/ON trials using one model, one prompt and a fixed memory snapshot."""

import argparse
import hashlib
import json
import os
import statistics
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter

from app.agent_a.algebra import parse_problem
from app.agent_b.grader import INSTRUCTIONS, MODEL, SETTINGS
from app.integration import service
from app.integration.offline import POLICY

from .labels import audit_labels

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RESULTS = ROOT / "results"


def evaluate(items, repeats=1, grader=None, *, pinned=None):
    rows = []
    for run in range(1, repeats + 1):
        for n, item in enumerate(items):
            order = ("off", "on") if (n + run) % 2 else ("on", "off")
            row = {
                "run": run,
                "id": item["id"],
                "order": list(order),
                "question": item["question"],
                "answer": item["answer"],
                "expected_correct": item["correct"],
                "expected_score": item["score"],
            }
            for arm in order:
                on = arm == "on"
                obs = {}
                start = perf_counter()
                try:
                    expected = pinned[item["question"]] if pinned is not None and on else None
                    r = service.grade(
                        item["question"],
                        item["answer"],
                        on,
                        grader,
                        expected_memory=expected,
                        trace=obs,
                    )
                    obs.update(
                        math_ok=r["is_correct"] == item["correct"],
                        rubric_ok=r["score"] == item["score"],
                        is_correct=r["is_correct"],
                        score=r["score"],
                        used=r["used_lesson_ids"],
                    )
                except Exception as exc:  # noqa: BLE001 - retain each failed arm without a raw error
                    obs["error"] = type(exc).__name__  # never log raw provider messages
                obs["latency_ms"] = round((perf_counter() - start) * 1000, 2)
                row[arm] = obs
            rows.append(row)
    return rows


def summarise(rows):
    def case(r):
        return f"{r['id']}#{r['run']}"

    paired = [r for r in rows if "error" not in r["off"] and "error" not in r["on"]]
    out = {
        "pairs": len(paired),
        "attempted": len(rows),
        "failed_pairs": len(rows) - len(paired),
        "failed_ids": [case(r) for r in rows if "error" in r["on"] or "error" in r["off"]],
    }
    for metric in ("math_ok", "rubric_ok"):
        off = sum(r["off"][metric] for r in paired)
        on = sum(r["on"][metric] for r in paired)
        out[metric] = {
            "off": off,
            "on": on,
            "delta_pp": round(100 * (on - off) / len(paired), 2) if paired else None,
            "improved": [case(r) for r in paired if r["on"][metric] > r["off"][metric]],
            "worse": [case(r) for r in paired if r["on"][metric] < r["off"][metric]],
            "tied": sum(r["on"][metric] == r["off"][metric] for r in paired),
            "both_wrong": [case(r) for r in paired if not r["on"][metric] and not r["off"][metric]],
        }
    out["median_ms"] = {
        arm: round(statistics.median(r[arm]["latency_ms"] for r in paired), 2) if paired else None
        for arm in ("off", "on")
    }
    out["lesson_retrievals_on"] = sum(
        any(i.startswith("L") for i in r["on"]["retrieved"]) for r in paired
    )
    out["lesson_citations_on"] = sum(
        any(i.startswith("L") for i in r["on"]["used"]) for r in paired
    )
    return out


def pin_memory(items):
    # Never learn from the holdout. Only allow the predeclared classroom example
    # and the teacher's exact policy. Block cross-mode results or memory drift.
    audit = service.audit()
    active = [r for r in audit["lessons"] if r["status"] == "approved"]
    if len(active) != 1 or active[0]["origin"] != service.mode():
        raise ValueError("Need one approved /learn lesson from this mode")
    example = active[0]["example"]
    if parse_problem(example["problem"]) in {parse_problem(i["question"]) for i in items}:
        raise ValueError("Training question overlaps holdout")
    if example != json.loads((ROOT / "shared/lesson_example.json").read_text())["example"]:
        raise ValueError("Use the predeclared example in a fresh trial")
    pinned = {q: service.shared_memory(q) for q in dict.fromkeys(i["question"] for i in items)}
    for memory in pinned.values():
        if [m["teacher_rule"] for m in memory if "teacher_rule" in m] != [POLICY] or [
            m["id"] for m in memory if "rule_from" in m
        ] != [f"L{active[0]['id']}"]:
            raise ValueError("Inconsistent lesson or teacher policy")
    if any(m != next(iter(pinned.values())) for m in pinned.values()):
        raise ValueError("Memory changed while preparing trial")
    return pinned


def run_trial(repeats=1):
    if not 1 <= repeats <= 10:
        raise ValueError("Choose 1 to 10 repeats")
    mode = service.mode()
    if mode == "live" and not os.getenv("GEMINI_API_KEY", "").strip():
        raise ValueError("Supply a private key in the process environment")
    raw = (HERE / "holdout.json").read_bytes()
    items = json.loads(raw)
    audited = audit_labels(items)
    pinned = pin_memory(items)
    rows = evaluate(items, repeats, pinned=pinned)
    report = {
        "mode": mode,
        "model": MODEL if mode == "live" else "Offline symbolic reference",
        "finished_utc": datetime.now(UTC).isoformat(),
        "repeats": repeats,
        **audited,
        "holdout_sha256": hashlib.sha256(raw).hexdigest(),
        "settings": {
            **SETTINGS,
            "generation": "provider defaults",
            "instructions_sha256": hashlib.sha256(INSTRUCTIONS.encode()).hexdigest(),
        }
        if mode == "live"
        else {"rule": "same symbolic two-point check in both arms"},
        "summary": summarise(rows),
        "rows": rows,
    }
    RESULTS.mkdir(exist_ok=True)
    path = RESULTS / f"{mode}.json"
    tmp = path.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)
    return report


def last_report(mode):
    path = RESULTS / f"{mode}.json"
    archived = False
    if not path.is_file() and mode == "offline":
        path = ROOT / "docs/evidence/offline.json"
        archived = True
    if not path.is_file():
        return {"report": None}
    report = json.loads(path.read_text(encoding="utf-8"))
    if report["mode"] != mode:
        return {"report": None}
    return {"report": report, "archived": archived}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repeats", type=int, default=1)
    args = parser.parse_args()
    report = run_trial(args.repeats)
    print(json.dumps(report["summary"], indent=2))
    if report["summary"]["failed_pairs"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
