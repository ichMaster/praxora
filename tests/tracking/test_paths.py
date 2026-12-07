"""Where the run monitor's files live (tracking/tracker/paths.py)."""

from __future__ import annotations

from pathlib import Path

from tests.conftest import run_git
from tracking.tracker import paths

ROOT = Path(__file__).resolve().parents[2]


def test_a_worktree_writes_to_the_main_trees_runs_folder(git_repo, git, tmp_path, monkeypatch):
    worktree = tmp_path / "fork-worktree"
    git(git_repo.path, "worktree", "add", "-b", "fork", str(worktree))
    other = tmp_path / "other"
    git(tmp_path, "init", "-q", str(other))
    monkeypatch.delenv(paths.RUNS_DIR_ENV)
    monkeypatch.setenv("GIT_DIR", str(other / ".git"))  # as a git hook would leave it
    paths.main_tree.cache_clear()
    try:
        assert paths.main_tree(worktree.resolve()) == git_repo.path.resolve()
        assert paths.runs_root(worktree.resolve()) == git_repo.path.resolve() / "tracking" / "runs"
        assert paths.main_tree(tmp_path.resolve()) == tmp_path.resolve()  # outside git: the folder itself
    finally:
        paths.main_tree.cache_clear()


def test_the_runs_folder_is_ignored_by_git():
    for name in ("current", "emit-errors.log", "run-20261207-090000/events.jsonl"):
        assert run_git(ROOT, "check-ignore", "--no-index", f"tracking/runs/{name}") == f"tracking/runs/{name}"


def test_the_override_wins(runs_dir):
    assert paths.runs_root() == runs_dir.resolve()
    run_id = "run-20261207-090000"
    assert paths.events_path(run_id) == runs_dir.resolve() / run_id / "events.jsonl"
