"""In-process HTTP harness used for regression tests and disposable trials."""

import os

from fastapi.testclient import TestClient


def local_client(app):
    return TestClient(
        app,
        base_url="http://127.0.0.1:8000",
        client=("127.0.0.1", 50000),
        headers={"X-Teacher-Token": os.environ["CRSV_TEACHER_TOKEN"]},
    )
