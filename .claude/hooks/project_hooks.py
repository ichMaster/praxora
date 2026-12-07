"""The project's own Claude Code hooks, registered in `.claude/settings.json` (CLAUDE.md §Rules).

    python3 -I .claude/hooks/project_hooks.py protect   # PreToolUse on Edit, Write, MultiEdit, NotebookEdit
    python3 -I .claude/hooks/project_hooks.py lint      # PostToolUse on Edit, Write, MultiEdit

`protect` refuses an edit of a file the project keeps as it is: the frozen specifications in
`specification/history/`, a design handoff in `specification/design/design_handoff_*/`, `uv.lock`, which
only `uv lock` changes, and the decision log `.praxora/decisions.jsonl` with `specification/DECISIONS.md`,
which only `python -m tracking.decisions` writes. It refuses; it never approves a call. Bash is not checked: a
handoff is unpacked, the lock is rewritten and the decision log is appended through the shell.

`lint` runs `ruff check` on a Python file right after it is edited and hands the findings back to Claude, so a
lint error shows at the edit rather than at the gate. It checks only, never formats or fixes.

The project root is the nearest folder above the file that holds `.git`, so a fork's worktree is its own root.
Each verb reads the hook's JSON on stdin and prints its answer as JSON, or nothing. Standard library only; any
error it cannot read leaves the call alone.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path, PurePosixPath

HISTORY = "specification/history/ is frozen: kept for history only, never updated (CLAUDE.md)."
HANDOFF = (
    "A design handoff is the owner's export from Claude Design and stays as it came; "
    "adoption notes go in specification/design/README.md."
)
LOCK = "uv.lock is changed only by `uv lock` (or `uv sync`), never by hand."
DECISIONS = (
    "the decision log and DECISIONS.md are written only by `uv run python -m tracking.decisions` "
    "(the /decision skill), never by hand: a record is answered or superseded, never edited."
)

LINT_TIMEOUT = 50  # seconds; settings.json gives the hook 60


def project_root(path: Path) -> Path | None:
    """The nearest folder above `path` that holds `.git` (a folder, or a worktree's file)."""
    for folder in path.parents:
        if (folder / ".git").exists():
            return folder
    return None


def edited_file(data: dict) -> Path | None:
    """The absolute, resolved path of the file the tool call edits, or None."""
    tool_input = data.get("tool_input")
    if not isinstance(tool_input, dict):
        return None
    name = tool_input.get("file_path") or tool_input.get("notebook_path")
    if not isinstance(name, str) or not name:
        return None
    path = Path(name)
    if not path.is_absolute():
        path = Path(str(data.get("cwd") or ".")) / path
    return path.resolve()


def protected(relative: str) -> str | None:
    """Why the file at `relative` (to its project root) is not edited; None when it may be."""
    parts = PurePosixPath(relative.casefold()).parts  # the Mac's file system ignores case
    if parts[:2] == ("specification", "history") and len(parts) > 2:
        return HISTORY
    if parts[:2] == ("specification", "design") and len(parts) > 3 and parts[2].startswith("design_handoff_"):
        return HANDOFF
    if parts == ("uv.lock",):
        return LOCK
    if parts in ((".praxora", "decisions.jsonl"), ("specification", "decisions.md")):
        return DECISIONS
    return None


def protect(data: dict) -> dict | None:
    path = edited_file(data)
    if path is None:
        return None
    root = project_root(path)
    if root is None:
        return None
    relative = path.relative_to(root).as_posix()
    why = protected(relative)
    if why is None:
        return None
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": f"{relative}: {why}",
        }
    }


def ruff_command(root: Path) -> list[str] | None:
    """The project's ruff: its own environment's, else this repository's, else one on the path."""
    for venv in (root, Path(__file__).resolve().parents[2]):
        ruff = venv / ".venv" / "bin" / "ruff"
        if ruff.exists():
            return [str(ruff)]
    found = shutil.which("ruff")
    return [found] if found else None


def lint(data: dict) -> dict | None:
    path = edited_file(data)
    if path is None or path.suffix != ".py" or not path.exists():
        return None
    root = project_root(path)
    if root is None or not (root / "pyproject.toml").exists():
        return None
    ruff = ruff_command(root)
    if ruff is None:
        return None
    relative = path.relative_to(root).as_posix()
    command = [*ruff, "check", "--quiet", "--force-exclude", "--output-format", "concise", relative]
    try:
        done = subprocess.run(command, cwd=root, capture_output=True, text=True, timeout=LINT_TIMEOUT)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if done.returncode == 0:
        return None
    found = (done.stdout + done.stderr).strip()
    return {
        "decision": "block",
        "reason": f"`ruff check {relative}` found:\n{found}\nFix it now; the lint gate runs `ruff check .`.",
    }


VERBS = {"protect": protect, "lint": lint}


def main(argv: list[str]) -> int:
    if len(argv) != 1 or argv[0] not in VERBS:
        print(f"usage: project_hooks.py {'|'.join(VERBS)}", file=sys.stderr)
        return 0
    try:
        data = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        return 0
    if not isinstance(data, dict):
        return 0
    answer = VERBS[argv[0]](data)
    if answer is not None:
        print(json.dumps(answer))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
