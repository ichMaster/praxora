"""The run context (tracking/tracker/run.py): a run's start, the unfinished run, its resume or replacement."""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import timedelta
from pathlib import Path

import pytest

from tests.tracking.conftest import RUN_START
from tracking.tracker import paths, run, schema
from tracking.tracker.reduce import reduce

ROOT = Path(__file__).resolve().parents[2]
PHASE = {"version": "v0", "phase": "v0.9"}
STEP = {**PHASE, "step": "execute-issues"}
ISSUE = {**STEP, "issue": "PRAX-090"}


def test_a_run_starts_with_its_pointer_and_a_valid_run_start(run_log, runs_dir, git_repo):
    run_id = run_log.start("/ship-phase v0.9", ("v0.9", "v0.10"), tests=277)
    assert run_id == "run-20261207-090000"
    assert (runs_dir / "current").read_text(encoding="utf-8") == run_id
    [event] = run_log.events()
    assert schema.validate(event) == []
    assert event["type"] == "run.start" and event["emitter"] == "skill:ship-phase"
    assert event["data"]["plan"] == ["v0.9", "v0.10"] and event["data"]["baseline"] == {"tests": 277}
    assert event["data"]["git"] == {"branch": None, "head_sha": None, "remote": None}  # outside a repository
    assert run.git_context(git_repo.path) == {
        "branch": "main", "head_sha": git_repo.main_sha[:7], "remote": None,
    }


def test_the_remote_reaches_the_run_without_its_credentials(git_repo, git):
    git(git_repo.path, "remote", "add", "origin", "https://someone:s3cr3t-pa55@example.invalid/o/r.git")
    assert run.git_context(git_repo.path)["remote"] == "https://example.invalid/o/r.git"
    assert run.without_credentials("https://someone:p4ss@word@example.invalid/o") == "https://example.invalid/o"
    assert run.without_credentials("git@github.com:o/r.git") == "git@github.com:o/r.git"
    assert run.without_credentials("https://github.com/o/r.git") == "https://github.com/o/r.git"
    assert run.without_credentials(None) is None


def test_two_runs_started_in_one_second_get_two_ids(runs_dir):
    first = run.start("/ship-phase v0.9", ["v0.9"], {"tests": 1}, now=lambda: RUN_START, cwd=runs_dir)
    second = run.start("/ship-phase v0.9", ["v0.9"], {"tests": 1}, now=lambda: RUN_START, cwd=runs_dir)
    assert first != second and paths.current_run_id() == second


def test_an_unfinished_run_is_pending_until_the_owner_chooses(run_log, runs_dir):
    assert run.pending() is None
    run_id = run_log.start()
    run_log.emit("version.start", {"version": "v0"})
    run_log.emit("phase.start", PHASE)
    run_log.emit("step.start", STEP)
    run_log.emit("issue.start", ISSUE, size="M", area="tracking", fork=None)
    run_log.emit("issue.end", ISSUE, "held", attempts=1)
    run_log.emit("step.end", STEP, "ok")
    owner = {**PHASE, "step": "owner-trial"}
    run_log.emit("step.start", owner)
    run_log.emit("step.held", owner, "held", reason="the owner tries the build")
    run_log.raw('{"v":1,"ts":"2026-12-07T09:')  # the session stopped in the middle of a line
    before = {path: path.read_bytes() for path in runs_dir.rglob("*") if path.is_file()}

    found = run.pending()
    assert found is not None and run.pending() == found
    assert found.run_id == run_id and found.command == "/ship-phase v0.9" and found.torn
    assert found.open == ["version v0", "phase v0.9", "step owner-trial"]
    assert found.held == "the owner tries the build"
    assert {path: path.read_bytes() for path in runs_dir.rglob("*") if path.is_file()} == before

    run_log.raw("\n")
    run_log.emit("run.end", None, "ok", phases_done=1, issues_done=1)
    assert run.pending() is None


def test_resume_keeps_the_run_and_a_new_run_closes_the_old_one(run_log, runs_dir):
    first = run_log.start()
    run_log.emit("phase.start", PHASE)
    last = run.pending()
    assert last is not None
    an_hour_later = run_log.clock.moment + timedelta(hours=1)

    assert run.resume(first, now=lambda: an_hour_later) == 3630
    resumed = run_log.events()[-1]
    assert resumed["type"] == "run.resumed" and resumed["data"] == {"gap_s": 3630}
    assert paths.current_run_id() == first

    second = run.new("/ship-phase v0.9", ["v0.9"], {"tests": 280}, now=lambda: an_hour_later, cwd=runs_dir)
    assert second != first and paths.current_run_id() == second
    closed = run_log.events()[-1]
    assert closed["type"] == "run.aborted" and closed["status"] == "fail"
    started = [line for line in paths.events_path(second).read_text().splitlines() if line]
    assert len(started) == 1 and f'"resumes":"{first}"' in started[0]


def session_closed(run_log, run_id: str) -> str:
    """Close the run as the `SessionEnd` hook does: `run.aborted` from the hook, then `current` released."""
    reason = "the session ended (prompt_input_exit) with the run open"
    run_log.emit("run.aborted", None, "fail", emitter=run.SESSION_END, reason=reason)
    run.release(run_id)
    assert paths.current_run_id() is None
    return reason


def test_a_run_its_session_closed_is_offered_and_resumed(run_log, runs_dir):
    first = run_log.start()
    run_log.emit("phase.start", PHASE)
    reason = session_closed(run_log, first)

    found = run.pending()
    assert found is not None and found.run_id == first and found.closed_by_session == reason
    assert found.open == ["phase v0.9"] and found.command == "/ship-phase v0.9"
    an_hour_later = run_log.clock.moment + timedelta(hours=1)
    assert run.resume(first, now=lambda: an_hour_later) == 3630
    assert paths.current_run_id() == first
    state = reduce(run_log.path.read_text(encoding="utf-8"), an_hour_later)
    assert state["status"] == "running", "the resumed run is open again"
    again = run.pending()
    assert again is not None and again.run_id == first and again.closed_by_session is None

    run_log.emit("run.end", None, "ok", phases_done=1, issues_done=1)
    run.release(first)
    assert run.pending() is None, "a run that ended is never offered"


def test_a_new_run_names_a_run_its_session_closed_and_aborts_nothing(run_log, runs_dir):
    first = run_log.start()
    session_closed(run_log, first)
    before = run_log.path.read_bytes()
    second = run.new("/ship-phase v0.9", ["v0.9"], {"tests": 280}, now=run_log.clock, cwd=runs_dir)
    assert run_log.path.read_bytes() == before, "the closed run got a second run.aborted"
    started = paths.events_path(second).read_text(encoding="utf-8").splitlines()
    assert len(started) == 1 and f'"resumes":"{first}"' in started[0]
    replaced = run.pending()
    assert replaced is not None and replaced.run_id == second, "the new run is the unfinished one now"
    run.finish(0, 0, "fail", now=run_log.clock)
    assert run.pending() is None, "a run replaced, then the new one ended: nothing is offered"


def test_a_run_closed_by_hand_or_by_a_new_run_is_never_offered(run_log, runs_dir):
    first = run_log.start()
    run_log.emit("run.aborted", None, "fail", reason="replaced by a new run")
    run.release(first)
    assert run.pending() is None, "only the session's end leaves a closed run to resume"
    (runs_dir / "not-a-run").mkdir()
    assert run.newest() == first


def test_resume_and_a_new_run_end_a_torn_last_line_first(run_log, runs_dir):
    first = run_log.start()
    run_log.emit("version.start", {"version": "v0"})
    run_log.raw('{"v":1,"type":"phase.start"')  # the session stopped in the middle of a line
    run.resume(first, now=run_log.clock)
    lines = run_log.path.read_text(encoding="utf-8").splitlines()
    assert lines[-2] == '{"v":1,"type":"phase.start"' and json.loads(lines[-1])["type"] == "run.resumed"
    run_log.raw('{"v":1,')
    run.new("/ship-phase v0.9", ["v0.9"], {"tests": 100}, now=run_log.clock, cwd=runs_dir)
    lines = paths.events_path(first).read_text(encoding="utf-8").splitlines()
    assert lines[-2] == '{"v":1,' and json.loads(lines[-1])["type"] == "run.aborted"
    state = reduce(paths.events_path(first).read_text(encoding="utf-8"), run_log.clock.moment)
    assert (state["set_aside"], state["torn"], state["status"]) == (2, False, "fail")


def test_the_run_command_reports_and_starts_runs(runs_dir):
    def command(*args: str) -> str:
        done = subprocess.run(
            [sys.executable, "-m", "tracking.tracker.run", *args], cwd=ROOT, capture_output=True, text=True,
            timeout=60,
        )
        assert done.returncode == 0, done.stderr
        return done.stdout.strip()

    assert command("pending") == "null"
    run_id = command("start", "--command", "/ship-phase v0.9", "--plan", "v0.9", "--tests", "277")
    assert schema.RUN_ID.match(run_id) and paths.current_run_id() == run_id
    assert '"run_id": "' + run_id in command("pending")
    command("finish", "--phases", "1", "--issues", "3")
    assert command("pending") == "null"
    assert paths.current_run_id() is None, "a finished run is still the active one"
    assert paths.events_path(run_id).read_text(encoding="utf-8").count("\n") == 2
    assert command("resume") == ""  # used wrongly: it still exits 0, and notes why
    assert "run command refused" in paths.errors_path().read_text(encoding="utf-8")


def test_a_huge_or_malformed_line_never_stops_the_run_context(run_log):
    first = run_log.start()
    run_log.emit("version.start", {"version": "v0"})
    last = run_log.events()[-1]
    run_log.raw("[" * 200_000 + "\n")
    run_log.raw(json.dumps(last | {"type": "step.held", "status": "held", "data": "not an object"}) + "\n")
    info = run.pending()
    assert info is not None and info.run_id == first and info.open == ["version v0"]
    second = run.new("/ship-phase v0.9", ["v0.9"], {"tests": 1})
    assert second != first and paths.current_run_id() == second


@pytest.mark.parametrize("bad", ["../outside", "run-20991231-235959", "run-1"])
def test_resume_refuses_an_id_that_names_no_run(run_log, runs_dir, bad):
    active = run_log.start()
    before = sorted(path.name for path in runs_dir.iterdir())
    with pytest.raises(ValueError, match="names no run"):
        run.resume(bad)
    assert paths.current_run_id() == active, "the active run stays active"
    assert sorted(path.name for path in runs_dir.iterdir()) == before, "no folder and no file was made"
    assert not (runs_dir.parent / "outside").exists()
    done = subprocess.run([sys.executable, "-m", "tracking.tracker.run", "resume", bad], capture_output=True,
                          text=True, cwd=ROOT, check=False)
    assert (done.returncode, done.stdout) == (0, ""), "the command form exits 0 and prints no gap"
    assert "names no run" in run_log.errors()
