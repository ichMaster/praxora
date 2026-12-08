"""The chat: one Agent SDK session for the open project, behind `WS /ws/chat` (ARCHITECTURE.md §Chat;
CONTRACTS.md §The chat socket, v0.6).

- **The session** (`Chat`) belongs to the server, not to a socket (D-010). It keeps every message of the
  session in memory, in order, and sends them again to a page that connects: `session` first, then the
  messages so far, then the running turn's messages as they come. A new connection replaces the old one,
  which the server closes with `REPLACED` (4000).
- **The client** comes from a factory the server takes as a parameter (`ClientFactory`), called with
  the session's options (`session_options`): the project root as the working directory, the project and
  user setting sources, partial messages on. It is connected at the first prompt and stays connected between
  turns; after a failure that may have broken it, the next prompt connects a new one.
- **The subscription, never an API key.** The CLI inherits Praxora's own environment, to which the SDK can
  only add (`ClaudeAgentOptions.env`), so `clear_credentials` removes every `ANTHROPIC_*` and
  `CLAUDE_CODE_USE_*` variable from Praxora's process before each client is made; Praxora itself never
  reads them. A settings file of the loaded sources may still set them in its `env`, which the CLI applies
  itself, or an `apiKeyHelper`: before each turn `settings_refusal` reads those files and refuses the prompt
  (`not_subscription`) before any CLI starts. The CLI sends `system/init` at the start of a turn: the server
  reads it before it forwards any text of that turn, and an `apiKeySource` other than `none` stops the
  session (`not_subscription`) for good. The first `system/init` of each connected client must come within
  `init_wait` seconds of the prompt.
- **Tool calls** are not forwarded in v0.6, and the session has no tool-approval callback yet (v0.7): the CLI
  runs in its `default` permission mode, where a tool that needs approval is refused.

The mapping from the SDK's messages to the socket's (`text_delta_of`, `limit_message`, `result_error`) is
pure.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import os
from collections.abc import Callable, Iterable, Mapping, MutableMapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    RateLimitEvent,
    RateLimitInfo,
    ResultMessage,
    StreamEvent,
    SystemMessage,
    TextBlock,
)
from fastapi import FastAPI, WebSocket

from app.server import limits
from app.server.auth import SUBPROTOCOL
from app.server.errors import ApiError
from app.server.projects import Opened

#: The close code of a chat connection another page replaced (CONTRACTS.md §The chat socket).
REPLACED = 4000
#: The close code of a chat connection when the server stops.
GOING_AWAY = 1001

#: The variables the CLI must never inherit: an API key, another endpoint, another provider.
CREDENTIAL_PREFIXES = ("ANTHROPIC_", "CLAUDE_CODE_USE_")

#: The setting sources the session loads (ARCHITECTURE.md §Contracts, the Agent SDK session options).
SETTING_SOURCES = ["project", "user"]

#: The permission mode `session` reports: the CLI's default until v0.7 brings the four modes.
MODE = "default"

#: How long the first `system/init` of a connected client may take, in seconds.
INIT_WAIT_S = 30.0

#: How long `interrupt` and `disconnect` may take when the server stops a client.
STOP_WAIT_S = 5.0

#: The message types a page may send in v0.6.
FROM_PAGE = ("prompt",)


class Client(Protocol):
    """What the chat uses of `claude_agent_sdk.ClaudeSDKClient`."""

    async def connect(self, prompt: Any = None) -> None: ...
    async def query(self, prompt: Any, session_id: str = "default") -> None: ...
    def receive_response(self) -> Any: ...
    async def interrupt(self) -> None: ...
    async def disconnect(self) -> None: ...


ClientFactory = Callable[[ClaudeAgentOptions], Client]


def real_client(options: ClaudeAgentOptions) -> Client:
    """The real client: `ClaudeSDKClient`, which starts the `claude` CLI when it connects."""
    from claude_agent_sdk import ClaudeSDKClient

    return ClaudeSDKClient(options)


# ── The decisions, over plain data ─────────────────────────────────────────────────────────────────────


def is_credential(name: str) -> bool:
    return name.upper().startswith(CREDENTIAL_PREFIXES)


def clear_credentials(environ: MutableMapping[str, str]) -> list[str]:
    """Remove every `ANTHROPIC_*` and `CLAUDE_CODE_USE_*` variable from `environ`; return their names (never
    their values)."""
    names = [name for name in list(environ) if is_credential(name)]
    for name in names:
        environ.pop(name, None)
    return names


def settings_files(root: Path, home: Path, environ: Mapping[str, str]) -> list[tuple[str, Path]]:
    """The settings files of the loaded sources, each with the name the owner knows it by: the project's
    `.claude/settings.json`, and the owner's own in `CLAUDE_CONFIG_DIR`, else `~/.claude`."""
    configured = environ.get("CLAUDE_CONFIG_DIR")
    user = Path(configured) / "settings.json" if configured else home / ".claude" / "settings.json"
    shown = str(user) if configured else "~/.claude/settings.json"
    return [(".claude/settings.json", root / ".claude" / "settings.json"), (shown, user)]


def settings_refusal(files: Iterable[tuple[str, Path]]) -> str | None:
    """The `not_subscription` message for the first settings file that sets an `apiKeyHelper`, or an
    `ANTHROPIC_*` or `CLAUDE_CODE_USE_*` variable in its `env` (the CLI applies a settings file's `env`
    itself, after the server cleared its own environment), naming the file and the keys, never a value; None
    when none does. It fails closed: a file that is there and not empty but is not a JSON object the server
    can read (comments, a trailing comma, bytes that are not UTF-8) is refused too, since the CLI's own
    parser may still apply it. A missing or empty file, or one the server's user cannot open, which the CLI,
    run as the same user, cannot open either, is skipped; a byte order mark is allowed."""
    for shown, path in files:
        try:
            raw = path.read_bytes()
        except OSError:
            continue
        try:
            text = raw.decode("utf-8-sig")
            data = json.loads(text) if text.strip() else {}
        except ValueError:
            data = None
        if not isinstance(data, dict):
            return (
                f"{shown} is not a JSON object Praxora can read, so it cannot check that the file keeps this "
                "session on your Claude subscription, and did not send the message. Fix that file and send "
                "the message again."
            )
        keys = ["apiKeyHelper"] if data.get("apiKeyHelper") else []
        env = data.get("env")
        if isinstance(env, dict):
            keys += sorted(name for name in env if isinstance(name, str) and is_credential(name))
        if keys:
            return (
                f"{shown} sets {', '.join(keys)}, which would take this session off your Claude "
                "subscription, so Praxora did not send the message. Remove it from that file and send the "
                "message again."
            )
    return None


def session_options(root: Path, *, resume: str | None = None) -> ClaudeAgentOptions:
    """The session's options: the project root, the project and user setting sources, partial messages, the
    `default` permission mode, no credential in `env`; `resume` continues a session after its client was
    replaced. The mode is passed to the CLI as `--permission-mode`, which overrides a `defaultMode` of the
    loaded settings, so the session runs in the mode `session` reports."""
    return ClaudeAgentOptions(
        cwd=str(root),
        setting_sources=list(SETTING_SOURCES),
        include_partial_messages=True,
        permission_mode=MODE,
        env={},
        resume=resume,
    )


def timestamp(now: datetime) -> str:
    """The contract's time: ISO 8601 in UTC, milliseconds, a `Z`."""
    return now.astimezone(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def text_delta_of(message: StreamEvent, current: dict[str | None, str]) -> dict[str, Any] | None:
    """The `text_delta` a stream event carries, or None. `current` keeps the id of the message each agent is
    writing (`message_start`), by its `parent_tool_use_id`."""
    event = message.event if isinstance(message.event, dict) else {}
    parent = message.parent_tool_use_id
    kind = event.get("type")
    if kind == "message_start":
        started = event.get("message")
        if isinstance(started, dict) and isinstance(started.get("id"), str):
            current[parent] = started["id"]
        return None
    if kind != "content_block_delta":
        return None
    delta = event.get("delta")
    if not isinstance(delta, dict) or delta.get("type") != "text_delta":
        return None
    text = delta.get("text")
    if not isinstance(text, str) or not text:
        return None
    return {
        "type": "text_delta",
        "message_id": current.get(parent) or message.uuid,
        "text": text,
        "parent_tool_use_id": parent,
    }


def assistant_text(message: AssistantMessage) -> str:
    return "".join(block.text for block in message.content if isinstance(block, TextBlock))


def limit_message(info: RateLimitInfo) -> str:
    """The words for a usage limit that is reached."""
    text = "The usage limit of your Claude subscription is reached"
    if isinstance(info.resets_at, int | float):
        at = datetime.fromtimestamp(info.resets_at, UTC).strftime("%Y-%m-%d %H:%M UTC")
        return f"{text}; it resets at {at}."
    return f"{text}."


def result_error(result: ResultMessage, *, limit: str | None = None, assistant: str | None = None) -> str:
    """The `sdk_failed` message of a result with an error: the CLI's own words when it gave some."""
    if isinstance(result.result, str) and result.result.strip():
        return result.result.strip()
    if result.errors:
        return "; ".join(str(error) for error in result.errors)
    if assistant:
        return assistant
    if limit:
        return limit
    return f"Claude's reply ended with an error ({result.subtype})."


def subscription_refusal(init: object) -> str | None:
    """The `not_subscription` message for a `system/init` whose `apiKeySource` is not `none` (a missing one
    included), or None when the session runs on the subscription."""
    source = init.get("apiKeySource") if isinstance(init, dict) else None
    return None if source == "none" else not_subscription(source)


def not_subscription(source: object) -> str:
    named = source if isinstance(source, str) and source else "an unknown source"
    return (
        f"This session signs in with {named}, not your Claude subscription, so Praxora stopped it. Sign "
        "in to Claude Code with /login on your subscription, and remove any API key setting (apiKeyHelper)."
    )


def sdk_failed(error: BaseException | str) -> dict[str, Any]:
    text = str(error).strip() if not isinstance(error, str) else error
    return error_message("sdk_failed", f"The Agent SDK failed: {text}" if text else "The Agent SDK failed.")


def shown_whole(message_id: str, text: str) -> dict[str, Any]:
    """A reply the CLI did not stream, as one `text_delta` of the main agent."""
    return {"type": "text_delta", "message_id": message_id, "text": text, "parent_tool_use_id": None}


def error_message(code: str, message: str) -> dict[str, Any]:
    return {"type": "error", "code": code, "message": message}


def parse_frame(text: str | bytes | None) -> dict[str, Any]:
    """A message from the page: `too_large` over the size limit, before it is parsed; `bad_request` unless it
    is a JSON object with a known `type` and that type's fields."""
    raw = text.encode("utf-8") if isinstance(text, str) else (text or b"")
    if limits.over(len(raw)):
        raise limits.too_large("A chat message")
    if not isinstance(text, str):
        raise ApiError("bad_request", "A chat message is one JSON object in a text frame.")
    try:
        frame = json.loads(text)
    except ValueError as error:
        raise ApiError("bad_request", "A chat message is one JSON object, with a type.") from error
    if not isinstance(frame, dict):
        raise ApiError("bad_request", "A chat message is one JSON object, with a type.")
    kind = frame.get("type")
    if kind not in FROM_PAGE:
        raise ApiError("bad_request", f"The chat does not take a message of type {kind!r}.")
    prompt = frame.get("text")
    if not isinstance(prompt, str) or not prompt.strip():
        raise ApiError("bad_request", "A prompt needs its text.")
    return frame


# ── The session ──────────────────────────────────────────────────────────────────────────────────────


class Stop(Exception):
    """The turn ends with `message`, an `error`; `drop` when the client may be broken."""

    def __init__(self, message: dict[str, Any], *, drop: bool = True) -> None:
        super().__init__(message["message"])
        self.message = message
        self.drop = drop


@dataclass(eq=False)
class Connection:
    """One page's chat socket: what the server sends it goes through `outbox`, in order, from one sender."""

    socket: WebSocket
    outbox: asyncio.Queue[dict[str, Any] | int] = field(default_factory=asyncio.Queue)

    def put(self, message: dict[str, Any]) -> None:
        self.outbox.put_nowait(message)

    def close(self, code: int) -> None:
        self.outbox.put_nowait(code)

    async def pump(self) -> None:
        """Send the outbox to the socket until a close code comes out of it, or the socket is gone."""
        while True:
            item = await self.outbox.get()
            if isinstance(item, int):
                with contextlib.suppress(Exception):
                    await self.socket.close(code=item, reason="replaced" if item == REPLACED else "")
                return
            try:
                await self.socket.send_text(json.dumps(item))
            except Exception:  # the page went away; the session keeps its messages for the next one
                return


class Chat:
    """The session of one open project, and the page connected to it."""

    def __init__(
        self,
        root: Path,
        factory: ClientFactory,
        *,
        init_wait: float = INIT_WAIT_S,
        home: Path | None = None,
        now: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self.root = root
        self.factory = factory
        self.init_wait = init_wait
        self.home = home if home is not None else Path.home()
        self.now = now
        self.loop = asyncio.get_running_loop()
        self.messages: list[dict[str, Any]] = []
        self.connection: Connection | None = None
        self.client: Client | None = None
        self.verified = False  # the connected client's `system/init` reported `apiKeySource == "none"`
        self.session_id: str | None = None
        self.turn: asyncio.Task[None] | None = None
        self.refused: str | None = None  # the session is stopped for good: `not_subscription`

    # The page

    def state(self) -> dict[str, Any]:
        return {
            "type": "session",
            "session_id": self.session_id,
            "mode": MODE,
            "turn_running": self.turn is not None,
        }

    def attach(self, socket: WebSocket) -> Connection:
        """Connect a page: it gets `session`, then the messages so far, then what comes. The copy and the
        subscription happen together, with no await between them, so no message is lost or sent twice."""
        connection = Connection(socket)
        connection.put(self.state())
        for message in self.messages:
            connection.put(message)
        old, self.connection = self.connection, connection
        if old is not None:
            old.close(REPLACED)
        return connection

    def detach(self, connection: Connection) -> None:
        if self.connection is connection:
            self.connection = None

    def publish(self, message: dict[str, Any], *, keep: bool = True) -> None:
        """Send `message` to the connected page; keep it for the next page unless `keep` is false."""
        if keep:
            self.messages.append(message)
        if self.connection is not None:
            self.connection.put(message)

    def changed(self) -> None:
        """The session's id or its turn state changed: tell the page."""
        self.publish(self.state(), keep=False)

    async def receive(self, connection: Connection, text: str | bytes | None) -> None:
        """One message from the page."""
        try:
            frame = parse_frame(text)
        except ApiError as refusal:
            connection.put(error_message(refusal.code, refusal.message))
            return
        self.prompt(connection, frame["text"])

    def prompt(self, connection: Connection, text: str) -> None:
        if self.refused is not None:
            connection.put(error_message("not_subscription", self.refused))
            return
        if self.turn is not None:
            connection.put(error_message("turn_running", "Claude is still replying; wait for it to end."))
            return
        self.publish({"type": "user_prompt", "text": text, "ts": timestamp(self.now())})
        self.turn = asyncio.create_task(self.run_turn(text))
        self.changed()

    # The turn

    async def run_turn(self, text: str) -> None:
        try:
            refusal = settings_refusal(settings_files(self.root, self.home, os.environ))
            if refusal is not None:
                raise Stop(error_message("not_subscription", refusal))
            client = await self.connected()
            await client.query(text)
            await self.stream(client)
        except Stop as stop:
            self.publish(stop.message)
            if stop.drop:
                await self.stop_client()
        except asyncio.CancelledError:
            await self.stop_client()
            raise
        except Exception as error:  # the client raised: an SDK failure, never the server's
            self.publish(sdk_failed(error))
            await self.stop_client()
        finally:
            self.turn = None
            self.changed()

    async def connected(self) -> Client:
        """The connected client, connecting a new one if there is none."""
        if self.client is not None:
            return self.client
        clear_credentials(os.environ)
        client = self.factory(session_options(self.root, resume=self.session_id))
        try:
            await client.connect()
        except asyncio.CancelledError:
            # The turn ends (the server stops) while Claude Code starts: `self.client` is not set yet, so
            # `stop_client` would not see the started process; stop it here before the cancellation goes on.
            with contextlib.suppress(Exception):
                await asyncio.shield(asyncio.wait_for(client.disconnect(), STOP_WAIT_S))
            raise
        except Exception as error:
            with contextlib.suppress(Exception):
                await asyncio.wait_for(client.disconnect(), STOP_WAIT_S)
            raise Stop(sdk_failed(f"Claude Code could not start: {error}"), drop=False) from error
        self.client, self.verified = client, False
        return client

    async def stream(self, client: Client) -> None:
        """Forward one turn's reply; raise `Stop` when it ends with an error."""
        loop = asyncio.get_running_loop()
        deadline = loop.time() + self.init_wait
        replies = aiter(client.receive_response())
        current: dict[str | None, str] = {}
        held: list[Any] = []
        turn = Turn()
        try:
            while True:
                try:
                    if self.verified:
                        message = await anext(replies)
                    else:
                        message = await asyncio.wait_for(anext(replies), max(0.0, deadline - loop.time()))
                except StopAsyncIteration:
                    break
                except TimeoutError as error:
                    raise Stop(sdk_failed("Claude Code did not report its session in time.")) from error
                if isinstance(message, SystemMessage) and message.subtype == "init":
                    self.check_init(message.data)
                    for earlier in held:
                        self.forward(earlier, current, turn)
                    held.clear()
                    if turn.result is not None:
                        break
                    continue
                if not self.verified:
                    held.append(message)  # no text before the session is known to run on the subscription
                    continue
                self.forward(message, current, turn)
                if turn.result is not None:
                    break
        finally:
            with contextlib.suppress(Exception):
                await replies.aclose()  # type: ignore[attr-defined]
        self.finish(turn)

    def check_init(self, data: dict[str, Any]) -> None:
        refusal = subscription_refusal(data)
        if refusal is not None:
            self.refused = refusal
            raise Stop(error_message("not_subscription", refusal))
        session_id = data.get("session_id")
        self.verified = True
        if isinstance(session_id, str) and session_id and session_id != self.session_id:
            self.session_id = session_id
            self.changed()

    def forward(self, message: Any, current: dict[str | None, str], turn: Turn) -> None:
        """Forward what `message` shows, and note what ends the turn."""
        if isinstance(message, StreamEvent):
            delta = text_delta_of(message, current)
            if delta is not None:
                self.publish(delta)
                turn.shown.add(delta["message_id"])
        elif isinstance(message, AssistantMessage):
            text = assistant_text(message)
            if message.error is not None:
                turn.assistant_error = text or message.error
            elif text and message.parent_tool_use_id is None and not self.streamed(message, turn):
                # A reply the CLI did not stream (a local command): shown whole.
                message_id = message.message_id or message.uuid or "reply"
                self.publish(shown_whole(message_id, text))
                turn.shown.add(message_id)
        elif isinstance(message, RateLimitEvent):
            if message.rate_limit_info.status == "rejected":
                turn.limit = limit_message(message.rate_limit_info)
        elif isinstance(message, ResultMessage):
            turn.result = message

    @staticmethod
    def streamed(message: AssistantMessage, turn: Turn) -> bool:
        if message.message_id is not None:
            return message.message_id in turn.shown
        return bool(turn.shown)

    def finish(self, turn: Turn) -> None:
        result = turn.result
        if result is None:
            raise Stop(sdk_failed(turn.limit or "Claude's reply stopped before it ended."))
        if isinstance(result.session_id, str) and result.session_id and result.session_id != self.session_id:
            self.session_id = result.session_id
        if result.is_error:
            words = result_error(result, limit=turn.limit, assistant=turn.assistant_error)
            message = error_message("sdk_failed", words) if turn.limit else sdk_failed(words)
            raise Stop(message, drop=False)
        if not turn.shown and isinstance(result.result, str) and result.result.strip():
            self.publish(shown_whole(result.uuid or "result", result.result))
        self.publish({"type": "turn_end", "session_id": self.session_id})

    async def stop_client(self) -> None:
        """Interrupt and disconnect the client, if any; the next prompt connects a new one."""
        client, self.client, self.verified = self.client, None, False
        if client is None:
            return
        with contextlib.suppress(Exception):
            await asyncio.wait_for(client.interrupt(), STOP_WAIT_S)
        with contextlib.suppress(Exception):
            await asyncio.wait_for(client.disconnect(), STOP_WAIT_S)

    async def close(self) -> None:
        """The server stops: end the turn, disconnect the client, close the page's socket."""
        turn, self.turn = self.turn, None
        if turn is not None:
            turn.cancel()
            with contextlib.suppress(BaseException):
                await turn
        await self.stop_client()
        if self.connection is not None:
            self.connection.close(GOING_AWAY)
            self.connection = None


@dataclass
class Turn:
    """What one turn has shown and how it ended."""

    shown: set[str] = field(default_factory=set)
    result: ResultMessage | None = None
    limit: str | None = None
    assistant_error: str | None = None


class Chats:
    """The chat of the open project: made at its first socket, closed when the server stops."""

    def __init__(
        self, factory: ClientFactory, *, init_wait: float = INIT_WAIT_S, home: Path | None = None
    ) -> None:
        self.factory = factory
        self.init_wait = init_wait
        self.home = home
        self.chat: Chat | None = None

    def get(self, root: Path) -> Chat:
        if self.chat is None or self.chat.root != root:
            self.chat = Chat(root, self.factory, init_wait=self.init_wait, home=self.home)
        return self.chat

    async def close(self) -> None:
        chat, self.chat = self.chat, None
        if chat is None:
            return
        if chat.loop is asyncio.get_running_loop():
            await chat.close()
        elif chat.loop.is_running():
            # The chat runs on another event loop (a second test client of the same application).
            await asyncio.wrap_future(asyncio.run_coroutine_threadsafe(chat.close(), chat.loop))


def add_routes(app: FastAPI, opened: Opened, chats: Chats) -> None:
    """Add `WS /ws/chat` to `app` itself, where the access table's check sees it. The token and the origin are
    checked before (`auth.Guard`), and a socket before a project is open never reaches it (`NoProject`)."""

    @app.websocket("/ws/chat")
    async def chat_socket(socket: WebSocket) -> None:
        root = opened.root
        if root is None:  # `NoProject` answers first; kept for a server built without it
            await socket.close(code=1008)
            return
        await socket.accept(subprotocol=SUBPROTOCOL)
        chat = chats.get(root)
        connection = chat.attach(socket)
        sender = asyncio.create_task(connection.pump())
        try:
            while not sender.done():
                received = asyncio.ensure_future(socket.receive())
                done, _ = await asyncio.wait({received, sender}, return_when=asyncio.FIRST_COMPLETED)
                if received not in done:
                    received.cancel()
                    break
                message = received.result()
                if message["type"] == "websocket.disconnect":
                    break
                text = message.get("text")
                await chat.receive(connection, text if text is not None else message.get("bytes"))
        finally:
            chat.detach(connection)
            sender.cancel()
