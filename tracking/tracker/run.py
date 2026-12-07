"""A run's context: its start, the unfinished run at the next start, its resume or replacement, its end.

A run left open is the normal result of a red gate or a closed session, not an error. This module never
decides what happens to one: `pending` reports it, a run its session's end closed included, and `ship-phase`
asks the owner whether to `resume` it or start a `new` run, which closes it with `run.aborted` when it is
still open and names it in its own `run.start` (`resumes`).

The command form, for `ship-phase` (it always exits 0):

    python3 -m tracking.tracker.run pending
    python3 -m tracking.tracker.run start --command "/ship-phase v0.5" --plan v0.5 --tests 277
    python3 -m tracking.tracker.run resume <run-id>
    python3 -m tracking.tracker.run new --command … --plan … --tests …
    python3 -m tracking.tracker.run finish --phases 1 --issues 5 [--status fail]
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from tracking.tracker import emit, paths, redact, schema

EMITTER = "skill:ship-phase"

#: The events that close a run.
CLOSING = {"run.end", "run.aborted"}

#: The emitter of the `run.aborted` a session's end writes (tracking/hooks/on_session_end.py).
SESSION_END = "hook:on-session-end"

#: The last part of a type that ends the node its `*.start` opened.
ENDS = {"end", "skipped", "aborted"}


@dataclass(frozen=True)
class Pending:
    """An unfinished run, as the owner is shown it before choosing."""

    run_id: str
    command: str
    started: str
    last_ts: str
    events: int
    open: list[str] = field(default_factory=list)
    held: str | None = None
    torn: bool = False
    closed_by_session: str | None = None

    def gap_s(self, now: datetime) -> int:
        """The seconds since the run's last event."""
        try:
            last = datetime.strptime(self.last_ts, "%Y-%m-%dT%H:%M:%S.%f%z")
        except ValueError:
            return 0
        return max(0, int((now - last).total_seconds()))


def new_run_id(now: datetime) -> str:
    return now.astimezone(UTC).strftime("run-%Y%m%d-%H%M%S")


def git_context(cwd: Path | None = None) -> dict[str, str | None]:
    """The branch, HEAD commit and remote of the repository at `cwd`; `None` where git says nothing."""
    folder = cwd if cwd is not None else paths.main_tree()
    env = {name: value for name, value in os.environ.items() if name not in paths.GIT_LOCATION}

    def git(*args: str) -> str | None:
        try:
            done = subprocess.run(
                ["git", *args], cwd=folder, env=env, capture_output=True, text=True, timeout=5
            )
        except (OSError, subprocess.SubprocessError):
            return None
        return (done.stdout.strip() or None) if done.returncode == 0 else None

    return {
        "branch": git("rev-parse", "--abbrev-ref", "HEAD"),
        "head_sha": git("rev-parse", "--short", "HEAD"),
        "remote": without_credentials(git("remote", "get-url", "origin")),
    }


def without_credentials(url: str | None) -> str | None:
    """`url` without the user and password a remote's URL may carry (`https://user:token@host/…`)."""
    return None if url is None else redact.without_userinfo(url)


def read_events(run_id: str) -> tuple[list[dict[str, Any]], bool]:
    """A run's events that parse, and whether its last line is torn (does not parse)."""
    path = paths.events_path(run_id)
    if not path.is_file():
        return [], False
    events: list[dict[str, Any]] = []
    torn = False
    for text in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not text.strip():
            continue
        event = schema.parse(text)
        torn = event is None
        if event is not None and not schema.validate(event):
            events.append(event)
    return events, torn


def open_nodes(events: list[dict[str, Any]]) -> list[str]:
    """The nodes started and not yet ended, outermost first: `phase v0.4`, `step execute-issues`, …"""
    started: dict[str, str] = {}
    for event in events:
        kind, _, last = str(event.get("type", "")).rpartition(".")
        if not kind or kind == "run":
            continue
        scope = event.get("scope")
        if not isinstance(scope, dict):
            scope = {}
        key = f"{kind}:{json.dumps(scope, sort_keys=True)}"
        if last == "start":
            started[key] = f"{kind} {scope.get(kind, '')}".strip()
        elif last in ENDS:
            started.pop(key, None)
    return list(started.values())


def pending() -> Pending | None:
    """The unfinished run, or None. It changes nothing.

    It is the active run while it is open (no `run.end` or `run.aborted` since its start or its last
    `run.resumed`). With no active run, it is the newest run when its last close is the `run.aborted` its
    session's end wrote: the session stopped, the work did not, and the owner may resume it
    (`closed_by_session` holds the reason)."""
    active = paths.current_run_id()
    run_id = active or newest()
    if run_id is None:
        return None
    events, torn = read_events(run_id)
    marks = [event for event in events if event.get("type") in (*CLOSING, "run.resumed")]
    last = marks[-1] if marks else None
    closed_by_session = None
    if last is not None and last.get("type") in CLOSING:
        if active is not None or last.get("type") != "run.aborted" or last.get("emitter") != SESSION_END:
            return None
        closed_by_session = str((last.get("data") or {}).get("reason") or "the session ended")
    elif active is None or not events:
        return None
    first = next((event for event in events if event.get("type") == "run.start"), events[0])
    held = None
    for event in events:
        if event.get("type") == "step.held":
            held = (event.get("data") or {}).get("reason")
        elif held is not None and event.get("type") not in {"tool.used"}:
            held = None
    return Pending(
        run_id=run_id,
        command=str((first.get("data") or {}).get("command", "")),
        started=str(first.get("ts", "")),
        last_ts=str(events[-1].get("ts", "")),
        events=len(events),
        open=open_nodes(events),
        held=held,
        torn=torn,
        closed_by_session=closed_by_session,
    )


def newest() -> str | None:
    """The newest run of the runs folder, by its id, or None."""
    try:
        names = [item.name for item in paths.runs_root().iterdir() if schema.RUN_ID.match(item.name)]
    except OSError:
        return None
    return max(names, default=None)


def start(
    command: str,
    plan: list[str],
    baseline: dict[str, int],
    *,
    resumes: str | None = None,
    now: emit.Clock = emit.utc_now,
    cwd: Path | None = None,
) -> str:
    """A new run: its folder, `current` pointing at it, and `run.start`. Returns its id."""
    run_id, moment = allocate(now())
    paths.current_pointer().write_text(run_id, encoding="utf-8")
    data: dict[str, Any] = {"command": command, "plan": plan, "baseline": baseline, "git": git_context(cwd)}
    if resumes:
        data["resumes"] = resumes
    emit.emit("run.start", emitter=EMITTER, data=data, now=lambda: moment)
    return run_id


def allocate(moment: datetime) -> tuple[str, datetime]:
    """A new run's id and its folder, made; two runs in one second take the next free second."""
    run_id = new_run_id(moment)
    while paths.run_dir(run_id).exists():
        moment = datetime.fromtimestamp(moment.timestamp() + 1, UTC)
        run_id = new_run_id(moment)
    paths.run_dir(run_id).mkdir(parents=True)
    return run_id, moment


def resume(run_id: str, *, now: emit.Clock = emit.utc_now) -> int:
    """Go on with the unfinished run `run_id`: `run.resumed` with the gap since its last event. Raises
    ValueError, before anything is written, for an id that names no run of the runs folder with a log."""
    if not (schema.RUN_ID.match(run_id) and paths.events_path(run_id).is_file()):
        raise ValueError(f"{run_id!r} names no run with a log in the runs folder")
    info = pending()
    moment = now()
    gap = info.gap_s(moment) if info is not None and info.run_id == run_id else 0
    paths.current_pointer().write_text(run_id, encoding="utf-8")
    seal(run_id)
    emit.emit("run.resumed", emitter=EMITTER, data={"gap_s": gap}, now=lambda: moment)
    return gap


def seal(run_id: str) -> None:
    """End a torn last line of the run's log, which a stopped session may have left, so the next event is a
    line of its own and the torn one is set aside alone. Never raises."""
    try:
        emit.seal(paths.events_path(run_id))
    except OSError:
        pass


def new(
    command: str,
    plan: list[str],
    baseline: dict[str, int],
    *,
    now: emit.Clock = emit.utc_now,
    cwd: Path | None = None,
) -> str:
    """A new run in place of the unfinished one, named in `resumes`; an open one is closed with
    `run.aborted` first, one its session's end closed already is."""
    info = pending()
    if info is not None and info.closed_by_session is None:
        seal(info.run_id)
        emit.emit(
            "run.aborted", emitter=EMITTER, status="fail", data={"reason": "replaced by a new run"}, now=now
        )
    return start(command, plan, baseline, resumes=info.run_id if info else None, now=now, cwd=cwd)


def finish(phases_done: int, issues_done: int, status: str = "ok", *, now: emit.Clock = emit.utc_now) -> None:
    """Close the active run with `run.end`, and release `current`."""
    run_id = paths.current_run_id()
    data = {"phases_done": phases_done, "issues_done": issues_done}
    if emit.emit("run.end", emitter=EMITTER, status=status, data=data, now=now) and run_id is not None:
        release(run_id)


def release(run_id: str) -> None:
    """`current` names `run_id` no more: the run has ended, and nothing else is written to it."""
    try:
        pointer = paths.current_pointer()
        if pointer.is_file() and pointer.read_text(encoding="utf-8").strip() == run_id:
            pointer.unlink()
    except OSError:
        pass


def main(argv: list[str]) -> int:
    """The command form. It always exits 0; what it found or made is printed on stdout."""
    try:
        import argparse

        parser = argparse.ArgumentParser(prog="tracking.tracker.run")
        verbs = parser.add_subparsers(dest="verb", required=True)
        verbs.add_parser("pending")
        for name in ("start", "new"):
            verb = verbs.add_parser(name)
            verb.add_argument("--command", required=True)
            verb.add_argument("--plan", required=True, help="comma-separated phase ids")
            verb.add_argument("--tests", type=int, required=True, help="the baseline's passing tests")
        verbs.add_parser("resume").add_argument("run_id")
        finished = verbs.add_parser("finish")
        finished.add_argument("--phases", type=int, required=True)
        finished.add_argument("--issues", type=int, required=True)
        finished.add_argument("--status", default="ok", choices=("ok", "fail"))
        args = parser.parse_args(argv)
        if args.verb == "pending":
            info = pending()
            print(json.dumps(asdict(info) if info else None))
        elif args.verb in ("start", "new"):
            plan = [phase.strip() for phase in args.plan.split(",") if phase.strip()]
            made = start if args.verb == "start" else new
            print(made(args.command, plan, {"tests": args.tests}))
        elif args.verb == "resume":
            print(resume(args.run_id))
        else:
            finish(args.phases, args.issues, args.status)
    except SystemExit:
        emit.note(f"run command refused: {argv[:1]}")
    except BaseException as error:  # noqa: BLE001 - a skill goes on whatever happens here
        emit.note(f"run command failed: {type(error).__name__}: {error}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
