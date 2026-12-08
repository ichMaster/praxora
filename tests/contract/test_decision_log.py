"""The decision log's contract (CONTRACTS.md §`.praxora/decisions.jsonl`): module, example, writer."""

from __future__ import annotations

import ast
import json
import re
import sys
from pathlib import Path

import yaml

from tracking.decisions import check, parse, render

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "tracking" / "decisions"
FILES = ("decisions.jsonl", "DECISIONS.md")
HOOK = ROOT / ".claude" / "hooks" / "project_hooks.py"  # names them to refuse a hand edit
CONFIG = ROOT / ".claude" / "pipeline" / "config.yaml"
DECISIONS = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))["decisions"]
DECISION_ID = re.compile(r"\bD-\d{3,}\b")


def repository_state():
    """The repository's own decision log, read as the command reads it."""
    return parse((ROOT / DECISIONS["log"]).read_bytes())


def specification_documents() -> list[Path]:
    """The documents that state decisions: the specification, its design notes and features, and CLAUDE.md."""
    specification = ROOT / "specification"
    documents = [*specification.glob("*.md"), specification / "design" / "README.md"]
    documents += [*(specification / "features").glob("*.md"), ROOT / "CLAUDE.md"]
    return sorted(path for path in documents if path != ROOT / DECISIONS["document"])


def without_code(text: str) -> str:
    """The text outside fenced code blocks: an example in a code block is not a reference."""
    return re.sub(r"^```.*?^```", "", text, flags=re.MULTILINE | re.DOTALL)


def imported_modules(path: Path) -> set[str]:
    """The top-level names of every module a Python file imports."""
    names: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            names.add(node.module.split(".")[0])
    return names


def test_the_decision_log_imports_only_the_standard_library():
    modules = sorted(PACKAGE.glob("*.py"))
    assert modules, "tracking/decisions/ has no module"
    for module in modules:
        outside = {
            name for name in imported_modules(module)
            if name not in sys.stdlib_module_names and name not in {"__future__", "tracking"}
        }
        assert not outside, f"{module.relative_to(ROOT)} imports {sorted(outside)}"
        imports = re.findall(r"^\s*(?:from|import)\s+tracking\.(\w+)", module.read_text(), re.MULTILINE)
        assert set(imports) <= {"decisions"}, f"{module.relative_to(ROOT)} imports tracking.{imports}"


def test_the_contracts_example_is_a_valid_record():
    text = (ROOT / "specification" / "CONTRACTS.md").read_text(encoding="utf-8")
    section = text.split("### `.praxora/decisions.jsonl`", 1)[1].split("\n### ", 1)[0]
    example = re.search(r"```json\n(.*?)\n```", section, re.DOTALL)
    assert example, "CONTRACTS.md §`.praxora/decisions.jsonl` has no ```json example"
    check(json.loads(example.group(1)))


WRITES = {"open", "write", "write_text", "write_bytes", "replace", "rename", "unlink"}


def calls(path: Path) -> set[str]:
    """The names of the functions and methods the module at `path` calls."""
    names = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Call):
            func = node.func
            names.add(func.id if isinstance(func, ast.Name) else getattr(func, "attr", ""))
    return names


def test_only_the_decision_log_writes_its_files():
    writers = []
    for folder in ("app", "tracking", ".claude/hooks"):
        for path in sorted((ROOT / folder).rglob("*.py")):
            if PACKAGE in path.parents or path == HOOK:
                continue
            text = path.read_text(encoding="utf-8")
            writers += [f"{path.relative_to(ROOT)} names {name}" for name in FILES if name in text]
    assert writers == [], "only tracking/decisions/ writes the decision log and DECISIONS.md"


def test_the_hook_names_the_files_only_to_refuse_an_edit_of_them():
    assert calls(HOOK) & WRITES == set(), "the protect hook refuses an edit; it never writes a file"


def test_the_fork_brief_forbids_writing_the_decision_log():
    skills = ROOT / ".claude" / "skills"
    execute = (skills / "execute-issues" / "SKILL.md").read_text(encoding="utf-8")
    brief = execute.split("**The fork brief:**", 1)[1].split("```", 2)[1]
    assert "do not run /decision or write the decision log or its document" in " ".join(brief.split())
    decision = " ".join((skills / "decision" / "SKILL.md").read_text(encoding="utf-8").split())
    assert "**Only through the command.** The log and the document are written by `{command}`" in decision
    assert "**Only the orchestrating session.** A fork never runs this skill." in decision


def test_every_line_of_the_repositorys_log_is_a_valid_record():
    state = repository_state()
    assert state.skipped == [], [f"line {skipped.line}: {skipped.reason}" for skipped in state.skipped]
    assert state.records, "the repository's decision log has no record"
    numbers = range(1, len(state.records) + 1)
    assert [record["id"] for record in state.records] == [f"D-{n:03d}" for n in numbers]


def test_the_repositorys_decisions_md_is_generated_from_its_log():
    document = (ROOT / DECISIONS["document"]).read_text(encoding="utf-8")
    assert document == render(repository_state(), DECISIONS["log"], DECISIONS["document"])


def test_every_id_the_specification_names_is_a_record():
    known = {record["id"] for record in repository_state().records}
    unknown = [
        f"{path.relative_to(ROOT)} names {ident}"
        for path in specification_documents()
        for ident in sorted(set(DECISION_ID.findall(without_code(path.read_text(encoding="utf-8")))))
        if ident not in known
    ]
    assert unknown == []


def test_every_document_a_record_links_names_its_id():
    # Only the records that stand: a superseded record's places name its successor instead (the decision
    # skill, Step 3), and the successor carries the links that stand.
    missing = [
        f"{link['ref']} does not name {record['id']}"
        for record in repository_state().records
        if record["status"] != "superseded"
        for link in record["links"]
        if link["kind"] == "document" and record["id"] not in (ROOT / link["ref"]).read_text(encoding="utf-8")
    ]
    assert missing == []


def open_questions(path: Path) -> list[str]:
    """The items of a document's Open questions section, each with its lines joined."""
    text = path.read_text(encoding="utf-8")
    section = text.split("\n## Open questions\n", 1)[1].split("\n## ", 1)[0]
    return [" ".join(("- [" + item).split()) for item in section.split("\n- [")[1:]]


def test_every_open_question_of_vision_links_an_open_record():
    """VISION's open items, and the feature documents', link open records; decided items name decided ones."""
    statuses = {record["id"]: record["status"] for record in repository_state().records}
    documents = [ROOT / "specification" / "VISION.md"]
    documents += sorted(path for path in (ROOT / "specification" / "features").glob("*.md")
                        if "\n## Open questions\n" in path.read_text(encoding="utf-8"))
    wrong = []
    for path in documents:
        for item in open_questions(path):
            wanted = "open" if item.startswith("- [ ]") else "decided"
            named = [statuses.get(ident) for ident in DECISION_ID.findall(item)]
            if wanted not in named:
                wrong.append(f"{path.name}: {item[:70]}… names no {wanted} record")
    assert wrong == []
