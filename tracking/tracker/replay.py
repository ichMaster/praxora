"""Replay a recorded run into a new run, at a pace, so the dashboard can be watched as if it ran now.

    python -m tracking.tracker.replay <events.jsonl> [--speed 60] [--max-gap 2]

Each line of the recorded log is appended to a new run in the runs folder, `current` pointing at it, after
the recorded pause between it and the line before, divided by `--speed` and at most `--max-gap` seconds. A
line that parses gets the new run's id and the moment it is written as its `ts`, so the replay reads as a
live run; any other line, a malformed or torn one included, is copied as it is, so the reader's tolerance
shows too. When the replayed run ends, `current` is released as `run.end` releases it. The golden runs of
`tests/tracking/golden/runs/` are its input for the owner's check of the dashboard.

It refuses, writing nothing, while a run is active or unfinished (`run.pending`): its own run would take
`current` from a live run, whose later events would then be lost, or hide a run its session's end closed from
the next `/ship-phase`.
"""

from __future__ import annotations

import sys
import time
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from tracking.tracker import emit, paths, run, schema
from tracking.tracker.reduce import parse_ts


def replay(
    source: Path,
    *,
    speed: float = 60.0,
    max_gap_s: float = 2.0,
    sleep: Callable[[float], object] = time.sleep,
    now: emit.Clock = emit.utc_now,
) -> str:
    """Append the recorded run at `source` into a new run; returns the new run's id. Raises `Refused`, before
    anything is written, while a run is active or unfinished."""
    active = paths.current_run_id() or getattr(run.pending(), "run_id", None)
    if active is not None:
        raise Refused(
            f"the run {active} is active or unfinished; let /ship-phase resume or replace it, or close it "
            f"(run resume {active}, then run finish --phases 0 --issues 0 --status fail), and replay after"
        )
    chunks = source.read_bytes().split(b"\n")
    run_id, _ = run.allocate(now())
    paths.current_pointer().write_text(run_id, encoding="utf-8")
    target = paths.events_path(run_id)
    previous: datetime | None = None
    closed = False
    for index, raw in enumerate(chunks):
        last = index == len(chunks) - 1
        if last and not raw:
            break
        event = _parse(raw)
        if event is None:
            emit.append(target, raw if last else raw + b"\n")
            continue
        moment = parse_ts(event.get("ts"))
        if previous is not None and moment is not None and speed > 0:
            pause = min(max(0.0, (moment - previous).total_seconds()) / speed, max_gap_s)
            if pause > 0:
                sleep(pause)
        previous = moment or previous
        event["run_id"] = run_id
        event["ts"] = emit.timestamp(now())
        emit.append(target, emit.line(event))
        closed = event.get("type") in run.CLOSING or (closed and event.get("type") != "run.resumed")
    if closed:
        run.release(run_id)
    return run_id


class Refused(Exception):
    """A replay that would take over a live or unfinished run."""


def _parse(raw: bytes) -> dict | None:
    event = schema.parse(raw)
    return event if isinstance(event, dict) else None


def main(argv: list[str]) -> int:
    import argparse

    parser = argparse.ArgumentParser(prog="tracking.tracker.replay")
    parser.add_argument("source", type=Path, help="a recorded events.jsonl")
    parser.add_argument("--speed", type=float, default=60.0, help="recorded seconds per second (default 60)")
    parser.add_argument("--max-gap", type=float, default=2.0, help="the longest pause in seconds (default 2)")
    args = parser.parse_args(argv)
    if not args.source.is_file():
        print(f"replay: no file {args.source}", file=sys.stderr)
        return 1
    try:
        print(replay(args.source, speed=args.speed, max_gap_s=args.max_gap))
    except Refused as refused:
        print(f"replay: {refused}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
