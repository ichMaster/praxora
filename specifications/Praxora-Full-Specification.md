# Praxora — Full Version Specification

2026-12-04 · Vitalii Bondarenko

## Purpose and scope

Praxora turns a written specification into released software with a farm of Claude Code agents, and records every decision and every validation on the way. It replaces the combination of VS Code, the Claude Code extension and hand-run SDLC skills with one application.

It covers four things:

- **Specification flow**: how a spec is authored, approved and kept true to the code.
- **Delivery pipeline**: issues, execution, review, release, run by agents.
- **Deployment**: gated movement of builds to dev and to production.
- **Tracking**: a decision tracker and a validation tracker for the person who owns the product.

The first version serves one user and one project on one machine. The target is a server with a web interface, several projects and several users.

The pipeline and the tracker are not new work. They are extracted from two existing repositories: Lumi (the skills pipeline and the deploy agent) and agent-arena-sandbox (the event log, the hooks and the dashboard).

## Principles

These rules hold in every version. A design that breaks one of them is wrong.

1. **The spec is the source of intent; the code is ground truth.** Every phase starts by reconciling its issues against the real implementation.
2. **An agent's claim is checked against an independent record.** Hooks and git say what happened; the agent only says what it meant.
3. **The agent proposes, the human decides.** Every decision is a record with an author.
4. **Events are written during the run, never reconstructed afterwards.**
5. **Tracking can never fail a pipeline step.** The emitter never raises and the hooks always exit 0.
6. **Build by version and phase; release per phase.** The next phase starts only after the previous one is released.
7. **Server-first.** The client is a thin page from the first version; the server owns all state.
8. **Project-independent.** No project name, issue prefix or path is written inside a skill; they come from project configuration.
9. **Stop on failure.** A red gate halts the run, and every phase boundary ends with a clean tree.

## Roles

One human role and six agent roles. An agent role is a configured Claude Code session, not a separate program.

| Role | Who | Responsibility |
| --- | --- | --- |
| Owner | Human | Approves the spec, makes decisions, confirms manual checks, confirms production releases |
| Spec agent | Agent | Drafts the spec from the owner's intent, reconciles it with the code |
| Planner | Agent | Decomposes a roadmap phase into dependency-ordered issues with acceptance criteria |
| Executor | Agent, many | Implements one issue in its own worktree: code, tests, gates, one commit |
| Reviewer | Agent | Reviews a finished phase in a fresh session, ranks findings, fixes the fix-now ones |
| Release agent | Agent | Bumps the version, writes the changelog, tags |
| Deploy agent | Service | Moves green builds to dev and confirmed tags to production |

## Architecture

One server owns the sessions, the pipeline and the log. The client is a web page that renders what the server sends.

```text
 Client  (one web page; a pywebview window locally, a browser remotely)
    |
    |  HTTP /api/*   +   WebSocket (chat, terminal, live state)
    v
 Server  (FastAPI)
    |-- Session manager ---> Claude Agent SDK ---> agent sessions, one per worktree
    |-- Pipeline runner ---> skills plugin + project configuration
    |-- Tracker -----------> events.jsonl (append-only) --> reduce --> state
    |-- Hooks -------------> independent record of every tool call
    |-- Git service -------> log, diff, worktrees, tags
    |-- Terminal service --> one PTY per terminal
    v
 Storage
    |-- project repository:  specification/, issues, reports, code
    |-- runs/<run-id>/events.jsonl
```

- **The engine is the Claude Agent SDK.** Praxora does not implement an agent loop, tools or permissions of its own.
- **State is derived.** Every panel is a reduction of the event log plus git; the server keeps no second copy that can drift.
- **Documents live in the repository** as Markdown: the spec, the issues files, the execution and review reports.
- **The server is the same program locally and remotely.** Moving to a host adds authentication and project isolation, not a rewrite.

## Specification flow

A spec is written in a guided dialogue, approved by the owner, and changed only through recorded proposals.

1. **Intake.** The owner states the idea in chat. The spec agent asks questions one topic at a time; each answer is stored as a decision record.
2. **Mission.** `specification/MISSION.md`: goals, principles and non-goals. The non-goals are the scope fence for every later step.
3. **Architecture.** `specification/ARCHITECTURE.md`: mechanisms and a Contracts section. A contract is any seam that a test pins.
4. **Roadmap.** `specification/ROADMAP.md`: versions and phases in build order. Each phase carries a Goal, Tasks, a Definition of Done, Tests and a Status line.
5. **Feature documents.** `specification/features/*.md` for a feature too large for a roadmap section.
6. **Approval gate.** The owner approves each document. The approval is a decision record; nothing is built from an unapproved spec.
7. **Change.** After approval, a spec change is a proposal with a diff and a reason. A contract change carries the architecture update and its pinning test in the same issue.
8. **Reconcile.** Before each phase the spec agent compares the spec with the code and earlier review notes. Where they differ, the code wins and the spec is corrected.

## Delivery pipeline

Each roadmap phase passes through six steps in a fixed order, and a hardening sweep closes the run.

| Step | Skill | Output |
| --- | --- | --- |
| 1 | `generate-issues` | A dependency-ordered issues file with acceptance criteria per issue |
| 2 | `reconcile-issues` | The same file corrected against the real code, with dated marks |
| 3 | `upload-issues` (optional) | GitHub issues with labels and dependencies |
| 4 | `execute-issues` | One commit per issue, gates green, an execution report |
| 5 | `review-and-fix-issues` | A ranked review document; fix-now findings fixed with regression tests |
| 6 | `release-version` | Version bump, changelog, tag `A.B.0` |
| End of run | `harden-findings` | Deferred HIGH and MEDIUM findings fixed, a patch release |

- **Two orchestrating skills** sequence the steps: `ship-phase` with GitHub and `ship-solution` offline from existing issues files.
- **Hand-offs are gated.** Release happens only when fix-now items are committed, the gates are green and the owner has confirmed the manual checks.
- **Skills ship as one plugin.** A project supplies a configuration file: issue prefix, gate commands, source directories, spec paths.
- **Gates never call paid APIs.** Models and external services are mocked in tests.

## Agent farm

The farm runs the issues of one phase in parallel; phases themselves stay sequential.

- **Scheduler.** It reads the dependency tree from the issues file. An issue becomes ready when all its dependencies are merged.
- **Isolation.** Each executor works in its own git worktree with its own SDK session.
- **Merge queue.** Finished issues are integrated one at a time. The gates run again on the merged result; on a conflict or a red gate the issue goes back to its executor.
- **Concurrency limit.** Configurable per project, three executors by default.
- **Identity.** Every event carries the agent id and the worktree, so the log always shows who did what.
- **Independent review.** The reviewer runs in a fresh session that has not seen the implementation being reviewed.
- **Human in the loop.** A question from an agent goes to the owner's decision queue. An agent waiting for an answer blocks only its own issue.

## Event log

One append-only JSONL file per run is the backbone; every tracker and every panel is a reduction of it.

Three sources write down what happened, and each records something the others cannot.

| Source | Written by | Records |
| --- | --- | --- |
| Skill events | The agent, at each transition in a skill | What a step means: issue, attempt, test counts, findings, tags |
| Hook events | The Claude Code harness, on every tool call | What was actually run or written; the agent cannot skip it |
| Git | Commits and tags | What landed |

- **Tree.** run, phase, version, step, issue. Every node has a start, an end, a status and a payload.
- **Write rules.** One write per line, schema-validated, credential-shaped values redacted, at most 4096 bytes.
- **Reconcile report.** It compares skill events, hook events and git, and reports where they disagree.
- **Required for the farm.** Hook events carry the issue and the agent id, and skill events are emitted at the transition, not batched after the work.
- **New event families.** `decision.*`, `criterion.*`, `spec.*` and `deploy.*` join the existing pipeline events.

## Decision tracker

A decision is a first-class record in the event log, not a sentence lost in a report.

| Field | Content |
| --- | --- |
| Id | Sequential per project, never renumbered |
| Question | What had to be decided |
| Options | The alternatives considered, with the agent's recommendation |
| Chosen | The option taken |
| Decided by | The owner, or an agent by name |
| Rationale | Why, in one or two sentences |
| Links | The spec section, issue, finding or release it belongs to |
| Status | Open, decided or superseded |

- **Where decisions come from.** Spec intake answers, approvals, consequential permission requests, ambiguous reconciles, held findings, contract changes, waivers, production releases.
- **Who may decide.** An agent decides only reversible matters inside the approved scope, and logs them. Anything irreversible or scope-changing goes to the owner.
- **Events.** `decision.requested`, `decision.made`, `decision.superseded`.
- **Interface.** A queue of open decisions with one-click answers, and a searchable history filtered by spec section, phase or issue.
- **Export.** `specification/DECISIONS.md` is generated from the log, so the repository carries its own decision history.

## Validation tracker

The unit of validation is the acceptance criterion, and a criterion is verified only when an independent record agrees with the agent's claim.

| Criterion type | Evidence that verifies it |
| --- | --- |
| Functional | Named tests passing in a run the hook observed, plus the commit |
| Tests | The test files added, present in the commit and passing |
| Contract | The pinning test and the architecture update in the same commit |
| Gates | Lint, type-check and test commands observed by the hook with a green result |
| Manual (owner) | The owner's confirmation with a note |

- **Statuses.** Pending, claimed, verified, failed, waived. Claimed means the agent said so; verified means the hook and git agree.
- **View.** Phase Definition of Done, then issues, then criteria, each with its status and a link to its evidence.
- **Release gate.** A phase is not released while any criterion is neither verified nor waived. A waiver is an owner decision and is recorded as one.
- **Events.** `criterion.claimed`, `criterion.verified`, `criterion.failed`, `criterion.waived`.

## Deployment

Code reaches an environment only through a gate, never by editing the environment in place.

1. **Green main goes to dev by itself.** The deploy agent ships only a commit whose CI checks are green.
2. **A release tag goes to production after the owner confirms.** The confirmation is a decision record.
3. **Rollback is a redeploy of the previous tag.**

The deploy agent is a small service on the host, run on a timer. Its actions enter the event log as `deploy.*` events, and the Deploy panel shows which tag runs where.

## Client application

The client is one web page with ten panels; the prototype delivers the first five and simplified forms of two more.

| Panel | Purpose | Arrives in |
| --- | --- | --- |
| Chat | A Claude Code session in the format of the VS Code extension | v0 |
| Files | Project tree, code viewer, rendered Markdown | v0 |
| Commits | History and diffs | v0 |
| Terminal | A shell in the project folder | v0 |
| Documents | Spec documents and pipeline artifacts, by group and by roadmap phase | v0 |
| Decisions | The open queue and the history | v0 simplified, v3 full |
| Roadmap and run tree | Roadmap execution, then the live state of the pipeline: phase, step, issue, agent | v0 from files and tags, v2 live |
| Validation | Criteria by phase and issue, with evidence | v3 |
| Spec | Spec status, approvals and pending change proposals | v4 |
| Deploy | Environments, tags, confirmations | v7 |

The client does not include a code editor. A file opens in an external editor for manual changes.

## Roadmap

Eight versions in build order. The farm comes late on purpose: it adds speed, while decisions and validation are what the product is for.

| Version | Name | Delivers |
| --- | --- | --- |
| v0 | Prototype | Desktop application for one project: chat, files, commits, terminal, then document access, a simplified decision tracker and a roadmap execution tracker |
| v1 | Pipeline plugin | The skills extracted from Lumi into a project-independent plugin with a configuration file |
| v2 | Tracking | The event log, hooks and reducer as server modules; the Run tree panel |
| v3 | Decisions and validation | Both trackers, the two-way interface, the release gate on criteria |
| v4 | Specification flow | Spec authoring skills, approval gate, change proposals, the Spec panel |
| v5 | Farm | Worktrees, the scheduler, the merge queue, agent identity in events |
| v6 | Server | Remote server, browser client, authentication, several projects |
| v7 | Deployment | The deploy agent and the Deploy panel |

The prototype is specified separately in the Prototype Specification. Every version is developed and tested on one real project, Stoa; the method (stable and dev copies, trial branches, acceptance per phase) is described there.

## Non-goals and open questions

Non-goals:

- A code editor. Manual edits happen in an external editor.
- An agent engine of its own. The Claude Agent SDK is the engine.
- A CI system of its own. Gates run locally and in the project's existing CI.
- A spec format other than Markdown files in the repository.

Open questions:

- [ ] Whether the server stays in Python or moves to the TypeScript SDK when the web client grows.
- [ ] Whether GitHub is required or the offline flow is the default.
- [ ] Roles and permissions when several users share a project.
- [ ] Cost limits per run and per agent.
