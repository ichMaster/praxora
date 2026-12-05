"""The shared fixtures do what tests/conftest.py says (specification/TESTING.md)."""

from __future__ import annotations

import os
import pwd
from pathlib import Path

from tests.conftest import GIT_EMAIL, run_git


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
