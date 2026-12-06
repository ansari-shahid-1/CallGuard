"""Tests for request-size enforcement before API body parsing."""

from __future__ import annotations

import asyncio

from callguard.api.middleware import MaxRequestBodySizeMiddleware


def test_rejects_oversized_chunked_body_without_content_length() -> None:
    messages = [
        {"type": "http.request", "body": b"a" * 900, "more_body": True},
        {"type": "http.request", "body": b"b" * 700, "more_body": False},
    ]
    responses = []
    downstream_called = False

    async def receive():
        return messages.pop(0)

    async def send(message):
        responses.append(message)

    async def downstream(scope, receive, send):
        nonlocal downstream_called
        downstream_called = True

    middleware = MaxRequestBodySizeMiddleware(downstream, max_bytes=1500)
    asyncio.run(middleware(
        {"type": "http", "method": "POST", "path": "/audits", "headers": []},
        receive,
        send,
    ))

    assert not downstream_called
    assert responses[0]["status"] == 413
    assert b"request_too_large" in responses[1]["body"]


def test_replays_bounded_body_to_downstream() -> None:
    messages = [{"type": "http.request", "body": b"payload", "more_body": False}]
    response_messages = []
    received_body = bytearray()

    async def receive():
        return messages.pop(0)

    async def send(message):
        response_messages.append(message)

    async def downstream(scope, downstream_receive, downstream_send):
        message = await downstream_receive()
        received_body.extend(message["body"])
        await downstream_send({"type": "http.response.start", "status": 204, "headers": []})
        await downstream_send({"type": "http.response.body", "body": b""})

    middleware = MaxRequestBodySizeMiddleware(downstream, max_bytes=20)
    asyncio.run(middleware(
        {"type": "http", "method": "POST", "path": "/audits", "headers": []},
        receive,
        send,
    ))

    assert bytes(received_body) == b"payload"
    assert response_messages[0]["status"] == 204
