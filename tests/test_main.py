"""The one process (app/main.py): the port, the window, the browser link, the shutdown.

No test opens a real window: `fake_window` stands in for the pywebview window and the clipboard, and
`app.main.run` takes both as parameters. The server is real, on `127.0.0.1` at a port the system picks.
Plan rows 4, 6, 10, 22, 61 and 66 of specification/implementation/v0.5-testing.md.
"""

from __future__ import annotations

import json
import logging
import os
import socket
import sys
import threading
import tomllib
import types
import urllib.error
import urllib.request
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlsplit

import pytest

from app import main

ROOT = Path(__file__).resolve().parents[1]


@dataclass
class FakeWindow:
    """The window and the clipboard of one launch: it records the address and the menu it was opened with,
    runs `during` while "open", and returns, as the owner closing the window does."""

    during: Callable[[FakeWindow], None] | None = None
    url: str | None = None
    title: str | None = None
    menu: list[main.MenuItem] = field(default_factory=list)
    copied: list[str] = field(default_factory=list)

    def __call__(self, url: str, *, title: str, menu: Sequence[main.MenuItem]) -> None:
        self.url, self.title, self.menu = url, title, list(menu)
        if self.during is not None:
            self.during(self)

    def clipboard(self, text: str) -> None:
        self.copied.append(text)

    def choose(self, title: str) -> None:
        next(item for item in self.menu if item.title == title).action()

    @property
    def port(self) -> int:
        assert self.url is not None
        port = urlsplit(self.url).port
        assert port is not None
        return port

    @property
    def token(self) -> str:
        assert self.url is not None
        return urlsplit(self.url).fragment


@pytest.fixture
def fake_window() -> FakeWindow:
    return FakeWindow()


def launch(window: FakeWindow) -> int:
    return main.run(window=window, clipboard=window.clipboard)


def get(url: str, token: str | None = None) -> tuple[int, str]:
    """A GET with the token in the Authorization header: its status and body."""
    request = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"} if token else {})
    try:
        with urllib.request.urlopen(request, timeout=5) as response:  # noqa: S310 - 127.0.0.1 only
            return response.status, response.read().decode()
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode()


def refused(host: str, port: int) -> bool:
    """Whether nothing listens at `host`:`port`."""
    family = socket.AF_INET6 if ":" in host else socket.AF_INET
    with socket.socket(family, socket.SOCK_STREAM) as probe:
        probe.settimeout(2)
        try:
            probe.connect((host, port))
        except OSError:
            return True
    return False


def test_closing_the_window_stops_the_server(fake_window):
    seen: dict[str, object] = {}

    def during(window: FakeWindow) -> None:
        seen["settings"] = get(f"http://127.0.0.1:{window.port}/api/settings", window.token)
        seen["page"] = get(f"http://127.0.0.1:{window.port}/")

    fake_window.during = during
    assert launch(fake_window) == 0
    assert seen["settings"] == (200, '{"theme":"system"}')
    assert seen["page"][0] == 200  # type: ignore[index]
    assert refused("127.0.0.1", fake_window.port)
    assert not any(thread.name == "praxora-server" and thread.is_alive() for thread in threading.enumerate())
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as again:  # the port is free: no one listens on it
        again.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        again.bind(("127.0.0.1", fake_window.port))
        again.listen()


def test_closing_the_window_stops_a_clone_in_progress(fake_window, slow_clone, tmp_path):
    # Code review v0.5 #2: the window closed, the process exited, and `git clone` went on with parent PID 1,
    # writing the projects folder.
    folder = tmp_path / "projects"
    answers: list[int] = []

    def clone(window: FakeWindow) -> None:
        body = json.dumps({"url": "https://github.com/o/r.git"}).encode()
        request = urllib.request.Request(
            f"http://127.0.0.1:{window.port}/api/projects/clone",
            data=body,
            method="POST",
            headers={"Authorization": f"Bearer {window.token}", "Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=20) as response:  # noqa: S310 - 127.0.0.1 only
                answers.append(response.status)
        except (urllib.error.URLError, OSError):
            answers.append(0)  # the server stopped before it answered

    seen: dict[str, int] = {}

    def during(window: FakeWindow) -> None:
        threading.Thread(target=clone, args=(window,), daemon=True).start()
        seen["pid"] = slow_clone.wait()

    fake_window.during = during
    assert main.run(window=fake_window, clipboard=fake_window.clipboard, projects_dir=folder) == 0
    with pytest.raises(ProcessLookupError):
        os.kill(seen["pid"], 0)
    assert list(folder.iterdir()) == []


def test_the_server_stops_even_when_the_window_fails(fake_window):
    def during(_window: FakeWindow) -> None:
        raise RuntimeError("the window could not open")

    fake_window.during = during
    with pytest.raises(RuntimeError):
        launch(fake_window)
    assert refused("127.0.0.1", fake_window.port)


def test_copy_browser_link_puts_the_link_with_its_token_on_the_clipboard(fake_window):
    answers: list[tuple[int, str]] = []

    def during(window: FakeWindow) -> None:
        assert window.copied == []  # nothing is copied until the owner asks
        window.choose(main.COPY_LINK)
        link = window.copied[-1]
        answers.append(get(f"http://127.0.0.1:{window.port}/", None))
        answers.append(get(f"http://127.0.0.1:{window.port}/api/settings", urlsplit(link).fragment))

    fake_window.during = during
    launch(fake_window)
    assert fake_window.title == "Praxora"
    assert [item.title for item in fake_window.menu] == ["Copy browser link"]
    [link] = fake_window.copied
    assert link == fake_window.url
    parts = urlsplit(link)
    assert (parts.scheme, parts.hostname, parts.path, parts.query) == ("http", "127.0.0.1", "/", "")
    assert parts.port == fake_window.port
    assert len(parts.fragment) >= 40
    assert link == f"http://127.0.0.1:{parts.port}/#{parts.fragment}"
    assert link.count(parts.fragment) == 1
    assert [status for status, _ in answers] == [200, 200]


def outside_address() -> str | None:
    """This machine's address on a network, when it has one: asking for a route sends no packet."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        try:
            probe.connect(("192.0.2.1", 9))  # TEST-NET-1: never answered; UDP connect only picks a route
        except OSError:
            return None
        address = probe.getsockname()[0]
    return None if address.startswith("127.") or address == "0.0.0.0" else address


def test_the_server_listens_on_127_0_0_1_only(live_server):
    sock = live_server.serving.sock
    assert sock.family == socket.AF_INET
    assert sock.getsockname() == ("127.0.0.1", live_server.port)
    assert get(f"http://127.0.0.1:{live_server.port}/api/settings", live_server.token)[0] == 200
    assert refused("::1", live_server.port)
    other = outside_address()
    if other is not None:
        assert refused(other, live_server.port)
    bound = main.bind()
    try:
        assert bound.getsockname()[0] == "127.0.0.1"
    finally:
        bound.close()


def test_the_port_is_chosen_by_binding_port_0(fake_window, monkeypatch):
    asked: list[int] = []
    made: list[socket.socket] = []
    real_bind = main.bind

    def bind(port: int = 0) -> socket.socket:
        asked.append(port)
        made.append(real_bind(port))
        return made[-1]

    monkeypatch.setattr(main, "bind", bind)
    answers: list[int] = []
    fake_window.during = lambda window: answers.append(
        get(f"http://127.0.0.1:{window.port}/api/settings", window.token)[0]
    )
    launch(fake_window)
    assert asked == [0]
    assert fake_window.port != 0
    assert answers == [200]  # the window's port is the one bound, and the server answered on it
    assert made[0].fileno() == -1  # the very socket was served, then closed with the server

    first, second = real_bind(), real_bind()
    try:
        assert first.getsockname()[1] != second.getsockname()[1]
        assert 0 not in (first.getsockname()[1], second.getsockname()[1])
    finally:
        first.close()
        second.close()


def test_the_token_is_never_logged(fake_window, caplog, capfd):
    caplog.set_level(logging.DEBUG)
    seen: list[str] = []

    def during(window: FakeWindow) -> None:
        base = f"http://127.0.0.1:{window.port}"
        for url, token in (
            (f"{base}/api/settings", window.token),
            (f"{base}/api/settings", None),
            (f"{base}/api/settings?token={window.token}", window.token),
            (f"{base}/api/no-such-route", window.token),
            (f"{base}/", None),
        ):
            seen.append(get(url, token)[1])
        seen.append(window.token)

    fake_window.during = during
    launch(fake_window)
    token = seen.pop()
    out, err = capfd.readouterr()
    assert token not in caplog.text
    assert token not in out and token not in err
    assert all(token not in body for body in seen)
    assert all(token not in argument for argument in sys.argv)
    assert all(token not in value for value in os.environ.values())
    assert all(token not in thread.name for thread in threading.enumerate())


def test_the_window_library_never_logs_the_token(monkeypatch, caplog):
    # Code review v0.5 #7: with PYWEBVIEW_LOG=debug, pywebview logs "Loading URL: <url>", the token included.
    # A stand-in for pywebview, so no test loads the real one (test_the_praxora_command_is_declared).
    window_log = logging.getLogger("pywebview")
    monkeypatch.setattr(window_log, "level", logging.DEBUG)  # as PYWEBVIEW_LOG=debug sets it on import
    url = main.browser_link(8765, "tok3n-never-logged")

    def create_window(title, address, **_options):
        window_log.debug(f"Loading URL: {address}")  # what pywebview's window.py does

    webview = types.ModuleType("webview")
    webview.create_window = create_window  # type: ignore[attr-defined]
    webview.start = lambda **_options: None  # type: ignore[attr-defined]
    menu = types.ModuleType("webview.menu")
    menu.Menu = menu.MenuAction = lambda *args: args  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "webview", webview)
    monkeypatch.setitem(sys.modules, "webview.menu", menu)
    caplog.set_level(logging.DEBUG)
    main.open_webview(url, title=main.TITLE, menu=[])
    assert "tok3n-never-logged" not in caplog.text
    assert window_log.getEffectiveLevel() >= logging.INFO


def test_the_praxora_command_is_declared(monkeypatch):
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert project["project"]["scripts"]["praxora"] == "app.main:main"
    assert any(dependency.startswith("pywebview") for dependency in project["project"]["dependencies"])
    assert project["build-system"]["build-backend"]
    assert "app" in project["tool"]["hatch"]["build"]["targets"]["wheel"]["packages"]

    calls: list[dict[str, object]] = []
    monkeypatch.setattr(main, "run", lambda **kwargs: calls.append(kwargs) or 0)
    assert main.main([]) == 0
    assert calls == [{"window": main.open_webview, "clipboard": main.system_clipboard}]
    assert "webview" not in sys.modules  # only the real window starter loads it


def test_the_clipboard_gets_the_link_through_standard_input(monkeypatch):
    runs: list[tuple[list[str], str]] = []
    monkeypatch.setattr(main.shutil, "which", lambda name: f"/usr/bin/{name}" if name == "pbcopy" else None)
    monkeypatch.setattr(main.subprocess, "run", lambda argv, **kwargs: runs.append((argv, kwargs["input"])))
    main.system_clipboard("http://127.0.0.1:1/#secret-token")
    assert runs == [(["pbcopy"], "http://127.0.0.1:1/#secret-token")]


def test_a_route_missing_from_the_table_stops_the_launch(fake_window, monkeypatch, caplog):
    from app.server.access import AccessError

    def refuse(**_kwargs: object) -> None:
        raise AccessError("the access table lists no entry for GET /api/x; the server will not start")

    monkeypatch.setattr(main, "create_app", refuse)
    assert launch(fake_window) == 1
    assert fake_window.url is None  # no window opened
    assert "GET /api/x" in caplog.text
