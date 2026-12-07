"""The tracking tests' fixtures: the decision log on a temporary project, with a clock the test controls."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from tracking.decisions import DecisionLog


class Clock:
    """A fixed clock that moves one minute each time it is read, so that every change has its own `ts`."""

    def __init__(self, start: datetime) -> None:
        self.moment = start

    def __call__(self) -> datetime:
        moment = self.moment
        self.moment += timedelta(minutes=1)
        return moment


@pytest.fixture
def decision_log(tmp_path: Path) -> DecisionLog:
    """The decision log of a temporary project (`.praxora/` and `specification/`), on a fixed clock."""
    (tmp_path / ".praxora").mkdir()
    (tmp_path / "specification").mkdir()
    return DecisionLog(tmp_path, now=Clock(datetime(2026, 12, 7, 9, 0, tzinfo=UTC)))
