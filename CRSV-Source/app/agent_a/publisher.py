"""A single explicit POST. Verification and persistence belong to the server."""

import os
from contextlib import nullcontext

import httpx

from .models import Lesson, Receipt, read_json


class PublishError(RuntimeError):
    """After an ambiguous failure check the service before resubmitting."""


def publish(lesson: Lesson, *, base_url: str, client: httpx.Client | None = None) -> Receipt:
    """Submit a checked candidate to an operator-configured API origin."""
    try:
        candidate = Lesson.model_validate(lesson)
    except ValueError:
        raise PublishError("Invalid candidate. Nothing sent.") from None
    try:
        url = httpx.URL(base_url)
        if (
            url.scheme not in {"http", "https"}
            or not url.host
            or url.userinfo
            or url.query
            or url.fragment
            or url.path != "/"
        ):
            raise ValueError
    except (ValueError, TypeError, httpx.InvalidURL):
        raise PublishError(
            "Provide the HTTP(S) service origin without credentials or path."
        ) from None

    # Only attach a local operator code to the explicitly selected loopback API.
    headers = {}
    token = os.getenv("CRSV_TEACHER_TOKEN")
    if token and url.host in {"127.0.0.1", "localhost", "::1"}:
        headers["X-Teacher-Token"] = token
    try:
        session = (
            nullcontext(client)
            if client is not None
            else httpx.Client(timeout=10.0, trust_env=False)
        )
        with session as http:
            response = http.post(
                str(url.join("/lessons")),
                json=candidate.model_dump(mode="json"),
                headers=headers,
                follow_redirects=False,
            )
    except httpx.TimeoutException:
        raise PublishError(
            "Publish timed out. Check for an existing row before retrying."
        ) from None
    except (httpx.HTTPError, httpx.InvalidURL, OSError):
        raise PublishError("Publish failed. Check the service before retrying.") from None
    if response.status_code != 201:
        raise PublishError(f"Expected HTTP 201 from /lessons, received {response.status_code}.")
    try:
        return Receipt.model_validate(read_json(response.content))
    except ValueError:
        raise PublishError("Invalid pending receipt. Check the service before retrying.") from None
