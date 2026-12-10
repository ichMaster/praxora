# Praxora's SDLC: the AI SDLC target, and where Praxora stands

*An interactive version of this document, to open in a browser: [html/index.html](html/index.html); the same
in six slides: [html/presentation.html](html/presentation.html).*

## Summary

[AI-SDLC-FACTORY.md](../ai-sdlc/AI-SDLC-FACTORY.md) describes the SDLC that Praxora is to run, so that other
products are built in it by one flow: **AI agents do the work at every step**, **four roles approve it at nine
quality gates**, and a product is built epic by epic in the order of its roadmap.
[SHIP-PHASE-PROCESS.md](../SHIP-PHASE-PROCESS.md) describes the process that runs today: `/ship-phase` and the
delivery skills of `.claude/skills/`, started by the owner in Claude Code, building Praxora itself phase by
phase. This document takes the target part by part, in the order of AI-SDLC-FACTORY.md, and marks where Praxora
stands on each part:

| # | Mark | Status | What it means |
|---|---|---|---|
| 1 | ✅ | Built | Works today, in the delivery pipeline of this repository or in Praxora |
| 2 | 🟡 | Partly | Works in a narrower form; the row names what is missing |
| 3 | ⏳ | Planned | A phase of `specification/ROADMAP.md` names it; the phase is given |
| 4 | ❌ | Not planned | No phase of the roadmap covers it; the reason, or the decision that excludes it, is given |

![Praxora's SDLC at a glance: the target's project inputs, its three blocks with their stations, agents, documents and gates, the decision log, the run monitor, the change requests and the trace, each part marked built, partly, planned with its phase, or not planned; the parts not built are drawn faded](praxora-sdlc-overview.svg)

Where Praxora stands, block by block:

| # | Block of the target | Status | Where Praxora stands |
|---|---|---|---|
| 1 | The project's inputs: the roadmap, the architecture, the backlog | 🟡 Partly | `ROADMAP.md` and `ARCHITECTURE.md`, with `CONTRACTS.md`, `ACCESS.md` and `UX.md`, are built. There is no one ordered backlog: the work waiting is in the roadmap's outlines, the bug logs, the open decisions and `specification/features/`; GitHub holds each phase's issues (D-003) |
| 2 | Specification Design, stations 1–4 | 🟡 Partly | The issues (3) and the test plan (4) are built, and the test plan runs before the issues. The phase (1) is written by the owner with Claude, with no skill of its own. Design (2) comes with `/design-options` in v0.19 |
| 3 | The AI Software Factory, stations 5–6 | 🟡 Partly | The waves of forks, one worktree each, one commit per issue, lint and tests after each merge, and the phase's review with its fixes are built. One fork does all of an issue's work, with no task agents; an issue has no review of its own (Review 1 in v5.3; Review 2 not planned) |
| 4 | Deploy & Test, stations 7–9 | 🟡 Partly | The owner's trial (7) and the release (8) are built; the trial runs before the review. The deploy (9) comes in v7 |
| 5 | The four roles and the gates G1–G9 | ❌ Not planned | One owner holds every role: every user can do everything, for now (D-004). G7 is built as the owner's recorded trial; G1 and G8 are partly there; G2 (v0.19, v4.4) and G9 (v7.2) are planned; G3–G6 as approvals are not planned |
| 6 | Change requests | 🟡 Partly | A failure in daily use is a bug in the bug log and becomes an issue of the next phase (D-025); a missing function is an open decision. No Impact agent, no triage, no new story inside the phase being built |
| 7 | The decision tracker | ✅ Built | `.praxora/decisions.jsonl` and the generated `DECISIONS.md`, written only by `/decision` (v0.3): 86 decisions so far. The Decisions tab of the window comes in v0.15, the gates as records in v4 |
| 8 | The factory monitor | ✅ Built | The run monitor, `tracking/dashboard/` (v0.4), follows each `/ship-phase` run live from its event log; reconcile compares the events with git. In the window: the Run panel in v0.17, in full in v3.1 |
| 9 | Where the flow runs | ⏳ Planned | Today the pipeline runs in Claude Code, on this repository only. Praxora's window takes the work over in v0.7–v0.18; the pipeline becomes a plugin for any project in v1 |

Praxora runs some steps in another order than the target, by design:

1. **The test plan comes before the issues** (station 4 before 3): `/generate-issues` gives each issue its tests
   from the plan.
2. **The owner's trial comes before the phase's review** (station 7 before 6): the owner tries the build as
   soon as its last wave is merged, and the review follows.
3. **The review's fixes are commits on main**, each with its regression test, not fix stories through the
   factory.

What the document holds:

| # | Section | What it covers |
|---|---|---|
| 1 | [The flow at a glance](#1-the-flow-at-a-glance) | The target's flow drawn for Praxora, every station with its skill, document, gate and status |
| 2 | [The approach](#2-the-approach) | The target's principles, and which of them Praxora keeps |
| 3 | [The roles](#3-the-roles) and [the quality gates](#4-the-quality-gates) | Who holds each role today; what each gate is in Praxora |
| 4 | [Inside the factory](#5-inside-the-factory) | The agents of every station; the parallel work; one issue step by step; the phase's review, on phase v0.6 as it ran |
| 5 | [Change requests](#6-change-requests) | The four routes, and Praxora's two doors |
| 6 | [Work items on GitHub](#7-work-items-on-github) | The work items, their statuses and the integration |
| 7 | [The process in detail](#8-the-process-in-detail), [each step](#9-each-step-what-praxora-runs-and-what-the-owner-does) and [who does what](#10-who-does-what-at-each-station) | Every step: the skill, what it writes, what the owner does, the status |
| 8 | [The documents](#11-the-documents) | Each document of the target, and its file in Praxora |
| 9 | [Feedback loops](#12-feedback-loops) and [logging](#13-logging) | How a failure is fixed where it is found; how a run is recorded and checked |
| 10 | [The decision log](#14-the-decision-log) | How the owner steers the process today |
| 11 | [The run monitor](#15-the-run-monitor) | The real runs of v0.5, v0.6 and v0.7 on the monitor |
| 12 | [Versions and releases](#16-versions-releases-and-releasetxt) and [how thorough a run is](#17-how-thorough-a-run-is) | The versions, `RELEASE.txt`, the three commands and their presets |
| 13 | [What remains to be done](#18-what-remains-to-be-done) | What the roadmap brings, version by version, and what no version covers |
| 14 | [Sources](#19-sources-and-how-to-draw-again) | Where the facts come from, and how the diagrams are drawn again |

## 1. The flow at a glance

![Praxora's SDLC: a phase's way through the factory, station by station, each with Praxora's skill, its document, the owner, the target role the owner holds there, the gate and its status; the change requests, the decision log, the run monitor, GitHub, the release and the logging below](praxora-sdlc-flow.svg)

How to read it:

1. **It is the target's flow** (AI-SDLC-FACTORY.md §1), drawn again for Praxora. Each part carries a status
   tag: green for built, orange for partly, blue for planned with its phase, grey for not planned. A part that
   is not built is drawn faded.
2. **The project's inputs** are on the left:
   2.1. the **Roadmap**, `specification/ROADMAP.md`, built: the versions v0–v7 and their phases in order;
   2.2. the **Architecture**, `specification/ARCHITECTURE.md` with `CONTRACTS.md`, `ACCESS.md` and `UX.md`,
   built;
   2.3. the **Backlog**, partly: no one ordered list; GitHub holds the phases' issues (D-003), and the work
   waiting is in the outlines of later phases, the bug logs, the open decisions and `specification/features/`.
3. **Each station** names Praxora's skill, its document and its status. Under it are the owner, the target
   role the owner holds at that station, and the gate with its own status.
4. **The station numbers are the target's.** Praxora runs them in the order 1, 4, 3, 5, 7, 6, 8; station 2
   comes in v0.19 and station 9 in v7.
5. **The band under the factory** holds the change requests (partly), the decision log (built) and the run
   monitor (built).
6. **The three cards** are GitHub, in place of Jira; the release with `RELEASE.txt` and the tag; and the
   logging, with the run monitor showing the real run of v0.6: 3h 57m of working time, 3 of 3 issues,
   964 tests passed, 8 of 18 findings open (the deferred LOW ones) and $76.13 at the API's list price.

## 2. The approach

| # | Principle of the target | Status | In Praxora today |
|---|---|---|---|
| 1 | Specification first | ✅ Built | The specification in `specification/` is the contract: VISION, ARCHITECTURE, ROADMAP, CONTRACTS, ACCESS, UX, TESTING. `/generate-issues` grounds each issue in the real code; a request that breaks a non-goal is a conversation, not a task |
| 2 | AI does the work, people pass the gates | 🟡 Partly | The skills do the work at stations 3–8. The owner confirms each run's plan, answers the decisions and the forks' questions, and answers each check of the trial. Most of the target's gates are not separate approvals (§4) |
| 3 | Small stories, smaller tasks | 🟡 Partly | A phase becomes a few issues (3 to 6 in v0.5–v0.7), each one commit `PRAX-###: title` with its tests. An issue is not split into tasks |
| 4 | Parallel at two levels, merged one at a time | 🟡 Partly | The issues of a wave run at once, at most 3 forks, each in its own git worktree; they merge into main one at a time and lint and tests run again. There is no second level inside an issue, and no phase branch |
| 5 | Two reviews per story, one per epic | 🟡 Partly | The phase's review is built, and with the full check the whole version's review in its last phase. An issue has no review of its own: Review 1 comes in v5.3; Review 2 by a person is not planned |
| 6 | Checks on every change | ✅ Built | `uv run ruff check .` and `uv run pytest`, the design checks among the tests, run in every fork, after every merge, after the review's fixes and on the commit to be released (D-084). Types are not checked |
| 7 | Every epic ships | 🟡 Partly | Every phase is tried by the owner and released as `A.B.0` before the next one starts; the plain `/ship-phase` also reviews it. The deploy and its tests in an environment come in v7 |
| 8 | One door for change | 🟡 Partly | Two doors: the bug log and the decision log (D-025). No impact analysis and no triage |
| 9 | Everything leaves a trace | ✅ Built | A document per step, a decision record per answer, an event per step and per tool call, and `reconcile.md`, which compares the events with git |
| 10 | Thoroughness is a setting | ✅ Built | Three commands and five presets in `.claude/pipeline/config.yaml` (D-073, D-078, D-082). Every preset keeps the owner's trial and the gates before the release |
| 11 | Feedback closes the loop | 🟡 Partly | Each failure is fixed with a regression test; each bug becomes an issue of the next phase; the pipeline's rules change by the owner's decisions. The monitor's figures do not lead to a change of the rules by themselves |

## 3. The roles

Praxora has one owner, and every user can do everything, "for now": there are no roles or permissions until
they are needed (D-004). The owner holds each of the target's four roles; the skills and the forks do the AI
agents' work. The four roles are not planned; D-004 is the decision to reopen once several users share a
project (v6.3).

| # | Role | What they own in the target | Status | Who holds it in Praxora today |
|---|---|---|---|---|
| 1 | Product Owner (PO) | The value: the backlog, the roadmap's order, the epics, the acceptance | ❌ Not planned (D-004) | The owner: writes the roadmap's phases with Claude, starts `/ship-phase`, confirms its plan, tries the build, waives a check |
| 2 | Solution Architect (SA) | The design: `ARCHITECTURE.md`, the contracts, the architecture decisions | ❌ Not planned (D-004) | The owner, with Claude: keeps the specification and answers the design decisions in the decision log |
| 3 | Engineer (ENG) | The code: each story's quality, the tooling, the deployment | ❌ Not planned (D-004) | The forks write the code; the owner answers a fork's question, decides a failed issue and a held finding, and installs Stable |
| 4 | Quality Engineer (QE) | The tests: the test plan, the audit, the acceptance, the tests in the environment | ❌ Not planned (D-004) | `/test-plan` and `/test-audit` do the drafting; the owner runs the trial's checks |
| 5 | AI agents | All the drafting, building, checking and reviewing | ✅ Built | The session that runs `/ship-phase` and its skills, and the forks of `/execute-issues` |

## 4. The quality gates

A word means two things here. In Praxora's documents a **gate** is an automated check: `uv run ruff check .`
and `uv run pytest`, the acceptance gates of `CLAUDE.md`. In the target a **quality gate** G1–G9 is a person's
approval, with a record. In this section "gate" means G1–G9; Praxora's checks are called lint and tests.

| # | Gate | Station | Who passes it in the target | Status | In Praxora today | Planned in |
|---|---|---|---|---|---|---|
| G1 | Scope | 1 Plan | PO | 🟡 Partly | The owner confirms the run's plan, a decision record (D-085 for v0.7), and answers each decision due at the phase before `/generate-issues` starts. The phase's text is not approved as a record of its own | v4.4, the approvals of the specification |
| G2 | Design | 2 Design | SA | ⏳ Planned | No design station yet. `/design-options` records the owner's choice among two or three options; v4.4 makes it an approval | v0.19, v4.4 |
| G3 | Story map | 3 Stories | PO and SA | ❌ Not planned | The issues file is generated and uploaded with no approval; the plan of Step 0 covers it | — |
| G4 | Test plan | 4 Test plan | QE | ❌ Not planned | The test plan is committed with no approval | — |
| G5 | Story | 5 Factory | ENG | ❌ Not planned | An issue merges when lint and tests pass in its fork and on the merged result; no pull request, no review by a person | — |
| G6 | Epic | 6 Epic review | SA and QE | ❌ Not planned | The phase's review fixes every HIGH and MEDIUM finding; the owner decides only a finding that cannot be fixed now | — |
| G7 | Accepted | 7 Acceptance | PO and QE | ✅ Built | `/owner-trial`: the owner answers each check confirmed, failed or waived, in `vA.B-testing.md` § Owner trial; a waiver is also a decision record; the run waits for every answer | — |
| G8 | Release | 8 Release | PO and ENG | 🟡 Partly | Every gate runs on the commit to be released (D-084); a check not confirmed needs the owner's waiver, named in `RELEASE.txt`. The release itself is not approved | v4.3, the release gate and waivers |
| G9 | Verified | 9 Deploy & Test | ENG and QE | ⏳ Planned | No deploy: the owner installs a release as Stable when they choose | v7.2, production with the owner's confirmation |

## 5. Inside the factory

![Inside Praxora's factory: phase v0.6 as it ran: the documents it takes in, the run of /ship-phase on a time line of working minutes with its steps, the issues of the two waves and the merges into main, one issue in detail with what each step writes and its events, and the owner's trial followed by the phase's review and the release](praxora-software-factory.svg)

The diagram draws phase v0.6 (Chat: text only) as it ran on 2026-12-08, from its event log
`tracking/runs/run-20261208-174852/events.jsonl`: three issues in two waves, the owner's trial, the test audit,
the phase's review with its 18 findings and six fix commits, and the release of v0.6.0. The time line counts
working minutes: the clock stops while the run waits for the owner.

### 5.1 The agents of every station

| # | Agent of the target | Where | Status | In Praxora today |
|---|---|---|---|---|
| 1 | Planning agent | Station 1 | 🟡 Partly | No skill: the owner writes the phase in `ROADMAP.md` with Claude (Goal, Tasks, DoD, Tests); `/decision due vA.B` lists the decisions due. `spec-from-concept` (v0.20) drafts a new product's specification |
| 2 | Design agent | Station 2 | ⏳ v0.19 | `/design-options`: two or three options, a comparison, a recommendation and the owner's recorded choice |
| 3 | Story agent | Station 3 | ✅ Built | `/generate-issues` writes `vA.B-issues.md`; `/upload-issues` creates the GitHub issues and writes `vA.B-github-report.md` |
| 4 | Test-plan agent | Station 4 | ✅ Built | `/test-plan` writes `vA.B-testing.md` § Test plan |
| 5 | Orchestrator | Station 5, and the run | ✅ Built | `/ship-phase` runs the plan and the steps; `/execute-issues` runs the waves, merges, closes the issues and writes `vA.B-execution-report.md` |
| 6 | Story lead | Station 5, one per story | 🟡 Partly | One fork of the session per issue, in its own worktree, writes the issue's code, tests and documents and makes its one commit |
| 7 | Task agents: code, tests, documents | Station 5 | ❌ Not planned | The fork does every task itself |
| 8 | AI reviewer, Review 1 | Station 5 | ⏳ v5.3 | The independent reviewer of v5.3 |
| 9 | Epic reviewer | Station 6 | ✅ Built | `/review-and-fix-issues vA.B`; `/review-and-fix-issues vA` for the whole version |
| 10 | Test auditor | Station 6 | ✅ Built | `/test-audit`, on in the full check |
| 11 | Acceptance agent | Station 7 | ✅ Built | `/owner-trial` |
| 12 | Release agent | Station 8 | ✅ Built | `/release-version` |
| 13 | Deploy agent | Station 9 | ⏳ v7.1 | The deploy agent and the environments of v7 |
| 14 | Impact agent | Change requests | ❌ Not planned | — |

### 5.2 Parallel work

1. **Issues ✅.** A wave is the set of issues with no open dependency, from the dependency table of the issues
   file. At most 3 forks run at once (`max_parallel_forks`), each in its own git worktree.
2. **Tasks ❌.** Inside an issue one fork works alone.
3. **Merges ✅.** The forks' commits merge into main one at a time, and lint and tests run on the merged result
   after each issue (`gates_on_merged_result: after_each_issue`; once per batch in the fastest preset).
4. **Waves ✅.** A wave starts when the wave before it is merged. In v0.6, wave 1 (PRAX-021, PRAX-022) was
   merged at minute 53 of working time and wave 2 (PRAX-023) at minute 97.
5. **Limits ✅.** The forks at once and the attempts per issue (2) are settings of `execute_issues` in
   `config.yaml`. A failed issue holds the run until the owner chooses to go on with the issues that do not
   depend on it, or to stop.

### 5.3 One issue, step by step

The diagram shows PRAX-022 of v0.6 (Markdown and highlighted code), with what each step writes and its events.

1. **The fork starts ✅** in its own worktree from main as merged so far (`issue.start`).
2. **The fork writes** the code, the test plan's tests and the documents itself (`issue.implement.end`). The
   target's task agents, at the same time, are not planned ❌.
3. **Lint and tests run in the fork ✅** (`issue.validate.end`); a red run goes back to the fork, at most two
   attempts (L1). PRAX-022 was merged at its second attempt.
4. **Review 1 by AI ⏳ v5.3**, and **Review 2 by a person ❌**, are not there: the issue goes to the merge.
5. **The commit `PRAX-022: …` merges into main ✅** and lint and tests run again (`issue.commit`,
   `issue.merged`). The GitHub issue is closed with a comment (`issue.closed`); an issue with owner checks stays
   open, awaiting the owner, until the trial.

A fork with a question stops and asks the owner (`issue.question`); only that issue and those that depend on it
wait, and the answer is a decision record.

### 5.4 The phase's review

1. **The owner's trial comes first ✅** (§4, G7), as soon as the last wave is merged.
2. **The test audit ✅** and **the plugins' checks ✅** (`agent-sdk-verifier-py`, `claude-security`) run with
   the full check.
3. **The phase's review ✅**, `/review-and-fix-issues vA.B`, ranks every finding. Each HIGH and MEDIUM finding is
   fixed with a regression test, as a commit on main `fix(<area>): … (code review #N)`. A LOW finding is ranked
   and deferred to its home phase, never fixed (D-068). A finding that cannot be fixed now is held as an open
   decision.
4. **The whole version's review ✅**, `/review-and-fix-issues vA`, runs with the full check in the version's
   last phase in the plan, over every phase of the version built so far.
5. **In v0.6** the review raised 18 findings in 1h 18m of working time: 2 HIGH and 7 MEDIUM fixed, 9 LOW of
   which 8 are deferred and still open; the owner skipped the whole version's review at this phase (D-069).

What differs from the target: the review comes after the trial, so the owner tries code not yet reviewed ❌; the
fixes are commits on main, not fix stories through the factory; and no person approves the review (G6 ❌).

## 6. Change requests

In the target a change request is a Jira issue: the Impact agent analyses it, the PO and the SA triage it, and it
takes one of four routes. Praxora has two doors and no triage (D-025): a failure the owner finds in daily use of
a release is a bug in `vA.B-bugs.md` of the release in use, with its steps; a function the owner misses is an
open record of the decision log.

| # | Change request | Route in the target | Status | In Praxora today |
|---|---|---|---|---|
| 1 | A bug in the epic being built | A fix story in the next wave | 🟡 Partly | A failed check of the owner's trial is fixed at once by Claude: a failure record `F{n}`, its fix commit `fix(<area>): … (owner trial, PRAX-###)` and its test; the owner tries the check again |
| 2 | A bug in a released version | A patch `X.Y.Z` | 🟡 Partly | The bug goes to `vA.B-bugs.md`; the next phase's `/generate-issues` makes it an issue, unless the owner carries it to a named phase. A fix reaches Stable only between phases, as the next release or a patch right after it (D-050) |
| 3 | A new story inside the current epic | A scope change, then the next wave | ❌ Not planned | A phase is fixed once its issues are generated; a new need goes to a later phase |
| 4 | A new story for later | To the backlog | 🟡 Partly | An open decision record with the phase it is due at, or a feature in `specification/features/`; the owner places it in the roadmap |

The Impact agent and the triage by the PO and the SA are not planned ❌.

## 7. Work items on GitHub

The target keeps its work items in Jira. Praxora keeps them on GitHub and in its own files: GitHub only, with no
offline flow (D-003). Jira is not planned.

| # | Level | What it is in the target | Status | In Praxora | In git |
|---|---|---|---|---|---|
| 1 | Roadmap | The milestones and the epics in order | ✅ Built | `specification/ROADMAP.md`: eight versions v0–v7; the phases of v0 in full, the later ones in outline, each written in full before its version starts | `ROADMAP.md` |
| 2 | Backlog | The work not yet planned, in the PO's order | 🟡 Partly | No one ordered list: the outlines of later phases, the bug logs, the open decisions, `specification/features/` | — |
| 3 | Milestone | A group of epics, a major version | ✅ Built | A version `vA` | Its phases release as `A.B.0` |
| 4 | Epic | One deliverable slice | ✅ Built | A phase `vA.B`; the label `vA.B::phase` on GitHub | Released as `A.B.0`, tag `vA.B.0` |
| 5 | Story | One verifiable change | ✅ Built | An issue `PRAX-###` with the labels `vA.B::size` and `vA.B::area` and its dependency comments | One commit `PRAX-###: title` |
| 6 | Sub-task | One agent's task inside a story | ❌ Not planned | — | — |
| 7 | Bug | A failure in acceptance, in the environment or in use | 🟡 Partly | A failure record `F{n}` of the trial; a bug in `vA.B-bugs.md` of the release in use | A fix commit with its regression test |
| 8 | Change Request | A bug or a new story, at any time | ❌ Not planned | — (the bug log and the decision log, §6) | — |
| 9 | Review finding | A defect a review found | ✅ Built | A ranked row of `vA.B-code-review.md`; a deferred one names its home phase | A fix commit `fix(<area>): … (code review #N)` |

The statuses:

| # | Item | Statuses in the target | Status | In Praxora |
|---|---|---|---|---|
| 1 | Story | To Do → In Progress → AI review → Code review → Done; Blocked | 🟡 Partly | On GitHub, Open → Closed, with the comment of `/execute-issues`; open, awaiting the owner, until the trial when it has owner checks. The steps between are events of the run: `issue.start`, `issue.implement.end`, `issue.validate.end`, `issue.commit`, `issue.merged`, `issue.end`, `issue.question`, `issue.blocked` |
| 2 | Sub-task | To Do → In Progress → Done | ❌ Not planned | — |
| 3 | Epic | Planned → Ready → In build → In review → Accepted → Released → Verified | 🟡 Partly | The phase's Status in `ROADMAP.md`, set by `/release-version`; in the run, `phase.start`, `phase.decomposed`, `step.*` and `phase.end` |
| 4 | Change Request | New → Analysed → Triaged → Routed | ❌ Not planned | — |
| 5 | Bug | Open → In Progress → Done | 🟡 Partly | In `vA.B-bugs.md`: open, then marked with its issue, then fixed by `/release-version` |

How the integration works:

1. ✅ The pipeline talks to GitHub through `gh`, logged in as the owner. No token is written to a log, a
   document or a commit.
2. ✅ `/upload-issues` creates the labels, the issues and their dependency comments; `/execute-issues` comments on
   the issues and closes them.
3. ✅ `/generate-issues` reads the GitHub issue titles for the next `PRAX-###`; the ids are global and never
   reset.
4. ✅ Every commit of an issue starts with its id (`PRAX-022: Markdown and highlighted code`).
5. 🟡 Reconcile compares the run's events with git, not with the GitHub issues.

## 8. The process in detail

![Praxora's SDLC: the process in detail, in five lanes: the owner, the run, the documents and git, GitHub, and the event log; each row with its status, the target role the owner holds there and the gate](praxora-sdlc-process.svg)

The rows follow Praxora's own order: the test plan before the issues, the owner's trial before the phase's
review. `vA.B` is the phase, `{run-id}` the run's id. Below the phase, two frames show the decision log and the
run monitor.

## 9. Each step: what Praxora runs and what the owner does

| # | Step | Status | What Praxora runs | Writes | The owner |
|---|---|---|---|---|---|
| 0 | Intake and run plan | ✅ Built | `/ship-phase`, Step 0: orders the phases, adds the earlier ones not released, skips the released ones; checks `gh`, the remote and an unfinished run | The plan's decision record; `run.start`, `run.estimate` | Confirms the plan, the preset and the pauses; resumes an open run or starts a new one |
| 1 | Plan the phase | 🟡 Partly | No skill: the phase is written beforehand; `/decision due vA.B` | `ROADMAP.md` § vA.B: Goal, Tasks, DoD, Tests | Writes the phase with Claude; answers each decision due at it |
| 2 | Design | ⏳ v0.19 | `/design-options`, from v0.19 | `*-design.md` | Chooses an option, recorded |
| 4 | Test plan, first | ✅ Built | `/test-plan vA.B` | `vA.B-testing.md` § Test plan | Keeps or replaces an existing plan |
| 3 | Issues | ✅ Built | `/generate-issues vA.B`, then `/upload-issues` | `vA.B-issues.md`; the GitHub issues and labels; `vA.B-github-report.md` | Settles a task the roadmap leaves unclear; says which owner tasks are done |
| 5 | Build | 🟡 Partly | `/execute-issues`: the waves of forks, the merges, lint and tests | One commit per issue; the decision records of the answers | Answers a fork's question; decides a failed issue |
| 7 | Owner's trial | ✅ Built | `/owner-trial vA.B` | `vA.B-testing.md` § Owner trial; the fixes of failed checks; `vA.B-execution-report.md` | Starts Dev at the commit named, runs each check and answers it |
| 6a | Test audit | ✅ Built | `/test-audit vA.B`, with the full check | `vA.B-testing.md` § Audit | — |
| 6 | Phase review | ✅ Built | The plugins' checks (full check), then `/review-and-fix-issues vA.B` | `vA.B-code-review.md`; the fix commits | Decides a finding that cannot be fixed now |
| 6b | Version review | ✅ Built | `/review-and-fix-issues vA`, with the full check, in the version's last phase | `vA.B-version-code-review.md`; the fix commits | As in step 6 |
| 8 | Release | ✅ Built | Every gate, then `/release-version A.B.0` | `VERSION`, `pyproject.toml`, `uv.lock`, `RELEASE.txt`, `CLAUDE.md`, the phase's Status in `ROADMAP.md`, the bug logs; the tag `vA.B.0`, pushed | Waives a check not confirmed; installs Stable when they choose |
| 9 | Deploy & Test | ⏳ v7 | — | — | — |
| — | Report and reconcile | ✅ Built | `/ship-phase` runs `runs.reconcile` after each release and at the end (D-059) | `tracking/runs/{run-id}/reconcile.md` | Reads the phase's report in the chat |
| — | After the run | ✅ Built | The next phase's `/generate-issues` turns each open bug into an issue | — | Reports failures in daily use of Stable |
| CR | Change request | ❌ Not planned | — | — | — |

## 10. Who does what at each station

| # | Station | Target roles | Status | The owner today | AI today |
|---|---|---|---|---|---|
| 0 | Backlog, roadmap, architecture, intake | PO orders the backlog; SA keeps the architecture | 🟡 Partly | Writes the roadmap and the specification with Claude; starts the run and confirms its plan | Step 0 of `/ship-phase` |
| 1 | Plan | PO approves (G1) | 🟡 Partly | Writes the phase; answers the decisions due | — |
| 2 | Design | SA approves (G2) | ⏳ v0.19 | Answers the design decisions | — |
| 3 | Issues | PO and SA approve (G3) | 🟡 Partly | Settles an unclear task | `/generate-issues`, `/upload-issues` |
| 4 | Test plan | QE approves (G4) | 🟡 Partly | — | `/test-plan` |
| 5 | Build | ENG approves each story (G5) | 🟡 Partly | Answers a fork's question | `/execute-issues` and its forks |
| 6 | Review | SA and QE approve (G6) | 🟡 Partly | Decides a held finding | `/test-audit`, `/review-and-fix-issues` |
| 7 | Acceptance | PO and QE approve (G7) | ✅ Built | Tries the build and answers each check | `/owner-trial` |
| 8 | Release | PO and ENG approve (G8) | 🟡 Partly | Waives a check; installs Stable | `/release-version` |
| 9 | Deploy & Test | ENG and QE approve (G9) | ⏳ v7 | — | — |
| CR | Change request | PO and SA triage | 🟡 Partly | Reports a bug; opens a decision | — |

## 11. The documents

| # | Document of the target | Status | In Praxora | Written by |
|---|---|---|---|---|
| 1 | `ROADMAP.md` | ✅ Built | `specification/ROADMAP.md` | The owner with Claude; `/release-version` sets the phase's Status |
| 2 | `ARCHITECTURE.md`, the contracts, the testing strategy | ✅ Built | `ARCHITECTURE.md`, `CONTRACTS.md`, `ACCESS.md` with `app/server/access.toml`, `UX.md`, `TESTING.md`, `specification/design/` | The specification work; an issue or a fix that changes a contract, with the test that pins it |
| 3 | `factory-rules.md` | ✅ Built | `.claude/pipeline/config.yaml`, `.claude/pipeline/guide.md`, `.claude/pipeline/ship-phase-commands.md` | The owner; a change is a decision (D-073, D-082) |
| 4 | `decisions.jsonl` and `DECISIONS.md` | ✅ Built | `.praxora/decisions.jsonl` and the generated `specification/DECISIONS.md` | Only `/decision` |
| 5 | `EPIC/epic.md` | 🟡 Partly | The phase's section of `ROADMAP.md`: Goal, Tasks, DoD, Tests | The owner with Claude |
| 6 | `EPIC/design.md` | ⏳ v0.19 | The `*-design.md` of `/design-options` | — |
| 7 | `EPIC/stories.md` | ✅ Built | `vA.B-issues.md` | `/generate-issues` |
| 8 | `EPIC/jira-report.md` | ✅ Built | `vA.B-github-report.md`: `PRAX-###` → `#N` | `/upload-issues` |
| 9 | `EPIC/testing.md` | ✅ Built | `vA.B-testing.md`: Test plan, Owner trial, Audit | `/test-plan`, `/owner-trial`, `/test-audit` |
| 10 | `EPIC/execution-report.md` | ✅ Built | `vA.B-execution-report.md` | `/execute-issues` |
| 11 | `EPIC/code-review.md` | ✅ Built | `vA.B-code-review.md` | `/review-and-fix-issues vA.B` |
| 12 | `EPIC/changes.md` | ❌ Not planned | — ; the bugs go to `vA.B-bugs.md` | — |
| 13 | `MILESTONE-review.md` | ✅ Built | `vA.B-version-code-review.md` | `/review-and-fix-issues vA` |
| 14 | `CHANGELOG.md`, `VERSION`, the build manifest | ✅ Built | `RELEASE.txt`, `VERSION`, `pyproject.toml`, `uv.lock` | `/release-version` |
| 15 | `EPIC/deploy-report.md` | ❌ Not planned | — | v7 names the deploy and the rollback, not this report |
| 16 | `runs/RUN/events.jsonl` | ✅ Built | `tracking/runs/{run-id}/events.jsonl` | Every skill, through `runs.emit`; the hooks |
| 17 | `runs/RUN/reconcile.md` | ✅ Built | `tracking/runs/{run-id}/reconcile.md` | `reconcile` |
| 18 | Jira | ❌ Not planned (D-003) | The GitHub issues and labels | `/upload-issues`, `/execute-issues` |

## 12. Feedback loops

| # | Loop | What starts it | Status | In Praxora today |
|---|---|---|---|---|
| L1 | Checks | A red check or a merge conflict | ✅ Built | The fork works on its issue again, at most two attempts; then the issue fails and the owner chooses to go on or to stop. PRAX-022 of v0.6 was merged at its second attempt |
| L2 | Story review | A finding of Review 1 or Review 2 | ❌ Not planned | No review of each issue; Review 1 comes in v5.3 |
| L3 | Epic review | A HIGH or MEDIUM finding | ✅ Built | A fix with its regression test, a commit on main; a LOW finding is deferred (D-068); a finding that cannot be fixed now is held as an open decision |
| L4 | Acceptance | A failed check of the trial | ✅ Built | A failure record `F{n}`; Claude fixes it with a test; the owner tries the check again. Nothing is released until every check is confirmed or waived |
| L5 | Deploy and use | A failure in use or a new need | 🟡 Partly | A failure in daily use goes to the bug log and becomes an issue of the next phase; a missing function is an open decision. No tests in an environment; the rollback comes in v7.2 |
| L6 | Factory | The monitor's figures and the reconcile report | 🟡 Partly | The owner reads the monitor and changes the pipeline's rules by a decision: D-073 (which checks a phase runs), D-082 (the plain `/ship-phase`), D-084 (the tests before a release). The figures do not lead to a change by themselves |

## 13. Logging

1. ✅ **The event log.** Each run has one append-only file, `tracking/runs/{run-id}/events.jsonl`.
   1.1. The skills append the events `run.*`, `version.*`, `phase.*`, `step.*`, `wave.*`, `issue.*`,
   `finding.*`, `release.*` and `gate.blocked` through `runs.emit`; `/ship-phase` starts, resumes and ends the
   run through `runs.run`.
   1.2. The hooks add a `tool.used` event for each Bash, Write and Edit call.
   1.3. An event never stops a step; a malformed line is set aside and counted. The run of v0.6 holds 932
   lines.
2. ✅ **The run monitor** follows the run live from this log and writes nothing (§15).
3. 🟡 **Reconcile.** `uv run python -m tracking.tracker.reconcile [<run-id>]` writes `reconcile.md`, after each
   release and at the end of the run (D-059): where the skills' events, the hooks' events and git disagree. It is
   never a gate. It does not read GitHub.
4. ✅ **The decision log** records every answer of the owner (§14).
5. ✅ **The documents** of §11 are the readable account of each step.
6. ⏳ **In the window.** The `decision.*` and `criterion.*` events come in v3.3; the Run panel shows the log
   from v0.17.

## 14. The decision log

The decision log came in v0.3. It is `.praxora/decisions.jsonl`, an append-only log in git, and
`specification/DECISIONS.md`, generated from it. It holds 86 decisions, D-001 to D-086; six are open (D-048,
D-051 to D-055). The rules:

1. ✅ Only `/decision` writes the log, through `uv run python -m tracking.decisions`, and only the orchestrating
   session runs it, never a fork.
2. ✅ Claude opens a decision; the owner answers it; Claude never answers for the owner.
3. ✅ The log is append-only: a changed decision is a new record that supersedes the old one, which stays.
4. ✅ `DECISIONS.md` is generated from the log and never edited by hand.
5. ✅ `/generate-issues vA.B` does not start while a decision due at `vA.B` or before it is open.
6. 🟡 The owner answers in the chat of Claude Code. The Decisions tab of the window comes in v0.15, the decision
   events and the queue in v4.1, the approvals in v4.4.

The kinds of record:

| # | Kind | Status | In Praxora today | A real record |
|---|---|---|---|---|
| 1 | Gate | ⏳ v4.4 | No gate record; the trial's answers are in `vA.B-testing.md` | — |
| 2 | Question | ✅ Built | A fork's question, an owner step another issue needs, a task left unclear | D-086: the owner's step PRAX-028 runs with the trial, in one pause |
| 3 | Triage | ❌ Not planned | — | — |
| 4 | Waiver | ✅ Built | A check of the trial waived, named in `RELEASE.txt`; a check of the run turned off | D-069: the owner skipped the whole version's review at v0.6 |
| 5 | Held finding | ✅ Built | An open record, due at the finding's home phase | — |
| 6 | Run plan | ✅ Built | Step 0 of `/ship-phase` | D-085: the plan of `/ship-phase v0.7` with the default preset |
| 7 | Factory change (L6) | ✅ Built | The owner's decision that changes the pipeline | D-073, D-082, D-084 |

## 15. The run monitor

The run monitor is a local page, `tracking/dashboard/`, built in v0.4. It follows the active `/ship-phase` run
live, opens any earlier run from its Run menu or its History, and writes nothing. The owner starts it with
`tracking/dashboard/start.sh --open` and stops it with `tracking/dashboard/stop.sh`; it serves on
`127.0.0.1:8420`.

The screenshots are of this repository's real runs, not of an example:

1. the top of the page: the run of `/ship-phase v0.7`, live, waiting at the owner's trial: 2:00:10 of working
   time, with 20h 29m of waiting for the owner not counted; 4 issues done of 6 known; 1149 tests passed; ~93–147
   min to finish;
2. the charts: the finished run of v0.6, and the History with the runs of v0.5, v0.6 and v0.7.

[praxora_monitor_shots.py](praxora_monitor_shots.py) takes them again: `uv run python
docs/praxora-sdlc/praxora_monitor_shots.py`. It copies the runs into a temporary folder and never writes to
`tracking/runs/`.

![The run monitor on the live run of /ship-phase v0.7, waiting at the owner's trial: the working time with the waiting apart, the node running now, the estimate to finish, the key figures, the run tree and the burn-down](praxora-monitor-run.png)

![The run monitor's charts on the finished run of v0.6: the burn-down, velocity, where the time went, the failure surface, the tests by phase, the review findings, the token calculator, where the tokens went, and the history of the runs of v0.5, v0.6 and v0.7](praxora-monitor-charts.png)

### 15.1 What it collects

| # | Source | Status | In Praxora |
|---|---|---|---|
| 1 | The run | ✅ Built | `run.start` with the command, the plan, the tests before it and the git state; `run.estimate`; `run.resumed`; `run.end` |
| 2 | Epics and stations | ✅ Built | `phase.*`; `step.start`, `step.end`, `step.held` with the reason, `step.skipped` with the reason |
| 3 | Waves and stories | ✅ Built | `wave.*`; `issue.*` with the size, the area, the fork, the files, the tests, the commit, the attempts |
| 4 | Reviews | ✅ Built | `finding.raised`, `finding.classified`, `finding.fixed`, `finding.deferred`; `finding.validate.end` for each fix's gate run |
| 5 | Gates and decisions | 🟡 Partly | `gate.blocked` for a red gate; the decision events come in v3.3 and v4.1 |
| 6 | Releases and deploys | 🟡 Partly | `release.tagged`, `release.pushed`; no deploy before v7 |
| 7 | Tool calls | ✅ Built | The hooks' `tool.used` for each Bash, Write and Edit call, the failed calls among them |
| 8 | Tokens | ✅ Built | Claude Code's transcripts in `~/.claude/projects/`, only read |
| 9 | Git and Jira | 🟡 Partly | Git, read by reconcile; GitHub is not read |

### 15.2 What it shows, on the run of v0.6

| # | View | Status | In the run of v0.6 |
|---|---|---|---|
| 1 | Header | ✅ Built | 3h 57m of working time; the time waiting for the owner shown apart and not counted |
| 2 | Key figures | ✅ Built | 3 of 3 issues; 0 sent back; 964 tests passed; 8 of 18 findings open; 201 M tokens |
| 3 | Run tree | ✅ Built | Version › phase › step › wave › issue, each with its status, time, fork and commit; the review's findings below it |
| 4 | Burn-down | ✅ Built | 3 issues left until wave 1 was merged at minute 53; none left at minute 97 |
| 5 | Velocity | ✅ Built | A mean of 39m 19s per issue; PRAX-022 needed two attempts |
| 6 | Where the time went | ✅ Built | `execute-issues` 1h 25m, `review-and-fix-issues` 1h 18m, `owner-trial` 11m 47s waiting for the owner, `test-audit` 8m 21s, `generate-issues` 6m 06s, `test-plan` 4m 14s |
| 7 | Failure surface | ✅ Built | Nothing sent back, no red gate, no question |
| 8 | Tests by phase | ✅ Built | 4 green gate runs and no red one; 85 green and 4 red test commands |
| 9 | Review findings | ✅ Built | 2 HIGH and 7 MEDIUM fixed; 9 LOW, 8 of them deferred |
| 10 | Where the tokens went, and the calculator | ✅ Built | $76.13 at the API's list price: `execute-issues` $27.46, the review $22.11; the forks PRAX-021 $8.58, PRAX-022 $4.92, PRAX-023 $11.61. The runs use the subscription: this is what the same tokens would cost on the API, not what was paid |
| 11 | History | ✅ Built | The runs of v0.5, v0.6 and v0.7 side by side (§15.3) |
| 12 | In the window | ⏳ v0.17 | The Run panel in v0.17; in full, with the reconcile report, in v3.1; live trackers in v3.2 |

### 15.3 The figures for the factory's own improvement (L6)

The History of the monitor, for the three runs in the screenshots:

| # | Figure | v0.5 | v0.6 | v0.7, at the trial | What a poor value points to |
|---|---|---|---|---|---|
| 1 | Working time | 5h 41m | 3h 57m | 2h 00m | The roadmap's sizes are off |
| 2 | Issues done | 4 of 4 | 3 of 3 | 4 of 6 | — |
| 3 | First-pass rate | 100% | 67% | 100% | Issues too big, or a specification with gaps |
| 4 | Sent back | 0 | 0 | 0 | Issues of one wave that touch the same files |
| 5 | Tests passed | 898 | 964 | 1149 | — |
| 6 | Findings open, of raised | 2 of 10 | 8 of 18 | 0 of 0, the review to come | The forks let defects through; the review checklist needs a rule |
| 7 | Time per issue | — | 39m 19s | 30m 25s | Issues too big for one fork |
| 8 | Cost at the API's list price | — | $76.13 | $99.85 so far | Too much context for an agent, or a larger model than the task needs |

## 16. Versions, releases and RELEASE.txt

1. ✅ **A phase is a minor version.** Phase `vA.B` is released as `A.B.0`, with the annotated tag `vA.B.0`.
2. ✅ **A fix after a release is a patch** of the latest release: `0.9.0` → `0.9.1`, whichever phase it fixes. It
   reaches Stable only between phases (D-050).
3. ✅ **A version is the major number**: v1 releases as `1.B.0`.
4. ✅ **Never downgrade.** A release needs:
   4.1. every issue closed, with no failed or awaiting issue in the execution report;
   4.2. every check of the trial confirmed or waived;
   4.3. every gate, the whole suite, green on the commit to be released (D-084);
   4.4. 🟡 no approval of the release by a person: G8 as a release gate comes in v4.3.
5. ✅ **The release commit** updates `VERSION`, `pyproject.toml` and `uv.lock`, `RELEASE.txt`, `CLAUDE.md`, the
   phase's Status in `ROADMAP.md` and the bug logs; `/release-version` tags it and pushes. From v0.7.0 the latest
   tag is Stable, the copy the owner works with; the owner installs it
   (`uv tool install --force git+ssh://git@github.com/ichMaster/praxora@vA.B.C`).
6. ⏳ **Deploy & Test** comes in v7: the deploy agent, the environments and green main to dev (v7.1); production
   with the owner's confirmation, the rollback and the Deploy panel (v7.2). The tests in the environment and the
   deploy report are not planned ❌.

The real entry of `RELEASE.txt` for 0.6.0, written by `/release-version` from the commits (shortened):

```text
Version 0.6.0 (2026-12-08)
---------------------------
- Phase v0.6 Chat: text only: one Agent SDK session per open project (app/server/chat.py, WS /ws/chat), ...
  tested against a fake SDK client and its failure scripts, never a paid call (PRAX-021).
- Markdown and highlighted code: markdown-it 15.0.3 and highlight.js 11.12.0 vendored with their licences
  (PRAX-022).
- The Chat tab connected: the prompt box, the reply streamed as it is written, the states (PRAX-023).
- Code review fixes: a trust step before a project's own .claude/ settings load (D-067), ... LOW findings are
  deferred to their phases, never fixed (D-068).
- The owner's trial on a Stoa trial worktree: checks 1-7 confirmed by the owner. The version review of v0
  was skipped at this phase by the owner (D-069).
- Format change: ~/.praxora/settings.json (trusted_projects, the projects whose own settings the owner
  trusted).
```

## 17. How thorough a run is

A preset sets the checks of a run (D-073, D-078, D-082). The three commands of
[ship-phase-commands.md](../../.claude/pipeline/ship-phase-commands.md), beside the target's presets:

| # | Check | `/ship-phase-fastest` | `/ship-phase` | `/ship-phase-full-check` | Status |
|---|---|---|---|---|---|
| 1 | Test plan before the issues | no | yes | yes | ✅ Built |
| 2 | Tests in each fork | its own files' tests | the whole suite | the whole suite | ✅ Built |
| 3 | Lint and tests on the merged result | once per batch | after each issue | after each issue | ✅ Built |
| 4 | Review 1 of each issue | — | — | — | ⏳ v5.3 |
| 5 | The owner's trial | yes | yes | yes | ✅ Built |
| 6 | Test audit | no | no | yes, the suite twice in parallel | ✅ Built |
| 7 | The plugins' checks: `agent-sdk-verifier-py`, `claude-security` | no | no | yes | ✅ Built |
| 8 | The phase's review, HIGH and MEDIUM fixed | no | yes; each fix runs its own files' tests, every gate once after the last | yes; every gate after each fix | ✅ Built |
| 9 | The whole version's review | no | no | yes, in the version's last phase | ✅ Built |
| 10 | Every gate on the commit to be released | yes | yes | yes | ✅ Built |
| 11 | Tests in the environment after the deploy | — | — | — | ❌ Not planned |

In all three, at most 3 forks run at once and an issue gets at most two attempts; a LOW finding is never fixed.
The target's presets never skip a person's gate. Praxora's fastest command skips the phase's review, which no
person approves; it keeps the owner's trial and the gates before the release.

## 18. What remains to be done

![What remains to be done: what is built today, the versions of the roadmap from v0.7 to v7 with what each brings to the SDLC, and the parts of the target that no version covers](praxora-sdlc-roadmap.svg)

### 18.1 In the roadmap

Each version of `specification/ROADMAP.md`, in order, and the parts of the target it brings. The phases of v0
are written in full; v1–v7 are outlines, each phase written in full before its version starts.

| # | Version | Name | Its phases | What it brings to the SDLC |
|---|---|---|---|---|
| 1 | v0.7–v0.13 | The window replaces VS Code | The chat with tools and permissions (v0.7, in its trial), files (v0.8), commits (v0.9), the terminal (v0.10), the chat's comfort, model and effort (v0.11, v0.12), commands, files and images (v0.13) | The work done in Praxora's own window; the pipeline put into a project (v0.13) |
| 2 | v0.14–v0.18 | The SDLC in the window | Documents (v0.14), the decision tracker, simplified (v0.15), the execution tracker (v0.16), the Run panel (v0.17), the Pipeline panel (v0.18) | The documents in two clicks; the Decisions tab; the issues and the releases; the Run panel; installing the pipeline |
| 3 | v0.19 | Design options | One design question becomes two or three options, a comparison, a recommendation and the owner's recorded choice, from the Spec panel | Station 2, Design; G2 as the owner's recorded choice |
| 4 | v0.20 | Spec from concept | A concept, in any language, becomes the specification the pipeline builds from: six steps, from the vision to the design brief | The inputs of a new product |
| 5 | v1 | Pipeline plugin | Onboarding of a project (v1.1), its configuration (v1.2), the skills as one plugin (v1.3), Stoa shipped on the plugin (v1.4) | Another product built by the same pipeline |
| 6 | v2 | Specification flow, visualized | The flow model from the project's configuration (v2.1); the Spec panel: each step's documents and their history (v2.2) | Stations 1–4 as a flow in the window |
| 7 | v3 | Tracking | The Run panel in full: the charts, the history, the reconcile report (v3.1); live trackers (v3.2); the `decision.*` and `criterion.*` events (v3.3) | The monitor in the window, in full; the decision events |
| 8 | v4 | Decisions and validation | Decision events and the queue (v4.1); criteria with evidence (v4.2); the release gate and waivers (v4.3); approvals, the approval gate and change proposals (v4.4) | Gate records; G8 as a release gate; G1 and G2 as approvals |
| 9 | v5 | Farm | Worktrees and the session manager (v5.1); the scheduler and the merge queue (v5.2); agent identity, the independent reviewer and blocking per issue (v5.3) | Review 1 for each issue; a merge queue |
| 10 | v6 | Server | The Linux box and the containers (v6.1); several projects in one server (v6.2); other machines and users (v6.3); isolation per user (v6.4) | Several users, each with every right (D-004) |
| 11 | v7 | Deployment | The deploy agent, the environments, green main to dev (v7.1); production with the owner's confirmation, the rollback and the Deploy panel (v7.2) | Station 9, Deploy; G9 as the owner's confirmation |

Open decisions that bear on these versions: D-048 (how other users authenticate, due at v6.1), D-051 (whether
`/design-options` writes v4.4's change proposals), D-052, D-054 and D-055 (onboarding, due at v1.1).

### 18.2 Not in the roadmap

No version of the roadmap covers these parts of the target. Each needs the owner's decision first, recorded with
`/decision`. The last column is a proposal of this document, not a decision.

| # | Part of the target | Why it is not planned | What would cover it (a proposal) |
|---|---|---|---|
| 1 | Four roles, each with its gates | D-004: every user can do everything, for now | Reopen D-004 when v6.3 brings other users: a role as a setting of the decision log, naming who may answer which kind of record |
| 2 | G3–G6 as approvals with records | No version names them; v4.4 covers the specification's approvals | A gate record opened by the skill that writes the document: `/upload-issues` waits for G3, `/execute-issues` for G4; a switch in `ship_phase_steps`, off by default |
| 3 | Task agents inside an issue | One fork writes an issue's code, tests and documents | The fork starts the Agent SDK's subagents for the code, the tests and the documents, and integrates them into the one commit; a setting of `execute_issues` |
| 4 | Review 2 by a person | No pull request per issue and no phase branch: the issues merge to main | A pull request per issue into a phase branch, merged after the owner's approval; it changes how `/execute-issues` merges |
| 5 | The review before the owner's trial | Praxora runs the trial first, then the phase's review | Swap the two steps in `/ship-phase`, so that the owner tries reviewed code |
| 6 | The Impact agent and the triage | A bug goes to the bug log, a missing function to the decision log | A skill that reads a bug or a request against the code and the specification and proposes its route; the owner's triage as a decision record |
| 7 | A new story inside the phase being built | A phase is fixed once its issues are generated | `/generate-issues --append` for the phase in progress, its issues joining the next wave of `/execute-issues` |
| 8 | Jira | D-003: GitHub only | None: GitHub stays |
| 9 | Tests in an environment, the deploy report | v7 names the deploy and the rollback, not these tests | Smoke and end-to-end tests after each deploy in v7.1, and a `deploy-report.md`, as tasks of v7 when it is written in full |
| 10 | L6 from the monitor's figures | The rules change by the owner's decisions (D-073, D-082) | At the end of each run, a report of the History's figures across runs, with a proposed change of `config.yaml` as an open decision |

### 18.3 In short

1. **Built:** the spine of the target from station 3 to station 8, the decision log, the run monitor, the event
   log with reconcile, and the presets.
2. **Next, in the roadmap's order:** the work moves into Praxora's window (v0.7–v0.18), the stations 2 and 1
   get their skills (v0.19, v0.20), the pipeline becomes a plugin for other products (v1), and then the gates
   as records (v4), Review 1 per issue (v5.3), several users (v6) and the deploy (v7).
3. **Not planned:** the four roles, the gates G3–G6, the task agents, the review by a person, the review before
   the trial, the triage of change requests, Jira, the tests in an environment, and L6 driven by the figures.

## 19. Sources and how to draw again

The facts of this document come from:

1. [AI-SDLC-FACTORY.md](../ai-sdlc/AI-SDLC-FACTORY.md), the target;
2. [SHIP-PHASE-PROCESS.md](../SHIP-PHASE-PROCESS.md) and
   [ship-phase-commands.md](../../.claude/pipeline/ship-phase-commands.md), the process as it runs;
3. [ROADMAP.md](../../specification/ROADMAP.md), the versions and their phases;
4. [DECISIONS.md](../../specification/DECISIONS.md), the decisions cited by their ids;
5. `RELEASE.txt`, the release of 0.6.0;
6. the runs in `tracking/runs/`: `run-20261207-223551` (v0.5), `run-20261208-174852` (v0.6) and
   `run-20261209-204244` (v0.7).

The diagrams are drawn by [praxora_sdlc_svg.py](praxora_sdlc_svg.py) from the lists in it; each part's status
is a value in those lists. Change them together with this document and draw again:
`uv run python docs/praxora-sdlc/praxora_sdlc_svg.py`. The screenshots are taken again by
`uv run python docs/praxora-sdlc/praxora_monitor_shots.py`. The interactive version in `html/` is built from
this document, the diagrams and the screenshots by [praxora_sdlc_html.py](praxora_sdlc_html.py):
`uv run python docs/praxora-sdlc/praxora_sdlc_html.py`. Build it again after each change of the document or of
the diagrams.
