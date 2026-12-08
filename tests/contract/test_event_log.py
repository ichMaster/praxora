"""The event log's contract (specification/CONTRACTS.md §The event log; ARCHITECTURE.md §Contracts).

The tracker's schema against the catalogue table, the standard-library rule for the tracker and the hooks,
and, as the phase grows, the reduced state, the hooks' registration, the dashboard and the skills' events.
"""

from __future__ import annotations

import ast
import json
import re
import sys
import tomllib
from collections import Counter
from pathlib import Path
from typing import Any

import yaml

from tests.tracking.conftest import GOLDEN, golden_lines, golden_state
from tracking.tracker import reduce, schema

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


#: The golden runs that end with nodes still open: a run its session left, and the open part of `quarantine`.
LEFT_OPEN = {"aborted", "quarantine"}


Tally = Counter[tuple[str, str]]


def lifecycle(name: str) -> tuple[Tally, Tally, Tally]:
    """A golden run's starts, ends and stand-alone skips, by family and scope."""
    starts: Tally = Counter()
    ends: Tally = Counter()
    alone: Tally = Counter()
    for line in golden_lines(name):
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if schema.validate(event):
            continue
        event_type = event["type"]
        key = (schema.family(event_type), json.dumps(event["scope"], sort_keys=True))
        last = event_type.split(".")[-1] if event_type.count(".") == 1 else ""
        if last == "start":
            starts[key] += 1
        elif last in ("end", "skipped") or event_type == "run.aborted":
            (ends if key in starts else alone)[key] += 1
    return starts, ends, alone


def test_every_start_has_one_end_in_its_scope():
    for name in GOLDEN:
        starts, ends, alone = lifecycle(name)
        assert starts, name
        assert all(count == 1 for count in starts.values()), f"{name}: a scope started twice"
        assert all(count == 1 for count in ends.values()), f"{name}: a scope ended twice"
        assert all(family in ("phase", "harden") for family, _ in alone), f"{name}: an end with no start"
        if name not in LEFT_OPEN:
            assert set(ends) == set(starts), f"{name}: {sorted(set(starts) - set(ends))} never ended"
        else:
            assert set(starts) - set(ends), f"{name} leaves nothing open"


def runs_example(route: str) -> dict[str, Any]:
    """The JSON example of a route in CONTRACTS.md §Runs."""
    section = CONTRACTS.read_text(encoding="utf-8").split("### Runs (v0.17)", 1)[1].split("\n### ", 1)[0]
    block = section.split(f"**`{route}`:**", 1)[1].split("```json", 1)[1].split("```", 1)[0]
    return json.loads(block)


def test_the_reduced_state_has_the_shape_of_the_runs_contract():
    example = runs_example("GET /api/runs/{run_id}")
    listed = runs_example("GET /api/runs")["runs"][0]
    state = golden_state("waves")
    assert set(example) <= set(state) and set(listed) <= set(state)
    assert set(example["header"]) <= set(state["header"])
    assert set(state["kpi"]) == set(example["kpi"])
    assert isinstance(state["seq"], int) and isinstance(state["set_aside"], int)
    eta = state["header"]["eta"]
    assert set(eta) == {"low_s", "high_s", "reviews_s"}
    assert all(isinstance(value, int) for value in eta.values())
    assert state["status"] in ("running", "ok", "fail")

    def walk(tree: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [found for node in tree for found in (node, *walk(node["children"]))]

    example_issue = walk(example["tree"])[-1]["issue"]
    shown = walk(state["tree"])
    assert {node["kind"] for node in shown} == {"version", "phase", "step", "wave", "issue", "finding"}
    for node in shown:
        assert {"kind", "id", "status", "reason", "started", "ended", "children"} <= set(node), node["id"]
        assert node["status"] in reduce.STATUSES and node["kind"] in reduce.NODE_FAMILIES
        if node["kind"] == "issue":
            assert set(example_issue) <= set(node["issue"]), node["id"]
        if node["kind"] == "finding":
            assert set(node["finding"]) == set(reduce.FINDING_FIELDS) and not node["children"], node["id"]
        if node["kind"] == "step" and node["id"] in reduce.REVIEW_STEPS:
            assert {"findings", "fixed", "deferred", "open", "runs", "red_runs"} <= set(node["review"])
    section = CONTRACTS.read_text(encoding="utf-8").split("### Runs (v0.17)", 1)[1].split("\n### ", 1)[0]
    for panel in ("panels", *reduce.PANELS):
        assert f"`{panel}`" in section, f"CONTRACTS.md §Runs does not name {panel}"
    assert tuple(state["panels"]) == reduce.PANELS


SETTINGS = ROOT / ".claude" / "settings.json"

#: The monitor's hooks: the event, its matcher (None: the event takes none) and its script.
MONITOR_HOOKS = (
    ("PostToolUse", "Bash|Write|Edit", "tracking/hooks/on_tool_use.py"),
    ("PostToolUseFailure", "Bash|Write|Edit", "tracking/hooks/on_tool_use.py"),
    ("SessionEnd", None, "tracking/hooks/on_session_end.py"),
)

#: The project's own hooks, which the monitor's are registered beside: the event and the verb.
PROJECT_HOOKS = (("PreToolUse", "protect"), ("PostToolUse", "lint"))

#: The plugins the owner's trial runs the hooks with (docs/ANTHROPIC-ENGINEERING-SKILLS.md §5.4).
PLUGINS = ("security-guidance@claude-plugins-official", "claude-security@claude-plugins-official")


def test_the_settings_register_the_monitors_hooks_beside_the_projects_own():
    settings = json.loads(SETTINGS.read_text(encoding="utf-8"))
    hooks = settings["hooks"]
    assert not {"Stop", "SubagentStop"} & set(hooks), "a Stop hook would abort a run that waits for the owner"
    for event, matcher, script in MONITOR_HOOKS:
        entries = [entry for entry in hooks[event] if any(script in one["command"] for one in entry["hooks"])]
        assert len(entries) == 1, f"{script} is registered {len(entries)} times on {event}"
        assert entries[0].get("matcher") == matcher, event
        [hook] = entries[0]["hooks"]
        assert hook["type"] == "command" and hook["command"] == f'python3 -I "$CLAUDE_PROJECT_DIR/{script}"'
        timeout = hook.get("timeout")
        assert isinstance(timeout, int) and 0 < timeout <= 10, f"{script} has no short timeout"
        assert (ROOT / script).is_file(), script
    for event, verb in PROJECT_HOOKS:
        commands = [hook["command"] for entry in hooks[event] for hook in entry["hooks"]]
        assert any(command.endswith(f"project_hooks.py\" {verb}") for command in commands), verb
    every = [hook["command"] for entries in hooks.values() for entry in entries for hook in entry["hooks"]]
    assert all('"$CLAUDE_PROJECT_DIR/' in command for command in every), "a hook with a relative path"
    plugins = settings["enabledPlugins"]
    assert all(plugins.get(name) is True for name in PLUGINS) and all(plugins.values()), plugins


#: The web packages, which only the dashboard imports.
WEB = {"fastapi", "uvicorn", "starlette", "websockets"}


def test_the_dashboard_binds_to_localhost_on_its_own_port(monkeypatch, capsys):
    import uvicorn

    from tracking.dashboard import __main__ as start
    from tracking.dashboard import server

    started: list[dict[str, Any]] = []
    monkeypatch.setattr(uvicorn, "run", lambda app, **options: started.append(options))
    assert start.main([]) == 0 and start.main(["--port", "0"]) == 0
    bound = [(options["host"], options["port"]) for options in started]
    assert bound == [("127.0.0.1", 8420), ("127.0.0.1", 0)]
    assert (server.HOST, server.PORT) == ("127.0.0.1", 8420)
    assert "The run monitor: http://127.0.0.1:8420" in capsys.readouterr().out
    page_tests = (ROOT / "tests" / "page" / "test_dashboard_page.py").read_text(encoding="utf-8")
    assert 'host="127.0.0.1", port=0' in page_tests, "the tests use port 0, never 8420"
    for module in sorted((ROOT / "tracking" / "dashboard").glob("*.py")):
        assert "app" not in imported_modules(module), module.name


def test_nothing_in_tracking_imports_from_app():
    checked = 0
    for module in sorted((ROOT / "tracking").rglob("*.py")):
        checked += 1
        names = imported_modules(module)
        where = module.relative_to(ROOT)
        assert "app" not in names, f"{where} imports from app/"
        if where.parts[1] != "dashboard":
            assert not names & WEB, f"{where} imports {sorted(names & WEB)}"
    assert checked > 10
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    listed = {re.split(r"[<>=\[ ]", requirement, maxsplit=1)[0] for requirement in project["dependencies"]}
    assert {"fastapi", "uvicorn", "websockets"} <= listed


SKILLS = ROOT / ".claude" / "skills"

#: The events each delivery skill writes through the configured emit command (ROADMAP.md §v0.4; the skills'
#: Events sections). `ship-phase` writes the run's frame; the run's own start, resume and end go through the
#: run context's command, which it names as `{run}`.
EMITS = {
    "ship-phase": {
        "run.estimate", "version.start", "version.end", "phase.start", "phase.end", "phase.skipped",
        "step.start", "step.end", "step.held", "step.skipped", "gate.blocked",
    },
    "generate-issues": {"phase.decomposed"},
    "upload-issues": {"issue.uploaded"},
    "execute-issues": {
        "wave.start", "wave.end", "issue.start", "issue.implement.end", "issue.validate.end", "issue.commit",
        "issue.merged", "issue.sent_back", "issue.failed", "issue.question", "issue.blocked", "issue.closed",
        "issue.end",
    },
    "review-and-fix-issues": {
        "finding.raised", "finding.classified", "finding.validate.end", "finding.fixed", "finding.deferred",
    },
    "harden-findings": {
        "harden.start", "harden.end", "harden.skipped", "harden.finding.fixed", "harden.finding.held",
    },
    "release-version": {"release.tagged", "release.pushed"},
}

#: An event type written in a skill: a family of the catalogue, then its name, in backticks.
NAMED_TYPE = re.compile(r"`((?:" + "|".join(schema.LEVELS) + r")\.[a-z_]+(?:\.[a-z_]+)*)`")


def skill_text(name: str) -> str:
    return (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")


def config_keys(node: Any, prefix: str = "") -> set[str]:
    """Every dotted key of the pipeline configuration: `release.version_file` names no event."""
    if not isinstance(node, dict):
        return set()
    keys = set()
    for key, value in node.items():
        keys |= {prefix + key} | config_keys(value, f"{prefix}{key}.")
    return keys


def test_each_skill_emits_its_events():
    config = yaml.safe_load((ROOT / ".claude" / "pipeline" / "config.yaml").read_text(encoding="utf-8"))
    not_events = config_keys(config)
    for name, types in EMITS.items():
        text = skill_text(name)
        assert "`runs.emit`" in text and "{emit}" in text, f"{name} does not read the emit command"
        assert f"--emitter skill:{name}" in text, f"{name} writes under another emitter"
        assert re.search(r"always exits? 0", text), f"{name} does not say that an event never stops its step"
        missing = sorted(event for event in types if f"`{event}`" not in text and event not in text)
        assert not missing, f"{name} does not write {missing}"
    named = set()
    for path in sorted(SKILLS.glob("*/SKILL.md")):
        named |= set(NAMED_TYPE.findall(path.read_text(encoding="utf-8"))) - not_events
    assert named, "no skill names an event"
    unknown = sorted(named - schema.CATALOGUE.keys())
    assert not unknown, f"the skills name events the catalogue lacks: {unknown}"
    # The hook writes `tool.used`; the run context's command writes the run's start, resume and end.
    hooked = {"tool.used", "run.start", "run.resumed", "run.end", "run.aborted"}
    unwritten = schema.CATALOGUE.keys() - set().union(*EMITS.values()) - hooked
    assert not unwritten, f"no skill writes {sorted(unwritten)}"


def test_ship_phase_asks_to_resume_and_forks_write_to_the_main_log():
    ship = skill_text("ship-phase")
    assert "`runs.run`" in ship, "ship-phase reads the run context's command"
    for said in ("`{run} pending`", "`{run} resume <run-id>`", "`{run} new …`", "`{run} start …`",
                 "{run} finish", "**resume**", "**new**", "Never choose for them"):
        assert said in ship, f"ship-phase does not say {said!r}"
    assert "`runs.reconcile`" in ship, "ship-phase reads the reconcile command"
    report, end = ship.split("### Step 2: REPORT", 1)[1].split("### Step 3:", 1)
    assert "`{reconcile}`" in report, "each phase's report has its run reconciled so far (D-059)"
    assert "`{reconcile} <run-id>`" in end.split("## Important Rules")[0], "the run is reconciled at its end"
    start = ship.index("**An unfinished run.**")
    assert start < ship.index("**Confirm the plan once.**") < ship.index("`{run} resume <run-id>`"), (
        "the unfinished run is found first, the owner chooses at the confirmation, and the run starts after"
    )
    execute = skill_text("execute-issues")
    said = " ".join(execute.split())
    assert "neither has an issue Step 3 closes" in said, "an issue closed in the owner's trial has no wave"
    brief = execute.split("**The fork brief:**", 1)[1].split("```", 2)[1]
    assert "{emit}" in brief and "--emitter skill:execute-issues" in brief and "{scope}" in brief
    assert "orchestrator's working tree" in brief and "never to a log of your own" in brief
    for event in ("issue.implement.end", "issue.validate.end", "issue.commit"):
        assert event in brief, f"the fork brief does not write {event}"
    assert "step=execute-issues,wave=k,issue={prefix}-###" in execute, "the fork's scope carries its wave"
