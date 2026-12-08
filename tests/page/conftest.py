"""The page test layer (specification/TESTING.md): Playwright drives a real browser over the served page.

The tests use the installed Google Chrome (Playwright's `chrome` channel), so no browser is downloaded.
Where Chrome is not installed, Playwright's own Chromium is used instead: install it once with
`uv run playwright install chromium` (the only step that needs the network). `--browser-channel` on the
command line overrides both.

From v0.5 the server serves the page: `open_page` opens it from `live_server` (a launch on `127.0.0.1` at a
port the system chose), at `/?<query>#<token>`, as the window does. `design_state` puts that server into the
state of a handoff screen of the project list, the window or the chat (`tests/design/states.py`).
"""

from __future__ import annotations

import sys
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest
from playwright.sync_api import ConsoleMessage, Page, Request, WebSocket

WEB = Path(__file__).resolve().parents[2] / "app" / "web"

CHROME_PATHS = {
    "darwin": [Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")],
    "linux": [Path("/opt/google/chrome/chrome")],
}

#: One animation frame of the page.
FRAME = "() => new Promise((done) => requestAnimationFrame(() => done(true)))"


def chrome_installed() -> bool:
    return any(p.exists() for p in CHROME_PATHS.get(sys.platform, []))


@pytest.fixture(scope="session")
def browser_type_launch_args(browser_type_launch_args: dict) -> dict:
    """Launch the installed Chrome unless `--browser-channel` chose a channel already."""
    args = dict(browser_type_launch_args)
    if "channel" not in args and chrome_installed():
        args["channel"] = "chrome"
    return args


class InFlight:
    """The page's requests still waiting for their answer."""

    def __init__(self, page: Page) -> None:
        self.pending: set[Request] = set()
        page.on("request", lambda req: self.pending.add(req))
        page.on("requestfinished", lambda req: self.pending.discard(req))
        page.on("requestfailed", lambda req: self.pending.discard(req))


def settle(page: Page, inflight: InFlight, timeout: float = 5.0) -> None:
    """Wait until the page has settled: no request of its waiting for an answer through two animation frames
    in a row (v0.2 review #5), or `timeout` seconds."""
    deadline = time.monotonic() + timeout
    quiet = 0
    while quiet < 2 and time.monotonic() < deadline:
        page.evaluate(FRAME)
        quiet = quiet + 1 if not inflight.pending else 0


def visit(page: Page, url: str, token: str, query: str = "", inflight: InFlight | None = None) -> None:
    """Open the served page at `url/?query#token` and wait for the window; with `inflight`, until it settled.

    The page clears the token from the address bar, so the address it is at differs from the next one by the
    fragment alone when the query is the same; a browser does not load the page again for that, so it goes
    by a blank page first."""
    target = f"{url}/" + (f"?{query}" if query else "")
    if page.url.split("#", 1)[0] == target:
        page.goto("about:blank")
    page.goto(f"{target}#{token}")
    page.wait_for_selector(".px-window")
    page.wait_for_load_state("load")
    if inflight is not None:
        settle(page, inflight)


@dataclass
class Loaded:
    """One load of the page: the page itself, what went wrong while it loaded, and the server that serves
    it."""

    page: Page
    errors: list[str] = field(default_factory=list)
    outside_requests: list[str] = field(default_factory=list)
    server: Any = None


@pytest.fixture
def open_page(page: Page, live_server: Any) -> Callable[..., Loaded]:
    """`open_page("screen=chat&view=running")`: load the served page with that query, wait for the window,
    then until the page has settled (`settle=False` returns at the window), and return what went wrong.

    Collects console errors, uncaught page errors, and every request and every WebSocket outside the
    server's own origin. Playwright reports a WebSocket through `websocket`, not `request` (code review v0.2
    #2); the server's own sockets (`ws://127.0.0.1:<port>/…`, from v0.6) are inside.
    """
    loaded = Loaded(page, server=live_server)
    inside = (f"http://127.0.0.1:{live_server.port}/", f"ws://127.0.0.1:{live_server.port}/")
    inflight = InFlight(page)

    def on_console(msg: ConsoleMessage) -> None:
        if msg.type == "error":
            loaded.errors.append(f"console: {msg.text}")

    def on_request(req: Request) -> None:
        if not req.url.startswith(inside):
            loaded.outside_requests.append(req.url)

    def on_websocket(ws: WebSocket) -> None:
        if not ws.url.startswith(inside):
            loaded.outside_requests.append(ws.url)

    page.on("console", on_console)
    page.on("pageerror", lambda exc: loaded.errors.append(f"pageerror: {exc}"))
    page.on("request", on_request)
    page.on("websocket", on_websocket)

    def load(query: str = "", *, settle: bool = True) -> Loaded:
        loaded.errors.clear()
        loaded.outside_requests.clear()
        visit(page, live_server.url, live_server.token, query, inflight if settle else None)
        return loaded

    return load


@dataclass
class DesignState:
    """`load(state, query)`: put the server into the design state `state` of `tests/design/states.py` ("" for
    none), load the page with `query`, and take the state's steps on it (the clone it asks for); returns the
    `Loaded`. `apply(state)` only puts the server into it."""

    server: Any
    page: Page
    open_page: Callable[..., Loaded]

    def apply(self, state: str) -> Any:
        from tests.design import states

        return states.apply(self.server, state)

    def load(self, state: str, query: str = "") -> Loaded:
        from tests.design import states

        return states.load(self.server, self.page, state, query, self.open_page)


@pytest.fixture
def design_state(
    page: Page, live_server: Any, open_page: Callable[..., Loaded], github_remote: Any, fake_sdk: Any
) -> Iterator[DesignState]:
    """The design states of `live_server`, with the mocks' sample data. GitHub is `github_remote`'s folder, so
    a clone that reached git would never reach the network; the chat's states run on `fake_sdk`, so no
    `claude` CLI starts; at the end a held clone is refused, not run."""
    from tests.design import states

    yield DesignState(live_server, page, open_page)
    states.reset(live_server)
