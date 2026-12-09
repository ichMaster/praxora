"""The chat socket `WS /ws/chat` as a contract (CONTRACTS.md §The chat socket, v0.6, v0.7; §Conventions).

Each message v0.6 sends has the fields of its CONTRACTS.md row; a malformed frame is `bad_request` and leaves
the socket open; a prompt during a turn is `turn_running`; a message over the size limit is `too_large`; and a
connection another page replaced is closed with the contract's close code. Plan rows 18, 29, 30, 31 and 37 of
specification/implementation/v0.6-testing.md.

From v0.7 (PRAX-024): each message v0.7 sends has the fields of its row; a `permission_response` that is not
for a pending request, is sent twice or is malformed is `bad_request` and approves nothing; on connect the
pending requests come after the session's messages. Plan rows 17, 18, 23, 24 and 27 of
specification/implementation/v0.7-testing.md. From PRAX-025: a `set_mode` not among the four, or bypass
permissions unconfirmed, is `bad_request` and the mode stays (plan row 25).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from app.server import chat, limits
from tests.contract.test_shapes import contract_codes

ROOT = Path(__file__).resolve().parents[2]
CONTRACTS = ROOT / "specification" / "CONTRACTS.md"

#: The fields of each message the server sends in v0.6, `type` included.
V06_FIELDS = {
    "session": {"type", "session_id", "mode", "turn_running", "trusted", "project_settings",
                "settings_digest"},
    "user_prompt": {"type", "text", "ts"},
    "text_delta": {"type", "message_id", "text", "parent_tool_use_id"},
    "turn_end": {"type", "session_id"},
    "error": {"type", "code", "message"},
}

#: The fields of each message the server sends from v0.7, `type` included.
V07_FIELDS = {
    "tool_use": {"type", "id", "name", "input", "summary", "diff", "parent_tool_use_id"},
    "tool_result": {"type", "tool_use_id", "is_error", "content", "parent_tool_use_id"},
    "permission_request": {"type", "request_id", "tool_use_id", "tool", "input", "diff", "suggestions",
                           "parent_tool_use_id"},
    "permission_resolved": {"type", "request_id", "tool_use_id", "decision", "label", "note", "by"},
}

#: The fields of one suggested rule of a `permission_request`.
SUGGESTION_FIELDS = {"rule", "label", "destination"}


def chat_section() -> str:
    text = CONTRACTS.read_text(encoding="utf-8")
    return text.split("## The chat socket `WS /ws/chat`", 1)[1].split("\n## ", 1)[0]


def server_rows() -> dict[str, str]:
    """The `From the server` table: each type with its Fields cell."""
    table = chat_section().split("### From the server", 1)[1].split("\n\n", 2)[1]
    rows = {}
    for line in table.splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) >= 3 and cells[0].startswith("`"):
            rows[cells[0].strip("`")] = cells[1]
    return rows


@pytest.fixture
def stoa(server, projects_dir) -> None:
    projects_dir(repos=("stoa",))
    assert server.open("stoa").status_code == 200


def test_the_chat_messages_match_their_contract(server, stoa, fake_sdk):
    rows = server_rows()
    for kind, fields in V06_FIELDS.items():
        assert kind in rows, kind
        for name in fields - {"type"}:
            assert f"`{name}`" in rows[kind], (kind, name)
    fake_sdk.script("stream_cut")  # the first turn ends with an error; the next client plays `reply`
    seen: list[dict] = []
    with server.chat() as socket:
        seen.append(socket.receive())
        socket.prompt("Hi")
        seen += socket.receive_until("error")
        socket.prompt("Again")
        seen += socket.receive_until("turn_end")
        seen.append(socket.receive())
    assert {message["type"] for message in seen} == set(V06_FIELDS)
    for message in seen:
        assert set(message) == V06_FIELDS[message["type"]], message
    first = seen[0]
    assert first == {
            "type": "session",
            "session_id": None,
            "mode": "default",
            "turn_running": False,
            "trusted": True,
            "project_settings": None,
            "settings_digest": None,
        }
    assert all(m["parent_tool_use_id"] is None for m in seen if m["type"] == "text_delta")
    assert all(isinstance(m["session_id"], str) and m["session_id"] for m in seen if m["type"] == "turn_end")
    codes = set(contract_codes())
    assert all(m["code"] in codes and m["message"].strip() for m in seen if m["type"] == "error")


def test_a_malformed_frame_is_bad_request_and_the_socket_stays_open(server, stoa, fake_sdk):
    frames = [
        "not json",
        "[1, 2]",
        '"a string"',
        json.dumps({"no": "type"}),
        json.dumps({"type": "unknown"}),
        json.dumps({"type": "interrupt"}),
        json.dumps({"type": "prompt"}),
        json.dumps({"type": "prompt", "text": 5}),
        json.dumps({"type": "prompt", "text": "   "}),
    ]
    with server.chat() as socket:
        socket.receive()
        for frame in frames:
            socket.send_text(frame)
            refused = socket.receive()
            assert refused["type"] == "error" and refused["code"] == "bad_request", frame
            assert refused["message"].strip()
        socket.session.send_bytes(b'{"type": "prompt", "text": "binary"}')
        assert socket.receive()["code"] == "bad_request"
        socket.prompt("A good one")
        assert socket.receive()["type"] == "user_prompt"
        socket.receive_until("turn_end")
    assert fake_sdk.queries == ["A good one"]
    with server.chat() as socket:  # a frame's refusal is not kept for the next page
        socket.receive()
        replay = [socket.receive() for _ in range(5)]
    kinds = [m["type"] for m in replay]
    assert kinds == ["user_prompt", "text_delta", "text_delta", "text_delta", "turn_end"]


def test_a_prompt_while_a_turn_runs_is_turn_running(server, stoa, fake_sdk):
    fake_sdk.hold("after_first_delta")
    with server.chat() as socket:
        socket.receive()
        socket.prompt("First")
        fake_sdk.wait("after_first_delta")
        socket.receive_until("text_delta")
        socket.prompt("Second")
        refused = socket.receive()
        assert refused["type"] == "error" and refused["code"] == "turn_running"
        fake_sdk.release("after_first_delta")
        socket.receive_until("turn_end")
    assert fake_sdk.queries == ["First"]


def test_a_chat_message_over_the_limit_is_refused(server, stoa, fake_sdk):
    shell = json.dumps({"type": "prompt", "text": ""})
    over = json.dumps({"type": "prompt", "text": "x" * (limits.LIMIT + 1 - len(shell))})
    at = json.dumps({"type": "prompt", "text": "y" * (limits.LIMIT - len(shell))})
    assert len(over.encode()) == limits.LIMIT + 1 and len(at.encode()) == limits.LIMIT
    with server.chat() as socket:
        socket.receive()
        socket.send_text(over)
        refused = socket.receive()
        assert refused["type"] == "error" and refused["code"] == "too_large"
        socket.send_text("{" * (limits.LIMIT + 1))  # not even JSON: refused for its size, not parsed
        assert socket.receive()["code"] == "too_large"
        assert fake_sdk.queries == []
        socket.send_text(at)
        assert socket.receive()["type"] == "user_prompt"
        socket.receive_until("turn_end")
    assert len(fake_sdk.queries) == 1 and len(fake_sdk.queries[0]) == len(at) - len(shell)


def test_the_replaced_connection_is_closed_with_its_close_code(server, stoa, fake_sdk):
    replaced = re.search(r"closes with the close code `(\d{4})` \(reason\s+`(\w+)`\)", chat_section())
    assert replaced is not None
    assert int(replaced.group(1)) == chat.REPLACED == 4000
    with server.chat() as first:
        first.receive()
        with server.chat() as second:
            assert second.receive()["type"] == "session"
            assert first.closed() == (4000, replaced.group(2))
            second.prompt("Only to the newest page")
            assert second.receive()["type"] == "user_prompt"
            second.receive_until("turn_end")


# ── v0.7: tool calls and permissions ─────────────────────────────────────────────────────────────────


def page_rows() -> dict[str, str]:
    """The `From the page` table: each type with its Fields cell."""
    table = chat_section().split("### From the page", 1)[1].split("\n\n", 2)[1]
    rows = {}
    for line in table.splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) >= 3 and cells[0].startswith("`"):
            rows[cells[0].strip("`")] = cells[1]
    return rows


def respond(socket, request: dict, decision: str, **fields) -> None:
    socket.send({"type": "permission_response", "request_id": request["request_id"], "decision": decision,
                 **fields})


def test_the_v07_messages_match_their_contract(server, stoa, fake_sdk):
    rows = server_rows()
    for kind, fields in V07_FIELDS.items():
        assert kind in rows, kind
        for name in fields - {"type"}:
            assert f"`{name}`" in rows[kind], (kind, name)
    assert "`mode`" in rows["session"]
    for name in ("request_id", "decision", "allow_rule", "rule", "note"):
        assert f"`{name}`" in page_rows()["permission_response"], name
    section = " ".join(chat_section().split())
    assert f"of at most {chat.SUMMARY_MAX} characters" in section
    assert "is never read, and its old side is empty, labelled `(outside the project, not read)`" in section
    fake_sdk.script("bash_rules")  # a tool call, a request with rules, its answer, the result
    seen: list[dict] = []
    with server.chat() as socket:
        seen.append(socket.receive())
        socket.prompt("Run the tests")
        seen += socket.receive_until("permission_request")
        respond(socket, seen[-1], "allow_rule", rule=seen[-1]["suggestions"][0]["rule"])
        seen += socket.receive_until("turn_end")
    fields = {**V06_FIELDS, **V07_FIELDS}
    assert set(V07_FIELDS) <= {message["type"] for message in seen}
    for message in seen:
        assert set(message) == fields[message["type"]], message
    (request,) = [m for m in seen if m["type"] == "permission_request"]
    assert request["suggestions"] and all(set(item) == SUGGESTION_FIELDS for item in request["suggestions"])
    assert {item["destination"] for item in request["suggestions"]} <= {"session", "localSettings"}
    assert all(isinstance(item["rule"], dict) and item["label"] for item in request["suggestions"])
    (result,) = [m for m in seen if m["type"] == "tool_result"]
    assert isinstance(result["is_error"], bool) and isinstance(result["content"], str)
    (resolved,) = [m for m in seen if m["type"] == "permission_resolved"]
    assert resolved["decision"] in ("allow", "allow_rule", "deny", "cancelled")
    assert resolved["by"] in ("owner", "interrupt", "closed")
    assert seen[0]["mode"] == "default"


def test_a_permission_response_for_an_unknown_id_is_bad_request(server, stoa, fake_sdk):
    fake_sdk.script("edit_permission")
    with server.chat() as socket:
        socket.receive()
        socket.send({"type": "permission_response", "request_id": "perm_nothing_waits", "decision": "allow"})
        refused = socket.receive()
        assert refused["type"] == "error" and refused["code"] == "bad_request"
        socket.prompt("Fix the title")
        request = socket.receive_until("permission_request")[-1]
        socket.send({"type": "permission_response", "request_id": "perm_made_up", "decision": "allow"})
        refused = socket.receive()
        assert refused["type"] == "error" and refused["code"] == "bad_request"
        (asked,) = fake_sdk.permissions()
        assert asked["result"] is None  # nothing is approved; the request still waits
        respond(socket, request, "deny")
        respond(socket, socket.receive_until("permission_request")[-1], "deny")
        socket.receive_until("turn_end")
    with server.chat() as socket:  # a refusal answers one frame and is not kept
        socket.receive()
        replay = socket.receive_until("turn_end")
    assert not [m for m in replay if m["type"] == "error"]


def test_a_permission_response_sent_twice_is_bad_request_the_second_time(server, stoa, fake_sdk):
    fake_sdk.script("edit_permission")
    with server.chat() as socket:
        socket.receive()
        socket.prompt("Fix the title")
        request = socket.receive_until("permission_request")[-1]
        respond(socket, request, "allow")
        waited = socket.receive_until("permission_request")
        respond(socket, request, "deny", note="Too late.")
        refused = socket.receive()
        assert refused["type"] == "error" and refused["code"] == "bad_request"
        first, second = fake_sdk.permissions()
        assert first["result"] == chat.PermissionResultAllow()  # the first answer stands
        assert second["result"] is None
        respond(socket, waited[-1], "allow")
        socket.receive_until("turn_end")
    resolved = [m for m in waited if m["type"] == "permission_resolved"]
    assert [(m["request_id"], m["decision"]) for m in resolved] == [(request["request_id"], "allow")]


def test_a_malformed_permission_response_is_bad_request_and_approves_nothing(server, stoa, fake_sdk):
    fake_sdk.script("bash_rules")
    with server.chat() as socket:
        socket.receive()
        socket.prompt("Run the tests")
        request = socket.receive_until("permission_request")[-1]
        rule = request["suggestions"][0]["rule"]
        shared = {**rule, "destination": "projectSettings"}  # suggested by the SDK, but not offered
        other = {**rule, "rules": [{"toolName": "Bash", "ruleContent": "rm -rf:*"}]}
        base = {"type": "permission_response", "request_id": request["request_id"]}
        frames = [
            {**base, "decision": "always"},
            {**base, "decision": None},
            {**base},
            {**base, "decision": "allow_rule"},
            {**base, "decision": "allow_rule", "rule": "Bash(npm test:*)"},
            {**base, "decision": "allow_rule", "rule": other},
            {**base, "decision": "allow_rule", "rule": shared},
            {**base, "decision": "deny", "note": 5},
            {"type": "permission_response", "decision": "allow"},
            {"type": "permission_response", "request_id": 7, "decision": "allow"},
        ]
        for frame in frames:
            socket.send(frame)
            refused = socket.receive()
            assert refused["type"] == "error" and refused["code"] == "bad_request", frame
            assert refused["message"].strip()
        (asked,) = fake_sdk.permissions()
        assert asked["result"] is None  # nothing is approved
        assert list(server.app.state.launch.chats.chat.pending) == [request["request_id"]]  # it still waits
        respond(socket, request, "allow_rule", rule=rule)
        socket.receive_until("turn_end")
    (update,) = asked["result"].updated_permissions
    assert update is asked["context"].suggestions[0]


def test_on_connect_the_pending_requests_come_after_the_messages(server, stoa, fake_sdk):
    fake_sdk.script("subagents")
    with server.chat() as socket:
        socket.receive()
        socket.prompt("Ask two helpers")
        first = socket.receive_until("permission_request")[-1]
        second = socket.receive_until("permission_request")[-1]
        respond(socket, first, "allow")
        socket.receive_until("permission_resolved")
    with server.chat() as socket:
        state = socket.receive()
        assert state["type"] == "session" and state["turn_running"] is True
        received = socket.receive_until("permission_request")
    kinds = [message["type"] for message in received]
    assert kinds[0] == "user_prompt"
    assert kinds.count("permission_request") == 1 and kinds[-1] == "permission_request"
    assert received[-1] == second  # the pending request, after every message of the session
    assert "permission_resolved" in kinds and "tool_use" in kinds
    assert [m["request_id"] for m in received if m["type"] == "permission_resolved"] == [first["request_id"]]


def test_a_set_mode_not_among_the_four_or_unconfirmed_is_bad_request(server, stoa, fake_sdk):
    """Plan row 25 of v0.7-testing.md (PRAX-025): a `set_mode` whose mode is not one of the extension's four,
    or bypass permissions without `confirmed: true`, is `bad_request`; the mode stays, and nothing reaches the
    SDK. A valid one is answered with `session`, which says it."""
    row = page_rows()["set_mode"]
    for name in ("mode", "confirmed", "default", "acceptEdits", "plan", "bypassPermissions"):
        assert f"`{name}`" in row, name
    section = " ".join(chat_section().split())
    assert "or a `bypassPermissions` without `confirmed: true`" in section
    assert set(chat.MODES) == {"default", "acceptEdits", "plan", "bypassPermissions"}
    frames = [
        {"type": "set_mode"},
        {"type": "set_mode", "mode": None},
        {"type": "set_mode", "mode": 5},
        {"type": "set_mode", "mode": "auto"},  # the SDK's own, but not one of the extension's four
        {"type": "set_mode", "mode": "dontAsk"},
        {"type": "set_mode", "mode": "Plan"},
        {"type": "set_mode", "mode": "bypassPermissions"},
        {"type": "set_mode", "mode": "bypassPermissions", "confirmed": False},
        {"type": "set_mode", "mode": "bypassPermissions", "confirmed": "true"},
        {"type": "set_mode", "mode": "bypassPermissions", "confirmed": 1},
        {"type": "set_mode", "mode": "plan", "confirmed": "yes"},
    ]
    with server.chat() as socket:
        socket.receive()
        socket.prompt("Connect")
        socket.receive_until("turn_end")
        assert socket.receive()["turn_running"] is False
        for frame in frames:
            socket.send(frame)
            refused = socket.receive()
            assert refused["type"] == "error" and refused["code"] == "bad_request", frame
            assert refused["message"].strip()
        socket.send({"type": "set_mode", "mode": "plan", "confirmed": False})
        answer = socket.receive()
        assert answer["type"] == "session" and answer["mode"] == "plan"
        assert set(answer) == V06_FIELDS["session"]
    assert fake_sdk.modes() == ["plan"]  # none of the refused frames reached the SDK
    with server.chat() as socket:  # a refusal is not kept, and the mode set is the session's
        assert socket.receive()["mode"] == "plan"
        replay = socket.receive_until("turn_end")
    assert not [m for m in replay if m["type"] == "error"]
