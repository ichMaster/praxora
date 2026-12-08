"""The run monitor's page (tracking/dashboard/static/) in the installed Chrome, served by the dashboard on
`127.0.0.1` at a port the system picks (port 0), over a golden run."""

from __future__ import annotations

import threading
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from pathlib import Path

import pytest
import uvicorn
from playwright.sync_api import ConsoleMessage, Dialog, Page, Request, WebSocket, expect

from tests.tracking.conftest import golden_now, golden_state
from tracking.dashboard import server
from tracking.tracker import reduce


@pytest.fixture
def dashboard_server(runs_dir: Path) -> Iterator[str]:  # noqa: ARG001 - the runs folder it reads
    """The dashboard on `127.0.0.1`, at port 0, in a thread, at the moment the golden runs are reduced at;
    its URL. Stopped after the test."""
    app = server.create_app(clock=lambda: golden_now("waves"), poll_s=0.05, heartbeat_s=1.0)
    config = uvicorn.Config(app, host="127.0.0.1", port=0, log_level="warning", lifespan="off")
    serving = uvicorn.Server(config)
    thread = threading.Thread(target=serving.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 10
    while not serving.started:
        assert thread.is_alive() and time.monotonic() < deadline, "the dashboard did not start"
        time.sleep(0.01)
    port = serving.servers[0].sockets[0].getsockname()[1]
    yield f"http://127.0.0.1:{port}"
    serving.should_exit = True
    thread.join(timeout=10)


@dataclass
class Shown:
    """The page as loaded: the page, and what went wrong while it showed the run."""

    page: Page
    errors: list[str] = field(default_factory=list)
    outside_requests: list[str] = field(default_factory=list)
    dialogs: list[str] = field(default_factory=list)


@pytest.fixture
def open_dashboard(page: Page, dashboard_server: str) -> Callable[[], Shown]:
    """`open_dashboard()`: load the page, wait until it shows the run, and collect the console errors, the
    page errors, the dialogs, and every request or socket that is not to the dashboard itself."""
    shown = Shown(page)
    own = (dashboard_server + "/", dashboard_server.replace("http://", "ws://") + "/")

    def on_console(message: ConsoleMessage) -> None:
        if message.type == "error":
            shown.errors.append(f"console: {message.text}")

    def on_request(request: Request) -> None:
        if not request.url.startswith(own):
            shown.outside_requests.append(request.url)

    def on_socket(socket: WebSocket) -> None:
        if not socket.url.startswith(own):
            shown.outside_requests.append(socket.url)

    def on_dialog(dialog: Dialog) -> None:
        shown.dialogs.append(dialog.message)
        dialog.dismiss()

    page.on("console", on_console)
    page.on("pageerror", lambda error: shown.errors.append(f"pageerror: {error}"))
    page.on("request", on_request)
    page.on("websocket", on_socket)
    page.on("dialog", on_dialog)

    def load() -> Shown:
        page.goto(dashboard_server + "/")
        expect(page.locator("#tree .tnode").first).to_be_visible()
        expect(page.locator("#history tbody tr").first).to_be_visible()
        expect(page.locator("#conn")).to_have_text("live")
        return shown

    return load


def chart_rows(name: str) -> int:
    """The rows a chart's Table view holds for the golden run `waves`."""
    panels = golden_state("waves")["panels"]
    reviews = panels["time"]["reviews"]
    return {
        "burndown": len(panels["burndown"]),
        "velocity": len(panels["velocity"]["issues"]),
        # each step, each review's reviewing, fixes and rest, and the run
        "time": len(panels["time"]["steps"]) + sum(len(review["fixes"]) + 2 for review in reviews) + 1,
        "failures": sum(len(entries) for entries in panels["failures"].values()),
        "tests": len(panels["tests"]),
        "findings": len(panels["findings"]),
    }[name]


def test_the_dashboard_shows_a_run_with_no_error_and_no_outside_request(run_log, open_dashboard):
    run_id = run_log("waves")
    shown = open_dashboard()
    page = shown.page
    expect(page.locator("#run-sub")).to_contain_text(run_id)
    expect(page.locator("#kpis .kpi")).to_have_count(6)
    expect(page.locator("#eta")).to_have_text("ended")
    for card in page.locator("[data-chart]").all():
        expect(card.locator(".chart svg")).to_have_count(1)
        card.locator("button.tv").click()
        expect(card.locator(".tableview table")).to_be_visible()
    tree = page.locator("#tree").inner_text()
    for shown_text in ("wave 1", "wave 2", "fork agent-b2", "PRAX-104", "blocked by PRAX-103",
                       "v0.10-1", "v0.10-version-1"):
        assert shown_text in tree, shown_text
    time_table = page.locator("#t-time").inner_text()
    for shown_text in ("v0.10 review: reviewing", "v0.10 review: fixing v0.10-1 (HIGH), 2 gate runs, 1 red",
                       "v0.10 version review: fixing v0.10-2 (MEDIUM)"):
        assert shown_text in time_table, shown_text
    expect(page.locator("#history tbody tr")).to_have_count(1)
    expect(page.locator("#panel-errors")).to_have_text("")
    assert shown.errors == [] and shown.outside_requests == [] and shown.dialogs == []


def test_the_dashboard_shows_the_deepest_running_node_and_the_eta_range(run_log, open_dashboard):
    run_log.start()
    estimate = {"issues_low": 4, "issues_high": 8, "duration_s": 7200}
    phases = [{"id": "v0.9", **estimate}]
    run_log.emit("run.estimate", None, None, source="roadmap", phases=phases, total=estimate)
    run_log.emit("version.start", {"version": "v0"})
    run_log.emit("phase.start", {"version": "v0", "phase": "v0.9"})
    step = {"version": "v0", "phase": "v0.9", "step": "execute-issues"}
    run_log.emit("step.start", step)
    run_log.emit("wave.start", {**step, "wave": "1"}, issues=["PRAX-090"])
    run_log.emit("issue.start", {**step, "wave": "1", "issue": "PRAX-090"}, size="M", area="tracking",
                 fork="agent-x9")
    shown = open_dashboard()
    page = shown.page
    expect(page.locator("#now")).to_contain_text("v0 › v0.9 › execute-issues › wave 1 › PRAX-090")
    expect(page.locator("#eta")).to_contain_text("min")
    now = page.locator("#tree .tnode.now")
    expect(now).to_have_count(1)
    expect(now).to_contain_text("PRAX-090")
    expect(now).to_contain_text("fork agent-x9")
    run_log.emit("issue.end", {**step, "wave": "1", "issue": "PRAX-090"}, "ok", attempts=1)
    expect(page.locator("#now")).to_contain_text("v0 › v0.9 › execute-issues › wave 1", timeout=10_000)
    expect(page.locator("#now")).not_to_contain_text("PRAX-090")
    assert shown.errors == [] and shown.outside_requests == []


def test_every_chart_of_the_dashboard_has_a_table_view(run_log, open_dashboard):
    run_log("waves")
    page = open_dashboard().page
    cards = page.locator("[data-chart]")
    names = [card.get_attribute("data-chart") for card in cards.all()]
    assert sorted(names) == sorted(reduce.PANELS), "a card for each panel of the state"
    for card in cards.all():
        name = card.get_attribute("data-chart")
        toggle, view = card.locator("button.tv"), card.locator(".tableview")
        expect(view).to_be_hidden()
        toggle.click()
        expect(toggle).to_have_attribute("aria-pressed", "true")
        expect(view.locator("tbody tr")).to_have_count(chart_rows(name))
        expect(card.locator(".chart svg")).to_be_visible()
        toggle.click()
        expect(view).to_be_hidden()


HOSTILE = (
    "<img src=x onerror=alert(1)>The page shows the store",
    "<b id=pwned-finding>The store drops a row</b> on a conflict",
    "<script>alert(2)</script>Should the server read deleted rows too?",
    "<iframe src=javascript:alert(3)></iframe>3 tests still fail",
)


def test_the_dashboard_shows_run_data_as_text(run_log, open_dashboard):
    run_log("hostile")
    shown = open_dashboard()
    page = shown.page
    for toggle in page.locator("button.tv[aria-controls]").all():
        toggle.click()
    text = page.locator("main").inner_text()
    for value in HOSTILE:
        assert value in text, f"{value!r} is not shown as text"
    for made in ("img", "iframe", "script:not([src])", "#pwned-finding", "#pwned-link", "a[href]"):
        expect(page.locator(made)).to_have_count(0)
    assert shown.dialogs == [] and shown.errors == []
