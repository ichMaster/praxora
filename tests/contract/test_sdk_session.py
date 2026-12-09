"""The Agent SDK session options and the subscription rule as a contract (ARCHITECTURE.md §Contracts, the
Agent SDK session options and Claude credentials; CLAUDE.md, the subscription, never an API key).

The working directory is the open project's root, the setting sources are project and user, partial messages
are on; the CLI inherits no `ANTHROPIC_*` or `CLAUDE_CODE_USE_*` variable, even when the server's own
environment has them; and a `system/init` with any `apiKeySource` other than `none` stops the session before
any reply text is forwarded. Plan rows 11, 12 and 13 of specification/implementation/v0.6-testing.md.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from app.server import chat, settings

ROOT = Path(__file__).resolve().parents[2]
ARCHITECTURE = ROOT / "specification" / "ARCHITECTURE.md"


@pytest.fixture
def stoa(server, projects_dir) -> Path:
    root = projects_dir(repos=("stoa",)) / "stoa"
    assert server.open("stoa").status_code == 200
    return root


def trust(server) -> None:
    """The owner trusts the open project's own settings, as the chat's `trust` message records it."""
    path = settings.settings_file(server.home)
    root = str(server.app.state.launch.opened.root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(settings.file_text("system", [root]), encoding="utf-8")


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
    assert "the permission mode is passed to the CLI (in v0.6 always `default`" in contract
    one_turn(server)
    (options,) = fake_sdk.options
    assert options.permission_mode == "default" == chat.MODE  # over a settings `defaultMode` (code review #3)
    assert options.cwd == str(stoa) and Path(options.cwd).is_absolute()
    assert options.setting_sources == ["project", "user"]
    assert options.include_partial_messages is True
    assert options.resume is None
    assert not [name for name in options.env if chat.is_credential(name)]
    # The tool-approval callback (v0.7): the session's own, so every call the CLI asks about reaches the page.
    assert options.can_use_tool == server.app.state.launch.chats.chat.approve
    assert "tool approval goes through the callback" in contract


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


SETTINGS = {
    "env ANTHROPIC_BASE_URL": (
        {"env": {"ANTHROPIC_BASE_URL": "http://127.0.0.1:9/elsewhere"}},
        "ANTHROPIC_BASE_URL",
    ),
    "env CLAUDE_CODE_USE_BEDROCK": (
        {"env": {"CLAUDE_CODE_USE_BEDROCK": "1", "KEPT": "x"}},
        "CLAUDE_CODE_USE_BEDROCK",
    ),
    "apiKeyHelper": ({"apiKeyHelper": "/bin/echo not-a-real-key"}, "apiKeyHelper"),
}


@pytest.mark.parametrize("where", ["project", "user", "CLAUDE_CONFIG_DIR"])
@pytest.mark.parametrize("settings", list(SETTINGS))
def test_a_settings_file_that_leaves_the_subscription_stops_the_prompt(
    server, stoa, fake_sdk, monkeypatch, tmp_path, where, settings
):
    """Code review v0.6 #2: a settings file of the loaded sources may set a credential in its `env`, which the
    CLI applies after the server cleared its own environment, or an `apiKeyHelper`; `system/init` would still
    say `none` for some of them. The prompt is refused before any CLI starts, naming the file and the key,
    never the value; once the file no longer sets it, the next prompt runs."""
    contract = " ".join(ARCHITECTURE.read_text(encoding="utf-8").split())
    assert "before each turn the server reads the settings files of the loaded sources" in contract
    if where == "project":
        folder, shown = stoa / ".claude", ".claude/settings.json"
        trust(server)  # an untrusted project's settings do not load, so they cannot refuse (code review #1)
    elif where == "user":
        folder, shown = server.home / ".claude", "~/.claude/settings.json"
    else:
        folder = tmp_path / "claude-config"
        monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(folder))
        shown = str(folder / "settings.json")
    folder.mkdir(parents=True, exist_ok=True)
    data, key = SETTINGS[settings]
    (folder / "settings.json").write_text(json.dumps(data), encoding="utf-8")
    messages = one_turn(server)
    shown_types = [message["type"] for message in messages if message["type"] != "session"]
    assert shown_types == ["user_prompt", "error"]
    error = messages[-1]
    assert error["code"] == "not_subscription"
    assert shown in error["message"] and key in error["message"]
    assert "KEPT" not in error["message"]
    for value in ("127.0.0.1:9", "not-a-real-key", '"1"'):
        assert value not in error["message"]
    assert fake_sdk.clients == [] and fake_sdk.queries == []
    (folder / "settings.json").write_text(json.dumps({"env": {"KEPT": "x"}}), encoding="utf-8")
    with server.chat() as socket:
        socket.receive()
        socket.receive_until("error")  # the replay of the refused prompt
        socket.prompt("Again")
        assert socket.receive_until("turn_end")[0]["type"] == "user_prompt"
    assert fake_sdk.queries == ["Again"]


@pytest.mark.parametrize("text", ["", "  \n", "{}", '{"env": ["ANTHROPIC_API_KEY"]}', '{"apiKeyHelper": ""}'])
def test_a_settings_file_without_a_credential_is_not_refused(tmp_path, text):
    path = tmp_path / "settings.json"
    path.write_text(text, encoding="utf-8")
    (tmp_path / "folder.json").mkdir()
    files = [
        ("settings.json", path),
        ("missing.json", tmp_path / "missing.json"),
        ("folder", tmp_path / "folder.json"),
    ]
    assert chat.settings_refusal(files) is None


@pytest.mark.parametrize(
    "raw",
    [
        b'{"env": {"ANTHROPIC_BASE_URL": "x"}, // a comment\n}',
        b'{"env": {"ANTHROPIC_BASE_URL": "x"},}',
        b"[1, 2]",
        b'"text"',
        b'{"env": {"ANTHROPIC_BASE_URL": "\xff"}}',
    ],
)
def test_a_settings_file_the_server_cannot_read_as_json_is_refused(tmp_path, raw):
    """Code review v0.6 #2, after the commit security review: the check fails closed. A file the CLI's own
    parser might still apply (comments, a trailing comma) is refused, never skipped."""
    path = tmp_path / "settings.json"
    path.write_bytes(raw)
    refusal = chat.settings_refusal([("settings.json", path)])
    assert refusal is not None and refusal.startswith("settings.json is not a JSON object")
    assert "subscription" in refusal and "ANTHROPIC_BASE_URL" not in refusal


def test_a_settings_file_with_a_byte_order_mark_is_read(tmp_path):
    path = tmp_path / "settings.json"
    path.write_bytes(b"\xef\xbb\xbf" + json.dumps({"env": {"ANTHROPIC_API_KEY": "not-a-real-key"}}).encode())
    refusal = chat.settings_refusal([("settings.json", path)])
    assert refusal is not None and "sets ANTHROPIC_API_KEY" in refusal and "not-a-real-key" not in refusal
