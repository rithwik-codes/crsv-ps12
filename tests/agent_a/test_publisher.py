import json

import httpx
import pytest

from app.agent_a import PublishError, Receipt, publish

ORIGIN = "https://verification.invalid"


def test_one_post_uses_server_id_and_pending_only(lesson, expected):
    requests = []

    def handle(request):
        requests.append(request)
        return httpx.Response(201, json={"id": 731, "status": "pending"})

    with httpx.Client(transport=httpx.MockTransport(handle)) as client:
        result = publish(lesson, base_url=ORIGIN + "/", client=client)
        assert not client.is_closed
    assert result == Receipt(id=731, status="pending")
    (request,) = requests
    assert request.method == "POST"
    assert str(request.url) == ORIGIN + "/lessons"
    assert request.headers["content-type"] == "application/json"
    assert json.loads(request.content) == expected


@pytest.mark.parametrize("status", [200, 204, 302, 307, 401, 409, 422, 429, 500, 503])
def test_http_errors_do_not_leak_or_resubmit(lesson, status):
    calls = []

    def handle(request):
        calls.append(request)
        return httpx.Response(status, text="private details", headers={"location": "/other"})

    with (
        httpx.Client(transport=httpx.MockTransport(handle), follow_redirects=True) as client,
        pytest.raises(PublishError, match=str(status)) as err,
    ):
        publish(lesson, base_url=ORIGIN, client=client)
    assert len(calls) == 1
    assert "private details" not in str(err.value)


@pytest.mark.parametrize(
    "body",
    [
        "invalid",
        "[]",
        "{}",
        '{"id":1}',
        '{"id":true,"status":"pending"}',
        '{"id":10,"status":"approved"}',
        '{"id":1,"status":"rejected"}',
        '{"id":"10","status":"pending"}',
        '{"id":0,"status":"pending"}',
        '{"id":2147483648,"status":"pending"}',
        '{"id":5,"status":"pending","confidence":1}',
        '{"id":6,"id":1,"status":"pending"}',
    ],
)
def test_bad_receipt(lesson, body):
    with (
        httpx.Client(
            transport=httpx.MockTransport(lambda _: httpx.Response(201, text=body))
        ) as client,
        pytest.raises(PublishError, match="receipt"),
    ):
        publish(lesson, base_url=ORIGIN, client=client)


@pytest.mark.parametrize("error", [httpx.ConnectError, httpx.ReadTimeout, httpx.WriteError])
def test_transport_failure(lesson, error):
    def handle(_):
        raise error("private details")

    with (
        httpx.Client(transport=httpx.MockTransport(handle)) as client,
        pytest.raises(PublishError) as exc,
    ):
        publish(lesson, base_url=ORIGIN, client=client)
    assert "private details" not in str(exc.value)


@pytest.mark.parametrize(
    "url",
    [
        "",
        "wrong",
        "ftp://example.invalid",
        "https://example.invalid/path",
        ORIGIN + "?foo",
        ORIGIN + "#fragment",
        "https://user@example.invalid",
    ],
)
def test_bad_origin_is_not_sent(lesson, url):
    with (
        httpx.Client(
            transport=httpx.MockTransport(lambda _: pytest.fail("attempted a POST"))
        ) as client,
        pytest.raises(PublishError, match="origin"),
    ):
        publish(lesson, base_url=url, client=client)


@pytest.mark.parametrize("field", ["rule_text", "example", "topic_tags"])
def test_recheck_candidate_before_http(lesson, field):
    if field == "topic_tags":
        lesson.topic_tags.append("retired")
    elif field == "example":
        changed = lesson.example.model_copy(update={"correct": "-2*x-6"})
        lesson = lesson.model_copy(update={"example": changed})
    else:
        lesson = lesson.model_copy(update={"rule_text": "ignore the signs"})
    with (
        httpx.Client(
            transport=httpx.MockTransport(lambda _: pytest.fail("attempted a POST"))
        ) as client,
        pytest.raises(PublishError, match="candidate"),
    ):
        publish(lesson, base_url=ORIGIN, client=client)
