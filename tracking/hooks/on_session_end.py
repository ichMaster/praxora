"""`SessionEnd` hook: a run its session left open is closed with `run.aborted`.

    python3 -I "$CLAUDE_PROJECT_DIR/tracking/hooks/on_session_end.py"    # the hook's JSON on stdin

The active run is aborted only when it is still open (no `run.end` or `run.aborted`; a held step and a torn
last line included) and this session wrote into it: `on_tool_use.py` stamps each `tool.used` with its
session's id, so a run another session drives in the same repository is left alone. A torn last line is
ended first, so `run.aborted` is a line of its own; then `current` is released. `Stop` is not used: it fires
after every response, and would abort a run that waits for the owner. It prints nothing and exits 0 on any
input.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

EMITTER = "hook:on-session-end"

#: The longest line the hook reads; a longer one is skipped unparsed (the tracker's `MAX_LINE_BYTES`).
MAX_LINE = 4096


def owned(lines: list[str], session: str) -> bool:
    """Whether the session `session` wrote into the run: a `tool.used` with its id."""
    for line in lines:
        if session not in line or len(line) > MAX_LINE:
            continue
        try:
            event = json.loads(line)
        except Exception:  # noqa: BLE001 - one line never stops the hook
            continue
        if isinstance(event, dict) and event.get("type") == "tool.used":
            data = event.get("data")
            if isinstance(data, dict) and data.get("session") == session:
                return True
    return False


def main() -> int:
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
        from tracking.tracker import emit, paths, run

        payload = json.loads(sys.stdin.read() or "{}")
        session = payload.get("session_id") if isinstance(payload, dict) else None
        if not isinstance(session, str) or not session:
            return 0
        info = run.pending()
        if info is None or info.closed_by_session is not None:
            return 0
        log = paths.events_path(info.run_id)
        if not owned(log.read_text(encoding="utf-8", errors="replace").splitlines(), session):
            return 0
        emit.seal(log)
        why = payload.get("reason")
        reason = f"the session ended ({why}) with the run open" if isinstance(why, str) and why else (
            "the session ended with the run open"
        )
        if emit.emit("run.aborted", emitter=EMITTER, status="fail", data={"reason": reason}):
            run.release(info.run_id)
    except BaseException:  # noqa: BLE001, S110 - the hook never disturbs the session it watches
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
