"""The Agent SDK session options and the subscription rule as a contract (ARCHITECTURE.md §Contracts, the
Agent SDK session options and Claude credentials; CLAUDE.md, the subscription, never an API key).

The working directory is the open project's root, the setting sources are project and user, partial messages
are on; the CLI inherits no `ANTHROPIC_*` or `CLAUDE_CODE_USE_*` variable, even when the server's own
environment has them; and a `system/init` with any `apiKeySource` other than `none` stops the session before
any reply text is forwarded. Plan rows 11, 12 and 13 of specification/implementation/v0.6-testing.md.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from app.server import chat

ROOT = Path(__file__).resolve().parents[2]
ARCHITECTURE = ROOT / "specification" / "ARCHITECTURE.md"


@pytest.fixture
def stoa(server, projects_dir) -> Path:
    root = projects_dir(repos=("stoa",)) / "stoa"
    assert server.open("stoa").status_code == 200
    return root


def one_turn(server, text: str = "Hi") -> list[dict]:
    with server.chat() as socket:
        socket.receive()
        socket.prompt(text)
        received: list[dict] = []
        while not received or received[-1]["type"] not in ("turn_end", "error"):
            received.append(socket.receive())
    return received


def test_the_session_options_are_the_contracts(server, stoa, fake_sdk):
    contract = " ".join(ARCHITECTURE.read_text(encoding="utf-8").split())
    wanted = "the working directory is the project root, the setting sources are project and user"
    assert wanted in contract
    assert "partial messages are on" in contract
    one_turn(server)
    (options,) = fake_sdk.options
    assert options.cwd == str(stoa) and Path(options.cwd).is_absolute()
    assert options.setting_sources == ["project", "user"]
    assert options.include_partial_messages is True
    assert options.resume is None
    assert not [name for name in options.env if chat.is_credential(name)]
    assert options.can_use_tool is None  # the tool-approval callback is v0.7's


def test_the_clis_environment_has_no_api_credentials(server, stoa, fake_sdk, monkeypatch):
    planted = {
        "ANTHROPIC_API_KEY": "not-a-real-key",
        "ANTHROPIC_AUTH_TOKEN": "not-a-real-token",
        "ANTHROPIC_BASE_URL": "http://127.0.0.1:9/never",
        "anthropic_model": "lower-case-too",
        "CLAUDE_CODE_USE_BEDROCK": "1",
        "CLAUDE_CODE_USE_VERTEX": "1",
    }
    for name, value in planted.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setenv("PRAXORA_TEST_KEPT", "kept")
    assert one_turn(server)[-1]["type"] == "turn_end"
    (env,) = fake_sdk.env
    assert not [name for name in env if chat.is_credential(name)]
    assert env["PRAXORA_TEST_KEPT"] == "kept"
    assert env["HOME"] == os.environ["HOME"]
    assert not [name for name in os.environ if chat.is_credential(name)]


@pytest.mark.parametrize("source", ["ANTHROPIC_API_KEY", "apiKeyHelper", "/login managed key", "", None])
def test_an_api_key_source_other_than_none_stops_the_session(server, stoa, fake_sdk, source):
    assert chat.subscription_refusal({"apiKeySource": "none", "session_id": "s"}) is None
    refusal = chat.subscription_refusal({"apiKeySource": source})
    assert refusal is not None and "subscription" in refusal
    if source != "ANTHROPIC_API_KEY":
        return
    fake_sdk.script("api_key")
    messages = one_turn(server)
    shown = [message["type"] for message in messages if message["type"] != "session"]
    assert shown == ["user_prompt", "error"]
    assert messages[-1]["code"] == "not_subscription"
    assert fake_sdk.clients[0].disconnected
    assert one_turn_refused(server)["code"] == "not_subscription"
    assert fake_sdk.queries == ["Hi"]


def one_turn_refused(server) -> dict:
    with server.chat() as socket:
        socket.receive()
        while socket.receive()["type"] != "error":  # the replay of the stopped turn
            pass
        socket.prompt("Billed?")
        return socket.receive()
