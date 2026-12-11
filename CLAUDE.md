# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Specification

Read these before planning work; they are the project's contract with itself.

- **[specification/VISION.md](specification/VISION.md)** — what Praxora is, for whom, the principles, the
  non-goals, the open questions and the glossary. A request that violates a non-goal is a conversation,
  not a task.
- **[specification/ARCHITECTURE.md](specification/ARCHITECTURE.md)** — the server and its page, the chat,
  files, commits and terminal, the server API, documents, decisions, the execution tracker, the target
  design (v1–v8), the **contracts**, security, and the acceptance gates.
- **[specification/ROADMAP.md](specification/ROADMAP.md)** — nine versions (v0 Prototype … v8
  SDLC improvements); each v0 phase `vA.B` has Goal, Tasks, DoD and Tests. Build phases strictly in order and
  check each against its DoD before moving on. v1–v8 carry an outline of their phases;
  each phase is written in full (Goal, Tasks, DoD, Tests) before its version starts, answering the questions
  of `.claude/pipeline/guide.md` §Writing a version.
- **[specification/ACCESS.md](specification/ACCESS.md)** — the access table: what each route and socket
  may write and which git operations it may run.
- **[specification/CONTRACTS.md](specification/CONTRACTS.md)** — the data contracts: every route's request
  and response, every socket message, every file format.
- **[specification/DEPLOYMENT.md](specification/DEPLOYMENT.md)** — how Praxora itself runs: the Stable and Dev
  copies on the Mac in v0; in v6.1 the move to a Linux box, with the server in a Docker container and the
  window as an application on the Mac; and the projects' deployment (v7).
- **[specification/UX.md](specification/UX.md)** — the client's functionality: every screen, what the
  owner can do on it, and its states. The page's tasks follow it.
- **`specification/features/`** — proposed features, each with its design and its placement. Nothing is
  built from one until a roadmap phase names it.
- **`specification/design/`** (from v0.1) — the brief for Claude Design and the approved handoff, the
  source of truth for the page's look. **`specification/TESTING.md`** (from v0.2) — the testing strategy
  and the format of the per-phase testing document.

**`specification/history/` is frozen.** The original Full and Prototype specifications and their Ukrainian
copies are kept for history only: never update them, never treat them as a source of truth, and never
require changes to stay in sync with them. The specification is English only.

## Project status

The repository holds the specification, the delivery skills (project-independent, with Praxora's values and
rules in `.claude/pipeline/`), the testing strategy with its test setup (pytest, Playwright over the page, the
shared fixtures; both gates run), the page of v0.1 (`app/web/`, its screens on sample data), the decision log
of v0.3 (`tracking/decisions/`, `.praxora/decisions.jsonl`, the generated `specification/DECISIONS.md` and the
`/decision` skill), the run monitor of v0.4 (`tracking/tracker/`, `tracking/hooks/`, `tracking/dashboard/`, the
runs in `tracking/runs/`), and the skeleton of v0.5: the one process (`app/main.py`, `praxora`: the server on
`127.0.0.1` at a free port and the pywebview window on it, with the launch token), the server (`app/server/`:
the token and `Host`/`Origin` guard, the access table `access.toml`, the settings, the projects folder, the
clone and the open project) and the page served from it (the project list, Add from GitHub, the project window
with its docks and the theme), and the chat of v0.6: one Agent SDK session per open project on the
subscription (`app/server/chat.py`, `WS /ws/chat`, the trust step before a project's own `.claude/` settings
load), its replies streamed into the Chat tab as Markdown with highlighted code (markdown-it and highlight.js
vendored), and the tools and permissions of v0.7: each tool call a card with its result, Edit and Write with
their diff, a subagent's calls under its Agent card, the owner's permission prompt (Allow, Allow with rule,
Deny with a note) through the SDK's tool-approval callback, the four permission modes, the rules kept in the
project's `.claude/settings.local.json`, and the recording command (`tests/fakes/record.py`) with the first
recorded script; the other screens keep their sample data. The next phase is v0.8 (Files).

Latest release: v0.7.0 (phase v0.7 — Chat: tools and permissions).

## Layout and commands

The planned layout is in ARCHITECTURE.md §Repository layout: `app/main.py` (the one process),
`app/server/` (FastAPI modules), `app/web/` (the page, vendored libraries), `tracking/` (the decision log,
v0.3, and the run monitor, v0.4), `tests/` (the shared fixtures in `tests/conftest.py`). Python 3.11+ with uv
(`uv sync` creates the environment).

- **Stable:** `praxora`, installed with `uv tool install` from a release tag.
- **Dev:** `uv run praxora`, from this repository.
- **From v6.1:** both run as Docker containers on a Linux box, with applications on the Mac
  (specification/DEPLOYMENT.md).
- **The run monitor** (from v0.4): `tracking/dashboard/start.sh [--port N] [--open]` starts its dashboard in the
  background and `tracking/dashboard/stop.sh [--port N]` stops it (or `uv run python -m tracking.dashboard
  [--port N]` in the foreground); it serves on `127.0.0.1:8420`; it shows the active `/ship-phase` run live
  from `tracking/runs/`, and an earlier run from its Run menu or its History, and writes nothing. A run's health: the header names where the run is, what
  waits for the owner, and any line set aside or torn; the failure surface lists what was sent back, failed,
  blocked or asked. `uv run python -m tracking.tracker.reconcile [<run-id>]` writes the run's
  `reconcile.md`: where the skills' events, the hooks' `tool.used` events and git disagree, never a gate;
  `/ship-phase` runs it through `runs.reconcile` after each phase's release and at the end of the run (D-059).
  `uv run python -m tracking.tracker.replay <events.jsonl>` replays a recorded run into a new one.
  The delivery skills write the events through `runs.emit` of `.claude/pipeline/config.yaml`, and
  `/ship-phase` starts, resumes and ends the run through `runs.run`: at its start it asks whether to resume an
  unfinished run or start a new one. An event never stops a step. How to watch a phase's run and reconcile it:
  [docs/RUN-MONITOR.md](docs/RUN-MONITOR.md).

Both copies list the projects in `projects_dir` from `~/.praxora/config.toml`.

## Acceptance gates

Automated gates need no network and no paid API: the chat runs against a fake SDK client, and the file and
git services run against a temporary git repository.

| Gate | Command | When |
|---|---|---|
| Lint | `uv run ruff check .` | any Python change |
| Tests | `uv run pytest` (one test: `uv run pytest tests/test_x.py::test_name`) | any Python change |

- **Both gates run on every change** from v0.2 on; ruff and pytest are dev dependencies in `pyproject.toml`.
  Tests never write to the real home folder: an autouse fixture points `HOME` at a temporary folder.
- **The design checks** run inside `uv run pytest`: the page's tokens, base sheet, colours, fonts, icons and
  sizes against the design handoff, and each screen's drift from its handoff screenshot within a baseline in
  `tests/design/drift.json` (TESTING.md §The design checks). `uv run python -m tests.design.report` writes
  the drift report; `--lower` lowers a baseline the page now beats; a baseline is raised only by the owner's
  decision (`--only <screen> --raise D-###`).
- **Manual gates:** the ROADMAP DoD items marked **Manual (owner)** need the running application, a real
  Claude session or Stoa. Claude may run read-only checks from the terminal; everything in the window, in
  a live Claude session or on Stoa is done or confirmed by the owner.

## Rules that are easy to break

- **The window holds no logic.** The page renders what the server sends and must work in an ordinary
  browser; all state lives on the server.
- **Localhost and the launch token.** The server binds to `127.0.0.1` only; the token generated at each
  launch guards every `/api/*` route and every socket. It reaches the page only in the URL fragment
  (`/#<token>`), never in a query string, and never goes into a log, argv or a commit; the window's Copy
  browser link puts it on the clipboard only when the owner asks.
- **The update notice.** The owner may edit the project in VS Code or the terminal while Praxora runs. A view
  never updates by itself after a change: the server sends the change set over `/ws/events`, and the page
  waits for the owner's Update (ARCHITECTURE §Change detection). The chat, the Decisions queue (v0.15), the Run
  panel (v0.17) and the runs in the Spec panel (v0.19) are live: they show a turn, a question or a run as it
  happens.
- **The path rule.** Every path parameter is resolved against the project root and rejected if it leaves
  it.
- **The access table.** A route writes to the project and runs git only as
  [specification/ACCESS.md](specification/ACCESS.md) lists; the server enforces the same table from
  `app/server/access.toml`. No route changes the git state of an existing repository; the clone route only
  creates a new one in the projects folder. Through the chat the user may have the agent run any git
  command; each terminal is a real shell. A new route, or a new write, updates ACCESS.md,
  `access.toml` and the test in the same commit.
- **The engine is the Agent SDK.** No agent loop, tools or permissions of Praxora's own. The session loads
  the project, local and user setting sources (the project's two once trusted); tool approval goes through
  the SDK's callback, never around it.
  The permission model is the VS Code extension's, bypass permissions included. One chat per window; the
  agent's own subagents run inside it.
- **The subscription, never an API key.** The CLI's environment is cleared of `ANTHROPIC_*` and
  `CLAUDE_CODE_USE_*`, and the session stops unless `system/init` reports `apiKeySource == "none"`.
- **No paid calls in tests.** The chat is tested against a fake SDK client.
- **Page libraries are vendored** in `app/web/vendor/`: no framework, no bundler, no CDN. Agent replies,
  files and diffs are never rendered as raw HTML.
- **Praxora and Stoa import nothing from each other.** The owner's trial is of this repository's build (Dev),
  with a project of the owner's choice open in it; the pipeline makes no trial branch of another project, and
  a trial never touches Stable.
- **The project's hooks** (`.claude/hooks/project_hooks.py`, registered in `.claude/settings.json`): before
  an Edit or Write, `protect` refuses `specification/history/`, a design handoff folder
  (`specification/design/design_handoff_*/`), `uv.lock`, which only `uv lock` changes, and
  `.praxora/decisions.jsonl` with `specification/DECISIONS.md`, which only `/decision` writes; after an edit of
  a `.py` file, `lint` runs `ruff check` on it and hands the findings back. The same file enables the plugins
  installed for the project (docs/ANTHROPIC-ENGINEERING-SKILLS.md §5.4).

## Contracts

The list lives in **ARCHITECTURE.md §Contracts** (the HTTP API; the chat, terminal and events socket
messages; the launch token rule; `~/.praxora/config.toml`; `~/.praxora/settings.json`; the environments;
the event log; the path rule; the access table; the Agent SDK session options; `documents.yaml`; the
decision record; the roadmap format; the pipeline configuration), and the shapes are written out in **specification/CONTRACTS.md**.
Changing one updates ARCHITECTURE.md, CONTRACTS.md and the test that pins it, in the same commit.

## Delivery workflow (skills)

`.claude/skills/` holds a spec-driven pipeline adapted from matrix-agora. The skills are project-independent:
no skill names a project, branch, path or command. They read Praxora's values from
**`.claude/pipeline/config.yaml`** (the issue prefix, the spec paths, the gates, the trial project and its
branches, the installed release) and its rules for them from **`.claude/pipeline/guide.md`** (how each
component is built, the review checklist, the security invariants, where each phase is tried). A value or a
rule changes there, never in a skill; `tests/contract/test_pipeline_config.py` fails on a skill that names one.
v1 packages the skills as a plugin (ROADMAP §v1).

- **Issues:** each ROADMAP phase `vA.B` becomes `specification/implementation/vA.B-issues.md`. Issue ids are
  `PRAX-###`, numbered globally and never reset. From v0.7 a failure in daily use is a bug in
  `specification/implementation/vA.B-bugs.md` of the release in use; each open bug becomes an issue of the
  next phase, unless the owner carries it to a named phase, and is marked with that issue. A missing function
  is an open record in the decision log, not a bug.
- **Implementation:** `/execute-issues` runs a phase's issues in waves by the issues file's dependency
  table: the issues of a wave run at once, each in a forked subagent with the full context in its own git
  worktree, and their commits are merged one at a time with the gates rerun on the result. Each issue is
  one commit. Each phase is then reviewed, and the fix-now findings are fixed.
- **Releases:** phase `vA.B` ships as `A.B.0` (tag `vA.B.0`); post-release fixes bump the last digit of the
  latest release (`0.9.0` → `0.9.1`, whichever phase they fix). From `v0.7.0` on, the latest tag is
  **Stable**, the copy the owner works with; switching it is the owner's step (`uv tool install --force
  git+ssh://git@github.com/ichMaster/praxora@vA.B.C`; from v6.1 `praxora-deploy stable vA.B.C` on the Linux
  box).
- **Testing:** [specification/TESTING.md](specification/TESTING.md) is the strategy. Three skills write one
  document per phase, `specification/implementation/vA.B-testing.md`, from v0.3 on:
  - `/test-plan` maps every DoD item to a test or an owner check before the issues;
  - `/owner-trial` hands the owner the phase's checklist for this repository's build and records the answers;
  - `/test-audit` checks the tests before the review.
- **Decisions** (from v0.3): every decision of the project is a record of `.praxora/decisions.jsonl`, and
  `specification/DECISIONS.md` is generated from it, never edited by hand. `/decision` opens, answers,
  records, supersedes and lists them, only through `uv run python -m tracking.decisions`; only the
  orchestrating session runs it, never a fork. The delivery skills record the owner's answers through it
  (`.claude/pipeline/guide.md` §Decisions), and `/generate-issues vA.B` does not start while a decision due at
  `vA.B` or before it is open (`/decision due vA.B`).
- **The project's skills first** (decided 2026-12-06, D-026). For the delivery work — a phase's test plan, issues,
  execution, trial, test audit, review and release, a design question, the specification — use the skills in
  `.claude/skills/`, also when the request is in plain words. A skill of Anthropic's plugins (`engineering:*`
  and the like) is used only when a project skill calls it through `optional_skills` in
  `.claude/pipeline/config.yaml`, when the owner names it, or for work no project skill covers. Anthropic's
  `engineering` plugin is optional: a step uses it where the configuration names it and the session lists it,
  and runs the same without it.
- **GitHub only.** `/ship-phase <selector>` (a phase `vA.B`, a version `vA`, or a range) runs `/test-plan` →
  `/generate-issues` → `/upload-issues` → `/execute-issues` → **the owner tries the build** (`/owner-trial`) →
  `/test-audit` → `/review-and-fix-issues vA.B` → (in the last phase of each version in the plan)
  `/review-and-fix-issues vA` → `/release-version` for each phase. So every phase is reviewed
  (`vA.B-code-review.md`), and every version of the plan once more, as one whole, before its last phase's
  release (`vA.B-version-code-review.md`, only HIGH and MEDIUM fixed); the fixes ship in that phase's release
  (D-064). Which of these checks a phase runs, and how thoroughly the issues are run, is the owner's setting
  in `.claude/pipeline/config.yaml` (`ship_phase_steps`: each check on or off, the severities each review
  fixes and the tests after each fix; `execute_issues`: forks, attempts, a fork's tests, the gates on the
  merged result; D-073). A preset of `ship_phase_presets` changes them for one run: `/ship-phase vA.B --preset
  <name>` (D-078). A plain `/ship-phase` takes the default preset, `review_only_the_built_phase` (after the
  owner's trial, only the code review of the phase it built, with its HIGH and MEDIUM fixes, each running only
  its own files' tests and every gate once after the last); `/ship-phase-full-check` runs it with every check,
  the whole version's review included, and `/ship-phase-fastest` with no check and the issues run the fastest
  way (D-082). Before each release `/ship-phase` runs every gate, the whole test suite, on the commit to be
  released, when `all_gates_before_release` is on (D-084). What each command runs, step by step:
  `.claude/pipeline/ship-phase-commands.md`. `/harden-findings` runs only on its own. There is no offline
  flow: the work needs `gh` logged in and the GitHub remote.
- **Who releases:** versions are bumped and tagged only by `/release-version`, `/ship-phase` or
  `/harden-findings --release`.
