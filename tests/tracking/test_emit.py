"""The emitter (tracking/tracker/emit.py): one valid, redacted line per event, appended, never raising."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from tracking.tracker import emit, paths, schema

ROOT = Path(__file__).resolve().parents[2]
PHASE = {"version": "v0", "phase": "v0.9"}


class Unprintable:
    def __str__(self) -> str:
        raise RuntimeError("no text")


def test_emit_never_raises(run_log, monkeypatch):
    assert emit.emit("phase.start", emitter="skill:ship-phase", scope=PHASE) is False  # no active run
    run_log.start()
    written = run_log.path.read_bytes()
    assert emit.emit("phase.finished", emitter="skill:ship-phase", scope=PHASE) is False  # no such type
    assert emit.emit("phase.start", emitter="agent", scope=PHASE) is False  # a malformed envelope
    assert emit.emit("phase.end", emitter="skill:ship-phase", scope=PHASE, status="ok",
                     data={"tag": Unprintable()}) is False  # a payload that does not serialise
    assert run_log.path.read_bytes() == written, "a refused event was written"
    assert "phase.finished refused" in run_log.errors() and "phase.end lost" in run_log.errors()
    run_log.path.unlink()
    run_log.path.mkdir()  # the log cannot be written: its path is a folder
    assert emit.emit("phase.start", emitter="skill:ship-phase", scope=PHASE) is False
    monkeypatch.setattr(emit, "build", lambda *args, **kwargs: 1 / 0)
    assert emit.emit("phase.start", emitter="skill:ship-phase", scope=PHASE) is False


WRITER = """
import sys
from tracking.tracker import emit
for n in range(int(sys.argv[2])):
    emit.emit("tool.used", emitter="hook:on-tool-use", status="ok",
              data={"tool": "Bash", "writer": sys.argv[1], "n": n, "padding": "x" * 3900})
"""


def test_several_processes_append_whole_lines(run_log):
    run_log.start()
    writers, each = 8, 25
    processes = [
        subprocess.Popen([sys.executable, "-c", WRITER, str(writer), str(each)], cwd=ROOT)
        for writer in range(writers)
    ]
    assert [process.wait(timeout=120) for process in processes] == [0] * writers
    lines = run_log.path.read_bytes().split(b"\n")
    assert lines.pop() == b"", "the log does not end with a newline"
    events = [json.loads(line) for line in lines[1:]]  # line 1 is run.start
    assert len(events) == writers * each
    assert all(schema.validate(event) == [] for event in events)
    assert all(len(line) + 1 <= emit.MAX_LINE_BYTES for line in lines)
    seen = {(event["data"]["writer"], event["data"]["n"]) for event in events}
    assert len(seen) == writers * each


def test_each_event_is_one_write_of_at_most_4096_bytes(run_log, monkeypatch):
    run_log.start()
    writes: list[bytes] = []
    real_write = os.write

    def counted(descriptor: int, payload: bytes) -> int:
        writes.append(bytes(payload))
        return real_write(descriptor, payload)

    monkeypatch.setattr(os, "write", counted)
    huge = {"tag": "v0.9.0", "notes": ["n" * 2000] * 50, "deep": {"text": "t" * 100_000}}
    assert emit.emit("phase.end", emitter="skill:ship-phase", scope=PHASE, status="ok", data=huge)
    assert len(writes) == 1
    assert len(writes[0]) <= emit.MAX_LINE_BYTES and writes[0].endswith(b"\n") and writes[0].count(b"\n") == 1
    event = json.loads(writes[0])
    assert event["data"]["_truncated"] is True and event["data"]["tag"] == "v0.9.0"
    assert schema.validate(event) == []
    assert "seq" not in event


def test_a_long_list_is_cut_and_the_required_keys_are_kept(run_log):
    run_log.start()
    issues = [{"id": f"PRAX-{n:03d}", "size": "M", "wave": "1", "title": "t" * 60} for n in range(90)]
    assert emit.emit("phase.decomposed", emitter="skill:generate-issues", scope=PHASE, status="ok",
                     data={"issues": issues})
    event = run_log.events()[-1]
    assert event["type"] == "phase.decomposed" and schema.validate(event) == []
    kept = event["data"]["issues"]
    assert 0 < len(kept) < 90 and kept[0]["id"] == "PRAX-000", "the first issues are kept"
    assert event["data"]["_truncated"] is True and event["data"]["_dropped"] == {"issues": 90 - len(kept)}

    many = {"sha": "a1b2c3d", "files": 130, "paths": [f"tracking/file_{n}.py" for n in range(400)],
            "notes": {f"key{n}": "n" * 400 for n in range(200)}}
    issue = {**PHASE, "step": "execute-issues", "issue": "PRAX-090"}
    assert emit.emit("issue.commit", emitter="skill:execute-issues", scope=issue, status="ok", data=many)
    commit = run_log.events()[-1]
    assert commit["type"] == "issue.commit" and schema.validate(commit) == []
    assert (commit["data"]["sha"], commit["data"]["files"]) == ("a1b2c3d", 130), "reconcile can check it"
    assert "notes" not in commit["data"] and commit["data"]["_truncated"] is True, "only the required keys"
    assert len(emit.line(commit)) <= emit.MAX_LINE_BYTES


def test_emit_appends_and_never_rewrites(run_log):
    run_log.start()
    run_log.emit("version.start", {"version": "v0"})
    before = run_log.path.read_bytes()
    run_log.emit("phase.start", PHASE)
    run_log.emit("phase.end", PHASE, "ok", tag="v0.9.0")
    after = run_log.path.read_bytes()
    assert after.startswith(before) and after.count(b"\n") == before.count(b"\n") + 2


def test_seal_ends_a_torn_last_line_and_nothing_else(run_log, runs_dir):
    missing, empty = runs_dir / "missing.jsonl", runs_dir / "empty.jsonl"
    emit.seal(missing)
    empty.write_bytes(b"")
    emit.seal(empty)
    assert not missing.exists() and empty.read_bytes() == b""
    run_log.start()
    whole = run_log.path.read_bytes()
    emit.seal(run_log.path)
    assert run_log.path.read_bytes() == whole, "a whole last line was changed"
    run_log.raw('{"v":1,"ts":')
    emit.seal(run_log.path)
    emit.seal(run_log.path)
    assert run_log.path.read_bytes() == whole + b'{"v":1,"ts":\n'
    run_log.emit("version.start", {"version": "v0"})
    last = run_log.path.read_text(encoding="utf-8").splitlines()[-1]
    assert json.loads(last)["type"] == "version.start", "the next event is a line of its own"


def command(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "tracking.tracker.emit", *args], cwd=ROOT, capture_output=True, text=True,
        timeout=60,
    )


def test_the_emit_command_writes_an_event_and_exits_zero_on_bad_input(run_log):
    run_log.start()
    done = command("phase.end", "--emitter", "skill:ship-phase", "--scope", "version=v0,phase=v0.9",
                   "--status", "ok", "--data", '{"tag": "v0.9.0"}')
    assert done.returncode == 0
    assert run_log.events()[-1]["type"] == "phase.end" and run_log.events()[-1]["data"] == {"tag": "v0.9.0"}
    lines = len(run_log.events())
    for bad in (
        ("phase.end",),  # no emitter
        ("phase.end", "--emitter", "skill:ship-phase", "--data", "{not json"),
        ("phase.end", "--emitter", "skill:ship-phase", "--data", "[1]"),
        ("phase.ended", "--emitter", "skill:ship-phase", "--scope", "version=v0,phase=v0.9"),
    ):
        assert command(*bad).returncode == 0, bad
    assert len(run_log.events()) == lines
    assert run_log.errors().count("\n") == 4


def test_the_emit_command_prints_why_it_refused_an_event(run_log):
    assert command("wave.start", "--emitter", "skill:execute-issues", "--status", "ok").stderr == "", (
        "no active run is not a refusal"
    )
    run_log.start()
    scope = "version=v0,phase=v0.9,step=execute-issues,wave=1"
    started = command("wave.start", "--emitter", "skill:execute-issues", "--scope", scope, "--status", "ok",
                      "--data", '{"issues": ["PRAX-090"]}')
    assert started.returncode == 0
    assert started.stderr == "refused: wave.start refused: wave.start has no status\n"
    issue = f"{scope},issue=PRAX-090"
    counted = command("issue.commit", "--emitter", "skill:execute-issues", "--scope", issue,
                      "--status", "ok", "--data", '{"sha": "abc1234", "files": ["a.py"]}')
    assert counted.returncode == 0 and counted.stderr.startswith("refused: issue.commit refused: ")
    assert "data.files is a count" in counted.stderr
    for bad in (("phase.end",), ("phase.end", "--emitter", "skill:ship-phase", "--data", "{not json")):
        done = command(*bad)
        assert done.returncode == 0 and done.stderr.splitlines()[-1].startswith("refused: "), bad
    written = command("wave.start", "--emitter", "skill:execute-issues", "--scope", scope,
                      "--data", '{"issues": ["PRAX-090"]}')
    assert written.returncode == 0 and written.stderr == "" and written.stdout == ""
    key = "sk-ant-api03-" + "a" * 40
    secret = command("issue.commit", "--emitter", "skill:execute-issues", "--scope", issue,
                     "--status", "ok", "--data", f'{{"sha": "abc1234", "files": "{key}"}}')
    assert secret.stderr.startswith("refused: issue.commit refused: ") and key not in secret.stderr
    assert [event["type"] for event in run_log.events()] == ["run.start", "wave.start"]


def test_the_errors_go_to_the_runs_folder(run_log, runs_dir):
    run_log.start()
    emit.emit("phase.ended", emitter="skill:ship-phase", scope=PHASE)
    assert paths.errors_path() == runs_dir / "emit-errors.log" and paths.errors_path().exists()


def test_nan_and_infinity_never_reach_the_log(run_log):
    run_log.start()
    written = run_log.path.read_bytes()
    pytest_run = {"passed": 1, "failed": 0, "duration_s": float("nan")}
    assert emit.emit("issue.validate.end", emitter="skill:execute-issues", status="ok",
                     scope={**PHASE, "step": "execute-issues", "issue": "PRAX-090"},
                     data={"attempt": 1, "pytest": pytest_run, "ruff": {"errors": 0}}) is False
    for value in ("NaN", "Infinity", "-Infinity"):
        assert command("phase.end", "--emitter", "skill:ship-phase", "--scope", "version=v0,phase=v0.9",
                       "--status", "ok", "--data", f'{{"tag": "v0.9.0", "x": {value}}}').returncode == 0
    assert run_log.path.read_bytes() == written, "a value JSON cannot hold was written"
    assert run_log.errors().count("\n") == 4
