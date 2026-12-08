"""The event schema (tracking/tracker/schema.py): the envelope, the catalogue, the scope of each level."""

from __future__ import annotations

from typing import Any

import pytest

from tracking.tracker import schema

#: The scope of each family, as wide as it may be.
SCOPES = {
    "run": {},
    "tool": {},
    "harden": {},
    "version": {"version": "v0"},
    "phase": {"version": "v0", "phase": "v0.4"},
    "finding": {"version": "v0", "phase": "v0.4"},
    "release": {"version": "v0", "phase": "v0.4"},
    "step": {"version": "v0", "phase": "v0.4", "step": "execute-issues"},
    "gate": {"version": "v0", "phase": "v0.4", "step": "execute-issues"},
    "wave": {"version": "v0", "phase": "v0.4", "step": "execute-issues", "wave": "1"},
    "issue": {"version": "v0", "phase": "v0.4", "step": "execute-issues", "wave": "2", "issue": "PRAX-012"},
}

#: A valid example of every type: its status and its data.
EXAMPLES: dict[str, tuple[str | None, dict[str, Any]]] = {
    "run.start": (None, {"command": "/ship-phase v0.4", "plan": ["v0.4"], "baseline": {"tests": 277},
                         "git": {"branch": "main", "head_sha": "fd40145", "remote": None}}),
    "run.resumed": (None, {"gap_s": 3600}),
    "run.estimate": (None, {"source": "issues", "phases": [{"id": "v0.4", "issues_low": 4, "issues_high": 6,
                                                            "duration_s": 7200}], "total": 7200}),
    "run.end": ("ok", {"phases_done": 1, "issues_done": 5}),
    "run.aborted": ("fail", {"reason": "the session ended"}),
    "version.start": (None, {}),
    "version.end": ("ok", {}),
    "phase.start": (None, {}),
    "phase.end": ("ok", {"tag": "v0.4.0"}),
    "phase.skipped": ("skip", {"reason": "released"}),
    "phase.decomposed": ("ok", {"issues": [{"id": "PRAX-012", "size": "L", "wave": 1}]}),
    "step.start": (None, {}),
    "step.end": ("ok", {}),
    "step.held": ("held", {"reason": "the owner tries the build"}),
    "step.skipped": ("skip", {"reason": "the owner skipped the version's review (D-069)"}),
    "gate.blocked": ("fail", {"gate": "tests", "reason": "2 failed"}),
    "issue.uploaded": ("ok", {"issue": "PRAX-012", "gh_number": 12, "url": "https://github.com/o/r/issues/12"}),
    "wave.start": (None, {"issues": ["PRAX-013", "PRAX-014"]}),
    "wave.end": ("ok", {"merged": ["PRAX-013"], "sent_back": ["PRAX-014"]}),
    "issue.start": (None, {"size": "M", "area": "tracking", "fork": None}),
    "issue.implement.end": ("ok", {"files_changed": 7}),
    "issue.validate.end": ("ok", {"attempt": 1, "pytest": {"passed": 300, "failed": 0, "duration_s": 61},
                                  "ruff": {"errors": 0}}),
    "issue.commit": ("ok", {"sha": "a1b2c3d", "files": 7}),
    "issue.merged": ("ok", {"sha": "a1b2c3d"}),
    "issue.sent_back": ("fail", {"reason": "conflict", "attempt": 1}),
    "issue.failed": ("fail", {"attempt": 2, "reason": "red gate"}),
    "issue.closed": ("ok", {"gh_number": 12}),
    "issue.question": ("held", {"question": "Which port?"}),
    "issue.blocked": ("skip", {"blocked_by": "PRAX-013"}),
    "issue.end": ("held", {"attempts": 1}),
    "finding.raised": (None, {"finding": 1, "severity": "MEDIUM", "title": "A link may leave the project"}),
    "finding.classified": (None, {"finding": 1, "disposition": "defer", "home": "v0.15"}),
    "finding.fixed": ("ok", {"finding": 1, "sha": "21c1fc1"}),
    "finding.deferred": ("skip", {"finding": 3, "home": "v0.15"}),
    "finding.validate.end": (
        "fail", {"finding": "v0.6-1", "attempt": 1, "ruff": {"errors": 0},
                 "pytest": {"passed": 900, "failed": 2, "duration_s": 250.0}},
    ),
    "harden.start": (None, {"range": "v0.4-v0.5"}),
    "harden.end": ("ok", {"fixed": 2, "held": 0}),
    "harden.skipped": ("skip", {"reason": "--no-harden"}),
    "harden.finding.fixed": ("ok", {"finding": "v0.4#3", "sha": "b2c3d4e"}),
    "harden.finding.held": ("held", {"finding": "v0.4#4", "reason": "needs a decision"}),
    "tool.used": ("ok", {"tool": "Bash"}),
    "release.tagged": ("ok", {"tag": "v0.4.0"}),
    "release.pushed": ("ok", {"tag": "v0.4.0", "remote": "origin"}),
}


def example(event_type: str) -> dict[str, Any]:
    status, data = EXAMPLES[event_type]
    event: dict[str, Any] = {
        "v": 1,
        "ts": "2026-12-07T09:00:00.000Z",
        "run_id": "run-20261207-090000",
        "type": event_type,
        "scope": dict(SCOPES[schema.family(event_type)]),
        "emitter": "skill:ship-phase",
        "data": dict(data),
    }
    if status is not None:
        event["status"] = status
    return event


def test_the_examples_cover_the_catalogue():
    assert sorted(EXAMPLES) == sorted(schema.CATALOGUE)


@pytest.mark.parametrize("event_type", sorted(schema.CATALOGUE))
def test_every_event_type_has_a_valid_example(event_type):
    assert schema.validate(example(event_type)) == []


@pytest.mark.parametrize("event_type", sorted(schema.CATALOGUE))
def test_each_required_data_and_scope_key_is_enforced(event_type):
    for key in schema.CATALOGUE[event_type][1]:
        event = example(event_type)
        del event["data"][key]
        assert f"{event_type} needs data.{key}" in schema.validate(event)
    for key in schema.required_scope(event_type):
        event = example(event_type)
        del event["scope"][key]
        assert f"{event_type} needs scope.{key}" in schema.validate(event)


@pytest.mark.parametrize(
    "field, value",
    [
        ("v", 2),
        ("ts", "2026-12-07T09:00:00Z"),
        ("ts", "2026-12-07"),
        ("run_id", "run-1"),
        ("type", "issue.done"),
        ("emitter", "agent"),
        ("emitter", "skill:Ship Phase"),
        ("status", "done"),
        ("status", "fail"),  # a status `phase.end` does not carry
        ("scope", ["v0"]),
        ("data", "tag v0.4.0"),
        ("seq", 7),  # the reader numbers the lines; a writer never does
    ],
)
def test_a_malformed_envelope_is_refused(field, value):
    event = example("phase.end")
    event[field] = value
    assert schema.validate(event), f"{field}={value!r} passed"


@pytest.mark.parametrize("key", ["v", "ts", "run_id", "type", "scope", "emitter"])
def test_a_missing_envelope_field_is_refused(key):
    event = example("phase.end")
    del event[key]
    assert f"no {key!r}" in schema.validate(event)


@pytest.mark.parametrize(
    "scope",
    [
        {"version": "v0", "phase": "0.4"},
        {"version": "0", "phase": "v0.4"},
        {"version": "v0", "phase": "v0.4", "step": "deploy"},
        {"version": "v0", "phase": "v0.4", "milestone": "m1"},
    ],
)
def test_a_malformed_scope_is_refused(scope):
    event = example("phase.end")
    event["scope"] = scope
    assert schema.validate(event)


@pytest.mark.parametrize("event", [None, [], "phase.end", 7])
def test_an_input_that_is_not_an_object_is_reported_not_raised(event):
    assert schema.validate(event)


def test_a_closed_value_outside_its_set_is_refused():
    event = example("issue.start")
    event["data"]["size"] = "XL"
    assert schema.validate(event)
    event = example("issue.sent_back")
    event["data"]["reason"] = "flaky"
    assert schema.validate(event)


def test_a_status_is_absent_on_a_start():
    event = example("phase.start")
    event["status"] = "running"
    assert "phase.start has no status" in schema.validate(event)


WRONG_KINDS = [
    ("phase.decomposed", "issues", 5),
    ("run.estimate", "phases", 3),
    ("run.resumed", "gap_s", 1e300),
    ("run.resumed", "gap_s", -1),
    ("run.resumed", "gap_s", float("nan")),
    ("run.resumed", "gap_s", True),
    ("run.resumed", "gap_s", "60"),
    ("issue.end", "attempts", "2"),
    ("wave.end", "merged", "PRAX-1"),
    ("issue.validate.end", "pytest", 5),
]


@pytest.mark.parametrize("event_type, key, value", WRONG_KINDS)
def test_a_data_key_of_the_wrong_kind_is_refused(event_type, key, value):
    event = example(event_type)
    event["data"][key] = value
    problems = schema.validate(event)
    assert len(problems) == 1 and f"{event_type} data.{key} is " in problems[0], problems
