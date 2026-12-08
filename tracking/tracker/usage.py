"""One assistant message's tokens, as a Claude Code transcript records them, and their price.

Pure: no clock, no environment and no file, so the reducer may use it (`tracking.tracker.tokens` reads the
transcripts; `reduce.Reducer.state` attributes what it read). A line of a transcript becomes a `Usage`, and
nothing of it but the usage is kept: no prompt, no reply and no tool output.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any

#: A session id or an agent id as a file name may hold it; anything else is never made into a path.
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}")

#: The API's list prices in US dollars per million tokens: input, output, cache read, cache write kept 5
#: minutes, cache write kept 1 hour (cached 2026-11-03). Checked against the cost Claude Code records for a
#: session (its `cost-state` line). The runs use the subscription, so this is what the same tokens would
#: cost on the API, not what was paid.
PRICES: dict[str, tuple[float, float, float, float, float]] = {
    "claude-fable-5-2": (8.00, 40.00, 0.20, 10.00, 16.00),
    "claude-opus-5-5": (4.00, 20.00, 0.20, 5.00, 8.00),
    "claude-sonnet-5-5": (2.00, 10.00, 0.10, 2.50, 4.00),
    "claude-haiku-5-5": (0.10, 0.50, 0.01, 0.125, 0.20),
}

#: Fast mode (`usage.speed == "fast"`) costs twice the standard price on every model that has it.
FAST = 2.0

#: The key a line holding an assistant message's usage has, however its JSON is spaced: other lines are not
#: parsed.
MARK = b'"usage"'

@dataclass(frozen=True)
class Usage:
    """One assistant message's tokens: when it was written, by which session and agent (None for the session
    itself), with which model and speed, each kind of token, and its cost at the API's list price (None for a
    model without one)."""

    ts: str
    session: str
    agent: str | None
    model: str
    fast: bool
    input: int
    output: int
    cache_read: int
    cache_write_5m: int
    cache_write_1h: int
    cost_usd: float | None

    @property
    def cache_write(self) -> int:
        return self.cache_write_5m + self.cache_write_1h

    @property
    def amounts(self) -> tuple[int, int, int, int, int]:
        """The tokens of each kind, in the order of `KINDS` and of a price row."""
        return self.input, self.output, self.cache_read, self.cache_write_5m, self.cache_write_1h


#: The kinds of token, in the order of a price row.
KINDS = ("input", "output", "cache_read", "cache_write_5m", "cache_write_1h")


def _count(value: Any) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) and value > 0 else 0


def rates(model: str, fast: bool) -> tuple[float, ...] | None:
    """A model's price per million tokens of each kind, at its speed; None for a model without a price."""
    prices = PRICES.get(model)
    return None if prices is None else tuple(rate * (FAST if fast else 1.0) for rate in prices)


def _amounts(usage: dict[str, Any]) -> tuple[int, int, int, int, int]:
    written = usage.get("cache_creation")
    if isinstance(written, dict):
        short = _count(written.get("ephemeral_5m_input_tokens"))
        long = _count(written.get("ephemeral_1h_input_tokens"))
    else:
        short, long = _count(usage.get("cache_creation_input_tokens")), 0
    return (_count(usage.get("input_tokens")), _count(usage.get("output_tokens")),
            _count(usage.get("cache_read_input_tokens")), short, long)


def price(model: str, usage: dict[str, Any]) -> float | None:
    """What a message's usage costs at the API's list price, or None for a model without a price."""
    found = rates(model, usage.get("speed") == "fast")
    if found is None:
        return None
    return sum(amount * rate for amount, rate in zip(_amounts(usage), found, strict=True)) / 1_000_000


def parse(line: bytes, session: str, agent: str | None) -> tuple[str, Usage] | None:
    """A transcript line's assistant message: its id and its usage; None for any other line."""
    if MARK not in line:
        return None
    try:
        record = json.loads(line)
    except (ValueError, RecursionError):
        return None
    message = record.get("message") if isinstance(record, dict) else None
    if record.get("type") != "assistant" or not isinstance(message, dict):
        return None
    usage, key, ts = message.get("usage"), message.get("id"), record.get("timestamp")
    if not isinstance(usage, dict) or not isinstance(key, str) or not isinstance(ts, str):
        return None
    named = message.get("model")
    model = named if isinstance(named, str) else "unknown"
    amounts = _amounts(usage)
    return key, Usage(
        ts=ts,
        session=session,
        agent=agent,
        model=model,
        fast=usage.get("speed") == "fast",
        input=amounts[0],
        output=amounts[1],
        cache_read=amounts[2],
        cache_write_5m=amounts[3],
        cache_write_1h=amounts[4],
        cost_usd=price(model, usage),
    )
