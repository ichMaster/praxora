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
"""

from __future__ import annotations

import asyncio
import inspect
import json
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
    ToolPermissionContext,
    ToolResultBlock,
    UserMessage,
)
from claude_agent_sdk.types import PermissionRuleValue

from tests.fakes import sdk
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
