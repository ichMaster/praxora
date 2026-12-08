"""The projects folder, the clone and the open project (app/server/projects.py; CONTRACTS.md §HTTP routes).

Plan rows 23–30, 32, 53 and 54 of specification/implementation/v0.5-testing.md. GitHub is the local bare
repository of `github_remote`; git and the file system are real, in temporary folders.
"""

from __future__ import annotations

import os
import subprocess
import sys
import threading

import pytest

from app.server import projects
from app.server.errors import ApiError
from tests.conftest import make_repo, run_git

# ── The project list ──────────────────────────────────────────────────────────────────────────────────


def test_the_list_holds_repositories_and_linked_worktrees_only(server, projects_dir, tmp_path):
    root = projects_dir(repos=("stoa", "kiln"), plain=("notes",), worktrees={"stoa-trial": "stoa"})
    (root / "README.txt").write_text("a file, not a project\n")
    run_git(root, "init", "--quiet", "--bare", "mirror.git")
    (root / "empty").mkdir()
    listed = server.client.get("/api/projects").json()["projects"]
    assert [project["name"] for project in listed] == ["kiln", "stoa", "stoa-trial"]


def test_each_listed_project_carries_its_branch(server, projects_dir):
    root = projects_dir(repos=("stoa", "kiln", "lumi"), worktrees={"stoa-trial": "stoa"}, detached=("lumi",))
    run_git(root / "kiln", "switch", "--quiet", "--create", "develop")
    listed = server.client.get("/api/projects").json()["projects"]
    assert listed == [
        {"name": "kiln", "branch": "develop"},
        {"name": "lumi", "branch": None},
        {"name": "stoa", "branch": "main"},
        {"name": "stoa-trial", "branch": "stoa-trial"},
    ]


def test_a_missing_projects_folder_is_listed_empty(server):
    shown = server.client.get("/api/projects").json()
    assert shown["exists"] is False
    assert shown["projects"] == []
    assert shown["projects_dir"] == str(server.projects_dir)
    assert not server.projects_dir.exists()


# ── The clone ─────────────────────────────────────────────────────────────────────────────────────────


def test_a_github_url_is_cloned_into_the_projects_folder(server, projects_dir, github_remote):
    root = projects_dir()
    answer = server.client.post("/api/projects/clone", json={"url": github_remote.https})
    assert answer.status_code == 201, answer.text
    assert answer.json() == {"name": "sample", "branch": "main"}
    clone = root / "sample"
    assert run_git(clone, "rev-parse", "HEAD") == run_git(github_remote.path, "rev-parse", "HEAD")
    assert run_git(clone, "config", "--get", "remote.origin.url") == github_remote.https
    assert (clone / "src" / "app.py").read_text() == "print('sample')\n"
    names = [project["name"] for project in server.client.get("/api/projects").json()["projects"]]
    assert names == ["sample", "stoa"]


def test_an_ssh_github_url_is_cloned(server, projects_dir, github_remote):
    root = projects_dir(repos=())
    answer = server.client.post("/api/projects/clone", json={"url": github_remote.ssh})
    assert answer.status_code == 201, answer.text
    assert answer.json() == {"name": "sample", "branch": "main"}
    assert run_git(root / "sample", "config", "--get", "remote.origin.url") == github_remote.ssh


def test_a_clone_creates_a_missing_projects_folder(server, github_remote):
    assert not server.projects_dir.exists()
    answer = server.client.post("/api/projects/clone", json={"url": github_remote.https})
    assert answer.status_code == 201, answer.text
    assert server.projects_dir.is_dir()
    assert (server.projects_dir / "sample" / ".git").is_dir()
    assert server.client.get("/api/projects").json()["exists"] is True


@pytest.mark.parametrize(
    "url",
    [
        "https://gitlab.com/hollis-dev/ember",
        "gitlab.com/hollis-dev/ember",
        "https://github.com.example.org/owner/repo.git",
        "https://github.com@example.org/owner/repo.git",
        "https://user@github.com/owner/repo.git",
        "https://user:secret@github.com/owner/repo.git",
        "https://github.com:443/owner/repo.git",
        "http://github.com/owner/repo.git",
        "ssh://git@github.com/owner/repo.git",
        "git@gitlab.com:owner/repo.git",
        "file:///tmp/repo",
        "ext::sh -c touch% /tmp/pwned",
        "/tmp/repo",
        "../repo",
        "https://github.com/owner",
        "https://github.com/owner/repo/tree/main",
        "https://github.com/owner/repo.git?x=1",
        "https://github.com/owner/..",
        "https://github.com/owner/.git",
        "https://github.com/-owner/repo",
        "https://github.com/owner/re po",
        "https://github.com/owner/repo\n--upload-pack=touch",
        "",
        "   ",
        None,
        42,
        ["https://github.com/owner/repo"],
    ],
)
def test_a_url_that_is_not_githubs_is_refused(url):
    with pytest.raises(ApiError) as refused:
        projects.repository_name(url)
    assert refused.value.code == "bad_request"


@pytest.mark.parametrize(
    "url",
    [
        "-u",
        "--upload-pack=touch /tmp/pwned",
        "-https://github.com/owner/repo.git",
        "--template=/tmp/x https://github.com/owner/repo.git",
        "  --config=core.sshCommand=touch",
    ],
)
def test_a_url_that_starts_with_a_dash_is_refused(url, server, projects_dir):
    with pytest.raises(ApiError) as refused:
        projects.repository_name(url)
    assert refused.value.code == "bad_request"
    root = projects_dir(repos=())
    answer = server.client.post("/api/projects/clone", json={"url": url})
    assert answer.status_code == 400
    assert answer.json()["error"]["code"] == "bad_request"
    assert list(root.iterdir()) == []


@pytest.mark.parametrize(
    ("url", "name"),
    [
        ("https://github.com/hollis-dev/ember", "ember"),
        ("https://github.com/hollis-dev/ember/", "ember"),
        ("https://github.com/hollis-dev/ember.git", "ember"),
        ("git@github.com:hollis-dev/ember.git", "ember"),
        ("git@github.com:hollis-dev/ember", "ember"),
        ("https://github.com/owner/lumen-docs.v2", "lumen-docs.v2"),
        ("https://github.com/owner/.github", ".github"),
        ("  https://github.com/owner/kiln  ", "kiln"),
    ],
)
def test_a_github_url_names_its_folder(url, name):
    assert projects.repository_name(url) == name


def test_a_projects_folder_that_is_a_file_is_refused_in_plain_words(server, github_remote):
    # Code review v0.5 #6: the clone's mkdir raised FileExistsError, answered as a bare 500 internal.
    server.projects_dir.write_text("not a folder")
    answer = server.client.post("/api/projects/clone", json={"url": github_remote.https})
    assert answer.status_code == 400
    error = answer.json()["error"]
    assert error["code"] == "bad_request"
    assert str(server.projects_dir) in error["message"]
    assert server.projects_dir.read_text() == "not a folder"


def test_a_clone_into_an_existing_folder_is_refused(server, projects_dir, github_remote):
    root = projects_dir(repos=("sample",))
    head = run_git(root / "sample", "rev-parse", "HEAD")
    answer = server.client.post("/api/projects/clone", json={"url": github_remote.https})
    assert answer.status_code == 409
    assert answer.json()["error"]["code"] == "exists"
    assert run_git(root / "sample", "rev-parse", "HEAD") == head
    assert run_git(root / "sample", "remote") == ""
    (root / "plain-file").write_text("x")
    other = github_remote.add("plain-file")
    assert server.client.post("/api/projects/clone", json={"url": other}).json()["error"]["code"] == "exists"
    assert (root / "plain-file").read_text() == "x"


def test_a_failed_clone_leaves_no_folder_and_says_what_git_said(server, projects_dir, github_remote):
    root = projects_dir(repos=())
    answer = server.client.post("/api/projects/clone", json={"url": github_remote.missing})
    assert answer.status_code == 502
    error = answer.json()["error"]
    assert error["code"] == "git_failed"
    assert "no-such-repository" in error["message"]
    assert list(root.iterdir()) == []


def test_a_clone_in_progress_is_neither_listed_nor_opened(server, projects_dir, slow_clone):
    # Code review v0.5 #1: git made `r/.git` at once, so a clone in progress was listed and could be opened,
    # and its failure then deleted the open project's folder.
    root = projects_dir(repos=("stoa",))
    launch = server.app.state.launch
    errors: list[ApiError] = []

    def run() -> None:
        try:
            projects.clone(root, "https://github.com/o/r.git", "r", launch.opened, launch.access)
        except ApiError as error:
            errors.append(error)

    worker = threading.Thread(target=run)
    worker.start()
    slow_clone.wait()
    try:
        assert [project["name"] for project in projects.listing(root)] == ["stoa"]
        assert not (root / "r").exists()
        (hidden,) = [entry for entry in root.iterdir() if entry.name.startswith(projects.CLONE_PREFIX)]
        with pytest.raises(ApiError) as refused:
            projects.open_project(root, hidden.name, launch.opened)
        assert refused.value.code == "not_found"
    finally:
        slow_clone.release()
        worker.join(10)
    assert [error.code for error in errors] == ["git_failed"]
    assert sorted(entry.name for entry in root.iterdir()) == ["stoa"]
    assert launch.opened.root is None


def test_stopping_a_clone_ends_its_git_and_removes_its_folder(server, projects_dir, slow_clone):
    # Code review v0.5 #2: a clone outlived the window that started it, writing the projects folder.
    root = projects_dir(repos=())
    launch = server.app.state.launch
    errors: list[ApiError] = []

    def run() -> None:
        try:
            projects.clone(root, "https://github.com/o/r.git", "r", launch.opened, launch.access)
        except ApiError as error:
            errors.append(error)

    worker = threading.Thread(target=run)
    worker.start()
    pid = slow_clone.wait()
    projects.stop_clone(launch.opened)
    worker.join(10)
    assert not worker.is_alive()
    with pytest.raises(ProcessLookupError):
        os.kill(pid, 0)
    assert [error.code for error in errors] == ["git_failed"]
    assert list(root.iterdir()) == []
    projects.stop_clone(launch.opened)  # nothing running: nothing to do


def test_a_folder_made_during_a_clone_is_kept_and_refused(server, projects_dir, github_remote, monkeypatch):
    # Code review v0.5 #1: a folder something else made while git ran was deleted with the failed clone.
    root = projects_dir(repos=())
    clone_into = projects.clone_command

    def and_meanwhile(url, target):
        (root / "sample").mkdir()
        (root / "sample" / "owner.txt").write_text("mine")
        return clone_into(url, target)

    monkeypatch.setattr(projects, "clone_command", and_meanwhile)
    answer = server.client.post("/api/projects/clone", json={"url": github_remote.https})
    assert answer.status_code == 409
    assert answer.json()["error"]["code"] == "exists"
    assert (root / "sample" / "owner.txt").read_text() == "mine"
    assert sorted(entry.name for entry in root.iterdir()) == ["sample"]


def test_git_receives_the_url_after_a_double_dash(server, projects_dir, monkeypatch):
    url = "https://github.com/hollis-dev/ember.git"
    target = server.projects_dir / "ember"
    assert projects.clone_command(url, target) == ["git", "clone", "--quiet", "--", url, str(target)]

    calls: list[tuple[list[str], dict]] = []

    class Recorded:
        """The clone's `Popen`: records its arguments and fails as git would."""

        def __init__(self, args, **kwargs):
            calls.append((args, kwargs))
            self.args, self.pid, self.returncode = args, 0, 128

        def communicate(self):
            return "", "fatal: stopped by the test"

    projects_dir(repos=())
    monkeypatch.setattr(projects.subprocess, "Popen", Recorded)
    answer = server.client.post("/api/projects/clone", json={"url": url})
    assert answer.json()["error"] == {"code": "git_failed", "message": "fatal: stopped by the test"}
    (args, kwargs), *_ = calls
    assert isinstance(args, list)
    assert args[:3] == ["git", "clone", "--quiet"]
    assert args[args.index("--") + 1] == url
    assert args.index("--") < args.index(url)
    assert not kwargs.get("shell")
    assert kwargs["stdin"] == subprocess.DEVNULL
    assert kwargs["env"]["GIT_TERMINAL_PROMPT"] == "0"
    assert kwargs["start_new_session"] is True


def test_git_runs_without_the_terminal_praxora_was_started_from(tmp_path):
    # Code review v0.5 #3: ssh asks for a passphrase or a host key on the terminal, not on its input; a git
    # the server runs is a session leader with no terminal, so ssh fails at once instead of waiting.
    probe = "import os; print(os.getsid(0) == os.getpid())"
    done = projects.git([sys.executable, "-c", probe], tmp_path)
    assert done.stdout.strip() == "True"


def test_the_server_runs_git_without_the_location_variables(monkeypatch, tmp_path):
    monkeypatch.setenv("GIT_DIR", str(tmp_path / "elsewhere" / ".git"))
    monkeypatch.setenv("GIT_WORK_TREE", str(tmp_path / "elsewhere"))
    env = projects.git_env()
    assert "GIT_DIR" not in env and "GIT_WORK_TREE" not in env
    assert env["HOME"]  # the owner's own environment otherwise, credentials included
    repo = make_repo(tmp_path / "repo")
    assert projects.branch_of(repo) == "main"


# ── The open project ─────────────────────────────────────────────────────────────────────────────────


def test_a_second_open_is_refused(server, projects_dir):
    projects_dir(repos=("stoa", "kiln"))
    assert server.open("stoa").status_code == 200
    for name, confirm in (("kiln", False), ("kiln", True), ("stoa", False)):
        answer = server.open(name, confirm=confirm)
        assert answer.status_code == 409
        assert answer.json()["error"]["code"] == "project_open"
    assert server.client.get("/api/project").json()["name"] == "stoa"
    assert server.client.get("/api/projects").json()["open"] == "stoa"


@pytest.mark.parametrize("name", ["", ".", "..", "../stoa", "stoa/..", "a\\b", "x\x00y", None, 7])
def test_an_open_of_a_name_that_is_no_folder_name_is_refused(server, projects_dir, name):
    projects_dir()
    answer = server.client.post("/api/projects/open", json={"name": name})
    assert answer.status_code == 400
    assert answer.json()["error"]["code"] == "bad_request"


def test_an_open_of_what_is_not_a_project_is_not_found(server, projects_dir):
    root = projects_dir(plain=("notes",))
    run_git(root, "init", "--quiet", "--bare", "mirror.git")
    for name in ("lumi", "notes", "mirror.git"):
        answer = server.open(name)
        assert answer.status_code == 404
        assert answer.json()["error"]["code"] == "not_found"
    assert server.client.get("/api/projects").json()["open"] is None


def test_the_open_project_reports_its_name_root_and_branch(server, projects_dir, git_repo):
    root = projects_dir(repos=())
    run_git(root, "clone", "--quiet", str(git_repo.path), "repo")
    opened = server.open("repo")
    assert opened.status_code == 200
    expected = {
        "name": "repo",
        "root": str(root / "repo"),
        "branch": "main",
        "head": git_repo.main_sha,
        "environment": None,
    }
    assert opened.json() == expected
    assert server.client.get("/api/project").json() == expected
    run_git(root / "repo", "switch", "--quiet", git_repo.branch)
    now = server.client.get("/api/project").json()
    assert (now["branch"], now["head"]) == (git_repo.branch, git_repo.branch_sha)
    run_git(root / "repo", "switch", "--quiet", "--detach", git_repo.tag)
    detached = server.client.get("/api/project").json()
    assert (detached["branch"], detached["head"]) == (None, git_repo.main_sha)


def test_a_repository_with_no_commit_has_no_head(server, projects_dir):
    root = projects_dir(repos=())
    (root / "fresh").mkdir()
    run_git(root / "fresh", "init", "--quiet", "--initial-branch=main")
    opened = server.open("fresh").json()
    assert (opened["branch"], opened["head"]) == ("main", None)


def test_a_linked_worktree_opens_as_a_project(server, projects_dir):
    root = projects_dir(repos=("stoa",), worktrees={"stoa-trial-v0.5": "stoa"})
    opened = server.open("stoa-trial-v0.5").json()
    assert opened["root"] == str(root / "stoa-trial-v0.5")
    assert opened["branch"] == "stoa-trial-v0.5"


# ── The pure parts ───────────────────────────────────────────────────────────────────────────────────


def test_git_output_is_parsed_into_a_branch_and_a_head():
    assert projects.parse_branch(0, "main\n") == "main"
    assert projects.parse_branch(1, "") is None
    assert projects.parse_branch(128, "fatal: not a git repository") is None
    sha = "3f2c1a9" + "0" * 33
    assert projects.parse_head(0, sha + "\n") == sha
    assert projects.parse_head(1, "") is None
    assert projects.parse_head(0, "HEAD\n") is None
    assert projects.git_failure("", 128) == "git exited with code 128."
    long = "x" * (projects.MAX_GIT_OUTPUT + 50)
    assert len(projects.git_failure(long, 1)) == projects.MAX_GIT_OUTPUT + 1
