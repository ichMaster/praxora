"""The run monitor's dashboard (tracking/dashboard/): its API and its socket over fixture runs, through
FastAPI's `TestClient`, asked from the dashboard's own address. It reads the runs folder and never writes
it."""

from __future__ import annotations

import json
import re
import time
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
from starlette.testclient import TestClient, WebSocketTestSession
from starlette.websockets import WebSocketDisconnect

from tests.tracking.conftest import GOLDEN, golden_now, golden_state
from tracking.dashboard import server
from tracking.tracker import paths
from tracking.tracker.reduce import Reducer, empty_state

BASE = "http://127.0.0.1:8420"
SOCKET = "ws://127.0.0.1:8420/ws"
LISTED = ("id", "command", "plan", "started", "ended", "status", "reason")


@pytest.fixture
def dashboard_client(runs_dir: Path) -> Iterator[TestClient]:  # noqa: ARG001 - its runs folder
    """The dashboard in process, asked from its own address, at the moment the `waves` golden run is reduced
    at, with a short poll and heartbeat."""
    app = server.create_app(clock=lambda: golden_now("waves"), poll_s=0.02, heartbeat_s=0.2)
    with TestClient(app, base_url=BASE) as client:
        yield client


def until(socket: WebSocketTestSession, condition: Callable[[dict[str, Any]], bool]) -> dict[str, Any]:
    """The first frame whose state meets `condition`. A running run sends a frame at least every heartbeat,
    so each wait for a frame ends; the deadline ends the whole wait."""
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        frame = socket.receive_json()
        assert frame["kind"] == "snapshot"
        if condition(frame["state"]):
            return frame
    raise AssertionError("no frame met the condition in 10 s")


def test_api_state_gives_the_reduced_run(dashboard_client, run_log):
    empty = dashboard_client.get("/api/state")
    assert empty.status_code == 200 and empty.json() == empty_state(), "no run: the empty state, all its keys"
    run_id = run_log("waves")
    state = dashboard_client.get("/api/state").json()
    assert state == golden_state("waves"), "the active run, as the reducer reduces it"
    assert dashboard_client.get("/api/state", params={"run_id": run_id}).json() == state
    for bad, status, code in (("../etc", 400, "bad_request"), ("run-20991231-000000", 404, "not_found")):
        refused = dashboard_client.get("/api/state", params={"run_id": bad})
        assert (refused.status_code, refused.json()["error"]["code"]) == (status, code)


def test_api_runs_and_history_list_the_runs(dashboard_client, run_log, runs_dir):
    listing = dashboard_client.get("/api/runs").json()
    assert listing == {"folder": str(runs_dir.resolve()), "exists": True, "current": None, "runs": []}
    assert dashboard_client.get("/api/history").json() == {"runs": [], "phases": {}, "single_run": True}

    names = ("sequential", "waves", "aborted", "quarantine")
    ids = {name: run_log(name) for name in names}
    (runs_dir / "not-a-run").mkdir()
    listing = dashboard_client.get("/api/runs").json()
    newest = sorted(names, key=lambda name: ids[name], reverse=True)
    assert [run["id"] for run in listing["runs"]] == [ids[name] for name in newest]
    for name, run in zip(newest, listing["runs"], strict=True):
        expected = {key: golden_state(name)[key] for key in LISTED}
        assert run == expected | {"id": ids[name]}, name
    assert {run["status"] for run in listing["runs"]} == {"running", "ok", "fail"}
    assert listing["current"] == ids["quarantine"]

    history = dashboard_client.get("/api/history").json()
    assert [row["id"] for row in history["runs"]] == [ids[name] for name in newest]
    assert not history["single_run"]
    waves = next(row for row in history["runs"] if row["id"] == ids["waves"])
    assert (waves["issues_done"], waves["sent_back"], waves["first_pass_rate"]) == (3, 1, 0.333)
    assert (waves["findings"], waves["findings_open"], waves["status"]) == (4, 1, "ok")
    assert history["phases"]["v0.10"][ids["waves"]] == {
        "status": "ok", "elapsed_s": 6870.0, "issues": 5, "retries": 2,
    }

    paths.current_pointer().unlink()
    assert dashboard_client.get("/api/state").json()["id"] == ids["quarantine"], "no active run: the newest"
    assert dashboard_client.get("/api/runs").json()["current"] is None


def test_the_socket_sends_a_snapshot_on_connect_and_on_each_change(dashboard_client, run_log):
    first_run = run_log.start()
    with dashboard_client.websocket_connect(SOCKET) as socket:
        first = socket.receive_json()
        assert first["kind"] == "snapshot" and (first["state"]["id"], first["state"]["seq"]) == (first_run, 1)
        run_log.emit("version.start", {"version": "v0"})
        grown = until(socket, lambda state: state["seq"] == 2)
        assert [node["id"] for node in grown["state"]["tree"]] == ["v0"]
        run_log.raw('{"v":1,')
        assert until(socket, lambda state: state["torn"])["state"]["seq"] == 2
        second_run = run_log.start()
        assert until(socket, lambda state: state["id"] == second_run), "it follows the active run"
    with dashboard_client.websocket_connect(f"{SOCKET}?run_id={first_run}") as socket:
        assert socket.receive_json()["state"]["id"] == first_run, "a run asked for by its id"
    for bad in ("../etc", "run-20991231-000000"):
        with pytest.raises(WebSocketDisconnect), dashboard_client.websocket_connect(
            f"{SOCKET}?run_id={bad}"
        ) as socket:
            socket.receive_json()


def files_of(folder: Path) -> dict[str, tuple[bytes | None, int]]:
    """Every file and folder below `folder`: its bytes (None for a folder) and its modification time."""
    found = {}
    for path in sorted(folder.rglob("*")):
        content = path.read_bytes() if path.is_file() else None
        found[str(path.relative_to(folder))] = (content, path.stat().st_mtime_ns)
    return found


def test_the_dashboard_never_writes_the_runs_folder(dashboard_client, run_log, runs_dir):
    ids = [run_log(name) for name in GOLDEN]
    before = files_of(runs_dir)
    for route in ("/", "/static/app.js", "/static/styles.css", "/api/state", "/api/runs", "/api/history",
                  *(f"/api/state?run_id={run_id}" for run_id in ids)):
        assert dashboard_client.get(route).status_code == 200, route
    with dashboard_client.websocket_connect(SOCKET) as socket:
        socket.receive_json()
    assert files_of(runs_dir) == before


def test_the_dashboard_answers_only_its_own_address_and_page(dashboard_client):
    own = dashboard_client.get("/api/runs", headers={"Origin": BASE})
    assert own.status_code == 200
    assert dashboard_client.get("/", headers={"Host": "localhost:8420"}).status_code == 200
    for headers in ({"Host": "evil.example:8420"}, {"Host": "127.0.0.1:9999"}, {"Origin": "http://evil.example"},
                    {"Origin": "http://127.0.0.1:9999"}):
        refused = dashboard_client.get("/api/state", headers=headers)
        assert (refused.status_code, refused.json()["error"]["code"]) == (403, "forbidden_origin"), headers
    with pytest.raises(WebSocketDisconnect), dashboard_client.websocket_connect(
        SOCKET, headers={"Origin": "http://evil.example"}
    ) as socket:
        socket.receive_json()
    page = dashboard_client.get("/")
    policy = page.headers["content-security-policy"]
    for rule in ("default-src 'none'", "script-src 'self'", "frame-ancestors 'none'"):
        assert rule in policy


#: A URL with a host, in any of the page's files.
REMOTE = re.compile(r"(?i)\b(?:https?|wss?|ftp)://[^\s'\"`)<>]+|@import|url\(|@font-face")

#: The one such text that names no place to load from: the SVG namespace of `createElementNS`.
NAMESPACES = {"http://www.w3.org/2000/svg"}


def test_the_dashboard_page_uses_only_its_own_files():
    files = sorted(server.STATIC.iterdir())
    assert [path.name for path in files] == ["app.js", "index.html", "styles.css"]
    html = (server.STATIC / "index.html").read_text(encoding="utf-8")
    assert sorted(re.findall(r'(?:src|href)="([^"]+)"', html)) == ["/static/app.js", "/static/styles.css"]
    for path in files:
        remote = set(REMOTE.findall(path.read_text(encoding="utf-8"))) - NAMESPACES
        assert not remote, f"{path.name} names {sorted(remote)}"
    script = (server.STATIC / "app.js").read_text(encoding="utf-8")
    assert set(re.findall(r"fetch\(|getJSON\('([^']*)'\)", script)) <= {"", "/api/runs", "/api/history"}
    assert "new WebSocket(`${scheme}://${location.host}/ws" in script, "the socket is the page's own server"


def test_the_dashboard_page_writes_no_html():
    script = (server.STATIC / "app.js").read_text(encoding="utf-8")
    sinks = re.findall(r"innerHTML|outerHTML|insertAdjacentHTML|document\.write|\beval\(|new Function|"
                       r"srcdoc|setAttribute\(['\"]on|\.on[a-z]+ = (?!\()", script)
    assert sinks == [], "run data reaches the page as text only"


def test_one_run_that_cannot_be_reduced_never_breaks_the_api(dashboard_client, run_log, monkeypatch):
    good = run_log.start()
    run_log.emit("version.start", {"version": "v0"})
    run_log.emit("phase.start", {"version": "v0", "phase": "v0.9"})
    last = run_log.events()[-1]
    run_log.raw(json.dumps(last | {"type": "phase.decomposed", "status": "ok", "data": {"issues": 5}}) + "\n")
    state = dashboard_client.get("/api/state")
    assert state.status_code == 200 and state.json()["set_aside"] == 1, "a wrong kind is set aside"
    for route in ("/api/runs", "/api/history"):
        assert dashboard_client.get(route).status_code == 200, route

    bad = run_log("waves")
    original = Reducer.state

    def faulty(self: Reducer, now: Any, usage: Any = ()) -> dict[str, Any]:
        if self.run and self.run["id"] == bad:
            raise RuntimeError("a fault of the reducer")
        return original(self, now, usage)

    monkeypatch.setattr(Reducer, "state", faulty)
    listing = dashboard_client.get("/api/runs")
    assert listing.status_code == 200
    rows = {row["id"]: row for row in listing.json()["runs"]}
    assert rows[bad]["status"] == "fail" and "could not be reduced (RuntimeError)" in rows[bad]["reason"]
    assert rows[good]["status"] == "running"
    assert dashboard_client.get("/api/history").status_code == 200
    assert dashboard_client.get("/api/state", params={"run_id": bad}).json()["status"] == "fail"
