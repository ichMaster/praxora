"""The chat session behind `WS /ws/chat` (ARCHITECTURE.md §Chat; CONTRACTS.md §The chat socket, v0.6, v0.7).

Against the fake Agent SDK client (`tests/fakes/sdk.py`): what a page gets on connect and during a turn, the
replay to a page that connects again, a second page replacing the first, each failure script of TESTING.md
§What is faked ending in one defined message and session state, and the server's stop ending the turn. Plan
rows 6–10, 14–17, 21–27 and 38 of specification/implementation/v0.6-testing.md.

From v0.7 (PRAX-024): the tool calls and their results, nested by `parent_tool_use_id`, and the permission
round-trip through the SDK's tool-approval callback; a request without an answer is never allowed. Plan rows
6–12, 14–16, 19, 20, 28, 29 and 51 of specification/implementation/v0.7-testing.md.

From v0.7 (PRAX-025): the session's permission mode, set with `set_mode` on the connected client at once, mid
turn included, and by a kept rule that sets one. Plan rows 13 and 45 of v0.7-testing.md.

From v0.7 (PRAX-029): the first script recorded from a real session (`tests/fakes/scripts/recorded/`) replays
through the fake as the turn the page gets, its permission request answered as the owner answered it. Plan
row 21 of v0.7-testing.md.
"""

from __future__ import annotations

import json
import re
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

import pytest
from claude_agent_sdk import (
    AssistantMessage,
    PermissionResultAllow,
    PermissionResultDeny,
    RateLimitInfo,
    ResultMessage,
    StreamEvent,
    TextBlock,
)
from starlette.testclient import TestClient

from app.server import chat
from app.server.errors import ApiError
from tests.conftest import TEST_INIT_WAIT, TEST_PORT, TEST_TOKEN
from tests.contract.test_chat_socket import SUGGESTION_FIELDS, V06_FIELDS, V07_FIELDS
from tests.fakes.sdk import SCRIPTS, FakeClient

TIME = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z")


@pytest.fixture
def stoa(server, projects_dir) -> Path:
    """Stoa open in the server's window."""
    root = projects_dir(repos=("stoa",)) / "stoa"
    assert server.open("stoa").status_code == 200
    return root


def without_session(messages: list[dict]) -> list[dict]:
    return [message for message in messages if message["type"] != "session"]


def kinds(messages: list[dict]) -> list[str]:
    return [message["type"] for message in without_session(messages)]


def text_of(messages: list[dict]) -> str:
    return "".join(message["text"] for message in messages if message["type"] == "text_delta")


def turn(socket, text: str = "Hi") -> list[dict]:
    """Send `text` and return the messages up to the end of its turn: `turn_end` or `error`."""
    socket.prompt(text)
    received: list[dict] = []
    while not received or received[-1]["type"] not in ("turn_end", "error"):
        received.append(socket.receive())
    return received


def idle(socket) -> dict:
    """The `session` that says the turn has ended."""
    message = socket.receive()
    while message["type"] != "session" or message["turn_running"]:
        message = socket.receive()
    return message


def chat_of(server) -> chat.Chat:
    """The open project's chat session."""
    return server.app.state.launch.chats.chat


def until(condition: Callable[[], bool], timeout: float = 5.0) -> None:
    """Wait until `condition()` holds, `timeout` seconds at most."""
    deadline = time.monotonic() + timeout
    while not condition():
        if time.monotonic() > deadline:
            raise AssertionError("the condition did not hold in time")
        time.sleep(0.005)


def respond(socket, request: dict, decision: str, **fields) -> None:
    """Answer `request` with a `permission_response`."""
    socket.send({"type": "permission_response", "request_id": request["request_id"], "decision": decision,
                 **fields})


def of_type(messages: list[dict], kind: str) -> list[dict]:
    return [message for message in messages if message["type"] == kind]


# ── On connect and during a turn ─────────────────────────────────────────────────────────────────────


def test_session_is_the_first_message_on_connect(server, stoa, fake_sdk):
    with server.chat() as socket:
        first = socket.receive()
        assert first == {
            "type": "session",
            "session_id": None,
            "mode": "default",
            "turn_running": False,
            "trusted": True,
            "project_settings": None,
            "settings_digest": None,
        }
    with server.chat() as socket:
        turn(socket)
    with server.chat() as socket:
        first = socket.receive()
        assert first["type"] == "session"
        assert first["session_id"] == fake_sdk.clients[0].session_id
        assert first["turn_running"] is False


def test_a_prompt_is_echoed_as_user_prompt(server, stoa, fake_sdk):
    text = "First line\n\n  second line, indented\n"
    with server.chat() as socket:
        socket.receive()
        socket.prompt(text)
        echoed = socket.receive()
    assert echoed["type"] == "user_prompt"
    assert echoed["text"] == text
    assert TIME.fullmatch(echoed["ts"])
    assert fake_sdk.queries == [text]


def test_deltas_are_forwarded_in_order(server, stoa, fake_sdk):
    with server.chat() as socket:
        socket.receive()
        messages = turn(socket)
    deltas = [message for message in messages if message["type"] == "text_delta"]
    assert [delta["text"] for delta in deltas] == ["Hello", ", ", "world."]
    assert {delta["message_id"] for delta in deltas} == {"msg_reply-1"}
    assert all(delta["parent_tool_use_id"] is None for delta in deltas)
    assert kinds(messages) == ["user_prompt", "text_delta", "text_delta", "text_delta", "turn_end"]


def test_turn_end_comes_after_the_last_delta(server, stoa, fake_sdk):
    with server.chat() as socket:
        socket.receive()
        messages = turn(socket)
        assert idle(socket)["turn_running"] is False
    assert messages[-1] == {"type": "turn_end", "session_id": fake_sdk.clients[0].session_id}
    last_delta = max(i for i, message in enumerate(messages) if message["type"] == "text_delta")
    assert last_delta < len(messages) - 1


def test_an_sdk_error_becomes_an_error_message(server, stoa, fake_sdk):
    fake_sdk.script("sdk_error")
    with server.chat() as socket:
        socket.receive()
        messages = turn(socket)
        assert idle(socket)["turn_running"] is False
    assert kinds(messages) == ["user_prompt", "text_delta", "error"]
    assert messages[-1]["code"] == "sdk_failed"
    assert "API Error: 500" in messages[-1]["message"]


def test_a_slash_command_reaches_the_sdk_unchanged(server, stoa, fake_sdk):
    with server.chat() as socket:
        socket.receive()
        turn(socket, "/review the chat module")
        turn(socket, "  /status")
    assert fake_sdk.queries == ["/review the chat module", "  /status"]


# ── Reconnect and replay ─────────────────────────────────────────────────────────────────────────────


def test_a_page_that_connects_mid_turn_gets_the_messages_so_far_then_the_rest(server, stoa, fake_sdk):
    fake_sdk.hold("after_first_delta")
    with server.chat() as first:
        first.receive()
        first.prompt("Hi")
        fake_sdk.wait("after_first_delta")
        assert kinds(first.receive_until("text_delta")) == ["user_prompt", "text_delta"]
    with server.chat() as second:
        state = second.receive()
        assert state["type"] == "session" and state["turn_running"] is True
        assert kinds([second.receive(), second.receive()]) == ["user_prompt", "text_delta"]
        fake_sdk.release("after_first_delta")
        rest = second.receive_until("turn_end")
    assert text_of(rest) == ", world."
    assert kinds(rest) == ["text_delta", "text_delta", "turn_end"]


def test_a_second_connection_replaces_the_first(server, stoa, fake_sdk):
    with server.chat() as first:
        first.receive()
        with server.chat() as second:
            second.receive()
            assert first.closed()[0] == chat.REPLACED
            messages = turn(second)
    assert text_of(messages) == "Hello, world."
    assert fake_sdk.queries == ["Hi"]


def test_a_page_that_reconnects_twice_gets_the_same_messages_once_each(server, stoa, fake_sdk):
    with server.chat() as socket:
        socket.receive()
        sent = turn(socket, "One") + turn(socket, "Two")
    replays = []
    for _ in range(2):
        with server.chat() as socket:
            assert socket.receive()["type"] == "session"
            replay = []
            while len(replay) < len(without_session(sent)):
                replay.append(socket.receive())
            replays.append(replay)
    assert replays[0] == replays[1] == without_session(sent)
    assert text_of(replays[0]) == "Hello, world.Hello, world."
    assert len({message["message_id"] for message in replays[0] if message["type"] == "text_delta"}) == 2


def test_deltas_sent_while_a_page_connects_reach_it_once_and_in_order(server, stoa, fake_sdk):
    for round_ in range(5):
        fake_sdk.hold("after_first_delta")
        with server.chat() as first:
            first.receive()
            first.prompt(f"Round {round_}")
            fake_sdk.wait("after_first_delta")
        fake_sdk.release("after_first_delta")  # the rest of the reply comes while the next page connects
        with server.chat() as second:
            assert second.receive()["type"] == "session"
            messages: list[dict] = []
            while not messages or messages[-1]["type"] != "turn_end" or len(
                [m for m in messages if m["type"] == "turn_end"]
            ) <= round_:
                messages.append(second.receive())
            idle(second)
        last = without_session(messages)
        prompts = [i for i, message in enumerate(last) if message["type"] == "user_prompt"]
        this_turn = last[prompts[-1] :]
        assert text_of(this_turn) == "Hello, world."
        assert kinds(this_turn) == ["user_prompt", "text_delta", "text_delta", "text_delta", "turn_end"]


# ── The failure scripts ──────────────────────────────────────────────────────────────────────────────


def test_a_stream_cut_mid_turn_ends_the_turn_with_an_error(server, stoa, fake_sdk):
    fake_sdk.script("stream_cut")
    with server.chat() as socket:
        socket.receive()
        cut = turn(socket)
        assert idle(socket)["turn_running"] is False
        assert kinds(cut) == ["user_prompt", "text_delta", "text_delta", "error"]
        assert cut[-1]["code"] == "sdk_failed"
        assert text_of(cut) == "Part one and part two"
        assert fake_sdk.clients[0].disconnected
        after = turn(socket, "Again")
    assert after[-1]["type"] == "turn_end"
    assert len(fake_sdk.clients) == 2
    assert fake_sdk.options[1].resume == fake_sdk.clients[0].session_id
    with server.chat() as socket:
        socket.receive()
        assert text_of(socket.receive_until("error")) == "Part one and part two"


def test_an_sdk_exception_mid_turn_becomes_an_error(server, stoa, fake_sdk):
    fake_sdk.script("raises_mid_turn")
    with server.chat() as socket:
        socket.receive()
        messages = turn(socket)
        assert kinds(messages) == ["user_prompt", "text_delta", "text_delta", "error"]
        assert messages[-1]["code"] == "sdk_failed"
        assert "Command failed with exit code 1" in messages[-1]["message"]
        assert idle(socket)["turn_running"] is False
        assert turn(socket, "Still there?")[-1]["type"] == "turn_end"


def test_a_failed_connect_becomes_an_error(server, stoa, fake_sdk):
    fake_sdk.script("connect_fails")
    with server.chat() as socket:
        socket.receive()
        failed = turn(socket)
        assert kinds(failed) == ["user_prompt", "error"]
        assert failed[-1]["code"] == "sdk_failed"
        assert "could not be started" in failed[-1]["message"]
        assert fake_sdk.queries == []
        assert idle(socket)["turn_running"] is False
        again = turn(socket, "Try again")
    assert again[-1]["type"] == "turn_end"
    assert [client.connects for client in fake_sdk.clients] == [1, 1]
    assert fake_sdk.queries == ["Try again"]


def test_a_session_without_init_stops_before_any_reply(server, stoa, fake_sdk):
    fake_sdk.script("no_init")
    with server.chat() as socket:
        socket.receive()
        started = datetime.now(UTC)
        messages = turn(socket)
        waited = (datetime.now(UTC) - started).total_seconds()
        assert idle(socket)["turn_running"] is False
    assert kinds(messages) == ["user_prompt", "error"]
    assert messages[-1]["code"] == "sdk_failed"
    assert waited >= TEST_INIT_WAIT * 0.9
    assert fake_sdk.clients[0].disconnected


def test_an_api_key_session_stops_with_not_subscription(server, stoa, fake_sdk):
    fake_sdk.script("api_key")
    with server.chat() as socket:
        socket.receive()
        messages = turn(socket)
        assert kinds(messages) == ["user_prompt", "error"]
        assert messages[-1]["code"] == "not_subscription"
        assert "ANTHROPIC_API_KEY" in messages[-1]["message"]
        assert idle(socket)["turn_running"] is False
        socket.prompt("And now?")
        refused = socket.receive()
    assert refused["type"] == "error" and refused["code"] == "not_subscription"
    client = fake_sdk.clients[0]
    assert client.interrupts == 1 and client.disconnected
    assert fake_sdk.queries == ["Hi"]
    assert len(fake_sdk.clients) == 1


def test_the_usage_limit_mid_turn_ends_the_turn_with_an_error(server, stoa, fake_sdk):
    fake_sdk.script("limit_mid_turn")
    with server.chat() as socket:
        socket.receive()
        messages = turn(socket)
        assert idle(socket)["turn_running"] is False
    assert kinds(messages) == ["user_prompt", "text_delta", "text_delta", "error"]
    assert text_of(messages) == "Started replying"
    assert messages[-1] == {
        "type": "error",
        "code": "sdk_failed",
        "message": "You've hit your usage limit · resets 5pm",
    }


def test_stopping_the_server_disconnects_the_client_and_ends_the_turn(projects_dir, isolated_home, fake_sdk):
    from app.server.app import create_app

    projects = projects_dir(repos=("stoa",))
    app = create_app(
        token=TEST_TOKEN,
        port=TEST_PORT,
        home=isolated_home,
        projects_dir=projects,
        sdk_client=fake_sdk.factory,
        init_wait=TEST_INIT_WAIT,
    )
    base = f"http://127.0.0.1:{TEST_PORT}"
    headers = {"Authorization": f"Bearer {TEST_TOKEN}"}
    fake_sdk.hold("after_first_delta")
    with TestClient(app, base_url=base, headers=headers) as client:
        assert client.post("/api/projects/open", json={"name": "stoa"}).status_code == 200
        url = f"ws://127.0.0.1:{TEST_PORT}/ws/chat"
        with client.websocket_connect(url, subprotocols=["praxora", TEST_TOKEN]) as socket:
            socket.receive_json()
            socket.send_json({"type": "prompt", "text": "A long reply"})
            fake_sdk.wait("after_first_delta")
        session = app.state.launch.chats.chat
        assert session.turn is not None  # the page went away; the turn goes on (D-010)
    client_of_turn = fake_sdk.clients[0]
    assert client_of_turn.disconnected and client_of_turn.interrupts == 1
    assert session.turn is None and session.client is None
    assert app.state.launch.chats.chat is None


def test_stopping_the_server_while_the_client_connects_disconnects_it(projects_dir, isolated_home, fake_sdk):
    """Code review v0.6 #4: the server stops while Claude Code starts (`connect` has not returned, so the chat
    holds no client yet); the started client is still disconnected, never left to the SDK's exit handler."""
    from app.server.app import create_app

    projects = projects_dir(repos=("stoa",))
    app = create_app(
        token=TEST_TOKEN,
        port=TEST_PORT,
        home=isolated_home,
        projects_dir=projects,
        sdk_client=fake_sdk.factory,
        init_wait=TEST_INIT_WAIT,
    )
    base = f"http://127.0.0.1:{TEST_PORT}"
    headers = {"Authorization": f"Bearer {TEST_TOKEN}"}
    fake_sdk.script("connect_held")
    fake_sdk.hold("connect")
    with TestClient(app, base_url=base, headers=headers) as client:
        assert client.post("/api/projects/open", json={"name": "stoa"}).status_code == 200
        url = f"ws://127.0.0.1:{TEST_PORT}/ws/chat"
        with client.websocket_connect(url, subprotocols=["praxora", TEST_TOKEN]) as socket:
            socket.receive_json()
            socket.send_json({"type": "prompt", "text": "Start slowly"})
            fake_sdk.wait("connect")
        session = app.state.launch.chats.chat
        assert session.turn is not None and session.client is None
    (started,) = fake_sdk.clients
    assert started.connects == 1 and started.disconnected
    assert session.turn is None and session.client is None
    assert fake_sdk.queries == []


def test_a_second_open_while_a_turn_runs_is_project_open_and_the_turn_goes_on(
    server, stoa, fake_sdk, projects_dir
):
    """v0's contract: a second open in the same window is `project_open` (CONTRACTS.md, `POST
    /api/projects/open`); the running turn is not touched."""
    projects_dir(repos=("lumi",))
    fake_sdk.hold("after_first_delta")
    with server.chat() as socket:
        socket.receive()
        socket.prompt("Hi")
        fake_sdk.wait("after_first_delta")
        refused = server.open("lumi", confirm=True)
        assert refused.status_code == 409 and refused.json()["error"]["code"] == "project_open"
        fake_sdk.release("after_first_delta")
        assert text_of(socket.receive_until("turn_end")) == "Hello, world."
    assert fake_sdk.options[0].cwd == str(stoa)


# ── Tool calls (v0.7) ────────────────────────────────────────────────────────────────────────────────


def test_tool_calls_are_forwarded_as_tool_use_and_tool_result(server, stoa, fake_sdk):
    fake_sdk.script("tool_calls")
    with server.chat() as socket:
        socket.receive()
        messages = turn(socket)
    tools = [message for message in messages if message["type"] in ("tool_use", "tool_result")]
    read, read_result, bash, bash_result = tools
    assert read == {
        "type": "tool_use",
        "id": "toolu_read",
        "name": "Read",
        "input": {"file_path": f"{stoa}/README.md"},
        "summary": "README.md",
        "diff": None,
        "parent_tool_use_id": None,
    }
    assert read_result == {
        "type": "tool_result",
        "tool_use_id": "toolu_read",
        "is_error": False,
        "content": "     1\t# stoa\n[image]",
        "parent_tool_use_id": None,
    }
    assert "iVBORw0KGgo" not in json.dumps(messages)  # an image part is named, never sent
    assert bash["id"] == "toolu_bash" and bash["summary"] == "git log --oneline -1"
    assert bash_result["is_error"] is True and bash_result["content"] == "fatal: bad revision"
    assert kinds(messages)[-1] == "turn_end"
    assert fake_sdk.permissions() == []  # no call was asked about
    with server.chat() as socket:  # both are messages of the session, sent again on connect
        socket.receive()
        replay = socket.receive_until("turn_end")
    assert [m for m in replay if m["type"] in ("tool_use", "tool_result")] == tools


def test_a_subagents_calls_carry_the_agent_calls_id(server, stoa, fake_sdk):
    fake_sdk.script("subagents")
    with server.chat() as socket:
        socket.receive()
        socket.prompt("Ask two helpers")
        first = socket.receive_until("permission_request")
        second = socket.receive_until("permission_request")
        requests = {message["tool_use_id"]: message for message in first[-1:] + second[-1:]}
        respond(socket, requests["toolu_docs_ls"], "allow")
        respond(socket, requests["toolu_tests_run"], "allow")
        rest = socket.receive_until("turn_end")
    messages = first + second + rest
    parent = {m["id"]: m["parent_tool_use_id"] for m in of_type(messages, "tool_use")}
    assert parent == {
        "toolu_agent_docs": None,
        "toolu_agent_tests": None,
        "toolu_docs_grep": "toolu_agent_docs",
        "toolu_docs_ls": "toolu_agent_docs",
        "toolu_tests_run": "toolu_agent_tests",
    }
    result_parent = {m["tool_use_id"]: m["parent_tool_use_id"] for m in of_type(messages, "tool_result")}
    assert result_parent == {**parent, "toolu_agent_docs": None, "toolu_agent_tests": None}
    assert requests["toolu_docs_ls"]["parent_tool_use_id"] == "toolu_agent_docs"
    assert requests["toolu_tests_run"]["parent_tool_use_id"] == "toolu_agent_tests"
    agents = [m for m in of_type(messages, "tool_use") if m["name"] == "Agent"]
    assert [m["summary"] for m in agents] == ["Search the docs", "Run the tests"]


# ── The permission round-trip (v0.7) ─────────────────────────────────────────────────────────────────


def test_allow_lets_the_call_run_once(server, stoa, fake_sdk):
    fake_sdk.script("edit_permission")
    with server.chat() as socket:
        socket.receive()
        socket.prompt("Fix the title")
        edit = socket.receive_until("permission_request")[-1]
        assert edit["tool"] == "Edit" and edit["tool_use_id"] == "toolu_edit"
        (asked,) = fake_sdk.permissions()
        assert asked["result"] is None and chat_of(server).turn is not None  # the turn waits
        respond(socket, edit, "allow")
        between = socket.receive_until("permission_request")
        write = between[-1]
        assert write["tool_use_id"] == "toolu_write"  # the next call is asked again
        respond(socket, write, "allow")
        rest = socket.receive_until("turn_end")
    first, second = fake_sdk.permissions()
    assert first["result"] == PermissionResultAllow()
    assert first["result"].updated_permissions is None and first["result"].updated_input is None
    assert second["result"] == PermissionResultAllow()
    (edited,) = [m for m in of_type(between, "tool_result") if m["tool_use_id"] == "toolu_edit"]
    assert edited["is_error"] is False and "has been updated" in edited["content"]
    assert kinds(rest)[-1] == "turn_end"
    assert fake_sdk.options[0].can_use_tool is not None  # the session's tool-approval callback


def test_allow_rule_passes_the_suggested_rule_back_unchanged(server, stoa, fake_sdk):
    fake_sdk.script("bash_rules")
    rules = [{"toolName": "Bash", "ruleContent": "npm test:*"}]
    wire = {"type": "addRules", "rules": rules, "behavior": "allow"}
    label = "Bash(npm test:*)"
    with server.chat() as socket:
        socket.receive()
        for index, destination in enumerate(("session", "localSettings")):
            socket.prompt("Run the tests")
            request = socket.receive_until("permission_request")[-1]
            assert request["suggestions"] == [
                {"rule": {**wire, "destination": where}, "label": label, "destination": where}
                for where in ("session", "localSettings")
            ]  # the rule kept in the shared .claude/settings.json is not offered
            chosen = request["suggestions"][index]
            respond(socket, request, "allow_rule", rule=chosen["rule"])
            socket.receive_until("turn_end")
            record = fake_sdk.permissions()[index]
            (update,) = record["result"].updated_permissions
            assert update is record["context"].suggestions[index]  # the SDK's own object, unchanged
            assert update.destination == destination and update.to_dict() == chosen["rule"]


def test_deny_passes_the_note_to_the_agent(server, stoa, fake_sdk):
    fake_sdk.script("edit_permission")
    note = "Keep the title lower-case; change nothing else."
    with server.chat() as socket:
        socket.receive()
        socket.prompt("Fix the title")
        respond(socket, socket.receive_until("permission_request")[-1], "deny", note=note)
        between = socket.receive_until("permission_request")
        respond(socket, between[-1], "deny")  # without a note
        rest = socket.receive_until("turn_end")
    first, second = fake_sdk.permissions()
    assert first["result"] == PermissionResultDeny(message=note)
    assert second["result"] == PermissionResultDeny(message=chat.DENIED)
    results = {m["tool_use_id"]: m for m in of_type(between + rest, "tool_result")}
    assert results["toolu_edit"]["is_error"] is True and results["toolu_edit"]["content"] == note
    assert results["toolu_write"]["content"] == chat.DENIED
    assert (stoa / "README.md").read_text() == "# stoa\n"


def test_each_answer_is_recorded_as_permission_resolved(server, stoa, fake_sdk):
    fake_sdk.script("bash_rules")
    answers = [
        ("allow", {}),
        ("allow_rule", {"index": 1}),
        ("deny", {"note": "Use make test instead."}),
    ]
    resolved = []
    with server.chat() as socket:
        socket.receive()
        for decision, fields in answers:
            socket.prompt("Run the tests")
            request = socket.receive_until("permission_request")[-1]
            sent = dict(fields)
            if "index" in sent:
                sent = {"rule": request["suggestions"][sent.pop("index")]["rule"]}
            respond(socket, request, decision, **sent)
            ended = socket.receive_until("turn_end")
            (record,) = of_type(ended, "permission_resolved")
            assert record["request_id"] == request["request_id"]
            resolved.append(record)
    assert [{k: v for k, v in r.items() if k != "request_id"} for r in resolved] == [
        {"type": "permission_resolved", "tool_use_id": "toolu_test", "decision": "allow", "label": None,
         "note": None, "by": "owner"},
        {"type": "permission_resolved", "tool_use_id": "toolu_test", "decision": "allow_rule",
         "label": "Bash(npm test:*)", "note": None, "by": "owner"},
        {"type": "permission_resolved", "tool_use_id": "toolu_test", "decision": "deny", "label": None,
         "note": "Use make test instead.", "by": "owner"},
    ]
    with server.chat() as socket:  # kept among the session's messages
        socket.receive()
        replay = []
        while len(of_type(replay, "turn_end")) < 3:
            replay.append(socket.receive())
    assert of_type(replay, "permission_resolved") == resolved


def test_a_page_that_reconnects_gets_the_answers_and_the_pending_request_again(server, stoa, fake_sdk):
    fake_sdk.script("edit_permission")
    with server.chat() as socket:
        socket.receive()
        socket.prompt("Fix the title")
        respond(socket, socket.receive_until("permission_request")[-1], "allow")
        write = socket.receive_until("permission_request")[-1]
    for _ in range(2):  # twice: the same messages, none of them twice
        with server.chat() as socket:
            assert socket.receive()["type"] == "session"
            replay = socket.receive_until("permission_request")
            assert of_type(replay, "permission_request") == [write]
            assert [m["tool_use_id"] for m in of_type(replay, "permission_resolved")] == ["toolu_edit"]
            assert len(of_type(replay, "user_prompt")) == 1
    with server.chat() as socket:
        socket.receive()
        socket.receive_until("permission_request")
        respond(socket, write, "allow")
        assert kinds(socket.receive_until("turn_end"))[-1] == "turn_end"
    with server.chat() as socket:  # answered: no request is sent again
        socket.receive()
        replay = socket.receive_until("turn_end")
    assert of_type(replay, "permission_request") == []
    assert [m["tool_use_id"] for m in of_type(replay, "permission_resolved")] == ["toolu_edit", "toolu_write"]


# ── A request without an answer is never allowed (v0.7) ──────────────────────────────────────────────


def test_a_request_with_no_page_connected_waits_and_is_not_allowed(server, stoa, fake_sdk):
    fake_sdk.script("edit_permission")
    fake_sdk.hold("permission:toolu_edit")
    with server.chat() as socket:
        socket.receive()
        socket.prompt("Fix the title")
        fake_sdk.wait("permission:toolu_edit")
    fake_sdk.release("permission:toolu_edit")  # the call is asked with no page connected
    until(lambda: len(chat_of(server).pending) == 1)
    (asked,) = fake_sdk.permissions()
    assert asked["result"] is None and chat_of(server).turn is not None
    with server.chat() as socket:
        assert socket.receive()["turn_running"] is True
        request = socket.receive_until("permission_request")[-1]
        assert request["tool_use_id"] == "toolu_edit"
        assert asked["result"] is None  # still waiting for an answer
        respond(socket, request, "deny")
        respond(socket, socket.receive_until("permission_request")[-1], "allow")
        socket.receive_until("turn_end")
    assert asked["result"] == PermissionResultDeny(message=chat.DENIED)


def test_a_request_still_waits_when_the_chat_socket_closes(server, stoa, fake_sdk):
    fake_sdk.script("edit_permission")
    with server.chat() as socket:
        socket.receive()
        socket.prompt("Fix the title")
        request = socket.receive_until("permission_request")[-1]
    until(lambda: chat_of(server).connection is None)
    session = chat_of(server)
    assert list(session.pending) == [request["request_id"]] and session.turn is not None
    assert fake_sdk.permissions()[0]["result"] is None
    with server.chat() as socket:
        socket.receive()
        assert socket.receive_until("permission_request")[-1] == request
        respond(socket, request, "allow")
        respond(socket, socket.receive_until("permission_request")[-1], "allow")
        socket.receive_until("turn_end")
    assert fake_sdk.permissions()[0]["result"] == PermissionResultAllow()


def test_closing_the_window_denies_a_waiting_call(projects_dir, isolated_home, fake_sdk):
    from app.server.app import create_app

    projects = projects_dir(repos=("stoa",))
    app = create_app(
        token=TEST_TOKEN,
        port=TEST_PORT,
        home=isolated_home,
        projects_dir=projects,
        sdk_client=fake_sdk.factory,
        init_wait=TEST_INIT_WAIT,
    )
    base = f"http://127.0.0.1:{TEST_PORT}"
    headers = {"Authorization": f"Bearer {TEST_TOKEN}"}
    fake_sdk.script("edit_permission")
    with TestClient(app, base_url=base, headers=headers) as client:
        assert client.post("/api/projects/open", json={"name": "stoa"}).status_code == 200
        url = f"ws://127.0.0.1:{TEST_PORT}/ws/chat"
        with client.websocket_connect(url, subprotocols=["praxora", TEST_TOKEN]) as socket:
            socket.receive_json()
            socket.send_json({"type": "prompt", "text": "Fix the title"})
            while socket.receive_json()["type"] != "permission_request":
                pass
        session = app.state.launch.chats.chat
        assert len(session.pending) == 1
    # The window closed (the server stopped) while the call waited: it is denied, never allowed.
    (asked,) = fake_sdk.permissions()
    assert asked["result"] == PermissionResultDeny(message=chat.CANCELLED)
    assert session.pending == {} and session.turn is None
    resolved = of_type(session.messages, "permission_resolved")
    shown = [(m["tool_use_id"], m["decision"], m["by"]) for m in resolved]
    assert shown == [("toolu_edit", "cancelled", "closed")]
    assert fake_sdk.clients[0].disconnected


def test_the_callback_allows_only_what_a_permission_response_asked_for(server, stoa, fake_sdk):
    fake_sdk.script("subagents")
    with server.chat() as socket:
        socket.receive()
        socket.prompt("Ask two helpers")
        first = socket.receive_until("permission_request")[-1]
        second = socket.receive_until("permission_request")[-1]
        requests = {first["tool_use_id"]: first, second["tool_use_id"]: second}
        assert first["request_id"] != second["request_id"]
        records = {record["tool_use_id"]: record for record in fake_sdk.permissions()}
        socket.send({"type": "permission_response", "request_id": "perm_made_up", "decision": "allow"})
        assert socket.receive()["code"] == "bad_request"
        respond(socket, requests["toolu_tests_run"], "allow")  # one answer answers one request
        resolved = socket.receive_until("permission_resolved")[-1]
        assert resolved["request_id"] == requests["toolu_tests_run"]["request_id"]
        until(lambda: records["toolu_tests_run"]["result"] is not None)
        assert records["toolu_docs_ls"]["result"] is None
        assert list(chat_of(server).pending) == [requests["toolu_docs_ls"]["request_id"]]
        respond(socket, requests["toolu_docs_ls"], "deny", note="Not that folder.")
        socket.receive_until("turn_end")
    assert records["toolu_tests_run"]["result"] == PermissionResultAllow()
    assert records["toolu_docs_ls"]["result"] == PermissionResultDeny(message="Not that folder.")
    assert len(fake_sdk.permissions()) == 2


# ── A session recorded from a real one (v0.7, PRAX-029) ──────────────────────────────────────────────


def page_kinds(steps: list[dict]) -> list[str]:
    """The types of the messages the page gets for a turn of these script steps, without `session`: the
    echoed prompt, a `tool_use` per call, a `permission_request` and its `permission_resolved` per call
    asked about, a `tool_result` per result, a `text_delta` per delta, and `turn_end`. The other steps
    (`init`, `message`, `limit`, `assistant`, `result`) send the page nothing of their own."""
    sent = {"tool_use": ["tool_use"], "permission": ["permission_request", "permission_resolved"],
            "tool_result": ["tool_result"], "delta": ["text_delta"]}
    kinds_of = ["user_prompt"]
    for step in steps:
        for key, kinds_sent in sent.items():
            if key in step:
                kinds_of += kinds_sent * (len(step[key]) if isinstance(step[key], list) else 1)
    return [*kinds_of, "turn_end"]


def test_a_script_recorded_from_a_real_session_replays_through_the_fake(server, stoa, fake_sdk):
    name = "first"
    script = json.loads((SCRIPTS / "recorded" / f"{name}.json").read_text(encoding="utf-8"))
    (steps,) = script["turns"]
    answers = {step["permission"]["tool_use_id"]: step["answer"] for step in steps if "permission" in step}
    assert answers, "the recording holds a call the owner was asked about"
    fake_sdk.script(f"recorded/{name}")
    seen: list[dict] = []
    with server.chat() as socket:
        seen.append(socket.receive())
        socket.prompt(script["prompt"])
        while seen[-1]["type"] not in ("turn_end", "error"):
            seen.append(socket.receive())
            if seen[-1]["type"] == "permission_request":
                respond(socket, seen[-1], **answers[seen[-1]["tool_use_id"]])  # as the owner answered it

    # The page gets the turn as the contracts' messages, in the order the session sent them.
    assert kinds(seen) == page_kinds(steps)
    fields = {**V06_FIELDS, **V07_FIELDS}
    for message in seen:
        assert set(message) == fields[message["type"]], message

    # Each call, in the project the test opened: its `{cwd}` is the project root.
    calls = [step["tool_use"] for step in steps if "tool_use" in step]
    tool_uses = of_type(seen, "tool_use")
    assert [(m["id"], m["name"]) for m in tool_uses] == [(call["id"], call["name"]) for call in calls]
    assert [m["input"] for m in tool_uses] == [
        json.loads(json.dumps(call["input"]).replace("{cwd}", str(stoa))) for call in calls
    ]
    assert all(m["parent_tool_use_id"] is None for m in seen if "parent_tool_use_id" in m)
    (edit,) = [m for m in tool_uses if m["name"] == "Edit"]
    assert edit["diff"].startswith("--- a/todo.md\n+++ b/todo.md\n")
    assert all(m["diff"] is None for m in tool_uses if m["name"] not in ("Edit", "Write"))

    # The call the owner was asked about: its request, the recorded answer, and its record.
    (request,) = of_type(seen, "permission_request")
    (asked,) = [step["permission"] for step in steps if "permission" in step]
    (bash,) = [m for m in tool_uses if m["id"] == asked["tool_use_id"]]
    assert request["tool_use_id"] == bash["id"] and request["tool"] == bash["name"]
    assert request["input"] == bash["input"] and request["diff"] is None
    assert request["suggestions"] and all(set(item) == SUGGESTION_FIELDS for item in request["suggestions"])
    assert {item["destination"] for item in request["suggestions"]} <= {"session", "localSettings"}
    (resolved,) = of_type(seen, "permission_resolved")
    assert resolved == {"type": "permission_resolved", "request_id": request["request_id"],
                        "tool_use_id": bash["id"], "decision": answers[bash["id"]]["decision"], "label": None,
                        "note": None, "by": "owner"}
    (record,) = fake_sdk.permissions()
    assert record["tool"] == "Bash" and record["result"] == PermissionResultAllow()

    # Each result is the recorded one, and the reply is the recorded text, delta by delta.
    results = [step["tool_result"] for step in steps if "tool_result" in step]
    assert [(m["tool_use_id"], m["is_error"], m["content"]) for m in of_type(seen, "tool_result")] == [
        (result["tool_use_id"], result["is_error"], result["content"].replace("{cwd}", str(stoa)))
        for result in results
    ]
    deltas = [step["delta"] for step in steps if "delta" in step]
    assert [m["text"] for m in of_type(seen, "text_delta")] == deltas
    (reply,) = [step["assistant"] for step in steps if "assistant" in step]
    assert text_of(seen) == reply
    assert seen[-1]["session_id"] == fake_sdk.clients[0].session_id


def test_odd_tool_inputs_get_a_short_summary(server, stoa, fake_sdk):
    fake_sdk.script("odd_tool_input")
    with server.chat() as socket:
        socket.receive()
        messages = turn(socket)
    summaries = {m["id"]: m["summary"] for m in of_type(messages, "tool_use")}
    assert summaries["toolu_empty"] == "(no input)"
    assert summaries["toolu_text"] == "not { json ] at all with a second line"
    for long in (summaries["toolu_long"], summaries["toolu_lines"]):
        assert len(long) == chat.SUMMARY_MAX and long.endswith("…")
    assert summaries["toolu_lines"].startswith("echo line 0 && \\ echo line 1 && \\")
    assert all("\n" not in summary and len(summary) <= chat.SUMMARY_MAX for summary in summaries.values())
    results = {m["tool_use_id"]: m for m in of_type(messages, "tool_result")}
    assert results["toolu_text"]["content"] == "" and results["toolu_empty"]["is_error"] is True
    assert kinds(messages)[-1] == "turn_end"  # the turn goes on


# ── The diff of an Edit and a Write (v0.7) ───────────────────────────────────────────────────────────


def test_the_diff_of_an_edit_and_a_write_is_unified(tmp_path):
    root = tmp_path / "project"
    (root / "src").mkdir(parents=True)
    (root / "src" / "a.txt").write_text("one\ntwo\n")
    path = str(root / "src" / "a.txt")
    edit = chat.diff_of("Edit", {"file_path": path, "old_string": "two", "new_string": "three"}, root)
    assert edit == "--- a/src/a.txt\n+++ b/src/a.txt\n@@ -1 +1 @@\n-two\n+three\n"
    write = chat.diff_of("Write", {"file_path": path, "content": "one\n2\n"}, root)
    assert write == "--- a/src/a.txt\n+++ b/src/a.txt\n@@ -1,2 +1,2 @@\n one\n-two\n+2\n"
    relative = chat.diff_of("Write", {"file_path": "src/a.txt", "content": "one\n2\n"}, root)
    assert relative == write.replace("a/src/a.txt", "a/src/a.txt")
    new = chat.diff_of("Write", {"file_path": str(root / "new" / "b.md"), "content": "hi"}, root)
    assert new == "--- /dev/null\n+++ b/new/b.md\n@@ -0,0 +1 @@\n+hi\n"
    for tool, tool_input in [
        ("Read", {"file_path": path}),
        ("Bash", {"command": "rm -rf src"}),
        ("Grep", {"pattern": "two"}),
        ("Edit", "not an object"),
    ]:
        assert chat.diff_of(tool, tool_input, root) is None
    assert (root / "src" / "a.txt").read_text() == "one\ntwo\n"  # a diff writes nothing


def test_the_diff_of_an_edit_that_replaces_every_occurrence_shows_each(tmp_path):
    """Code review v0.7 #7: an Edit with `replace_all` changes every occurrence, so its diff is the file in
    the project with each one replaced; a file that cannot be read keeps the snippet's diff, saying so."""
    root = tmp_path / "project"
    root.mkdir()
    (root / "a.py").write_text("foo = 1\nbar = foo\nprint(foo)\n")
    edit = {"file_path": str(root / "a.py"), "old_string": "foo", "new_string": "baz", "replace_all": True}
    diff = chat.diff_of("Edit", edit, root)
    assert diff is not None
    assert [line for line in diff.splitlines() if line[:1] in "+-" and line[:3] not in ("---", "+++")] == [
        "-foo = 1", "-bar = foo", "-print(foo)", "+baz = 1", "+bar = baz", "+print(baz)"]
    missing = chat.diff_of("Edit", dict(edit, file_path=str(root / "gone.py")), root)
    assert missing == "--- a/gone.py (every occurrence)\n+++ b/gone.py\n@@ -1 +1 @@\n-foo\n+baz\n"
    # Every occurrence replaced would be far over the read limit: the snippet's diff, saying so (#21).
    (root / "many.txt").write_text("a\n" * 4096)
    huge = dict(edit, file_path=str(root / "many.txt"), old_string="a", new_string="b" * 1024)
    capped = chat.diff_of("Edit", huge, root)
    assert capped is not None and capped.startswith("--- a/many.txt (every occurrence)\n")
    assert len(capped) < 2048
    once = chat.diff_of("Edit", dict(edit, replace_all=False), root)
    assert once == "--- a/a.py\n+++ b/a.py\n@@ -1 +1 @@\n-foo\n+baz\n"
    assert (root / "a.py").read_text() == "foo = 1\nbar = foo\nprint(foo)\n"  # a diff writes nothing


def test_the_diff_never_reads_a_file_outside_the_project(server, stoa, fake_sdk, tmp_path, monkeypatch):
    outside = stoa.parent / "outside.txt"
    outside.write_text("outside secret\n")
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (elsewhere / "secret.txt").write_text("linked secret\n")
    (stoa / "link").symlink_to(elsewhere, target_is_directory=True)
    read: list[Path] = []
    real_read = chat.read_regular

    def spy(path: Path, limit: int):
        read.append(Path(path))
        return real_read(path, limit)

    monkeypatch.setattr(chat, "read_regular", spy)
    fake_sdk.script("outside_paths")
    with server.chat() as socket:
        socket.receive()
        socket.prompt("Write outside")
        first = socket.receive_until("permission_request")
        respond(socket, first[-1], "deny")
        second = socket.receive_until("permission_request")
        respond(socket, second[-1], "deny")
        rest = socket.receive_until("turn_end")
    messages = first + second + rest
    diffs = [m["diff"] for m in of_type(messages, "tool_use") + of_type(messages, "permission_request")]
    assert len(diffs) == 5 and all(diffs)
    assert not [diff for diff in diffs if "linked secret" in diff]
    writes = [m["diff"] for m in of_type(messages, "permission_request")]
    assert all("(outside the project, not read)" in diff and "+replaced" in diff for diff in writes)
    assert not [diff for diff in writes if "outside secret" in diff]  # the Edit's diff is its own input
    forbidden = {outside.resolve(), (elsewhere / "secret.txt").resolve()}
    assert not [path for path in read if path.resolve() in forbidden]  # the settings checks read other files
    assert outside.read_text() == "outside secret\n"
    assert (elsewhere / "secret.txt").read_text() == "linked secret\n"


def test_the_summary_of_a_tool_input_is_one_short_line():
    root = Path("/work/stoa")
    assert chat.summary_of("Bash", {"command": "npm test \\\n  --watch", "description": "Test"}, root) == (
        "npm test \\ --watch"
    )
    assert chat.summary_of("Read", {"file_path": "/work/stoa/src/app.py"}, root) == "src/app.py"
    assert chat.summary_of("Edit", {"file_path": "/work/stoa/../x.py"}, root) == "/work/stoa/../x.py"
    assert chat.summary_of("Write", {"file_path": "/work/stoa-other/x.py"}, root) == "/work/stoa-other/x.py"
    assert chat.summary_of("Write", {"file_path": "notes/plan.md"}, root) == "notes/plan.md"
    assert chat.summary_of("Grep", {"pattern": r"def \w+", "path": "/work/stoa"}, root) == r"def \w+"
    assert chat.summary_of("Glob", {"pattern": "**/*.py"}, root) == "**/*.py"
    assert chat.summary_of("Agent", {"description": "Search the docs", "prompt": "Find it."}, root) == (
        "Search the docs"
    )
    assert chat.summary_of("WebFetch", {"url": "https://example.invalid/", "prompt": "Read"}, root) == (
        '{"url": "https://example.invalid/", "prompt": "Read"}'
    )
    assert chat.summary_of("Bash", {"description": "no command"}, root) == '{"description": "no command"}'
    assert chat.summary_of("Bash", {}, root) == "(no input)"
    assert chat.summary_of("Odd", "two\nlines", root) == "two lines"
    long = chat.summary_of("Bash", {"command": "x " * 1000}, root)
    assert len(long) == chat.SUMMARY_MAX and long.endswith("…") and "\n" not in long


# ── The permission mode (v0.7, PRAX-025) ─────────────────────────────────────────────────────────────


def set_mode(socket, mode: str) -> dict:
    """Choose `mode`, confirmed when it is bypass permissions, as the page sends it; return the `session` that
    says it."""
    socket.send({"type": "set_mode", "mode": mode, **({"confirmed": True} if mode == chat.BYPASS else {})})
    message = socket.receive()
    while message["type"] != "session" or message["mode"] != mode:
        message = socket.receive()
    return message


def test_set_mode_passes_each_mode_to_the_sdk(server, stoa, fake_sdk):
    """Plan row 13 of v0.7-testing.md: each of the four modes reaches the connected client's
    `set_permission_mode`, and `session` says it; the client stays the same."""
    chosen = ["acceptEdits", "plan", "bypassPermissions", "default"]
    with server.chat() as socket:
        assert socket.receive()["mode"] == "default"
        turn(socket)  # a client is connected, and stays connected between turns
        idle(socket)
        for mode in chosen:
            state = set_mode(socket, mode)
            assert state["turn_running"] is False and chat_of(server).mode == mode
        assert kinds(turn(socket, "Again"))[-1] == "turn_end"
    assert fake_sdk.modes() == chosen
    (client,) = fake_sdk.clients
    assert client.mode == "default" and client.options.permission_mode == "default"


def test_a_mode_set_mid_turn_applies_to_the_next_tool_call(server, stoa, fake_sdk):
    """Plan row 45 of v0.7-testing.md (UC-07 step 2): a mode chosen while a turn runs is set on the client at
    once, before the turn's next tool call is asked about, and it holds for the rest of the session."""
    fake_sdk.script("edit_permission")
    fake_sdk.hold("permission:toolu_write")
    with server.chat() as socket:
        socket.receive()
        socket.prompt("Fix the title and write a plan")
        respond(socket, socket.receive_until("permission_request")[-1], "allow")
        fake_sdk.wait("permission:toolu_write")  # the Write is played; the CLI has not asked about it yet
        assert set_mode(socket, "acceptEdits")["turn_running"] is True
        (client,) = fake_sdk.clients
        assert client.mode == "acceptEdits" and fake_sdk.modes() == ["acceptEdits"]
        assert not chat_of(server).pending  # the callback is asked about the Write only now, in the new mode
        fake_sdk.release("permission:toolu_write")
        respond(socket, socket.receive_until("permission_request")[-1], "allow")
        assert kinds(socket.receive_until("turn_end"))[-1] == "turn_end"
    with server.chat() as socket:  # the mode is the session's, for the next page too
        assert socket.receive()["mode"] == "acceptEdits"
    assert fake_sdk.options[0].permission_mode == "default"  # it reached the client by set_permission_mode


def test_a_kept_rule_that_sets_a_mode_is_the_sessions_mode(server, stoa, fake_sdk):
    """The rule "accept edits for the rest of the session", kept by the owner, is applied by the CLI itself;
    the session reports the mode it puts the CLI in, and keeps it."""
    fake_sdk.script("edit_permission")
    with server.chat() as socket:
        socket.receive()
        socket.prompt("Fix the title")
        request = socket.receive_until("permission_request")[-1]
        (suggestion,) = request["suggestions"]
        assert suggestion["label"] == "mode acceptEdits" and suggestion["destination"] == "session"
        respond(socket, request, "allow_rule", rule=suggestion["rule"])
        between = socket.receive_until("permission_request")
        assert [m["mode"] for m in of_type(between, "session")] == ["acceptEdits"]
        respond(socket, between[-1], "allow")
        socket.receive_until("turn_end")
    assert chat_of(server).mode == "acceptEdits"
    assert fake_sdk.modes() == []  # the CLI applies the kept rule; the server sets nothing
    assert not (server.home / ".praxora" / "settings.json").exists()  # a rule for the session trusts nothing


def test_the_mode_claude_code_reports_becomes_the_sessions(server, stoa, fake_sdk):
    """Code review v0.7 #2 (`plan_exit`): in Plan, the owner allows the agent's plan; Claude Code goes back to
    the mode before Plan and reports it in `system/status`; the session takes it, the page is told, and a
    client connected again starts in it, not in Plan."""
    fake_sdk.script("plan_exit")
    with server.chat() as socket:
        socket.receive()
        set_mode(socket, "acceptEdits")
        set_mode(socket, "plan")  # the client starts in Plan
        socket.prompt("Plan the fix")
        respond(socket, socket.receive_until("permission_request")[-1], "allow")
        rest = socket.receive_until("turn_end")
        assert [m["mode"] for m in of_type(rest, "session")][:1] == ["acceptEdits"]
    assert chat_of(server).mode == "acceptEdits"
    with server.chat() as socket:
        assert socket.receive()["mode"] == "acceptEdits"


async def refuses(self, mode):
    """A client's `set_permission_mode` that Claude Code refuses."""
    raise RuntimeError(f"cannot set {mode}")


def test_a_mode_the_client_does_not_take_is_not_the_sessions(server, stoa, fake_sdk, monkeypatch):
    """When Claude Code refuses a mode, or does not answer in time, the session keeps the mode it had and the
    page that asked gets `sdk_failed`."""
    with server.chat() as socket:
        socket.receive()
        turn(socket)
        idle(socket)
        monkeypatch.setattr(FakeClient, "set_permission_mode", refuses)
        socket.send({"type": "set_mode", "mode": "plan"})
        refused = socket.receive()
        assert refused["type"] == "error" and refused["code"] == "sdk_failed" and "plan" in refused["message"]
        assert socket.receive()["mode"] == "default"
    assert chat_of(server).mode == "default"


def test_a_mode_chosen_while_claude_code_starts_that_it_does_not_take_ends_the_turn(
    server, stoa, fake_sdk, monkeypatch
):
    """A mode chosen while Claude Code starts that it then does not take ends the turn before its prompt is
    sent, so no turn runs in a mode the owner has left."""
    monkeypatch.setattr(FakeClient, "set_permission_mode", refuses)
    fake_sdk.script("connect_held")
    fake_sdk.hold("connect")
    with server.chat() as socket:
        socket.receive()
        socket.prompt("Start")
        fake_sdk.wait("connect")
        socket.send({"type": "set_mode", "mode": "plan"})  # no client yet: the session's mode at once
        fake_sdk.release("connect")
        ended = socket.receive_until("error")[-1]
        assert ended["code"] == "sdk_failed" and "plan" in ended["message"]
    (started,) = fake_sdk.clients
    assert started.disconnected and started.queries == []


# ── The mapping, over plain data ─────────────────────────────────────────────────────────────────────


def stream(event: dict, parent: str | None = None) -> StreamEvent:
    return StreamEvent(uuid="u-1", session_id="s-1", event=event, parent_tool_use_id=parent)


def test_the_message_mapping_from_plain_sdk_messages():
    current: dict[str | None, str] = {}
    start = {"type": "message_start", "message": {"id": "msg_1"}}
    assert chat.text_delta_of(stream(start), current) is None
    assert current == {None: "msg_1"}
    delta = {"type": "content_block_delta", "delta": {"type": "text_delta", "text": "Hi"}}
    assert chat.text_delta_of(stream(delta), current) == {
        "type": "text_delta",
        "message_id": "msg_1",
        "text": "Hi",
        "parent_tool_use_id": None,
    }
    assert chat.text_delta_of(stream(delta, parent="toolu_1"), current)["message_id"] == "u-1"
    thinking = {"type": "content_block_delta", "delta": {"type": "thinking_delta", "thinking": "hm"}}
    assert chat.text_delta_of(stream(thinking), current) is None
    empty = {"type": "content_block_delta", "delta": {"type": "text_delta"}}
    assert chat.text_delta_of(stream(empty), current) is None
    assert chat.text_delta_of(stream({"type": "message_stop"}), current) is None

    assert chat.subscription_refusal({"apiKeySource": "none"}) is None
    for source in ("ANTHROPIC_API_KEY", "apiKeyHelper", "/login managed key", "", None):
        assert chat.subscription_refusal({"apiKeySource": source}) is not None
    assert chat.subscription_refusal({}) is not None

    reached = RateLimitInfo(status="rejected", resets_at=1767225600)
    assert chat.limit_message(reached) == (
        "The usage limit of your Claude subscription is reached; it resets at 2026-01-01 00:00 UTC."
    )
    failed = ResultMessage(
        subtype="error_during_execution", duration_ms=1, duration_api_ms=1, is_error=True, num_turns=1,
        session_id="s-1", errors=["boom"],
    )
    assert chat.result_error(failed) == "boom"
    failed.errors = None
    assert chat.result_error(failed, limit="the limit") == "the limit"
    assert chat.result_error(failed, assistant="said so") == "said so"
    assert "error_during_execution" in chat.result_error(failed)
    assert chat.assistant_text(AssistantMessage(content=[TextBlock("a"), TextBlock("b")], model="m")) == "ab"

    moment = datetime(2026, 12, 4, 14, 22, 31, 482_913, tzinfo=UTC)
    assert chat.timestamp(moment) == "2026-12-04T14:22:31.482Z"

    credentials = ["ANTHROPIC_API_KEY", "ANTHROPIC_BASE_URL", "CLAUDE_CODE_USE_BEDROCK"]
    environ = {**dict.fromkeys(credentials, "x"), "PATH": "/bin"}
    assert sorted(chat.clear_credentials(environ)) == credentials
    assert environ == {"PATH": "/bin"}

    assert chat.parse_frame('{"type": "prompt", "text": "hi", "mentions": []}')["text"] == "hi"
    no_text = '{"type": "prompt", "text": " "}'
    bad_frames = ("nope", "[]", '{"type": "interrupt"}', '{"type": "prompt"}', no_text)
    for bad in (*bad_frames, b"{}"):
        with pytest.raises(ApiError) as refused:
            chat.parse_frame(bad)
        assert refused.value.code == "bad_request", bad
