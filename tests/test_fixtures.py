"""The shared fixtures do what tests/conftest.py says (specification/TESTING.md)."""

from __future__ import annotations

import os
import pwd
import subprocess
import sys
from pathlib import Path

import pytest

from tests.conftest import GIT_EMAIL, GIT_LOCATION, make_repo, run_git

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
