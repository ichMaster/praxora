"""Append one event to the active run's log: the only writer of `events.jsonl`.

The rules of specification/CONTRACTS.md §The event log, "Writing":
- the event is checked against the schema, and a credential-shaped value is redacted, before the write;
- it is one line of at most 4096 bytes, written with one `os.write` on an `O_APPEND` descriptor, so several
  processes append at once without a torn line; a longer payload is truncated, never split;
- `emit` never raises: a failure is noted in the runs folder's error log, best effort. Tracking watches the
  pipeline and must never fail a step of it.

The command form, for the skills (it always exits 0):

    python3 -m tracking.tracker.emit <type> --emitter skill:<name> [--scope k=v,…] [--status S] [--data JSON]

An event the command does not write, for any reason but there being no active run, is also printed on stderr
as one line after `refused: `, so the skill that sent it sees the reason and sends it again corrected.
"""

from __future__ import annotations

import json
import os
import sys
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

from tracking.tracker import paths, redact, schema

#: A line's budget in bytes, its newline included.
MAX_LINE_BYTES = schema.MAX_LINE_BYTES

Clock = Callable[[], datetime]


def utc_now() -> datetime:
    return datetime.now(UTC)


def timestamp(moment: datetime) -> str:
    """`moment` in the contract's form: UTC, milliseconds, a `Z`."""
    moment = moment.astimezone(UTC)
    return moment.strftime("%Y-%m-%dT%H:%M:%S.") + f"{moment.microsecond // 1000:03d}Z"


def build(
    event_type: str,
    *,
    emitter: str,
    run_id: str,
    scope: dict[str, str] | None = None,
    status: str | None = None,
    data: dict[str, Any] | None = None,
    now: Clock = utc_now,
) -> dict[str, Any]:
    """The event, redacted and fitted to the line's budget. It reads only the clock."""
    event: dict[str, Any] = {
        "v": schema.VERSION,
        "ts": timestamp(now()),
        "run_id": run_id,
        "type": event_type,
        "scope": dict(scope or {}),
        "emitter": emitter,
    }
    if status is not None:
        event["status"] = status
    if data:
        event["data"] = data
    return fit(redact.redact(event))


#: The steps `fit` tries, in order: the longest string kept, and the most entries a list keeps (None: all).
SHORTER = ((512, None), (128, None), (128, 20), (32, 8), (32, 2))


def fit(event: dict[str, Any]) -> dict[str, Any]:
    """`event` shortened until its line fits `MAX_LINE_BYTES`: the payload truncated, the event never lost.

    Its strings are shortened first, then its lists cut to their first entries, the count of the rest in
    `_dropped` by the list's path; the last step keeps only the data the schema requires for its type,
    shortened, so the event is still written."""
    if len(line(event)) <= MAX_LINE_BYTES:
        return event
    data = event.get("data")
    if isinstance(data, dict):
        for limit, items in SHORTER:
            candidate = _shortened(event, data, limit, items)
            if len(line(candidate)) <= MAX_LINE_BYTES:
                return candidate
        _, required = schema.CATALOGUE.get(str(event.get("type")), (frozenset(), ()))
        kept = {key: data[key] for key in required if key in data}
        candidate = _shortened(event, kept, 16, 1)
        if len(line(candidate)) <= MAX_LINE_BYTES:
            return candidate
    return {**event, "data": {"_truncated": True}}


def _shortened(event: dict[str, Any], data: dict[str, Any], limit: int, items: int | None) -> dict[str, Any]:
    dropped: dict[str, int] = {}
    trimmed, _ = redact.truncate(data, limit, items, dropped=dropped)
    marks: dict[str, Any] = {"_truncated": True, **({"_dropped": dropped} if dropped else {})}
    return {**event, "data": {**trimmed, **marks}}


def line(event: dict[str, Any]) -> bytes:
    """The event as one line of JSON in UTF-8, with its newline."""
    text = json.dumps(event, separators=(",", ":"), ensure_ascii=False, allow_nan=False, default=str)
    return (text + "\n").encode("utf-8")


def emit(
    event_type: str,
    *,
    emitter: str,
    scope: dict[str, str] | None = None,
    status: str | None = None,
    data: dict[str, Any] | None = None,
    now: Clock = utc_now,
    tell: Callable[[str], None] | None = None,
) -> bool:
    """Append one event to the active run; True when it was written. Never raises.

    Without an active run nothing is written: there is no run to attribute the event to. An event refused or
    lost is noted in the error log and, when `tell` is given, its reason is passed to it too.
    """
    try:
        run_id = paths.current_run_id()
        if run_id is None:
            return False
        event = build(
            event_type, emitter=emitter, run_id=run_id, scope=scope, status=status, data=data, now=now
        )
        problems = schema.validate(event)
        if problems:
            reason = f"{event_type} refused: {'; '.join(problems)}"
            note(reason, now)
            _tell(tell, reason)
            return False
        append(paths.events_path(run_id), line(event))
        return True
    except BaseException as error:  # noqa: BLE001 - never raising is the contract
        reason = f"{event_type} lost: {type(error).__name__}: {error}"
        note(reason, now)
        _tell(tell, reason)
        return False


def _tell(tell: Callable[[str], None] | None, reason: str) -> None:
    """Pass a refusal's reason, redacted, to `tell`. Best effort: silence here is allowed, a raise is not."""
    if tell is None:
        return
    try:
        tell(redact.redact_text(reason))
    except BaseException:  # noqa: BLE001, S110
        pass


def _to_stderr(reason: str) -> None:
    """The command's report of an event it did not write: one line on stderr, after `refused: `."""
    print(f"refused: {reason}", file=sys.stderr, flush=True)


def append(path: os.PathLike[str] | str, payload: bytes) -> None:
    """One open, one write, one close; the folder made first. Raises: the caller guards it."""
    folder = os.path.dirname(os.fspath(path))
    os.makedirs(folder, exist_ok=True)
    descriptor = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
    try:
        os.write(descriptor, payload)
    finally:
        os.close(descriptor)


def seal(path: os.PathLike[str] | str) -> None:
    """End a torn last line with its newline, so the next event starts a line of its own. Raises: the
    caller guards it. A writer that follows a crash calls it first: the torn line is then set aside alone."""
    try:
        size = os.path.getsize(path)
    except FileNotFoundError:
        return
    if size == 0:
        return
    with open(path, "rb") as log:
        log.seek(-1, os.SEEK_END)
        last = log.read(1)
    if last != b"\n":
        append(path, b"\n")


def note(message: str, now: Clock = utc_now) -> None:
    """Note a lost event in the error log. Best effort: silence here is allowed, a raise is not."""
    try:
        stamp = timestamp(now())
    except BaseException:  # noqa: BLE001
        stamp = "?"
    try:
        append(paths.errors_path(), f"{stamp} {redact.redact_text(message)}\n".encode())
    except BaseException:  # noqa: BLE001, S110
        pass


def parse_scope(text: str) -> dict[str, str]:
    """`version=v0,phase=v0.4` → a scope; a pair without `=` is ignored."""
    pairs = (part.split("=", 1) for part in text.split(",") if "=" in part)
    return {key.strip(): value.strip() for key, value in pairs}


def main(argv: list[str]) -> int:
    """The command form. It always exits 0: a skill goes on whatever happens here."""
    try:
        import argparse

        parser = argparse.ArgumentParser(prog="tracking.tracker.emit", description="Append one event.")
        parser.add_argument("type")
        parser.add_argument("--emitter", required=True)
        parser.add_argument("--scope", default="", help="comma-separated key=value pairs")
        parser.add_argument("--status", default=None)
        parser.add_argument("--data", default=None, help="a JSON object")
        args = parser.parse_args(argv)
        data = schema.loads(args.data) if args.data else None
        if data is not None and not isinstance(data, dict):
            raise ValueError("--data is not a JSON object")
        emit(args.type, emitter=args.emitter, scope=parse_scope(args.scope), status=args.status, data=data,
             tell=_to_stderr)
    except SystemExit as stop:
        if stop.code not in (0, None):
            note(f"emit command refused: {argv[:1]}")
            _tell(_to_stderr, f"the command was used wrongly: {argv[:1]}")
    except BaseException as error:  # noqa: BLE001
        note(f"emit command failed: {type(error).__name__}: {error}")
        _tell(_to_stderr, f"emit command failed: {type(error).__name__}: {error}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
