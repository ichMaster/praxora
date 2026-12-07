"""Where the run monitor's files live (specification/CONTRACTS.md §The event log, "Where it lives").

The runs folder is `tracking/runs/` of the repository's **main working tree**. A fork of `execute-issues`
works in its own worktree, but its events belong to the run the orchestrator started, so the folder is found
through git's common directory, which every worktree of a repository shares: its parent is the main working
tree. `PRAXORA_RUNS_DIR` overrides the folder; the tests set it to a temporary one.

Standard library only: the emitter runs on the pipeline's path and must not fail on an import.
"""

from __future__ import annotations

import os
import re
import subprocess
from functools import lru_cache
from pathlib import Path

#: Overrides the runs folder. Set by the tests (`isolated_home`); unset in normal use.
RUNS_DIR_ENV = "PRAXORA_RUNS_DIR"

#: A run's id, the name of its folder (the schema's `RUN_ID`).
RUN_ID = re.compile(r"^run-\d{8}-\d{6}$")

#: The runs folder, from the main working tree's root.
RUNS_FOLDER = Path("tracking") / "runs"

#: The file that names the active run, in the runs folder.
CURRENT_NAME = "current"

#: Where a lost event is noted, best effort, in the runs folder.
ERRORS_NAME = "emit-errors.log"

#: The reconcile report, in a run's folder.
REPORT_NAME = "reconcile.md"

#: The variables git reads to find a repository. Set by a git hook around a command, they would aim
#: `rev-parse` at another repository; they are dropped for the lookup.
GIT_LOCATION = (
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_COMMON_DIR",
    "GIT_OBJECT_DIRECTORY",
    "GIT_NAMESPACE",
    "GIT_PREFIX",
)

#: This repository's root, from this file's own place: tracking/tracker/paths.py.
OWN_ROOT = Path(__file__).resolve().parents[2]


@lru_cache(maxsize=16)
def main_tree(start: Path = OWN_ROOT) -> Path:
    """The main working tree of the repository that holds `start`; `start` itself outside git."""
    env = {name: value for name, value in os.environ.items() if name not in GIT_LOCATION}
    try:
        done = subprocess.run(
            ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
            cwd=start,
            env=env,
            capture_output=True,
            text=True,
            timeout=5,
        )
    except (OSError, subprocess.SubprocessError):
        return start
    if done.returncode != 0 or not done.stdout.strip():
        return start
    return Path(done.stdout.strip()).parent


def runs_root(start: Path = OWN_ROOT) -> Path:
    """The runs folder: `PRAXORA_RUNS_DIR` when set, else `tracking/runs/` of the main working tree."""
    override = os.environ.get(RUNS_DIR_ENV)
    if override:
        return Path(override).resolve()
    return main_tree(start) / RUNS_FOLDER


def current_pointer() -> Path:
    """The file that names the active run."""
    return runs_root() / CURRENT_NAME


def run_dir(run_id: str) -> Path:
    """One run's folder."""
    return runs_root() / run_id


def events_path(run_id: str) -> Path:
    """One run's append-only event log."""
    return run_dir(run_id) / "events.jsonl"


def reconcile_path(run_id: str) -> Path:
    """One run's reconcile report, written by `python -m tracking.tracker.reconcile`."""
    return run_dir(run_id) / REPORT_NAME


def errors_path() -> Path:
    """The emitter's note of the events it lost."""
    return runs_root() / ERRORS_NAME


def current_run_id() -> str | None:
    """The active run's id, or None when no run is active. Never raises."""
    try:
        pointer = current_pointer()
        if not pointer.is_file():
            return None
        run_id = pointer.read_text(encoding="utf-8").strip()
    except (OSError, UnicodeDecodeError):
        return None
    return run_id if RUN_ID.match(run_id) else None
