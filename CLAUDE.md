# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project state

Praxora is a desktop application that turns a written specification into released software with
Claude Code agents and records every decision and validation on the way. The repository holds no
code yet: only the specifications in `specifications/`. They are the source of intent; read the
relevant section before building anything.

- `specifications/Praxora-Prototype-Specification.md`: what is being built now (v0): scope, API,
  stack, repository layout, implementation phases and steps, what is out of scope.
- `specifications/Praxora-Full-Specification.md`: the target design (v1 to v7) and the principles
  every version must keep.
- Each spec has a Ukrainian copy (`*.uk.md`) with the same structure. A change to one needs the
  same change in the other.

The prototype layout names the spec folder `specification/`; the folder that exists is
`specifications/`.

## Commands

None exist yet. The spec fixes the stack: Python 3.11+, FastAPI and uvicorn, `claude-agent-sdk`
(Python), pywebview, a `pyproject.toml`, with `ruff` for lint and `pytest` for tests. Add the
real commands here once `pyproject.toml` exists.

## Planned architecture (prototype)

One process. `app/main.py` starts a FastAPI server on `127.0.0.1` on a free random port, then
opens a pywebview window on it. Closing the window stops the server, the agent session and the
terminal.

```text
pywebview window -> one page (app/web, plain JS, no build step)
   HTTP /api/*   WS /ws/chat   WS /ws/term
FastAPI server (app/server)
   chat.py  -> claude-agent-sdk -> Claude Code session in the project folder
   files.py -> filesystem, read-only
   git.py   -> git CLI: log, show, diff, status
   term.py  -> PTY
   auth.py  -> launch token
```

Rules that span several modules:

- **The window holds no logic.** The page must also work in an ordinary browser; this is the path
  to the server version (v6). All state lives on the server.
- **Security.** The server binds to localhost only. A token generated at each launch guards every
  `/api/*` endpoint and both sockets. Every path parameter is resolved against the project root
  and rejected if it leaves it.
- **Read-only panels.** Files and Commits never write. No commit, checkout, reset or push from the
  interface; git writes go through the chat or the terminal.
- **The engine is the Agent SDK.** Praxora implements no agent loop, tools or permissions of its
  own. The chat session must load the project and user setting sources, or the SDK loads no
  skills, `CLAUDE.md`, hooks or slash commands. Permission prompts go through the SDK's
  tool-approval callback.
- **Chat socket protocol.** Client to server: `prompt`, `permission_response`, `interrupt`,
  `set_mode`, `resume`. Server to client: `text_delta`, `tool_use`, `tool_result`,
  `permission_request`, `turn_end`, `error`.
- **Page libraries** (xterm.js, highlight.js, markdown-it, diff2html) are vendored into
  `app/web/vendor/`; no framework, no bundler.
- **Tests** run the file and git services against a temporary git repository and the chat against
  a fake SDK client. No test calls a paid API.

## Build order

Phase 1 is built in eight steps, riskiest first: skeleton, chat text only, chat tools and
permissions, files, commits, terminal, chat comfort, then a week of own use. Phases 2 to 4
(Documents, Decisions, Roadmap) each add one server module (`documents.py`, `decisions.py`,
`roadmap.py`) and one panel. Project data for these lives under `.praxora/` in the target project
(`documents.yaml`, `decisions.jsonl`).

The prototype's "Out of scope" section is a hard fence: no code editing, no event log or hooks,
no agent farm or worktrees, no git writes from the interface, one project and one terminal per
window, no auth beyond the launch token.

## Development method

The prototype is developed and tested on a separate real project, Stoa. Praxora and Stoa import
nothing from each other. Every return to VS Code or manual workaround is logged in one line with
its reason in `docs/FRICTION.md`; those lines become the next phase's issues.
