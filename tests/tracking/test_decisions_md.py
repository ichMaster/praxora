"""`specification/DECISIONS.md`, generated from the log (CONTRACTS.md §`.praxora/decisions.jsonl`)."""

from __future__ import annotations

import shutil
from pathlib import Path

from tracking.decisions import DOCUMENT, LOG, DecisionLog, parse, render

GOLDEN = Path(__file__).parent / "golden"

OPEN_HEADER = "| Id | Question | Options | Recommended | Due | Links |"
DECIDED_HEADER = "| Id | Date | Question | Chosen | By | Rationale | Links |"


def rows(text: str, section: str) -> list[list[str]]:
    """The table rows of one section, each as its cells, without the header and the rule."""
    body = text.split(f"## {section}\n", 1)[1].split("\n## ", 1)[0]
    table = [line for line in body.splitlines() if line.startswith("| ")][1:]
    return [[cell.strip() for cell in line.strip("|").split(" | ")] for line in table]


def test_decisions_md_matches_its_golden_file():
    state = parse((GOLDEN / "decisions.jsonl").read_bytes())
    assert [skipped.line for skipped in state.skipped] == [4]  # the torn line is reported and skipped
    expected = (GOLDEN / "DECISIONS.md").read_text(encoding="utf-8")
    assert render(state, LOG, DOCUMENT) == expected


def test_decisions_md_generated_twice_is_the_same_file(tmp_path):
    (tmp_path / ".praxora").mkdir()
    shutil.copyfile(GOLDEN / "decisions.jsonl", tmp_path / LOG)
    log = DecisionLog(tmp_path)
    log.generate()
    first = log.document_path.read_bytes()
    log.generate()
    assert log.document_path.read_bytes() == first
    assert first == (GOLDEN / "DECISIONS.md").read_bytes()
    assert not list(log.document_path.parent.glob(".*.tmp"))  # the temporary file is replaced, not left


def test_decisions_md_has_its_header_sections_and_order(decision_log):
    first = decision_log.open(question="Host and Origin?", options=["yes", "no"], due="v0.5")
    second = decision_log.open(question="Run monitor port?", options=["8420", "free"])
    third = decision_log.open(question="Keep runs?", options=["30 days", "forever"])
    decision_log.answer(third["id"], "forever", "Runs are small.")  # decided first
    old = decision_log.record("Server language?", ["Python"], "Python", "Why.", day="2026-12-01")
    decision_log.answer(first["id"], "yes", "Agreed.")  # decided last
    text = decision_log.document_path.read_text(encoding="utf-8")
    generated = "_Generated from `.praxora/decisions.jsonl` by `tracking/decisions`; never edited by hand._"
    assert text.splitlines()[0] == generated
    assert text.index("## Open") < text.index("## Decided")
    assert OPEN_HEADER in text.split("## Decided")[0] and DECIDED_HEADER in text.split("## Decided")[1]
    assert [row[0] for row in rows(text, "Open")] == [second["id"]]
    assert [row[0] for row in rows(text, "Decided")] == [first["id"], third["id"], old["id"]]
    assert [row[1] for row in rows(text, "Decided")] == ["2026-12-07", "2026-12-07", "2026-12-01"]


def test_decisions_md_says_none_for_an_empty_section(decision_log):
    decision_log.record("Server language?", ["Python"], "Python", "Why.")
    text = decision_log.document_path.read_text(encoding="utf-8")
    assert text.split("## Open\n", 1)[1].split("\n## ")[0].strip() == "None."


def test_a_superseded_record_keeps_its_row_with_its_successor(decision_log):
    old = decision_log.record("Server language?", ["Python", "TypeScript"], "Python", "The SDK is Python.")
    new, _ = decision_log.supersede(old["id"], "TypeScript", "The web client grew.")
    decided = {row[0]: row for row in rows(decision_log.document_path.read_text(encoding="utf-8"), "Decided")}
    assert decided[old["id"]][3] == f"Python; superseded by {new['id']}"
    assert decided[old["id"]][5] == "The SDK is Python."
    assert decided[new["id"]][3] == "TypeScript"
