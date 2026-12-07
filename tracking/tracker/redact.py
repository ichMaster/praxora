"""Credential-shaped values removed before an event is written (specification/CONTRACTS.md §The event log).

A hook sees every Bash command, and a command line can carry a token, so the emitter redacts every event,
always: a call site that had to remember it could forget. A value is replaced when its shape is a credential
(an Anthropic or GitHub token, a `Bearer` header, the user and password of a URL, an assignment to a name that
contains a secret word, Praxora's launch token in a local URL), or when it sits under such a key in the
event's data, whatever its type. The key stays, so a reader sees what was withheld; prose that only says
"token" is kept.
"""

from __future__ import annotations

import re
from typing import Any

#: What a removed value becomes. Distinct, so it can be searched for.
MARKER = "«redacted»"

#: Values that are credentials by their shape. A pattern with a group keeps the group and replaces the rest.
#: None can backtrack without end: each anchors on a literal, or repeats one class possessively.
PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bsk-[A-Za-z0-9_\-]{16,}"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9\-]{10,}"),
    re.compile(r"(https?://(?:127\.0\.0\.1|localhost)(?::\d+)?/?#)[A-Za-z0-9_\-]{16,}"),
    re.compile(r"(?i)(\bbearer\s++)[A-Za-z0-9._~+/\-]{8,}+=*+"),
    re.compile(r"(?i)(\bauthorization[\"']?\s*+[=:]\s*+[\"']?)[^\s\"',;}]++"),
)

#: The name and separator of an assignment (`name = value`, `name: value`, `"name": "value"`). The name is
#: matched once, whole, from where a run of name characters starts; the value is not consumed, so the scan
#: goes on inside it (`a=password=…`, `?a=1&token=…`). A secret's name contains a secret word.
ASSIGNMENT = re.compile(r"(?<![A-Za-z0-9_\-])([A-Za-z0-9_\-]++)[\"']?\s*+[=:]\s*+[\"']?")
VALUE = re.compile(r"[^\s\"',;}]++")
SECRET_WORD = re.compile(r"(?i)api[_-]?key|access[_-]?key|private[_-]?key|secret|password|passwd|token")

#: Where a URL's authority ends; its userinfo ends at the authority's last `@`.
AUTHORITY_END = re.compile(r"[/?#\s]")

#: A key whose value is withheld whatever its shape: `token`, `github_token`, `api_key`, `password`…
SECRET_KEY = re.compile(
    r"(?i)^(?:.*[_-])?(?:token|secret|password|passwd|api[_-]?key|authorization|credentials?)$"
)

#: The longest string kept whole when an event must be shortened (CONTRACTS.md: a line of 4096 bytes).
MAX_STRING = 512

#: The longest part of a string that is scanned. A longer string cannot fit a line of 4096 bytes, so the
#: emitter cuts it to `MAX_STRING` anyway; cutting it here first, well past that, bounds the cost of a scan.
MAX_SCAN = 8192

#: How deep the walk goes; anything deeper is withheld.
MAX_DEPTH = 12


def redact_text(text: str) -> str:
    """Every credential-shaped part of one string replaced; a string past `MAX_SCAN` is cut there first."""
    if len(text) > MAX_SCAN:
        text = text[:MAX_SCAN] + "…"
    for pattern in PATTERNS:
        text = pattern.sub(_replacement, text)
    return without_userinfo(_without_secret_values(text), MARKER)


def _without_secret_values(text: str) -> str:
    """`text` with the value of each assignment to a secret's name replaced."""
    parts: list[str] = []
    done = 0
    for name in ASSIGNMENT.finditer(text):
        if name.start() < done or not SECRET_WORD.search(name.group(1)):
            continue
        value = VALUE.match(text, name.end())
        if value is None:
            continue
        parts.extend((text[done : name.end()], MARKER))
        done = value.end()
    return "".join(parts) + text[done:] if parts else text


def without_userinfo(text: str, replacement: str = "") -> str:
    """`text` with the user and password of each URL in it replaced, up to the authority's last `@`.

    The `@` stays after a replacement (`https://«redacted»@host`) and goes with the userinfo without one.
    """
    parts: list[str] = []
    done = 0
    found = text.find("://")
    while found >= 0:
        start = found + 3
        found = text.find("://", start)
        if start <= done:
            continue
        end = AUTHORITY_END.search(text, start)
        at = text.rfind("@", start, end.start() if end else len(text))
        if at < 0:
            continue
        parts.extend((text[done:start], replacement))
        done = at if replacement else at + 1
    return "".join(parts) + text[done:] if parts else text



def _replacement(match: re.Match[str]) -> str:
    kept = match.group(1) if match.re.groups else ""
    return f"{kept}{MARKER}"


def redact(value: Any, _depth: int = 0) -> Any:
    """`value` with every credential removed, through objects and lists, at any depth up to `MAX_DEPTH`."""
    if _depth > MAX_DEPTH:
        return MARKER
    if isinstance(value, str):
        return redact_text(value)
    if isinstance(value, dict):
        return {
            key: MARKER if _withheld(key, item) else redact(item, _depth + 1) for key, item in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [redact(item, _depth + 1) for item in value]
    return value


def _withheld(key: Any, item: Any) -> bool:
    return isinstance(key, str) and bool(SECRET_KEY.match(key)) and item is not None


def truncate(value: Any, limit: int = MAX_STRING, _depth: int = 0) -> tuple[Any, bool]:
    """`value` with each string longer than `limit` shortened, and whether anything was shortened."""
    if _depth > MAX_DEPTH:
        return MARKER, True
    if isinstance(value, str):
        return (value[:limit] + "…", True) if len(value) > limit else (value, False)
    if isinstance(value, dict):
        shortened = False
        result: dict[Any, Any] = {}
        for key, item in value.items():
            result[key], hit = truncate(item, limit, _depth + 1)
            shortened = shortened or hit
        return result, shortened
    if isinstance(value, (list, tuple)):
        items = [truncate(item, limit, _depth + 1) for item in value]
        return [item for item, _ in items], any(hit for _, hit in items)
    return value, False
