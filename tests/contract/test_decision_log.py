"""The decision log's contract (CONTRACTS.md §`.praxora/decisions.jsonl`): module, example, writer."""

from __future__ import annotations

import ast
import json
import re
import sys
from pathlib import Path

from tracking.decisions import check

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "tracking" / "decisions"
FILES = ("decisions.jsonl", "DECISIONS.md")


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


def test_only_the_decision_log_writes_its_files():
    writers = []
    for folder in ("app", "tracking", ".claude/hooks"):
        for path in sorted((ROOT / folder).rglob("*.py")):
            if PACKAGE in path.parents:
                continue
            text = path.read_text(encoding="utf-8")
            writers += [f"{path.relative_to(ROOT)} names {name}" for name in FILES if name in text]
    assert writers == [], "only tracking/decisions/ writes the decision log and DECISIONS.md"


def test_the_fork_brief_forbids_writing_the_decision_log():
    skills = ROOT / ".claude" / "skills"
    execute = (skills / "execute-issues" / "SKILL.md").read_text(encoding="utf-8")
    brief = execute.split("**The fork brief:**", 1)[1].split("```", 2)[1]
    assert "do not run /decision or write the decision log or its document" in " ".join(brief.split())
    decision = " ".join((skills / "decision" / "SKILL.md").read_text(encoding="utf-8").split())
    assert "**Only through the command.** The log and the document are written by `{command}`" in decision
    assert "**Only the orchestrating session.** A fork never runs this skill." in decision
