"""The projects folder, the clone and the open project (CONTRACTS.md §HTTP routes, v0.5; ACCESS.md).

- `GET /api/projects`: each subfolder of the projects folder that is a git repository or a linked worktree (a
  `.git` folder or a `.git` file), by name, with its current branch (`null` on a detached HEAD).
- `POST /api/projects/clone`: a GitHub URL, HTTPS or SSH, cloned with the owner's own git credentials into a
  new subfolder named after the repository; the projects folder is created when it is missing. The URL is
  checked before git sees it, and passed after `--` in an argument list, never through a shell. git clones
  into a hidden folder (`CLONE_PREFIX`), which the list never shows and `open` never opens, and the folder
  takes the repository's name only when the clone has succeeded (code review v0.5 #1).
- `POST /api/projects/open`: opens a project in this window, once (v0); `GET /api/project` then describes it.
- `NoProject`: until a project is open, every route and socket other than `WITHOUT_PROJECT` answers
  `no_project`. It is a rule by route, so the routes of later phases inherit it without a check of their own.

The decisions are pure functions over plain data (`repository_name`, `project_name`, `parse_branch`,
`parse_head`, `clone_command`); git runs through `git`, with an argument list.
"""

from __future__ import annotations

import contextlib
import json
import os
import re
import secrets
import shutil
import signal
import subprocess
import threading
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.routing import Match, Route, WebSocketRoute
from starlette.types import ASGIApp, Receive, Scope, Send

from app.server.access import Access
from app.server.auth import SUBPROTOCOL, guarded
from app.server.errors import ApiError, error_response

LIST_ROUTE = "GET /api/projects"
CLONE_ROUTE = "POST /api/projects/clone"
OPEN_ROUTE = "POST /api/projects/open"
PROJECT_ROUTE = "GET /api/project"

#: The routes that answer before a project is open (CONTRACTS.md §Conventions, `no_project`).
WITHOUT_PROJECT = frozenset(
    {LIST_ROUTE, CLONE_ROUTE, OPEN_ROUTE, "GET /api/settings", "PUT /api/settings"}
)

#: git's variables that name a repository or its parts; a git the server runs never inherits them, so it
#: works on the folder it is given and no other.
GIT_LOCATION = (
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_COMMON_DIR",
    "GIT_OBJECT_DIRECTORY",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_NAMESPACE",
    "GIT_PREFIX",
)

#: How long a read-only git command may take.
READ_TIMEOUT_S = 30

#: The longest part of git's output a `git_failed` message carries.
MAX_GIT_OUTPUT = 4000

#: An owner on GitHub: letters, digits and single hyphens, at most 39 characters.
OWNER = r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})"
#: A repository on GitHub: letters, digits, `.`, `_` and `-`, at most 100 characters.
REPO = r"[A-Za-z0-9._-]{1,100}?"
GITHUB_URLS = (
    re.compile(rf"https://github\.com/(?P<owner>{OWNER})/(?P<repo>{REPO})(?:\.git)?/?"),
    re.compile(rf"git@github\.com:(?P<owner>{OWNER})/(?P<repo>{REPO})(?:\.git)?"),
)
#: The hidden folder of the projects folder a clone runs in, until it takes the repository's name.
CLONE_PREFIX = ".praxora-clone-"

NOT_GITHUB = (
    "That isn't a GitHub repository URL. Use https://github.com/owner/repository or "
    "git@github.com:owner/repository.git."
)


# ── The decisions, over plain data ─────────────────────────────────────────────────────────────────────


def repository_name(url: object) -> str:
    """The folder a clone of `url` takes: the repository's name. `bad_request` for anything but a GitHub URL
    of one repository: another host, a user or a port in the URL, a `file://`, `ext::` or local path, a URL
    that starts with `-`."""
    if not isinstance(url, str) or not url.strip():
        raise ApiError("bad_request", "The clone needs the repository's URL.")
    text = url.strip()
    if text.startswith("-"):
        raise ApiError("bad_request", "A repository URL never starts with '-'.")
    for pattern in GITHUB_URLS:
        match = pattern.fullmatch(text)
        if match is not None:
            name = match.group("repo")
            if name.lower().removesuffix(".git") in ("", ".", "..") or name.lower() == ".git":
                break
            return name
    raise ApiError("bad_request", NOT_GITHUB)


def project_name(name: object) -> str:
    """A project's name as `open` takes it: one folder name of the projects folder, or `bad_request`."""
    if not isinstance(name, str) or not name:
        raise ApiError("bad_request", "Open needs the project's name.")
    if name in (".", "..") or "/" in name or "\\" in name or "\x00" in name:
        raise ApiError("bad_request", "A project's name is one folder of the projects folder.")
    return name


def is_project(path: Path) -> bool:
    """Whether `path` is a project: a folder with a `.git` folder (a repository) or a `.git` file (a linked
    worktree). A bare repository, a plain folder and a file are not."""
    try:
        return path.is_dir() and ((path / ".git").is_dir() or (path / ".git").is_file())
    except OSError:
        return False


def parse_branch(returncode: int, stdout: str) -> str | None:
    """The branch `git symbolic-ref --quiet --short HEAD` printed, or None on a detached HEAD (exit 1) or
    when git could not say."""
    name = stdout.strip()
    return name if returncode == 0 and name else None


def parse_head(returncode: int, stdout: str) -> str | None:
    """The commit `git rev-parse --verify --quiet HEAD` printed, or None in a repository with no commit."""
    sha = stdout.strip()
    return sha if returncode == 0 and re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", sha) else None


def clone_command(url: str, target: Path) -> list[str]:
    """The clone as an argument list: the URL after `--`, so git never reads it as an option."""
    return ["git", "clone", "--quiet", "--", url, str(target)]


def git_failure(stderr: str, returncode: int) -> str:
    """The `git_failed` message: git's own output, its last part when it is long."""
    text = stderr.strip()
    if not text:
        return f"git exited with code {returncode}."
    return text if len(text) <= MAX_GIT_OUTPUT else "…" + text[-MAX_GIT_OUTPUT:]


# ── git ──────────────────────────────────────────────────────────────────────────────────────────────


def git_env() -> dict[str, str]:
    """The environment of a git the server runs: the owner's own, credentials included, without the
    variables that would aim git at another repository, and with no terminal prompt (the server has none)."""
    env = {name: value for name, value in os.environ.items() if name not in GIT_LOCATION}
    env["GIT_TERMINAL_PROMPT"] = "0"
    return env


def git(
    args: Sequence[str], cwd: Path, *, timeout: float | None = READ_TIMEOUT_S
) -> subprocess.CompletedProcess[str]:
    """Run one git command in `cwd`, an argument list and no shell; never raises on git's own failure.

    git runs in a session of its own, without the terminal Praxora may have been started from: ssh, which
    asks for a passphrase or a host key on the terminal rather than on its input, then fails at once instead
    of waiting on a question the window never shows (code review v0.5 #3)."""
    return subprocess.run(
        list(args),
        cwd=cwd,
        env=git_env(),
        stdin=subprocess.DEVNULL,
        start_new_session=True,
        capture_output=True,
        text=True,
        errors="replace",
        timeout=timeout,
        check=False,
    )


def branch_of(root: Path) -> str | None:
    try:
        done = git(["git", "symbolic-ref", "--quiet", "--short", "HEAD"], root)
    except (OSError, subprocess.SubprocessError):
        return None
    return parse_branch(done.returncode, done.stdout)


def head_of(root: Path) -> str | None:
    try:
        done = git(["git", "rev-parse", "--verify", "--quiet", "HEAD"], root)
    except (OSError, subprocess.SubprocessError):
        return None
    return parse_head(done.returncode, done.stdout)


def listing(folder: Path) -> list[dict[str, str | None]]:
    """The projects of `folder`, by name, each with its current branch."""
    try:
        names = sorted(entry.name for entry in os.scandir(folder))
    except OSError:
        return []
    return [
        {"name": name, "branch": branch_of(folder / name)}
        for name in names
        if not name.startswith(CLONE_PREFIX) and is_project(folder / name)
    ]


# ── The open project ─────────────────────────────────────────────────────────────────────────────────


@dataclass
class Opened:
    """The project this window has open: none until `POST /api/projects/open`, then the same one for the
    window's whole life (v0). `lock` keeps two opens, or two clones, from running at once. While a clone
    runs, `clone_process` is its git and `clone_folder` the hidden folder it clones into, so `stop_clone`
    can stop it when the window closes."""

    name: str | None = None
    root: Path | None = None
    lock: threading.Lock = field(default_factory=threading.Lock, repr=False)
    cloning: threading.Lock = field(default_factory=threading.Lock, repr=False)
    clone_process: subprocess.Popen[str] | None = field(default=None, repr=False)
    clone_folder: Path | None = field(default=None, repr=False)


def describe(opened: Opened) -> dict[str, Any]:
    """`GET /api/project`: the open project's name, root, current branch and HEAD."""
    root = opened.root
    if root is None:
        raise ApiError("no_project", "No project is open in this window yet.")
    return {
        "name": opened.name,
        "root": str(root),
        "branch": branch_of(root),
        "head": head_of(root),
        "environment": None,
    }


async def json_object(request: Request) -> dict[str, Any]:
    try:
        body = json.loads(await request.body())
    except ValueError as error:
        raise ApiError("bad_request", "The request's body is a JSON object.") from error
    if not isinstance(body, dict):
        raise ApiError("bad_request", "The request's body is a JSON object.")
    return body


def add_routes(app: FastAPI, projects_dir: Path, opened: Opened, access: Access) -> None:
    """Add the four projects routes to `app` itself, where the access table's check sees them."""

    @app.get("/api/projects")
    def get_projects() -> dict[str, Any]:
        exists = projects_dir.is_dir()
        return {
            "projects_dir": str(projects_dir),
            "exists": exists,
            "environment": None,
            "open": opened.name,
            "projects": listing(projects_dir) if exists else [],
        }

    @app.post("/api/projects/clone", status_code=201)
    async def post_clone(request: Request) -> dict[str, Any]:
        body = await json_object(request)
        url = body.get("url")
        name = repository_name(url)
        return await run_in_thread(clone, projects_dir, str(url).strip(), name, opened, access)

    @app.post("/api/projects/open")
    async def post_open(request: Request) -> dict[str, Any]:
        body = await json_object(request)
        name = project_name(body.get("name"))
        confirm = body.get("confirm", False)
        if not isinstance(confirm, bool):
            raise ApiError("bad_request", "confirm is true or false.")
        return await run_in_thread(open_project, projects_dir, name, opened)

    @app.get("/api/project")
    def get_project() -> dict[str, Any]:
        return describe(opened)


async def run_in_thread(function: Any, *args: Any) -> Any:
    """Run a blocking step (git, the file system) off the event loop."""
    from starlette.concurrency import run_in_threadpool

    return await run_in_threadpool(function, *args)


def taken(target: Path) -> ApiError | None:
    """`exists` when something is at `target` already."""
    if target.exists() or target.is_symlink():
        return ApiError(
            "exists", f"{target} already exists. Move or rename that folder to clone this repository."
        )
    return None


def clone(projects_dir: Path, url: str, name: str, opened: Opened, access: Access) -> dict[str, Any]:
    """Clone `url` into `projects_dir/name`. One clone at a time; a folder that exists is `exists`. git
    clones into a hidden folder of its own, which takes the name only once the clone has succeeded, so the
    list never shows a clone in progress, and a failed clone removes only the folder it made."""
    target = projects_dir / name
    with opened.cloning:
        if (refusal := taken(target)) is not None:
            raise refusal
        if not projects_dir.is_dir():
            try:
                access.make_dir(CLONE_ROUTE, projects_dir)
            except OSError as error:  # a file there, or a folder Praxora may not make (code review v0.5 #6)
                why = f"The projects folder {projects_dir} cannot be made: {error.strerror or error}."
                raise ApiError("bad_request", why) from error
        access.check(CLONE_ROUTE, target)
        work = access.check(CLONE_ROUTE, projects_dir / (CLONE_PREFIX + secrets.token_hex(8)))
        opened.clone_folder = work
        try:
            try:
                done = clone_in(clone_command(url, work), projects_dir, opened)
            except (OSError, subprocess.SubprocessError) as error:
                remove(work)
                raise ApiError("git_failed", f"git could not run: {error}") from error
            if done.returncode != 0:
                remove(work)
                raise ApiError("git_failed", git_failure(done.stderr, done.returncode))
            if (refusal := taken(target)) is not None:
                remove(work)
                raise refusal
            os.rename(work, target)
        finally:
            opened.clone_folder = None
    return {"name": name, "branch": branch_of(target)}


def clone_in(command: Sequence[str], cwd: Path, opened: Opened) -> subprocess.CompletedProcess[str]:
    """Run the clone's git as `git` runs any (an argument list, no shell, a session of its own), kept on
    `opened` while it runs, so `stop_clone` can stop it and every process it started."""
    process = subprocess.Popen(
        list(command),
        cwd=cwd,
        env=git_env(),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        errors="replace",
        start_new_session=True,
    )
    opened.clone_process = process
    try:
        stdout, stderr = process.communicate()
    finally:
        opened.clone_process = None
    return subprocess.CompletedProcess(process.args, process.returncode, stdout, stderr)


def stop_clone(opened: Opened, timeout: float = 5.0) -> None:
    """Stop the clone that is running, if any, when the window closes: its git and the processes git started
    (ssh, the transport helpers), then the hidden folder it cloned into (code review v0.5 #2)."""
    process, folder = opened.clone_process, opened.clone_folder
    if process is not None:
        with contextlib.suppress(ProcessLookupError, PermissionError):
            os.killpg(process.pid, signal.SIGTERM)
        try:
            process.wait(timeout)
        except subprocess.TimeoutExpired:
            with contextlib.suppress(ProcessLookupError, PermissionError):
                os.killpg(process.pid, signal.SIGKILL)
            process.wait()
    if folder is not None:
        remove(folder)


def remove(folder: Path) -> None:
    """Remove the hidden folder a clone made, after it failed or was stopped."""
    if folder.is_dir() and not folder.is_symlink():
        shutil.rmtree(folder, ignore_errors=True)


def open_project(projects_dir: Path, name: str, opened: Opened) -> dict[str, Any]:
    """Open `name` in this window. A second open is `project_open` (v0); a name that is not a project of the
    folder is `not_found`."""
    with opened.lock:
        if opened.root is not None:
            raise ApiError(
                "project_open", f"This window already has {opened.name} open; start Praxora again."
            )
        root = Path(os.path.abspath(projects_dir / name))
        if name.startswith(CLONE_PREFIX) or not is_project(root):
            raise ApiError(
                "not_found", f"{name} is not a project of the projects folder; it may have been removed."
            )
        opened.name, opened.root = name, root
    return describe(opened)


# ── The rule until a project is open ─────────────────────────────────────────────────────────────────


def route_name(routes: Sequence[Any], scope: Scope) -> str | None:
    """The access-table name of the route `scope` reaches (`GET /api/project`, `WS /ws/chat`), or None when
    it reaches none of the application's own `/api/*` routes and sockets."""
    for route in routes:
        if isinstance(route, WebSocketRoute) and scope["type"] == "websocket":
            if route.matches(scope)[0] == Match.FULL:
                return f"WS {route.path}"
        elif isinstance(route, Route) and scope["type"] == "http" and guarded(route.path):
            if route.matches(scope)[0] == Match.FULL:
                method = "GET" if scope["method"] == "HEAD" else scope["method"]
                return f"{method} {route.path}"
    return None


class NoProject:
    """Answers `no_project` to every route and socket outside `WITHOUT_PROJECT` while no project is open: a
    request with the error body; a socket accepted, sent one `error` and closed with 1008 (CONTRACTS.md
    §Conventions, Sockets). It runs after `auth.Guard`, so a request without the token is `unauthorized`
    first."""

    def __init__(self, app: ASGIApp, *, routes: Sequence[Any], opened: Opened) -> None:
        self.app = app
        self.routes = routes
        self.opened = opened

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] not in ("http", "websocket") or self.opened.root is not None:
            await self.app(scope, receive, send)
            return
        name = route_name(self.routes, scope)
        if name is None or name in WITHOUT_PROJECT:
            await self.app(scope, receive, send)
            return
        message = "No project is open in this window yet; open one from the project list."
        if scope["type"] == "http":
            response: JSONResponse = error_response("no_project", message)
            await response(scope, receive, send)
            return
        await receive()
        await send({"type": "websocket.accept", "subprotocol": SUBPROTOCOL})
        error = {"type": "error", "code": "no_project", "message": message}
        await send({"type": "websocket.send", "text": json.dumps(error)})
        await send({"type": "websocket.close", "code": 1008})
