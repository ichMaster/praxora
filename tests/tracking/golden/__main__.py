"""Check, or write, each golden run's `state.json`: the reducer's output at the run's fixed moment.

    uv run python -m tests.tracking.golden          # name each state.json that differs
    uv run python -m tests.tracking.golden --write  # write them

A `state.json` changes only when the reducer's output is meant to change; the tests read it, never write it.
"""

from __future__ import annotations

import json
import sys

from tests.tracking.conftest import GOLDEN, GOLDEN_RUNS, golden_lines, golden_now
from tracking.tracker.reduce import reduce


def text(name: str) -> str:
    return json.dumps(reduce(golden_lines(name), golden_now(name)), indent=2, ensure_ascii=False) + "\n"


def main(argv: list[str]) -> int:
    write = "--write" in argv
    differ = 0
    for name in GOLDEN:
        target = GOLDEN_RUNS / name / "state.json"
        fresh = text(name)
        if target.is_file() and target.read_text(encoding="utf-8") == fresh:
            continue
        differ += 1
        if write:
            target.write_text(fresh, encoding="utf-8")
        print(f"{'wrote' if write else 'differs'}: {target}")
    return 0 if write or not differ else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
