"""The error body every refusal of the server carries (CONTRACTS.md §Conventions, Errors).

An HTTP error has its status and the body `{"error": {"code": "<code>", "message": "<plain words>"}}`. A
route raises `ApiError(code, message)`; the application turns it into that response, with the status
`STATUS` gives the code.
"""

from __future__ import annotations

from fastapi.responses import JSONResponse

#: Each code of the contract, with its HTTP status.
STATUS = {
    "unauthorized": 401,
    "forbidden_origin": 403,
    "no_project": 409,
    "bad_request": 400,
    "outside_project": 400,
    "not_found": 404,
    "project_open": 409,
    "turn_running": 409,
    "too_large": 413,
    "exists": 409,
    "stale_plan": 409,
    "not_trial": 409,
    "stale_settings": 409,
    "git_failed": 502,
    "sdk_failed": 502,
    "not_subscription": 503,
    "internal": 500,
}


class ApiError(Exception):
    """A refusal a route or a check raises: one code of `STATUS`, and a message in plain words."""

    def __init__(self, code: str, message: str) -> None:
        if code not in STATUS:
            raise ValueError(f"{code!r} is not an error code of the contract")
        super().__init__(message)
        self.code = code
        self.message = message

    @property
    def status(self) -> int:
        return STATUS[self.code]


def error_response(code: str, message: str) -> JSONResponse:
    """The response of the error `code`: its status and the error body."""
    return JSONResponse({"error": {"code": code, "message": message}}, status_code=STATUS[code])
