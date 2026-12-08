"""`PostToolUse` and `PostToolUseFailure` hook: each Bash, Write and Edit call becomes one `tool.used` event
of the active run, `fail` when it failed. The harness sends a call that failed (a command that exited
non-zero) to `PostToolUseFailure` alone, so the hook is registered on both, or a red test run would never be
recorded.

    python3 -I "$CLAUDE_PROJECT_DIR/tracking/hooks/on_tool_use.py"    # the hook's JSON on stdin

The harness runs it, so it records what actually ran whether or not a skill reports it; `reconcile` compares
the two. It records a call's shape only: the tool; its kind (`tests`, `lint`, `commit`, `push` or `other`);
the program and its `git` or `gh` subcommand; a written file's name; the exit code and duration when the
harness gives them; and the session's id, which `on_session_end.py` uses to know its own run. Never the
command line, never a file's content: a command can carry a key.

The scope is best effort, from the run's log: the open issue whose fork made the call, else the only open
issue, else the deepest open node above the issues. With no active run nothing is written. It prints nothing
and exits 0 on any input: the hook runs inside the session it watches and must never disturb it.
"""

from __future__ import annotations

import json
import re
import shlex
import sys
from pathlib import Path, PurePath
from typing import Any

EMITTER = "hook:on-tool-use"

#: The tools recorded. `Edit` also covers the other editing tools a matcher may let through.
RECORDED = {"Bash", "Write", "Edit", "MultiEdit", "NotebookEdit"}

#: What separates one command of a shell line from the next.
SEPARATORS = {"&&", "||", ";", "|", "&", "(", ")", "\n"}

#: Programs whose first argument says what they do.
WITH_SUBCOMMAND = {"git", "gh"}

#: Programs that run the command after their own options and assignments (`env X=1 pytest`).
WRAPPERS = {"env", "time", "nohup", "nice", "command", "exec"}

#: The options of `uv run` that take a value in the next word.
UV_RUN_VALUES = {"--with", "--project", "--directory", "--python", "-p", "--package", "--group", "--extra",
                 "--env-file", "--with-requirements", "--index"}

#: A Python interpreter's name: `python`, `python3`, `python3.12`.
PYTHON = re.compile(r"python[0-9.]*")

#: The longest line the hook reads; a longer one is skipped unparsed (the tracker's `MAX_LINE_BYTES`).
MAX_LINE = 4096

#: The mark of a `tool.used` line as the emitter writes it: such a line never changes the scope, so it is
#: skipped before it is parsed, and the lookup stays linear in the run's other events.
TOOL_USED = '"type":"tool.used"'

#: The node levels the scope follows, outermost first.
LEVELS = ("version", "phase", "step", "wave", "issue")


def commands(line: str) -> list[list[str]]:
    """The commands of a shell line, each as its words, the leading `NAME=value` assignments dropped."""
    lexer = shlex.shlex(line, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    try:
        words = list(lexer)
    except ValueError:
        words = line.split()
    found: list[list[str]] = [[]]
    for word in words:
        if word in SEPARATORS:
            found.append([])
        elif found[-1] or "=" not in word or word.startswith("-"):
            found[-1].append(word)
    return [words for words in found if words]


def subcommand(words: list[str]) -> str:
    """The first word after the program that is not an option, skipping `git -C <path>` and the like."""
    index = 1
    while index < len(words):
        word = words[index]
        if word in ("-C", "-c", "--git-dir", "--work-tree", "-R", "--repo"):
            index += 2
            continue
        if not word.startswith("-"):
            return word
        index += 1
    return ""


def program(words: list[str]) -> str:
    """The program a command runs, its folder dropped: through the wrappers (`env`, `timeout 60`, …), `uv run`
    and `python -m`. `grep pytest …` runs `grep`, `uv add pytest` runs `uv`, `uv run pytest` runs `pytest`."""
    index = 0
    while index < len(words):
        name = PurePath(words[index]).name
        index += 1
        if name in WRAPPERS or name == "timeout":
            while index < len(words) and (words[index].startswith("-") or "=" in words[index]):
                index += 1
            index += 1 if name == "timeout" else 0  # its duration
        elif name == "uv" and subcommand(words[index - 1 :]) == "run":
            index = words.index("run", index) + 1
            while index < len(words) and words[index].startswith("-"):
                index += 2 if words[index] in UV_RUN_VALUES else 1
        elif PYTHON.fullmatch(name):
            rest = words[index:]
            for at, word in enumerate(rest):
                if word == "-m" and at + 1 < len(rest):
                    return PurePath(rest[at + 1]).name
                if not word.startswith("-"):
                    break
            return name
        else:
            return name
    return ""


def kind_of(found: list[list[str]]) -> str:
    """What a shell line does: a test run first, then a commit, a push, a lint; `other` for anything else.
    A test run comes first because `reconcile` checks the test runs against the skills' reports, and a line
    such as `uv run pytest && git commit …` is how an issue is validated and committed; git holds the
    commit."""
    kinds: set[str] = set()
    for words in found:
        name = program(words)
        if name in ("pytest", "py.test"):
            kinds.add("tests")
        elif name == "ruff":
            kinds.add("lint")
        if PurePath(words[0]).name == "git" and subcommand(words) in ("commit", "push"):
            kinds.add(subcommand(words))
    for kind in ("tests", "commit", "push", "lint"):
        if kind in kinds:
            return kind
    return "other"


def shape(payload: dict[str, Any]) -> tuple[dict[str, Any], str] | None:
    """The data and status of a call's `tool.used`, or None for a call that is not recorded."""
    tool = payload.get("tool_name")
    if tool not in RECORDED:
        return None
    tool_input = payload.get("tool_input")
    tool_input = tool_input if isinstance(tool_input, dict) else {}
    response = payload.get("tool_response")
    response = response if isinstance(response, dict) else {}
    data: dict[str, Any] = {"tool": tool}
    if tool == "Bash":
        found = commands(str(tool_input.get("command", "")))
        data["kind"] = kind_of(found)
        if found:
            program = PurePath(found[0][0]).name
            data["program"] = program
            if program in WITH_SUBCOMMAND and subcommand(found[0]):
                data["subcommand"] = subcommand(found[0])
    else:
        data["kind"] = "other"
        target = tool_input.get("file_path") or tool_input.get("notebook_path")
        if isinstance(target, str) and target:
            data["file"] = PurePath(target).name
    failure = payload.get("hook_event_name") == "PostToolUseFailure"
    for key in ("exit_code", "duration_ms"):
        value = response.get(key, payload.get(key) if failure else None)
        if isinstance(value, int) and not isinstance(value, bool):
            data[key] = value
    session = payload.get("session_id")
    if isinstance(session, str) and session:
        data["session"] = session
    failed = bool(response.get("is_error") or response.get("error") or response.get("interrupted"))
    failed = failure or failed or bool(data.get("exit_code"))
    return data, "fail" if failed else "ok"


def scope_of(lines: list[str], agent: str | None) -> dict[str, str]:
    """The scope of a call: the open issue its fork runs, else the only open issue, else the deepest open
    node above the issues; empty when nothing is open."""
    issues: dict[str, tuple[dict[str, str], Any]] = {}
    above: dict[str, dict[str, str]] = {}
    for line in lines:
        if len(line) > MAX_LINE or TOOL_USED in line:
            continue
        try:
            event = json.loads(line)
            event_type, scope = event["type"], event["scope"]
        except Exception:  # noqa: BLE001 - one line never stops the hook
            continue
        if not isinstance(scope, dict) or not isinstance(event_type, str) or event_type.count(".") != 1:
            continue
        family, last = event_type.split(".")
        key = json.dumps(scope, sort_keys=True)
        if family == "issue" and last == "start":
            data = event.get("data")
            issues[key] = (scope, data.get("fork") if isinstance(data, dict) else None)
        elif family == "issue" and last in ("end", "blocked"):
            issues.pop(key, None)
        elif family in LEVELS and last == "start":
            above[key] = scope
        elif family in LEVELS and last in ("end", "skipped"):
            above.pop(key, None)
    open_issues = list(issues.values())
    mine = [scope for scope, fork in open_issues if agent and fork == agent]
    if mine:
        return dict(mine[-1])
    if len(open_issues) == 1:
        return dict(open_issues[0][0])
    return dict(max(reversed(list(above.values())), key=len, default={}))  # the latest of the deepest


def main() -> int:
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
        from tracking.tracker import emit, paths

        payload = json.loads(sys.stdin.read() or "{}")
        if not isinstance(payload, dict):
            return 0
        recorded = shape(payload)
        run_id = paths.current_run_id()
        if recorded is None or run_id is None:
            return 0
        log = paths.events_path(run_id)
        lines = log.read_text(encoding="utf-8", errors="replace").splitlines() if log.is_file() else []
        agent = payload.get("agent_id")
        agent = agent if isinstance(agent, str) else None
        data, status = recorded
        emit.emit("tool.used", emitter=EMITTER, scope=scope_of(lines, agent), status=status, data=data)
    except BaseException:  # noqa: BLE001, S110 - the hook never disturbs the session it watches
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
