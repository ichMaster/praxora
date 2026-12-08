"""The event schema: the envelope, the catalogue and the scope each level needs.

specification/CONTRACTS.md §The event log is the contract; `tests/contract/test_event_log.py` reads its
catalogue table and compares it with `CATALOGUE`. `validate` lists the problems of an event and never raises:
the emitter must never fail, and the reader sets a bad line aside instead of stopping.
"""

from __future__ import annotations

import json
import math
import re
from typing import Any

#: The schema version every line carries in `v`.
VERSION = 1

REQUIRED = ("v", "ts", "run_id", "type", "scope", "emitter")
OPTIONAL = ("status", "data")

TS = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$")
RUN_ID = re.compile(r"^run-\d{8}-\d{6}$")
EMITTER = re.compile(r"^(skill|hook):[a-z0-9-]+$")

STATUSES = ("ok", "fail", "skip", "held", "running")

#: The steps of a phase: the skill each runs (`owner-trial` is the owner's trial, wherever it runs;
#: `review-version` is `review-and-fix-issues` run again on the whole version).
STEPS = (
    "test-plan",
    "generate-issues",
    "upload-issues",
    "execute-issues",
    "owner-trial",
    "test-audit",
    "review-and-fix-issues",
    "review-version",
    "release-version",
)

#: The scope's keys, outermost first, and the form of each value.
SCOPE = {
    "version": re.compile(r"^v\d+$"),
    "phase": re.compile(r"^v\d+\.\d+$"),
    "step": re.compile("^(" + "|".join(re.escape(step) for step in STEPS) + ")$"),
    "wave": re.compile(r"^[1-9]\d*$"),
    "issue": re.compile(r"^[A-Z][A-Z0-9]*-\d+$"),
}

#: The scope keys each family of events needs. `issue.*` also carries `wave` when the issues run in waves.
LEVELS = {
    "run": (),
    "tool": (),
    "harden": (),
    "version": ("version",),
    "phase": ("version", "phase"),
    "finding": ("version", "phase"),
    "release": ("version", "phase"),
    "step": ("version", "phase", "step"),
    "gate": ("version", "phase", "step"),
    "wave": ("version", "phase", "step", "wave"),
    "issue": ("version", "phase", "step", "issue"),
}

NONE = frozenset()

#: Every event type: the statuses it may carry (empty: no `status`) and the `data` keys it requires.
CATALOGUE: dict[str, tuple[frozenset[str], tuple[str, ...]]] = {
    "run.start": (NONE, ("command", "plan", "baseline", "git")),
    "run.resumed": (NONE, ("gap_s",)),
    "run.estimate": (NONE, ("source", "phases", "total")),
    "run.end": (frozenset({"ok", "fail"}), ("phases_done", "issues_done")),
    "run.aborted": (frozenset({"fail"}), ("reason",)),
    "version.start": (NONE, ()),
    "version.end": (frozenset({"ok"}), ()),
    "phase.start": (NONE, ()),
    "phase.end": (frozenset({"ok"}), ("tag",)),
    "phase.skipped": (frozenset({"skip"}), ("reason",)),
    "phase.decomposed": (frozenset({"ok"}), ("issues",)),
    "step.start": (NONE, ()),
    "step.end": (frozenset({"ok", "fail"}), ()),
    "step.held": (frozenset({"held"}), ("reason",)),
    "step.skipped": (frozenset({"skip"}), ("reason",)),
    "gate.blocked": (frozenset({"fail"}), ("gate", "reason")),
    "issue.uploaded": (frozenset({"ok"}), ("issue", "gh_number", "url")),
    "wave.start": (NONE, ("issues",)),
    "wave.end": (frozenset({"ok"}), ("merged", "sent_back")),
    "issue.start": (NONE, ("size", "area", "fork")),
    "issue.implement.end": (frozenset({"ok", "fail"}), ("files_changed",)),
    "issue.validate.end": (frozenset({"ok", "fail"}), ("attempt", "pytest", "ruff")),
    "issue.commit": (frozenset({"ok"}), ("sha", "files")),
    "issue.merged": (frozenset({"ok"}), ("sha",)),
    "issue.sent_back": (frozenset({"fail"}), ("reason", "attempt")),
    "issue.failed": (frozenset({"fail"}), ("attempt", "reason")),
    "issue.closed": (frozenset({"ok"}), ("gh_number",)),
    "issue.question": (frozenset({"held"}), ("question",)),
    "issue.blocked": (frozenset({"skip"}), ("blocked_by",)),
    "issue.end": (frozenset({"ok", "fail", "skip", "held"}), ("attempts",)),
    "finding.raised": (NONE, ("finding", "severity", "title")),
    "finding.classified": (NONE, ("finding", "disposition")),
    "finding.fixed": (frozenset({"ok"}), ("finding", "sha")),
    "finding.deferred": (frozenset({"skip"}), ("finding", "home")),
    "finding.validate.end": (frozenset({"ok", "fail"}), ("finding", "attempt", "pytest", "ruff")),
    "harden.start": (NONE, ("range",)),
    "harden.end": (frozenset({"ok", "fail"}), ("fixed", "held")),
    "harden.skipped": (frozenset({"skip"}), ("reason",)),
    "harden.finding.fixed": (frozenset({"ok"}), ("finding", "sha")),
    "harden.finding.held": (frozenset({"held"}), ("finding", "reason")),
    "tool.used": (frozenset({"ok", "fail"}), ("tool",)),
    "release.tagged": (frozenset({"ok"}), ("tag",)),
    "release.pushed": (frozenset({"ok"}), ("tag", "remote")),
}

#: The `data` fields with a closed set of values.
ENUMS = {
    ("issue.start", "size"): ("S", "M", "L"),
    ("issue.sent_back", "reason"): ("conflict", "red_gate"),
    ("finding.raised", "severity"): ("HIGH", "MEDIUM", "LOW"),
    ("finding.classified", "disposition"): ("fix-now", "defer"),
}


#: The longest gap a resumed run may report: ten years, in seconds.
GAP_MAX_S = 10 * 365 * 24 * 3600

#: The kind of value each `data` key the reducer reads as a structure or a number must hold. A line whose
#: key holds another kind is refused, so the reducer is never handed a value it cannot apply.
LIST, OBJECT, COUNT, SECONDS = "a list", "an object", "a count", "a number of seconds"
TYPES: dict[tuple[str, str], str] = {
    ("run.start", "plan"): LIST,
    ("run.start", "baseline"): OBJECT,
    ("run.start", "git"): OBJECT,
    ("run.resumed", "gap_s"): SECONDS,
    ("run.estimate", "phases"): LIST,
    ("run.end", "phases_done"): COUNT,
    ("run.end", "issues_done"): COUNT,
    ("phase.decomposed", "issues"): LIST,
    ("wave.start", "issues"): LIST,
    ("wave.end", "merged"): LIST,
    ("wave.end", "sent_back"): LIST,
    ("issue.uploaded", "gh_number"): COUNT,
    ("issue.implement.end", "files_changed"): COUNT,
    ("issue.validate.end", "attempt"): COUNT,
    ("issue.validate.end", "pytest"): OBJECT,
    ("issue.validate.end", "ruff"): OBJECT,
    ("issue.commit", "files"): COUNT,
    ("finding.validate.end", "attempt"): COUNT,
    ("finding.validate.end", "pytest"): OBJECT,
    ("finding.validate.end", "ruff"): OBJECT,
    ("issue.sent_back", "attempt"): COUNT,
    ("issue.failed", "attempt"): COUNT,
    ("issue.closed", "gh_number"): COUNT,
    ("issue.end", "attempts"): COUNT,
}


def _has_kind(value: Any, kind: str) -> bool:
    if kind == LIST:
        return isinstance(value, list)
    if kind == OBJECT:
        return isinstance(value, dict)
    if isinstance(value, bool):
        return False
    if kind == COUNT:
        return isinstance(value, int) and value >= 0
    return isinstance(value, (int, float)) and math.isfinite(value) and 0 <= value <= GAP_MAX_S


#: The longest line a writer makes, its newline included (CONTRACTS.md §The event log, "Writing"). A reader
#: sets a longer line aside before it parses it.
MAX_LINE_BYTES = 4096


def parse(line: str | bytes) -> Any:
    """One line's JSON, or None: a line over `MAX_LINE_BYTES`, or one that is not JSON (`NaN`, `Infinity`
    and a nesting too deep to parse included). Never raises, so one line never stops a reader."""
    raw = line.encode("utf-8", "replace") if isinstance(line, str) else line
    if len(raw) > MAX_LINE_BYTES:
        return None
    try:
        return loads(raw)
    except Exception:  # noqa: BLE001 - RecursionError too
        return None


def loads(text: str | bytes) -> Any:
    """A line's JSON, as the readers and the emit command take it: `NaN` and `Infinity` are refused, as
    JSON itself refuses them, so no state built from a line holds a value a JSON client cannot read."""
    return json.loads(text, parse_constant=_no_constant)


def _no_constant(name: str) -> Any:
    raise ValueError(f"{name} is not JSON")


def family(event_type: str) -> str:
    """The level an event belongs to: `issue.validate.end` → `issue`, `harden.finding.held` → `harden`."""
    return event_type.split(".", 1)[0]


def required_scope(event_type: str) -> tuple[str, ...]:
    return LEVELS.get(family(event_type), ())


def validate(event: Any) -> list[str]:
    """Every problem of `event` against the contract; an empty list when it is valid. Never raises."""
    if not isinstance(event, dict):
        return [f"an event is an object, not {type(event).__name__}"]
    problems = [f"no {key!r}" for key in REQUIRED if key not in event]
    problems += [f"unknown field {key!r}" for key in sorted(set(event) - set(REQUIRED) - set(OPTIONAL))]
    if "v" in event and event["v"] != VERSION:
        problems.append(f"v {event['v']!r} is not {VERSION}")
    for key, form in (("ts", TS), ("run_id", RUN_ID), ("emitter", EMITTER)):
        if key in event and not (isinstance(event[key], str) and form.match(event[key])):
            problems.append(f"{key} {event[key]!r} is not of the form {form.pattern}")
    event_type = event.get("type")
    if "type" in event and event_type not in CATALOGUE:
        problems.append(f"unknown type {event_type!r}")
        return problems
    if "scope" in event:
        problems += _scope_problems(event["scope"], event_type)
    if event_type is None:
        return problems
    statuses, data_keys = CATALOGUE[event_type]
    status = event.get("status")
    if status is not None and status not in STATUSES:
        problems.append(f"status {status!r} is not one of {', '.join(STATUSES)}")
    elif statuses and status not in statuses:
        problems.append(f"{event_type} has the status {' or '.join(sorted(statuses))}, not {status!r}")
    elif not statuses and status is not None:
        problems.append(f"{event_type} has no status")
    data = event.get("data", {})
    if not isinstance(data, dict):
        problems.append("data is an object")
        return problems
    problems += [f"{event_type} needs data.{key}" for key in data_keys if key not in data]
    for (typed, key), kind in TYPES.items():
        if typed == event_type and key in data and not _has_kind(data[key], kind):
            problems.append(f"{event_type} data.{key} is {kind}, not {_shown(data[key])}")
    for (typed, key), values in ENUMS.items():
        if typed == event_type and key in data and data[key] not in values:
            problems.append(f"{event_type} data.{key} {data[key]!r} is not one of {', '.join(values)}")
    return problems


def _scope_problems(scope: Any, event_type: Any) -> list[str]:
    if not isinstance(scope, dict):
        return ["scope is an object"]
    problems = [f"unknown scope key {key!r}" for key in sorted(set(scope) - set(SCOPE))]
    for key, form in SCOPE.items():
        if key in scope and not (isinstance(scope[key], str) and form.match(scope[key])):
            problems.append(f"scope.{key} {scope[key]!r} is not of the form {form.pattern}")
    if isinstance(event_type, str):
        needed = required_scope(event_type)
        problems += [f"{event_type} needs scope.{key}" for key in needed if key not in scope]
    return problems


def _shown(value: Any) -> str:
    """A value as a refusal names it: its type, and the value itself when it is short."""
    text = repr(value)
    return f"{type(value).__name__} {text}" if len(text) <= 40 else type(value).__name__
