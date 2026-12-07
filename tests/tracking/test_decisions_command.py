"""The decision log's command, `python -m tracking.decisions`, run as the `decision` skill runs it."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from tracking.decisions import DecisionLog

ROOT = Path(__file__).resolve().parents[2]


def run(project: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    """The command on a temporary project, from the repository's root, as the skill runs it."""
    return subprocess.run(
        [sys.executable, "-m", "tracking.decisions", "--root", str(project), *arguments],
        cwd=ROOT, capture_output=True, text=True, timeout=60, check=False,
    )


def test_each_verb_of_the_command_works_on_a_temporary_project(decision_log: DecisionLog):
    project = decision_log.root
    opened = run(
        project, "open", "--question", "Check Host and Origin?", "--option", "yes", "--option", "no",
        "--recommend", "yes", "--why", "Cheap defence in depth.", "--due", "v0.5", "--group", "G-001",
        "--link", "phase:v0.5",
    )
    assert (opened.returncode, opened.stdout, opened.stderr) == (0, "D-001\n", "")
    answered = run(project, "answer", "D-001", "--chosen", "yes", "--rationale", "Agreed.", "--by", "agent")
    assert (answered.returncode, answered.stdout) == (0, "D-001\n")
    recorded = run(
        project, "record", "--question", "Server language?", "--option", "Python", "--option", "TypeScript",
        "--chosen", "Python", "--rationale", "The SDK is Python.", "--date", "2026-12-04",
        "--link", "document:specification/ARCHITECTURE.md",
    )
    assert (recorded.returncode, recorded.stdout) == (0, "D-002\n")
    superseded = run(project, "supersede", "D-002", "--chosen", "TypeScript", "--rationale", "Changed.")
    assert (superseded.returncode, superseded.stdout) == (0, "D-003\n")
    run(project, "open", "--question", "Keep runs?", "--option", "30 days", "--option", "forever")

    states = {record["id"]: record for record in decision_log.records()}
    assert states["D-001"]["status"] == "decided" and states["D-001"]["decided_by"] == "agent"
    assert states["D-001"]["recommended"] == {"option": "yes", "why": "Cheap defence in depth."}
    assert states["D-001"]["group"] == "G-001"
    assert states["D-001"]["links"] == [{"kind": "phase", "ref": "v0.5"}]
    assert states["D-002"]["status"] == "superseded"
    assert decision_log.state().decided_ts("D-002") == "2026-12-04T00:00:00.000Z"
    assert states["D-003"]["supersedes"] == "D-002" and states["D-003"]["chosen"] == "TypeScript"

    listed = run(project, "list")
    assert listed.returncode == 0
    assert [line.split("\t")[:3] for line in listed.stdout.splitlines()] == [
        ["D-001", "decided", "v0.5"], ["D-002", "superseded", "-"], ["D-003", "decided", "-"],
        ["D-004", "open", "-"],
    ]
    only_open = run(project, "list", "--status", "open")
    assert only_open.stdout == "D-004\topen\t-\tKeep runs?\n"
    due = run(project, "due", "v0.5")
    assert (due.returncode, due.stdout) == (0, "")
    assert "D-002" in decision_log.document_path.read_text(encoding="utf-8")


def test_a_refused_change_exits_nonzero_and_writes_nothing(decision_log: DecisionLog):
    project = decision_log.root
    run(project, "record", "--question", "Server language?", "--option", "Python", "--chosen", "Python",
        "--rationale", "Why.")
    log, document = decision_log.log_path.read_bytes(), decision_log.document_path.read_bytes()
    refusals = [
        ("answer", "D-001", "--chosen", "Python", "--rationale", "Again."),  # not open
        ("answer", "D-009", "--chosen", "yes", "--rationale", "No such record."),
        ("open", "--question", "Q?", "--option", "a", "--recommend", "b", "--why", "Not an option."),
        ("open", "--question", "Q?", "--option", "a", "--due", "0.5"),
        ("open", "--question", "Q?", "--option", "a", "--link", "url:https://example.com"),
        ("open", "--question", "Q?", "--option", "a", "--recommend", "a"),  # --why missing
        ("supersede", "D-001", "--chosen", "Go", "--rationale", "R.", "--recommend", "Go", "--why", "W."),
        ("record", "--question", "Q?", "--option", "a", "--chosen", "a", "--rationale", "R.",
         "--date", "May"),
    ]
    for arguments in refusals:
        refused = run(project, *arguments)
        assert refused.returncode == 2, arguments
        assert refused.stdout == "" and refused.stderr.startswith("refused: "), arguments
    assert decision_log.log_path.read_bytes() == log
    assert decision_log.document_path.read_bytes() == document


def test_due_exits_nonzero_while_a_decision_is_open_at_the_phase(decision_log: DecisionLog):
    project = decision_log.root
    run(project, "open", "--question", "Host and Origin?", "--option", "yes", "--option", "no",
        "--due", "v0.5")
    run(project, "open", "--question", "Later?", "--option", "a", "--option", "b", "--due", "v0.10")
    early = run(project, "due", "v0.4")
    assert (early.returncode, early.stdout) == (0, "")
    due = run(project, "due", "v0.9")
    assert (due.returncode, due.stdout) == (1, "D-001\topen\tv0.5\tHost and Origin?\n")
    assert run(project, "due", "v0.10").stdout.splitlines()[1].startswith("D-002\t")
    run(project, "answer", "D-001", "--chosen", "yes", "--rationale", "Agreed.")
    assert run(project, "due", "v0.9").returncode == 0


def test_a_skipped_line_is_reported_on_stderr(decision_log: DecisionLog):
    project = decision_log.root
    decision_log.log_path.write_text("not a record\n", encoding="utf-8")
    listed = run(project, "list")
    assert listed.returncode == 0 and listed.stdout == ""
    assert listed.stderr.startswith(".praxora/decisions.jsonl line 1 skipped: ")
