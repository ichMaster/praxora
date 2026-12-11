"""The fake Agent SDK client kept equal to the real one (specification/TESTING.md §What is faked).

`tests/fakes/sdk.py`'s `FakeClient` has the public methods of the installed `ClaudeSDKClient`, each with the
same parameters (names, kinds and defaults, by `inspect.signature`) and the same kind of callable (a
coroutine, an async generator or a plain method); and every script of `tests/fakes/scripts/` plays with the
SDK's own message classes. The real client is only inspected, never constructed or connected. Plan row 20 of
specification/implementation/v0.6-testing.md.

From v0.7 (PRAX-024): the fake's permission step calls the options' tool-approval callback with the SDK's own
`ToolPermissionContext`, `PermissionUpdate` and `PermissionRuleValue`, read from the CLI's form with the SDK's
own `PermissionUpdate.from_dict`, and takes only the SDK's own result classes back. Plan row 35 of
specification/implementation/v0.7-testing.md.

From v0.7 (PRAX-027): the recording command (`tests/fakes/record.py`), driven with the fake client, writes a
script with the paths replaced and the session id dropped, which loads in `fake_sdk` and plays as the session
it recorded. Plan row 34.
"""

from __future__ import annotations

import asyncio
import inspect
import json
import os
import re
import threading
import time
from pathlib import Path
from typing import Any

import pytest
from claude_agent_sdk import (
    ClaudeAgentOptions,
    ClaudeSDKClient,
    ClaudeSDKError,
    CLIConnectionError,
    Message,
    PermissionResultAllow,
    PermissionResultDeny,
    PermissionUpdate,
    ResultMessage,
    StreamEvent,
    SystemMessage,
    TextBlock,
    ToolPermissionContext,
    ToolResultBlock,
    ToolUseBlock,
    UserMessage,
)
from claude_agent_sdk.types import PermissionRuleValue

from tests.fakes import record, sdk
from tests.fakes.sdk import FakeClient, FakeSDK

#: The dunder methods that belong to the client's public interface.
PUBLIC_DUNDERS = ("__init__", "__aenter__", "__aexit__")


def public_methods(cls: type) -> dict[str, object]:
    return {
        name: member
        for name, member in inspect.getmembers(cls, callable)
        if not name.startswith("_") or name in PUBLIC_DUNDERS
    }


def shape(function: object) -> list[tuple[str, object, object]]:
    """The parameters of `function`: name, kind and default (annotations differ in spelling only)."""
    return [(p.name, p.kind, p.default) for p in inspect.signature(function).parameters.values()]  # type: ignore[arg-type]


def kind(function: object) -> str:
    if inspect.isasyncgenfunction(function):
        return "async generator"
    if inspect.iscoroutinefunction(function):
        return "coroutine"
    return "plain"


def test_the_fake_client_has_the_real_clients_methods_and_signatures():
    real, fake = public_methods(ClaudeSDKClient), public_methods(FakeClient)
    assert set(real) <= set(fake), f"the fake lacks {sorted(set(real) - set(fake))}"
    for name, method in real.items():
        assert shape(fake[name]) == shape(method), name
        assert kind(fake[name]) == kind(method), name
    extra = {name for name in set(fake) - set(real) if not name.startswith("_")}
    assert extra <= {"gone", "stalled", "held_at", "message", "event", "mid", "ask", "decided"}, extra


def play(name: str, can_use_tool: Any = None) -> list[object]:
    """Every message the script `name` plays for its first query, or the error it raises as its last item."""

    async def run() -> list[object]:
        fake = FakeSDK()
        fake.script(name)
        client = fake.factory(ClaudeAgentOptions(cwd="/project", can_use_tool=can_use_tool))
        played: list[object] = []
        try:
            await client.connect()
            await client.query("Hi")
            async for message in client.receive_response():
                played.append(message)
        except ClaudeSDKError as error:
            played.append(error)
        return played

    return asyncio.run(run())


def test_every_script_plays_with_the_sdks_own_classes():
    names = sorted(path.stem for path in sdk.SCRIPTS.glob("*.json"))
    recorded = sdk.SCRIPTS / record.RECORDED
    names += sorted(f"{record.RECORDED}/{path.stem}" for path in recorded.glob("*.json"))
    assert {"reply", "stream_cut", "raises_mid_turn", "connect_fails", "no_init", "api_key"} <= set(names)
    assert "limit_mid_turn" in names
    for name in names:
        if name == "no_init":
            continue  # it stalls until the client is stopped, as a CLI that never reports its session
        played = play(name)
        messages = [item for item in played if not isinstance(item, ClaudeSDKError)]
        assert all(isinstance(message, Message.__args__) for message in messages), name  # type: ignore[attr-defined]
    assert isinstance(play("connect_fails")[-1], CLIConnectionError)
    assert isinstance(play("raises_mid_turn")[-1], ClaudeSDKError)


def test_the_fakes_permission_step_uses_the_sdks_own_classes():
    asked: list[tuple[str, dict, object]] = []

    async def allow_first_rule(tool: str, tool_input: dict, context: ToolPermissionContext) -> object:
        asked.append((tool, tool_input, context))
        return PermissionResultAllow(updated_permissions=[context.suggestions[0]])

    played = play("bash_rules", allow_first_rule)
    ((tool, tool_input, context),) = asked
    assert tool == "Bash" and tool_input == {"command": "npm test", "description": "Run the tests"}
    assert type(context) is ToolPermissionContext and context.tool_use_id == "toolu_test"
    assert all(type(update) is PermissionUpdate for update in context.suggestions)
    assert all(type(rule) is PermissionRuleValue for update in context.suggestions for rule in update.rules)
    script = json.loads((sdk.SCRIPTS / "bash_rules.json").read_text(encoding="utf-8"))
    (step,) = [step for step in script["turns"][0] if "permission" in step]
    assert [update.to_dict() for update in context.suggestions] == step["permission"]["suggestions"]
    (result,) = [m for m in played if isinstance(m, UserMessage)]
    (block,) = result.content
    assert type(block) is ToolResultBlock and block.is_error is False and block.content == "3 passing"

    async def deny(tool: str, tool_input: dict, context: ToolPermissionContext) -> object:
        return PermissionResultDeny(message="Not now.")

    (denied,) = [m for m in play("bash_rules", deny) if isinstance(m, UserMessage)]
    assert denied.content[0].is_error is True and denied.content[0].content == "Not now."
    (unasked,) = [m for m in play("bash_rules") if isinstance(m, UserMessage)]  # no callback: denied
    assert unasked.content[0].is_error is True and unasked.content[0].content == sdk.NO_CALLBACK

    async def not_a_result(tool: str, tool_input: dict, context: ToolPermissionContext) -> object:
        return {"behavior": "allow"}

    with pytest.raises(TypeError, match="must return PermissionResult"):
        play("bash_rules", not_a_result)


# ── The recording command (PRAX-027) ──────────────────────────────────────────────────────────────────


def view(message: object) -> tuple[object, ...]:
    """What a message shows, without its ids: two plays of one session give the same views."""
    if isinstance(message, SystemMessage):
        return ("system", message.subtype, message.data.get("apiKeySource"), message.data.get("cwd"))
    if isinstance(message, StreamEvent):
        delta = message.event.get("delta") or {}
        return ("stream", message.event.get("type"), delta.get("text"), message.parent_tool_use_id)
    if isinstance(message, UserMessage):
        blocks = [(b.tool_use_id, b.content, b.is_error) for b in message.content]  # type: ignore[union-attr]
        return ("user", blocks, message.parent_tool_use_id)
    if isinstance(message, ResultMessage):
        return ("result", message.is_error, message.result)
    blocks = [
        (b.name, b.input) if isinstance(b, ToolUseBlock) else b.text if isinstance(b, TextBlock) else None
        for b in message.content  # type: ignore[attr-defined]
    ]
    return ("assistant", blocks, message.parent_tool_use_id, message.error)  # type: ignore[attr-defined]


def replayed(fake: FakeSDK, cwd: Path, answers: dict[str, dict[str, Any]]) -> list[tuple[object, ...]]:
    """The views of the next fake client's first turn in `cwd`, each call answered as `answers` says."""

    async def callback(tool: str, tool_input: dict, context: ToolPermissionContext) -> object:
        offered = record.suggestions_of(context.suggestions)
        return record.result_of(answers[context.tool_use_id or ""], offered)

    async def run() -> list[tuple[object, ...]]:
        client = fake.factory(ClaudeAgentOptions(cwd=str(cwd), can_use_tool=callback))
        await client.connect()
        await client.query("Again")
        return [view(message) async for message in client.receive_response()]

    return asyncio.run(run())


def strings(value: object) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [text for item in value for text in strings(item)]
    if isinstance(value, dict):
        return [text for pair in value.items() for item in pair for text in strings(item)]
    return []


def test_a_recording_replaces_the_paths_and_drops_the_session_id(fake_sdk, tmp_path, monkeypatch):
    work, scripts, home, real = tmp_path / "work", tmp_path / "scripts", Path.home(), sdk.SCRIPTS
    work.mkdir()
    monkeypatch.setenv("ANTHROPIC_API_KEY", "not-a-real-key")
    asked: list[dict[str, Any]] = []

    async def owner(request: dict[str, Any]) -> dict[str, Any]:
        asked.append(request)
        if request["tool"] == "Edit":
            return {"decision": "allow_rule", "rule": request["suggestions"][0].rule}
        if request["tool"] == "Write":
            return {"decision": "deny", "note": "Not that file."}
        return {"decision": "allow"}

    said: list[str] = []
    recordings = {"edit_demo": "edit_permission", "helpers": "subagents"}
    paths = {}
    for name, script in recordings.items():
        fake_sdk.script(script)
        paths[name] = asyncio.run(record.record(
            name, f"Play {script} in {work}", factory=fake_sdk.factory, answer=owner, scripts=scripts,
            temp=work, home=home, say=said.append,
        ))
        assert paths[name] == scripts / "recorded" / f"{name}.json"

    # The session ran as the server runs it, on a copy of the sample project that is gone now.
    first, second = fake_sdk.clients
    for client in (first, second):
        root = Path(client.options.cwd)
        assert root.name == "sample" and root.parent.parent == work and not root.exists()
        # The copy's own setting sources only, never the owner's user settings (code review v0.7 #4).
        assert client.options.setting_sources == ["project", "local"] and client.options.env == {}
        assert client.options.can_use_tool is not None and "ANTHROPIC_API_KEY" not in client.env

    # The owner saw each call in short form, with its diff and its suggested rules.
    edit = next(request for request in asked if request["tool"] == "Edit")
    assert edit["summary"] == "README.md" and "-# stoa" in edit["diff"] and "+# Stoa" in edit["diff"]
    assert [item.label for item in edit["suggestions"]] == ["mode acceptEdits"]
    assert any("Read it before it is committed" in line for line in said)
    assert not any("No call was asked about" in line for line in said)

    # No absolute path and no session id is left: each path is its placeholder.
    for name, path in paths.items():
        text = path.read_text(encoding="utf-8")
        for gone in (str(work), os.path.realpath(work), str(tmp_path), str(home), first.session_id,
                     second.session_id):
            assert gone not in text, (name, gone)
        found = json.loads(text)
        assert not [line for line in strings(found) if re.search(r"(?<![\w}])/[\w.-]+/", line)], name
        assert found["prompt"] == f"Play {recordings[name]} in {{tmp}}"
        (init,) = [step["init"] for step in found["turns"][0] if "init" in step]
        assert init == {"apiKeySource": "none", "claude_code_version": "0.0.0-fake", "cwd": "{cwd}",
                        "model": "fake-model", "permissionMode": "default"}

    # Each call is a step, each answer is in its permission step, a denied call's result is the note.
    steps = json.loads(paths["edit_demo"].read_text(encoding="utf-8"))["turns"][0]
    calls = [step["tool_use"] for step in steps if "tool_use" in step]
    assert [call["input"]["file_path"] for call in calls] == ["{cwd}/README.md", "{cwd}/notes/plan.md"]
    accept_edits = {"type": "setMode", "mode": "acceptEdits", "destination": "session"}
    assert [step["answer"] for step in steps if "permission" in step] == [
        {"decision": "allow_rule", "rule": accept_edits},
        {"decision": "deny", "note": "Not that file."},
    ]
    results = [step["tool_result"] for step in steps if "tool_result" in step]
    assert results[1] == {"tool_use_id": "toolu_write", "content": "Not that file.", "is_error": True}
    helpers = json.loads(paths["helpers"].read_text(encoding="utf-8"))["turns"][0]
    parents = {step.get("parent") for step in helpers if "tool_use" in step}
    assert parents == {None, "toolu_agent_docs", "toolu_agent_tests"}

    # Each loads in `fake_sdk` by its name and plays, in another folder, as the session it recorded.
    elsewhere = tmp_path / "elsewhere"
    for name, script in recordings.items():
        steps = json.loads(paths[name].read_text(encoding="utf-8"))["turns"][0]
        given = {step["permission"]["tool_use_id"]: step["answer"] for step in steps if "permission" in step}
        monkeypatch.setattr(sdk, "SCRIPTS", real)
        fake_sdk.script(script)
        original = replayed(fake_sdk, elsewhere, given)
        monkeypatch.setattr(sdk, "SCRIPTS", scripts)
        fake_sdk.script(f"recorded/{name}")
        assert replayed(fake_sdk, elsewhere, given) == original, name


def test_a_recording_stops_on_an_api_key_and_writes_nothing(fake_sdk, tmp_path):
    async def owner(request: dict[str, Any]) -> dict[str, Any]:
        return {"decision": "allow"}

    def attempt(name: str) -> None:
        asyncio.run(record.record(
            name, "Hi", factory=fake_sdk.factory, answer=owner, scripts=tmp_path / "scripts", temp=tmp_path,
            home=Path.home(), say=lambda line: None,
        ))

    fake_sdk.script("api_key")
    with pytest.raises(record.Refused, match="ANTHROPIC_API_KEY"):
        attempt("billed")
    with pytest.raises(record.Refused, match="name"):
        attempt("../outside")
    settings = Path.home() / ".claude" / "settings.json"
    settings.parent.mkdir(parents=True, exist_ok=True)
    settings.write_text(json.dumps({"apiKeyHelper": "echo key"}), encoding="utf-8")
    with pytest.raises(record.Refused, match="apiKeyHelper"):
        attempt("helper")
    (client,) = fake_sdk.clients  # only the first attempt started a session, and it was stopped
    assert client.disconnected
    assert list(tmp_path.iterdir()) == []  # no script, and each temporary copy is removed


def test_a_recording_with_calls_and_no_request_says_so(fake_sdk, tmp_path):
    """Code review v0.7 #4 (`tool_calls`): calls ran and none was asked about, so the script cannot stand for
    a permission request; the command says so, and how to record one."""

    async def owner(request: dict[str, Any]) -> dict[str, Any]:
        return {"decision": "allow"}

    said: list[str] = []
    fake_sdk.script("tool_calls")
    asyncio.run(record.record(
        "unasked", "Hi", factory=fake_sdk.factory, answer=owner, scripts=tmp_path / "scripts", temp=tmp_path,
        home=Path.home(), say=said.append, private=[],
    ))
    assert any(line.startswith("No call was asked about") for line in said)


def test_two_calls_asked_at_once_are_asked_one_after_the_other():
    """Code review v0.7 #5: two calls asked at once (two subagents) share one terminal; the second is shown
    only once the first is answered, so each answer goes to the call shown with it. The owner here allows
    the Bash call and denies the Write, answering whatever call was shown last."""
    shown: list[str] = []
    second_shown = threading.Event()

    def write(line: str) -> None:
        shown.append(line)
        if line.startswith("\nWrite"):
            second_shown.set()

    def read(prompt: str) -> str:
        second_shown.wait(0.5)  # without one question at a time, the Write is shown while the Bash waits
        last = next(line for line in reversed(shown) if line.startswith("\n"))
        return "a" if last.startswith("\nBash") else "d"

    requests = {
        "Bash": {"tool": "Bash", "summary": "npm test", "diff": None, "suggestions": []},
        "Write": {"tool": "Write", "summary": "notes.md", "diff": None, "suggestions": []},
    }
    answers: dict[str, dict[str, Any]] = {}

    def ask(tool: str) -> None:
        answers[tool] = record.ask_in_terminal(requests[tool], read=read, write=write)

    first = threading.Thread(target=ask, args=("Bash",))
    first.start()
    while not shown:
        time.sleep(0.01)
    second = threading.Thread(target=ask, args=("Write",))
    second.start()
    first.join(5)
    second.join(5)
    assert answers == {"Bash": {"decision": "allow"}, "Write": {"decision": "deny"}}


def test_the_terminal_shows_a_call_in_full():
    """Code review v0.7 #6: the one-line summary is cut at 120 characters; under it the terminal shows a Bash
    call's whole command, every line, and any other call without a diff as its input."""
    command = "npm test && " + "echo " + "x" * 150 + " && cat <<EOF\nsecond line\nEOF"
    shown: list[str] = []
    summary = record.summary_of("Bash", {"command": command}, Path("/p"))
    bash = {"tool": "Bash", "input": {"command": command}, "summary": summary, "diff": None,
            "suggestions": []}
    record.ask_in_terminal(bash, read=lambda prompt: "a", write=shown.append)
    assert len(bash["summary"]) <= 120 and "second line" not in bash["summary"]
    assert "  $ npm test && echo " + "x" * 150 + " && cat <<EOF" in shown
    assert "  $ second line" in shown and "  $ EOF" in shown
    shown.clear()
    fetch = {"tool": "WebFetch", "input": {"url": "https://example.com", "prompt": "Read it"}, "summary": "…",
             "diff": None, "suggestions": []}
    record.ask_in_terminal(fetch, read=lambda prompt: "a", write=shown.append)
    assert '    "url": "https://example.com",' in shown


def test_what_a_script_must_not_hold_is_the_owners():
    """Code review v0.7 #3: the login name (with `_` and `-` swapped), the home folder's name, the host name,
    the git user and the environment values that look private; never a path, a short value or a plain
    word."""
    environ = {"GH_TOKEN": "ghp_abc123def456", "API_PASSWORD": "opensesame", "PATH": "/usr/bin:/bin",
               "SHORT": "a1", "EDITOR": "codeeditor", "TMPDIR": "/var/folders/x1/T/"}
    found = record.private_texts(environ, Path("/Users/jane_doe"), login="jane_doe", host="janes-mac.local",
                                 git=[("the git user's e-mail", "jane@example.com")])
    texts = {text: what for what, text in found}
    assert {"jane_doe", "jane-doe", "janes-mac.local", "janes-mac", "jane@example.com"} <= set(texts)
    assert texts["ghp_abc123def456"] == "the value of $GH_TOKEN"
    assert texts["opensesame"] == "the value of $API_PASSWORD"
    assert not {"/usr/bin:/bin", "a1", "codeeditor", "/var/folders/x1/T/"} & set(texts)


def test_a_recording_that_holds_a_private_text_writes_nothing(fake_sdk, tmp_path):
    """Code review v0.7 #3 (`tool_calls`): a tool's output holds what the path replacement misses (here a
    text of its result, standing for the login name in an `ls -la`, and a token's value): the command names
    what it found and where, never the value, and writes nothing."""

    async def owner(request: dict[str, Any]) -> dict[str, Any]:
        return {"decision": "allow"}

    fake_sdk.script("tool_calls")
    private = [("the login name", "bad"), ("the value of $GH_TOKEN", "revision")]
    with pytest.raises(record.Refused) as refused:
        asyncio.run(record.record(
            "leaky", "Hi", factory=fake_sdk.factory, answer=owner, scripts=tmp_path / "scripts",
            temp=tmp_path, home=Path.home(), say=lambda line: None, private=private,
        ))
    message = str(refused.value)
    assert "the login name in step" in message and "the value of $GH_TOKEN in step" in message
    assert "revision" not in message
    assert list(tmp_path.iterdir()) == []  # no script, and the temporary copy is removed


def test_a_typed_answer_is_read_as_the_owners_answer():
    rule = {"type": "addRules", "rules": [{"toolName": "Bash", "ruleContent": "npm test:*"}],
            "behavior": "allow", "destination": "localSettings"}
    offered = record.suggestions_of([PermissionUpdate.from_dict(rule)])
    assert record.parse_answer(" a ", offered) == {"decision": "allow"}
    assert record.parse_answer("r1", offered) == {"decision": "allow_rule", "rule": offered[0].rule}
    assert record.parse_answer("d", offered) == {"decision": "deny"}
    assert record.parse_answer("d  Use the other test. ", offered) == {
        "decision": "deny", "note": "Use the other test."
    }
    assert [record.parse_answer(line, offered) for line in ("r2", "r0", "yes", "", "dx")] == [None] * 5

    typed, shown = iter(["maybe", "r1"]), []
    request = {"tool": "Bash", "summary": "npm test", "diff": None, "suggestions": offered}
    answer = record.ask_in_terminal(request, read=lambda prompt: next(typed), write=shown.append)
    assert answer["decision"] == "allow_rule"
    assert isinstance(record.result_of(answer, offered), PermissionResultAllow)
    assert "  r1: allow, and keep Bash(npm test:*) for .claude/settings.local.json" in shown

    def closed(prompt: str) -> str:
        raise EOFError

    denied = record.ask_in_terminal(request, read=closed, write=shown.append)
    assert denied["decision"] == "deny"
    assert isinstance(record.result_of(denied, offered), PermissionResultDeny)
