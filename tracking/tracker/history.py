"""The runs of the runs folder: listed, shown and compared, each reduced in memory from its own log.

The dashboard (`tracking/dashboard/`) reads every run through `Runs`. Nothing here writes: there is no index
file and no state snapshot, since every row comes again from the logs, and a log is read on from where the
last read of it stopped. The tokens of a run come from the transcripts of the sessions its log names
(`tracking.tracker.tokens`), each read on the same way. The listing has the shape of CONTRACTS.md §Runs
(`GET /api/runs`).
"""

from __future__ import annotations

import os
import threading
from datetime import datetime
from typing import Any

from tracking.tracker import paths, schema
from tracking.tracker.reduce import Reducer, empty_state
from tracking.tracker.tokens import Transcripts

#: The most of a log one read takes in memory at once.
CHUNK = 1 << 20

#: A finding no later event has settled.
OPEN_FINDINGS = {"open", "deferred", "held"}


def run_ids() -> list[str]:
    """The runs of the runs folder, newest first: each folder whose name is a run id."""
    try:
        with os.scandir(paths.runs_root()) as entries:
            found = [entry.name for entry in entries if schema.RUN_ID.match(entry.name) and entry.is_dir()]
    except OSError:
        return []
    return sorted(found, reverse=True)


def folder_name() -> str:
    """The runs folder as the listing names it: from the main working tree when it is inside it."""
    root = paths.runs_root()
    try:
        return root.relative_to(paths.main_tree()).as_posix()
    except ValueError:
        return str(root)


class Tail:
    """One run's log, read on from where the last read stopped, into one `Reducer`. A log that is shorter
    than what was read, or another file in its place, is read again from its start."""

    def __init__(self, run_id: str) -> None:
        self.run_id = run_id
        self.reducer = Reducer()
        self.offset = 0
        self.identity: tuple[int, int] | None = None

    def read(self) -> Reducer:
        try:
            with open(paths.events_path(self.run_id), "rb") as log:
                stat = os.fstat(log.fileno())
                identity = (stat.st_dev, stat.st_ino)
                if identity != self.identity or stat.st_size < self.offset:
                    self.reducer, self.offset, self.identity = Reducer(), 0, identity
                log.seek(self.offset)
                while chunk := log.read(CHUNK):
                    self.reducer.feed(chunk)
                    self.offset += len(chunk)
        except FileNotFoundError:
            self.reducer, self.offset, self.identity = Reducer(), 0, None
        except OSError:
            pass  # unreadable for now: the state read so far stands
        return self.reducer


class Runs:
    """Every run's `Tail`, kept between reads. Safe to use from several threads."""

    def __init__(self) -> None:
        self._tails: dict[str, Tail] = {}
        self._transcripts = Transcripts()
        self._lock = threading.Lock()

    def state(self, run_id: str, now: datetime) -> dict[str, Any]:
        """The run's reduced state at `now`, with the tokens its sessions spent, from their transcripts."""
        with self._lock:
            tail = self._tails.setdefault(run_id, Tail(run_id))
            try:
                reducer = tail.read()
                return reducer.state(now, self._transcripts.usage(reducer.sessions))
            except Exception as error:  # noqa: BLE001 - a fault in one run shows on that run, not on every run
                del self._tails[run_id]  # read again from its start next time
                reason = f"the run could not be reduced ({type(error).__name__})"
                return empty_state() | {"id": run_id, "status": "fail", "reason": reason}

    def size(self, run_id: str) -> int:
        """The bytes of the run's log, or -1 without one: a change of it is a change of the run."""
        try:
            return paths.events_path(run_id).stat().st_size
        except OSError:
            return -1

    def shown(self, requested: str | None = None) -> str | None:
        """The run to show: the one asked for; else the active run; else the newest; None without a run."""
        if requested is not None:
            return requested
        current = paths.current_run_id()
        if current and schema.RUN_ID.match(current) and paths.run_dir(current).is_dir():
            return current
        listed = run_ids()
        return listed[0] if listed else None

    def shown_state(self, requested: str | None, now: datetime) -> dict[str, Any]:
        """The state of the run to show, or the empty state when there is no run."""
        run_id = self.shown(requested)
        return self.state(run_id, now) if run_id else empty_state()

    def listing(self, now: datetime) -> dict[str, Any]:
        """The runs, newest first, with their status (CONTRACTS.md §Runs, `GET /api/runs`)."""
        ids = run_ids()
        self._forget(ids)
        runs = []
        for run_id in ids:
            state = self.state(run_id, now)
            runs.append({
                "id": run_id, "command": state["command"], "plan": state["plan"], "started": state["started"],
                "ended": state["ended"], "status": state["status"] or "running", "reason": state["reason"],
            })
        current = paths.current_run_id()
        return {
            "folder": folder_name(),
            "exists": paths.runs_root().is_dir(),
            "current": current if current and schema.RUN_ID.match(current) else None,
            "runs": runs,
        }

    def history(self, now: datetime) -> dict[str, Any]:
        """Each run summarised, newest first, and each phase across the runs that ran it."""
        ids = run_ids()
        self._forget(ids)
        rows = [summary(run_id, self.state(run_id, now)) for run_id in ids]
        phases: dict[str, dict[str, dict[str, Any]]] = {}
        for run_id in ids:
            for phase in phase_rows(self.state(run_id, now)):
                phases.setdefault(phase.pop("phase"), {})[run_id] = phase
        return {"runs": rows, "phases": dict(sorted(phases.items())), "single_run": len(rows) < 2}

    def _forget(self, ids: list[str]) -> None:
        with self._lock:
            for gone in set(self._tails) - set(ids):
                del self._tails[gone]


def summary(run_id: str, state: dict[str, Any]) -> dict[str, Any]:
    """One run in a row: its outcome, its time, its issues and how many went through on the first try."""
    kpi, panels = state["kpi"], state["panels"]
    done = panels["velocity"]["issues"]
    first = sum(1 for issue in done if issue.get("attempts", 1) <= 1)
    return {
        "id": run_id,
        "command": state["command"],
        "status": state["status"] or "running",
        "reason": state["reason"],
        "started": state["started"],
        "ended": state["ended"],
        "elapsed_s": state["elapsed_s"],
        "idle_s": state["idle_s"],
        "phases_done": kpi["phases_done"],
        "phases_planned": kpi["phases_planned"],
        "issues_done": kpi["issues_done"],
        "issues_planned": kpi["issues_planned"],
        "sent_back": kpi["sent_back"],
        "first_pass_rate": round(first / len(done), 3) if done else None,
        "mean_issue_s": panels["velocity"]["mean_issue_s"],
        "tests_passed": kpi["tests_passed"],
        "tests_failed": kpi["tests_failed"],
        "findings": len(panels["findings"]),
        "findings_open": sum(1 for finding in panels["findings"] if finding["outcome"] in OPEN_FINDINGS),
        "set_aside": state["set_aside"],
    }


def phase_rows(state: dict[str, Any]) -> list[dict[str, Any]]:
    """Each phase of a run: its status, its time, its issues and their attempts beyond the first."""
    rows = []
    for version in state["tree"]:
        for phase in version["children"]:
            if phase["kind"] != "phase":
                continue
            issues = [node for node in walk(phase["children"]) if node["kind"] == "issue"]
            rows.append({
                "phase": phase["id"],
                "status": phase["status"],
                "elapsed_s": phase.get("elapsed_s", 0.0),
                "issues": len({node["id"] for node in issues}),
                "retries": sum(max(0, node["issue"]["attempts"] - 1) for node in latest(issues)),
            })
    return rows


def walk(tree: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Every node of a tree, each before its children."""
    return [found for node in tree for found in (node, *walk(node["children"]))]


def latest(issues: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Each issue once, at its last node: a sent-back issue has a node in each wave it ran in."""
    return list({node["id"]: node for node in issues}.values())
