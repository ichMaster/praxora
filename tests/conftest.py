"""Shared fixtures for every test (specification/TESTING.md).

- `isolated_home` (autouse): HOME points at a temporary folder, so no test reads or writes the real
  `~/.praxora`, the real projects folder or the user's git configuration; git's location variables are
  cleared, so no git command in a test reaches another repository; the run monitor's runs folder
  (`PRAXORA_RUNS_DIR`) is a temporary folder, so no test, and no hook a test runs, writes `tracking/runs/`.
- `git`: runs git with an argument list, a fixed identity and no global or system configuration.
- `git_repo`: a temporary repository with a commit on `main`, a second branch and an annotated tag.
- `projects_dir`: a factory for a temporary projects folder holding the repositories a test asks for.
- `runs_dir` (v0.4): the run monitor's temporary runs folder, which `isolated_home` set for the test.
- `run_log` (v0.4): a run in that folder (`tests.tracking.conftest.RunLog`), for the tracking and the page
  tests.

Tests run in several worktrees at once (execute-issues): temporary folders and port 0 only.
"""

from __future__ import annotations

import os
import subprocess
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path

import pytest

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
    """`projects_dir(repos=("stoa",), plain=())`: a temporary projects folder.

    Each name in `repos` becomes a git repository with one commit; each name in `plain` a folder that is
    not a repository. Returns the folder's path.
    """

    def make(repos: Iterable[str] = ("stoa",), plain: Iterable[str] = ()) -> Path:
        root = tmp_path / "projects"
        root.mkdir(exist_ok=True)
        for name in repos:
            make_repo(root / name)
        for name in plain:
            (root / name).mkdir()
            (root / name / "notes.txt").write_text("not a repository\n")
        return root

    return make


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
