"""The reducer (tracking/tracker/reduce.py): a run's lines become its state, the same every time."""

from __future__ import annotations

import ast
import builtins
import json
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest

from tests.tracking.conftest import GOLDEN, GOLDEN_RUNS, golden_lines, golden_now, golden_state
from tracking.tracker import reduce as reducer
from tracking.tracker import schema
from tracking.tracker.reduce import Reducer, empty_state, parse_ts, reduce

ROOT = Path(__file__).resolve().parents[2]


def nodes(tree: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Every node of the tree, depth first."""
    found: list[dict[str, Any]] = []
    for node in tree:
        found.append(node)
        found.extend(nodes(node["children"]))
    return found


def find(state: dict[str, Any], kind: str, node_id: str) -> list[dict[str, Any]]:
    return [node for node in nodes(state["tree"]) if node["kind"] == kind and node["id"] == node_id]


def at(lines: list[str], count: int) -> dict[str, Any]:
    """The state after the first `count` lines, at the moment of the last of them."""
    return reduce(lines[:count], parse_ts(json.loads(lines[count - 1])["ts"]))


@pytest.mark.parametrize("name", GOLDEN)
def test_each_golden_run_reduces_to_its_golden_state(name):
    assert reduce(golden_lines(name), golden_now(name)) == golden_state(name)


def test_a_line_with_a_malformed_scope_is_quarantined_with_its_line_number():
    lines = golden_lines("quarantine")
    state = reduce(lines, golden_now("quarantine"))
    assert state["seq"] == 9 and state["set_aside"] == 3 and state["torn"] is True
    assert [entry["line"] for entry in state["quarantine"]] == [4, 6, 7]
    malformed, not_open, not_json = (entry["reason"] for entry in state["quarantine"])
    assert "scope.phase '0.12'" in malformed
    assert not_open == "names step execute-issues, which is not open"
    assert not_json == "not JSON"
    # the rest of the run is read, and the set-aside lines changed nothing
    assert state["header"]["running"] == ["v0", "v0.12", "generate-issues"]
    clean = [line for number, line in enumerate(lines, 1) if number not in (4, 6, 7)]
    without = reduce(clean, golden_now("quarantine"))
    assert {key: without[key] for key in ("tree", "kpi", "header")} == {
        key: state[key] for key in ("tree", "kpi", "header")
    }


def test_the_torn_last_line_is_read_once_it_is_complete(run_log):
    run_log.start()
    run_log.emit("version.start", {"version": "v0"})
    whole = run_log.path.read_text(encoding="utf-8")
    tail = '{"v":1,"ts":"2026-12-07T09:05:00.000Z","run_id":"run-20261207-090000","type":"phase.start",'
    torn = reduce(whole + tail, golden_now("waves"))
    assert torn["torn"] and torn["seq"] == 2 and not find(torn, "phase", "v0.9")[0]["started"]
    rest = '"scope":{"version":"v0","phase":"v0.9"},"emitter":"skill:ship-phase"}\n'
    complete = reduce(whole + tail + rest, golden_now("waves"))
    assert not complete["torn"] and complete["seq"] == 3 and complete["set_aside"] == 0
    assert find(complete, "phase", "v0.9")[0]["status"] == "running"


PHASE = {"version": "v0", "phase": "v0.9"}
STEP = {**PHASE, "step": "execute-issues"}

#: Lines that pass the schema but do not fit the run, each after a run with an open phase.
MISFITS = [
    ("issue.end", {**STEP, "issue": "PRAX-090"}, "fail", {"attempts": 1}, "names step execute-issues"),
    ("step.end", STEP, "ok", None, "ends step execute-issues, which is not open"),
    ("version.end", {"version": "v0"}, "ok", None, "ends version v0 while phase v0.9 is open"),
    ("phase.start", {"version": "v1", "phase": "v0.9"}, None, None, "phase v0.9 is not in version v1"),
    ("step.start", {**STEP, "wave": "1"}, None, None, "a step event names scope.wave"),
    ("run.start", None, None, {"command": "/ship-phase", "plan": [], "baseline": {"tests": 1},
                               "git": {}}, "a second run.start"),
    ("phase.start", PHASE, None, None, None),  # the phase is already running: a restart, kept
]


@pytest.mark.parametrize("event_type, scope, status, data, reason", MISFITS)
def test_a_line_that_does_not_fit_the_run_is_set_aside_and_changes_nothing(
    run_log, event_type, scope, status, data, reason
):
    run_log.start()
    run_log.emit("version.start", {"version": "v0"})
    run_log.emit("phase.start", PHASE)
    before = reduce(run_log.path.read_text(encoding="utf-8"), golden_now("waves"))
    run_log.emit(event_type, scope, status, **(data or {}))
    after = reduce(run_log.path.read_text(encoding="utf-8"), golden_now("waves"))
    assert after["seq"] == before["seq"] + 1
    if reason is None:
        assert after["set_aside"] == 0
        return
    assert after["set_aside"] == 1 and reason in after["quarantine"][0]["reason"]
    assert after["quarantine"][0]["line"] == after["seq"]
    assert {key: after[key] for key in ("tree", "kpi", "header", "status")} == {
        key: before[key] for key in ("tree", "kpi", "header", "status")
    }


def test_a_version_ended_before_its_phase_stays_open_so_the_phase_can_still_end(run_log):
    run_log.start()
    run_log.emit("version.start", {"version": "v0"})
    run_log.emit("phase.start", PHASE)
    run_log.emit("version.end", {"version": "v0"}, "ok")
    run_log.emit("run.end", None, "ok", phases_done=1, issues_done=0)
    run_log.emit("run.resumed", None, gap_s=0)
    run_log.emit("phase.end", PHASE, "ok", tag="v0.9.0")
    run_log.emit("version.end", {"version": "v0"}, "ok")
    run_log.emit("run.end", None, "ok", phases_done=1, issues_done=0)
    state = reduce(run_log.path.read_text(encoding="utf-8"), golden_now("waves"))
    assert state["set_aside"] == 1, "only the early version.end"
    assert find(state, "version", "v0")[0]["status"] == "ok"
    assert find(state, "phase", "v0.9")[0]["status"] == "ok"


def test_a_line_after_the_end_or_of_another_run_is_set_aside(run_log):
    run_log.start()
    other = run_log.events()[0] | {"run_id": "run-20261207-100000", "type": "version.start",
                                   "scope": {"version": "v0"}}
    del other["data"]
    run_log.raw(json.dumps(other) + "\n")
    run_log.emit("run.end", None, "ok", phases_done=0, issues_done=0)
    run_log.emit("version.start", {"version": "v0"})
    state = reduce(run_log.path.read_text(encoding="utf-8"), golden_now("waves"))
    assert [entry["reason"] for entry in state["quarantine"]] == [
        "belongs to the run run-20261207-100000", "after the run's end",
    ]
    assert state["status"] == "ok" and state["tree"][0]["status"] == "pending"
    assert reduce("\n" + run_log.path.read_text(encoding="utf-8"), golden_now("waves"))["quarantine"][0] == {
        "line": 1, "reason": "an empty line",
    }


def test_waves_forks_and_sent_back_issues_are_in_the_tree():
    state = golden_state("waves")
    [step] = find(state, "step", "execute-issues")
    assert [(child["kind"], child["id"]) for child in step["children"]] == [
        ("wave", "1"), ("wave", "2"), ("issue", "PRAX-104"),
    ]
    first, second = find(state, "issue", "PRAX-100")
    assert (first["status"], first["reason"]) == ("fail", "sent back: conflict")
    assert first["issue"]["fork"] == "agent-a1", "each attempt shows its own fork"
    assert (second["status"], second["reason"], second["issue"]["fork"]) == ("ok", None, "agent-d4")
    assert second["issue"]["attempts"] == 2 and second["issue"]["sha"] == "6f6f6f6"
    assert second["issue"]["sent_back"] == [{"reason": "conflict", "attempt": 1}]
    [failed] = find(state, "issue", "PRAX-103")
    assert failed["status"] == "fail"
    assert failed["reason"] == "3 tests still fail after the fork's best effort"
    [blocked] = find(state, "issue", "PRAX-104")
    assert (blocked["status"], blocked["reason"]) == ("skip", "blocked by PRAX-103")
    asked, merged = find(state, "issue", "PRAX-102")
    assert (asked["status"], asked["reason"]) == ("skip", "Should the server read deleted rows too?")
    assert merged["status"] == "ok" and merged["issue"]["attempts"] == 2
    assert state["kpi"]["sent_back"] == 1


def test_the_header_names_the_deepest_running_node():
    lines = golden_lines("sequential")
    types = [json.loads(line)["type"] for line in lines]
    validating = at(lines, types.index("issue.validate.end"))
    assert validating["header"]["running"] == ["v0", "v0.9", "execute-issues", "PRAX-090"]
    held = at(lines, types.index("step.held") + 1)
    assert held["header"]["running"] == ["v0", "v0.9"]
    assert held["header"]["held"] == {
        "path": ["v0", "v0.9", "owner-trial"], "reason": "the owner tries the build",
    }
    [trial] = find(held, "step", "owner-trial")
    assert (trial["status"], trial["reason"]) == ("held", "the owner tries the build")
    resumed = at(lines, types.index("step.held") + 2)
    assert resumed["header"]["running"] == ["v0", "v0.9", "owner-trial"] and resumed["header"]["held"] is None
    [closed] = find(resumed, "issue", "PRAX-091")
    assert closed["status"] == "ok", "an issue the owner confirmed is no longer held"

    waves = golden_lines("waves")
    three = [json.loads(line)["type"] for line in waves].index("issue.implement.end")
    assert at(waves, three)["header"]["running"] == ["v0", "v0.10", "execute-issues", "wave 1", "PRAX-102"]

    aborted = golden_state("aborted")
    assert aborted["status"] == "fail" and aborted["reason"] == "the session ended with the run open"
    assert aborted["header"]["running"] == [] and aborted["ended"] is not None
    [left_open] = find(aborted, "step", "generate-issues")
    assert (left_open["status"], left_open["reason"]) == ("fail", "the session ended with the run open")


#: The only modules the reducer and the schema may import: none reads a clock, the environment or a file.
PURE_IMPORTS = {"__future__", "json", "math", "re", "collections.abc", "dataclasses", "datetime", "typing",
                "tracking.tracker", "tracking.tracker.usage"}
IMPURE_NAMES = {"open", "print", "input", "exec", "eval", "__import__"}
IMPURE_ATTRIBUTES = {
    "now", "today", "utcnow", "time", "environ", "getenv", "getcwd", "read_text", "read_bytes", "astimezone",
    "localtime",
}


@pytest.mark.parametrize("module", ["reduce.py", "schema.py", "usage.py"])
def test_the_reducer_reads_no_clock_no_environment_and_no_file(module, monkeypatch, tmp_path):
    tree = ast.parse((ROOT / "tracking" / "tracker" / module).read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            assert {alias.name for alias in node.names} <= PURE_IMPORTS, ast.unparse(node)
        elif isinstance(node, ast.ImportFrom):
            assert node.module in PURE_IMPORTS and (node.module != "tracking.tracker" or all(
                alias.name == "schema" for alias in node.names)), ast.unparse(node)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            assert node.func.id not in IMPURE_NAMES, ast.unparse(node)
        elif isinstance(node, ast.Attribute):
            assert node.attr not in IMPURE_ATTRIBUTES, ast.unparse(node)

    lines = golden_lines("waves")
    expected = golden_state("waves")

    def refuse(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("the reducer opened a file")

    monkeypatch.chdir(tmp_path)
    for name in ("HOME", "PRAXORA_RUNS_DIR", "TZ"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(builtins, "open", refuse)
    assert reduce(lines, golden_now("waves")) == expected
    later = reduce(golden_lines("quarantine"), golden_now("quarantine") + timedelta(hours=1))
    assert later["elapsed_s"] == golden_state("quarantine")["elapsed_s"] + 3600, "now is the only clock"


def test_the_clock_counts_only_working_time_and_stops_while_the_owner_is_waited_for():
    lines = golden_lines("waves")
    held = next(index for index, line in enumerate(lines) if '"step.held"' in line)
    waiting = lines[: held + 1]
    since = parse_ts(json.loads(lines[held])["ts"])
    soon = reduce(waiting, since + timedelta(minutes=10))
    overnight = reduce(waiting, since + timedelta(hours=6))
    assert soon["header"]["held"]["path"][-1] == "owner-trial"
    assert overnight["elapsed_s"] == soon["elapsed_s"], "the clock moved while the run waited for the owner"
    assert overnight["panels"]["time"]["held_s"] - soon["panels"]["time"]["held_s"] == 6 * 3600 - 600
    for later, earlier in zip(overnight["tree"][0]["children"][0]["children"],
                              soon["tree"][0]["children"][0]["children"], strict=True):
        assert later["elapsed_s"] == earlier["elapsed_s"], later["id"]
    assert overnight["tree"][0]["elapsed_s"] == soon["tree"][0]["elapsed_s"]
    assert overnight["panels"]["time"]["phases"] == soon["panels"]["time"]["phases"]
    state = golden_state("waves")
    run = state["panels"]["time"]
    assert state["elapsed_s"] == run["active_s"] == 6990.0 - 1800.0
    [phase] = state["tree"][0]["children"]
    assert phase["elapsed_s"] == run["phases"][0]["elapsed_s"] < 6990.0 - 1800.0 + 1


def test_the_eta_is_a_range_and_absent_before_the_estimate():
    lines = golden_lines("waves")
    events = [json.loads(line) for line in lines]
    estimate = [event["type"] for event in events].index("run.estimate")
    widths = []
    for count in range(1, len(lines) + 1):
        eta = at(lines, count)["header"]["eta"]
        if count <= estimate:
            assert eta is None, f"an ETA before run.estimate, at line {count}"
            continue
        assert set(eta) == {"low_s", "high_s", "reviews_s"} and 0 <= eta["low_s"] <= eta["high_s"]
        assert all(isinstance(value, int) for value in eta.values())
        event = events[count - 1]
        if event["type"] == "issue.end" and event["status"] == "ok":
            widths.append(eta["high_s"] - eta["low_s"])
    assert len(widths) == 3 and widths == sorted(widths, reverse=True) and len(set(widths)) == 3
    assert at(lines, estimate + 1)["header"]["eta"]["high_s"] - at(lines, estimate + 1)["header"]["eta"][
        "low_s"] > widths[0], "the range narrows from the estimate on"
    assert golden_state("waves")["header"]["eta"] == {"low_s": 0, "high_s": 0, "reviews_s": 0}


def test_every_panel_has_its_data_in_the_state():
    state = golden_state("waves")
    assert state["kpi"] == {
        "phases_done": 1, "phases_planned": 1, "issues_done": 3, "issues_planned": 5, "sent_back": 1,
        "tests_passed": 538, "tests_failed": 0, "red_runs": 2, "red_test_commands": 1,
        "tokens": 0, "tokens_cost_usd": 0.0,
    }
    panels = state["panels"]
    assert tuple(panels) == reducer.PANELS
    burndown = panels["burndown"]
    moments = [point["t_s"] for point in burndown]
    assert len(burndown) >= 5 and moments == sorted(moments)
    assert burndown[0]["done"] == 0 and burndown[-1]["done"] == 3 and burndown[-1]["remaining_high"] == 0
    assert {point["remaining_low"] for point in burndown} > {0}
    velocity = panels["velocity"]
    assert [entry["issue"] for entry in velocity["issues"]] == ["PRAX-101", "PRAX-100", "PRAX-102"]
    assert velocity["mean_issue_s"] > 0 and velocity["issues_per_hour"] > 0
    time = panels["time"]
    assert [entry["step"] for entry in time["steps"]] == list(schema.STEPS)
    [trial] = [entry for entry in time["steps"] if entry["step"] == "owner-trial"]
    assert trial["held_s"] == 1800.0 and time["held_s"] == 1800.0
    assert time["active_s"] == state["elapsed_s"] and time["phases"][0]["phase"] == "v0.10"
    failures = panels["failures"]
    assert tuple(failures) == reducer.FAILURES and all(failures.values())
    assert failures["red_gates"][0]["gate"] == "lint" and failures["blocked"][0]["blocked_by"] == "PRAX-103"
    # Nine gate runs: five of the issues (one red), four of the review fixes (one red); the last is the
    # version review's fix, so its tests are the phase's.
    assert panels["tests"] == [
        {"phase": "v0.10", "runs": 9, "red_runs": 2, "review_runs": 4, "review_red_runs": 1, "passed": 538,
         "failed": 0, "duration_s": 80.0, "ruff_errors": 0, "test_commands": 5, "red_test_commands": 1}
    ]
    assert [(entry["id"], entry["severity"], entry["outcome"]) for entry in panels["findings"]] == [
        ("v0.10-1", "HIGH", "fixed"), ("v0.10-2", "MEDIUM", "fixed"), ("v0.10-3", "LOW", "fixed"),
        ("v0.10-version-1", "LOW", "deferred"),
    ]


def test_a_phase_is_reviewed_twice_in_two_steps():
    # The phase's review, then the review of its whole version: two steps of a phase, each with its findings.
    # A finding the phase's review left open and the version's review fixed keeps its id, so it ends fixed.
    state = golden_state("waves")
    [phase] = find(state, "phase", "v0.10")
    steps = [child["id"] for child in phase["children"]]
    assert steps.index("review-and-fix-issues") + 1 == steps.index("review-version")
    assert steps.index("review-version") + 1 == steps.index("release-version")
    [carried] = [entry for entry in state["panels"]["findings"] if entry["id"] == "v0.10-2"]
    assert (carried["severity"], carried["outcome"], carried["sha"]) == ("MEDIUM", "fixed", "adadada")


@pytest.mark.parametrize("name", GOLDEN)
def test_a_run_reduced_twice_gives_the_same_state(name):
    lines = golden_lines(name)
    first, second = reduce(lines, golden_now(name)), reduce(lines, golden_now(name))
    assert first == second and json.dumps(first) == json.dumps(second)


def test_a_run_reduced_again_from_its_first_line_gives_the_same_state():
    data = (GOLDEN_RUNS / "waves" / "events.jsonl").read_bytes()
    now = golden_now("waves")
    following = Reducer()
    sizes = (1, 7, 64, 333, 2, 4096)
    position = index = 0
    while position < len(data):
        size = sizes[index % len(sizes)]
        following.feed(data[position : position + size])  # a chunk may cut a line, or a character
        following.state(now)  # asked for while the run is written: it changes nothing
        position, index = position + size, index + 1
    restarted = Reducer()
    restarted.feed(data)
    assert following.state(now) == restarted.state(now) == golden_state("waves")


def test_an_empty_log_gives_an_empty_state():
    state = reduce([], golden_now("waves"))
    assert state == empty_state()
    assert state["id"] is None and state["status"] is None and state["tree"] == [] and state["seq"] == 0
    assert state["header"] == {"running": [], "held": None, "eta": None}
    assert tuple(state["panels"]) == reducer.PANELS and state["panels"]["burndown"] == []


def test_a_line_the_reducer_cannot_apply_is_set_aside_and_the_rest_is_read(run_log, monkeypatch):
    def broken(*_: Any) -> None:
        raise TypeError("a handler that cannot apply its line")

    monkeypatch.setattr(Reducer, "_on_phase_decomposed", broken)
    run_log.start()
    run_log.emit("version.start", {"version": "v0"})
    run_log.emit("phase.start", PHASE)
    run_log.emit("phase.decomposed", PHASE, "ok", issues=[{"id": "PRAX-090", "size": "S", "wave": "1"}])
    run_log.emit("step.start", STEP)
    state = reduce(run_log.path.read_text(encoding="utf-8"), golden_now("waves"))
    assert state["set_aside"] == 1
    assert state["quarantine"] == [{"line": 4, "reason": "could not be applied (TypeError)"}]
    assert [node["id"] for node in nodes(state["tree"]) if node["kind"] == "step"] == ["execute-issues"]


def test_a_release_of_an_ended_phase_is_read(run_log):
    run_log.start()
    run_log.emit("version.start", {"version": "v0"})
    run_log.emit("phase.start", PHASE)
    run_log.emit("phase.end", PHASE, "ok", tag="v0.9.0")
    run_log.emit("harden.start", None, range="v0.9")
    release = "skill:release-version"
    run_log.emit("release.tagged", PHASE, "ok", emitter=release, tag="v0.9.1")
    run_log.emit("release.pushed", PHASE, "ok", emitter=release, tag="v0.9.1", remote="origin")
    state = reduce(run_log.path.read_text(encoding="utf-8"), run_log.clock.moment)
    assert (state["set_aside"], state["quarantine"]) == (0, []), "the patch release under HARDEN is read"


def test_a_step_a_wave_or_an_issue_started_again_after_its_end_runs_again(run_log):
    wave = {**STEP, "wave": "1"}
    issue = {**wave, "issue": "PRAX-090"}
    run_log.start()
    run_log.emit("version.start", {"version": "v0"})
    run_log.emit("phase.start", PHASE)
    run_log.emit("step.start", STEP)
    run_log.emit("wave.start", wave, issues=["PRAX-090"])
    run_log.emit("issue.start", issue, size="M", area="tracking", fork=None)
    run_log.emit("issue.end", issue, "held", attempts=1)
    run_log.emit("wave.end", wave, "ok", merged=["PRAX-090"], sent_back=[])
    run_log.emit("step.end", STEP, "fail")  # a red gate stops the run; the owner resumes it
    run_log.emit("run.resumed", None, gap_s=600)
    run_log.emit("step.start", STEP)
    run_log.emit("wave.start", wave, issues=["PRAX-090"])
    run_log.emit("issue.start", issue, size="M", area="tracking", fork=None)

    state = reduce(run_log.path.read_text(encoding="utf-8"), run_log.clock.moment)
    assert state["set_aside"] == 0, state["quarantine"]
    for kind, node_id in (("step", "execute-issues"), ("wave", "1"), ("issue", "PRAX-090")):
        [node] = find(state, kind, node_id)
        assert (node["status"], node["reason"], node["ended"]) == ("running", None, None), kind
    assert state["kpi"]["issues_done"] == 0, "an issue that runs again is not done"
    assert find(state, "issue", "PRAX-090")[0]["issue"]["attempts"] == 2

    run_log.emit("issue.end", issue, "ok", attempts=2)
    run_log.emit("wave.end", wave, "ok", merged=["PRAX-090"], sent_back=[])
    run_log.emit("step.end", STEP, "ok")
    state = reduce(run_log.path.read_text(encoding="utf-8"), run_log.clock.moment)
    assert state["set_aside"] == 0 and find(state, "step", "execute-issues")[0]["status"] == "ok"
    assert state["kpi"]["issues_done"] == 1
    assert [entry["issue"] for entry in state["panels"]["velocity"]["issues"]] == ["PRAX-090"]

    run_log.emit("phase.end", PHASE, "ok", tag="v0.9.0")
    run_log.emit("phase.start", PHASE)
    state = reduce(run_log.path.read_text(encoding="utf-8"), run_log.clock.moment)
    assert state["quarantine"][-1]["reason"] == "phase v0.9 has already ended"


@pytest.mark.parametrize("constant", ["NaN", "Infinity", "-Infinity"])
def test_a_line_with_nan_or_infinity_is_set_aside(run_log, constant):
    run_log.start()
    last = json.dumps(run_log.events()[-1] | {"type": "run.resumed", "data": {"gap_s": 0}})
    run_log.raw(last.replace('"gap_s": 0', f'"gap_s": {constant}') + "\n")
    state = reduce(run_log.path.read_text(encoding="utf-8"), golden_now("waves"))
    assert state["set_aside"] == 1 and state["quarantine"][0]["reason"] == "not JSON"
    json.dumps(state, allow_nan=False)  # the state stays JSON a client can read


#: A line no writer makes: deeply nested, far over the line limit; `json.loads` raises RecursionError on it.
NESTED = "[" * 200_000


def test_a_line_over_the_limit_is_set_aside_before_it_is_parsed(run_log):
    run_log.start()
    run_log.raw(NESTED + "\n")
    run_log.emit("version.start", {"version": "v0"})
    state = reduce(run_log.path.read_text(encoding="utf-8"), golden_now("waves"))
    assert state["set_aside"] == 1 and state["quarantine"] == [{"line": 2, "reason": reducer.TOO_LONG}]
    assert [node["id"] for node in state["tree"]] == ["v0"], "the lines after it are read"


def test_an_unfinished_line_is_dropped_once_it_passes_the_limit(run_log):
    run_log.start()
    reader = Reducer()
    reader.feed(run_log.path.read_bytes())
    for _ in range(64):  # 64 MiB with no newline, a MiB at a time
        reader.feed(b"x" * 2**20)
        assert len(reader._rest) <= schema.MAX_LINE_BYTES, "the reader never holds more than a line"
    assert reader.state(golden_now("waves"))["torn"]
    reader.feed(b"xx\n")
    run_log.emit("version.start", {"version": "v0"})
    reader.feed(run_log.path.read_bytes().splitlines(keepends=True)[-1])
    state = reader.state(golden_now("waves"))
    assert (state["seq"], state["set_aside"], state["torn"]) == (3, 1, False)
    assert state["quarantine"] == [{"line": 2, "reason": reducer.TOO_LONG}]
    assert [node["id"] for node in state["tree"]] == ["v0"]


# ── The reviews: their findings in the tree, their time, the ETA (the owner's asks at v0.6) ───────────────


def test_a_review_shows_its_findings_and_its_progress_in_the_tree():
    state = golden_state("waves")
    [review] = find(state, "step", "review-and-fix-issues")
    [version] = find(state, "step", "review-version")
    assert [child["id"] for child in review["children"]] == ["v0.10-1", "v0.10-2", "v0.10-3"]
    assert [child["id"] for child in version["children"]] == ["v0.10-2", "v0.10-version-1"]
    assert all(child["kind"] == "finding" for child in review["children"] + version["children"])
    # v0.10-2 was deferred by the phase's review and fixed by the version's, so it is fixed under both.
    assert {child["id"]: child["status"] for child in version["children"]} == {
        "v0.10-2": "ok", "v0.10-version-1": "skip",
    }
    assert review["review"] == {
        "findings": 3, "high": 1, "medium": 1, "low": 1, "fixed": 3, "deferred": 0, "held": 0, "open": 0,
        "runs": 4, "red_runs": 1, "test_commands": 0, "red_test_commands": 0,
    }
    [fixed] = [child for child in review["children"] if child["id"] == "v0.10-1"]
    assert fixed["elapsed_s"] == 420.0 and fixed["finding"]["runs"] == 2 and fixed["finding"]["red_runs"] == 1
    [deferred] = [child for child in version["children"] if child["id"] == "v0.10-version-1"]
    assert deferred["reason"].startswith("→ ") and deferred["elapsed_s"] == 0.0
    assert [step["id"] for step in find(state, "phase", "v0.10")[0]["children"] if "review" in step] == [
        "review-and-fix-issues", "review-version",
    ]


def test_where_a_reviews_time_went():
    reviews = golden_state("waves")["panels"]["time"]["reviews"]
    [review, version] = reviews
    assert (review["step"], review["findings"]) == ("review-and-fix-issues", 3)
    fixes = [(fix["finding"], fix["fix_s"]) for fix in review["fixes"]]
    assert fixes == [("v0.10-1", 420.0), ("v0.10-3", 120.0)]
    assert review["reviewing_s"] + review["fixing_s"] + review["other_s"] == review["active_s"]
    assert (review["reviewing_s"], review["fixing_s"]) == (150.0, 540.0)
    assert version["step"] == "review-version" and [fix["finding"] for fix in version["fixes"]] == ["v0.10-2"]


def review_log(run_log, **estimate: Any) -> None:
    """A run of one phase, the last of its version in the plan: its issue done, its review about to start."""
    issue = {**STEP, "issue": "PRAX-090"}
    run_log.start()
    run_log.emit("run.estimate", None, source="roadmap", total={},
                 phases=[{"id": "v0.9", "issues_low": 1, "issues_high": 1, "duration_s": 3600, **estimate}])
    run_log.emit("version.start", {"version": "v0"})
    run_log.emit("phase.start", PHASE)
    run_log.emit("step.start", STEP)
    run_log.emit("issue.start", issue, size="M", area="tracking", fork=None)
    run_log.emit("issue.end", issue, "ok", attempts=1)
    run_log.emit("step.end", STEP, "ok")


def state_of(run_log) -> dict[str, Any]:
    return reduce(run_log.path.read_text(encoding="utf-8"), run_log.clock.moment)


def test_the_eta_counts_the_reviews_still_to_come(run_log):
    review_log(run_log, review_s=1800, version_review_s=900)
    eta = state_of(run_log)["header"]["eta"]
    assert eta["reviews_s"] == 2700, "the phase's review and the version's, from the estimate"
    review = {**PHASE, "step": "review-and-fix-issues"}
    run_log.emit("step.start", review)
    for number in (1, 2, 3):
        run_log.emit("finding.raised", review, emitter="skill:review-and-fix-issues",
                     finding=f"v0.9-{number}", severity="HIGH", title="x")
        run_log.emit("finding.classified", review, emitter="skill:review-and-fix-issues",
                     finding=f"v0.9-{number}", disposition="fix-now")
    run_log.emit("finding.fixed", review, "ok", emitter="skill:review-and-fix-issues", finding="v0.9-1",
                 sha="a1")
    # The fix took 60 s on the log's clock (two events after the last finding raised), so the two fixes left
    # take 120 s, and the version's review its 900 s.
    assert state_of(run_log)["header"]["eta"]["reviews_s"] == 2 * 60 + 900
    run_log.emit("step.end", review, "ok")
    skipped = {**PHASE, "step": "review-version"}
    run_log.emit("step.skipped", skipped, "skip", reason="the owner skipped it (D-069)")
    state = state_of(run_log)
    assert state["header"]["eta"]["reviews_s"] == 0, "a skipped review is not waited for"
    [node] = find(state, "step", "review-version")
    assert (node["status"], node["reason"]) == ("skip", "the owner skipped it (D-069)")
    assert node["review"]["findings"] == 0 and state["set_aside"] == 0


def test_without_an_estimate_of_its_own_a_review_takes_an_hour(run_log):
    review_log(run_log)
    assert state_of(run_log)["header"]["eta"]["reviews_s"] == 2 * int(reducer.REVIEW_PRIOR_S)


def test_a_review_the_configuration_turns_off_is_not_waited_for(run_log):
    """The estimate gives a review the pipeline configuration's `ship_phase_steps` turns off `0`: it adds no
    time, even after another review of its kind has ended; a review that starts anyway is counted again."""
    review_log(run_log, review_s=1800, version_review_s=0)
    assert state_of(run_log)["header"]["eta"]["reviews_s"] == 1800, "only the phase's review"
    review = {**PHASE, "step": "review-and-fix-issues"}
    run_log.emit("step.start", review)
    run_log.emit("step.end", review, "ok")
    assert state_of(run_log)["header"]["eta"]["reviews_s"] == 0, "the version's review is off"
    version = {**PHASE, "step": "review-version"}
    run_log.emit("step.start", version)
    assert state_of(run_log)["header"]["eta"]["reviews_s"] > 0, "started anyway: counted"


def test_a_review_with_no_number_in_the_estimate_still_takes_an_hour(run_log):
    review_log(run_log, review_s=None, version_review_s=False)
    assert state_of(run_log)["header"]["eta"]["reviews_s"] == 2 * int(reducer.REVIEW_PRIOR_S)


def test_a_fix_gate_runs_are_counted_red_or_green(run_log):
    review_log(run_log)
    review = {**PHASE, "step": "review-and-fix-issues"}
    run_log.emit("step.start", review)
    run_log.emit("finding.raised", review, emitter="skill:review-and-fix-issues", finding="v0.9-1",
                 severity="MEDIUM", title="x")
    for status, failed in (("fail", 2), ("ok", 0)):
        run_log.emit("finding.validate.end", review, status, emitter="skill:review-and-fix-issues",
                     finding="v0.9-1", attempt=1, pytest={"passed": 10, "failed": failed, "duration_s": 3.0},
                     ruff={"errors": 0})
    state = state_of(run_log)
    [finding] = find(state, "finding", "v0.9-1")
    assert finding["status"] == "running"
    assert (finding["finding"]["runs"], finding["finding"]["red_runs"]) == (2, 1)
    [tests] = state["panels"]["tests"]
    assert (tests["runs"], tests["red_runs"], tests["review_runs"], tests["review_red_runs"]) == (2, 1, 2, 1)
    assert state["kpi"]["red_runs"] == 1 and state["kpi"]["tests_failed"] == 0
    run_log.emit("step.end", review, "ok")
    [finding] = find(state_of(run_log), "finding", "v0.9-1")
    assert (finding["status"], finding["reason"]) == ("fail", "not fixed when its review ended")


def test_a_red_test_command_the_hook_saw_is_counted(run_log):
    review_log(run_log)
    review = {**PHASE, "step": "review-and-fix-issues"}
    run_log.emit("step.start", review)
    hook = "hook:on-tool-use"
    run_log.emit("tool.used", review, "fail", emitter=hook, tool="Bash", kind="tests")
    run_log.emit("tool.used", review, "ok", emitter=hook, tool="Bash", kind="tests")
    run_log.emit("tool.used", review, "ok", emitter=hook, tool="Bash", kind="other")
    state = state_of(run_log)
    assert (state["kpi"]["red_test_commands"], state["panels"]["tests"][0]["test_commands"]) == (1, 2)
    [step] = find(state, "step", "review-and-fix-issues")
    assert (step["review"]["test_commands"], step["review"]["red_test_commands"]) == (2, 1)


def test_an_issue_closed_after_its_step_ended_is_done(run_log):
    """The owner's trial confirms an issue that waited for the owner's checks; its GitHub issue may be closed
    once the trial's step has ended, and the record is still read."""
    issue = {**STEP, "issue": "PRAX-090"}
    run_log.start()
    run_log.emit("version.start", {"version": "v0"})
    run_log.emit("phase.start", PHASE)
    run_log.emit("step.start", STEP)
    run_log.emit("issue.start", issue, size="M", area="tracking", fork=None)
    run_log.emit("issue.end", issue, "held", attempts=1)
    run_log.emit("step.end", STEP, "ok")
    trial = {**PHASE, "step": "owner-trial"}
    run_log.emit("step.start", trial)
    run_log.emit("step.end", trial, "ok")
    run_log.emit("issue.closed", {**trial, "issue": "PRAX-090"}, "ok", emitter="skill:execute-issues",
                 gh_number=90)
    state = state_of(run_log)
    assert state["set_aside"] == 0, state["quarantine"]
    [node] = find(state, "issue", "PRAX-090")
    assert (node["status"], node["reason"]) == ("ok", None)
