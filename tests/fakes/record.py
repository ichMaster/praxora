"""The recording command (specification/TESTING.md §What is faked, recorded scripts).

    uv run python -m tests.fakes.record <name> --prompt <text>

The owner runs it, never a gate: it starts one real session on the owner's Claude subscription and writes what
the session sent as a script the fake client plays, `tests/fakes/scripts/recorded/<name>.json`.

- **Where the session runs.** The sample project kept for it (`tests/fakes/sample/`, never Stoa) is copied to
  a new temporary folder outside any repository, so no other project's settings or `CLAUDE.md` load; the
  session's working directory is the copy, which is removed afterwards.
- **As the server runs it.** The session's options are the server's own (`session_options`: partial messages,
  the `default` mode, the tool-approval callback) but for the setting sources, the copy's own two only
  (`RECORDING_SOURCES`): the owner's user settings, whose allow rules would decide which calls are asked, and
  whose `CLAUDE.md` and MCP servers are the owner's, do not load (code review v0.7 #4); the environment is
  cleared of `ANTHROPIC_*` and `CLAUDE_CODE_USE_*` (`clear_credentials`), the settings files are checked first
  (`settings_refusal`), and the recording stops, writing nothing, unless `system/init` reports
  `apiKeySource == "none"` (`subscription_refusal`).
- **The owner answers in the terminal.** Each call the CLI asks about shows its tool, its short form, its diff
  and the suggested rules; the owner types `a` (allow), `r1`, `r2` … (allow with that rule) or `d` with an
  optional note (deny). The answer goes back to the CLI and into the script.
- **The script.** Each SDK message the fake can play is a step (`init`, `message`, `delta`, `assistant`,
  `tool_use`, `tool_result`, `limit`, `result`), each tool-approval call a `permission` step with the owner's
  answer under `answer`, in the shape of a `permission_response` (`decision`, `rule`, `note`), and an
  `answered` step where the CLI went on before it. The prompt is the script's `prompt`. The session id is
  dropped, and every absolute path of the copy, of the temporary folder and of the home folder is replaced by
  `{cwd}`, `{tmp}` and `{home}`. A message the fake cannot play is left out, and named when the command ends.
- **What the scrubbing cannot replace is refused.** The script is written only when it holds none of the
  owner's login name, home folder's name, host name, git user name or e-mail, or environment values that
  look private (`private_texts`); else the command names what it found, and where, and writes nothing
  (code review v0.7 #3).

The client factory is a parameter (`record(..., factory=...)`), so a test drives the command with the fake
client; no test runs it with the real one. The owner reads the file it writes before it is committed.
"""

from __future__ import annotations

import argparse
import asyncio
import getpass
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
from collections import Counter
from collections.abc import Awaitable, Callable, Mapping
from pathlib import Path
from typing import Any

from claude_agent_sdk import (
    AssistantMessage,
    PermissionResultAllow,
    PermissionResultDeny,
    RateLimitEvent,
    ResultMessage,
    StreamEvent,
    SystemMessage,
    TextBlock,
    ToolPermissionContext,
    ToolResultBlock,
    ToolUseBlock,
    UserMessage,
)

from app.server.chat import (
    DENIED,
    ClientFactory,
    Suggestion,
    clear_credentials,
    diff_of,
    real_client,
    session_options,
    settings_files,
    settings_refusal,
    subscription_refusal,
    suggestions_of,
    summary_of,
)
from tests.fakes import sdk

#: The sample project kept for the recordings.
SAMPLE = Path(__file__).resolve().parent / "sample"

#: The folder of the recorded scripts, under the fake's scripts.
RECORDED = "recorded"

#: A recording's name: the file name of its script, and the name `fake_sdk` loads it by (`recorded/<name>`).
NAME = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}")

#: The fields of `system/init` a script keeps; the rest (the owner's tools, MCP servers, plugins and skills)
#: are left out, and the session id is dropped.
INIT_KEYS = ("apiKeySource", "claude_code_version", "cwd", "model", "permissionMode")

#: The fields of a usage limit a script keeps: those the fake passes to `RateLimitInfo`.
LIMIT_KEYS = ("status", "resets_at", "utilization", "overage_status", "overage_resets_at",
              "overage_disabled_reason")

#: The placeholders of the absolute paths a script must not hold.
TMP, HOME = "{tmp}", "{home}"

#: The setting sources of a recording: the sample copy's own, never the owner's user settings.
RECORDING_SOURCES = ("project", "local")

#: The files above the session's folder that would load into it: a repository, or another project's memory.
ABOVE = (".git", "CLAUDE.md", "CLAUDE.local.md")

#: How the owner answers a call in the terminal.
HOW = "a = allow, r1 r2 … = allow with that rule, d [note] = deny"

#: Answers a call the CLI asks about: the request (`tool`, `input`, `summary`, `diff`, `suggestions`) to the
#: answer, in the shape of a `permission_response` without its `request_id`.
Answer = Callable[[dict[str, Any]], Awaitable[dict[str, Any]]]


class Refused(Exception):
    """The recording stopped, and wrote nothing: the message says why."""


# ── The decisions, over plain data ─────────────────────────────────────────────────────────────────────


def parse_answer(line: str, suggestions: list[Suggestion]) -> dict[str, Any] | None:
    """The answer the owner typed: `a`, `r<N>` for the N-th suggested rule, or `d` with an optional note;
    None when it is none of them."""
    text = line.strip()
    if text == "a":
        return {"decision": "allow"}
    if re.fullmatch(r"r[1-9][0-9]*", text) and int(text[1:]) <= len(suggestions):
        return {"decision": "allow_rule", "rule": suggestions[int(text[1:]) - 1].rule}
    if text == "d" or text.startswith("d "):
        note = text[2:].strip()
        return {"decision": "deny", "note": note} if note else {"decision": "deny"}
    return None


def result_of(
    answer: dict[str, Any], offered: list[Suggestion]
) -> PermissionResultAllow | PermissionResultDeny:
    """The SDK's result for the owner's answer, as the server builds it: a chosen rule goes back as the SDK's
    own `PermissionUpdate`, unchanged."""
    if answer["decision"] == "allow":
        return PermissionResultAllow()
    if answer["decision"] == "allow_rule":
        chosen = next(item for item in offered if item.rule == answer["rule"])
        return PermissionResultAllow(updated_permissions=[chosen.update])
    return PermissionResultDeny(message=answer.get("note") or DENIED)


def placeholders(root: Path, temp: Path, home: Path) -> list[tuple[str, str]]:
    """The absolute paths a script replaces, longest first, each with its placeholder: the session's folder,
    the temporary folder and the home folder, as given and with their links resolved."""
    pairs: dict[str, str] = {}
    for path, placeholder in ((root, sdk.CWD), (temp, TMP), (home, HOME)):
        for form in (str(path), os.path.realpath(path)):
            if len(form.rstrip(os.sep)) > 1:
                pairs.setdefault(form.rstrip(os.sep), placeholder)
    return sorted(pairs.items(), key=lambda pair: len(pair[0]), reverse=True)


def scrubbed(value: Any, paths: list[tuple[str, str]], dropped: list[str]) -> Any:
    """`value` with each path of `paths` replaced by its placeholder, and each text of `dropped` (the session
    id) removed, in every text and key it holds."""
    if isinstance(value, str):
        for text in dropped:
            value = value.replace(text, "")
        for path, placeholder in paths:
            value = value.replace(path, placeholder)
        return value
    if isinstance(value, list):
        return [scrubbed(item, paths, dropped) for item in value]
    if isinstance(value, dict):
        return {scrubbed(key, paths, dropped): scrubbed(item, paths, dropped) for key, item in value.items()}
    return value


#: A variable whose name says it holds a secret: its value is private, however it looks.
SECRET_NAME = re.compile(r"TOKEN|SECRET|PASSWORD|PASSWD|KEY|AUTH|CREDENTIAL|COOKIE|SESSION", re.IGNORECASE)


def git_user() -> list[tuple[str, str]]:
    """The global git user's name and e-mail, which a `git log` or `git config` in the session would print."""
    found = []
    for key, what in (("user.name", "the git user's name"), ("user.email", "the git user's e-mail")):
        try:
            done = subprocess.run(["git", "config", "--global", "--get", key], capture_output=True, text=True,
                                  timeout=5, check=False)
        except (OSError, subprocess.SubprocessError):
            continue
        if done.returncode == 0 and done.stdout.strip():
            found.append((what, done.stdout.strip()))
    return found


def private_texts(
    environ: Mapping[str, str], home: Path, *, login: str | None = None, host: str | None = None,
    git: list[tuple[str, str]] | None = None,
) -> list[tuple[str, str]]:
    """What a script must not hold, each with what it is: the login name (also with `_` and `-` swapped, as
    the CLI writes a folder's path), the home folder's name, the host name, the git user's name and e-mail,
    and every environment value of 8 characters or more that is not a path and holds a digit, or whose
    variable's name says it is a secret. An environment value is named by its variable, never shown."""
    login = login if login is not None else getpass.getuser()
    host = host if host is not None else socket.gethostname()
    found: list[tuple[str, str]] = []
    for name in {login, login.replace("_", "-"), login.replace("-", "_"), home.name}:
        if len(name) >= 3:
            found.append(("the login name", name))
    for name in {host, host.split(".")[0]}:
        if len(name) >= 3 and name.lower() != "localhost":
            found.append(("the host name", name))
    found += git if git is not None else git_user()
    for variable, value in environ.items():
        if len(value) < 8 or value.startswith(("/", "~")) or os.sep in value:
            continue
        if any(ch.isdigit() for ch in value) or SECRET_NAME.search(variable):
            found.append((f"the value of ${variable}", value))
    return found


def private_hits(script: dict[str, Any], private: list[tuple[str, str]]) -> list[str]:
    """Where `script` holds a text of `private`: what it is and the step (or the prompt), once each."""
    places = [("the prompt", script.get("prompt", ""))]
    places += [(f"step {number}", step) for number, step in enumerate(script["turns"][0], 1)]
    hits = []
    for what, text in private:
        pattern = re.compile(r"(?<![A-Za-z0-9])" + re.escape(text) + r"(?![A-Za-z0-9])", re.IGNORECASE)
        for where, value in places:
            if pattern.search(json.dumps(value, ensure_ascii=False)):
                hits.append(f"{what} in {where}")
                break
    return hits


def above(root: Path) -> list[Path]:
    """What above the session's folder would load into the session: a repository, another project's
    `CLAUDE.md`."""
    found = []
    for folder in Path(os.path.realpath(root)).parents:
        found += [folder / name for name in ABOVE if (folder / name).exists()]
    return found


# ── The session ──────────────────────────────────────────────────────────────────────────────────────


class Recorder:
    """The steps of one recorded turn, in the order the session sent them, and the tool-approval callback that
    asks the owner."""

    def __init__(self, root: Path, answer: Answer) -> None:
        self.root, self.answer = root, answer
        self.steps: list[dict[str, Any]] = []
        self.played: dict[str, tuple[str, Any]] = {}  # each tool-use block's name and input, by id
        self.left_out: Counter[str] = Counter()
        self.session_id: str | None = None
        self.version: str | None = None
        self.verified = False

    async def approve(
        self, tool: str, tool_input: dict[str, Any], context: ToolPermissionContext
    ) -> PermissionResultAllow | PermissionResultDeny:
        """The tool-approval callback: the call becomes a `permission` step, the owner answers it, and the
        answer goes back to the CLI and into the step."""
        tool_use_id = context.tool_use_id
        spec: dict[str, Any] = {"tool_use_id": tool_use_id}
        if context.agent_id:
            spec["agent_id"] = context.agent_id
        if context.suggestions:
            spec["suggestions"] = [update.to_dict() for update in context.suggestions]
        if self.played.get(tool_use_id or "") != (tool, tool_input):
            spec["tool"], spec["input"] = tool, tool_input
        step: dict[str, Any] = {"permission": spec, "wait": False}
        self.steps.append(step)
        offered = suggestions_of(context.suggestions)
        answer = await self.answer({
            "tool": tool,
            "input": tool_input,
            "summary": summary_of(tool, tool_input, self.root),
            "diff": diff_of(tool, tool_input, self.root),
            "suggestions": offered,
        })
        result = result_of(answer, offered)
        step["answer"] = answer
        if self.steps[-1] is step:
            del step["wait"]  # nothing came before the answer: the turn waited for it
        elif tool_use_id:
            self.steps.append({"answered": tool_use_id})
        return result

    def take(self, message: Any) -> None:
        """The step of one SDK message; a message the fake cannot play is counted as left out."""
        if isinstance(message, SystemMessage):
            if message.subtype != "init":
                self.left_out[f"system/{message.subtype}"] += 1
                return
            refusal = subscription_refusal(message.data)
            if refusal is not None:
                raise Refused(refusal)
            self.verified = True
            self.session_id = message.data.get("session_id") or self.session_id
            self.version = message.data.get("claude_code_version") or self.version
            self.steps.append({"init": {key: message.data[key] for key in INIT_KEYS if key in message.data}})
        elif isinstance(message, StreamEvent):
            self.stream_step(message)
        elif isinstance(message, AssistantMessage):
            self.assistant_steps(message)
        elif isinstance(message, UserMessage):
            blocks = message.content if isinstance(message.content, list) else []
            results = [
                {"tool_use_id": block.tool_use_id, "content": block.content, "is_error": bool(block.is_error)}
                for block in blocks
                if isinstance(block, ToolResultBlock)
            ]
            if not results:
                self.left_out["user/text"] += 1
                return
            step = {"tool_result": results[0] if len(results) == 1 else results}
            self.add(step, message.parent_tool_use_id)
        elif isinstance(message, RateLimitEvent):
            info = message.rate_limit_info
            limit = {key: getattr(info, key) for key in LIMIT_KEYS if getattr(info, key) is not None}
            self.steps.append({"limit": limit})
        elif isinstance(message, ResultMessage):
            result: dict[str, Any] = {"subtype": message.subtype, "is_error": message.is_error}
            if message.result is not None:
                result["result"] = message.result
            if message.errors:
                result["errors"] = message.errors
            self.session_id = self.session_id or message.session_id
            self.steps.append({"result": result})
        else:
            self.left_out[type(message).__name__] += 1

    def stream_step(self, message: StreamEvent) -> None:
        """A `message` step for a `message_start`, a `delta` step for a text delta; nothing else streamed."""
        event = message.event if isinstance(message.event, dict) else {}
        kind = event.get("type")
        started = event.get("message") if kind == "message_start" else None
        delta = event.get("delta") if kind == "content_block_delta" else None
        text = delta.get("text") if isinstance(delta, dict) and delta.get("type") == "text_delta" else None
        if isinstance(started, dict) and isinstance(started.get("id"), str):
            self.add({"message": started["id"]}, message.parent_tool_use_id)
        elif isinstance(text, str):
            self.add({"delta": text}, message.parent_tool_use_id)
        else:
            self.left_out[f"stream/{kind}"] += 1

    def assistant_steps(self, message: AssistantMessage) -> None:
        """An `assistant` step for the message's text and a `tool_use` step for its calls, in the order of
        its blocks."""
        text = "".join(block.text for block in message.content if isinstance(block, TextBlock))
        calls = [block for block in message.content if isinstance(block, ToolUseBlock)]
        others = [block for block in message.content if not isinstance(block, TextBlock | ToolUseBlock)]
        for block in others:
            self.left_out[f"assistant/{type(block).__name__}"] += 1
        steps = []
        if text or (message.error is not None and not calls):
            step: dict[str, Any] = {"assistant": text}
            if message.error is not None:
                step["error"] = message.error
            steps.append(step)
        if calls:
            blocks = [{"id": block.id, "name": block.name, "input": block.input} for block in calls]
            self.played.update({block.id: (block.name, block.input) for block in calls})
            steps.append({"tool_use": blocks[0] if len(blocks) == 1 else blocks})
        first_text = next((i for i, b in enumerate(message.content) if isinstance(b, TextBlock)), None)
        first_call = next((i for i, b in enumerate(message.content) if isinstance(b, ToolUseBlock)), None)
        if first_text is not None and first_call is not None and first_call < first_text:
            steps.reverse()
        for step in steps:
            if message.message_id:
                step["id"] = message.message_id
            self.add(step, message.parent_tool_use_id)

    def add(self, step: dict[str, Any], parent: str | None) -> None:
        if parent:
            step["parent"] = parent
        self.steps.append(step)


async def record(
    name: str,
    prompt: str,
    *,
    factory: ClientFactory,
    answer: Answer,
    scripts: Path | None = None,
    sample: Path = SAMPLE,
    temp: Path | None = None,
    home: Path | None = None,
    say: Callable[[str], None] = print,
    private: list[tuple[str, str]] | None = None,
) -> Path:
    """Record one turn of a session started with `factory` on a copy of `sample`, answering its calls with
    `answer`, as `<scripts>/recorded/<name>.json`; return its path. `Refused` when it stops: nothing is
    written then."""
    if not NAME.fullmatch(name):
        raise Refused(f"A recording's name is lower-case letters, digits, - and _, not {name!r}.")
    if not prompt.strip():
        raise Refused("A recording needs a prompt.")
    scripts = scripts if scripts is not None else sdk.SCRIPTS
    temp = Path(temp if temp is not None else tempfile.gettempdir())
    home = home if home is not None else Path.home()
    private = private_texts(os.environ, home) if private is None else private
    workdir = Path(tempfile.mkdtemp(prefix="praxora-record-", dir=temp))
    try:
        root = workdir / "sample"
        shutil.copytree(sample, root, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        loaded = above(root)
        if loaded:
            raise Refused(
                f"The temporary folder lies under {', '.join(map(str, loaded))}, which would load into the "
                "session. Set TMPDIR to a folder outside any repository and run it again."
            )
        refusal = settings_refusal(settings_files(root, home, os.environ))
        if refusal is not None:
            raise Refused(refusal)
        clear_credentials(os.environ)
        recorder = Recorder(root, answer)
        options = session_options(root, trusted=True, can_use_tool=recorder.approve)
        options.setting_sources = list(RECORDING_SOURCES)  # type: ignore[assignment]
        client = factory(options)
        await client.connect()
        try:
            await client.query(prompt)
            async for message in client.receive_response():
                recorder.take(message)
        finally:
            await client.disconnect()
        if not recorder.verified:
            raise Refused("Claude Code did not report its session (system/init), so nothing was recorded.")
        paths = placeholders(root, temp, home)
        dropped = [recorder.session_id] if recorder.session_id else []
        version = f" (Claude Code {recorder.version})" if recorder.version else ""
        script = scrubbed(
            {
                "description": f"Recorded from a real session on the sample project{version}.",
                "prompt": prompt,
                "turns": [recorder.steps],
            },
            paths,
            dropped,
        )
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
    hits = private_hits(script, private)
    if hits:
        raise Refused(
            "The script holds what must not be published: " + "; ".join(hits) + ". Nothing was written; "
            "record it again with a prompt whose calls do not print it."
        )
    path = scripts / RECORDED / f"{name}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(script, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    left_out = ", ".join(f"{count} {kind}" for kind, count in sorted(recorder.left_out.items()))
    say(f"Wrote {path} ({len(recorder.steps)} steps{'; left out: ' + left_out if left_out else ''}).")
    kinds = {kind for step in recorder.steps for kind in step}
    if "tool_use" in kinds and "permission" not in kinds:
        say("No call was asked about, so the script holds no permission request: ask for a call the sample's "
            "settings do not allow, such as a shell command that writes a file.")
    say(
        "Read it before it is committed: it holds what the session sent, with the session id dropped and the "
        f"paths replaced by {sdk.CWD}, {TMP} and {HOME}. A test loads it as recorded/{name}."
    )
    return path


# ── The terminal ─────────────────────────────────────────────────────────────────────────────────────


def in_full(request: dict[str, Any]) -> list[str]:
    """The lines that show a call whole, under its one-line summary, which is cut at 120 characters: a Bash
    call's command, every line of it; any other call without a diff, its input as JSON, as the page shows it
    (code review v0.7 #6)."""
    tool_input = request.get("input")
    command = tool_input.get("command") if isinstance(tool_input, dict) else None
    if request["tool"] == "Bash" and isinstance(command, str):
        return ["  $ " + line for line in command.splitlines() or [""]]
    if request["diff"] or tool_input in (None, {}, "", []):
        return []
    return ["  " + line for line in json.dumps(tool_input, indent=2, ensure_ascii=False).splitlines()]


#: One question in the terminal at a time: two calls asked at once (two subagents) each wait for their turn,
#: so the line the owner types answers the call shown last (code review v0.7 #5).
TERMINAL = threading.Lock()


def ask_in_terminal(
    request: dict[str, Any], read: Callable[[str], str] = input, write: Callable[[str], None] = print
) -> dict[str, Any]:
    """Show one call to the owner and read the answer they type, while no other call is asked."""
    with TERMINAL:
        write(f"\n{request['tool']}: {request['summary']}")
        for line in in_full(request):
            write(line)
        if request["diff"]:
            write(request["diff"])
        for number, item in enumerate(request["suggestions"], 1):
            kept = "this session" if item.destination == "session" else ".claude/settings.local.json"
            write(f"  r{number}: allow, and keep {item.label} for {kept}")
        while True:
            try:
                line = read(f"Allow? ({HOW}): ")
            except EOFError:
                return {"decision": "deny", "note": "No answer was typed in the terminal."}
            answer = parse_answer(line, request["suggestions"])
            if answer is not None:
                return answer
            write(f"Type {HOW}.")


async def terminal_answer(request: dict[str, Any]) -> dict[str, Any]:
    return await asyncio.to_thread(ask_in_terminal, request)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m tests.fakes.record",
        description="Record one real session on the sample project as a script the fake client plays.",
    )
    parser.add_argument("name", help="the script's name: tests/fakes/scripts/recorded/<name>.json")
    parser.add_argument("--prompt", required=True, help="the prompt the session is sent")
    args = parser.parse_args(argv)
    try:
        asyncio.run(record(args.name, args.prompt, factory=real_client, answer=terminal_answer))
    except Refused as error:
        print(f"Not recorded: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
