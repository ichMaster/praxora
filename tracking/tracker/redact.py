"""Credential-shaped values removed before an event is written (specification/CONTRACTS.md §The event log).

A hook sees every Bash command, and a command line can carry a token, so the emitter redacts every event,
always: a call site that had to remember it could forget. A value is replaced when its shape is a credential
(an Anthropic or GitHub token, a `Bearer` header, the user and password of a URL, an assignment to a key whose
name contains a secret word, Praxora's launch token in a local URL), or when it sits under such a key in the
event's data, whatever its type. The key stays, so a reader sees what was withheld; prose that only says
"token" is kept.
"""

from __future__ import annotations

import re
from typing import Any

#: What a removed value becomes. Distinct, so it can be searched for.
MARKER = "«redacted»"

#: Values that are credentials by their shape. A pattern with a group keeps the group and replaces the rest.
#: Every repetition before the secret itself is bounded, so a long string costs linear time (no backtracking
#: blow-up): a command line is redacted before it is shortened, and it can be long.
PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bsk-[A-Za-z0-9_\-]{16,}"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9\-]{10,}"),
    re.compile(r"(https?://(?:127\.0\.0\.1|localhost)(?::\d+)?/?#)[A-Za-z0-9_\-]{16,}"),
    re.compile(r"(?i)(\b[a-z][a-z0-9+.\-]{0,31}://)[^/?#\s]{1,512}(?=@)"),
    re.compile(r"(?i)(\bbearer\s+)[A-Za-z0-9._~+/\-]{8,}=*"),
    re.compile(r"(?i)(\bauthorization[\"']?[ \t]{0,8}[=:][ \t]{0,8}[\"']?)[^\s\"',;}]+"),
    re.compile(
        r"(?i)(\b[a-z0-9_\-]{0,64}?(?:api[_-]?key|access[_-]?key|private[_-]?key|secret|password|passwd|token)"
        r"[a-z0-9_\-]{0,64}[\"']?[ \t]{0,8}[=:][ \t]{0,8}[\"']?)[^\s\"',;}]+"
    ),
)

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
    return text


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
