"""The one process: the server on `127.0.0.1` at a free port, and the window on it (ARCHITECTURE.md
§Components).

    praxora                 # Stable, installed with `uv tool install` from a release tag
    uv run praxora          # Dev, from the repository

`run` binds a socket on `127.0.0.1` at port 0, so the system picks a free port and no other process can take
it between the choice and the bind; generates the launch token; serves the application on that socket in a
thread; and opens the window at `http://127.0.0.1:<port>/#<token>`. The token is in the fragment, which no
request carries. When the window closes, the server stops and the port is free again, and a clone still
running is stopped, its folder removed.

The window's menu has **Copy browser link**, which puts the same address on the clipboard when the owner
chooses it, so the page opens in an ordinary browser too. The window starter and the clipboard are parameters:
`open_webview` and `system_clipboard` in the real process, stand-ins in the tests. The token never goes into a
log line, argv or the environment.
"""

from __future__ import annotations

import logging
import shutil
import socket
import subprocess
import sys
import threading
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

import uvicorn

from app.server import auth, projects
from app.server.access import AccessError
from app.server.app import create_app

HOST = "127.0.0.1"
TITLE = "Praxora"
COPY_LINK = "Copy browser link"

#: The window's size when it opens: the design handoff's frame.
SIZE = (1440, 900)

log = logging.getLogger("praxora")


@dataclass(frozen=True)
class MenuItem:
    """One item of the window's menu: its title and what choosing it does."""

    title: str
    action: Callable[[], None]


class WindowStarter(Protocol):
    """Opens the window at `url` with `menu`, and returns when the owner has closed it."""

    def __call__(self, url: str, *, title: str, menu: Sequence[MenuItem]) -> None: ...


Clipboard = Callable[[str], None]


def bind(port: int = 0) -> socket.socket:
    """A TCP socket bound to `127.0.0.1` at `port`; at 0, the system picks a free port. The server listens
    on this very socket, so the port cannot change hands between its choice and its use."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        if port:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind((HOST, port))
    except OSError:
        sock.close()
        raise
    return sock


def browser_link(port: int, token: str) -> str:
    """The page's address with the token in the fragment: what the window opens and the link it copies."""
    return f"http://{HOST}:{port}/#{token}"


class Serving:
    """An application served by uvicorn on a bound socket, in a thread of its own."""

    def __init__(self, app: Any, sock: socket.socket) -> None:
        config = uvicorn.Config(
            app,
            log_level="warning",
            log_config=None,
            access_log=False,
            lifespan="on",  # its shutdown stops the chat: the turn ends and the CLI's client disconnects
            timeout_graceful_shutdown=2,
        )
        self.sock = sock
        self.port = sock.getsockname()[1]
        self.server = uvicorn.Server(config)
        self.thread = threading.Thread(
            target=self.server.run, kwargs={"sockets": [sock]}, name="praxora-server", daemon=True
        )

    def start(self, timeout: float = 10.0) -> Serving:
        """Start serving, and return once the server accepts connections."""
        self.thread.start()
        deadline = time.monotonic() + timeout
        while not self.server.started:
            if not self.thread.is_alive() or time.monotonic() > deadline:
                self.sock.close()
                raise RuntimeError("the server did not start")
            time.sleep(0.01)
        return self

    def stop(self, timeout: float = 10.0) -> None:
        """Stop serving and close the socket: the port is free again."""
        self.server.should_exit = True
        if self.thread.is_alive():
            self.thread.join(timeout)
        self.sock.close()


def window_menu(link: str, clipboard: Clipboard) -> list[MenuItem]:
    """The window's menu: Copy browser link puts `link` on the clipboard, only when chosen."""
    return [MenuItem(COPY_LINK, lambda: clipboard(link))]


def run(
    *,
    window: WindowStarter,
    clipboard: Clipboard,
    home: Path | None = None,
    projects_dir: Path | None = None,
) -> int:
    """Serve one launch and show its window; return its exit code once the window is closed."""
    token = auth.new_token()
    sock = bind()
    port = sock.getsockname()[1]
    try:
        app = create_app(token=token, port=port, home=home, projects_dir=projects_dir)
    except AccessError as error:
        sock.close()
        log.error("Praxora did not start: %s", error)
        return 1
    serving = Serving(app, sock).start()
    link = browser_link(port, token)
    try:
        window(link, title=TITLE, menu=window_menu(link, clipboard))
    finally:
        serving.stop()
        projects.stop_clone(app.state.launch.opened)
    return 0


def quiet_window_log() -> None:
    """Keep pywebview's logger at INFO or above: at DEBUG, which `PYWEBVIEW_LOG=debug` turns on, it logs the
    address it loads, the token included (code review v0.5 #7)."""
    logger = logging.getLogger("pywebview")
    if logger.getEffectiveLevel() < logging.INFO:
        logger.setLevel(logging.INFO)


def open_webview(url: str, *, title: str, menu: Sequence[MenuItem]) -> None:
    """The real window: pywebview on the address, with the menu; returns when the window is closed."""
    import webview  # the window's library, loaded only by the real process
    from webview.menu import Menu, MenuAction

    quiet_window_log()

    webview.create_window(title, url, width=SIZE[0], height=SIZE[1], min_size=(760, 520))
    webview.start(menu=[Menu(title, [MenuAction(item.title, item.action) for item in menu])])


def system_clipboard(text: str) -> None:
    """Put `text` on the system's clipboard, through standard input, so it is in no argv."""
    for command in (["pbcopy"], ["wl-copy"], ["xclip", "-selection", "clipboard"]):
        if shutil.which(command[0]):
            subprocess.run(command, input=text, text=True, check=False)
            return
    log.warning("Copy browser link found no clipboard command (pbcopy, wl-copy or xclip).")


def main(argv: Sequence[str] | None = None) -> int:
    """`praxora`: start the server and open the window."""
    del argv  # no options yet
    return run(window=open_webview, clipboard=system_clipboard)


if __name__ == "__main__":
    sys.exit(main())
