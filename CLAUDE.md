# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Specification

Read these before planning work; they are the project's contract with itself.

- **[specification/VISION.md](specification/VISION.md)** — what Praxora is, for whom, the principles, the
  non-goals, the open questions and the glossary. A request that violates a non-goal is a conversation,
  not a task.
- **[specification/ARCHITECTURE.md](specification/ARCHITECTURE.md)** — the one-process design, the chat,
  files, commits and terminal, the server API, documents, decisions, the execution tracker, the target
  design (v1–v7), the **contracts**, security, and the acceptance gates.
- **[specification/ROADMAP.md](specification/ROADMAP.md)** — eight versions (v0 Prototype … v7
  Deployment); each v0 phase `vA.B` has Goal, Tasks, DoD and Tests. Build phases strictly in order and
  check each against its DoD before moving on. The phases of v1–v7 are written before each version starts.

**`specification/history/` is frozen.** The original Full and Prototype specifications and their Ukrainian
copies are kept for history only: never update them, never treat them as a source of truth, and never
require changes to stay in sync with them. The specification is English only.

## Project status

The repository holds the specification and the delivery skills; no application code exists yet. The next
phase is v0.1 (Skeleton).

Latest release: none yet.

## Layout and commands

The planned layout is in ARCHITECTURE.md §Repository layout: `app/main.py` (the one process),
`app/server/` (FastAPI modules), `app/web/` (the page, vendored libraries), `tests/`, `docs/FRICTION.md`.
Python 3.11+ with uv; `pyproject.toml` arrives with v0.1.

## Acceptance gates

Automated gates need no network and no paid API: the chat runs against a fake SDK client, and the file and
git services run against a temporary git repository.

| Gate | Command | When |
|---|---|---|
| Lint | `uv run ruff check .` | any Python change |
| Tests | `uv run pytest` (one test: `uv run pytest tests/test_x.py::test_name`) | any Python change |

- **Before v0.1** there is no `pyproject.toml`, so the gates are `n/a`, not passed. ruff and pytest are dev
  dependencies, added by the issue that creates `pyproject.toml`.
- **Manual gates:** the ROADMAP DoD items marked **Manual (owner)** need the running application, a real
  Claude session or Stoa. Claude may run read-only checks from the terminal; everything in the window, in
  a live Claude session or on Stoa is done or confirmed by the owner.

## Rules that are easy to break

- **The window holds no logic.** The page renders what the server sends and must work in an ordinary
  browser; all state lives on the server.
- **Localhost and the launch token.** The server binds to `127.0.0.1` only; the token generated at each
  launch guards every `/api/*` route and both sockets. It never goes into a log, argv or a commit.
- **The path rule.** Every path parameter is resolved against the project root and rejected if it leaves
  it.
- **Read-only panels.** Files and Commits never write; the git service runs only `log`, `show`, `diff` and
  `status`. Git writes happen through the chat or the terminal.
- **The engine is the Agent SDK.** No agent loop, tools or permissions of Praxora's own. The session loads
  the project and user setting sources; tool approval goes through the SDK's callback, never around it.
- **No paid calls in tests.** The chat is tested against a fake SDK client.
- **Page libraries are vendored** in `app/web/vendor/`: no framework, no bundler, no CDN. Agent replies,
  files and diffs are never rendered as raw HTML.
- **Praxora and Stoa import nothing from each other.** A trial runs on a Stoa trial branch in a separate
  worktree, never on Stoa's main branch, and never touches the stable copy.

## Contracts

The list lives in **ARCHITECTURE.md §Contracts** (the HTTP API, the chat and terminal socket messages, the
launch token rule, the path rule, the read-only rule, the Agent SDK session options, `documents.yaml`, the
decision record, the roadmap format). Changing one updates ARCHITECTURE.md and the test that pins it, in
the same commit.

## Delivery workflow (skills)

`.claude/skills/` holds a spec-driven pipeline adapted from matrix-agora. v1 extracts it into a
project-independent plugin (ROADMAP §v1).

- **Issues:** each ROADMAP phase `vA.B` becomes `specification/implementation/vA.B-issues.md`. Issue ids are
  `PRAX-###`, numbered globally and never reset. `docs/FRICTION.md` lines become issues of the next phase.
- **Implementation:** each issue is one commit. Each phase is then reviewed, and the fix-now findings are
  fixed.
- **Releases:** phase `vA.B` ships as `A.B.0` (tag `vA.B.0`); post-release fixes bump the last digit
  (`A.B.1`, …). From `v0.3.0` on, the latest tag is the **stable copy** the owner works with; switching it
  is the owner's step.
- **GitHub flow:** `/ship-phase <selector>` (a phase `vA.B`, a version `vA`, or a range) runs
  `/generate-issues` → `/upload-issues` → `/execute-issues` → **the owner tries the build on Stoa** →
  `/review-and-fix-issues` → `/release-version` for each phase, then `/harden-findings` at the end of the
  run.
- **Offline flow:** `/ship-solution` runs `/reconcile-issues` → `/execute-issues-file` →
  `/review-and-fix-issues` → `/release-version` over issues files that already exist.
- **Who releases:** versions are bumped and tagged only by `/release-version`, `/ship-phase`,
  `/ship-solution` or `/harden-findings --release`.
