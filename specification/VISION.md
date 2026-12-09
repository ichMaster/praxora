# Vision — Praxora

## In one sentence

Praxora is one application that turns a written specification into released software with Claude Code
agents, and keeps a record of every decision and every validation on the way.

## What we are building

An application that replaces the combination of VS Code, the Claude Code extension and hand-run SDLC
skills. It covers four things:

- **Specification flow:** how a spec is authored, approved and kept true to the code.
- **Delivery pipeline:** issues, execution, review and release, run by agents.
- **Deployment:** gated movement of builds to dev and to production.
- **Tracking:** a decision tracker and a validation tracker for the person who owns the product.

The pipeline and the tracker are not new work. They are extracted from existing repositories: Lumi (the
skills pipeline and the deploy agent), matrix-agora (the same skills; this repository's `.claude/skills/`
are adapted from its copy) and agent-arena-sandbox (the event log, the hooks and the dashboard).

The build order proves the shell before the product. **v0**, the prototype, is a desktop application for daily
work on one project: a Claude Code chat, the project's files and commits and a terminal, then document access,
a simplified decision tracker and a roadmap execution tracker, and at its end the panel that installs the
delivery pipeline in a project and the specification skills with their panel (v0.18–v0.20). The application
contains no pipeline automation and no agent farm: a button that starts a skill sends the skill's command to
the chat. Beside it, the decision log (v0.3) records every decision, and the run monitor (v0.4) records the
delivery pipeline's runs, which the application shows in its Run panel from v0.17. The versions after it add
the pipeline plugin, the specification flow, tracking, decisions and validation, the farm, the server and
deployment.

## For whom

The first versions serve one user, the owner, working on one project on one machine: the Mac until v6,
then a Linux box reached from the Mac. The target is a
server with a web interface, several projects and several users (v6).

## The name

*Praxis* (turning intent into action) joined with *agora*.

## Principles

These rules hold in every version. A design that breaks one of them is wrong.

- **The spec is the source of intent; the code is ground truth.** Every phase starts by reconciling its
  issues against the real implementation.
- **An agent's claim is checked against an independent record.** Hooks and git say what happened; the
  agent only says what it meant.
- **The agent proposes, the human decides.** Every decision is a record with an author.
- **Events are written during the run, never reconstructed afterwards.**
- **Tracking can never fail a pipeline step.** The emitter never raises and the hooks always exit 0.
- **Build by version and phase; release per phase.** The next phase starts only after the previous one
  is released.
- **Server-first.** The client is a thin page from the first version; the server owns all state. The
  window holds no logic, and the same page opens in an ordinary browser.
- **Project-independent.** No project name, branch, issue prefix, path or command is written inside a
  pipeline skill; they come from the project's configuration, `.claude/pipeline/config.yaml`, and its rules
  from `.claude/pipeline/guide.md`. This binds the skills in this repository's `.claude/skills/` from v0.2
  on, and the pipeline plugin from v1.
- **Stop on failure.** A red gate halts the run, and every phase boundary ends with a clean tree.
- **The engine is the Claude Agent SDK.** Praxora implements no agent loop, tools or permissions of its
  own.
- **Gates never call paid APIs.** Models and external services are mocked in tests.

## Non-goals

- A code editor. Manual edits happen in an external editor; every file has an Open in VS Code button.
- An agent engine of its own. The Claude Agent SDK is the engine.
- A CI system of its own. Gates run locally and in the project's existing CI.
- A spec format other than Markdown files in the repository.

## Open questions

- [x] Whether the server stays in Python or moves to the TypeScript SDK when the web client grows.
  **Decided (2026-12-04, D-001): Python** — the reasons and the condition for revisiting it are in
  ARCHITECTURE.md §Tech stack.
- [x] Which credential the Agent SDK session uses. **Decided (2026-12-04, D-002): the owner's Claude
  subscription**, never an API key (ARCHITECTURE.md §Configuration and secrets).
- [ ] How other users authenticate once Praxora serves them (v6): Anthropic's approval to offer
  subscription login, or API keys. Open: D-048, due v6.1.
- [x] Whether the server checks the `Host` and `Origin` headers besides the launch token. **Decided
  (2026-12-07, D-049): it checks them**, from v0.5, so that a leaked token alone does not let a page of
  another site in (ARCHITECTURE.md §Security and access).
- [ ] How a fix reaches Stable while the next phase is half built on the default branch: only between phases,
  or from a branch made from the release tag. To decide before v0.7's issues are generated, since a bug in
  Stable needs it (ARCHITECTURE.md §Testing and CI, the bug log). Open: D-050, due v0.7.
- [x] Whether GitHub is required or the offline flow is the default. **Decided (2026-12-04, D-003): GitHub
  only** — the delivery pipeline runs through GitHub Issues, and there is no offline flow
  (ARCHITECTURE.md §Delivery pipeline).
- [x] Roles and permissions when several users share a project. **Decided (2026-12-04, D-004), for now:
  every user can do everything** — each user has all of the owner's rights; there are no roles or
  permissions.
- [x] Cost limits per run and per agent. **Decided (2026-12-04, D-005), for now: no limits.** Token usage is
  shown (v0.11) but never capped.
- [x] Where the run logs (`runs/<run-id>/events.jsonl`) live. **Decided (2026-12-04, D-006): in the project
  repository, gitignored** — `tracking/runs/` in this repository from v0.4, and the folder the plugin's
  configuration names for other projects from v1 (ARCHITECTURE.md §Event log).
- [x] Where Praxora runs. **Decided (2026-12-04, D-007): in v0, one process on the Mac, in two copies, Stable
  and Dev; from v6.1, the server in a Docker container on a Linux box, where development moves, and the
  window as an application on the Mac** (DEPLOYMENT.md).

## Glossary

- **Owner** — the one human role: approves the spec, makes decisions, confirms manual checks, confirms
  production releases.
- **Agent role** — a configured Claude Code session, not a separate program: spec agent, planner,
  executor, reviewer, release agent. The deploy agent is a small service.
- **Phase** — one roadmap section `vA.B` with a Goal, Tasks, a Definition of Done, Tests and a Status
  line; released as `A.B.0`.
- **Issues file** — `vA.B-issues.md`: a phase decomposed into dependency-ordered issues with acceptance
  criteria. One issue is one commit.
- **Execution report**, **review** — the documents a phase run leaves next to its issues file; the
  **release notes** are a block in `RELEASE.txt` at the repository root.
- **Gate** — an automated check (lint, tests) that must be green before a commit or a release.
- **Manual (owner) check** — a DoD item that needs the running application or a human judgement; it counts
  only when the owner confirms it.
- **Decision** — a record with a question, options, the chosen option, who decided and why.
- **Acceptance criterion** — the unit of validation: pending, claimed, verified, failed or waived.
- **Event log** — one append-only JSONL file per run; every tracker and panel is a reduction of it (v3).
- **Skill event / hook event** — what the agent says a step means, and what the Claude Code harness
  recorded it actually ran.
- **Worktree** — a separate git working tree: one per forked issue in `execute-issues`, one per executor
  in the farm (v5).
- **Wave** — the issues of a phase whose dependencies are done; `execute-issues` runs them at the same
  time, at most three at once by default.
- **Fork** — a subagent that starts with a copy of the orchestrating session's full context.
- **Launch token** — the token generated at each start of the application that guards its API and
  sockets.
- **Stoa** — the one real project Praxora is developed and tested on. A separate repository; neither
  imports anything from the other.
- **Stable / Dev** — Praxora's two copies: Stable is the last tagged release, installed with
  `uv tool install` and used for daily work; Dev is the working tree, run with `uv run praxora` for the
  owner's trial. From v6.1 each is a Docker container on the Linux box with an application on the Mac
  (DEPLOYMENT.md).
- **Trial branch** — a branch of a project onto which Dev's pipeline install may write its unreleased skills
  (v0.13, v0.18), so that they never reach the project's main branch; which branches count is open (D-076).
  The owner's trial makes none (D-075).
- **Run monitor** — the tracker, the hooks and the dashboard that record and show every run of the delivery
  pipeline (v0.4; adopted from agent-arena-sandbox); Praxora's Run panel shows them from v0.17.
- **Bug log** — `specification/implementation/vA.B-bugs.md`, one file per release in use: each failure found
  in daily use, with the steps that reproduce it, its cause, its fix and the release that fixes it. A function
  the owner misses is not a bug but an open record in the decision log.
