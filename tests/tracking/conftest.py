"""The tracking tests' fixtures, each on a clock the test controls.

- `decision_log` (v0.3): the decision log of a temporary project.
- `RunLog` (v0.4): the run behind the `run_log` fixture of tests/conftest.py, written through `emit` one event
  at a time, or copied whole from a golden run (`run_log("waves")`).

The golden runs (`golden/runs/<name>/`) are data: a recorded `events.jsonl` and the `state.json` it reduces
to at the run's fixed moment (`golden_now`). `uv run python -m tests.tracking.golden --write` writes the
states again when the reducer's output is meant to change.

`transcript_line` and `write_transcript` (v0.6) make a fake Claude Code transcript, for the tokens a run's
sessions spent; a test writes it under its temporary home or a temporary configuration folder.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from tracking.decisions import DecisionLog
from tracking.tracker import emit, paths, run, schema

#: The moment every run of the tests starts.
RUN_START = datetime(2026, 12, 7, 9, 0, tzinfo=UTC)

#: The golden runs: each a recorded log and the state it reduces to.
GOLDEN_RUNS = Path(__file__).parent / "golden" / "runs"
GOLDEN = ("sequential", "waves", "aborted", "resumed", "quarantine", "hostile")


def golden_lines(name: str) -> list[str]:
    """A golden run's lines, each with its newline (the torn last line of `quarantine` without one)."""
    return (GOLDEN_RUNS / name / "events.jsonl").read_text(encoding="utf-8").splitlines(keepends=True)


def golden_now(name: str) -> datetime:
    """The fixed moment a golden run is reduced at: four hours after it started."""
    run_id = json.loads(golden_lines(name)[0])["run_id"]
    return datetime.strptime(run_id, "run-%Y%m%d-%H%M%S").replace(tzinfo=UTC) + timedelta(hours=4)


def transcript_line(ts: str, key: str, *, model: str = "claude-opus-5-5", input_tokens: int = 10,
                    output: int = 100, cache_read: int = 1000, write_5m: int = 0, write_1h: int = 0,
                    speed: str = "standard", text: str = "the reply") -> bytes:
    """One assistant line of a transcript, as Claude Code writes it: the message's id, model and usage."""
    usage = {"input_tokens": input_tokens, "output_tokens": output, "cache_read_input_tokens": cache_read,
             "cache_creation_input_tokens": write_5m + write_1h, "speed": speed,
             "cache_creation": {"ephemeral_5m_input_tokens": write_5m, "ephemeral_1h_input_tokens": write_1h}}
    record = {"type": "assistant", "timestamp": ts,
              "message": {"id": key, "model": model, "role": "assistant",
                          "content": [{"type": "text", "text": text}], "usage": usage}}
    return (json.dumps(record) + "\n").encode()


def write_transcript(root: Path, session: str, lines: list[bytes], *, agent: str | None = None,
                     project: str = "-tmp-project") -> Path:
    """A transcript of `session` (or of its subagent `agent`) in the configuration folder `root`."""
    folder = root / "projects" / project
    path = folder / session / "subagents" / f"agent-{agent}.jsonl" if agent else folder / f"{session}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"".join(lines))
    return path


def golden_state(name: str) -> dict[str, Any]:
    """The state a golden run reduces to at `golden_now`, as `state.json` holds it."""
    return json.loads((GOLDEN_RUNS / name / "state.json").read_text(encoding="utf-8"))


class Clock:
    """A fixed clock that moves one minute each time it is read, so that every change has its own `ts`."""

    def __init__(self, start: datetime, step: timedelta = timedelta(minutes=1)) -> None:
        self.moment = start
        self.step = step

    def __call__(self) -> datetime:
        moment = self.moment
        self.moment += self.step
        return moment


@pytest.fixture
def decision_log(tmp_path: Path) -> DecisionLog:
    """The decision log of a temporary project (`.praxora/` and `specification/`), on a fixed clock."""
    (tmp_path / ".praxora").mkdir()
    (tmp_path / "specification").mkdir()
    return DecisionLog(tmp_path, now=Clock(datetime(2026, 12, 7, 9, 0, tzinfo=UTC)))


class RunLog:
    """A run of the tests: started with `start` and written one event at a time with `emit`, or copied from a
    golden run by calling it with the run's name."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.clock = Clock(RUN_START, timedelta(seconds=30))
        self.run_id: str | None = None

    def start(self, command: str = "/ship-phase v0.9", plan: tuple[str, ...] = ("v0.9",), tests: int = 100):
        """Start the run, outside any repository, so its git context is empty; returns its id."""
        self.run_id = run.start(command, list(plan), {"tests": tests}, now=self.clock, cwd=self.folder)
        return self.run_id

    def __call__(self, name: str) -> str:
        """Copy the golden run `name` into the runs folder and make it the active run; returns its id."""
        lines = golden_lines(name)
        self.run_id = json.loads(lines[0])["run_id"]
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text("".join(lines), encoding="utf-8")
        paths.current_pointer().write_text(self.run_id, encoding="utf-8")
        stamps = [json.loads(text)["ts"] for text in lines if text.endswith("\n") and text.startswith("{")]
        self.clock.moment = datetime.strptime(stamps[-1], "%Y-%m-%dT%H:%M:%S.%f%z") + timedelta(seconds=30)
        return self.run_id

    def emit(
        self, event_type: str, scope: dict[str, str] | None = None, status: str | None = None, *,
        emitter: str = "skill:ship-phase", **data: Any,
    ) -> None:
        """Append one event through `emit`; it fails the test when the event is refused."""
        written = emit.emit(
            event_type, emitter=emitter, scope=scope, status=status, data=data or None, now=self.clock
        )
        assert written, f"{event_type} was not written: {self.errors()}"

    def raw(self, text: str) -> None:
        """Append `text` as it is, a torn or malformed line included."""
        with self.path.open("a", encoding="utf-8") as log:
            log.write(text)

    @property
    def path(self) -> Path:
        assert self.run_id is not None, "start the run first"
        return paths.events_path(self.run_id)

    def events(self) -> list[dict[str, Any]]:
        """The run's lines that parse, in order: a torn, malformed or over-long line is left out."""
        lines = self.path.read_text(encoding="utf-8").splitlines()
        return [event for event in map(schema.parse, lines) if isinstance(event, dict)]

    def errors(self) -> str:
        found = paths.errors_path()
        return found.read_text(encoding="utf-8") if found.exists() else ""
