"""The run monitor's hooks (tracking/hooks/): each Bash, Write and Edit call recorded by its shape, a run its
session left open aborted, and no call ever blocked. Each hook runs as the settings run it: `python3 -I`, the
hook's JSON on stdin, against the test's runs folder."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from tests.tracking.conftest import golden_now
from tracking.tracker import paths, run, schema
from tracking.tracker.reduce import reduce

ROOT = Path(__file__).resolve().parents[2]
TOOL_USE = ROOT / "tracking" / "hooks" / "on_tool_use.py"
SESSION_END = ROOT / "tracking" / "hooks" / "on_session_end.py"
PHASE = {"version": "v0", "phase": "v0.9"}
STEP = {**PHASE, "step": "execute-issues"}
WAVE = {**STEP, "wave": "1"}


def hook(script: Path, payload: Any) -> subprocess.CompletedProcess[str]:
    text = payload if isinstance(payload, str) else json.dumps(payload)
    return subprocess.run(
        [sys.executable, "-I", str(script)], input=text, capture_output=True, text=True, cwd=ROOT, timeout=60
    )


def bash(command: str, session: str = "s-1", **extra: Any) -> dict[str, Any]:
    return {"session_id": session, "hook_event_name": "PostToolUse", "tool_name": "Bash",
            "tool_input": {"command": command}, "tool_response": {"stdout": "", "stderr": ""}, **extra}


def recorded(run_log, payload: dict[str, Any]) -> list[dict[str, Any]]:
    """The events the `PostToolUse` hook wrote for one call."""
    before = len(run_log.events())
    done = hook(TOOL_USE, payload)
    assert (done.returncode, done.stdout, done.stderr) == (0, "", "")
    return run_log.events()[before:]


def open_issue(run_log) -> dict[str, str]:
    run_log.start()
    run_log.emit("version.start", {"version": "v0"})
    run_log.emit("phase.start", PHASE)
    run_log.emit("step.start", STEP)
    issue = {**STEP, "issue": "PRAX-090"}
    run_log.emit("issue.start", issue, size="M", area="tracking", fork=None)
    return issue


INPUTS = {
    "empty": "",
    "not JSON": "{not json",
    "a list": "[1, 2]",
    "null": "null",
    "wrong types": {"session_id": 7, "tool_name": 5, "tool_input": "x", "tool_response": [1]},
    "no active run": bash("uv run pytest"),
    "a log it cannot write": bash("uv run pytest"),
}


@pytest.mark.parametrize("script", [TOOL_USE, SESSION_END], ids=["on_tool_use", "on_session_end"])
@pytest.mark.parametrize("case", list(INPUTS))
def test_a_hook_exits_zero_and_never_blocks_on_any_input(run_log, runs_dir, script, case):
    if case == "a log it cannot write":
        run_log.start()
        hook(TOOL_USE, bash("git status"))  # the session writes into the run, so it is the session's
        run_log.path.unlink()
        run_log.path.mkdir()
    done = hook(script, INPUTS[case])
    assert (done.returncode, done.stdout, done.stderr) == (0, "", ""), case
    if case == "no active run":
        assert not list(runs_dir.iterdir()), "a hook wrote without a run"


@pytest.mark.parametrize("script", [TOOL_USE, SESSION_END], ids=["on_tool_use", "on_session_end"])
def test_a_hook_exits_zero_when_the_tracker_cannot_be_imported(tmp_path, script):
    lone = tmp_path / "a" / "b" / "c" / script.name  # its parents[2] holds no `tracking` package
    lone.parent.mkdir(parents=True)
    shutil.copy(script, lone)
    done = hook(lone, bash("uv run pytest"))
    assert (done.returncode, done.stdout, done.stderr) == (0, "", "")


def test_a_tool_call_becomes_one_tool_used_event(run_log):
    issue = open_issue(run_log)
    [event] = recorded(run_log, bash("uv run pytest -q"))
    assert schema.validate(event) == []
    assert (event["type"], event["emitter"], event["status"]) == ("tool.used", "hook:on-tool-use", "ok")
    assert event["scope"] == issue
    assert event["data"] == {"tool": "Bash", "kind": "tests", "program": "uv", "session": "s-1"}
    [written] = recorded(run_log, {"session_id": "s-1", "tool_name": "Write",
                                   "tool_input": {"file_path": "/x/y/store.py", "content": "print(1)"}})
    assert written["data"] == {"tool": "Write", "kind": "other", "file": "store.py", "session": "s-1"}
    change = {"file_path": "/x/y/store.py", "old_string": "a", "new_string": "b"}
    [edited] = recorded(run_log, {"session_id": "s-1", "tool_name": "Edit", "tool_input": change})
    assert edited["data"]["file"] == "store.py" and edited["scope"] == issue
    read = {"session_id": "s-1", "tool_name": "Read", "tool_input": {"file_path": "/x"}}
    assert recorded(run_log, read) == [], "a tool that changes nothing is not recorded"


def test_a_call_that_failed_is_recorded_as_failed(run_log):
    """The harness sends a call that failed (a test run that exited non-zero) to `PostToolUseFailure` alone,
    with its error and its duration beside the call: it is `fail`, and a red test run reaches the log."""
    open_issue(run_log)
    failed = {"session_id": "s-1", "hook_event_name": "PostToolUseFailure", "tool_name": "Bash",
              "tool_input": {"command": "uv run pytest -q"}, "tool_use_id": "t-1",
              "error": "Exit code 1\n1 failed, 3 passed", "is_interrupt": False, "duration_ms": 4200}
    [event] = recorded(run_log, failed)
    assert schema.validate(event) == [] and event["status"] == "fail"
    assert event["data"] == {
        "tool": "Bash", "kind": "tests", "program": "uv", "duration_ms": 4200, "session": "s-1"
    }
    assert "1 failed" not in json.dumps(event), "the error's text is never recorded"


def test_the_scope_is_the_issue_its_fork_runs(run_log):
    run_log.start()
    run_log.emit("version.start", {"version": "v0"})
    run_log.emit("phase.start", PHASE)
    run_log.emit("step.start", STEP)
    run_log.emit("wave.start", WAVE, issues=["PRAX-100", "PRAX-101"])
    run_log.emit("issue.start", {**WAVE, "issue": "PRAX-100"}, size="M", area="tracking", fork="agent-a1")
    run_log.emit("issue.start", {**WAVE, "issue": "PRAX-101"}, size="S", area="page", fork="agent-b2")
    [mine] = recorded(run_log, bash("uv run pytest", agent_id="agent-b2"))
    assert mine["scope"] == {**WAVE, "issue": "PRAX-101"}
    [unknown] = recorded(run_log, bash("uv run pytest"))
    assert unknown["scope"] == WAVE, "with two issues open and no fork named, no issue is guessed"
    run_log.emit("issue.end", {**WAVE, "issue": "PRAX-100"}, "ok", attempts=1)
    [only] = recorded(run_log, bash("uv run pytest"))
    assert only["scope"] == {**WAVE, "issue": "PRAX-101"}


SHAPES = [
    ("ANTHROPIC_API_KEY=sk-ant-api03-SECRETSECRETSECRET1234 uv run pytest tests/test_secret_name.py "
     "-k needle && git commit -m 'a message about passwords'", {"kind": "tests", "program": "uv"},
     ["SECRETSECRET", "test_secret_name", "needle", "a message about"]),
    ("git -C /tmp/somewhere-private commit -m wip",
     {"kind": "commit", "program": "git", "subcommand": "commit"}, ["somewhere-private", "wip"]),
    ("git push origin feature/hidden-branch", {"kind": "push", "program": "git", "subcommand": "push"},
     ["hidden-branch"]),
    ("cd app && uv run ruff check src/quiet_module.py", {"kind": "lint", "program": "cd"}, ["quiet_module"]),
    ("python -m pytest -x", {"kind": "tests", "program": "python"}, []),
    ("timeout 300 env CI=1 /usr/bin/python3.12 -I -m pytest -q", {"kind": "tests", "program": "timeout"}, []),
    ("uv run --with pytest-xdist pytest -n 4", {"kind": "tests", "program": "uv"}, []),
    ("grep -n pytest pyproject.toml", {"kind": "other", "program": "grep"}, ["pyproject"]),
    ("uv add --dev pytest", {"kind": "other", "program": "uv"}, []),
    ("git push origin main && rg pytest docs", {"kind": "push", "program": "git"}, ["docs"]),
    ("rg ruff .claude && git commit -qm done", {"kind": "commit", "program": "rg"}, ["done"]),
    ('echo "unterminated quote', {"kind": "other", "program": "echo"}, ["unterminated"]),
]


@pytest.mark.parametrize("command, expected, hidden", SHAPES)
def test_the_hook_records_the_shape_of_a_call_never_its_text(run_log, command, expected, hidden):
    open_issue(run_log)
    [event] = recorded(run_log, bash(command, tool_response={"exit_code": 1, "duration_ms": 1500}))
    assert {key: event["data"].get(key) for key in expected} == expected
    assert event["status"] == "fail"
    assert (event["data"]["exit_code"], event["data"]["duration_ms"]) == (1, 1500)
    text = run_log.path.read_text(encoding="utf-8")
    for part in hidden:
        assert part not in text, f"{part!r} of the command reached the log"
    assert "command" not in event["data"]


def test_the_scope_lookup_parses_no_tool_call(monkeypatch):
    from tracking.hooks import on_tool_use

    issue = {**WAVE, "issue": "PRAX-100"}
    start = json.dumps({"v": 1, "type": "issue.start", "scope": issue, "data": {"fork": None}},
                       separators=(",", ":"))
    call = json.dumps({"v": 1, "type": "tool.used", "scope": issue, "data": {"tool": "Bash"}},
                      separators=(",", ":"))
    parsed: list[str] = []
    real = json.loads

    def counted(text: str, *rest: Any, **options: Any) -> Any:
        parsed.append(text)
        return real(text, *rest, **options)

    monkeypatch.setattr(json, "loads", counted)
    assert on_tool_use.scope_of([start, *[call] * 5000], None) == issue
    assert parsed == [start], "a tool.used line was parsed"


def test_a_file_is_recorded_by_its_name_never_its_content(run_log):
    open_issue(run_log)
    notes = "/Users/someone/private/notes.md"
    recorded(run_log, {"session_id": "s-1", "tool_name": "Write", "tool_response": {"interrupted": True},
                       "tool_input": {"file_path": notes, "content": "TOPSECRETCONTENT"}})
    change = {"file_path": notes, "old_string": "OLDSECRET", "new_string": "NEWSECRET"}
    recorded(run_log, {"session_id": "s-1", "tool_name": "Edit", "tool_input": change})
    text = run_log.path.read_text(encoding="utf-8")
    for part in ("TOPSECRETCONTENT", "OLDSECRET", "NEWSECRET", "/Users/someone/private"):
        assert part not in text
    assert [event["status"] for event in run_log.events()[-2:]] == ["fail", "ok"]


def test_session_end_aborts_only_a_run_left_open(run_log, runs_dir):
    assert hook(SESSION_END, {"session_id": "s-1"}).returncode == 0 and not list(runs_dir.iterdir())

    run_id = run_log.start()
    owner = {**PHASE, "step": "owner-trial"}
    run_log.emit("version.start", {"version": "v0"})
    run_log.emit("phase.start", PHASE)
    run_log.emit("step.start", owner)
    recorded(run_log, bash("git status"))  # this session works in the run
    run_log.emit("step.held", owner, "held", reason="the owner tries the build")
    run_log.raw('{"v":1,"ts":"2026-12-07T09:')  # the session stopped in the middle of a line
    before = run_log.path.read_bytes()

    hook(SESSION_END, {"session_id": "s-other", "reason": "clear"})
    assert run_log.path.read_bytes() == before, "another session's end aborted this session's run"

    done = hook(SESSION_END, {"session_id": "s-1", "reason": "prompt_input_exit"})
    assert (done.returncode, done.stdout, done.stderr) == (0, "", "")
    last = json.loads(run_log.path.read_text(encoding="utf-8").splitlines()[-1])
    assert (last["type"], last["status"], last["emitter"]) == ("run.aborted", "fail", "hook:on-session-end")
    assert last["data"] == {"reason": "the session ended (prompt_input_exit) with the run open"}
    state = reduce(run_log.path.read_text(encoding="utf-8"), golden_now("waves"))
    assert state["status"] == "fail" and state["set_aside"] == 1 and not state["torn"]
    assert paths.current_run_id() is None, "an aborted run is still the active one"
    offered = run.pending()
    assert offered is not None and offered.run_id == run_id, "the next /ship-phase may resume it"
    assert offered.closed_by_session == "the session ended (prompt_input_exit) with the run open"
    after = run_log.path.read_bytes()
    hook(SESSION_END, {"session_id": "s-1"})
    assert run_log.path.read_bytes() == after

    run_log.start()
    recorded(run_log, bash("git status"))
    run_log.emit("run.end", None, "ok", phases_done=0, issues_done=0)
    finished = run_log.path.read_bytes()
    hook(SESSION_END, {"session_id": "s-1"})
    assert run_log.path.read_bytes() == finished and run_id != run_log.run_id


def test_the_hook_goes_past_a_huge_line_and_a_data_that_is_not_an_object(run_log):
    issue = open_issue(run_log)
    last = run_log.events()[-1]
    run_log.raw("[" * 200_000 + "\n")
    other = {**issue, "issue": "PRAX-091"}
    run_log.raw(json.dumps(last | {"type": "issue.start", "scope": other, "data": "not an object"}) + "\n")
    run_log.emit("issue.end", other, "ok", attempts=1)
    [event] = recorded(run_log, bash("uv run pytest -q"))
    assert event["scope"] == issue, "the hook still finds the open issue"
