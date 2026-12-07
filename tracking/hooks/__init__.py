"""The run monitor's Claude Code hooks (specification/CONTRACTS.md §The event log, "The hooks").

`on_tool_use.py` (`PostToolUse`) records what each Bash, Write and Edit call did; `on_session_end.py`
(`SessionEnd`) closes a run its session left open. Each runs as `python3 -I <path>`, imports the tracker by
its path, prints nothing and exits 0 whatever happens: the monitor must never disturb the session it watches.
Standard library only.
"""
