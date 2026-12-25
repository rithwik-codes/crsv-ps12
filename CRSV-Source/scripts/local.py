"""Start only fresh, password-protected loopback clusters owned by this process."""

import argparse
import json
import os
import secrets
import socket
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

import pgserver
import psycopg

ROOT = Path(__file__).resolve().parents[1]


@contextmanager
def cluster():
    """Ignore inherited database settings and never start or drop a user database."""
    if os.name == "posix" and os.geteuid() == 0:
        raise SystemExit("Run PostgreSQL as a regular user.")
    for name in list(os.environ):
        if name.upper().startswith("PG") or name in {"DATABASE_URL", "TEST_DATABASE_URL"}:
            del os.environ[name]
    os.environ["CRSV_TEACHER_TOKEN"] = secrets.token_hex(12)
    with TemporaryDirectory(prefix="crsv-") as tmp:
        root = Path(tmp)
        data = root / "data"
        password = secrets.token_hex(32)
        initial = root / "initial"
        initial.write_text(password, encoding="ascii")
        pgserver.initdb(
            [
                "-U",
                "postgres",
                "-A",
                "scram-sha-256",
                "--pwfile",
                str(initial),
                "-E",
                "UTF8",
                "--no-locale",
                "--no-sync",
            ],
            pgdata=data,
        )
        initial.unlink()
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        options = f"-h 127.0.0.1 -p {port}" + (" -k ''" if os.name == "posix" else "")
        pgserver.pg_ctl(["-w", "-l", str(root / "db.log"), "-o", options, "start"], pgdata=data)
        try:
            os.environ["PGPASSWORD"] = password
            prefix = f"host=127.0.0.1 port={port} user=postgres dbname="
            with psycopg.connect(prefix + "postgres", autocommit=True) as conn:
                print(
                    "PostgreSQL",
                    conn.execute("SHOW server_version").fetchone()[0],
                    "on a new loopback cluster",
                    flush=True,
                )
                conn.execute("CREATE DATABASE crsv_demo")
                conn.execute("CREATE DATABASE crsv_test")
            os.environ.update(
                DATABASE_URL=prefix + "crsv_demo",
                TEST_DATABASE_URL=prefix + "crsv_test",
                CRSV_TEST_NONCE=secrets.token_hex(24),
            )
            with psycopg.connect(os.environ["TEST_DATABASE_URL"]) as db:
                db.execute("CREATE TABLE public.crsv_test_guard (value text)")
                db.execute(
                    "INSERT INTO public.crsv_test_guard VALUES (%s)",
                    (os.environ["CRSV_TEST_NONCE"],),
                )
            with psycopg.connect(os.environ["DATABASE_URL"]) as db:
                for file in ("app/verification/schema.sql", "app/integration/policy.sql"):
                    db.execute((ROOT / file).read_text(encoding="utf-8"))
                    print("Applied", file, flush=True)
            yield
        finally:
            pgserver.pg_ctl(["-w", "-m", "fast", "stop"], pgdata=data)
            for name in (
                "DATABASE_URL",
                "TEST_DATABASE_URL",
                "PGPASSWORD",
                "CRSV_TEST_NONCE",
                "CRSV_TEACHER_TOKEN",
            ):
                os.environ.pop(name, None)
            print("Disposable PostgreSQL stopped.", flush=True)


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def smoke(policy):
    """Run real routes against a fresh cluster. Only the provider mode can change."""
    from app.integration import service
    from app.integration.offline import POLICY
    from app.local_client import local_client
    from app.main import app

    require(policy == POLICY, "Supply the exact teacher policy from the README.")
    sample = json.loads((ROOT / "app/agent_a/examples/feedback.json").read_text())
    bad = json.loads((ROOT / "shared/lesson_example.json").read_text())
    bad.update(rule_to="a*b*x - a*c", source={"agent": "review", "question_id": "conflict"})
    q = {"question": "-3*(2*x-5)", "student_answer": "(-3)*(2*x) + (-3)*(-5) = -6*x-15"}
    with local_client(app) as api:

        def post(path, body=None):
            response = api.post(path, json=body)
            require(
                response.status_code in (200, 201),
                f"{path} HTTP {response.status_code}. Check mode, key, quota and input.",
            )
            return response.json()

        policy_id = post("/policy", {"rule_text": policy})["id"]
        lesson = post("/learn", sample)
        require(lesson["status"] == "approved", "No approved lesson. Check the model proposal.")
        require(lesson["receipt"] == {"id": lesson["id"], "status": "pending"}, "Invalid receipt.")
        ids = [f"L{lesson['id']}", f"P{policy_id}"]
        print(service.mode(), "teacher", ids[1], "lesson", ids[0], "pending -> approved")
        wrong = post("/lessons", bad)
        require(wrong["status"] == "pending", "Invalid initial state.")
        before = post("/join", {"question": q["question"]})
        require(before["retrieved_ids"] == ids, "Pending row leaked.")
        rejection = post(f"/lessons/{wrong['id']}/verify")
        require(rejection["status"] == "rejected", "Expected rejection.")
        print("Pending hidden. Rejected", f"L{wrong['id']}", rejection["reject_reason"])
        output = {}
        for arm in ("off", "on"):
            result = post("/grade", {**q, "memory_enabled": arm == "on"})
            require(result["retrieved_ids"] == ([] if arm == "off" else ids), "Retrieval mismatch.")
            output[arm] = result
            print(
                "Agent B",
                arm,
                json.dumps(
                    {
                        k: result[k]
                        for k in (
                            "retrieved_ids",
                            "used_lesson_ids",
                            "score",
                            "is_correct",
                            "latency_ms",
                        )
                    }
                ),
            )
        newcomer = post("/join", {"question": "-9*(3*x-4)"})
        require(
            newcomer["prior_lookups"] == newcomer["feedback_received"] == 0
            and newcomer["retrieved_ids"] == ids,
            "Cold lookup failed.",
        )
        print(
            "Agent C first lookup",
            newcomer["retrieved_ids"],
            newcomer["latency_ms"],
            "ms, zero feedback",
        )
        require(post("/join", {"question": "4+5"})["retrieved_ids"] == [], "Unrelated memory.")
        print("Unrelated lookup empty. Smoke expectations: incorrect, 1/2 under teacher policy.")
        newcomer.pop("session_id")
        trace = {
            "mode": service.mode(),
            "question": q,
            "receipt": lesson["receipt"],
            "approved": ids[0],
            "policy": ids[1],
            "rejected": rejection,
            "grades": output,
            "new_agent": newcomer,
        }
        folder = ROOT / "results"
        folder.mkdir(exist_ok=True)
        (folder / f"smoke-{service.mode()}.json").write_text(
            json.dumps(trace, indent=2), encoding="utf-8"
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["test", "serve", "smoke", "trial"])
    parser.add_argument("--live", action="store_true", help="Enable actual billable Gemini calls")
    parser.add_argument(
        "--teacher-policy", default="", help="Explicit operator policy for smoke or trial"
    )
    parser.add_argument("--repeats", type=int, default=1, choices=range(1, 11))
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    os.chdir(ROOT)
    if args.live:
        require(args.action != "test", "Test mode is always offline.")
        require(
            os.environ.get("GEMINI_API_KEY", "").strip(),
            "No process key. Enter it privately as shown in README.",
        )
    else:
        os.environ.pop("GEMINI_API_KEY", None)
    os.environ.pop("GOOGLE_API_KEY", None)
    os.environ["CRSV_MODE"] = "live" if args.live else "offline"
    if not args.live:
        print("OFFLINE · mock extraction and symbolic grading. No Gemini inference.", flush=True)
    with cluster():
        if args.action == "test":
            os.environ["AGENT_A_TEST_POSTGRES"] = "1"
            subprocess.run([sys.executable, "-m", "app.agent_b.retrieval", "--test"], check=True)
            raise SystemExit(subprocess.call([sys.executable, "-m", "pytest", "-q", "-ra"]))
        if args.action == "serve":
            import uvicorn

            print("Operator code (keep private):", os.environ["CRSV_TEACHER_TOKEN"], flush=True)
            print(
                f"Open http://127.0.0.1:{args.port} · Ctrl+C ends this disposable session.",
                flush=True,
            )
            uvicorn.run(
                "app.main:app",
                host="127.0.0.1",
                port=args.port,
                proxy_headers=False,
                access_log=False,
            )
        else:
            smoke(args.teacher_policy)
            if args.action == "trial":
                from app.evaluation.run import run_trial

                report = run_trial(args.repeats)
                print(
                    report["mode"],
                    report["unique_cases"],
                    "cases across",
                    report["unique_expressions"],
                    "expressions x",
                    args.repeats,
                    "repeat(s)",
                )
                print(json.dumps(report["summary"], indent=2))
                require(
                    report["summary"]["failed_pairs"] == 0, "Incomplete pairs. Inspect results."
                )


if __name__ == "__main__":
    main()
