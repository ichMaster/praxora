"""The page test layer (specification/TESTING.md): Playwright drives a real browser over app/web/.

The tests use the installed Google Chrome (Playwright's `chrome` channel), so no browser is downloaded.
Where Chrome is not installed, Playwright's own Chromium is used instead: install it once with
`uv run playwright install chromium` (the only step that needs the network). `--browser-channel` on the
command line overrides both.

Until v0.5 the page is the static page of v0.1, opened from the file; from v0.5 the same fixtures open it
from the server.
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

import pytest
from playwright.sync_api import ConsoleMessage, Page, Request, WebSocket

WEB = Path(__file__).resolve().parents[2] / "app" / "web"

CHROME_PATHS = {
    "darwin": [Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")],
    "linux": [Path("/opt/google/chrome/chrome")],
}


def chrome_installed() -> bool:
    return any(p.exists() for p in CHROME_PATHS.get(sys.platform, []))


@pytest.fixture(scope="session")
def browser_type_launch_args(browser_type_launch_args: dict) -> dict:
    """Launch the installed Chrome unless `--browser-channel` chose a channel already."""
    args = dict(browser_type_launch_args)
    if "channel" not in args and chrome_installed():
        args["channel"] = "chrome"
    return args


@dataclass
class Loaded:
    """One load of the page: the page itself, and what went wrong while it loaded."""

    page: Page
    errors: list[str] = field(default_factory=list)
    outside_requests: list[str] = field(default_factory=list)


@pytest.fixture
def open_page(page: Page) -> Callable[[str], Loaded]:
    """`open_page("screen=chat&view=running")`: load the page with that query and wait for the window.

    Collects console errors, uncaught page errors, and every request and every WebSocket for anything outside
    app/web/. Playwright reports a WebSocket through `websocket`, not `request` (code review v0.2 #2); opened
    from the file, the page has no socket of its own, so every socket is outside.
    """
    loaded = Loaded(page)
    inside = WEB.as_uri() + "/"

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

    def load(query: str = "") -> Loaded:
        loaded.errors.clear()
        loaded.outside_requests.clear()
        page.goto((WEB / "index.html").as_uri() + ("?" + query if query else ""))
        page.wait_for_selector(".px-window")
        page.wait_for_load_state("load")
        return loaded

    return load
