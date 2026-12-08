"""The access table (specification/ACCESS.md; `app/server/access.toml`; ARCHITECTURE.md §Contracts).

`access.toml` lists exactly the server's real routes and sockets, each as its ACCESS.md row says; every row of
a released phase is in it; the server refuses to start with a route missing from it; and its one write
function refuses a write it does not list. Plan rows 35, 36 and 64 of
specification/implementation/v0.5-testing.md; PRAX-018 adds row 65 (every route against a temporary
repository).
"""

from __future__ import annotations

import hashlib
import os
import re
import subprocess
from pathlib import Path

import pytest

from app.server import access, projects
from app.server.access import Access, AccessError, Entry
from app.server.app import create_app

ROOT = Path(__file__).resolve().parents[2]
ACCESS_MD = ROOT / "specification" / "ACCESS.md"

#: How ACCESS.md's Writes column names each place of Praxora's own that `access.toml` writes as a placeholder.
DESCRIBED = {
    "{settings_file}": "`~/.praxora/settings.json`",
    "{projects_dir}": "the projects folder itself",
    "{projects_dir}/*": "a new folder in the projects folder",
    "{attachments_dir}/*": "`~/.praxora/attachments/`",
    "**": "anything",
}


def access_rows() -> dict[str, tuple[str, str, str]]:
    """ACCESS.md's table: each route or socket with its phase, its Writes cell and its Git cell."""
    text = ACCESS_MD.read_text(encoding="utf-8")
    table = text.split("## Table", 1)[1].split("\n## ", 1)[0]
    rows: dict[str, tuple[str, str, str]] = {}
    for line in table.splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) < 4 or not cells[0].startswith("`"):
            continue
        for name in re.findall(r"`([^`]+)`", cells[0]):
            rows[name] = (cells[1], cells[2], cells[3])
    return rows


def phase(text: str) -> tuple[int, int]:
    major, minor = re.fullmatch(r"v?(\d+)\.(\d+)(?:\.\d+)?", text.strip()).groups()  # type: ignore[union-attr]
    return int(major), int(minor)


def test_access_md_has_the_rows_of_this_phase():
    rows = access_rows()
    assert rows["GET /api/settings"] == ("v0.5", "nothing", "none")
    assert rows["PUT /api/settings"][0] == "v0.5"
    assert rows["WS /ws/chat"] == ("v0.6", "anything", "any")


def test_access_toml_matches_the_routes_and_access_md(server):
    table = access.load()
    assert set(table) == access.route_names(server.app.routes)
    rows = access_rows()
    for name, entry in table.items():
        assert name in rows, f"{name} is in access.toml but not in ACCESS.md"
        since, writes, git = rows[name]
        assert entry.since == since, name
        assert entry.git == git, name
        if not entry.writes:
            assert writes == "nothing", name
        for glob in entry.writes:
            assert DESCRIBED.get(glob, f"`{glob}`") in writes, (name, glob, writes)
    released = phase((ROOT / "VERSION").read_text(encoding="utf-8"))
    for name, (since, _, _) in rows.items():
        if phase(since) <= released:
            assert name in table, f"{name} of the released phase {since} is missing from access.toml"


@pytest.fixture
def places(tmp_path: Path) -> dict[str, Path]:
    return {
        "projects_dir": tmp_path / "projects",
        "settings_file": tmp_path / "home" / ".praxora" / "settings.json",
        "attachments_dir": tmp_path / "home" / ".praxora" / "attachments",
    }


def test_a_write_the_table_does_not_list_is_refused(tmp_path, places):
    table = {
        "GET /api/settings": Entry("GET /api/settings", "v0.5", (), "none"),
        "PUT /api/settings": Entry("PUT /api/settings", "v0.5", ("{settings_file}",), "none"),
        "POST /api/notes": Entry("POST /api/notes", "v0.9", ("notes/*.md",), "none"),
    }
    project = tmp_path / "project"
    opened: list[Path] = []
    writer = Access(table, places, project=lambda: opened[0] if opened else None)
    settings_file = places["settings_file"]

    writer.write_text("PUT /api/settings", settings_file, "{}\n")
    assert settings_file.read_text() == "{}\n"

    refused = [
        ("GET /api/settings", settings_file),
        ("PUT /api/settings", settings_file.with_name("other.json")),
        ("PUT /api/settings", settings_file.parent / "x" / ".." / "other.json"),
        ("PUT /api/settings", project / "settings.json"),
        ("DELETE /api/settings", settings_file),
        ("POST /api/notes", project / "notes" / "a.md"),
    ]
    for route, path in refused:
        with pytest.raises(AccessError):
            writer.write_text(route, path, "refused\n")
        assert not path.exists() or path == settings_file
    assert settings_file.read_text() == "{}\n"

    opened.append(project)
    writer.write_text("POST /api/notes", project / "notes" / "a.md", "kept\n")
    notes = project / "notes"
    for path in (notes / "deep" / "a.md", notes / "a.txt", notes / ".." / "a.md"):
        with pytest.raises(AccessError):
            writer.write_text("POST /api/notes", path, "refused\n")
    assert sorted(p.name for p in project.rglob("*") if p.is_file()) == ["a.md"]


def test_the_servers_own_write_function_follows_its_table(server):
    launch = server.app.state.launch
    with pytest.raises(AccessError):
        launch.access.write_text("GET /api/settings", launch.settings_file, "{}\n")
    with pytest.raises(AccessError):
        launch.access.write_text("PUT /api/settings", server.projects_dir / "settings.json", "{}\n")
    assert not launch.settings_file.exists()


#: The git commands that change nothing: HEAD, the refs, the index and the working tree stay as they were.
READ_COMMANDS = frozenset({"symbolic-ref", "rev-parse", "log", "show", "status", "for-each-ref", "ls-files"})

#: What each `git` value of the table allows (ACCESS.md, Git).
GIT_ALLOWED = {"none": frozenset(), "read": READ_COMMANDS, "clone": READ_COMMANDS | {"clone"}}


def snapshot(*roots: Path) -> dict[str, tuple]:
    """Every folder and file under `roots`: a folder by its path, a file by its size, time and content."""
    seen: dict[str, tuple] = {}
    for root in roots:
        for folder, _folders, files in os.walk(root):
            seen[access.canonical(folder)] = ("dir",)
            for name in files:
                path = os.path.join(folder, name)
                stat = os.lstat(path)
                digest = hashlib.sha256(Path(path).read_bytes()).hexdigest() if os.path.isfile(path) else ""
                seen[access.canonical(path)] = ("file", stat.st_size, stat.st_mtime_ns, digest)
    return seen


def unlisted(writer: Access, route: str, before: dict[str, tuple], after: dict[str, tuple]) -> list[str]:
    """The paths a route added, changed or removed that its entry does not list. A new folder the route may
    write covers what is in it; a new folder made to hold a path the route may write is that path's."""
    added = set(after) - set(before)
    kept = set(before) & set(after)
    changed = added | (set(before) - set(after)) | {path for path in kept if before[path] != after[path]}
    allowed = {path for path in changed if writer.allows(route, path)}

    def permitted(path: str) -> bool:
        if path in allowed:
            return True
        if any(str(parent) in added and str(parent) in allowed for parent in Path(path).parents):
            return True
        return path in added and any(other.startswith(path + "/") for other in allowed)

    return sorted(path for path in changed if not permitted(path))


def test_every_route_changes_only_what_the_table_lists(
    server, projects_dir, github_remote, tmp_path, isolated_home, monkeypatch
):
    """Plan row 65: each route, called against a temporary projects folder and repository, writes only what
    its entry lists and runs only the git commands its `git` value allows."""
    projects_dir(repos=("stoa",))
    calls = [
        ("GET", "/api/projects", None),
        ("POST", "/api/projects/clone", {"url": github_remote.https}),
        ("POST", "/api/projects/open", {"name": "stoa"}),
        ("GET", "/api/project", None),
        ("GET", "/api/settings", None),
        ("PUT", "/api/settings", {"theme": "light"}),
    ]
    assert {(method, path) for method, path, _ in calls} == set(server.routes()), "a route is not called"

    ran: list[list[str]] = []
    real_run = subprocess.run

    def recorded(args, *rest, **kwargs):
        if isinstance(args, list) and args and args[0] == "git":
            ran.append(args)
        return real_run(args, *rest, **kwargs)

    monkeypatch.setattr(projects.subprocess, "run", recorded)
    writer = server.app.state.launch.access
    table = access.load()
    stray = access.canonical(server.projects_dir / "stoa" / "stray.txt")
    assert unlisted(writer, "POST /api/projects/clone", {}, {stray: ("file", 1, 0, "")}) == [stray]
    for method, path, body in calls:
        name = f"{method} {path}"
        before = snapshot(tmp_path, isolated_home)
        ran.clear()
        response = server.client.request(method, path, json=body)
        assert response.status_code < 300, (name, response.text)
        after = snapshot(tmp_path, isolated_home)
        assert unlisted(writer, name, before, after) == [], name
        commands = {args[1] for args in ran}
        assert commands <= GIT_ALLOWED[table[name].git], (name, commands)
    assert (server.projects_dir / "sample" / ".git").is_dir()
    assert server.app.state.launch.settings_file.is_file()


def test_the_server_refuses_to_start_with_a_route_missing_from_the_table(tmp_path, isolated_home):
    partial = tmp_path / "access.toml"
    partial.write_text('[[entry]]\nname = "GET /api/settings"\nsince = "v0.5"\nwrites = []\ngit = "none"\n')
    with pytest.raises(AccessError, match="PUT /api/settings"):
        create_app(token="t", port=1, home=isolated_home, table=partial)
    empty = tmp_path / "empty.toml"
    empty.write_text("")
    with pytest.raises(AccessError) as refused:
        create_app(token="t", port=1, home=isolated_home, table=empty)
    for name in access.load():
        assert name in str(refused.value)


def test_a_route_the_check_cannot_see_into_is_refused():
    from fastapi import APIRouter, FastAPI

    included = APIRouter()
    included.add_api_route("/api/hidden", lambda: {}, methods=["GET"])
    app = FastAPI()
    app.include_router(included)
    with pytest.raises(AccessError, match="cannot be checked"):
        access.route_names(app.routes)


@pytest.mark.parametrize(
    "entry",
    [
        'name = "GET /api/x"\nsince = "v0.5"\nwrites = []\ngit = "write"',
        'name = "GET /api/x"\nsince = "0.5"\nwrites = []\ngit = "none"',
        'name = "/api/x"\nsince = "v0.5"\nwrites = []\ngit = "none"',
        'name = "GET /api/x"\nsince = "v0.5"\nwrites = "**"\ngit = "none"',
        'name = "GET /api/x"\nsince = "v0.5"\ngit = "none"',
    ],
    ids=["git", "since", "name", "writes", "missing"],
)
def test_a_malformed_table_is_refused(tmp_path, entry):
    table = tmp_path / "access.toml"
    table.write_text(f"[[entry]]\n{entry}\n")
    with pytest.raises(AccessError):
        access.load(table)
