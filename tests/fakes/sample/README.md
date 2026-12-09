# Sample

A small project kept for recording chat sessions (`uv run python -m tests.fakes.record`). The recording
command copies it to a temporary folder outside any repository and runs a real session there, so the agent
reads and edits the copy, never this folder.

- `greet.py` says hello.
- `todo.md` lists what is left to do.
