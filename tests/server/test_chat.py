"""The chat session behind `WS /ws/chat` (ARCHITECTURE.md §Chat; CONTRACTS.md §The chat socket, v0.6).

Against the fake Agent SDK client (`tests/fakes/sdk.py`): what a page gets on connect and during a turn, the
replay to a page that connects again, a second page replacing the first, each failure script of TESTING.md
§What is faked ending in one defined message and session state, and the server's stop ending the turn. Plan
rows 6–10, 14–17, 21–27 and 38 of specification/implementation/v0.6-testing.md.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime
from pathlib import Path

import pytest
from claude_agent_sdk import AssistantMessage, RateLimitInfo, ResultMessage, StreamEvent, TextBlock
from starlette.testclient import TestClient

from app.server import chat
from app.server.errors import ApiError
from tests.conftest import TEST_INIT_WAIT, TEST_PORT, TEST_TOKEN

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
