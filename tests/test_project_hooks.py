"""The project's own hooks: `.claude/hooks/project_hooks.py`, registered in `.claude/settings.json`.

`protect` refuses an edit of the frozen specifications, a design handoff, `uv.lock` or the decision log and
`DECISIONS.md`; `lint` hands `ruff check`'s findings on an edited Python file back to Claude. Each test runs
the script as Claude Code does: a subprocess with the hook's JSON on stdin, against a temporary repository.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / ".claude" / "hooks" / "project_hooks.py"
SETTINGS = ROOT / ".claude" / "settings.json"
CONFIG = ROOT / ".claude" / "pipeline" / "config.yaml"


def run_hook(verb: str, data: dict) -> dict | None:
    done = subprocess.run(
        [sys.executable, "-I", str(SCRIPT), verb],
        input=json.dumps(data),
        capture_output=True,
        text=True,
        timeout=60,
        check=True,
    )
    return json.loads(done.stdout) if done.stdout.strip() else None


def edit(path: Path, tool: str = "Edit", cwd: Path | None = None) -> dict:
    key = "notebook_path" if tool == "NotebookEdit" else "file_path"
    return {"tool_name": tool, "tool_input": {key: str(path)}, "cwd": str(cwd or path.parent)}


def denied(answer: dict | None) -> str | None:
    if answer is None:
        return None
    out = answer["hookSpecificOutput"]
    assert out["hookEventName"] == "PreToolUse" and out["permissionDecision"] == "deny"
    return out["permissionDecisionReason"]


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """A folder that counts as a project root: it holds `.git`."""
    (tmp_path / ".git").mkdir()
    return tmp_path


# ── protect ─────────────────────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "relative",
    [
        "specification/history/PROTOTYPE.md",
        "specification/history/uk/FULL.md",
        "specification/design/design_handoff_praxora_v0/README.md",
        "specification/design/design_handoff_praxora_v0_18/screens/dark/01-chat.png",
        "uv.lock",
        ".praxora/decisions.jsonl",
        "specification/DECISIONS.md",
    ],
)
@pytest.mark.parametrize("tool", ["Edit", "Write", "MultiEdit", "NotebookEdit"])
def test_an_edit_of_a_kept_file_is_refused(repo, relative, tool):
    reason = denied(run_hook("protect", edit(repo / relative, tool)))
    assert reason and reason.startswith(relative + ": ")


@pytest.mark.parametrize(
    "relative",
    [
        "specification/ROADMAP.md",
        "specification/design/README.md",
        "specification/design/brief.md",
        "specification/historyX.md",
        "pyproject.toml",
        "app/uv.lock",
        "tests/test_x.py",
        ".praxora/settings.json",
        "specification/implementation/DECISIONS.md",
        "tests/tracking/golden/decisions.jsonl",
    ],
)
def test_an_edit_of_any_other_file_is_left_alone(repo, relative):
    assert run_hook("protect", edit(repo / relative)) is None


def test_the_kept_paths_ignore_case_as_the_macs_file_system_does(repo):
    assert denied(run_hook("protect", edit(repo / "Specification" / "History" / "x.md")))
    assert denied(run_hook("protect", edit(repo / "UV.LOCK")))
    assert denied(run_hook("protect", edit(repo / "specification" / "decisions.md")))


def test_a_path_that_climbs_back_into_the_history_is_refused(repo):
    path = repo / "specification" / "design" / ".." / "history" / "x.md"
    assert denied(run_hook("protect", edit(path)))


def test_a_relative_path_is_read_from_the_calls_folder(repo):
    data = {"tool_name": "Edit", "tool_input": {"file_path": "specification/history/x.md"}, "cwd": str(repo)}
    assert denied(run_hook("protect", data))


def test_a_worktree_inside_the_repository_is_its_own_root(repo):
    worktree = repo / ".claude" / "worktrees" / "agent-1"
    worktree.mkdir(parents=True)
    (worktree / ".git").write_text("gitdir: ../../../.git/worktrees/agent-1\n")
    reason = denied(run_hook("protect", edit(worktree / "uv.lock")))
    assert reason and reason.startswith("uv.lock: ")
    assert denied(run_hook("protect", edit(worktree / "specification" / "history" / "x.md")))


def test_a_file_outside_any_repository_is_left_alone(tmp_path):
    assert run_hook("protect", edit(tmp_path / "specification" / "history" / "x.md")) is None


@pytest.mark.parametrize(
    "data", [{}, {"tool_input": "x"}, {"tool_input": {"file_path": ""}}, {"tool_input": {}}]
)
def test_input_it_cannot_read_leaves_the_call_alone(data):
    assert run_hook("protect", data) is None


def test_every_frozen_path_of_the_configuration_is_protected(repo):
    frozen = yaml.safe_load(CONFIG.read_text())["spec"]["frozen"]
    assert frozen
    for folder in frozen:
        assert denied(run_hook("protect", edit(repo / folder / "x.md"))), folder


def test_the_decision_log_and_its_document_of_the_configuration_are_protected(repo):
    decisions = yaml.safe_load(CONFIG.read_text())["decisions"]
    for key in ("log", "document"):
        reason = denied(run_hook("protect", edit(repo / decisions[key])))
        assert reason and "tracking.decisions" in reason, key


# ── lint ────────────────────────────────────────────────────────────────────────────────────────────


@pytest.fixture
def project(repo: Path) -> Path:
    (repo / "pyproject.toml").write_text(
        '[tool.ruff]\nline-length = 110\n\n[tool.ruff.lint]\nselect = ["E", "F"]\n'
    )
    return repo


def test_a_lint_error_in_an_edited_file_is_handed_back(project):
    path = project / "pkg" / "mod.py"
    path.parent.mkdir()
    path.write_text("import os\n")
    answer = run_hook("lint", edit(path, "Write"))
    assert answer is not None and answer["decision"] == "block"
    assert "pkg/mod.py" in answer["reason"] and "F401" in answer["reason"]


def test_a_clean_file_gives_no_answer(project):
    path = project / "mod.py"
    path.write_text("import os\n\nprint(os.sep)\n")
    assert run_hook("lint", edit(path)) is None


def test_lint_skips_what_is_not_a_python_file_of_a_project(project, tmp_path_factory):
    notes = project / "notes.md"
    notes.write_text("import os\n")
    assert run_hook("lint", edit(notes)) is None
    assert run_hook("lint", edit(project / "missing.py")) is None
    loose = tmp_path_factory.mktemp("loose")
    (loose / ".git").mkdir()
    (loose / "mod.py").write_text("import os\n")
    assert run_hook("lint", edit(loose / "mod.py")) is None  # no pyproject.toml


# ── the registration ────────────────────────────────────────────────────────────────────────────────


def test_settings_register_both_verbs_on_the_edit_tools():
    hooks = json.loads(SETTINGS.read_text())["hooks"]
    for event, verb, tools in (
        ("PreToolUse", "protect", {"Edit", "Write", "MultiEdit", "NotebookEdit"}),
        ("PostToolUse", "lint", {"Edit", "Write", "MultiEdit"}),
    ):
        [entry] = [e for e in hooks[event] if any("project_hooks.py" in h["command"] for h in e["hooks"])]
        assert set(entry["matcher"].split("|")) == tools
        [hook] = entry["hooks"]
        assert hook["command"].endswith(f'"$CLAUDE_PROJECT_DIR/.claude/hooks/project_hooks.py" {verb}')
