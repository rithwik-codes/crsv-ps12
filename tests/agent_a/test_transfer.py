"""Opt-in test against the team's API, verifier and a fresh PostgreSQL."""

import json
import os
import secrets
import socket
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from app.agent_a import publish


@pytest.fixture
def local_postgres(monkeypatch):
    """Only a disposable loopback cluster. Never take a connection string from the user."""
    if os.name == "posix" and os.geteuid() == 0:
        pytest.skip("use a non-root account for the isolated PostgreSQL test")

    import pgserver

    for name in list(os.environ):
        if name.startswith("PG"):
            monkeypatch.delenv(name)
    with TemporaryDirectory() as directory:
        root = Path(directory)
        data = root / "data"
        password_file = root / "initial"
        password = secrets.token_hex(32)
        password_file.write_text(password, encoding="ascii")
        pgserver.initdb(
            [
                "-U",
                "postgres",
                "-A",
                "scram-sha-256",
                "--pwfile",
                str(password_file),
                "-E",
                "UTF8",
                "--no-locale",
                "--no-sync",
            ],
            pgdata=data,
        )
        password_file.unlink()
        monkeypatch.setenv("PGPASSWORD", password)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        options = f"-h 127.0.0.1 -p {port}" + (" -k ''" if os.name == "posix" else "")
        pgserver.pg_ctl(["-w", "-l", str(root / "test.log"), "-o", options, "start"], pgdata=data)
        try:
            dsn = f"host=127.0.0.1 port={port} user=postgres dbname=postgres"
            schema = Path(__file__).resolve().parents[2] / "app/verification/schema.sql"
            pgserver.psql(["-X", "-v", "ON_ERROR_STOP=1", "-d", dsn, "-f", str(schema)])
            monkeypatch.setenv("DATABASE_URL", dsn)
            yield
        finally:
            pgserver.pg_ctl(["-w", "-m", "fast", "stop"], pgdata=data)


@pytest.mark.skipif(
    os.getenv("AGENT_A_TEST_POSTGRES") != "1", reason="opt in to disposable PostgreSQL"
)
def test_pending_then_verified_transfer(lesson, expected, local_postgres):
    from app.local_client import local_client
    from app.main import app

    with local_client(app) as api:
        receipt = publish(lesson, base_url="http://127.0.0.1:8000", client=api)
        assert receipt.status == "pending"
        query = {"tags": expected["topic_tags"]}
        assert api.get("/lessons", params=query).json() == []
        # The harness plays Guru's role. Agent A never calls this endpoint.
        checked = api.post(f"/lessons/{receipt.id}/verify")
        assert checked.status_code == 200
        assert checked.json() == {"id": receipt.id, "status": "approved", "reject_reason": None}
        (row,) = api.get("/lessons", params=query).json()
        assert row["id"] == receipt.id
        assert {k: row[k] for k in expected} == expected
        print(
            json.dumps(
                {
                    "receipt": receipt.model_dump(),
                    "verified": checked.json(),
                    "retrieved_ids": [row["id"]],
                }
            )
        )
