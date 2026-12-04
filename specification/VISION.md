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

The build order proves the shell before the product. **v0**, the prototype, is a desktop application for
daily work on one project: a Claude Code chat, the project's files and commits and a terminal, then
document access, a simplified decision tracker and a roadmap execution tracker. It contains no pipeline
automation, event log or agent farm. The versions after it add the pipeline plugin, tracking, decisions
and validation, the specification flow, the farm, the server and deployment.

## For whom

The first versions serve one user, the owner, working on one project on one machine. The target is a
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
- **Project-independent.** No project name, issue prefix or path is written inside a pipeline skill;
  they come from project configuration. This binds the pipeline plugin from v1 on. The skills in this
  repository's `.claude/skills/` build Praxora itself and name its own paths until v1 extracts them.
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

- [ ] Whether the server stays in Python or moves to the TypeScript SDK when the web client grows.
- [ ] Whether GitHub is required or the offline flow is the default.
- [ ] Roles and permissions when several users share a project.
- [ ] Cost limits per run and per agent.

## Glossary

- **Owner** — the one human role: approves the spec, makes decisions, confirms manual checks, confirms
  production releases.
- **Agent role** — a configured Claude Code session, not a separate program: spec agent, planner,
  executor, reviewer, release agent. The deploy agent is a small service.
- **Phase** — one roadmap section `vA.B` with a Goal, Tasks, a Definition of Done, Tests and a Status
  line; released as `A.B.0`.
- **Issues file** — `vA.B-issues.md`: a phase decomposed into dependency-ordered issues with acceptance
  criteria. One issue is one commit.
- **Execution report**, **review**, **release notes** — the documents a phase run leaves in the
  repository next to its issues file.
- **Gate** — an automated check (lint, tests) that must be green before a commit or a release.
- **Manual (owner) check** — a DoD item that needs the running application or a human judgement; it counts
  only when the owner confirms it.
- **Decision** — a record with a question, options, the chosen option, who decided and why.
- **Acceptance criterion** — the unit of validation: pending, claimed, verified, failed or waived.
- **Event log** — one append-only JSONL file per run; every tracker and panel is a reduction of it (v2).
- **Skill event / hook event** — what the agent says a step means, and what the Claude Code harness
  recorded it actually ran.
- **Worktree** — a separate git working tree; in the farm, one per executor (v5).
- **Launch token** — the token generated at each start of the application that guards its API and
  sockets.
- **Stoa** — the one real project Praxora is developed and tested on. A separate repository; neither
  imports anything from the other.
- **Stable copy / dev copy** — the last tagged release of Praxora, used for daily work, and the working
  tree where the next version is built.
- **Trial branch** — a temporary Stoa branch, in a separate worktree, on which a dev copy is tried; it is
  deleted after the trial and not merged.
- **Friction log** — `docs/FRICTION.md`: one line per return to VS Code or manual workaround, with its
  reason; these lines become the issues of the next phase.
