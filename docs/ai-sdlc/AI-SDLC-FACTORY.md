# AI SDLC: spec-driven code generation through an AI Software Factory

*An interactive version of this document, to open in a browser: [html/index.html](html/index.html); the same
in five slides: [html/presentation.html](html/presentation.html).*

## Summary

This document describes a way to build software in which **AI agents do the work at every step** (drafting,
building, checking, reviewing, releasing, deploying and testing) and **four roles approve it at nine quality
gates**: the Product Owner (PO), the Solution Architect (SA), the Engineer (ENG) and the Quality Engineer (QE).
The work goes epic by epic, in the order of the roadmap, as the architecture says to build it, and back to
the backlog.

![AI SDLC at a glance: the project's inputs (the roadmap, the architecture, the backlog), then three blocks (Specification Design, the AI Software Factory, Deploy & Test), each with its agents, its documents, the people who approve it and its gates; the factory monitor above them, reading their events; the decision tracker below them, where all four roles pass the gates and give their answers; the way back to the backlog; the change requests; the trace every step leaves](ai-sdlc-overview.svg)

The flow, block by block:

1. **The project's three inputs**, ready before the factory runs:
   1.1. **Backlog**, in Jira: *what* to do. The epics, the stories, the bugs and the change requests, in the
   PO's order.
   1.2. **Roadmap**, `ROADMAP.md` in git: *in what order*. The sequence of the epics and of each epic's
   stories. The PO plans the backlog's items into it, with the SA for the dependencies. The factory takes the
   next epic from it.
   1.3. **Architecture**, `ARCHITECTURE.md` in git: *how to build the system*. The components, the
   contracts, the stack and the rules every agent follows. The SA keeps it; the Design station (2) updates it
   with each epic.
2. **Specification Design** (stations 1–4: Plan, Design, Stories and tasks, Test plan). An agent drafts each
   document: `epic.md`, `design.md`, `stories.md`, `testing.md`. The PO, the SA and the QE approve them at
   gates G1–G4.
3. **The AI Software Factory** (stations 5–6). The stories run in parallel waves, and each story's tasks are
   run by several agents at once. Each story has two reviews, one by an AI agent and one by the Engineer
   (G5). The whole epic has one more review and a test audit, approved by the SA and the QE (G6).
4. **Deploy & Test** (stations 7–9: Acceptance, Release, Deploy & Test). The PO and the QE try the build (G7). The
   epic ships as its own version with its changelog (G8). It is deployed to its environment and tested there
   (G9).
5. **Back to the backlog** (loop L5). What the tests in the environment and the users find becomes bugs and
   new needs, and the next epic is planned from them.
6. **Change requests**, a bug or a whole new story, come in at any time. The Impact agent analyses each one,
   and the PO and the SA triage it into one of four routes.
7. **The decision tracker** (`decisions.jsonl`, with `DECISIONS.md` generated from it) is where all users steer
   the process: they pass the gates G1–G9, answer the agents' questions, triage change requests, waive checks
   and start or resume runs. The run waits on an open decision, and the agents read each answer (§14).
8. **The factory monitor** follows every run live from its event log: where the run is, what waits for whom,
   the time, the failures, the tests, the review findings, the tokens and their cost, and every earlier run
   (§15).

Every step leaves a trace: a document in git, a status in Jira, an event in the run's log, and a decision
record at each gate. The code, the documents and the release tags live in **git**. The git host (GitHub or
another) holds only the code and the pull requests, with no issues and no project boards.

What the document holds:

| # | Section | What it covers |
|---|---|---|
| 1 | [The flow at a glance](#1-the-flow-at-a-glance) | The whole flow in one diagram: the stations, their agents, documents, people and gates |
| 2 | [The approach](#2-the-approach) | The principles the flow keeps |
| 3 | [The roles](#3-the-roles) and [the quality gates](#4-the-quality-gates) | Who approves what, and what each gate checks |
| 4 | [Inside the AI Software Factory](#5-inside-the-ai-software-factory) | The agents of every station; the parallel work; one story step by step; the epic's review |
| 5 | [Change requests](#6-change-requests) | The four routes of a bug or a new story |
| 6 | [Work items in Jira](#7-work-items-in-jira) | The work items, their statuses and the integration |
| 7 | [The process in detail](#8-the-process-in-detail), [each step](#9-each-step-what-the-ai-does-and-what-people-do) and [who does what](#10-who-does-what-at-each-station) | Every step: what the AI does, what it reads and writes, the person and the gate, Jira |
| 8 | [The documents](#11-the-documents) | Every document: what it holds, which agent writes it, who reads it |
| 9 | [Feedback loops](#12-feedback-loops) and [logging](#13-logging) | How a failure is fixed where it is found; how a run is followed and checked |
| 10 | [The decision tracker](#14-the-decision-tracker) | How every user steers the process: the gates, the questions, the triage, the waivers |
| 11 | [The factory monitor](#15-the-factory-monitor) | An example run on the monitor; what it collects and what it gives in analysis |
| 12 | [Versions, releases and the changelog](#16-versions-releases-and-the-changelog) and [how thorough a run is](#17-how-thorough-a-run-is) | The versions, the deploy, and the presets |
| 13 | [Where it comes from](#18-where-it-comes-from) | The delivery pipeline of this repository that the approach generalizes |

## 1. The flow at a glance

![AI SDLC: an epic's way through the AI Software Factory: the roadmap, the architecture and the backlog, the stations, the roles and their quality gates, the factory, the feedback loops, the change requests, Jira, the release and the logging](ai-sdlc-flow.svg)

How to read it:

1. **The project comes first.** The column on the left holds the project's three inputs:
   1.1. the **Roadmap** (`ROADMAP.md`) gives Plan the next epic, in order, with its stories;
   1.2. the **Architecture** (`ARCHITECTURE.md`) says how to build the system, and the factory follows it;
   1.3. the **Backlog** (Jira) receives what the epic's delivery finds and the change requests, and the
   Product Owner plans its items into the roadmap.
2. **Three bands, stations 1–9.**
   2.1. *Specification Design* (1–4) runs left to right.
   2.2. *The AI Software Factory* (5 and 6) builds the stories and reviews the epic.
   2.3. *Deploy & Test* (7–9) runs right to left: acceptance, release, and the deploy with its tests.
   2.4. Station 9 returns to the backlog, so the drawing is one cycle. The next epic starts only after the
   previous one is released and verified, so it is planned on the code as it really is.
3. **Each station is one chain:** the AI agent that does the work, the document it writes, the people who
   check it, and the gate they pass. The agents work at every station, not only in the factory; people
   approve.
4. **The people** are shown with a person icon in their role's colour, under each station and wherever the
   factory needs them.
5. **G1–G9** are the quality gates. At each one the named role approves the work, or it goes back to its step.
6. **L1–L6** are the feedback loops. A failure is fixed where it is found, and what people meet in use comes
   back as the next epics.
7. **Change requests** come in at any time. Each is analysed by an AI agent, triaged by the Product Owner and
   the Solution Architect, and routed (§6).
8. **The band under the change requests** holds the decision tracker, where all four roles steer the process
   (§14), and the factory monitor, which shows each run from its event log (§15).
9. **The three cards** show the integrations: Jira for work items and statuses, the release with its version
   and changelog, and the logging that records the run.

## 2. The approach

1. **Specification first.** The factory builds only what an approved epic asks for, within its acceptance
   criteria and Definition of Done. It takes the epics and their stories in the roadmap's order and builds
   them as the architecture says. The roadmap, the architecture, the specification and the decision log are
   the source of truth. Where
   earlier fixes moved the code away from the documents, the code is ground truth and the documents are
   corrected.
2. **AI does the work, people pass the gates.** Every station has its agent (§5.1). Agents draft the epic,
   the design, the stories and the test plan, write the code, the tests and the documents, review them,
   prepare the release, deploy it and test it in its environment. A gate counts as passed only on the named
   role's word.
3. **Small stories, smaller tasks.** An epic becomes 2–5 stories. Each story becomes tasks that one agent
   can finish: the code, the tests, the documents. Each story is one commit with its own tests.
4. **Parallel at two levels, merged one at a time.**
   4.1. The stories of a wave run at the same time, and inside each story its tasks run at the same time.
   4.2. Each story works in its own git worktree.
   4.3. The stories merge into the epic branch one at a time, and the checks run again after each merge.
5. **Two reviews per story, one per epic.** An AI reviewer that did not write the story reviews it first. Then
   the Engineer reviews its pull request. After the last wave the whole epic is reviewed as one, and its tests
   are audited.
6. **Checks on every change.** Lint, types and tests run on every story, every merge, every fix and every
   release commit. Nothing is merged on a red check.
7. **Every epic ships.** An epic is reviewed, accepted, released as its own version, deployed and tested in
   its environment before the next epic is planned.
8. **One door for change.** All work enters through the backlog. A bug or a new story arrives as a change
   request. Its impact is analysed, it is triaged, and it takes a route. Nothing changes the epic in progress
   without passing the gates again.
9. **Everything leaves a trace.** Each step writes a document and each gate is a record. Each action is an
   event, and a reconcile report compares what the steps claimed with git and Jira.
10. **Thoroughness is a setting.** Presets trade the run's time against the number of automated checks (§17).
    They never skip a quality gate.
11. **Feedback closes the loop.** Each failure becomes a fix with a regression test, each bug found in use a
    story, and each slow or wrong step of the factory a change of its rules.

## 3. The roles

| # | Role | What they own | Gates they pass | Questions they answer | Also |
|---|---|---|---|---|---|
| 1 | Product Owner (PO) | The value: the backlog, the roadmap's order, the epics, the priorities, the acceptance | G1 Scope; G3 Story map, with the SA; G7 Accepted, with the QE; G8 Release, with the ENG | Scope, priority, a borderline acceptance call, a waiver | Orders the backlog and plans its items into the roadmap, with the SA; files and triages change requests, with the SA; turns new needs into backlog items |
| 2 | Solution Architect (SA) | The design: `ARCHITECTURE.md`, the components, the contracts, the architecture decisions | G2 Design; G3 Story map, with the PO; G6 Epic, with the QE | Design and contract questions of a blocked story; a held review finding | Keeps the architecture; sets the roadmap's dependencies, with the PO; triages change requests, with the PO; keeps the factory's rules, with the ENG |
| 3 | Engineer (ENG) | The code: each story's quality, the tooling, the deployment | G5 Story, on every story; G8 Release, the release commit; G9 Verified, the deployment, with the QE | Code and tooling questions of a blocked story; a story that used up its tries | Keeps the factory's rules, with the SA; decides a rollback |
| 4 | Quality Engineer (QE) | The tests: the test plan, the audit, the acceptance checks, the tests in the environment | G4 Test plan; G6 Epic, the tests and the audit; G7 Accepted, with the PO; G9 Verified, with the ENG | Which layer a test belongs to; whether a check can be automated | Files bugs from acceptance, from the environment and from use |
| 5 | AI agents | All the drafting, building, checking and reviewing (§5) | None | None: they ask | Each agent's work is an event in the log |

One person may hold several roles in a small team. The gates stay separate, each with its own record.

## 4. The quality gates

| # | Gate | Station | Who passes it | What they check | What the AI prepares, and which agent | If it does not pass |
|---|---|---|---|---|---|---|
| G1 | Scope | 1 Plan | PO | The goal, the acceptance criteria, what is left out, the decisions due at the epic | The Planning agent: `epic.md` for the roadmap's next epic, the goal, the criteria and the Definition of Done, with the backlog's items | Back to Plan with the PO's comments |
| G2 | Design | 2 Design | SA | The components touched, the contract changes and the tests that pin them, the risks, the decisions to record | The Design agent: `design.md`, within `ARCHITECTURE.md` and reconciled with the real code | Back to Design; another option is drafted |
| G3 | Story map | 3 Stories | PO and SA | Each story small, valuable and testable; each task one agent's work; the dependencies and the waves right | The Story agent: `stories.md` with the tasks and waves; the stories and sub-tasks in Jira | Back to Stories; the map is redrawn |
| G4 | Test plan | 4 Test plan | QE | Every criterion covered, each test at the right layer, the checks a person must make | The Test-plan agent: `testing.md` § Test plan | Back to Test plan |
| G5 | Story | 5 Factory, each story | ENG | The pull request, after the checks and the AI review: correct, readable, tested, within the design | The story's agents and the AI reviewer: the diff, the checks' results, the review's findings and fixes | Changes asked: the story's agents rework it (L2) |
| G6 | Epic | 6 Epic review | SA and QE | The SA checks the epic's code against the design. The QE checks the tests and the audit | The Epic reviewer and the Test auditor: `code-review.md`, `testing.md` § Audit, the fixes of every high and medium finding | Back into the factory as fix stories (L3) |
| G7 | Accepted | 7 Acceptance | PO and QE | Each check of the test plan on the built epic: confirmed, failed or waived | The Acceptance agent: the numbered checklist with the commit to try; a failure record for each failed check | A Jira Bug and a fix story through the factory (L4); the check is tried again |
| G8 | Release | 8 Release | PO and ENG | The PO: the changelog, the version, any waiver named in it. The ENG: the release commit and its checks | The Release agent: the release commit with every check green, the changelog, the tag, the Jira Fix Version | No release; the epic waits |
| G9 | Verified | 9 Deploy & Test | ENG and QE | The ENG: the deployment, its health and its logs. The QE: the smoke, end-to-end and regression tests in the environment | The Deploy agent: the deployment of the tag, the tests run there, `deploy-report.md` | A rollback to the previous version; a Jira Bug; the fix ships as a patch `X.Y.Z` (§6, route 2) |

Every gate passed is a decision record with its reason and a `gate.passed` event. The run monitor shows each
open gate, who it waits for and for how long.

## 5. Inside the AI Software Factory

![Inside the AI Software Factory: the documents it takes in, the orchestrator, the waves of stories on a time line, one story in detail with its tasks run by agents at the same time, its two reviews and the documents each step writes, and the review of the whole epic](ai-software-factory.svg)

### 5.1 The agents of every station

Every station has its agent, and the factory has several. An agent drafts; a person approves at the gate.

| # | Agent | Where | What it does | What it writes |
|---|---|---|---|---|
| 1 | Planning agent | Station 1 | Drafts the roadmap's next epic, with the backlog's items: the goal, the acceptance criteria, the Definition of Done, the open decisions and the bugs it takes in | `epic.md` |
| 2 | Design agent | Station 2 | Reconciles the epic with `ARCHITECTURE.md` and the real code; drafts the components, the contract changes with their tests, the risks | `design.md`; `ARCHITECTURE.md` updated |
| 3 | Story agent | Station 3 | Splits the epic into the roadmap's stories and each story into tasks; sets the dependencies and the waves; syncs them to Jira | `stories.md`, `jira-report.md` |
| 4 | Test-plan agent | Station 4 | Maps every criterion to an automated test or to a check for a person | `testing.md` § Test plan |
| 5 | Orchestrator | Station 5, and the run | Orders the stories into waves by their dependencies. Gives each story a team of agents in its own git worktree. Takes a triaged change request into the next wave. Merges the stories one at a time. Moves Jira. Logs every event | `execution-report.md`, the run log |
| 6 | Story lead | Station 5, one per story | Reads the story, the design and its planned tests; splits the story into tasks, one Jira sub-task each; integrates the tasks into one commit `KEY-123: title` | The story's commit |
| 7 | Task agents: code, test, docs | Station 5, several per story | Each does one task at the same time as the others, in its own sandbox on the story's branch | The code, the tests, the documents |
| 8 | AI reviewer | Station 5, Review 1 | A fresh agent that did not write the story. It reviews the story against its criteria, the design, security and the quality of the tests | Findings on the pull request |
| 9 | Epic reviewer | Station 6 | Reviews the whole epic as one: the design kept, the contracts, duplication across stories, a security scan | `code-review.md` |
| 10 | Test auditor | Station 6 | Checks the tests against the test plan and the testing strategy: coverage, no skips, no network | `testing.md` § Audit |
| 11 | Acceptance agent | Station 7 | Hands over the checklist with the commit to try; records each answer; opens a Bug and a fix story for a failed check | `testing.md` § Acceptance |
| 12 | Release agent | Station 8 | Runs every check on the release commit; bumps the version; writes the changelog; tags and pushes | `CHANGELOG.md`, `VERSION`, the tag |
| 13 | Deploy agent | Station 9 | Deploys the tag to the environment; runs the smoke, end-to-end and regression tests there; checks health and logs; rolls back on a red check | `deploy-report.md` |
| 14 | Impact agent | Change requests | Reads a change request against the code and the documents, and proposes its route | `changes.md` |

### 5.2 Parallel work

1. **Stories.** A wave is the set of stories with no open dependency. Up to N stories of a wave run at the same
   time, each in its own git worktree and branch.
2. **Tasks.** Inside a story, up to M task agents run at the same time. The story lead integrates their work.
3. **Merges.** Stories merge into the epic branch one at a time, and every check runs again on the merged
   result. A conflict or a red check sends the story back to its agents (L1).
4. **Waves.** A wave starts when every story of the wave before it is merged. A change request routed into the
   epic joins the next wave.
5. **Limits.** N, M and the number of tries before a story is Blocked are settings of the preset.

### 5.3 One story, step by step

The diagram shows under each step the document it writes, its Jira status and its events in the log.

1. The **story lead** splits the story into tasks, one Jira sub-task each, and the story moves to In Progress.
2. The **task agents** run at the same time: the code, the tests from the test plan, the documents, contracts
   and migrations.
3. The story lead **integrates** the tasks into the story's commit.
4. The **checks** run: lint, types, unit and integration tests, and the test plan's tests for the story. A red
   check goes back to the agents (L1), at most N tries.
5. **Review 1, by AI**, puts the story in AI review. A finding goes back to the agents (L2) and the checks run
   again.
6. **Review 2, by the Engineer** (G5), puts the story in Code review. The Engineer approves the pull request or
   asks for changes (L2).
7. The orchestrator **merges** the story into the epic branch and the checks run again; the story is Done.

A story whose agent has a question is Blocked. The question goes to the Engineer, or to the Solution Architect
or the Product Owner when it is theirs, and the answer is a decision record.

### 5.4 The epic's review

After the last wave the whole suite runs on the epic branch. The epic reviewer and the test auditor work at
the same time. Every high and medium finding becomes a fix story that runs through the same story pipeline
(L3). A low finding becomes a backlog task in Jira. The Solution Architect and the Quality Engineer then pass
G6, and the epic's build goes to acceptance.

## 6. Change requests

A change request is a Jira issue of type Change Request. Anyone on the team files it, or the Product Owner
takes it in from a stakeholder, a user, the Quality Engineer (in acceptance or in the environment) or
operations. It is either a **bug** or a whole
**new story**. It enters through one door:

1. **Impact analysis (the Impact agent).** It finds the stories, design, contracts and tests the request touches, estimates
   its size, decides whether it is a bug or a story, and proposes a route. The analysis is a comment on the
   request and a line in `EPIC/changes.md`.
2. **Triage (PO and SA).** They choose the route. The choice is a decision record with its reason.
3. **Route.** The request becomes a Bug or a Story linked to it, and takes one of four routes:

| # | Change request | Route | Gates passed again | Jira | Released in |
|---|---|---|---|---|---|
| 1 | A bug in the epic being built | A fix story in the factory's next wave, with a regression test | G5 on the fix story; G7 on its check | A Bug linked to the request and to its story; Fix Version `X.Y.0` | The epic's version `X.Y.0` |
| 2 | A bug in a released version | A patch: a fix story through the factory, its check, a release, the deploy and its tests | G5, G7 on that check, G8, G9 | A Bug with Affects Version `X.Y.0` and Fix Version `X.Y.Z` | The patch `X.Y.Z` |
| 3 | A new story inside the current epic | A scope change: the story map and the test plan are updated, then the story joins the next wave | G1 and G3 (PO, SA), G4 (QE), then G5 and the gates after it | A Story under the Epic, linked to the request | The epic's version `X.Y.0` |
| 4 | A new story for later | To the backlog, in the Product Owner's order, planned with a later epic | G1 of the epic that takes it | A Story in the backlog | A later version |

A change that lands after the epic passed G6 is reviewed again with its fix stories before acceptance. A
request waiting for triage shows in the monitor beside the open gates.

## 7. Work items in Jira

| # | Level | What it is | In Jira | In git |
|---|---|---|---|---|
| 1 | Roadmap | The sequence: the milestones, the epics and each epic's stories, in the order the factory runs them | The Epics' order; the Fix Versions | `ROADMAP.md` |
| 2 | Backlog | The work not yet planned: epics, stories, bugs, change requests | The Jira backlog, in the Product Owner's order | — |
| 3 | Milestone | A group of epics that ends in a major version | A label, or a parent issue above the epics | Major version `X.0.0` |
| 4 | Epic | One deliverable slice of the product | Epic with its acceptance criteria and Fix Version | Released as minor version `X.Y.0`, tag `vX.Y.0` |
| 5 | Story | One independently verifiable change | Story under its Epic: acceptance criteria, story points, area label, Fix Version, `blocks` links | One commit `KEY-123: title`, one pull request |
| 6 | Sub-task | One agent's task inside a story | Sub-task of the story: code, tests or documents | Part of the story's commit |
| 7 | Bug | A failure found in acceptance, in the environment after the deploy, or in use | Bug linked to its story or epic; Affects Version and Fix Version | A fix commit with a regression test |
| 8 | Change Request | A bug or a new story asked for at any time | Change Request, linked to the Bug or Story it becomes | `EPIC/changes.md`; the route in the decision log |
| 9 | Review finding | A defect a review found | A comment on the story; a deferred finding becomes a backlog Task labelled `review-finding` | A fix commit `fix(area): … (epic review #N)` |

The statuses:

| # | Item | Statuses, in order | Who moves it |
|---|---|---|---|
| 1 | Story | To Do → In Progress → AI review → Code review → Done; Blocked at any point | The factory; Code review → Done follows the Engineer's approval (G5) and the merge |
| 2 | Sub-task | To Do → In Progress → Done | The factory, as its agent works |
| 3 | Epic | Planned (G1) → Ready (G4) → In build → In review → Accepted (G7) → Released (G8) → Verified (G9) | The factory, after each gate is passed |
| 4 | Change Request | New → Analysed → Triaged → Routed | The factory (analysis); the PO and the SA (triage) |
| 5 | Bug | Open → In Progress → Done (in its Fix Version) | The factory; the release closes it |

How the integration works:

1. The factory talks to Jira through its REST API or an MCP server for Jira. The token comes from the
   environment and is never written to a log, a document or a commit.
2. The factory writes to Jira:
   2.1. it creates stories, sub-tasks, links, labels and Fix Versions;
   2.2. it moves statuses and adds comments with commits, check results and review findings;
   2.3. it releases versions.
3. The factory reads from Jira the backlog (the epics, the open bugs, the change requests, in the Product
   Owner's order) and the statuses that the reconcile report checks.
4. Every commit message starts with its story's key (`PAY-121: Refund API`). When the git host is connected
   to Jira, the story shows its commits and its pull request.
5. The sync can be repeated safely. A story whose key is already in `jira-report.md` is not created a second
   time.

## 8. The process in detail

![AI SDLC: the process in detail, in five lanes: the people, the factory, the documents and git, Jira, and the event log](ai-sdlc-process.svg)

Each step of the factory names the agent that does it. `EPIC/` in the diagram and in the tables below is the
epic's folder, `delivery/<epic key>/` (for example
`delivery/PAY-120/`). `RUN` is the run's id.

## 9. Each step: what the AI does and what people do

| # | Step | What the AI does | Reads | Writes | Role and gate | Jira |
|---|---|---|---|---|---|---|
| 0 | Intake and run plan (Orchestrator) | Selects the epics in the roadmap's order, adds the earlier ones not yet released, orders them, skips the released ones; checks that the tree is clean, every check is green and Jira is reachable; records the run's plan; opens the run log | `ROADMAP.md`, the backlog, the settings and the preset, the git tags, an unfinished run | The run's plan as a decision record; `runs/RUN/events.jsonl` | PO: orders the backlog and plans it into the roadmap, starts the run, approves its plan, resumes an unfinished run or starts a new one | Reads the backlog: Epics, Bugs, change requests; creates each epic's Fix Version `X.Y.0` |
| 1 | Plan the epic (Planning agent) | Drafts the roadmap's next epic: the goal, the acceptance criteria and the Definition of Done, with the backlog's items; lists the open decisions and the bugs the epic takes in | `ROADMAP.md`, the decision log, the open Jira bugs, the last release's reports | `EPIC/epic.md`; decision records | PO passes **G1 Scope** and answers the decisions due at the epic | Epic: Planned, with its criteria |
| 2 | Design (Design agent) | Reconciles the epic with the real code; drafts the components, the contract changes with the tests that pin them, the risks and the decisions to record | `epic.md`, `ARCHITECTURE.md`, the contracts, the code, earlier reviews | `EPIC/design.md`; `ARCHITECTURE.md` and the contracts updated | SA passes **G2 Design** | — |
| 3 | Stories and tasks (Story agent) | Splits the epic into 2–5 stories and each story into tasks; sets exact dependencies and parallel waves; turns each open bug into a story; syncs it all to Jira | `epic.md`, `design.md`, the roadmap's stories for the epic, the code, the open Jira bugs | `EPIC/stories.md`; `EPIC/jira-report.md` | PO and SA pass **G3 Story map** | Stories and Sub-tasks created, To Do, with `blocks` links |
| 4 | Test plan (Test-plan agent) | Maps every criterion and Definition-of-Done item to an automated test (layer, file, name, fixtures) or to a numbered check for a person | `epic.md`, `design.md`, `stories.md`, the testing strategy, the existing tests | `EPIC/testing.md` § Test plan | QE passes **G4 Test plan** | Epic: Ready |
| 5 | Build the stories (the factory, §5: the Orchestrator, story leads, task agents, AI reviewers) | Runs the waves; per story: tasks by agents at the same time, integration, checks, Review 1 by AI, merge after G5; the checks again after each merge | The stories, tasks, design, test plan, `ARCHITECTURE.md`, the factory's rules | One commit per story; `EPIC/execution-report.md`; decision records of the answers | ENG passes **G5 Story** on each pull request; ENG, SA or PO answers a blocked story | Story: In Progress → AI review → Code review → Done; Sub-tasks move; Blocked for a question |
| 6 | Epic review and test audit (Epic reviewer, Test auditor) | Reviews the whole epic with a security scan; audits the tests; fixes every high and medium finding through a fix story with a regression test; defers a low one | The epic's commits and files, `design.md`, `testing.md`, the review checklist | `EPIC/code-review.md`; `EPIC/testing.md` § Audit; fix commits | SA and QE pass **G6 Epic**; a finding that cannot be fixed now is held as a decision | Epic: In review; a deferred finding becomes a backlog Task |
| 6b | Milestone review (Epic reviewer; full preset, in the last epic of a milestone) | Reviews every epic of the milestone built so far as one whole, with the earlier reviews' open findings; fixes high and medium | Every review of the milestone, the code of its epics | `MILESTONE-review.md`; fix commits | SA and QE, as in G6 | As in step 6 |
| 7 | Acceptance (Acceptance agent) | Hands over the numbered checklist with the commit to try; a failed check gets a failure record, a Jira Bug and a fix story through the factory | The test plan's checks, the Definition of Done | `EPIC/testing.md` § Acceptance; fix commits | PO and QE run each check and answer confirmed, failed or waived; they pass **G7 Accepted**. The run waits for every answer | Epic: Accepted; a failed check becomes a Bug linked to its story |
| 8 | Release (Release agent) | Runs every check on the release commit; bumps the version; writes the changelog from the commits and the Jira stories and bugs; commits, tags `vX.Y.0` and pushes | The execution report, the git log since the last tag, the Fix Version's stories and bugs | `VERSION`, the build manifest, `CHANGELOG.md`, the roadmap's status; tag `vX.Y.0` | PO passes **G8 Release**, with any waiver; ENG approves the release commit and its checks | Fix Version released with the release notes; the fixed Bugs Done |
| 9 | Deploy & Test (Deploy agent) | Deploys the tagged release to the target environment; runs the smoke, end-to-end and regression tests there; checks health and logs; rolls back on a red check | The tag `vX.Y.0`, the deployment configuration, the test plan's checks for the environment | `EPIC/deploy-report.md`: the environment, the version, the tests and their results, any rollback | ENG and QE pass **G9 Verified**: the ENG the deployment and its health, the QE the tests in the environment | Epic: Verified; a failure becomes a Bug with Affects Version `X.Y.0` |
| — | Report and reconcile (Orchestrator) | Reports the epic; compares what the steps claimed with git and Jira; starts the next epic | The event log, git, Jira | `runs/RUN/reconcile.md` | PO reads the report | Statuses read and compared with the run's claims |
| — | After the run | The next run's Plan takes in the backlog; each open Bug becomes a story with a regression test (L5) | — | — | PO orders the backlog again: the Bugs from G7 and G9, the change requests for later, the new needs | The backlog, ordered |
| CR | Change request (Impact agent) | Analyses the impact; after triage, routes the request (§6) | The request, the epic in progress, `design.md`, `stories.md`, the code, the releases | `EPIC/changes.md`; the route as a decision record; the new or fix story in `stories.md` | Anyone files; PO and SA triage; G1, G3 and G4 again for a story inside the epic | Change Request → Bug or Story, linked |

## 10. Who does what at each station

| # | Station | Product Owner | Solution Architect | Engineer | Quality Engineer | AI agents |
|---|---|---|---|---|---|---|
| 0 | Backlog, roadmap, architecture, intake | **Orders the backlog; plans the roadmap**; starts the run | **Keeps the architecture**; sets the roadmap's dependencies | Consulted on the architecture | Files bugs | Read the roadmap, plan the run (Orchestrator) |
| 1 | Plan | **Approves (G1)** | Consulted | — | Consulted on the criteria | Draft the epic (Planning agent) |
| 2 | Design | Informed | **Approves (G2)** | Consulted | — | Draft the design (Design agent) |
| 3 | Stories and tasks | **Approves (G3)** | **Approves (G3)** | Consulted on the tasks | — | Split and sync (Story agent) |
| 4 | Test plan | Informed | — | — | **Approves (G4)** | Map the tests (Test-plan agent) |
| 5 | Build | Answers scope questions | Answers design questions | **Approves each story (G5)** | — | Build, check, Review 1 (the factory's agents) |
| 6 | Epic review | Informed | **Approves (G6)** | Fixes held findings with the AI | **Approves the tests (G6)** | Review, audit, fix (Epic reviewer, Test auditor) |
| 7 | Acceptance | **Approves (G7)** | — | — | **Approves (G7)** | Hand over the checklist, fix failures (Acceptance agent) |
| 8 | Release | **Approves (G8)** | — | **Approves the release commit (G8)** | Informed | Prepare and tag (Release agent) |
| 9 | Deploy & Test | Informed | — | **Approves the deployment (G9)**; decides a rollback | **Approves the tests in the environment (G9)** | Deploy, test, roll back (Deploy agent) |
| CR | Change request | **Triages** | **Triages** | Files | Files | Analyse the impact (Impact agent) |

## 11. The documents

Each station's agent writes its document, and a person checks it at the station's gate. The flow diagram
shows each document beside its station; the factory diagram shows the documents each step of a story and of
the epic writes.

| # | Document | What it holds | Written by | Read by |
|---|---|---|---|---|
| 1 | `ROADMAP.md` | The sequence the factory runs: the milestones, the epics in order, each epic's stories, each epic's goal and status | The PO, with the SA for the dependencies; the release (the status) | Intake, Plan, Stories |
| 2 | `ARCHITECTURE.md`, the contracts, the testing strategy | How to build the system: the components, the contracts, the stack, the rules every agent follows; how it is tested | The SA; the Design agent updates it at G2, and a story that changes a contract updates it with the test that pins it | Design, stories, every agent of the factory, test plan, reviews |
| 3 | `factory-rules.md` | The coding guide, the review checklist, the checks and the presets the agents follow | The SA and the ENG; a change is a decision record (L6) | Every agent, both reviews |
| 4 | `decisions.jsonl` and the generated `DECISIONS.md` | Every decision and every gate passed: the question, the answer, the reason, the links | Only the decision command, at each gate and answer (§14) | Plan (decisions due), every agent that waits on an answer, people, the monitor, reconcile |
| 5 | `EPIC/epic.md` | The goal, the acceptance criteria, the Definition of Done | The Planning agent; the PO approves (G1) | Every later step |
| 6 | `EPIC/design.md` | The components, the contract changes, the risks | The Design agent; the SA approves (G2) | Stories, test plan, both reviews |
| 7 | `EPIC/stories.md` | The stories, their tasks, files, tests, dependencies and waves | The Story agent; the PO and the SA approve (G3); change requests | Sync, the factory, the audit |
| 8 | `EPIC/jira-report.md` | Each story and sub-task mapped to its Jira key | The Story agent, at the sync to Jira | The factory, reconcile |
| 9 | `EPIC/testing.md` | § Test plan; § Audit; § Acceptance with the answers and the failure records | The Test-plan agent (G4), the Test auditor, the Acceptance agent (G7) | Stories, the factory, the reviews, acceptance |
| 10 | `EPIC/execution-report.md` | Each story's commit, checks, reviews, attempts and answers | The Orchestrator | Release, the next epic |
| 11 | `EPIC/code-review.md` | The epic review's findings by severity, the fixes, the architecture impact | The Epic reviewer; the SA and the QE approve (G6) | G6, the milestone review, the next epic |
| 12 | `EPIC/changes.md` | Each change request: its impact and its route | The Impact agent; the PO and the SA triage | Triage, the factory, the next epic |
| 13 | `MILESTONE-review.md` | The whole milestone reviewed again | The Epic reviewer, in the milestone review | Later reviews |
| 14 | `CHANGELOG.md`, `VERSION`, build manifest | The version and what each version changed | The Release agent; the PO and the ENG approve (G8) | People, the next release |
| 15 | `EPIC/deploy-report.md` | The environment, the version deployed, the tests run there and their results, any rollback | The Deploy agent; the ENG and the QE approve (G9) | People, the next epic's Plan |
| 16 | `runs/RUN/events.jsonl` | Every step's events, every gate, every tool call of the run | Every step; the hooks on the agents' tool calls | The monitor, reconcile, the resume of a stopped run |
| 17 | `runs/RUN/reconcile.md` | Where the events, git and Jira disagree | The Orchestrator, at reconcile | People; a defect it points to becomes a review finding |
| 18 | Jira: the backlog, Epics, Stories, Sub-tasks, Bugs, Change Requests, Fix Versions | The work items and their statuses | The factory; people (the backlog's order, epics, bugs, change requests) | People, Plan (the backlog, bugs), reconcile |

## 12. Feedback loops

| # | Loop | What starts it | What happens | The limit |
|---|---|---|---|---|
| L1 | Checks | A red check or a merge conflict on a story | The story goes back to its agents with the failure, then is checked and merged again | At most N tries; then the story is Blocked and the Engineer decides |
| L2 | Story review | A finding of Review 1 (AI), or changes asked at Review 2 (ENG) | The story's agents rework it; the checks and the reviews run again | The story is not merged until the Engineer approves it (G5) |
| L3 | Epic review | A high or medium finding of the epic review or the test audit | A fix story with a regression test runs through the story pipeline; a low finding is deferred to the backlog | G6 is not passed while a high or medium finding is open, unless it is held as a decision |
| L4 | Acceptance | A check of the PO or the QE fails | A failure record and a Jira Bug; a fix story through the factory; the check is tried again | The epic is not released until every check is confirmed or waived |
| L5 | Deploy and use | A red test in the environment (G9), a failure in use, or a new need | A rollback for a failed deployment; a Jira Bug or a backlog item, in the PO's order; a bug in a released version becomes a patch (§6, route 2); the next epic's Plan takes in the rest; each bug becomes a story with a regression test that follows its steps | Each open Bug gets a story or a named later epic |
| L6 | Factory | The monitor's figures (§15.3) and the reconcile report | Time per story, first-pass rate of each review, time waiting at each gate, findings and cost show where the factory is slow or wrong; its rules, prompts and presets are changed | A change of the factory is itself a decision record, kept by the SA and the ENG |

## 13. Logging

1. **The event log.** Each run has one append-only file, `runs/RUN/events.jsonl`.
   1.1. Every step appends an event when a node starts, ends, waits at a gate, is blocked or fails. The nodes
   are run, milestone, epic, station, wave, story, task, review, finding, change request, release and deploy.
   1.2. Each event carries its time, its scope (epic, station, story, task), its status and its data: the
   commit, the check results, the gate, the reason.
   1.3. Hooks on the agents add one `tool.used` event for every command and every file edit.
   1.4. Writing an event never stops a step. A malformed line is set aside and counted, never fatal.
2. **The factory monitor** (§15) follows the run live from this log and from the agents' token counts, and
   writes nothing.
3. **Reconcile.** After each release and at the end of the run, a report compares what the steps claimed with
   git (commits, tags) and Jira (statuses, Fix Versions, gates). It is a report, never a gate. A disagreement
   that points to a defect becomes a finding of the next review.
4. **The decision tracker** (§14). Every gate passed and every answer a person gives is a record with its
   reason. The decisions document is generated from the log and never edited by hand.
5. **The documents.** The per-epic documents of §11 are the readable account of what each step did.

## 14. The decision tracker

The decision tracker is a document of its own: `decisions.jsonl`, an append-only log in git, and
`DECISIONS.md`, generated from it. It is the one place where people steer the process. Every user, in each of
the four roles, passes gates, answers the agents' questions, triages change requests, waives checks and
starts or resumes runs there. The factory does not go past a gate or a question without a record in the
tracker, and the agents read the answers from it.

Who steers what:

| # | Role | What they decide in the tracker | What the factory does next |
|---|---|---|---|
| 1 | Product Owner | G1 Scope; G3 Story map, with the SA; G7 Accepted, with the QE; G8 Release, with the ENG; the run's plan; questions of scope and priority; a waiver; the triage of a change request, with the SA | Plans the epic, builds it, releases it; or sends the work back to its step |
| 2 | Solution Architect | G2 Design; G3, with the PO; G6 Epic, the code against the design; questions of design and contracts; a held review finding; the triage, with the PO | Splits the stories; answers a blocked story; passes or holds the epic's review |
| 3 | Engineer | G5 on each story's pull request; G8, the release commit; G9, the deployment; questions of code and tooling; a story that used up its tries; a rollback | Merges the story or reworks it; tags the release; keeps or rolls back the deployment |
| 4 | Quality Engineer | G4 Test plan; G6, the tests and the audit; G7, with the PO; G9, the tests in the environment; whether a check can be automated | Builds to the test plan; fixes a failed check; verifies the release |

The kinds of record:

| # | Kind | Opened by | Answered by | The run while it is open | Example |
|---|---|---|---|---|---|
| 1 | Gate | The station's agent, when its document is ready | The gate's role or roles | Waits at the gate | G2 of PAY-120 approved: the refunds service owns the ledger writes |
| 2 | Question | A blocked story's agent | The ENG, or the SA or the PO when it is theirs | The story is Blocked; the other stories go on | PAY-123: a partial refund converts at the capture's rate |
| 3 | Triage | The Impact agent, with its analysis | The PO and the SA | The request waits; the epic goes on | PAY-130 takes route 3: a story inside the current epic |
| 4 | Waiver | The Acceptance or the Release agent | The PO; the QE for a test | The release waits | Acceptance check 4 waived: no test account in that currency yet |
| 5 | Held finding | The Epic reviewer | The SA | G6 waits | The ledger's locking moves to the next epic, with its reason |
| 6 | Run plan | The Orchestrator, at the run's start | The PO | The run waits | Run v2.4–v2.5 with the standard preset; resume the stopped run |
| 7 | Factory change (L6) | Anyone, from the monitor's figures | The SA and the ENG | — | Four stories at once instead of three |

Each record carries an id (`D-###`), the question, the options, the answer, the reason, who answered and when,
the links (epic, story, gate, commit, Jira key), its status (open, answered or superseded) and the epic it is
due at.

The rules:

1. Only the tracker's command writes the log. An agent opens a decision; a person answers it; an agent never
   answers for a person.
2. The log is append-only. A changed decision is a new record that supersedes the old one, which stays.
3. `DECISIONS.md` is generated from the log and never edited by hand.
4. A gate counts as passed only through its record. Station 1 does not start while a decision due at the epic
   is open.
5. The monitor shows each open decision, who it waits for and for how long (§15).
6. A user answers from the command line, from the chat with the factory, or from a page that lists the open
   decisions. All three write through the same command.

## 15. The factory monitor

The factory monitor is a local page that follows the active run live and opens any earlier run from its
history. It reads the run's event log and the agents' token counts, and writes nothing: the run never waits
for it and never depends on it.

The screenshots are of this repository's run monitor (`tracking/dashboard/`), filled with an example run.
The example is milestone v2 of a payments service:

1. the epic PAY-120 Refunds (phase v2.4), built in three waves, reviewed, accepted and released as 2.4.0;
2. the epic PAY-140 Invoices (phase v2.5), in its second wave;
3. an earlier run of the epic v2.3 in History, for the comparison.

In the monitor an epic is a phase, a story is an issue, and a station is a step: `generate-issues` and
`upload-issues` are station 3, `test-plan` is station 4, `execute-issues` is station 5, `test-audit` and
`review-and-fix-issues` are station 6, `owner-trial` is station 7 (acceptance) and `release-version` is
station 8.
[monitor_example.py](monitor_example.py) writes the example and takes the screenshots again:
`uv run python docs/ai-sdlc/monitor_example.py`.

![The factory monitor on the example run: the elapsed working time with the time waiting for people apart, the node running now, the estimate to finish, the key figures, the run tree and the burn-down](monitor-example-run.png)

![The monitor's other charts on the example run: velocity, where the time went, failure surface, tests by phase, review findings, where the tokens went, the token calculator and the history of runs](monitor-example-charts.png)

### 15.1 What it collects

| # | Source | What is recorded | Written by |
|---|---|---|---|
| 1 | The run | Its start with the command, the plan of epics, the tests before it and the git branch; the estimate; a resume; an abort; its end | The Orchestrator |
| 2 | Epics and stations | An epic's start, its stories once split, its end with the release tag; each station's start and end; a station held for people, with the reason; a skipped station, with the reason | The Orchestrator and each station's agent |
| 3 | Waves and stories | A wave's start and end with the stories merged and sent back; a story's start (size, area, agent), its implementation (files changed), its checks (tests passed and failed, suite time, lint errors, attempt), its commit, merge, a send-back (conflict or red check), a failure, a block, a question, its end (attempts) | The factory's agents |
| 4 | Reviews | Each finding raised (severity, title), classified (fix now or defer), fixed (commit) or deferred (where to); each fix's checks, red and green | The Epic reviewer, the Test auditor |
| 5 | Gates and decisions | A gate passed or blocked; a decision opened and answered | The decision tracker |
| 6 | Releases and deploys | The tag, the push, the deployment and the tests in the environment | The Release and the Deploy agents |
| 7 | Tool calls | One event for each command and each file edit, with its session; a test command, red or green | Hooks on the agents |
| 8 | Tokens | Each agent message's model and tokens by kind: input, output, cache read, cache write | The agents' session transcripts, only read |
| 9 | Git and Jira | Commits and tags; statuses and Fix Versions | Read by reconcile, which compares them with the events |

### 15.2 What it shows, and what it gives in analysis

| # | View | What it shows | The question it answers | What the team does with it |
|---|---|---|---|---|
| 1 | Header | The working time, with the time waiting for people shown apart; the node running now; the estimate to finish; what waits for whom; lines of the log set aside | Where is the run, who does it wait for, and when will it end? | Answers the open decision; plans the release date |
| 2 | Key figures | Epics done of planned; stories done of known; stories sent back; tests passed; time per story; review findings open; tokens and their cost | Is the run healthy as a whole? | Looks into the figure that is off |
| 3 | Run tree | Each epic, station, wave and story with its status, time, size, area, agent, attempts and commit; a question or the reason under a held node; each review's findings with their fixes | What happened, node by node? | Finds the story that took the most tries and why |
| 4 | Burn-down | Stories left and done over time; a band for the range while an epic is not yet split | Does the work left shrink at the expected pace? | Moves scope in the roadmap, or the date |
| 5 | Velocity | The time of each story done, in the order it finished; the mean; the stories that needed more than one attempt | Which stories are hard, and is the split right? | Splits stories smaller at station 3 |
| 6 | Where the time went | Each station's working time and its time waiting for people; each review split into reviewing, each fix and the rest | Does the time go to the agents or to waiting for people? | Shortens the waits at the gates; tunes the presets |
| 7 | Failure surface | Stories sent back, red checks, failures, blocks and questions, each with where, when and why | What does not pass the first time, and why? | Fixes the factory's rules, or the specification that raised the questions (L6) |
| 8 | Tests by epic | Each epic's green and red check runs, and the test commands the agents ran | Does the quality hold, and does a fix go red before it goes green? | Adds tests where fixes go red |
| 9 | Review findings | Findings by severity: fixed now, fixed later, deferred, held, still open | What do the reviews find, and what is left? | Decides the release; plans the deferred findings |
| 10 | Where the tokens went, and the calculator | Tokens and their cost at the API's list price by station, by review fix and by story; each model's tokens of each kind | What does each station and each story cost? | Chooses the model for each agent; trims the context it is given |
| 11 | History | Every run: status, start, working time, stories done, first-pass rate, sent back, tests, findings open | Does the factory get better from run to run? | Changes the rules, prompts and presets (L6), and checks the change in the next run |

### 15.3 The figures for the factory's own improvement (L6)

| # | Figure | How it is computed | In the example | What a poor value points to |
|---|---|---|---|---|
| 1 | First-pass rate | Stories merged at their first attempt, of the stories done | 75% in the current run; 40% in the earlier one | Stories too big, a specification with gaps, or flaky checks |
| 2 | Time per story | The mean working time of a story done | 31 min | Stories too big for one agent team |
| 3 | Sent back | Stories run again after a conflict or a red check | 2 | Waves with stories that touch the same files |
| 4 | Questions | Stories blocked by a question to a person | 1 | The epic or the design left a decision open |
| 5 | Waiting for people | The time the run was held at a gate or a question | 48 min, at acceptance (G7) | The people are the slowest station: earlier notice, or more people at that gate |
| 6 | Findings by severity | The epic review's findings, and what became of them | 1 HIGH, 2 MEDIUM fixed; 1 LOW deferred | The story reviews let defects through; the review checklist needs a rule |
| 7 | Red fix runs | Fixes whose checks went red before green | 1 of 3 fixes: the HIGH finding's | Fixes made without the failing test first |
| 8 | Cost per story | The tokens of a story's agents at the API's list price | $1.33–$2.03 for a story done at its first attempt; $3.43 and $3.72 for the two run twice | Too much context given to an agent, or a larger model than the task needs |
| 9 | Estimate against actual | The estimate at the run's start against the working time | Shown in the header as the time to finish | The roadmap's sizes are off |

## 16. Versions, releases and the changelog

1. **An epic is a minor version.** When released, it becomes `X.Y.0`, and its stories carry that Fix Version.
2. **A fix after a release is a patch** of the latest release: `X.Y.Z`, through change-request route 2.
3. **A new major version** (when a milestone ends, or for a breaking change) is the Product Owner's decision,
   and that decision is a record.
4. **Never downgrade.** Versions go up in roadmap order. A release needs:
   4.1. every story Done;
   4.2. G6 and G7 passed;
   4.3. every check green on the release commit;
   4.4. G8, passed by the Product Owner and the Engineer.
5. **The release commit** updates `VERSION`, the build manifest and its lock, `CHANGELOG.md` and the
   roadmap's status. The factory tags it `vX.Y.0` and pushes. In Jira the Fix Version is released, with the
   changelog entry as its release notes.
6. **Deploy & Test** is station 9. The Deploy agent deploys the tag to the target environment and runs the
   smoke, end-to-end and regression tests there. The Engineer and the Quality Engineer pass G9. A red test
   rolls back to the previous version, and its fix ships as a patch. `deploy-report.md` names the version,
   its format changes, the tests run and the way back.

A changelog entry, written by the release from the commits and the Jira stories, bugs and change requests:

```markdown
## 2.4.0 — 2026-12-10

Epic PAY-120 — Refunds

### Added
- PAY-121 Refund API for card payments
- PAY-122 Refunds table and its migration
- PAY-123 Partial refunds across currencies
- PAY-124 Refund status in the order history
- PAY-125 Refund e-mail to the customer
- PAY-126 Refund webhooks for the merchant
- PAY-131 Partial refund limits (change request PAY-130)

### Fixed
- PAY-118 Double refund on retry (reported in 2.3.1)

### Format changes
- `refunds.json` gains the field `reason`; 2.3.x does not read it

### Waived checks
- Acceptance check 4 (a refund in a foreign currency): no test account yet; decision D-031
```

## 17. How thorough a run is

A preset sets the automated checks a run makes. Every preset keeps every quality gate G1–G9: a preset changes
how much the AI checks before a person looks, never whether a person looks.

| # | Check | Fastest | Standard | Full |
|---|---|---|---|---|
| 1 | Tests each task agent runs before integration | its own files' tests | the whole suite | the whole suite |
| 2 | Checks on the merged result | once per wave | after each story | after each story |
| 3 | Review 1, by AI, of each story | correctness only | the full review checklist | the full checklist and a security scan |
| 4 | The epic review, by AI | the diff and the checks only | yes; high and medium fixed | yes; every check after each fix |
| 5 | Test audit | no | no | yes, the suite twice in parallel |
| 6 | The milestone review | no | no | yes, in the last epic of a milestone |
| 7 | Every check on the release commit | yes | yes | yes |
| 8 | Tests in the environment after the deploy | smoke | smoke and end-to-end | smoke, end-to-end and regression |

A lighter run is shorter, and it lets more defects reach the Engineer's review, the acceptance and the
release. The full run also reviews again every epic of the milestone that lighter runs released.

## 18. Where it comes from

The approach generalizes the delivery pipeline of this repository, described in
[SHIP-PHASE-PROCESS.md](../SHIP-PHASE-PROCESS.md):

| # | In this repository | In the AI SDLC |
|---|---|---|
| 1 | Version `vA` | Milestone |
| 2 | Phase `vA.B`, released as `A.B.0` | Epic, released as `X.Y.0` |
| 3 | Issue `PRAX-###` on GitHub, one commit | Story in Jira, one commit |
| 4 | The owner, in every role | Product Owner, Solution Architect, Engineer, Quality Engineer |
| 5 | The owner's trial | Acceptance by the PO and the QE (G7) |
| 6 | The bug log `vA.B-bugs.md`; a missing function as an open decision | Change requests: a bug or a new story, routed |
| 7 | `/ship-phase`, `/ship-phase-full-check`, `/ship-phase-fastest` | The presets standard, full and fastest |
| 8 | `specification/ROADMAP.md`: the versions and their phases in order | `ROADMAP.md`: the epics and their stories in order |
| 9 | `specification/ARCHITECTURE.md` and `CONTRACTS.md`; the guide of the delivery skills | `ARCHITECTURE.md` and the contracts; `factory-rules.md` |
| 10 | `/decision` and the decision log `.praxora/decisions.jsonl` | The decision tracker |
| 11 | The run monitor, `tracking/dashboard/` | The factory monitor |

What the AI SDLC adds to this repository's pipeline:

1. Gates G1 (Scope), G2 (Design) and G3 (Story map) are separate approvals here. In this repository one owner
   approves the plan and answers the decisions.
2. Each issue here is one forked agent, and its work is not split into tasks run at the same time.
3. Each issue here is checked by the gates, but it has no AI review or human review of its own. The review
   covers the whole phase.
4. The phase review here comes after the owner's trial. In the AI SDLC the epic review (G6) comes before
   acceptance, so the people try the reviewed code.
5. This repository keeps work items on GitHub and in its own files, not in Jira, and has no triage of change
   requests.
6. Station 9, Deploy & Test, with its gate G9. In this repository the owner installs a release when they
   choose, and there is no test of it in an environment.

The diagrams are drawn by [ai_sdlc_factory_svg.py](ai_sdlc_factory_svg.py) from the lists in it. Change them
together with this document and draw again: `uv run python docs/ai-sdlc/ai_sdlc_factory_svg.py`. The
interactive version in `html/` is built from this document, the diagrams and the screenshots by
[ai_sdlc_html.py](ai_sdlc_html.py): `uv run python docs/ai-sdlc/ai_sdlc_html.py`. Build it again after each
change of the document or of the diagrams.
