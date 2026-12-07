"""The run monitor's tracker (v0.4, adopted from agent-arena-sandbox's `codegen/tracker/`).

Every run of the delivery pipeline is one append-only file, `tracking/runs/<run-id>/events.jsonl`
(specification/CONTRACTS.md §The event log):

- `paths`: the runs folder of the main working tree, so a fork in a worktree writes the same log;
- `schema`: the envelope, the catalogue and the scope each level needs;
- `redact`: credential-shaped values removed before anything is written;
- `emit`: one event appended as one line, never raising;
- `run`: a run's start, its resume or replacement, and its end.

Standard library only, and nothing from `app/`: the skills and the hooks run it with `python3`.
"""
