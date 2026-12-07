"""Credential-shaped values removed before an event is written (specification/CONTRACTS.md §The event log).

A hook sees every Bash command, and a command line can carry a token, so the emitter redacts every event,
always: a call site that had to remember it could forget. A value is replaced when its shape is a credential
(an Anthropic or GitHub token, an `Authorization` header's value with its scheme, the user and password of a
URL, the value of an assignment or of an option (`--password x`) whose name contains a secret word, a quoted
value whole, Praxora's launch token in a local URL), or when it sits under a key that has a secret word as
one of its parts (`token`, `access_token_value`, `apiKey`), whatever its type. Keys are scanned like values.
The key stays, so a reader sees what was withheld; prose that only says "token" is kept.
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
    re.compile(
        r"(?i)(\bauthorization[\"']?\s*+[=:]\s*+[\"']?)"
        r"(?:(?:basic|bearer|token|digest|negotiate|ntlm|aws4-hmac-sha256)\s++)?[^\s\"',;}]++"
    ),
)

#: The name and separator of an assignment (`name = value`, `name: value`, `"name": "value"`). The name is
#: matched once, whole, from where a run of name characters starts; the value is not consumed, so the scan
#: goes on inside it (`a=password=…`, `?a=1&token=…`). A secret's name contains a secret word.
ASSIGNMENT = re.compile(r"(?<![A-Za-z0-9_\-])([A-Za-z0-9_\-]++)[\"']?\s*+[=:]\s*+[\"']?")
#: A command-line option and the space before its value (`--password hunter2`, `-token x`).
OPTION = re.compile(r"(?<![A-Za-z0-9_\-])(--?[A-Za-z0-9_\-]++)\s++(?=[^\s-])")
VALUE = re.compile(r"[^\s\"',;}]++")
#: A value after its opening quote, up to its closing one: the whole of it is replaced.
QUOTED = {'"': re.compile(r'(?:[^"\\\n]|\\.)*+'), "'": re.compile(r"[^'\n]*+")}
SECRET_WORD = re.compile(r"(?i)api[_-]?key|access[_-]?key|private[_-]?key|secret|password|passwd|token")

#: Where a URL's authority ends; its userinfo ends at the authority's last `@`.
AUTHORITY_END = re.compile(r"[/?#\s]")

#: A key whose value is withheld whatever its shape: `token`, `github_token`, `api_key`, `password`…
SECRET_KEY = re.compile(
    r"(?:^|[_.\-])(?:token|secret|password|passwd|api[_\-]?key|access[_\-]?key|private[_\-]?key|"
    r"authorization|credentials?)(?:$|[_.\-])"
)
#: Where a camelCase key's parts meet (`accessTokenValue`).
CAMEL = re.compile(r"(?<=[a-z0-9])(?=[A-Z])")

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
    """`text` with the value of each assignment to a secret's name, and of each option whose name is a
    secret's, replaced; a quoted value whole."""
    spans: list[tuple[int, int]] = []
    for pattern in (ASSIGNMENT, OPTION):
        for name in pattern.finditer(text):
            if not SECRET_WORD.search(name.group(1)):
                continue
            start = name.end()
            opening = text[start - 1] if pattern is ASSIGNMENT else text[start]
            if opening in QUOTED:
                start += 0 if pattern is ASSIGNMENT else 1
                value = QUOTED[opening].match(text, start)
            else:
                value = VALUE.match(text, start)
            if value is not None and value.end() > start:
                spans.append((start, value.end()))
    parts: list[str] = []
    done = 0
    for start, end in sorted(spans):
        if start < done:
            done = max(done, end)
            continue
        parts.extend((text[done:start], MARKER))
        done = end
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
            redact_text(key) if isinstance(key, str) else key: (
                MARKER if _withheld(key, item) else redact(item, _depth + 1)
            )
            for key, item in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [redact(item, _depth + 1) for item in value]
    return value


def _withheld(key: Any, item: Any) -> bool:
    """Whether `key` has a secret word as one of its parts, split at `_`, `-`, `.` and camelCase. The whole
    key is checked; a key longer than `MAX_SCAN` is withheld unread."""
    if not isinstance(key, str) or item is None:
        return False
    return len(key) > MAX_SCAN or bool(SECRET_KEY.search(CAMEL.sub("_", key).lower()))


def truncate(
    value: Any,
    limit: int = MAX_STRING,
    items: int | None = None,
    *,
    dropped: dict[str, int] | None = None,
    _path: str = "",
    _depth: int = 0,
) -> tuple[Any, bool]:
    """`value` with each string longer than `limit` shortened and, when `items` is given, each list longer
    than `items` cut to its first `items` entries, the count of the rest put into `dropped` under the list's
    dotted path (`issues`, `phases.0.files`); and whether anything was shortened."""
    if _depth > MAX_DEPTH:
        return MARKER, True
    if isinstance(value, str):
        return (value[:limit] + "…", True) if len(value) > limit else (value, False)
    if isinstance(value, dict):
        shortened = False
        result: dict[Any, Any] = {}
        for key, item in value.items():
            path = f"{_path}.{key}" if _path else str(key)
            result[key], hit = truncate(item, limit, items, dropped=dropped, _path=path, _depth=_depth + 1)
            shortened = shortened or hit
        return result, shortened
    if isinstance(value, (list, tuple)):
        kept = list(value)
        cut = items is not None and len(kept) > items
        if cut:
            if dropped is not None:
                dropped[_path or "."] = len(kept) - items
            kept = kept[:items]
        entries = [
            truncate(item, limit, items, dropped=dropped, _path=f"{_path}.{index}", _depth=_depth + 1)
            for index, item in enumerate(kept)
        ]
        return [item for item, _ in entries], cut or any(hit for _, hit in entries)
    return value, False
