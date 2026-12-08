"""The access table the server enforces (specification/ACCESS.md; `access.toml`, CONTRACTS.md §Files).

`load` reads `access.toml`: one `[[entry]]` per route and socket, with `name` (`GET /api/settings`, `WS
/ws/chat`), `since` (`v0.5`), `writes` (globs relative to the open project's root, or a place of Praxora's
own: `{projects_dir}`, `{projects_dir}/*`, `{settings_file}`, `{attachments_dir}/*`; `**` is anything) and
`git` (`none`, `read`, `clone` or `any`). `check_routes` makes the server refuse to start when one of its
`/api/*` routes or sockets has no entry. `Access` holds the one write function: a route writes only through
it, and it refuses a path the route's entry does not list.
"""

from __future__ import annotations

import os
import re
import tempfile
import tomllib
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

from starlette.routing import Mount, Route, WebSocketRoute

from app.server.auth import guarded

#: The table the server loads at start.
TABLE = Path(__file__).with_name("access.toml")

#: The git operations an entry may name, from none to every command.
GIT = ("none", "read", "clone", "any")

#: The places of Praxora's own a `writes` glob may start with, outside any project.
PLACES = ("projects_dir", "settings_file", "attachments_dir")

NAME = re.compile(r"(GET|POST|PUT|PATCH|DELETE|WS) /\S+")
SINCE = re.compile(r"v\d+\.\d+")


class AccessError(Exception):
    """The table is malformed, misses a route, or a write it does not list was attempted."""


@dataclass(frozen=True)
class Entry:
    name: str
    since: str
    writes: tuple[str, ...]
    git: str


def load(path: Path = TABLE) -> dict[str, Entry]:
    """The table's entries by name. Raises AccessError on a malformed table."""
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as error:
        raise AccessError(f"the access table {path} cannot be read: {error}") from error
    entries: dict[str, Entry] = {}
    for raw in data.get("entry", []):
        if not isinstance(raw, dict) or set(raw) != {"name", "since", "writes", "git"}:
            raise AccessError(f"an entry of {path.name} needs exactly name, since, writes and git: {raw!r}")
        name, since, writes, git = raw["name"], raw["since"], raw["writes"], raw["git"]
        if not (isinstance(name, str) and NAME.fullmatch(name)):
            raise AccessError(f"{name!r} is not a route or socket name such as 'GET /api/settings'")
        if not (isinstance(since, str) and SINCE.fullmatch(since)):
            raise AccessError(f"{name}: since {since!r} is not a phase such as 'v0.5'")
        if not (isinstance(writes, list) and all(isinstance(item, str) and item for item in writes)):
            raise AccessError(f"{name}: writes is a list of paths")
        if git not in GIT:
            raise AccessError(f"{name}: git {git!r} is not one of {', '.join(GIT)}")
        if name in entries:
            raise AccessError(f"{name} has two entries")
        entries[name] = Entry(name, since, tuple(writes), git)
    return entries


def route_names(routes: Iterable[object]) -> set[str]:
    """The names of an application's `/api/*` routes (`GET /api/settings`) and sockets (`WS /ws/chat`).

    A route it cannot see into (an included router, a mount under `/api`) raises AccessError, so the server
    does not start with a route the table cannot be checked against: the modules add their routes to the
    application itself."""
    names: set[str] = set()
    for route in routes:
        if isinstance(route, WebSocketRoute):
            names.add(f"WS {route.path}")
        elif isinstance(route, Route):
            if guarded(route.path):
                names.update(f"{method} {route.path}" for method in route.methods or () if method != "HEAD")
        elif isinstance(route, Mount) and not guarded(route.path or "/"):
            continue
        else:
            raise AccessError(f"the routes of {route!r} cannot be checked against the access table")
    return names


def check_routes(table: Mapping[str, Entry], names: Iterable[str]) -> None:
    """Raise AccessError, so the server does not start, when a route or socket has no entry."""
    missing = sorted(set(names) - set(table))
    if missing:
        listed = ", ".join(missing)
        raise AccessError(f"the access table lists no entry for {listed}; the server will not start")


def canonical(path: Path | str) -> str:
    """An absolute path with `..`, `.` and the symbolic links of its existing part resolved."""
    return os.path.realpath(os.path.abspath(os.fspath(path)))


def glob_pattern(text: str) -> str:
    """A regular expression for a glob: `**` crosses folders, `*` and `?` do not."""
    out = []
    i = 0
    while i < len(text):
        if text.startswith("**", i):
            out.append(".*")
            i += 2
        elif text[i] == "*":
            out.append("[^/]*")
            i += 1
        elif text[i] == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(text[i]))
            i += 1
    return "".join(out)


class Access:
    """The one write function of the server, over the table and the places it names.

    `places` gives `projects_dir`, `settings_file` and `attachments_dir`; `project` gives the open project's
    root, or None before one is open (a project path is then never writable)."""

    def __init__(
        self,
        table: Mapping[str, Entry],
        places: Mapping[str, Path],
        project: Callable[[], Path | None] = lambda: None,
    ) -> None:
        self.table = dict(table)
        self.places = {name: canonical(path) for name, path in places.items()}
        self.project = project

    def pattern(self, glob: str) -> re.Pattern[str] | None:
        """The regular expression of one `writes` glob, or None when it names no place there is now."""
        for name in PLACES:
            token = "{" + name + "}"
            if glob.startswith(token):
                place = self.places.get(name)
                if place is None:
                    return None
                return re.compile(re.escape(place) + glob_pattern(glob[len(token) :]))
        if glob == "**":
            return re.compile(".*")
        root = self.project()
        if root is None:
            return None
        return re.compile(re.escape(canonical(root)) + "/" + glob_pattern(glob.lstrip("/")))

    def allows(self, route: str, path: Path | str) -> bool:
        entry = self.table.get(route)
        if entry is None:
            return False
        target = canonical(path)
        return any(
            (pattern := self.pattern(glob)) is not None and pattern.fullmatch(target) for glob in entry.writes
        )

    def check(self, route: str, path: Path | str) -> Path:
        """The path, canonical, when the route's entry lists it; else AccessError."""
        if route not in self.table:
            raise AccessError(f"{route} is not in the access table and may write nothing")
        if not self.allows(route, path):
            raise AccessError(f"{route} may not write {path}: the access table does not list it")
        return Path(canonical(path))

    def write_text(self, route: str, path: Path | str, text: str) -> Path:
        """Replace the file at `path` whole with `text` (a temporary file beside it, then a rename), when the
        route may write it. Its folder is created when missing."""
        target = self.check(route, path)
        target.parent.mkdir(parents=True, exist_ok=True)
        handle, temporary = tempfile.mkstemp(dir=target.parent, prefix=f".{target.name}.", suffix=".tmp")
        try:
            with os.fdopen(handle, "w", encoding="utf-8") as stream:
                stream.write(text)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, target)
        except BaseException:
            Path(temporary).unlink(missing_ok=True)
            raise
        return target

    def make_dir(self, route: str, path: Path | str) -> Path:
        """Create the folder at `path` (its parents included) when the route may write it."""
        target = self.check(route, path)
        target.mkdir(parents=True, exist_ok=True)
        return target
