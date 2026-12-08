"""The shared fixtures do what tests/conftest.py says (specification/TESTING.md)."""

from __future__ import annotations

import json
import os
import pwd
import socket
import subprocess
import sys
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from tests.conftest import GIT_EMAIL, GIT_LOCATION, GitError, make_repo, run_git

ROOT = Path(__file__).resolve().parents[1]


def real_home() -> Path:
    return Path(pwd.getpwuid(os.getuid()).pw_dir)


def test_git_repo_has_its_commit_branch_and_tag(git_repo):
    path = git_repo.path
    assert run_git(path, "branch", "--show-current") == "main"
    assert run_git(path, "rev-parse", "main") == git_repo.main_sha
    assert run_git(path, "rev-parse", git_repo.branch) == git_repo.branch_sha
    assert run_git(path, "rev-parse", f"{git_repo.branch}~1") == git_repo.main_sha
    assert run_git(path, "cat-file", "-t", git_repo.tag) == "tag"
    assert run_git(path, "rev-list", "-n", "1", git_repo.tag) == git_repo.main_sha
    assert run_git(path, "status", "--porcelain") == ""


def test_git_repo_uses_the_test_identity(git_repo):
    assert run_git(git_repo.path, "log", "-1", "--format=%ae %ce") == f"{GIT_EMAIL} {GIT_EMAIL}"


def test_projects_dir_holds_exactly_the_repositories_it_was_given(projects_dir):
    root = projects_dir(repos=("stoa", "kiln"), plain=("notes",))
    assert sorted(p.name for p in root.iterdir()) == ["kiln", "notes", "stoa"]
    for name in ("stoa", "kiln"):
        assert run_git(root / name, "rev-parse", "--is-inside-work-tree") == "true"
        assert run_git(root / name, "rev-parse", "--show-toplevel") == str((root / name).resolve())
    assert not (root / "notes" / ".git").exists()


def test_projects_dir_adds_linked_worktrees_and_detached_heads(projects_dir):
    root = projects_dir(repos=("stoa", "kiln"), worktrees={"stoa-trial": "stoa"}, detached=("kiln",))
    assert (root / "stoa-trial" / ".git").is_file()
    assert run_git(root / "stoa-trial", "branch", "--show-current") == "stoa-trial"
    assert run_git(root / "stoa", "branch", "--show-current") == "main"
    assert run_git(root / "kiln", "branch", "--show-current") == ""
    listed = run_git(root / "stoa", "worktree", "list", "--porcelain")
    assert f"worktree {(root / 'stoa-trial').resolve()}" in listed


def test_github_remote_maps_both_github_url_forms_to_the_local_repository(github_remote, tmp_path):
    """Plan row 44: every GitHub URL resolves to the local folder, so no clone reaches the network."""
    sha = run_git(github_remote.path, "rev-parse", "HEAD")
    for url in (github_remote.https, github_remote.ssh, "https://github.com/praxora-tests/sample"):
        assert run_git(tmp_path, "ls-remote", url, "HEAD").split()[0] == sha
    mapped = run_git(tmp_path, "config", "--global", "--get-all", f"url.{github_remote.base}/.insteadOf")
    assert mapped.splitlines() == ["https://github.com/", "git@github.com:"]
    with pytest.raises(GitError):
        run_git(tmp_path, "ls-remote", github_remote.missing)
    another = github_remote.add("ember", owner="hollis-dev")
    assert another == "https://github.com/hollis-dev/ember.git"
    run_git(tmp_path, "clone", "--quiet", another, str(tmp_path / "ember"))
    assert (tmp_path / "ember" / "README.md").read_text() == "# ember\n"


def test_hostile_repo_holds_the_hostile_strings(hostile_repo, server):
    """Plan row 45: the folder, a file, the content, the commit, the author, the branch and the tag."""
    from tests import hostile

    path = hostile_repo.path
    assert path.parent == hostile_repo.projects_dir == server.projects_dir
    assert path.name == hostile.NAME
    assert (path / hostile.NAME).read_text() == hostile.CONTENT
    assert (path / "README.md").read_text() == hostile.MARKDOWN
    assert run_git(path, "log", "-1", "--format=%s") == hostile.COMMIT
    assert run_git(path, "log", "-1", "--format=%an") == hostile.AUTHOR
    assert run_git(path, "branch", "--show-current") == hostile.BRANCH
    assert run_git(path, "tag", "--list") == hostile.TAG
    assert run_git(path, "status", "--porcelain") == ""


def test_home_is_a_temporary_folder(isolated_home, tmp_path_factory):
    assert Path.home() == isolated_home
    assert Path.home() != real_home()
    assert Path.home().is_relative_to(tmp_path_factory.getbasetemp())
    assert not (Path.home() / ".praxora").exists()
    assert os.environ["GIT_CONFIG_GLOBAL"] == str(isolated_home / ".gitconfig")


def test_run_git_ignores_an_outer_git_dir(git_repo, tmp_path, monkeypatch):
    """git exports GIT_DIR to its hooks: a fixture run there must still use its own repository."""
    monkeypatch.setenv("GIT_DIR", str(git_repo.path / ".git"))
    monkeypatch.setenv("GIT_INDEX_FILE", str(git_repo.path / ".git" / "index"))
    other = make_repo(tmp_path / "other")
    assert run_git(git_repo.path, "rev-list", "--count", "--all") == "2"
    assert run_git(other, "rev-list", "--count", "HEAD") == "1"


def test_no_git_location_variable_reaches_a_test():
    assert [name for name in GIT_LOCATION if name in os.environ] == []


def test_the_home_guard_clears_gits_location_variables(git_repo, tmp_path):
    """A suite started with GIT_DIR and GIT_INDEX_FILE set, as in a git hook, sees neither inside a test."""
    env = {**os.environ, "GIT_DIR": str(git_repo.path / ".git"), "GIT_INDEX_FILE": str(tmp_path / "index")}
    test = "tests/test_fixtures.py::test_no_git_location_variable_reaches_a_test"
    done = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", test],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
    )
    assert done.returncode == 0, done.stdout + done.stderr


def test_a_failing_git_command_says_why(tmp_path):
    """The error holds git's own message, not only the exit status (code review v0.2 #3)."""
    with pytest.raises(subprocess.CalledProcessError, match="not a git repository"):
        run_git(tmp_path, "status")


def test_the_tests_never_write_the_real_runs_folder(isolated_home, tmp_path_factory):
    from tracking.tracker import paths

    real = (ROOT / "tracking" / "runs").resolve()
    folder = Path(os.environ[paths.RUNS_DIR_ENV]).resolve()
    assert folder != real and folder.is_relative_to(tmp_path_factory.getbasetemp().resolve())
    assert paths.runs_root() == folder
    seen_by_a_hook = subprocess.run(
        [sys.executable, "-c", "from tracking.tracker import paths; print(paths.runs_root())"],
        cwd=ROOT, capture_output=True, text=True, check=True, timeout=60,
    ).stdout.strip()
    assert Path(seen_by_a_hook) == folder


def fetch(url: str, headers: dict[str, str] | None = None) -> tuple[int, str]:
    """A GET: its status and body."""
    request = urllib.request.Request(url, headers=headers or {})
    try:
        with urllib.request.urlopen(request, timeout=5) as response:  # noqa: S310 - 127.0.0.1 only
            return response.status, response.read().decode()
    except urllib.error.HTTPError as error:
        return error.code, error.read().decode()


def test_server_clients_send_the_token_or_none(server, isolated_home):
    assert server.client.get("/api/settings").json() == {"theme": "system"}
    assert server.bare.get("/api/settings").status_code == 401
    assert server.home == isolated_home
    assert server.projects_dir.name == "projects"
    assert ("GET", "/api/settings") in server.routes()
    assert server.url == f"http://127.0.0.1:{server.port}"


def test_live_server_fails_and_heals_a_route(live_server):
    settings = f"{live_server.url}/api/settings"
    assert fetch(settings, live_server.auth()) == (200, '{"theme":"system"}')
    live_server.fail("GET /api/settings", 503, "internal")
    status, body = fetch(settings, live_server.auth())
    assert status == 503
    assert json.loads(body)["error"]["code"] == "internal"
    assert fetch(f"{live_server.url}/")[0] == 200  # only the route named fails
    live_server.heal()
    assert fetch(settings, live_server.auth())[0] == 200


def test_live_server_holds_a_route_until_released(live_server):
    answers: list[int] = []

    def ask() -> None:
        answers.append(fetch(f"{live_server.url}/api/settings", live_server.auth())[0])

    live_server.hold("/api/settings")
    asking = threading.Thread(target=ask)
    asking.start()
    asking.join(0.3)
    assert asking.is_alive()  # held
    assert answers == []
    live_server.release("/api/settings")
    asking.join(5)
    assert answers == [200]


def test_live_server_stops_and_starts_on_the_same_port(live_server):
    port, link = live_server.port, live_server.link
    live_server.stop()
    assert not live_server.running
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.settimeout(2)
        with pytest.raises(OSError):
            probe.connect(("127.0.0.1", port))
    live_server.start()
    assert live_server.running
    assert (live_server.port, live_server.link) == (port, link)
    assert fetch(f"{live_server.url}/api/settings", live_server.auth())[0] == 200
