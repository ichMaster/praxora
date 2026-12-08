"""The server's state behind each handoff screen of the project list and the window, with the mocks' data.

The design checks render those screens from the server (ROADMAP §v0.5 DoD), so each is a state of a live
server (`tests.conftest.LiveServer`): the projects folder with the mocks' repositories and branches, an
empty or a missing folder, an answer held or failed, a clone the page asks for, or the project open; from
v0.6 the chat of the open project (PRAX-023): a new session, its socket held (Loading), or a session that
cannot start, through the server's fake Agent SDK client (`LiveServer.fake`) and a prompt the page sends.
`design_state` (`tests/page/conftest.py`) puts `live_server` into one before a screen is loaded, and
`tests.design.report` its own server, both through `load`, so the drift test and the report render the
same page. `tests/design/screens.py` names each screen's state.

The test's projects folder is a temporary one; its answers name it as the mocks' `/Users/ada/Projects`
(`Control.alias`), so the page shows the mocks' paths. Everything else the page shows comes from the server
and git: the list, the branches, the errors (git's own output, which the mock writes as GitHub's, is the one
failed answer), and the open project.
"""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import urllib.request
import weakref
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from playwright.sync_api import Page

from tests.conftest import LiveServer, make_repo, run_git

#: The mocks' projects folder, written in place of the test's temporary one in the server's answers.
SHOWN_DIR = "/Users/ada/Projects"

#: The mocks' repositories (PraxoraProjects.dc.html): each name and its branch; `None` is a detached HEAD.
PROJECTS: tuple[tuple[str, str | None], ...] = (
    ("stoa", "main"),
    ("praxora", "trial/v0.7"),
    ("lumen-docs", "main"),
    ("kiln", "develop"),
    ("atlas-cli", None),
    ("field-notes", "main"),
)

CLONE = "POST /api/projects/clone"
LIST = "GET /api/projects"
CHAT_SOCKET = "WS /ws/chat"

#: The message the Error state sends; its session cannot start (the fake's `no_cli`, 02-chat-14's words).
CHAT_PROMPT = "Run the server tests."

#: The mock's git output for a repository that does not exist on GitHub (01-projects-05).
GIT_NOT_FOUND = (
    "remote: Repository not found.\n"
    "fatal: repository 'https://github.com/hollis-dev/ember-private/' not found"
)
#: The mock's reason for a list that failed (01-projects-09).
PERMISSION = "PermissionError: [Errno 13] Permission denied: '/Users/ada/Projects'"


def shown(view: str, panel: str = "projects") -> str:
    """The page's condition for the panel `panel` (by default the project list) in `view`."""
    return f"() => !!document.querySelector('.px-panel-host[data-panel=\"{panel}\"][data-view=\"{view}\"]')"


@dataclass(frozen=True)
class State:
    name: str
    folder: str  # "list" (the mocks' repositories), "empty" or "missing"
    ready: str  # a function the page runs: true once it shows the state
    hold: tuple[str, ...] = ()  # routes whose answers wait
    fail: tuple[tuple[str, int, str, str], ...] = ()  # (route, status, code, message)
    clone: str = ""  # a URL typed into Add from GitHub and cloned once the page has loaded
    open: str = ""  # the project open before the page loads
    settle: bool = True  # False: an answer is held, so the page never settles
    answered: tuple[int, ...] = ()  # the error statuses the page is answered with, which the browser logs
    script: str = ""  # the fake Agent SDK client's script for the chat's next session
    prompt: str = ""  # a message typed into the chat's prompt box and sent once the page has loaded

    def expected(self, error: str) -> bool:
        """Whether `error`, a console line the page's load collected, is the browser's log of an error answer
        this state gives by design."""
        return any(f"the server responded with a status of {status} " in error for status in self.answered)


STATES: dict[str, State] = {
    s.name: s
    for s in (
        State("list", "list", shown("list")),
        State("cloning", "list", shown("cloning"), hold=(CLONE,), clone="https://github.com/hollis-dev/ember"),
        State("err-url", "list", shown("err-url"), clone="gitlab.com/hollis-dev/ember", answered=(400,)),
        State(
            "err-exists",
            "list",
            shown("err-exists"),
            clone="https://github.com/hollis-dev/stoa",
            answered=(409,),
        ),
        State(
            "err-git",
            "list",
            shown("err-git"),
            fail=((CLONE, 502, "git_failed", GIT_NOT_FOUND),),
            clone="https://github.com/hollis-dev/ember-private",
            answered=(502,),
        ),
        State("empty", "empty", shown("empty")),
        State("missing", "missing", shown("missing")),
        State("loading", "list", shown("loading"), hold=(LIST,), settle=False),
        State("error", "list", shown("error"), fail=((LIST, 500, "internal", PERMISSION),), answered=(500,)),
        State(
            "open",
            "list",
            "() => !!(PX.state.project && PX.state.project.name === 'stoa')",
            open="stoa",
        ),
        State("chat-empty", "list", shown("empty", "chat"), open="stoa"),
        State("chat-loading", "list", shown("loading", "chat"), hold=(CHAT_SOCKET,), open="stoa"),
        State("chat-error", "list", shown("error", "chat"), open="stoa", script="no_cli", prompt=CHAT_PROMPT),
    )
}


# ── the server ───────────────────────────────────────────────────────────────────────────────────────


# The folder state each server's projects folder was last built in, so a run of list states builds the
# repositories once.
_built: weakref.WeakKeyDictionary[Any, str] = weakref.WeakKeyDictionary()


def build(projects: Path, folder: str) -> None:
    """The projects folder: the mocks' repositories (`list`), none (`empty`), or no folder (`missing`)."""
    shutil.rmtree(projects, ignore_errors=True)
    if folder == "missing":
        return
    projects.mkdir(parents=True)
    if folder == "empty":
        return
    for name, branch in PROJECTS:
        path = make_repo(projects / name)
        if branch is None:
            run_git(path, "switch", "--quiet", "--detach")
        elif branch != "main":
            run_git(path, "switch", "--quiet", "--create", branch)


def reset(server: LiveServer) -> None:
    """Back to a new launch: no answer held (a held one is refused, so a held clone never runs git), none
    failing, no alias, no chat (its socket closed, its messages gone, no script waiting), no project open; the
    projects folder is left as it is."""
    control = server.control
    control.refuse()
    control.heal()
    control.unalias()
    launch = server.app.state.launch
    chat = launch.chats.chat
    if chat is not None and chat.loop.is_running():
        asyncio.run_coroutine_threadsafe(launch.chats.close(), chat.loop).result(10)
    launch.chats.chat = None
    if server.fake is not None:
        server.fake.release()
        with server.fake.lock:
            server.fake.queued.clear()
    opened = launch.opened
    with opened.lock:
        opened.name = opened.root = None


def apply(server: LiveServer, name: str) -> State | None:
    """Put `server` into the state `name` ("" for none: a new launch with no projects folder)."""
    state = STATES[name] if name else None
    reset(server)
    folder = state.folder if state else "missing"
    if _built.get(server.control) != folder:
        build(server.projects_dir, folder)
        _built[server.control] = folder
    if state is None:
        return None
    for real in {str(server.projects_dir), str(server.projects_dir.resolve())}:
        server.control.alias(real, SHOWN_DIR)
    for route in state.hold:
        server.control.hold(route)
    for route, status, code, message in state.fail:
        server.control.fail(route, status, code, message)
    if state.script:
        assert server.fake is not None, f"the state {name} needs a server with the fake Agent SDK client"
        server.fake.script(state.script)
    if state.open:
        post(server, "/api/projects/open", {"name": state.open, "confirm": False})
    return state


def post(server: LiveServer, path: str, body: dict) -> Any:
    req = urllib.request.Request(
        server.url + path,
        data=json.dumps(body).encode(),
        headers={**server.auth(), "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=10) as res:
        return json.loads(res.read())


# ── the page ─────────────────────────────────────────────────────────────────────────────────────────


def finish(page: Page, state: State) -> None:
    """The state's steps once the page has loaded: the clone it asks for, the message it sends; then wait
    until the page shows it. The pointer leaves the controls, so no hover is drawn."""
    if state.clone:
        page.wait_for_function(shown("list"))
        page.fill(".px-projects-url", state.clone)
        page.click(".px-projects-clone")
    if state.prompt:
        page.wait_for_function(shown("empty", "chat"))
        page.fill(".px-chat-textarea", state.prompt)
        page.click(".px-chat-send")
    page.mouse.move(0, 0)
    page.wait_for_function(state.ready, timeout=10000)


def load(server: LiveServer, page: Page, name: str, query: str, open_page: Callable[..., Any]) -> Any:
    """Put `server` into the state `name`, load the page with `query` through `open_page(query, settle=…)`,
    and take the state's steps on it. Returns what `open_page` returned. The page leaves the server first, so
    an answer the last state held ends with no page waiting for it."""
    if page.url.startswith(server.url):
        page.goto("about:blank")
    state = apply(server, name)
    loaded = open_page(query, settle=state.settle if state else True)
    if state is not None:
        finish(page, state)
    return loaded


# ── outside pytest ───────────────────────────────────────────────────────────────────────────────────


@contextmanager
def offline_git(home: Path) -> Iterator[None]:
    """git without the owner's configuration and with GitHub mapped to a folder that holds nothing, while the
    report serves the page: a clone that reached git would fail on the machine, never on the network. The
    environment is restored at the end."""
    names = ("GIT_CONFIG_GLOBAL", "GIT_CONFIG_NOSYSTEM")
    before = {n: os.environ.get(n) for n in names}
    config = home / ".gitconfig"
    nowhere = home / "github"
    nowhere.mkdir(exist_ok=True)
    config.write_text(
        f'[url "{nowhere}/"]\n\tinsteadOf = https://github.com/\n\tinsteadOf = git@github.com:\n'
    )
    os.environ["GIT_CONFIG_GLOBAL"] = str(config)
    os.environ["GIT_CONFIG_NOSYSTEM"] = "1"
    try:
        yield
    finally:
        for n, v in before.items():
            if v is None:
                os.environ.pop(n, None)
            else:
                os.environ[n] = v
