"""Replay (tracking/tracker/replay.py): a recorded run appended into a new run, at a pace."""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import timedelta
from pathlib import Path
from typing import Any

from tests.tracking.conftest import GOLDEN_RUNS, RUN_START, Clock, golden_state
from tracking.tracker import paths, schema
from tracking.tracker.reduce import reduce
from tracking.tracker.replay import replay

ROOT = Path(__file__).resolve().parents[2]


def shape(tree: list[dict[str, Any]]) -> list[tuple[str, str, str, list[Any]]]:
    return [(node["kind"], node["id"], node["status"], shape(node["children"])) for node in tree]


def test_a_recorded_run_is_replayed_into_a_new_run_at_its_pace(runs_dir):
    source = GOLDEN_RUNS / "waves" / "events.jsonl"
    pauses: list[float] = []
    clock = Clock(RUN_START, timedelta(seconds=1))
    run_id = replay(source, speed=60, max_gap_s=2.0, sleep=pauses.append, now=clock)
    assert schema.RUN_ID.match(run_id) and run_id != json.loads(source.read_text().splitlines()[0])["run_id"]
    lines = paths.events_path(run_id).read_text(encoding="utf-8").splitlines(keepends=True)
    assert len(lines) == len(source.read_text(encoding="utf-8").splitlines())
    events = [json.loads(line) for line in lines]
    assert all(event["run_id"] == run_id and schema.validate(event) == [] for event in events)
    assert [event["ts"] for event in events] == sorted(event["ts"] for event in events)
    assert pauses and max(pauses) == 2.0 and min(pauses) > 0, "the recorded pause, sped up and capped"
    replayed = reduce(lines, clock.moment)
    assert shape(replayed["tree"]) == shape(golden_state("waves")["tree"])
    assert replayed["kpi"] == golden_state("waves")["kpi"]
    assert paths.current_run_id() is None, "the replayed run ended, so it is no longer the active one"


def test_a_replay_copies_the_lines_a_reader_sets_aside(runs_dir):
    run_id = replay(GOLDEN_RUNS / "quarantine" / "events.jsonl", sleep=lambda _: None)
    state = reduce(paths.events_path(run_id).read_text(encoding="utf-8"), RUN_START + timedelta(days=30))
    assert state["set_aside"] == 3 and state["torn"] is True
    assert paths.current_run_id() == run_id, "an open run stays the active one"


def test_the_replay_command_prints_the_new_run(runs_dir):
    def command(*args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-m", "tracking.tracker.replay", *args], cwd=ROOT, capture_output=True,
            text=True, timeout=60,
        )

    done = command(str(GOLDEN_RUNS / "aborted" / "events.jsonl"), "--speed", "1000000", "--max-gap", "0")
    assert done.returncode == 0, done.stderr
    run_id = done.stdout.strip()
    assert (runs_dir / run_id / "events.jsonl").is_file()
    assert command(str(runs_dir / "missing.jsonl")).returncode == 1
