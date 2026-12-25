"""Ensure test traffic never goes to a real provider or an inherited team database."""

import os
import secrets

import psycopg
import pytest
from psycopg.conninfo import conninfo_to_dict

for name in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "DATABASE_URL", "PGOPTIONS"):
    os.environ.pop(name, None)
os.environ["CRSV_MODE"] = "offline"
os.environ["CRSV_TEACHER_TOKEN"] = secrets.token_hex(24)

# Existing fixtures drop schemas. Only permit this in a fresh launcher-owned test DB.
url = os.getenv("TEST_DATABASE_URL")
if url:
    db = conninfo_to_dict(url)
    nonce = os.getenv("CRSV_TEST_NONCE")
    if (
        not nonce
        or db.get("host") != "127.0.0.1"
        or db.get("dbname") != "crsv_test"
        or set(db) != {"host", "port", "user", "dbname"}
    ):
        raise pytest.UsageError("Use python -m scripts.local test for a disposable database.")
    with psycopg.connect(url) as conn:
        if conn.execute("SELECT value FROM public.crsv_test_guard").fetchone() != (nonce,):
            raise pytest.UsageError("The database was not created for this run.")
