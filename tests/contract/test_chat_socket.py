"""The chat socket `WS /ws/chat` as a contract (CONTRACTS.md §The chat socket, v0.6; §Conventions).

Each message v0.6 sends has the fields of its CONTRACTS.md row; a malformed frame is `bad_request` and leaves
the socket open; a prompt during a turn is `turn_running`; a message over the size limit is `too_large`; and a
connection another page replaced is closed with the contract's close code. Plan rows 18, 29, 30, 31 and 37 of
specification/implementation/v0.6-testing.md.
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
