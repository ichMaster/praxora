"""Shared fixtures for every test (specification/TESTING.md).

- `isolated_home` (autouse): HOME points at a temporary folder, so no test reads or writes the real
  `~/.praxora`, the real projects folder or the user's git configuration; git's location variables are
  cleared, so no git command in a test reaches another repository; the run monitor's runs folder
  (`PRAXORA_RUNS_DIR`) is a temporary folder, so no test, and no hook a test runs, writes `tracking/runs/`.
- `git`: runs git with an argument list, a fixed identity and no global or system configuration.
- `git_repo`: a temporary repository with a commit on `main`, a second branch and an annotated tag.
- `projects_dir`: a factory for a temporary projects folder holding the repositories, linked worktrees and
  plain folders a test asks for.
- `github_remote` (v0.5): a local bare repository standing in for GitHub, with git's global configuration
  mapping `https://github.com/` and `git@github.com:` to its folder, so no clone reaches the network.
- `hostile_repo` (v0.5): a repository in the projects folder whose names, content and history hold the
  hostile strings of `tests/hostile.py`.
- `slow_clone` (v0.5): the server's clone runs a stand-in for `git clone` that makes its folder and `.git`,
  says so, and waits until the test lets it fail: the test acts while a clone runs.
- `runs_dir` (v0.4): the run monitor's temporary runs folder, which `isolated_home` set for the test.
- `run_log` (v0.4): a run in that folder (`tests.tracking.conftest.RunLog`), for the tracking and the page
  tests.
- `server` (v0.5): the server's application for a temporary projects folder and the isolated home, with a
  fixed test token and port, and two `TestClient`s: `client` sends the token, `bare` does not.
- `live_server` (v0.5): the same application served by uvicorn on `127.0.0.1` at port 0, in a thread, with
  the test's controls (`hold`, `release`, `refuse`, `fail`, `heal`, `alias`, `stop`, `start`) in front of it;
  `serve()` makes one outside a test too (the design report). From v0.6 `hold("WS /ws/chat")` holds the chat
  socket's handshake, and `drop_chat()` closes the chat socket from the server's side while the server keeps
  running; `fake` is the test's `FakeSDK`, when it uses one.
- `fake_sdk` (v0.6): the fake Agent SDK client of `tests/fakes/sdk.py` (`FakeSDK`): `script(name, …)`,
  `hold(point)`, `release(point)`, `wait(point)`, and what the clients recorded (`clients`, `queries`,
  `options`, `env`; from v0.7 `permissions()`, each call of the tool-approval callback with its result, and
  `modes()`). `server` and `live_server` take its factory when the test uses it; without it their factory
  refuses to make a client (`no_client`), so no test starts the real `claude` CLI. `server.chat()` opens
  `WS /ws/chat` with the token's subprotocols (`ChatSocket`).

Tests run in several worktrees at once (execute-issues): temporary folders and port 0 only.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import os
import subprocess
import sys
import threading
import time
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pytest

from tests.fakes.sdk import FakeSDK
from tests.tracking.conftest import RunLog
from tracking.tracker import paths
from tracking.tracker.paths import RUNS_DIR_ENV

GIT_NAME = "Praxora Tests"
GIT_EMAIL = "tests@praxora.invalid"

# The variables git reads to find a repository, or to take configuration from the environment. git exports
# GIT_DIR (and in a pre-commit hook GIT_INDEX_FILE) to every hook it runs; left set in a test, they aim git at
# that repository instead of the test's temporary one (code review v0.2 #1).
GIT_LOCATION = (
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_COMMON_DIR",
    "GIT_OBJECT_DIRECTORY",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_NAMESPACE",
    "GIT_PREFIX",
    "GIT_CONFIG",
    "GIT_CONFIG_PARAMETERS",
    "GIT_CONFIG_COUNT",
)


class GitError(subprocess.CalledProcessError):
    """A git command a test ran failed. Its message holds the folder and git's own error output."""

    def __init__(self, done: subprocess.CompletedProcess[str], cwd: Path) -> None:
        super().__init__(done.returncode, done.args, done.stdout, done.stderr)
        self.cwd = cwd

    def __str__(self) -> str:
        return f"{super().__str__()} in {self.cwd}: {(self.stderr or '').strip()}"


def run_git(cwd: Path, *args: str) -> str:
    """Run one git command in `cwd` and return its stdout; on failure raise `GitError` with git's message."""
    env = {
        **{name: value for name, value in os.environ.items() if name not in GIT_LOCATION},
        "GIT_AUTHOR_NAME": GIT_NAME,
        "GIT_AUTHOR_EMAIL": GIT_EMAIL,
        "GIT_COMMITTER_NAME": GIT_NAME,
        "GIT_COMMITTER_EMAIL": GIT_EMAIL,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_TERMINAL_PROMPT": "0",
    }
    done = subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, text=True)
    if done.returncode != 0:
        raise GitError(done, cwd)
    return done.stdout.strip()


@pytest.fixture(autouse=True)
def isolated_home(tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Point HOME, git's global configuration and the runs folder at temporary folders; clear git's
    location variables."""
    home = tmp_path_factory.mktemp("home")
    monkeypatch.setenv(RUNS_DIR_ENV, str(tmp_path_factory.mktemp("runs")))
    for name in GIT_LOCATION:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(home / ".gitconfig"))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.delenv("XDG_CONFIG_HOME", raising=False)
    monkeypatch.delenv("CLAUDE_CONFIG_DIR", raising=False)
    return home


@pytest.fixture
def git() -> Callable[..., str]:
    """`git(cwd, *args)`: the same helper as `run_git`, for tests that need git directly."""
    return run_git


@dataclass(frozen=True)
class GitRepo:
    path: Path
    main_sha: str
    branch: str
    branch_sha: str
    tag: str


def make_repo(path: Path, *, files: dict[str, str] | None = None) -> Path:
    """Create a git repository at `path` with one commit on `main` holding `files`."""
    path.mkdir(parents=True, exist_ok=True)
    run_git(path, "init", "--quiet", "--initial-branch=main")
    for name, text in (files or {"README.md": f"# {path.name}\n"}).items():
        target = path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)
    run_git(path, "add", "--all")
    run_git(path, "commit", "--quiet", "--message", "Initial commit")
    return path


@pytest.fixture
def git_repo(tmp_path: Path) -> GitRepo:
    """A repository with a commit on `main`, the branch `feature` one commit ahead, and the tag `v0.1.0`."""
    path = make_repo(tmp_path / "repo", files={"README.md": "# repo\n", "src/app.py": "print('hello')\n"})
    main_sha = run_git(path, "rev-parse", "HEAD")
    run_git(path, "tag", "--annotate", "v0.1.0", "--message", "First release")
    run_git(path, "switch", "--quiet", "--create", "feature")
    (path / "src" / "feature.py").write_text("FEATURE = True\n")
    run_git(path, "add", "--all")
    run_git(path, "commit", "--quiet", "--message", "Add the feature")
    branch_sha = run_git(path, "rev-parse", "HEAD")
    run_git(path, "switch", "--quiet", "main")
    return GitRepo(path=path, main_sha=main_sha, branch="feature", branch_sha=branch_sha, tag="v0.1.0")


@pytest.fixture
def projects_dir(tmp_path: Path) -> Callable[..., Path]:
    """`projects_dir(repos=("stoa",), plain=(), worktrees={}, detached=())`: a temporary projects folder,
    `tmp_path / "projects"`, the one the `server` and `live_server` fixtures serve.

    Each name in `repos` becomes a git repository with one commit on `main`; each name in `plain` a folder
    that is not a repository; each `name: repository` of `worktrees` a linked worktree of that repository in
    the folder, on a new branch named `name`; each name in `detached` (a repository or a worktree) is left on
    a detached HEAD. Returns the folder's path.
    """

    def make(
        repos: Iterable[str] = ("stoa",),
        plain: Iterable[str] = (),
        worktrees: dict[str, str] | None = None,
        detached: Iterable[str] = (),
    ) -> Path:
        root = tmp_path / "projects"
        root.mkdir(exist_ok=True)
        for name in repos:
            make_repo(root / name)
        for name in plain:
            (root / name).mkdir()
            (root / name / "notes.txt").write_text("not a repository\n")
        for name, repository in (worktrees or {}).items():
            run_git(root / repository, "worktree", "add", "--quiet", "-b", name, str(root / name))
        for name in detached:
            run_git(root / name, "switch", "--quiet", "--detach")
        return root

    return make


@dataclass(frozen=True)
class GitHubRemote:
    """GitHub, as a local folder: `base` stands in for `https://github.com/` and `git@github.com:`, each
    repository a bare one at `base/<owner>/<name>.git`. `https` and `ssh` are the GitHub URLs of `path`, the
    first repository; `missing` names one that does not exist, so its clone fails (`git_failed`)."""

    base: Path
    owner: str
    name: str
    path: Path
    https: str
    ssh: str
    missing: str

    def add(self, name: str, *, owner: str | None = None, files: dict[str, str] | None = None) -> str:
        """Another repository on this GitHub, with one commit on `main`; returns its HTTPS URL."""
        owner = owner or self.owner
        work = self.base.parent / "github-work" / owner / name
        make_repo(work, files=files or {"README.md": f"# {name}\n"})
        bare = self.base / owner / f"{name}.git"
        bare.parent.mkdir(parents=True, exist_ok=True)
        run_git(work.parent, "clone", "--quiet", "--bare", str(work), str(bare))
        return f"https://github.com/{owner}/{name}.git"


@pytest.fixture
def github_remote(tmp_path: Path, isolated_home: Path) -> GitHubRemote:
    """A local bare repository for `https://github.com/praxora-tests/sample.git`: git's global configuration
    (the isolated one, `GIT_CONFIG_GLOBAL`) rewrites `https://github.com/` and `git@github.com:` to a
    temporary folder with `url.<folder>/.insteadOf`, so every GitHub URL a test or the server clones resolves
    there, and a repository not added there fails without a request leaving the machine."""
    base = tmp_path / "github"
    base.mkdir()
    global_config = Path(os.environ["GIT_CONFIG_GLOBAL"])
    assert global_config.is_relative_to(isolated_home), "the mapping must go into the test's own home"
    run_git(tmp_path, "config", "--global", "--add", f"url.{base}/.insteadOf", "https://github.com/")
    run_git(tmp_path, "config", "--global", "--add", f"url.{base}/.insteadOf", "git@github.com:")
    owner, name = "praxora-tests", "sample"
    remote = GitHubRemote(
        base=base,
        owner=owner,
        name=name,
        path=base / owner / f"{name}.git",
        https=f"https://github.com/{owner}/{name}.git",
        ssh=f"git@github.com:{owner}/{name}.git",
        missing=f"https://github.com/{owner}/no-such-repository.git",
    )
    remote.add(name, files={"README.md": "# sample\n", "src/app.py": "print('sample')\n"})
    return remote


@dataclass(frozen=True)
class HostileRepo:
    """A repository of the projects folder built from `tests/hostile.py`: its folder (`name`), a file named
    and filled with the strings, a Markdown README, a commit by `author` with the message `commit`, the
    checked-out branch `branch` and the annotated tag `tag`."""

    path: Path
    projects_dir: Path
    name: str
    branch: str
    tag: str
    commit: str
    author: str


@pytest.fixture
def hostile_repo(projects_dir: Callable[..., Path]) -> HostileRepo:
    """The hostile strings, where git and the file system accept them, in a repository of
    `tmp_path / "projects"` (the folder `server` and `live_server` serve)."""
    from tests import hostile

    root = projects_dir(repos=())
    path = root / hostile.NAME
    path.mkdir()
    run_git(path, "init", "--quiet", "--initial-branch=main")
    (path / hostile.NAME).write_text(hostile.CONTENT)
    (path / "README.md").write_text(hostile.MARKDOWN)
    run_git(path, "add", "--all")
    author = f"{hostile.AUTHOR} <mallory@praxora.invalid>"
    run_git(path, "commit", "--quiet", "--author", author, "--message", hostile.COMMIT)
    run_git(path, "switch", "--quiet", "--create", hostile.BRANCH)
    run_git(path, "tag", "--annotate", hostile.TAG, "--message", hostile.COMMIT)
    return HostileRepo(path, root, hostile.NAME, hostile.BRANCH, hostile.TAG, hostile.COMMIT, hostile.AUTHOR)


# A `git clone` that makes its folder and `.git`, writes its PID into `started`, waits until `release` exists
# (30 s at most), then fails as git would.
SLOW_CLONE = """
import os, pathlib, sys, time
target, started, release = map(pathlib.Path, sys.argv[1:4])
(target / ".git").mkdir(parents=True)
started.write_text(str(os.getpid()))
deadline = time.monotonic() + 30
while not release.exists() and time.monotonic() < deadline:
    time.sleep(0.02)
sys.stderr.write("fatal: the test stopped the clone")
sys.exit(128)
"""


@dataclass
class SlowClone:
    """The stand-in clone: `wait()` until it has started and get its PID, `release()` to let it fail."""

    started: Path
    released: Path

    def wait(self) -> int:
        deadline = time.monotonic() + 10
        while not (self.started.exists() and self.started.read_text()):
            assert time.monotonic() < deadline, "the clone never started"
            time.sleep(0.02)
        return int(self.started.read_text())

    def release(self) -> None:
        self.released.write_text("")


@pytest.fixture
def slow_clone(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[SlowClone]:
    """Every clone of the server's projects routes runs SLOW_CLONE instead of `git clone`."""
    from app.server import projects

    clone = SlowClone(tmp_path / "clone-started", tmp_path / "clone-released")
    files = [str(clone.started), str(clone.released)]
    monkeypatch.setattr(
        projects, "clone_command", lambda url, target: [sys.executable, "-c", SLOW_CLONE, str(target), *files]
    )
    yield clone
    clone.release()


@pytest.fixture
def runs_dir() -> Path:
    """The runs folder of this test: the temporary folder `isolated_home` put in `PRAXORA_RUNS_DIR`."""
    folder = Path(os.environ[RUNS_DIR_ENV])
    assert folder.resolve() != (paths.main_tree() / paths.RUNS_FOLDER).resolve()
    return folder


@pytest.fixture
def run_log(runs_dir: Path) -> RunLog:
    """A run in the test's runs folder, on a clock that moves thirty seconds at each event; `run_log(name)`
    copies a golden run instead."""
    return RunLog(runs_dir)


# ── The server (v0.5) ──────────────────────────────────────────────────────────────────────────────────

#: The `server` fixture's token: not a secret, and never a real launch's.
TEST_TOKEN = "praxora-test-token-0123456789abcdefghijklmnop"

#: The message of an answer `Control.fail` makes, unless the test gives one.
FAILED = "failed by the test"

#: The port in the `server` fixture's configuration. Nothing binds it: the TestClient calls the application
#: in the process, and sends `Host: 127.0.0.1:<this port>`.
TEST_PORT = 8765

#: How long the test servers wait for a client's first `system/init` (the `no_init` script), in seconds.
TEST_INIT_WAIT = 0.5


def no_client(_options: Any) -> Any:
    """The client factory of a test server without `fake_sdk`: no test starts the real `claude` CLI."""
    raise RuntimeError("a test server makes no Agent SDK client without the fake_sdk fixture")


def client_factory(request: pytest.FixtureRequest) -> Callable[[Any], Any]:
    """The fake's factory when the test uses `fake_sdk`, else `no_client`."""
    if "fake_sdk" in request.fixturenames:
        return request.getfixturevalue("fake_sdk").factory
    return no_client


@pytest.fixture
def fake_sdk() -> Iterator[FakeSDK]:
    """The fake Agent SDK client's factory and its controls (`tests/fakes/sdk.py`); every held reply is
    released at the end."""
    fake = FakeSDK()
    try:
        yield fake
    finally:
        fake.release()


class ChatSocket:
    """`WS /ws/chat` through the TestClient: `send` a message, `prompt` a text, `receive` the next message
    within a timeout, `receive_until` a type, `closed` the close code once the server closes it."""

    def __init__(self, session: Any) -> None:
        self.session = session

    def send(self, message: Any) -> None:
        self.session.send_text(json.dumps(message))

    def send_text(self, text: str) -> None:
        self.session.send_text(text)

    def prompt(self, text: str) -> None:
        self.send({"type": "prompt", "text": text})

    def frame(self, timeout: float = 5.0) -> dict[str, Any]:
        """The next ASGI message the server sent, within `timeout` seconds."""
        import anyio

        async def get() -> dict[str, Any]:
            with anyio.fail_after(timeout):
                return await self.session._send_rx.receive()

        return self.session.portal.call(get)

    def receive(self, timeout: float = 5.0) -> dict[str, Any]:
        """The next message the server sent, as JSON; `WebSocketDisconnect` when it closed the socket."""
        message = self.frame(timeout)
        self.session._raise_on_close(message)
        return json.loads(message["text"])

    def receive_until(self, kind: str, timeout: float = 5.0) -> list[dict[str, Any]]:
        """The messages up to the first of type `kind`, that one included."""
        received: list[dict[str, Any]] = []
        while not received or received[-1]["type"] != kind:
            received.append(self.receive(timeout))
        return received

    def closed(self, timeout: float = 5.0) -> tuple[int, str]:
        """The code and reason the server closed the socket with, skipping what it sent before."""
        while True:
            message = self.frame(timeout)
            if message["type"] == "websocket.close":
                return message.get("code", 1000), message.get("reason", "")


@dataclass
class Server:
    """The application of one launch, called in the process: `client` sends the token, `bare` sends none;
    both send `Host: 127.0.0.1:<port>`, so the `Host` check passes unless a test sets another."""

    app: Any
    token: str
    port: int
    home: Path
    projects_dir: Path
    client: Any
    bare: Any

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def auth(self) -> dict[str, str]:
        """The token's header, for a request built by hand."""
        return {"Authorization": f"Bearer {self.token}"}

    def open(self, name: str, *, confirm: bool = False) -> Any:
        """`POST /api/projects/open` (PRAX-018), with the token."""
        return self.client.post("/api/projects/open", json={"name": name, "confirm": confirm})

    def chat(self, *, subprotocols: list[str] | None = None, headers: dict[str, str] | None = None) -> Any:
        """Open `WS /ws/chat` with the token's subprotocols (or `subprotocols`): a context manager of a
        `ChatSocket`."""
        from contextlib import contextmanager

        protocols = ["praxora", self.token] if subprotocols is None else subprotocols

        @contextmanager
        def opened() -> Iterator[ChatSocket]:
            url, sent = self.socket_url("/ws/chat"), dict(headers or {})
            with self.client.websocket_connect(url, subprotocols=protocols, headers=sent) as session:
                yield ChatSocket(session)

        return opened()

    def socket_url(self, path: str) -> str:
        """A socket's address at the server's own `Host` (the TestClient would send `testserver`)."""
        return f"ws://127.0.0.1:{self.port}{path}"

    def sockets(self) -> list[str]:
        """Every socket of the application as its path, a path parameter filled with `x`."""
        import re

        from app.server.access import route_names

        names = sorted(name for name in route_names(self.app.routes) if name.startswith("WS "))
        return [re.sub(r"\{[^}]+\}", "x", name.removeprefix("WS ")) for name in names]

    def routes(self) -> list[tuple[str, str]]:
        """Every `/api/*` route of the application as `(method, path)`, a path parameter filled with `x`,
        so a contract test covers the routes of later phases without changing."""
        import re

        from app.server.access import route_names

        names = sorted(name for name in route_names(self.app.routes) if not name.startswith("WS "))
        pairs = (name.partition(" ") for name in names)
        return [(method, re.sub(r"\{[^}]+\}", "x", path)) for method, _, path in pairs]


@pytest.fixture
def server(tmp_path: Path, isolated_home: Path, request: pytest.FixtureRequest) -> Iterator[Server]:
    """The server's application for the projects folder `tmp_path / "projects"` (the one `projects_dir`
    makes) and the isolated home, with `TEST_TOKEN` and `TEST_PORT`, and the fake SDK client when the test
    uses `fake_sdk`."""
    from starlette.testclient import TestClient

    from app.server.app import create_app

    projects = tmp_path / "projects"
    app = create_app(
        token=TEST_TOKEN,
        port=TEST_PORT,
        home=isolated_home,
        projects_dir=projects,
        sdk_client=client_factory(request),
        init_wait=TEST_INIT_WAIT,
    )
    base = f"http://127.0.0.1:{TEST_PORT}"
    headers = {"Authorization": f"Bearer {TEST_TOKEN}"}
    with TestClient(app, base_url=base, headers=headers) as client, TestClient(app, base_url=base) as bare:
        yield Server(app, TEST_TOKEN, TEST_PORT, isolated_home, projects, client, bare)


@dataclass
class Held:
    """The requests of one held route: they wait until `passed` is set; `refused` answers them with an error
    instead of passing them on."""

    passed: threading.Event = field(default_factory=threading.Event)
    refused: bool = False


class Control:
    """The test's hand on a live server's answers, an ASGI application in front of the server's own.

    A route is a path (`/api/projects`) or a method and a path (`GET /api/projects`; a socket's method is
    `WS`: `WS /ws/chat`). `hold(route)` keeps its requests, or a socket's handshake, waiting until `release`
    passes them on to the server or `refuse` answers them with an error (a socket: its handshake refused);
    `fail(route, status, code, message)` answers them with that error at once, until `heal`. `alias(real,
    shown)` writes `shown` in place of `real` in every `/api/` answer, until `unalias`. None of them touches
    the server: they sit between it and the socket."""

    def __init__(self, app: Any) -> None:
        self.app = app
        self.held: dict[str, Held] = {}
        self.failing: dict[str, tuple[int, str, str]] = {}
        self.aliases: list[tuple[bytes, bytes]] = []
        self.lock = threading.Lock()

    def hold(self, route: str) -> None:
        with self.lock:
            self.held[route] = Held()

    def release(self, route: str | None = None, *, refused: bool = False) -> None:
        with self.lock:
            for key in [route] if route is not None else list(self.held):
                held = self.held.pop(key, None)
                if held is not None:
                    held.refused = refused
                    held.passed.set()

    def refuse(self, route: str | None = None) -> None:
        """End a hold with an error (`500 internal`, "refused by the test"): the held requests never reach the
        server, so a held clone never runs git."""
        self.release(route, refused=True)

    def fail(self, route: str, status: int = 500, code: str = "internal", message: str = FAILED) -> None:
        with self.lock:
            self.failing[route] = (status, code, message)

    def heal(self, route: str | None = None) -> None:
        with self.lock:
            if route is None:
                self.failing.clear()
            else:
                self.failing.pop(route, None)

    def alias(self, real: str, shown: str) -> None:
        with self.lock:
            self.aliases.append((real.encode(), shown.encode()))
            self.aliases.sort(key=lambda pair: -len(pair[0]))

    def unalias(self) -> None:
        with self.lock:
            self.aliases.clear()

    @staticmethod
    def matches(route: str, method: str, path: str) -> bool:
        wanted_method, _, wanted_path = route.rpartition(" ")
        return wanted_path == path and (not wanted_method or wanted_method == method)

    @staticmethod
    async def answer(send: Any, status: int, code: str, message: str) -> None:
        body = json.dumps({"error": {"code": code, "message": message}}).encode()
        length = str(len(body)).encode()
        headers = [(b"content-type", b"application/json"), (b"content-length", length)]
        await send({"type": "http.response.start", "status": status, "headers": headers})
        await send({"type": "http.response.body", "body": body})

    @staticmethod
    def rewriting(send: Any, aliases: list[tuple[bytes, bytes]]) -> Any:
        """`send`, with each answer's body gathered and its aliases written in before it goes out."""
        start: dict[str, Any] = {}
        chunks: list[bytes] = []

        async def wrapped(message: dict[str, Any]) -> None:
            if message["type"] == "http.response.start":
                start.update(message)
                return
            if message["type"] != "http.response.body" or not start:
                await send(message)
                return
            chunks.append(message.get("body", b""))
            if message.get("more_body"):
                return
            body = b"".join(chunks)
            for real, shown in aliases:
                body = body.replace(real, shown)
            headers = [(k, v) for k, v in start["headers"] if k.lower() != b"content-length"]
            headers.append((b"content-length", str(len(body)).encode()))
            await send({**start, "headers": headers})
            await send({"type": "http.response.body", "body": body})

        return wrapped

    async def __call__(self, scope: Any, receive: Any, send: Any) -> None:
        if scope["type"] == "http":
            method, path = scope["method"], scope["path"]
            with self.lock:
                failing = next((v for k, v in self.failing.items() if self.matches(k, method, path)), None)
                held = next((v for k, v in self.held.items() if self.matches(k, method, path)), None)
                aliases = list(self.aliases) if path.startswith("/api/") else []
            if failing is not None:
                await self.answer(send, *failing)
                return
            while held is not None and not held.passed.is_set():
                await asyncio.sleep(0.02)
            if held is not None and held.refused:
                await self.answer(send, 500, "internal", "refused by the test")
                return
            if aliases:
                send = self.rewriting(send, aliases)
        elif scope["type"] == "websocket":
            with self.lock:
                held = next((v for k, v in self.held.items() if self.matches(k, "WS", scope["path"])), None)
            while held is not None and not held.passed.is_set():
                await asyncio.sleep(0.02)
            if held is not None and held.refused:
                with contextlib.suppress(Exception):  # the page may have gone while its handshake waited
                    await send({"type": "websocket.close", "code": 1011})
                return
        await self.app(scope, receive, send)


@dataclass
class LiveServer:
    """A launch's server on `127.0.0.1`, at a port the system chose: `url` and `token` for the page,
    `link` the address the window opens; `hold`, `release`, `fail` and `heal` steer its answers, and `stop`
    and `start` take it down and bring it back on the same port."""

    url: str
    port: int
    token: str
    home: Path
    projects_dir: Path
    app: Any
    control: Control
    serving: Any = field(repr=False)
    fake: FakeSDK | None = None

    @property
    def link(self) -> str:
        return f"{self.url}/#{self.token}"

    def auth(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.token}"}

    def hold(self, route: str) -> None:
        self.control.hold(route)

    def release(self, route: str | None = None) -> None:
        self.control.release(route)

    def refuse(self, route: str | None = None) -> None:
        self.control.refuse(route)

    def fail(self, route: str, status: int = 500, code: str = "internal", message: str = FAILED) -> None:
        self.control.fail(route, status, code, message)

    def heal(self, route: str | None = None) -> None:
        self.control.heal(route)

    def drop_chat(self, code: int = 1011) -> None:
        """Close the open chat socket from the server's side, with `code`, while the server keeps running: the
        socket drops as a network fault drops it. The chat and its messages stay."""
        chat = self.app.state.launch.chats.chat
        connection = chat.connection if chat is not None else None
        if connection is None:
            raise AssertionError("no page has the chat socket open")
        closed = threading.Event()

        def close() -> None:
            connection.close(code)
            closed.set()

        chat.loop.call_soon_threadsafe(close)
        if not closed.wait(5):
            raise AssertionError("the server did not close the chat socket")

    @property
    def running(self) -> bool:
        return self.serving is not None

    def stop(self) -> None:
        """Stop serving: every request is refused until `start`. Held requests are released first."""
        self.control.release()
        if self.serving is not None:
            self.serving.stop()
            self.serving = None

    def start(self) -> None:
        """Serve again, on the same port and with the same token."""
        from app import main

        if self.serving is None:
            self.serving = main.Serving(self.control, main.bind(self.port)).start()


def serve(
    home: Path,
    projects: Path,
    sdk_client: Callable[[Any], Any] = no_client,
    *,
    fake: FakeSDK | None = None,
) -> LiveServer:
    """A launch's server on `127.0.0.1` at a port the system chose, for the projects folder `projects` and the
    home `home`, in a thread, with the test's controls in front of it; `stop()` it at the end. The
    `live_server` fixture and the design report (`tests.design.report`) serve the page through it. Its
    chat makes its clients with `sdk_client`, or with `fake`'s factory when `fake` is given (a `FakeSDK`,
    kept as the server's `fake`); by default it makes none."""
    if fake is not None:
        sdk_client = fake.factory
    from app import main
    from app.server import auth
    from app.server.app import create_app

    token = auth.new_token()
    sock = main.bind()
    port = sock.getsockname()[1]
    app = create_app(
        token=token,
        port=port,
        home=home,
        projects_dir=projects,
        sdk_client=sdk_client,
        init_wait=TEST_INIT_WAIT,
    )
    control = Control(app)
    serving = main.Serving(control, sock).start()
    return LiveServer(f"http://127.0.0.1:{port}", port, token, home, projects, app, control, serving, fake)


@pytest.fixture
def live_server(tmp_path: Path, isolated_home: Path, request: pytest.FixtureRequest) -> Iterator[LiveServer]:
    """The server of one launch on `127.0.0.1` at port 0, in a thread, for the projects folder
    `tmp_path / "projects"` and the isolated home, with the fake SDK client when the test uses `fake_sdk`
    (`live_server.fake`); stopped after the test."""
    fake = request.getfixturevalue("fake_sdk") if "fake_sdk" in request.fixturenames else None
    live = serve(isolated_home, tmp_path / "projects", client_factory(request), fake=fake)
    try:
        yield live
    finally:
        live.stop()
