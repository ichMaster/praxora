"""The fake Agent SDK client (specification/TESTING.md §What is faked, the Agent SDK).

`FakeClient` has the public methods of the installed `claude_agent_sdk.ClaudeSDKClient`, with the same
signatures (`tests/contract/test_sdk_fake.py`), and plays a script instead of starting the `claude` CLI. It
builds every message from the SDK's own classes (`SystemMessage`, `StreamEvent`, `AssistantMessage`,
`UserMessage`, `ToolUseBlock`, `ToolResultBlock`, `RateLimitEvent`, `ResultMessage`), and calls the
tool-approval callback with the SDK's own `ToolPermissionContext` and `PermissionUpdate`, so a field the SDK
renames fails when a script is played.

A script is data, `tests/fakes/scripts/<name>.json`, loaded by name:

    {"description": "…", "connect": {"raise": "…"} or {"hold": "point"}, "turns": [[step, …], …]}

A script the owner recorded (`tests/fakes/record.py`) is `tests/fakes/scripts/recorded/<name>.json`, loaded as
`recorded/<name>`; it also holds the `prompt` it was recorded with, and each `permission` step the owner's
`answer` (a `permission_response` without its `request_id`), which a test sends back; the fake reads neither.

`connect` raises `CLIConnectionError` with its `raise`, or waits at its `hold` point while the test holds it
(Claude Code starts slowly); a cancellation ends that wait.

Each `query` plays the next turn; the last turn is played again for every later query. Every `{cwd}` in a
step's text is the session's working directory (the test's project root). A step is one of

- `{"init": {"apiKeySource": "none"}}`: the `system/init` message, its fields over the defaults;
- `{"message": "msg_01"}`: a stream event `message_start` with that message id, made unique for each query
  (`msg_01-1` for the first);
- `{"delta": "text"}`: a stream event `content_block_delta` with a text delta;
- `{"assistant": "text", "error": "rate_limit", "id": "msg_01"}`: a whole `AssistantMessage`;
- each of these three with `"parent": "toolu_0"` is the subagent's that the Agent call `parent` started;
- `{"tool_use": {"id": "toolu_1", "name": "Read", "input": {…}} or [ … ], "parent": "toolu_0"}`: an
  `AssistantMessage` with those tool-use blocks, of the subagent the Agent call `parent` started (`null`, or
  none, for the main agent);
- `{"tool_result": {"tool_use_id": "toolu_1", "content": "…" or [parts], "is_error": false} or [ … ],
  "parent": …}`: a `UserMessage` with those tool-result blocks; the result of a call the callback denied is
  the denial's message, with `is_error`, as the CLI sends it;
- `{"permission": {"tool_use_id": "toolu_1", "agent_id": "…", "suggestions": [<PermissionUpdate as the CLI
  sends it>], "tool": …, "input": …}, "wait": true}`: the CLI asks the options' `can_use_tool` about the call
  (its tool and input those of the tool-use block played with that id, unless given), in its own task as the
  SDK does; the turn waits for the result unless `wait` is false. The step first passes the point
  `permission:<tool_use_id>`, where the test may hold it. Each call is recorded (`FakeSDK.permissions()`);
  with no callback, the call is denied as the CLI denies it;
- `{"answered": "toolu_1"}`: the turn waits for the result of that call (a `permission` step with `wait`
  false);
- `{"limit": {"status": "rejected", "resets_at": 1767225600}}`: a `RateLimitEvent`;
- `{"status": {"permissionMode": "acceptEdits"}}`: a `system/status` message with those fields; a
  `permissionMode` in it becomes the client's mode, as the CLI's own change of mode does (ExitPlanMode);
- `{"result": {"is_error": false, "result": "…"}}`: the `ResultMessage` that ends the turn;
- `{"raise": "message"}`: the client raises `ClaudeSDKError` while the reply is read;
- `{"cut": true}`: the reply stops here, with no result;
- `{"hold": "point"}`: the reply waits at `point` while the test holds it (`FakeSDK.hold`), else goes on;
- `{"stall": true}`: the reply waits until the client is interrupted or disconnected.

`FakeSDK` is the factory the server takes (`create_app(sdk_client=fake.factory)`): it gives each new client
the next script of `script(...)` (`reply` when none is left), and records the options, the environment the
CLI would inherit, every query, every call of the tool-approval callback with its result (`permissions()`)
and every permission mode set (`modes()`).
"""

from __future__ import annotations

import asyncio
import json
import os
import threading
import uuid
from collections import defaultdict
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ClaudeSDKError,
    CLIConnectionError,
    PermissionResultAllow,
    PermissionResultDeny,
    PermissionUpdate,
    RateLimitEvent,
    RateLimitInfo,
    ResultMessage,
    StreamEvent,
    SystemMessage,
    TextBlock,
    ToolPermissionContext,
    ToolResultBlock,
    ToolUseBlock,
    UserMessage,
)

SCRIPTS = Path(__file__).resolve().parent / "scripts"

#: The script a client plays when the test named none.
DEFAULT = "reply"

#: The placeholder of the session's working directory in a script.
CWD = "{cwd}"

#: What the CLI tells the agent when it cannot ask: no tool-approval callback was given.
NO_CALLBACK = "canUseTool callback is not provided"

#: How often a held or stalled reply looks whether it may go on, in seconds.
POLL_S = 0.005


def load(name: str) -> dict[str, Any]:
    """The script `name` of `tests/fakes/scripts/`."""
    script = json.loads((SCRIPTS / f"{name}.json").read_text(encoding="utf-8"))
    if not isinstance(script.get("turns", []), list):
        raise ValueError(f"the script {name} has no list of turns")
    return script


def placed(value: Any, cwd: str) -> Any:
    """`value` with every `{cwd}` of its text replaced by `cwd`."""
    if isinstance(value, str):
        return value.replace(CWD, cwd)
    if isinstance(value, list):
        return [placed(item, cwd) for item in value]
    if isinstance(value, dict):
        return {key: placed(item, cwd) for key, item in value.items()}
    return value


def listed(value: Any) -> list[Any]:
    return value if isinstance(value, list) else [value]


def inherited(options: ClaudeAgentOptions) -> dict[str, str]:
    """The environment the real SDK gives the CLI: this process's own, without `CLAUDECODE`, with the
    options' `env` over it (`claude_agent_sdk/_internal/transport/subprocess_cli.py`)."""
    env = {name: value for name, value in os.environ.items() if name != "CLAUDECODE"}
    env.update(options.env or {})
    return env


class FakeSDK:
    """The test's hand on the fake clients: their scripts, their hold points and what they recorded."""

    def __init__(self) -> None:
        self.queued: list[str] = []
        self.clients: list[FakeClient] = []
        self.held: dict[str, threading.Event] = {}
        self.reached: defaultdict[str, threading.Event] = defaultdict(threading.Event)
        self.lock = threading.Lock()

    # The test's side

    def script(self, *names: str) -> None:
        """The scripts of the next clients, in order; a client after them plays `reply`."""
        for name in names:
            load(name)  # a missing or malformed script fails here, in the test
        with self.lock:
            self.queued.extend(names)

    def hold(self, point: str) -> None:
        """Hold every reply that reaches `point` until `release(point)`."""
        with self.lock:
            self.held[point] = threading.Event()
            self.reached.pop(point, None)

    def release(self, point: str | None = None) -> None:
        """Let the replies held at `point` (every point when None) go on."""
        with self.lock:
            for name in [point] if point is not None else list(self.held):
                event = self.held.pop(name, None)
                if event is not None:
                    event.set()

    def wait(self, point: str, timeout: float = 5.0) -> None:
        """Wait until a reply reaches `point`."""
        if not self.reached[point].wait(timeout):
            raise AssertionError(f"no reply reached {point!r} within {timeout} s")

    @property
    def queries(self) -> list[str]:
        return [query for client in self.clients for query in client.queries]

    @property
    def options(self) -> list[ClaudeAgentOptions]:
        return [client.options for client in self.clients]

    @property
    def env(self) -> list[dict[str, str]]:
        return [client.env for client in self.clients]

    def permissions(self) -> list[dict[str, Any]]:
        """Every call of the tool-approval callback, in order: `tool`, `input`, `tool_use_id`, `agent_id`,
        `context` (the `ToolPermissionContext` it was given) and `result` (`None` while it waits)."""
        return [record for client in self.clients for record in client.permissions]

    def modes(self) -> list[str]:
        """Every permission mode the server set with `set_permission_mode`, in order."""
        return [mode for client in self.clients for mode in client.modes]

    # The server's side

    def factory(self, options: ClaudeAgentOptions) -> FakeClient:
        with self.lock:
            name = self.queued.pop(0) if self.queued else DEFAULT
        client = FakeClient(options)
        client.sdk, client.name, client.script = self, name, load(name)
        client.env = inherited(options)
        self.clients.append(client)
        return client

    def passing(self, point: str) -> threading.Event | None:
        """`point` is reached: the event the reply waits on while the test holds it, else None."""
        with self.lock:
            self.reached[point].set()
            return self.held.get(point)


class FakeClient:
    """A client that plays its script; the public methods are `ClaudeSDKClient`'s."""

    def __init__(self, options: ClaudeAgentOptions | None = None, transport: Any | None = None) -> None:
        self.options = options or ClaudeAgentOptions()
        self.transport = transport
        self.sdk: FakeSDK | None = None
        self.name = DEFAULT
        self.script: dict[str, Any] = {"turns": []}
        self.env: dict[str, str] = {}
        self.queries: list[str] = []
        self.connected = False
        self.connects = 0
        self.disconnected = False
        self.interrupts = 0
        self.pending: list[dict[str, Any]] | None = None
        self.session_id = f"fake-session-{uuid.uuid4().hex[:8]}"
        self.model: str | None = None
        self.mode = self.options.permission_mode or "default"  # as the CLI starts in its --permission-mode
        self.modes: list[str] = []
        self.permissions: list[dict[str, Any]] = []
        self.played: dict[str, ToolUseBlock] = {}  # this query's tool-use blocks, by id
        self.asked: dict[str, asyncio.Task[Any]] = {}  # this query's callback calls, by tool-use id
        self.denied: dict[str, str] = {}  # this query's denied calls: the denial's message, by tool-use id

    async def __aenter__(self) -> FakeClient:
        await self.connect()
        return self

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> bool:
        await self.disconnect()
        return False

    async def connect(self, prompt: Any = None) -> None:
        self.connects += 1
        connect = self.script.get("connect") or {}
        if connect.get("raise"):
            raise CLIConnectionError(connect["raise"])
        if connect.get("hold") and self.sdk is not None:
            event = self.sdk.passing(connect["hold"])
            while event is not None and not event.is_set():
                await asyncio.sleep(POLL_S)
        self.connected, self.disconnected = True, False

    async def disconnect(self) -> None:
        self.connected, self.disconnected = False, True

    async def query(self, prompt: Any, session_id: str = "default") -> None:
        if not self.connected:
            raise CLIConnectionError("Not connected. Call connect() first.")
        turns = self.script.get("turns") or [[]]
        self.pending = turns[min(len(self.queries), len(turns) - 1)]
        self.queries.append(prompt)
        self.played, self.asked, self.denied = {}, {}, {}

    async def interrupt(self) -> None:
        self.interrupts += 1

    async def receive_messages(self) -> AsyncIterator[Any]:
        steps, self.pending = self.pending or [], None
        for step in steps:
            await asyncio.sleep(0)
            step = placed(step, str(self.options.cwd or ""))
            if "cut" in step:
                return
            if "raise" in step:
                raise ClaudeSDKError(step["raise"])
            if "hold" in step:
                await self.held_at(step["hold"])
                continue
            if "stall" in step:
                await self.stalled(lambda: False)
                return
            if "permission" in step:
                asked = self.ask(step["permission"])
                if step.get("wait", True):
                    await asyncio.shield(asked)
                continue
            if "answered" in step:
                if step["answered"] in self.asked:
                    await asyncio.shield(self.asked[step["answered"]])
                continue
            yield self.message(step)

    async def receive_response(self) -> AsyncIterator[Any]:
        async for message in self.receive_messages():
            yield message
            if isinstance(message, ResultMessage):
                return

    async def set_permission_mode(self, mode: str) -> None:
        self.mode = mode
        self.modes.append(mode)

    async def set_model(self, model: str | None = None) -> None:
        self.model = model

    async def rewind_files(self, user_message_id: str) -> None:
        return None

    async def reconnect_mcp_server(self, server_name: str) -> None:
        return None

    async def toggle_mcp_server(self, server_name: str, enabled: bool) -> None:
        return None

    async def stop_task(self, task_id: str) -> None:
        return None

    async def get_mcp_status(self) -> Any:
        return {"mcpServers": []}

    async def get_context_usage(self) -> Any:
        return {}

    async def get_server_info(self) -> dict[str, Any] | None:
        return {"commands": []} if self.connected else None

    # Playing the script

    def gone(self) -> bool:
        return not self.connected or self.interrupts > 0

    async def stalled(self, released: Any) -> None:
        """Wait until `released()`, or until the client is interrupted or disconnected."""
        while not released() and not self.gone():
            await asyncio.sleep(POLL_S)

    async def held_at(self, point: str) -> None:
        event = self.sdk.passing(point) if self.sdk is not None else None
        if event is not None:
            await self.stalled(event.is_set)

    def ask(self, spec: dict[str, Any]) -> asyncio.Task[Any]:
        """Ask the tool-approval callback about one call, in a task of its own as the SDK does, and record
        it. The suggestions are read from the CLI's form with the SDK's own `PermissionUpdate.from_dict`."""
        tool_use_id = spec.get("tool_use_id")
        played = self.played.get(tool_use_id) if tool_use_id else None
        record: dict[str, Any] = {
            "tool": spec.get("tool") or (played.name if played else ""),
            "input": spec["input"] if "input" in spec else (played.input if played else {}),
            "tool_use_id": tool_use_id,
            "agent_id": spec.get("agent_id"),
            "context": ToolPermissionContext(
                signal=None,
                suggestions=[PermissionUpdate.from_dict(update) for update in spec.get("suggestions") or []],
                tool_use_id=tool_use_id,
                agent_id=spec.get("agent_id"),
            ),
            "result": None,
        }
        self.permissions.append(record)
        task = asyncio.ensure_future(self.decided(record))
        if tool_use_id:
            self.asked[tool_use_id] = task
        return task

    async def decided(self, record: dict[str, Any]) -> PermissionResultAllow | PermissionResultDeny:
        """The callback's result for `record`, checked as the SDK checks it; a denial when there is no
        callback, or when the client is gone before the call is asked."""
        await self.held_at(f"permission:{record['tool_use_id']}")
        callback = self.options.can_use_tool
        if callback is None or self.gone():
            result: Any = PermissionResultDeny(message=NO_CALLBACK if callback is None else "interrupted")
        else:
            result = await callback(record["tool"], record["input"], record["context"])
        if not isinstance(result, PermissionResultAllow | PermissionResultDeny):
            raise TypeError(
                "Tool permission callback must return PermissionResult (PermissionResultAllow or "
                f"PermissionResultDeny), got {type(result)}"
            )
        record["result"] = result
        if isinstance(result, PermissionResultDeny) and record["tool_use_id"]:
            self.denied[record["tool_use_id"]] = result.message
        return result

    def message(self, step: dict[str, Any]) -> Any:
        if "init" in step:
            data = {
                "type": "system",
                "subtype": "init",
                "uuid": str(uuid.uuid4()),
                "session_id": self.session_id,
                "apiKeySource": "none",
                "claude_code_version": "0.0.0-fake",
                "cwd": str(self.options.cwd or ""),
                "tools": [],
                "mcp_servers": [],
                "model": "fake-model",
                "permissionMode": self.mode,
                "slash_commands": [],
                "output_style": "default",
                "skills": [],
                "plugins": [],
                **step["init"],
            }
            self.session_id = data["session_id"]
            return SystemMessage(subtype="init", data=data)
        if "status" in step:
            data = {"type": "system", "subtype": "status", "uuid": str(uuid.uuid4()),
                    "session_id": self.session_id, **step["status"]}
            if isinstance(data.get("permissionMode"), str):
                self.mode = data["permissionMode"]
            return SystemMessage(subtype="status", data=data)
        if "message" in step:
            started = {"id": self.mid(step["message"]), "type": "message", "role": "assistant", "content": []}
            return self.event({"type": "message_start", "message": started}, step.get("parent"))
        if "delta" in step:
            delta = {"type": "text_delta", "text": step["delta"]}
            return self.event({"type": "content_block_delta", "index": 0, "delta": delta}, step.get("parent"))
        if "assistant" in step:
            return AssistantMessage(
                content=[TextBlock(text=step["assistant"])],
                model="fake-model",
                parent_tool_use_id=step.get("parent"),
                error=step.get("error"),
                message_id=self.mid(step["id"]) if step.get("id") else None,
                session_id=self.session_id,
                uuid=str(uuid.uuid4()),
            )
        if "tool_use" in step:
            blocks = [
                ToolUseBlock(id=block["id"], name=block["name"], input=block.get("input", {}))
                for block in listed(step["tool_use"])
            ]
            self.played.update({block.id: block for block in blocks})
            return AssistantMessage(
                content=list(blocks),
                model="fake-model",
                parent_tool_use_id=step.get("parent"),
                message_id=self.mid(step["id"]) if step.get("id") else None,
                session_id=self.session_id,
                uuid=str(uuid.uuid4()),
            )
        if "tool_result" in step:
            results = []
            for block in listed(step["tool_result"]):
                denied = self.denied.get(block["tool_use_id"])
                results.append(ToolResultBlock(
                    tool_use_id=block["tool_use_id"],
                    content=denied if denied is not None else block.get("content"),
                    is_error=True if denied is not None else block.get("is_error", False),
                ))
            parent = step.get("parent")
            return UserMessage(content=list(results), uuid=str(uuid.uuid4()), parent_tool_use_id=parent)
        if "limit" in step:
            info = RateLimitInfo(rate_limit_type="five_hour", raw=dict(step["limit"]), **step["limit"])
            return RateLimitEvent(rate_limit_info=info, uuid=str(uuid.uuid4()), session_id=self.session_id)
        if "result" in step:
            fields = {"subtype": "success", "is_error": False, "result": None, **step["result"]}
            return ResultMessage(
                duration_ms=1,
                duration_api_ms=1,
                num_turns=1,
                session_id=self.session_id,
                uuid=str(uuid.uuid4()),
                **fields,
            )
        raise ValueError(f"the script {self.name} has a step the fake does not know: {step}")

    def mid(self, name: str) -> str:
        """A message id of the script, made unique for each query it answers."""
        return f"{name}-{len(self.queries)}"

    def event(self, event: dict[str, Any], parent: str | None = None) -> StreamEvent:
        return StreamEvent(
            uuid=str(uuid.uuid4()), session_id=self.session_id, event=event, parent_tool_use_id=parent
        )
