"""The one size limit of a request body and a socket message (CONTRACTS.md §Conventions; code review v0.5 #9).

A JSON request body or a socket message over `LIMIT` bytes is refused with `too_large` before it is parsed:
a body is read at most `LIMIT + 1` bytes far, and one whose `Content-Length` already says it is over is not
read at all.
"""

from __future__ import annotations

import json
from typing import Any

from starlette.requests import Request

from app.server.errors import ApiError

#: 1 MiB: the most a JSON request body or a socket message may hold.
LIMIT = 1 << 20


def too_large(what: str = "The request's body") -> ApiError:
    return ApiError("too_large", f"{what} is over 1 MiB, the most Praxora takes.")


def over(size: int) -> bool:
    return size > LIMIT


async def read_body(request: Request) -> bytes:
    """The body of `request`, or `too_large` once it passes `LIMIT`, before it is parsed."""
    length = request.headers.get("content-length", "")
    if length.strip().isdigit() and over(int(length)):
        raise too_large()
    chunks: list[bytes] = []
    size = 0
    async for chunk in request.stream():
        size += len(chunk)
        if over(size):
            raise too_large()
        chunks.append(chunk)
    return b"".join(chunks)


NOT_AN_OBJECT = "The request's body is a JSON object."


async def json_object(request: Request, message: str = NOT_AN_OBJECT) -> dict[str, Any]:
    """The body of `request` as a JSON object: `too_large` over the limit, `bad_request` with `message` when
    it is not a JSON object."""
    raw = await read_body(request)
    try:
        body = json.loads(raw)
    except ValueError as error:
        raise ApiError("bad_request", message) from error
    if not isinstance(body, dict):
        raise ApiError("bad_request", message)
    return body
