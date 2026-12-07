"""The tracking tests' fixtures, each on a clock the test controls.

- `decision_log` (v0.3): the decision log of a temporary project.
- `runs_dir` (v0.4): the run monitor's temporary runs folder, which `isolated_home` set for the test.
- `run_log` (v0.4): a run in that folder, written through `emit` one event at a time, or copied whole from a
  golden run (`run_log("waves")`).

The golden runs (`golden/runs/<name>/`) are data: a recorded `events.jsonl` and the `state.json` it reduces
to at the run's fixed moment (`golden_now`). `uv run python -m tests.tracking.golden --write` writes the
states again when the reducer's output is meant to change.
"""

from __future__ import annotations

import json
import os
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from tracking.decisions import DecisionLog
from tracking.tracker import emit, paths, run

#: The moment every run of the tests starts.
RUN_START = datetime(2026, 12, 7, 9, 0, tzinfo=UTC)

#: The golden runs: each a recorded log and the state it reduces to.
GOLDEN_RUNS = Path(__file__).parent / "golden" / "runs"
GOLDEN = ("sequential", "waves", "aborted", "resumed", "quarantine")


def golden_lines(name: str) -> list[str]:
    """A golden run's lines, each with its newline (the torn last line of `quarantine` without one)."""
    return (GOLDEN_RUNS / name / "events.jsonl").read_text(encoding="utf-8").splitlines(keepends=True)


def golden_now(name: str) -> datetime:
    """The fixed moment a golden run is reduced at: four hours after it started."""
    run_id = json.loads(golden_lines(name)[0])["run_id"]
    return datetime.strptime(run_id, "run-%Y%m%d-%H%M%S").replace(tzinfo=UTC) + timedelta(hours=4)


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


@pytest.fixture
def runs_dir() -> Path:
    """The runs folder of this test: the temporary folder `isolated_home` put in `PRAXORA_RUNS_DIR`."""
    folder = Path(os.environ[paths.RUNS_DIR_ENV])
    assert folder.resolve() != (paths.main_tree() / paths.RUNS_FOLDER).resolve()
    return folder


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
        lines = self.path.read_text(encoding="utf-8").splitlines()
        return [json.loads(text) for text in lines if text.strip()]

    def errors(self) -> str:
        found = paths.errors_path()
        return found.read_text(encoding="utf-8") if found.exists() else ""


@pytest.fixture
def run_log(runs_dir: Path) -> RunLog:
    """A run in the test's runs folder, on a clock that moves thirty seconds at each event; `run_log(name)`
    copies a golden run instead."""
    return RunLog(runs_dir)
