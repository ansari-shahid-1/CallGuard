"""Request body limits for the HTTP API."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from fastapi.responses import JSONResponse


ASGIMessage = dict[str, Any]
ASGIReceive = Callable[[], Awaitable[ASGIMessage]]
ASGISend = Callable[[ASGIMessage], Awaitable[None]]


class MaxRequestBodySizeMiddleware:
    """Bound actual request bytes, including requests without Content-Length."""

    def __init__(self, app, max_bytes: int) -> None:
        if max_bytes < 1:
            raise ValueError("max_bytes must be positive")
        self.app = app
        self.max_bytes = max_bytes

    async def _error(
        self,
        scope: dict[str, Any],
        receive: ASGIReceive,
        send: ASGISend,
        status_code: int,
        error: str,
        message: str,
    ) -> None:
        response = JSONResponse(
            status_code=status_code,
            content={"error": error, "message": message},
        )
        await response(scope, receive, send)

    async def __call__(
        self,
        scope: dict[str, Any],
        receive: ASGIReceive,
        send: ASGISend,
    ) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = {key.lower(): value for key, value in scope.get("headers", ())}
        declared_length = headers.get(b"content-length")
        if declared_length is not None:
            try:
                if int(declared_length) < 0:
                    raise ValueError
                if int(declared_length) > self.max_bytes:
                    await self._error(
                        scope, receive, send, 413, "request_too_large",
                        "Request body exceeds the configured 256 KiB limit.",
                    )
                    return
            except ValueError:
                await self._error(
                    scope, receive, send, 400, "invalid_content_length",
                    "Content-Length must be a non-negative integer.",
                )
                return

        buffered: list[ASGIMessage] = []
        total_bytes = 0
        while True:
            message = await receive()
            buffered.append(message)
            if message["type"] == "http.disconnect":
                break
            if message["type"] != "http.request":
                continue
            total_bytes += len(message.get("body", b""))
            if total_bytes > self.max_bytes:
                await self._error(
                    scope, receive, send, 413, "request_too_large",
                    "Request body exceeds the configured 256 KiB limit.",
                )
                return
            if not message.get("more_body", False):
                break

        async def replay_receive() -> ASGIMessage:
            if buffered:
                return buffered.pop(0)
            return await receive()

        await self.app(scope, replay_receive, send)
