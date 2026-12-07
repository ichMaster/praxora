"""The run monitor's dashboard: its own FastAPI server and a page without a build step, which shows a pipeline
run live from the runs folder.

    uv run python -m tracking.dashboard [--port N]     # http://127.0.0.1:8420

- `GET /api/state[?run_id=…]`: the run's reduced state (CONTRACTS.md §Runs); without `run_id` the active
  run, else the newest, else the empty state.
- `GET /api/runs`: the runs, newest first, with their status (CONTRACTS.md §Runs, `GET /api/runs`).
- `GET /api/history`: each run summarised, and each phase across the runs that ran it.
- `GET /` and `/static/…`: the page.
- `/ws[?run_id=…]`: the state as a frame on connect, and again after each change of the log; while the run
  runs, also every few seconds, so its clock moves.

It reads the runs folder and never writes it: no state snapshot and no index file, since each state is
reduced again in memory from the logs (`tracking.tracker.history`). It binds to `127.0.0.1` only, and, as
Praxora's server does (D-049), it refuses a request or a socket whose `Host` is not its own address, or whose
`Origin`, when the browser sends one, is not its own page: no other site reads the runs through the owner's
browser. It imports nothing from `app/`.
"""

from __future__ import annotations

import asyncio
import contextlib
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request, Response, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.types import ASGIApp, Receive, Scope, Send

from tracking.tracker import paths, schema
from tracking.tracker.history import Runs

HOST = "127.0.0.1"
PORT = 8420
STATIC = Path(__file__).resolve().parent / "static"

#: The names the server answers to, each with its port.
LOCAL_NAMES = ("127.0.0.1", "localhost")

#: How often the socket looks at the log for new lines.
POLL_S = 0.4

#: How often a running run's state is sent although its log has not grown, so the page's clocks move.
HEARTBEAT_S = 5.0

#: The page loads its own files only, and talks only to its own server.
HEADERS = {
    "Content-Security-Policy": (
        "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; "
        "connect-src 'self' ws://127.0.0.1:* ws://localhost:*; base-uri 'none'; form-action 'none'; "
        "frame-ancestors 'none'"
    ),
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-store",
}

Clock = Callable[[], datetime]


def utc_now() -> datetime:
    return datetime.now(UTC)


def refused(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse({"error": {"code": code, "message": message}}, status_code=status)


def own_origin(scope: Scope) -> bool:
    """Whether the `Host` is the server's own address, and the `Origin`, if any, the server's own page."""
    server = scope.get("server")
    if not server:
        return False
    own = {f"{name}:{server[1]}" for name in LOCAL_NAMES}
    headers = {name.lower(): value.decode("latin-1") for name, value in scope.get("headers", [])}
    if headers.get(b"host") not in own:
        return False
    origin = headers.get(b"origin")
    return origin is None or origin in {f"http://{address}" for address in own}


class OwnOrigin:
    """Refuses, before any route runs, a request or a socket from another host or another site's page."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] in ("http", "websocket") and not own_origin(scope):
            if scope["type"] == "http":
                response = refused(403, "forbidden_origin", "only the dashboard's own page may ask it")
                await response(scope, receive, send)
            else:
                await send({"type": "websocket.close", "code": 1008})
            return
        await self.app(scope, receive, send)


def create_app(
    *, clock: Clock = utc_now, poll_s: float = POLL_S, heartbeat_s: float = HEARTBEAT_S
) -> ASGIApp:
    """The dashboard, on the clock `clock`; the tests pass a fixed clock and a short poll."""
    runs = Runs()
    app = FastAPI(title="Praxora run monitor", docs_url=None, redoc_url=None, openapi_url=None)

    def problem(run_id: str | None) -> JSONResponse | None:
        """Why `run_id` cannot be shown, or None: a run id and a folder of the runs folder."""
        if run_id is None:
            return None
        if not schema.RUN_ID.match(run_id):
            return refused(400, "bad_request", "a run id is run-YYYYMMDD-HHMMSS")
        if not paths.run_dir(run_id).is_dir():
            return refused(404, "not_found", "no such run in the runs folder")
        return None

    @app.middleware("http")
    async def headers(request: Request, call_next: Callable[[Request], Any]) -> Response:
        response = await call_next(request)
        response.headers.update(HEADERS)
        return response

    @app.get("/api/state")
    def api_state(run_id: str | None = None) -> JSONResponse:
        return problem(run_id) or JSONResponse(runs.shown_state(run_id, clock()))

    @app.get("/api/runs")
    def api_runs() -> JSONResponse:
        return JSONResponse(runs.listing(clock()))

    @app.get("/api/history")
    def api_history() -> JSONResponse:
        return JSONResponse(runs.history(clock()))

    @app.get("/")
    def index() -> FileResponse:
        return FileResponse(STATIC / "index.html")

    @app.get("/favicon.ico")
    def favicon() -> Response:
        return Response(status_code=204)  # the browser asks for one; the page has none

    app.mount("/static", StaticFiles(directory=STATIC), name="static")

    @app.websocket("/ws")
    async def socket(ws: WebSocket, run_id: str | None = None) -> None:
        if problem(run_id) is not None:
            await ws.close(code=1008)
            return
        await ws.accept()
        closed = asyncio.create_task(until_closed(ws))
        loop = asyncio.get_running_loop()
        try:
            shown = runs.shown(run_id)
            seen = runs.size(shown) if shown else -1
            state = await asyncio.to_thread(runs.shown_state, shown, clock())
            await ws.send_json({"kind": "snapshot", "state": state})
            sent = loop.time()
            while True:
                await asyncio.wait({closed}, timeout=poll_s)
                if closed.done():
                    return
                now_shown = runs.shown(run_id)
                size = runs.size(now_shown) if now_shown else -1
                due = state.get("status") == "running" and loop.time() - sent >= heartbeat_s
                if (now_shown, size) == (shown, seen) and not due:
                    continue
                shown, seen = now_shown, size
                state = await asyncio.to_thread(runs.shown_state, shown, clock())
                await ws.send_json({"kind": "snapshot", "state": state})
                sent = loop.time()
        except (WebSocketDisconnect, RuntimeError, OSError):
            return  # the page went away mid-send
        finally:
            gone = closed.done()
            closed.cancel()
            if not gone:
                with contextlib.suppress(WebSocketDisconnect, RuntimeError, OSError):
                    await ws.close()

    return OwnOrigin(app)


async def until_closed(ws: WebSocket) -> None:
    """Return when the page closes the socket; the page sends nothing else."""
    while True:
        message = await ws.receive()
        if message["type"] == "websocket.disconnect":
            return


app = create_app()
