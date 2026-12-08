"""The tokens a run's sessions spent (tracking/tracker/tokens.py, usage.py and the reducer's `tokens`
panel): read from fake Claude Code transcripts in a temporary configuration folder, priced at the API's list
price, and attributed to the run's steps, issues and review fixes. No test reads the real `~/.claude`: HOME
is a temporary folder and `CLAUDE_CONFIG_DIR` is cleared (tests/conftest.py)."""

from __future__ import annotations

import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from tests.tracking.conftest import transcript_line, write_transcript
from tracking.tracker import tokens
from tracking.tracker.history import Runs
from tracking.tracker.reduce import Reducer, parse_ts
from tracking.tracker.usage import Usage, parse, price

LEAD, OTHER = "lead-session-1", "other-session-2"
PHASE = {"version": "v0", "phase": "v0.9"}
EXECUTE = {**PHASE, "step": "execute-issues"}
REVIEW = {**PHASE, "step": "review-and-fix-issues"}


def stamp(moment: datetime) -> str:
    return moment.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


line, transcript = transcript_line, write_transcript


# ── reading ─────────────────────────────────────────────────────────────────────────────────────────────


def test_a_message_written_in_several_blocks_is_counted_once(tmp_path):
    ts = "2026-12-08T10:00:00.000Z"
    transcript(tmp_path, LEAD, [line(ts, "msg_1", text="thinking"), line(ts, "msg_1", text="the reply"),
                                line(ts, "msg_2"), b'{"type":"user","message":{"content":"a question"}}\n'])
    found = tokens.Transcripts(tmp_path).usage([LEAD])
    assert len(found) == 2
    assert {message.output for message in found} == {100}


def test_a_message_is_priced_at_the_api_list_price():
    # The tokens and the cost Claude Code recorded for one session of Claude Opus 5.5 and one of Claude Haiku
    # 5.5 (its `cost-state` line): the same prices give the same cost.
    opus = {"input_tokens": 82151, "output_tokens": 2487611, "cache_read_input_tokens": 302719340,
            "cache_creation": {"ephemeral_5m_input_tokens": 1325643, "ephemeral_1h_input_tokens": 4648534}}
    assert price("claude-opus-5-5", opus) == pytest.approx(154.441179, abs=1e-6)
    haiku = {"input_tokens": 191104, "output_tokens": 32906, "cache_read_input_tokens": 446727,
             "cache_creation": {"ephemeral_5m_input_tokens": 123819, "ephemeral_1h_input_tokens": 0}}
    assert price("claude-haiku-5-5", haiku) == pytest.approx(0.055508045, abs=1e-9)
    fast = price("claude-opus-5-5", opus | {"speed": "fast"})
    assert fast == pytest.approx(2 * 154.441179, abs=1e-6)
    plain = {"input_tokens": 1_000_000, "cache_creation_input_tokens": 1_000_000}
    assert price("claude-sonnet-5-5", plain) == pytest.approx(2.0 + 2.5), "a write not split is 5m"
    assert price("a-model-without-a-price", opus) is None


def test_the_transcripts_of_a_session_and_its_subagents_are_read(tmp_path):
    ts = "2026-12-08T10:00:00.000Z"
    transcript(tmp_path, LEAD, [line(ts, "msg_main")])
    transcript(tmp_path, LEAD, [line(ts, "msg_fork")], agent="f1")
    transcript(tmp_path, LEAD, [line(ts, "msg_elsewhere")], agent="e2", project="-another-folder")
    transcript(tmp_path, OTHER, [line(ts, "msg_other")])
    found = {(message.session, message.agent) for message in tokens.Transcripts(tmp_path).usage([LEAD])}
    assert found == {(LEAD, None), (LEAD, "f1"), (LEAD, "e2")}, "the session asked for and its subagents"


@pytest.mark.parametrize("session", ["../escape", "a/b", ".hidden", "", "x" * 200])
def test_a_session_that_is_not_a_plain_name_is_never_made_into_a_path(tmp_path, session):
    ts = "2026-12-08T10:00:00.000Z"
    (tmp_path / "projects" / "-tmp-project").mkdir(parents=True)
    (tmp_path / "projects" / "escape.jsonl").write_bytes(line(ts, "msg_escape"))
    (tmp_path / "projects" / "-tmp-project" / "a").mkdir()
    (tmp_path / "projects" / "-tmp-project" / "a" / "b.jsonl").write_bytes(line(ts, "msg_nested"))
    (tmp_path / "projects" / "-tmp-project" / ".hidden.jsonl").write_bytes(line(ts, "msg_hidden"))
    assert tokens.Transcripts(tmp_path).usage([session]) == []


def test_a_link_in_the_transcripts_folder_is_not_followed(tmp_path):
    ts = "2026-12-08T10:00:00.000Z"
    outside = tmp_path / "outside.jsonl"
    outside.write_bytes(line(ts, "msg_outside"))
    folder = tmp_path / "projects" / "-tmp-project"
    (folder / LEAD / "subagents").mkdir(parents=True)
    (folder / f"{LEAD}.jsonl").symlink_to(outside)
    (folder / LEAD / "subagents" / "agent-f1.jsonl").symlink_to(outside)
    assert tokens.Transcripts(tmp_path).usage([LEAD]) == []


def test_a_linked_session_folder_and_a_pipe_are_not_read(tmp_path):
    ts = "2026-12-08T10:00:00.000Z"
    elsewhere = tmp_path / "elsewhere"
    (elsewhere / "subagents").mkdir(parents=True)
    (elsewhere / "subagents" / "agent-f1.jsonl").write_bytes(line(ts, "msg_elsewhere"))
    folder = tmp_path / "projects" / "-tmp-project"
    folder.mkdir(parents=True)
    (folder / LEAD).symlink_to(elsewhere, target_is_directory=True)
    os.mkfifo(folder / f"{OTHER}.jsonl")
    reader = tokens.Transcripts(tmp_path)
    assert reader.usage([LEAD]) == [] and reader.usage([OTHER]) == []
    pipe = tokens.Transcript(folder / f"{OTHER}.jsonl", OTHER, None)
    assert pipe.read() == [], "a pipe in a transcript's place is opened without waiting and not read"


def test_a_line_longer_than_the_limit_is_dropped_up_to_its_end(tmp_path, monkeypatch):
    monkeypatch.setattr(tokens, "LINE_MAX", 2000)
    monkeypatch.setattr(tokens, "CHUNK", 500)
    ts = "2026-12-08T10:00:00.000Z"
    long = line(ts, "msg_long", text="x" * 5000)
    transcript(tmp_path, LEAD, [line(ts, "msg_1"), long, line(ts, "msg_2")])
    found = tokens.Transcripts(tmp_path).usage([LEAD])
    assert len(found) == 2, "the long line is dropped, the lines around it are read"


def test_a_transcript_is_read_on_from_where_it_stopped(tmp_path):
    ts = "2026-12-08T10:00:00.000Z"
    path = transcript(tmp_path, LEAD, [line(ts, "msg_1")])
    reader = tokens.Transcripts(tmp_path)
    assert len(reader.usage([LEAD])) == 1
    second = line(ts, "msg_2")
    with path.open("ab") as file:
        file.write(second[:40])
    assert len(reader.usage([LEAD])) == 1, "a torn last line waits for its end"
    with path.open("ab") as file:
        file.write(second[40:])
    assert len(reader.usage([LEAD])) == 2
    replaced = path.with_suffix(".new")
    replaced.write_bytes(line(ts, "msg_3"))
    os.replace(replaced, path)
    assert [message.output for message in reader.usage([LEAD])] == [100], "another file: from its start"


def test_only_the_usage_leaves_the_transcript(tmp_path):
    transcript(tmp_path, LEAD, [line("2026-12-08T10:00:00.000Z", "msg_1", text="a secret in the reply")])
    (message,) = tokens.Transcripts(tmp_path).usage([LEAD])
    assert set(message.__dataclass_fields__) == {
        "ts", "session", "agent", "model", "fast", "input", "output", "cache_read", "cache_write_5m",
        "cache_write_1h", "cost_usd"}
    assert "secret" not in repr(message)


def test_claude_config_dir_names_the_folder_and_home_is_the_default(tmp_path, monkeypatch):
    ts = "2026-12-08T10:00:00.000Z"
    transcript(Path.home() / ".claude", LEAD, [line(ts, "msg_home")])
    assert len(tokens.Transcripts().usage([LEAD])) == 1
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "config"))
    transcript(tmp_path / "config", LEAD, [line(ts, "msg_a"), line(ts, "msg_b")])
    assert len(tokens.Transcripts().usage([LEAD])) == 2


# ── attribution ─────────────────────────────────────────────────────────────────────────────────────────


def hook(run_log, session: str) -> None:
    run_log.emit("tool.used", None, "ok", emitter="hook:on-tool-use", tool="Bash", kind="other",
                 session=session)


def worked_run(run_log) -> dict[str, datetime]:
    """A run led by LEAD: an issue done by the fork `f1`, then a review with two findings, one fixed; another
    session's tool call too. The moments of its events, by name."""
    issue = {**EXECUTE, "issue": "PRAX-090"}
    run_log.start()
    hook(run_log, LEAD)
    run_log.emit("version.start", {"version": "v0"})
    run_log.emit("phase.start", PHASE)
    run_log.emit("step.start", EXECUTE)
    run_log.emit("issue.start", issue, size="M", area="tracking", fork="f1")
    run_log.emit("issue.end", issue, "ok", attempts=1)
    run_log.emit("step.end", EXECUTE, "ok")
    hook(run_log, OTHER)
    run_log.emit("step.start", REVIEW)
    for number in (1, 2):
        run_log.emit("finding.raised", REVIEW, emitter="skill:review-and-fix-issues",
                     finding=f"v0.9-{number}", severity="HIGH", title="x")
    run_log.emit("finding.fixed", REVIEW, "ok", emitter="skill:review-and-fix-issues", finding="v0.9-1",
                 sha="abc1234")
    run_log.emit("step.end", REVIEW, "ok")
    moments: dict[str, datetime] = {}
    for event in run_log.events():
        name = event["type"] + ":" + (event.get("data") or {}).get("finding", event["scope"].get("step", ""))
        moment = parse_ts(event["ts"])
        assert moment is not None
        moments.setdefault(name, moment)
    return moments


def tokens_of(run_log, usage: list[Usage]) -> dict[str, Any]:
    reducer = Reducer()
    reducer.feed(run_log.path.read_bytes())
    return reducer.state(run_log.clock.moment, usage)


def message(moment: datetime, key: str, session: str = LEAD, agent: str | None = None) -> Usage:
    found = parse(line(stamp(moment), key).rstrip(b"\n"), session, agent)
    assert found is not None
    return found[1]


def test_each_message_goes_to_the_step_issue_or_review_part_it_was_written_in(run_log):
    moments = worked_run(run_log)
    second = timedelta(seconds=10)
    usage = [
        message(moments["run.start:"] - second, "before the run"),
        message(moments["step.start:execute-issues"] + second, "the orchestrator in execute-issues"),
        message(moments["issue.start:execute-issues"] + second, "the fork", agent="f1"),
        message(moments["step.end:execute-issues"] + second, "between the steps"),
        message(moments["step.start:review-and-fix-issues"] + second, "reviewing"),
        message(moments["finding.raised:v0.9-2"] + second, "fixing v0.9-1"),
        message(moments["finding.fixed:v0.9-1"] + second, "the rest of the review"),
        message(moments["step.start:review-and-fix-issues"] + second, "another session", session=OTHER),
    ]
    state = tokens_of(run_log, usage)
    spent = state["panels"]["tokens"]
    assert spent["total"]["messages"] == 7, "a message before the run is not the run's"
    assert spent["sessions"] == 2
    assert [(step["step"], step["messages"]) for step in spent["steps"]] == [
        ("execute-issues", 2), ("review-and-fix-issues", 3)]
    assert [(entry["issue"], entry["fork"], entry["messages"]) for entry in spent["issues"]] == [
        ("PRAX-090", "f1", 1)]
    (review,) = spent["reviews"]
    assert (review["phase"], review["step"]) == ("v0.9", "review-and-fix-issues")
    assert review["total"]["messages"] == 3
    assert review["reviewing"]["messages"] == 1 and review["other"]["messages"] == 1
    assert [(fix["finding"], fix["severity"], fix["messages"]) for fix in review["fixes"]] == [
        ("v0.9-1", "HIGH", 1)]
    assert spent["outside"]["messages"] == 1 and spent["other_sessions"]["messages"] == 1
    one = 10 + 100 + 1000
    assert spent["total"]["total"] == 7 * one and state["kpi"]["tokens"] == 7 * one
    assert state["kpi"]["tokens_cost_usd"] == spent["total"]["cost_usd"] == pytest.approx(
        7 * (10 * 4 + 100 * 20 + 1000 * 0.2) / 1_000_000)


def test_the_calculator_multiplies_each_kind_by_its_price(run_log):
    moments = worked_run(run_log)
    at = stamp(moments["step.start:execute-issues"] + timedelta(seconds=5))
    lines = [line(at, "msg_a", input_tokens=1_000, output=2_000, cache_read=300_000, write_5m=4_000,
                  write_1h=5_000),
             line(at, "msg_b", model="claude-haiku-5-5", input_tokens=7_000, output=0, cache_read=0),
             line(at, "msg_c", model="a-model-without-a-price", output=50, cache_read=0)]
    usage = [found[1] for found in (parse(text.rstrip(b"\n"), LEAD, None) for text in lines) if found]
    spent = tokens_of(run_log, usage)["panels"]["tokens"]
    rows = {(row["model"], row["kind"]): row for row in spent["calculator"]}
    assert rows[("claude-opus-5-5", "cache_write_1h")] == {
        "model": "claude-opus-5-5", "fast": False, "kind": "cache_write_1h", "tokens": 5_000,
        "price_per_mtok": 8.0, "cost_usd": 0.04}
    assert rows[("claude-haiku-5-5", "input")]["price_per_mtok"] == 0.1
    assert rows[("a-model-without-a-price", "output")]["cost_usd"] is None
    priced = sum(row["cost_usd"] for row in spent["calculator"] if row["cost_usd"] is not None)
    assert priced == pytest.approx(spent["total"]["cost_usd"])
    assert {model["model"] for model in spent["models"]} == {
        "claude-opus-5-5", "claude-haiku-5-5", "a-model-without-a-price"}


def test_a_session_the_hooks_name_with_a_path_is_never_read(run_log):
    run_log.start()
    hook(run_log, "../../escape")
    reducer = Reducer()
    reducer.feed(run_log.path.read_bytes())
    assert reducer.sessions == {} and reducer.lead_sessions == set()


def test_without_a_lead_every_session_the_hooks_saw_is_attributed(run_log):
    run_log.start()
    run_log.emit("version.start", {"version": "v0"})
    hook(run_log, OTHER)  # the run's start wrote no call of its own: the first call after it leads
    reducer = Reducer()
    reducer.feed(run_log.path.read_bytes())
    assert reducer.lead_sessions == {OTHER}, "the first call after the start leads, whichever session made it"


def test_the_dashboard_reads_the_tokens_of_the_run_s_sessions_from_the_home_folder(run_log):
    moments = worked_run(run_log)
    at = moments["step.start:review-and-fix-issues"] + timedelta(seconds=10)
    transcript(Path.home() / ".claude", LEAD, [line(stamp(at), "msg_1"), line(stamp(at), "msg_2")])
    transcript(Path.home() / ".claude", LEAD, [line(stamp(at), "msg_3")], agent="f1")
    transcript(Path.home() / ".claude", "a-session-the-run-never-saw", [line(stamp(at), "msg_4")])
    state = Runs().state(run_log.run_id, run_log.clock.moment)
    spent = state["panels"]["tokens"]
    assert spent["total"]["messages"] == 3
    assert spent["reviews"][0]["reviewing"]["messages"] == 2, "the session's own, in the review"
    assert spent["issues"][0]["messages"] == 1, "the fork's, for its issue, whenever it was written"
