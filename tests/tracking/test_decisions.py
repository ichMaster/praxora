"""The decision log, `tracking/decisions/log.py` (CONTRACTS.md §`.praxora/decisions.jsonl`)."""

from __future__ import annotations

import json

import pytest

from tracking.decisions import LINE_LIMIT, DecisionError, DecisionLog, check, parse

ASKED = {"question": "Check Host and Origin?", "options": ["yes", "no"]}


def lines(log: DecisionLog) -> list[dict]:
    return [json.loads(line) for line in log.log_path.read_text(encoding="utf-8").splitlines()]


def valid_record(**changes: object) -> dict:
    record = {
        "id": "D-001", "event": "decided", "ts": "2026-12-04T00:00:00.000Z",
        "question": "Keep the server in Python?", "options": ["Python", "TypeScript"],
        "recommended": {"option": "Python", "why": "The SDK is Python."},
        "chosen": "Python", "decided_by": "owner", "rationale": "One language.", "links": [], "due": None,
        "group": None, "status": "decided", "supersedes": None, "superseded_by": None, "session_id": None,
    }
    record.update(changes)
    return record


# ── rows 9–17, 19: the file and the changes ─────────────────────────────────────────────────────────────


def test_each_change_appends_one_line_and_keeps_the_earlier_ones(decision_log):
    first = decision_log.open(**ASKED)
    before = decision_log.log_path.read_bytes()
    decision_log.answer(first["id"], "yes", "Cheap defence in depth.")
    after = decision_log.log_path.read_bytes()
    assert after.startswith(before)
    assert len(after.splitlines()) == len(before.splitlines()) + 1
    decision_log.record("Server language?", ["Python"], "Python", "The SDK is Python.")
    assert len(lines(decision_log)) == 3
    assert decision_log.log_path.read_bytes().startswith(after)


def test_ids_are_sequential_and_never_renumbered(decision_log):
    one = decision_log.open(**ASKED)
    two = decision_log.record("Server language?", ["Python", "TypeScript"], "Python", "The SDK is Python.")
    decision_log.answer(one["id"], "yes", "Agreed.")
    three, _ = decision_log.supersede(two["id"], "TypeScript", "Changed.")
    with decision_log.log_path.open("a", encoding="utf-8") as file:
        file.write('{"id": "D-004", "broken\n')
    five = decision_log.open(question="Another?", options=["a", "b"])
    assert [one["id"], two["id"], three["id"], five["id"]] == ["D-001", "D-002", "D-003", "D-005"]
    assert [record["id"] for record in decision_log.records()] == ["D-001", "D-002", "D-003", "D-005"]


def test_a_decisions_state_is_its_last_line(decision_log):
    opened = decision_log.open(**ASKED)
    decision_log.answer(opened["id"], "no", "Not needed on localhost.")
    [record] = decision_log.records()
    assert record["status"] == "decided" and record["chosen"] == "no"
    assert record == lines(decision_log)[-1]


def test_the_recommendation_and_the_group_are_kept(decision_log):
    advice = {"option": "yes", "why": "Cheap defence in depth."}
    opened = decision_log.open(**ASKED, recommended=advice, group="G-001", due="v0.5")
    decision_log.answer(opened["id"], "yes", "Agreed.")
    [record] = decision_log.records()
    assert record["recommended"] == advice and record["group"] == "G-001" and record["due"] == "v0.5"


def test_an_answer_decides_an_open_record(decision_log):
    opened = decision_log.open(**ASKED, links=[{"kind": "phase", "ref": "v0.5"}])
    answered = decision_log.answer(
        opened["id"], "yes", "Agreed.", decided_by="agent", links=[{"kind": "commit", "ref": "abc1234"}]
    )
    assert opened["status"] == "open" and opened["chosen"] is None and opened["decided_by"] is None
    assert answered["event"] == "decided" and answered["status"] == "decided"
    assert (answered["chosen"], answered["rationale"], answered["decided_by"]) == ("yes", "Agreed.", "agent")
    assert answered["links"] == [{"kind": "phase", "ref": "v0.5"}, {"kind": "commit", "ref": "abc1234"}]
    assert answered["ts"] > opened["ts"]


def test_supersede_marks_the_old_record_and_links_the_new_one(decision_log):
    old = decision_log.record("Server language?", ["Python", "TypeScript"], "Python", "The SDK is Python.")
    new, ended = decision_log.supersede(old["id"], "TypeScript", "The web client grew.")
    assert new["supersedes"] == old["id"] and new["status"] == "decided" and new["chosen"] == "TypeScript"
    assert new["question"] == old["question"] and new["options"] == old["options"]
    assert ended["id"] == old["id"] and ended["status"] == "superseded"
    assert ended["superseded_by"] == new["id"]
    states = {record["id"]: record for record in decision_log.records()}
    assert states[old["id"]]["status"] == "superseded" and states[old["id"]]["chosen"] == "Python"


@pytest.mark.parametrize("state", ["decided", "superseded", "missing"])
def test_an_answer_to_a_record_that_is_not_open_is_refused(decision_log, state):
    if state == "missing":
        target = "D-042"
    else:
        target = decision_log.record("Server language?", ["Python", "TypeScript"], "Python", "Why.")["id"]
        if state == "superseded":
            decision_log.supersede(target, "TypeScript", "Changed.")
    before = decision_log.log_path.read_bytes() if decision_log.log_path.exists() else b""
    with pytest.raises(DecisionError):
        decision_log.answer(target, "yes", "Too late.")
    after = decision_log.log_path.read_bytes() if decision_log.log_path.exists() else b""
    assert after == before


def test_a_line_that_does_not_parse_is_reported_and_skipped(decision_log):
    decision_log.open(**ASKED)
    with decision_log.log_path.open("a", encoding="utf-8") as file:
        file.write("not json\n")
        file.write(json.dumps(valid_record(id="D-002", status="open")) + "\n")  # breaks the contract
    decision_log.open(question="Another?", options=["a", "b"])
    state = decision_log.state()
    assert [skipped.line for skipped in state.skipped] == [2, 3]
    assert all(skipped.reason for skipped in state.skipped)
    assert [record["id"] for record in state.records] == ["D-001", "D-003"]
    assert decision_log.log_path.read_text(encoding="utf-8").splitlines()[1] == "not json"


def test_a_line_over_the_limit_is_skipped_unparsed(decision_log):
    long = valid_record(id="D-001", rationale="x" * LINE_LIMIT)
    decision_log.log_path.write_text(json.dumps(long) + "\n", encoding="utf-8")
    state = decision_log.state()
    assert state.records == [] and "longer than" in state.skipped[0].reason
    assert state.next_id() == "D-002"
    with pytest.raises(DecisionError):
        decision_log.record("Q?", ["a"], "a", "y" * LINE_LIMIT)


def test_the_open_decisions_due_at_a_phase_or_before_it_are_listed(decision_log):
    at_five = decision_log.open(question="Host and Origin?", options=["yes", "no"], due="v0.5")
    at_nine = decision_log.open(question="Nine?", options=["a", "b"], due="v0.9")
    at_ten = decision_log.open(question="Ten?", options=["a", "b"], due="v0.10")
    decision_log.open(question="Never due?", options=["a", "b"])
    decided = decision_log.open(question="Decided?", options=["a", "b"], due="v0.3")
    decision_log.answer(decided["id"], "a", "Done.")
    assert [record["id"] for record in decision_log.due("v0.4")] == []
    assert [record["id"] for record in decision_log.due("v0.5")] == [at_five["id"]]
    assert [record["id"] for record in decision_log.due("v0.9")] == [at_five["id"], at_nine["id"]]
    every = [at_five["id"], at_nine["id"], at_ten["id"]]
    assert [record["id"] for record in decision_log.due("v0.10")] == every
    assert len(decision_log.due("v1.1")) == 3
    with pytest.raises(DecisionError):
        decision_log.due("0.5")


def test_the_log_read_twice_gives_the_same_records(decision_log):
    opened = decision_log.open(**ASKED, due="v0.5")
    decision_log.answer(opened["id"], "yes", "Agreed.")
    decision_log.record("Server language?", ["Python", "TypeScript"], "Python", "Why.")
    data = decision_log.log_path.read_bytes()
    first, second = parse(data), parse(data)
    assert first.records == second.records and first.history == second.history
    assert decision_log.records() == decision_log.records()


# ── rows 23, 27: the contract and the generated document ───────────────────────────────────────────────


@pytest.mark.parametrize(
    "changes",
    [
        {"event": "asked"},
        {"status": "closed"},
        {"status": "open"},  # does not follow `decided`
        {"event": "requested", "status": "open"},  # decided_by, chosen and rationale set on an open record
        {"recommended": {"option": "Go", "why": "Fast."}},  # not among the options
        {"recommended": {"option": "Python"}},
        {"due": "0.5"},
        {"due": "v0.5.1"},
        {"group": "G-1"},
        {"links": [{"kind": "url", "ref": "https://example.com"}]},
        {"links": [{"kind": "phase", "ref": "phase five"}]},
        {"links": [{"kind": "commit", "ref": "not-a-sha"}]},
        {"id": "D-1"},
        {"ts": "2026-12-04"},
        {"options": []},
        {"options": ["a", "a"]},
        {"question": " "},
        {"decided_by": "someone"},
        {"rationale": None},
        {"supersedes": "D7"},
        {"event": "superseded", "status": "superseded"},  # names no record that supersedes it
        {"extra": 1},
    ],
)
def test_a_record_that_breaks_the_contract_is_refused(changes):
    with pytest.raises(DecisionError):
        check(valid_record(**changes))


def test_the_record_the_cases_change_is_valid():
    check(valid_record())


def test_a_change_that_breaks_the_contract_writes_nothing(decision_log):
    with pytest.raises(DecisionError):
        advice = {"option": "c", "why": "Not an option."}
        decision_log.open(question="Q?", options=["a", "b"], recommended=advice)
    with pytest.raises(DecisionError):
        decision_log.open(question="Q?", options=["a", "b"], due="soon")
    assert not decision_log.log_path.exists()
    assert not decision_log.document_path.exists()


def test_each_change_generates_decisions_md_again(decision_log):
    opened = decision_log.open(**ASKED)
    text = decision_log.document_path.read_text(encoding="utf-8")
    assert opened["id"] in text.split("## Decided")[0]
    decision_log.answer(opened["id"], "yes", "Agreed.")
    text = decision_log.document_path.read_text(encoding="utf-8")
    assert opened["id"] in text.split("## Decided")[1] and opened["id"] not in text.split("## Decided")[0]
    decision_log.record("Server language?", ["Python"], "Python", "Why.", day="2026-12-04")
    assert "D-002 | 2026-12-04" in decision_log.document_path.read_text(encoding="utf-8")


@pytest.mark.parametrize(
    "ref", ["/etc/passwd", "../outside.md", "specification/../../x.md", "C:/x.md", "docs\\x.md"]
)
def test_a_document_link_outside_the_project_is_refused(decision_log, ref):
    with pytest.raises(DecisionError, match="inside the project"):
        decision_log.open(question="Q?", options=["a"], links=[{"kind": "document", "ref": ref}])
    assert not decision_log.log_path.exists()
    inside = decision_log.open(question="Q?", options=["a"], links=[{"kind": "document", "ref": "docs/x.md"}])
    assert inside["links"] == [{"kind": "document", "ref": "docs/x.md"}]
