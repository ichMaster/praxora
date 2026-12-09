"""The bug log's format (ARCHITECTURE.md §Testing and CI, the bug log; D-025).

Every `vA.B-bugs.md` of `specification/implementation/` has its title, the table of its bugs (id, title,
found, status, fixed in) and one `### BUG-### — {title}` block per bug with every field: found, expected,
actual, steps, cause, fix, test, issue, fixed in, status (the template is in `v0.7-bugs.md` §The format).
Ids are unique across the files; the table and the blocks agree; a `fixed` bug names its commit, its
regression test, which exists, and the release or the phase that fixes it; a `won't fix` names the owner's
decision. Plan rows 32 and 33 of specification/implementation/v0.7-testing.md.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
IMPLEMENTATION = REPO / "specification" / "implementation"

#: The columns of a bug log's table, in order.
COLUMNS = ["Id", "Title", "Found", "Status", "Fixed in"]

#: The fields of a bug's block, in order.
FIELDS = ("Found", "Expected", "Actual", "Steps", "Cause", "Fix", "Test", "Issue", "Fixed in", "Status")

FILE_NAME = re.compile(r"(v\d+\.\d+)-bugs\.md")
BLOCK = re.compile(r"### (BUG-\d{3,}) — (\S.*)")
FIELD = re.compile(r"- \*\*([^*]+):\*\*(.*)")
BUG_ID = re.compile(r"BUG-\d{3,}")
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
COMMIT = re.compile(r"\b[0-9a-f]{7,40}\b")
TEST = re.compile(r"`?(tests/[\w/.-]+\.py)::(test_\w+)`?")
RELEASE = re.compile(r"`?v\d+\.\d+(\.\d+)?`?")
STATUSES = ("open", "fixed", "won't fix")
WONT_FIX = re.compile(r"won't fix \(D-\d{3,}\)")


@dataclass
class Log:
    """One bug log as read: its table's rows and its blocks, by id in file order, and what is wrong in it."""

    name: str
    rows: list[dict[str, str]] = field(default_factory=list)
    blocks: list[dict[str, str]] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)


def cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def read_log(name: str, text: str) -> Log:
    """The table and the blocks of one bug log; what is fenced (the format's template) is not read."""
    log = Log(name)
    match = FILE_NAME.fullmatch(name)
    lines = text.splitlines()
    if match is None:
        log.problems.append(f"{name}: a bug log is named vA.B-bugs.md")
    elif not lines or lines[0] != f"# {match.group(1)} — Bugs":
        log.problems.append(f"{name}: its first line is not '# {match.group(1)} — Bugs'")
    fenced, table, block = False, None, None
    headers = 0
    for line in lines:
        if line.startswith("```"):
            fenced, table, block = not fenced, None, None
            continue
        if fenced:
            continue
        if line.startswith("|") and cells(line) == COLUMNS:
            headers, table = headers + 1, []
            continue
        if table is not None and line.startswith("|"):
            row = cells(line)
            if set("".join(row)) <= set("-: "):
                continue  # the separator line
            if len(row) != len(COLUMNS):
                log.problems.append(f"{name}: a table row has {len(row)} cells, not {len(COLUMNS)}: {line}")
                continue
            log.rows.append(dict(zip(COLUMNS, row, strict=True)))
            continue
        table = None
        heading = BLOCK.fullmatch(line)
        if heading:
            block = {"Id": heading.group(1), "Title": heading.group(2).strip()}
            log.blocks.append(block)
            continue
        if line.startswith("#"):
            block = None
            continue
        found = FIELD.fullmatch(line)
        if block is not None and found:
            label, value = found.group(1).strip(), found.group(2).strip()
            if label in block:
                log.problems.append(f"{name}: {block['Id']} has {label} more than once")
            block[label] = value
    if headers != 1:
        log.problems.append(f"{name}: it has {headers} tables of bugs, not one with the columns {COLUMNS}")
    return log


def names_a_test(reference: str, repo: Path) -> bool:
    match = TEST.search(reference)
    if match is None:
        return False
    path = repo / match.group(1)
    return path.is_file() and f"def {match.group(2)}(" in path.read_text(encoding="utf-8")


def block_problems(name: str, block: dict[str, str], repo: Path) -> list[str]:
    """What is wrong in one bug's block."""
    bug = block["Id"]
    problems = [f"{name}: {bug} has no {label}" for label in FIELDS if not block.get(label)]
    status = block.get("Status", "")
    if status and status not in ("open", "fixed") and not WONT_FIX.fullmatch(status):
        problems.append(f"{name}: {bug}'s status {status!r} is not open, fixed or won't fix (D-###)")
    if block.get("Found") and not DATE.match(block["Found"]):
        problems.append(f"{name}: {bug}'s Found does not start with its date")
    if status == "fixed":
        if not COMMIT.search(block.get("Fix", "")):
            problems.append(f"{name}: {bug} is fixed but its Fix names no commit")
        if not names_a_test(block.get("Test", ""), repo):
            problems.append(f"{name}: {bug} is fixed but its Test names no regression test that exists")
        if not RELEASE.fullmatch(block.get("Fixed in", "")):
            problems.append(f"{name}: {bug} is fixed but its Fixed in names no release or phase")
    return problems


def problems_of(logs: list[Log], repo: Path = REPO) -> list[str]:
    """What is wrong in the bug logs, each file alone and all of them together."""
    problems = [problem for log in logs for problem in log.problems]
    for kind, key in (("row", "rows"), ("block", "blocks")):
        counted = Counter(item["Id"] for log in logs for item in getattr(log, key))
        problems += [f"{bug} has a {kind} more than once" for bug, count in counted.items() if count > 1]
    for log in logs:
        rows = {row["Id"]: row for row in log.rows}
        blocks = {block["Id"]: block for block in log.blocks}
        for row in log.rows:
            if not BUG_ID.fullmatch(row["Id"]):
                problems.append(f"{log.name}: a table row's id {row['Id']!r} is not BUG-###")
            elif row["Id"] not in blocks:
                problems.append(f"{log.name}: {row['Id']} has a row in the table and no block")
            if row["Status"] not in STATUSES:
                problems.append(f"{log.name}: {row['Id']}'s status in the table is not one of {STATUSES}")
        for bug, block in blocks.items():
            problems += block_problems(log.name, block, repo)
            row = rows.get(bug)
            if row is None:
                problems.append(f"{log.name}: {bug} has a block and no row in the table")
                continue
            found = block.get("Found", "").split(";")[0].strip()
            status = block.get("Status", "").split(" (")[0]
            pairs = (("Title", block["Title"]), ("Found", found), ("Status", status),
                     ("Fixed in", block.get("Fixed in", "")))
            problems += [
                f"{log.name}: {bug}'s {label} in the table, {row[label]!r}, is not its block's, {value!r}"
                for label, value in pairs
                if row[label].strip("`") != value.strip("`")
            ]
    return problems


def read_logs(paths: list[Path]) -> list[Log]:
    return [read_log(path.name, path.read_text(encoding="utf-8")) for path in paths]


def test_every_bug_log_has_its_table_and_its_blocks():
    paths = sorted(IMPLEMENTATION.glob("*-bugs.md"))
    assert "v0.7-bugs.md" in [path.name for path in paths]
    assert problems_of(read_logs(paths)) == []


# ── A planted fault ──────────────────────────────────────────────────────────────────────────────────

THIS_TEST = "tests/contract/test_bug_log.py::test_every_bug_log_has_its_table_and_its_blocks"

OPEN = {
    "Id": "BUG-001", "Title": "The chat stops after a long reply",
    "Found": "2026-12-10; v0.7.0, the Chat tab",
    "Expected": "the reply ends with its result", "Actual": "the spinner stays",
    "Steps": "ask for a long reply", "Cause": "unknown", "Fix": "none yet", "Test": "none yet",
    "Issue": "none yet", "Fixed in": "—", "Status": "open",
}
FIXED = {
    **OPEN, "Id": "BUG-002", "Title": "A denied edit is written anyway", "Cause": "the callback allowed it",
    "Fix": "4293321", "Test": f"`{THIS_TEST}`", "Issue": "PRAX-030", "Fixed in": "v0.7.1", "Status": "fixed",
}


def log_text(version: str, bugs: list[dict[str, str]], *, rows: list[dict[str, str]] | None = None) -> str:
    """A bug log with a row and a block per bug of `bugs` (the rows of `rows` instead, when given)."""
    table = [
        f"| {bug['Id']} | {bug['Title']} | {bug['Found'].split(';')[0]} | {bug['Status'].split(' (')[0]} | "
        f"{bug['Fixed in']} |"
        for bug in (rows if rows is not None else bugs)
    ]
    blocks = [
        "\n".join([f"### {bug['Id']} — {bug['Title']}"]
                  + [f"- **{label}:** {bug[label]}" for label in FIELDS if label in bug])
        for bug in bugs
    ]
    return "\n".join([
        f"# {version} — Bugs", "", "| Id | Title | Found | Status | Fixed in |",
        "|----|-------|-------|--------|----------|", *table, "", "## Bugs", "", *blocks, "",
    ])


def test_a_bug_log_with_a_planted_fault_fails(tmp_path):
    def problems(*files: tuple[str, str]) -> list[str]:
        paths = []
        for name, text in files:
            (tmp_path / name).write_text(text, encoding="utf-8")
            paths.append(tmp_path / name)
        found = problems_of(read_logs(paths))
        for path in paths:
            path.unlink()
        return found

    assert problems(("v9.1-bugs.md", log_text("v9.1", [OPEN, FIXED]))) == []

    no_steps = {key: value for key, value in OPEN.items() if key != "Steps"}
    assert problems(("v9.1-bugs.md", log_text("v9.1", [no_steps, FIXED]))) == [
        "v9.1-bugs.md: BUG-001 has no Steps"
    ]
    reused = {**FIXED, "Id": "BUG-001"}
    twice = problems(("v9.1-bugs.md", log_text("v9.1", [OPEN, reused])))
    assert "BUG-001 has a block more than once" in twice
    across = problems(("v9.1-bugs.md", log_text("v9.1", [OPEN])), ("v9.2-bugs.md", log_text("v9.2", [OPEN])))
    assert {"BUG-001 has a row more than once", "BUG-001 has a block more than once"} <= set(across)
    no_block = log_text("v9.1", [OPEN], rows=[OPEN, {**OPEN, "Id": "BUG-003"}])
    assert problems(("v9.1-bugs.md", no_block)) == [
        "v9.1-bugs.md: BUG-003 has a row in the table and no block"
    ]
    untested = {**FIXED, "Test": "none yet"}
    assert problems(("v9.1-bugs.md", log_text("v9.1", [OPEN, untested]))) == [
        "v9.1-bugs.md: BUG-002 is fixed but its Test names no regression test that exists"
    ]
    gone = {**FIXED, "Test": "`tests/contract/test_bug_log.py::test_that_is_not_there`"}
    assert problems(("v9.1-bugs.md", log_text("v9.1", [gone]))) == [
        "v9.1-bugs.md: BUG-002 is fixed but its Test names no regression test that exists"
    ]
    disagree = log_text("v9.1", [FIXED], rows=[{**FIXED, "Status": "open"}])
    assert problems(("v9.1-bugs.md", disagree)) == [
        "v9.1-bugs.md: BUG-002's Status in the table, 'open', is not its block's, 'fixed'"
    ]
    wont = {**OPEN, "Status": "won't fix"}
    assert problems(("v9.1-bugs.md", log_text("v9.1", [wont]))) == [
        "v9.1-bugs.md: BUG-001's status \"won't fix\" is not open, fixed or won't fix (D-###)"
    ]
    assert problems(("v9.1-bugs.md", log_text("v9.1", [{**OPEN, "Status": "won't fix (D-090)"}]))) == []
    assert problems(("v9.1-bugs.md", "# v9.1 — Bugs\n")) == [
        "v9.1-bugs.md: it has 0 tables of bugs, not one with the columns "
        "['Id', 'Title', 'Found', 'Status', 'Fixed in']"
    ]
