"""The event log's contract (specification/CONTRACTS.md §The event log; ARCHITECTURE.md §Contracts).

The tracker's schema against the catalogue table, the standard-library rule for the tracker and the hooks,
and, as the phase grows, the reduced state, the hooks' registration, the dashboard and the skills' events.
"""

from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

from tracking.tracker import schema

ROOT = Path(__file__).resolve().parents[2]
CONTRACTS = ROOT / "specification" / "CONTRACTS.md"

#: The packages of `tracking/` that the pipeline runs with `python3`, and what each may import from it.
STDLIB_ONLY = {"tracker": {"tracker"}, "hooks": {"tracker", "hooks"}}


def event_log_section() -> str:
    text = CONTRACTS.read_text(encoding="utf-8")
    return text.split("### The event log", 1)[1].split("\n### ", 1)[0]


def imported_modules(path: Path) -> set[str]:
    """The top-level names of every module `path` imports."""
    names: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names |= {alias.name.split(".")[0] for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            names.add(node.module.split(".")[0])
    return names


def tracking_imports(path: Path) -> set[str]:
    """The packages of `tracking/` that the module at `path` imports: `tracking.tracker` → `tracker`."""
    found: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        names = [alias.name for alias in node.names] if isinstance(node, ast.Import) else []
        if isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            names = [node.module]
        found |= {name.split(".")[1] for name in names if name.startswith("tracking.")}
    return found


def test_the_tracker_and_the_hooks_import_only_the_standard_library():
    checked = 0
    for package, allowed in STDLIB_ONLY.items():
        for module in sorted((ROOT / "tracking" / package).glob("*.py")):
            checked += 1
            outside = imported_modules(module) - set(sys.stdlib_module_names) - {"__future__", "tracking"}
            assert not outside, f"{module.relative_to(ROOT)} imports {sorted(outside)}"
            inside = tracking_imports(module) - allowed
            assert not inside, f"{module.relative_to(ROOT)} imports tracking.{sorted(inside)}"
    assert checked, "tracking/tracker/ has no module"


def catalogue_rows() -> list[tuple[list[str], str, str]]:
    """The catalogue table: for each row, its types, its status cell and its data cell."""
    table = event_log_section().split("**The catalogue.**", 1)[1].split("\n\n**", 1)[0]
    rows = []
    for line in table.splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) != 3 or cells[0] in ("Type", "---"):
            continue
        rows.append((re.findall(r"`([a-z_.]+)`", cells[0]), cells[1], cells[2]))
    return rows


def statuses(cell: str) -> frozenset[str]:
    """`ok, fail` → {ok, fail}; `—` → no status."""
    return frozenset() if cell == "—" else frozenset(part.strip() for part in cell.split(","))


def data_keys(cell: str) -> set[str]:
    """The required keys a data cell names: what follows `;` and what is in parentheses explain them."""
    cell = re.sub(r"\([^)]*\)", "", cell.split(";", 1)[0])
    return {key for key in re.findall(r"`([a-z_]+)`", cell)}


def test_the_schema_is_the_contracts_catalogue():
    rows = catalogue_rows()
    named = [event_type for types, _, _ in rows for event_type in types]
    assert sorted(named) == sorted(schema.CATALOGUE), "the schema's types are not the catalogue's"
    for types, status_cell, data_cell in rows:
        # One type: `ok / fail` are its alternatives. Several: one part per type, or one part for all.
        parts = [part.strip() for part in status_cell.split("/")]
        if len(types) == 1:
            parts = [status_cell.replace("/", ",")]
        elif len(parts) == 1:
            parts *= len(types)
        assert len(parts) == len(types), f"{types}: one status per type"
        for event_type, part in zip(types, parts, strict=True):
            assert schema.CATALOGUE[event_type][0] == statuses(part), f"{event_type}: its statuses"
        required = {key for event_type in types for key in schema.CATALOGUE[event_type][1]}
        if len(types) == 1:
            assert data_keys(data_cell) == required, f"{types[0]}: its data keys"
        else:
            named_keys = set(re.findall(r"`([a-z_]+)`", data_cell))
            assert required <= named_keys, f"{types}: the data keys the cell names"


def test_the_schema_names_every_step_of_ship_phase():
    section = event_log_section()
    listed = section.split("`step` is the name of the skill the step runs:", 1)[1].split(".\n", 1)[0]
    assert set(re.findall(r"`([a-z-]+)`", listed)) == set(schema.STEPS)
