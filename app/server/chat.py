"""The chat: one Agent SDK session for the open project, behind `WS /ws/chat` (ARCHITECTURE.md §Chat;
CONTRACTS.md §The chat socket, v0.6).

- **The session** (`Chat`) belongs to the server, not to a socket (D-010). It keeps every message of the
  session in memory, in order, and sends them again to a page that connects: `session` first, then the
  messages so far, then the running turn's messages as they come. A new connection replaces the old one,
  which the server closes with `REPLACED` (4000).
- **The client** comes from a factory the server takes as a parameter (`ClientFactory`), called with
  the session's options (`session_options`): the project root as the working directory, the setting sources,
  partial messages on. It is connected at the first prompt and stays connected between turns; after a failure
  that may have broken it, or a change of the project's trust, the next prompt connects a new one.
- **The trust step** (code review v0.6 #1, D-067). The CLI runs headless, which skips Claude Code's own
  workspace-trust prompt, so the server asks instead. A project whose `.claude/` or `.mcp.json` holds
  something (`project_settings`: hooks, MCP servers, allow rules, `env` keys, plugins, helper commands,
  skills, agents, slash commands, other files and keys) loads its own setting source only once the owner
  trusts it; until then the session loads the user source alone, and `session` says `trusted: false` with
  what trusting would load. The page's `trust` message adds the project's root to `trusted_projects` of
  `~/.praxora/settings.json`. A project with only its `CLAUDE.md` loads its source at once: there is nothing
  to trust.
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
import hashlib
import json
import os
import stat
from collections.abc import Callable, Iterable, Mapping, MutableMapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

import yaml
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

from app.server import limits, settings
from app.server.access import Access
from app.server.auth import SUBPROTOCOL
from app.server.errors import ApiError
from app.server.projects import Opened

#: The close code of a chat connection another page replaced (CONTRACTS.md §The chat socket).
REPLACED = 4000
#: The close code of a chat connection when the server stops.
GOING_AWAY = 1001

#: The variables the CLI must never inherit: an API key, another endpoint, another provider.
CREDENTIAL_PREFIXES = ("ANTHROPIC_", "CLAUDE_CODE_USE_")

#: The setting sources the session loads (ARCHITECTURE.md §Contracts, the Agent SDK session options): the
#: project's and the owner's, or the owner's alone while the project's own settings are not trusted.
SETTING_SOURCES = ["project", "user"]
UNTRUSTED_SOURCES = ["user"]

#: The access table's name of the chat, which writes the trust into `~/.praxora/settings.json`.
ROUTE = "WS /ws/chat"

#: The keys of a settings file whose value is a command the CLI runs itself.
HELPER_KEYS = ("apiKeyHelper", "awsAuthRefresh", "awsCredentialExport", "otelHeadersHelper", "statusLine")

#: What `project_settings` names, in the order the page shows it.
SUMMARY_KEYS = (
    "hooks", "mcp_servers", "allow", "env", "plugins", "commands", "skills", "agents", "slash_commands",
    "files", "other", "unreadable",
)

#: The most files of `.claude/` that `project_settings` reads and names; past it, one line says how many more.
FILES_MAX = 200

#: The most of a skill's, an agent's or a command's file `project_settings` reads for its frontmatter.
HEAD_MAX = 64 * 1024

#: The largest settings file the server reads; a larger one cannot be read (`json_file`), and fails closed.
SETTINGS_MAX = 1 << 20

#: The frontmatter keys `frontmatter_notes` does not show: they grant and run nothing.
PLAIN_KEYS = ("name", "description")

#: The line breaks Python knows besides `\n` and `\r`, which YAML 1.2 and the CLI do not: a frontmatter that
#: holds one cannot be read the same way, so it fails closed.
OTHER_BREAKS = ("\x0b", "\x0c", "\x1c", "\x1d", "\x1e", "\x85", "\u2028", "\u2029")

#: The most mappings a frontmatter's merge keys (`<<`) bring in before it cannot be read.
MERGES_MAX = 64
MERGE_TAG = "tag:yaml.org,2002:merge"

#: The longest line `project_settings` shows of a command, in characters.
SHOWN_MAX = 200

#: The permission mode `session` reports: the CLI's default until v0.7 brings the four modes.
MODE = "default"

#: How long the first `system/init` of a connected client may take, in seconds.
INIT_WAIT_S = 30.0

#: How long `interrupt` and `disconnect` may take when the server stops a client.
STOP_WAIT_S = 5.0

#: The message types a page may send in v0.6.
FROM_PAGE = ("prompt", "trust")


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


def settings_files(
    root: Path, home: Path, environ: Mapping[str, str], *, project: bool = True
) -> list[tuple[str, Path]]:
    """The settings files of the loaded sources, each with the name the owner knows it by: the project's
    `.claude/settings.json` when its source loads (`project`), and the owner's own in `CLAUDE_CONFIG_DIR`,
    else `~/.claude`."""
    configured = environ.get("CLAUDE_CONFIG_DIR")
    user = Path(configured) / "settings.json" if configured else home / ".claude" / "settings.json"
    shown = str(user) if configured else "~/.claude/settings.json"
    files = [(".claude/settings.json", root / ".claude" / "settings.json")] if project else []
    return [*files, (shown, user)]


class NotRegular(Exception):
    """A path that is not a regular file: a folder, a FIFO, a socket, a device. It is never read, since a read
    may never end (a FIFO, `/dev/zero` behind a link)."""


def read_regular(path: Path, limit: int) -> tuple[bytes, bool]:
    """The first `limit` bytes of the regular file at `path`, following a link, and whether it holds more.
    `OSError` when it cannot be opened; `NotRegular` when it is not a regular file, which is opened without
    blocking and never read."""
    descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0))
    with open(descriptor, "rb") as stream:
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            raise NotRegular(str(path))
        data = stream.read(limit + 1)
    return data[:limit], len(data) > limit


def json_file(path: Path) -> tuple[bool, Any]:
    """Whether the file at `path` holds anything, and its JSON (None when it cannot be read as JSON). A
    missing or empty file, or one the server's user cannot open, which the CLI, run as the same user, cannot
    open either, holds nothing; a byte order mark is allowed. A path that is not a regular file, or a file
    over `SETTINGS_MAX`, holds something that cannot be read: it fails closed."""
    try:
        raw, more = read_regular(path, SETTINGS_MAX)
    except NotRegular:
        return True, None
    except OSError:
        return False, None
    if more:
        return True, None
    try:
        text = raw.decode("utf-8-sig")
    except ValueError:
        return True, None
    if not text.strip():
        return False, None
    try:
        return True, json.loads(text)
    except (ValueError, RecursionError):  # nesting deeper than the parser goes cannot be read either
        return True, None


def settings_refusal(files: Iterable[tuple[str, Path]]) -> str | None:
    """The `not_subscription` message for the first settings file that sets an `apiKeyHelper`, or an
    `ANTHROPIC_*` or `CLAUDE_CODE_USE_*` variable in its `env` (the CLI applies a settings file's `env`
    itself, after the server cleared its own environment), naming the file and the keys, never a value; None
    when none does. It fails closed: a file that is there and not empty but is not a JSON object the server
    can read (comments, a trailing comma, bytes that are not UTF-8) is refused too, since the CLI's own
    parser may still apply it. A file that holds nothing (`json_file`) is skipped."""
    for shown, path in files:
        present, data = json_file(path)
        if not present:
            continue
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


def short(text: str) -> str:
    """`text` on one line, at most `SHOWN_MAX` characters."""
    line = " ".join(text.split())
    return line if len(line) <= SHOWN_MAX else line[: SHOWN_MAX - 1] + "…"


def command_of(value: Any) -> str:
    """The command a hook, a helper or an MCP server runs, as the page shows it."""
    if isinstance(value, str):
        return short(value)
    if isinstance(value, dict):
        if isinstance(value.get("command"), str):
            args = value.get("args")
            words = [value["command"]]
            if isinstance(args, list):
                words += [arg for arg in args if isinstance(arg, str)]
            return short(" ".join(words))
        if isinstance(value.get("url"), str):
            return short(value["url"])
    return short(json.dumps(value, ensure_ascii=False, default=str))


def project_settings(root: Path) -> dict[str, list[str]] | None:
    """What the project's own setting source would add to the session, by `SUMMARY_KEYS`: each hook as
    `<event>: <command>`, each MCP server of `.mcp.json` as `<name>: <command or url>`, the allow rules, the
    `env` keys (never a value), the enabled plugins, each helper command as `<key>: <command>`, every skill,
    agent and slash command of `.claude/` with what it grants or runs, every other file there, the other
    keys, and the files it cannot read. None when `.claude/` and `.mcp.json` hold nothing to name (a project
    with only its `CLAUDE.md`): such a project has nothing to trust."""
    found: dict[str, list[str]] = {key: [] for key in SUMMARY_KEYS}
    present, data = json_file(root / ".claude" / "settings.json")
    if present and not isinstance(data, dict):
        found["unreadable"].append(".claude/settings.json")
    elif present:
        for key, value in data.items():
            if key == "$schema":
                continue
            if key == "hooks":
                events = value.items() if isinstance(value, dict) else [("hooks", value)]
                for event, groups in events:
                    commands = [
                        command_of(hook)
                        for group in (groups if isinstance(groups, list) else [groups])
                        for hook in (group.get("hooks") if isinstance(group, dict) else None) or [group]
                    ]
                    found["hooks"] += [f"{event}: {command}" for command in commands]
            elif key == "permissions" and isinstance(value, dict):
                allow = value.get("allow")
                found["allow"] += [short(str(rule)) for rule in allow] if isinstance(allow, list) else []
                found["other"] += [f"permissions.{name}" for name in value if name != "allow"]
            elif key == "env" and isinstance(value, dict):
                found["env"] += sorted(str(name) for name in value)
            elif key == "enabledPlugins" and isinstance(value, dict):
                found["plugins"] += sorted(str(name) for name, on in value.items() if on)
            elif key in HELPER_KEYS:
                found["commands"].append(f"{key}: {command_of(value)}")
            elif key == "mcpServers" and isinstance(value, dict):
                found["mcp_servers"] += [f"{name}: {command_of(spec)}" for name, spec in value.items()]
            else:
                found["other"].append(short(str(key)))
    present, data = json_file(root / ".mcp.json")
    servers = data.get("mcpServers") if isinstance(data, dict) else None
    if present and not isinstance(servers, dict):
        found["unreadable"].append(".mcp.json")
    elif present and isinstance(servers, dict):
        found["mcp_servers"] += [f"{name}: {command_of(spec)}" for name, spec in servers.items()]
    claude_files(root / ".claude", found)
    return found if any(found.values()) else None


def frontmatter_notes(path: Path) -> str:
    """What a skill's, an agent's or a command's file grants or runs, as the page shows it after its name:
    every key of its frontmatter but `PLAIN_KEYS` (`allowed-tools: Bash(*)`, `tools: Read`, `model: opus`;
    a mapping such as `hooks` by its key alone), each key as often as it is written, and the `!` command lines
    a command runs in bash. The frontmatter is read as YAML, so no quoting or spacing of a key hides it; one
    that cannot be read, a file not read to its end and a path that is not a regular file are named too, so
    the notice fails closed (code review v0.6 #1, its commit security review)."""
    try:
        raw, more = read_regular(path, HEAD_MAX)
    except NotRegular:
        return " (not a regular file)"
    except OSError:
        return " (cannot be read)"
    text = raw.decode("utf-8", "replace").removeprefix("\ufeff")
    lines = [line.removesuffix("\r") for line in text.lstrip("\r\n").split("\n")]
    notes = []
    if lines and lines[0].strip() == "---":
        close = next((index for index, line in enumerate(lines[1:], 1) if line.strip() == "---"), None)
        head = "\n".join(lines[1:close]) if close is not None else ""
        try:
            if close is None or any(mark in head for mark in OTHER_BREAKS):
                raise yaml.YAMLError("the frontmatter is not closed, or holds a line break the CLI does not")
            node = yaml.compose(head, Loader=yaml.SafeLoader)
            pairs = list(mapping_pairs(node, set())) if isinstance(node, yaml.MappingNode) else None
        except Exception:  # noqa: BLE001 - a YAMLError, or nesting deeper than the parser goes
            notes.append("frontmatter cannot be read")
        else:
            if pairs is not None:
                notes += [note for key, value in pairs if (note := key_note(key, value))]
            elif node is not None:
                notes.append("frontmatter cannot be read")
    if "!`" in text:
        notes.append("runs ! commands")
    if more:
        notes.append(f"read only its first {HEAD_MAX // 1024} KiB")
    return f" ({'; '.join(notes)})" if notes else ""


def mapping_pairs(node: yaml.MappingNode, merged: set[int]) -> Iterable[tuple[yaml.Node, yaml.Node]]:
    """The key and value nodes of a frontmatter's mapping, with each mapping a merge key (`<<`) brings in
    listed as its own keys, as YAML 1.1 merges them; each merged mapping once, and at most `MERGES_MAX`, past
    which it cannot be read."""
    for key, value in node.value:
        merge = isinstance(key, yaml.ScalarNode) and (key.tag == MERGE_TAG or key.value == "<<")
        if not merge:
            yield key, value
            continue
        for target in value.value if isinstance(value, yaml.SequenceNode) else [value]:
            if not isinstance(target, yaml.MappingNode):
                yield key, target
            elif id(target) not in merged:
                if len(merged) >= MERGES_MAX:
                    raise yaml.YAMLError("too many merged mappings")
                merged.add(id(target))
                yield from mapping_pairs(target, merged)


def key_note(key: yaml.Node, value: yaml.Node) -> str | None:
    """One key of a frontmatter, as `frontmatter_notes` shows it; None for a key of `PLAIN_KEYS`. Only the key
    and the scalars of its value are read, never a nested node, so an alias cannot make it grow."""
    name = key.value if isinstance(key, yaml.ScalarNode) else "a key that is not text"
    if name in PLAIN_KEYS:
        return None
    if isinstance(value, yaml.ScalarNode):
        return f"{name}: {value.value}" if str(value.value).strip() else str(name)
    if isinstance(value, yaml.SequenceNode):
        items = [item.value for item in value.value if isinstance(item, yaml.ScalarNode)]
        rest = ["…"] if len(items) < len(value.value) else []
        return f"{name}: {', '.join([*items, *rest])}" if items or rest else str(name)
    return str(name)


def claude_files(folder: Path, found: dict[str, list[str]]) -> None:
    """Every entry of the project's `.claude/` the project source may load, into `found`: each skill, agent
    and slash command by name, with what its frontmatter grants or runs, and any other file by its path (a
    script a hook or a command may run). A link is named with what it points to and never followed, and an
    entry that is not a regular file or a folder is named too, so nothing the CLI may load goes unnamed
    (code review v0.6 #1, its commit security review). `settings.json` is named by its keys;
    `settings.local.json` is the `local` source, which the session does not load."""
    if folder.is_symlink():
        found["files"].append(short(f".claude (a link to {link_target(folder)})"))
        return
    if not folder.is_dir():
        return
    seen = 0
    for relative, kind in sorted(claude_entries(folder)):
        if relative in ("settings.json", "settings.local.json"):
            continue
        seen += 1
        if seen > FILES_MAX:
            continue
        path = folder / relative
        parts = Path(relative).parts
        if kind == "link":
            found["files"].append(short(f".claude/{relative} (a link to {link_target(path)})"))
        elif kind == "other":
            found["files"].append(short(f".claude/{relative} (not a regular file)"))
        elif parts[0] == "skills" and len(parts) == 3 and parts[2] == "SKILL.md":
            found["skills"].append(short(parts[1] + frontmatter_notes(path)))
        elif parts[0] == "agents" and len(parts) == 2 and path.suffix == ".md":
            found["agents"].append(short(path.stem + frontmatter_notes(path)))
        elif parts[0] == "commands" and path.suffix == ".md":
            name = "/" + ":".join(Path(*parts[1:]).with_suffix("").parts)
            found["slash_commands"].append(short(name + frontmatter_notes(path)))
        else:
            found["files"].append(short(".claude/" + relative))
    if seen > FILES_MAX:
        found["files"].append(f"and {seen - FILES_MAX} more files in .claude/")


def claude_entries(folder: Path) -> list[tuple[str, str]]:
    """Every entry under `folder` but its folders, as its path relative to `folder` and its kind: `file` (a
    regular file), `link` (a link, to anything, never followed) or `other`. Only real folders are entered."""
    entries: list[tuple[str, str]] = []
    pending = [(folder, "")]
    while pending:
        current, prefix = pending.pop()
        try:
            with os.scandir(current) as listing:
                children = list(listing)
        except OSError:
            entries.append((prefix.rstrip("/") or ".", "other"))
            continue
        for entry in children:
            relative = prefix + entry.name
            if entry.is_symlink():
                entries.append((relative, "link"))
            elif entry.is_dir(follow_symlinks=False):
                pending.append((Path(entry.path), relative + "/"))
            elif entry.is_file(follow_symlinks=False):
                entries.append((relative, "file"))
            else:
                entries.append((relative, "other"))
    return entries


def link_target(path: Path) -> str:
    try:
        return os.readlink(path)
    except OSError:
        return "a place that cannot be read"


def settings_digest(summary: dict[str, list[str]] | None) -> str | None:
    """The digest of `project_settings` as the page shows it: the page sends it back with `trust`, and a trust
    whose digest is no longer the project's is refused (`stale_settings`), so the owner trusts only what was
    shown (code review v0.6 #1, its commit security review)."""
    if summary is None:
        return None
    canonical = json.dumps(summary, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def session_options(root: Path, *, resume: str | None = None, trusted: bool = True) -> ClaudeAgentOptions:
    """The session's options: the project root, the setting sources (the project's only when it is
    `trusted`), partial messages, the `default` permission mode, no credential in `env`; `resume` continues a
    session after its client was replaced. The mode is passed to the CLI as `--permission-mode`, which
    overrides a `defaultMode` of the loaded settings, so the session runs in the mode `session` reports."""
    return ClaudeAgentOptions(
        cwd=str(root),
        setting_sources=list(SETTING_SOURCES if trusted else UNTRUSTED_SOURCES),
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
    if kind == "prompt" and (not isinstance(prompt, str) or not prompt.strip()):
        raise ApiError("bad_request", "A prompt needs its text.")
    if kind == "trust" and not isinstance(frame.get("digest"), (str, type(None))):
        raise ApiError("bad_request", "A trust names the settings_digest of the list it was shown.")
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
        writer: Access | None = None,
        now: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self.root = root
        self.factory = factory
        self.init_wait = init_wait
        self.home = home if home is not None else Path.home()
        self.settings_path = settings.settings_file(self.home)
        self.writer = writer
        self.now = now
        self.loop = asyncio.get_running_loop()
        self.messages: list[dict[str, Any]] = []
        self.connection: Connection | None = None
        self.client: Client | None = None
        self.client_trusted = False  # the connected client loads the project's setting source
        self.verified = False  # the connected client's `system/init` reported `apiKeySource == "none"`
        self.session_id: str | None = None
        self.turn: asyncio.Task[None] | None = None
        self.refused: str | None = None  # the session is stopped for good: `not_subscription`

    # The page

    def state(self) -> dict[str, Any]:
        trusted, summary = self.trust_state()
        return {
            "type": "session",
            "session_id": self.session_id,
            "mode": MODE,
            "turn_running": self.turn is not None,
            "trusted": trusted,
            "project_settings": None if trusted else summary,
            "settings_digest": None if trusted else settings_digest(summary),
        }

    def trust_state(self) -> tuple[bool, dict[str, list[str]] | None]:
        """Whether the project's own setting source loads, and what it would add: it loads when the project's
        settings name nothing, or when the owner trusts the project (`trusted_projects`)."""
        summary = project_settings(self.root)
        return summary is None or str(self.root) in settings.trusted(self.settings_path), summary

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
        if frame["type"] == "trust":
            await self.trust(connection, frame.get("digest"))
            return
        self.prompt(connection, frame["text"])

    async def trust(self, connection: Connection, digest: str | None) -> None:
        """The owner trusts the project's own settings: kept in `~/.praxora/settings.json`, and the next turn
        connects a client that loads them, resuming the session. Only between turns, and only for the list the
        page showed: a `digest` that is no longer the project's `settings_digest` is `stale_settings`, and the
        page gets the list as it is now."""
        if self.turn is not None:
            connection.put(error_message("turn_running", "Claude is still replying; wait for it to end."))
            return
        trusted, summary = self.trust_state()
        if not trusted and digest != settings_digest(summary):
            connection.put(error_message(
                "stale_settings",
                "This project's settings changed since the list was shown, so it is not trusted. Read the "
                "list again before you trust it.",
            ))
        elif not trusted:
            if self.writer is None:
                raise RuntimeError("the chat has no access table to write the trust with")
            settings.trust(self.writer, ROUTE, self.settings_path, str(self.root))
            await self.stop_client()
        self.changed()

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
            trusted, _ = self.trust_state()
            refusal = settings_refusal(settings_files(self.root, self.home, os.environ, project=trusted))
            if refusal is not None:
                raise Stop(error_message("not_subscription", refusal))
            client = await self.connected(trusted)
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

    async def connected(self, trusted: bool) -> Client:
        """The connected client, connecting a new one if there is none, or if the one there loads the
        project's settings and they are no longer trusted, or the other way round."""
        if self.client is not None and self.client_trusted == trusted:
            return self.client
        await self.stop_client()
        clear_credentials(os.environ)
        client = self.factory(session_options(self.root, resume=self.session_id, trusted=trusted))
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
        self.client, self.client_trusted, self.verified = client, trusted, False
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
        self,
        factory: ClientFactory,
        *,
        init_wait: float = INIT_WAIT_S,
        home: Path | None = None,
        writer: Access | None = None,
    ) -> None:
        self.factory = factory
        self.init_wait = init_wait
        self.home = home
        self.writer = writer
        self.chat: Chat | None = None

    def get(self, root: Path) -> Chat:
        if self.chat is None or self.chat.root != root:
            self.chat = Chat(root, self.factory, init_wait=self.init_wait, home=self.home, writer=self.writer)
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
