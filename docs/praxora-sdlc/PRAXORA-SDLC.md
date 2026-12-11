# Praxora's SDLC: four levels, ten stations, and where Praxora stands

*An interactive version of this document, to open in a browser: [html/index.html](html/index.html); the same
in six slides: [html/presentation.html](html/presentation.html).*

## Summary

[AI-SDLC-FACTORY.md](../ai-sdlc/AI-SDLC-FACTORY.md) describes the SDLC that Praxora is to run, so that other
products are built in it by one flow: **AI agents do the work at every step**, **four roles approve it at its
quality gates**, and a product is built epic by epic in the order of its roadmap.
[SHIP-PHASE-PROCESS.md](../SHIP-PHASE-PROCESS.md) describes the process that runs today: `/ship-phase` and the
delivery skills of `.claude/skills/`, started in Claude Code, building Praxora itself story by story. This
document draws Praxora's SDLC in **four levels** and **ten stations**, from a product's concept to a story in
production, and marks where Praxora stands on each part:

| # | Mark | Status | What it means |
|---|---|---|---|
| 1 | ✅ | Built | Works today, in the delivery pipeline of this repository or in Praxora |
| 2 | 🟡 | Partly | Works in a narrower form; the row names what is missing |
| 3 | ⏳ | Planned | A phase of `specification/ROADMAP.md` names it; the phase is given |
| 4 | ❌ | Not planned | No phase of the roadmap covers it; the reason, or the decision that excludes it, is given |

![Praxora's SDLC at a glance: the four levels, SPECIFICATION DESIGN, PLANNING, the AI SOFTWARE FACTORY and DEPLOY & TEST, with their ten stations, the gate G1–G10 of each, the roles that approve each level, the factory's six steps, the project artifacts and the backlog; the run monitor above; the loop L5 and the change requests going back to the backlog, and the decision log, below](praxora-sdlc-overview.svg)

Where Praxora stands, part by part:

| # | Part | Status | Where Praxora stands |
|---|---|---|---|
| 1 | SPECIFICATION DESIGN: 1 Vision, 2 Architecture, 3 Use cases & UI design | 🟡 Partly | The project artifacts are built: `VISION.md`, `ARCHITECTURE.md` with `CONTRACTS.md`, `ACCESS.md`, `DEPLOYMENT.md`, `TESTING.md` and `CLAUDE.md`, `UX.md` and the design handoff. They were written by hand with Claude; the skills that draft them come with `/design-options` (v0.19) and `/spec-from-concept` (v0.20). G1–G3 are commits with no record of their own until v4.4 |
| 2 | PLANNING: 4 Roadmap, 5 Test plan, the backlog | 🟡 Partly | `ROADMAP.md` holds the epics v0–v8 and their stories; each story is written in full, by hand, before its epic starts. `/test-plan` is built and runs first in every `/ship-phase`. The backlog has no one ordered list: bugs, features, open decisions and deferred findings in four places; GitHub holds only the tasks of the stories being built (D-003) |
| 3 | AI SOFTWARE FACTORY: 6, `/ship-phase vA.B` | 🟡 Partly | Four of its six steps are built: the tasks in waves, the code and autotest generation in a fork per task, the validation, autotests and fixes, and the story review & fixes. The automated review & fixes of each task comes in v5.3; the Manual Validation of each task runs today at station 8, for the whole story, and before each task's pick from v8.3; task agents inside a task come in v8.4 |
| 4 | DEPLOY & TEST: 7 Deploy & Test, 8 Acceptance, 9 Release, 10 Production deploy | 🟡 Partly | The acceptance (8) and the release (9) are built. Deploy & Test (7) and the production deploy (10) are done by hand: Dev runs from the working copy, and a person installs a release's tag as Stable; the deploy agent comes in v7.1 and v7.2, the tests in the environment and the deploy report in v8.6 |
| 5 | The four roles and the gates G1–G10 | 🟡 Partly | One person holds the four roles today: every user can do everything, for now (D-004). G8 and G9 are partly built as records; G1–G4 are commits until v4.4; G10 comes in v7.2; G5–G8 as records of their own come in v8.3, and several people in the four roles in v8.5 (D-088) |
| 6 | The skills | ✅ Built | Thirteen skills in `.claude/skills/` run stations 5–9 and the decision log (§7); `/design-options` (v0.19), `/spec-from-concept` (v0.20), the independent reviewer (v5.3), the deploy agent (v7) and the impact skill (v8.2) are planned |
| 7 | Change requests | 🟡 Partly | A failure in daily use is a bug in the bug log and becomes a task of the next story (D-025); a missing function is an open decision. The impact agent, the triage and the change request as a work item come in v8.2, a new task inside the story being built in v8.1 |
| 8 | The decision log | ✅ Built | `.praxora/decisions.jsonl` and the generated `DECISIONS.md`, written only by `/decision` (v0.3): 88 decisions so far. The Decisions tab of the window comes in v0.15, the gates as records in v4 |
| 9 | The run monitor | ✅ Built | The run monitor, `tracking/dashboard/` (v0.4), follows each `/ship-phase` run live from its event log; reconcile compares the events with git. In the window: the Run panel in v0.17, in full in v3.1 |
| 10 | Where the flow runs | ⏳ Planned | Today the pipeline runs in Claude Code, on this repository only. Praxora's window takes the work over in v0.7–v0.18; the pipeline becomes a plugin for any project in v1 |

A run of `/ship-phase` today takes some stations in another order than the flow draws them, by design:

1. **The test plan (5) is the run's first step**, once per story: `/generate-issues` gives each task its tests
   from the plan.
2. **Deploy & Test (7) and the acceptance (8) come before the story review & fixes (6)**: the build is tried as
   soon as its last wave is on main, and the review follows. v8.1 runs the review first.
3. **The Manual Validation of each task runs at station 8**, for the whole story at once, in `/owner-trial`.
   v8.3 runs it for each task before its pick.
4. **The review's fixes are commits on main**, each with its regression test, not fix tasks through the
   factory.

What the document holds:

| # | Section | What it covers |
|---|---|---|
| 1 | [The flow at a glance](#1-the-flow-at-a-glance) and [the four levels](#2-the-four-levels) | The flow from the concept to production, every station with its skills, documents, roles, gate and status |
| 2 | [The approach](#3-the-approach) | The target's principles, and which of them Praxora keeps |
| 3 | [The roles](#4-the-roles), [the stations](#5-the-stations) and [the quality gates](#6-the-quality-gates) | Who approves what, and where; the ten stations; what each gate is in Praxora |
| 4 | [The skills](#7-the-skills) | Each skill: its purpose, what it does, its station, what it writes, its status |
| 5 | [Inside the factory](#8-inside-the-factory) | The six steps; the agents; the parallel work; one task step by step; the story's review, on story v0.6 as it ran |
| 6 | [The project artifacts and the backlog](#9-the-project-artifacts-and-the-backlog), [feedback loops](#10-feedback-loops) and [change requests](#11-change-requests) | The documents of levels 1 and 2; what waits for a story; how a failure goes back to where it is fixed |
| 7 | [Work items on GitHub](#12-work-items-on-github) | Epics, stories and tasks, their statuses and the integration |
| 8 | [The process in detail](#13-the-process-in-detail) and [each step](#14-each-step-what-praxora-runs-and-which-role-acts) | Every step of a run: the skill, what it writes, the role that acts, the status |
| 9 | [The documents](#15-the-documents) | Each document of the target, and its file in Praxora |
| 10 | [UI design](#16-ui-design) and [git](#17-git) | How the page's look is made and kept; how one story moves through the repository |
| 11 | [Logging](#18-logging), [the decision log](#19-the-decision-log) and [the run monitor](#20-the-run-monitor) | How a run is recorded and checked; how the roles steer it; the real runs of v0.5, v0.6 and v0.7 |
| 12 | [Versions and releases](#21-versions-releases-and-releasetxt) and [how thorough a run is](#22-how-thorough-a-run-is) | The versions, `RELEASE.txt`, the three commands and their presets |
| 13 | [What remains to be done](#23-what-remains-to-be-done) | What the roadmap brings, version by version, v8's SDLC improvements among them, and what no version covers |
| 14 | [Sources](#24-sources-and-how-to-draw-again) | Where the facts come from, and how the diagrams are drawn again |

## 1. The flow at a glance

![Praxora's SDLC in four levels: SPECIFICATION DESIGN with the concept and stations 1–3; PLANNING with the backlog, 4 Roadmap and 5 Test plan; the AI SOFTWARE FACTORY, station 6, /ship-phase vA.B, beside the project artifacts; DEPLOY & TEST with 7 Deploy & Test, 8 Acceptance, 9 Release and 10 Production deploy, the last step; the change requests, the decision log, the run monitor, git, the release and the logging below](praxora-sdlc-flow.svg)

How to read it:

1. **The two rows at the top.**
   1.1. **Roles:** the Product Owner, the Solution Architect, the Engineer and the Quality Engineer, each in
   its colour. One person holds all four today (D-004). The skills and the forks do the AI's work at every
   station.
   1.2. **Work items:** an EPIC is a version, a STORY is a phase, a TASK is an issue on GitHub (§12).
2. **Four levels, from the top**, each a band named in capitals (§2). The flow runs down from one level to the
   next; inside a level it runs left to right, and in DEPLOY & TEST right to left, from the factory's exit
   to the production deploy.
3. **A station's card** gives, from the top:
   3.1. its status;
   3.2. the skills that run it: a dark chip for a built skill, a dashed chip with the version for a planned
   one;
   3.3. the documents it writes;
   3.4. the roles that approve it;
   3.5. its gate, with the gate's own status.
4. **SPECIFICATION DESIGN.** The concept card on the left leads to station 1. A backlog item that changes a
   project artifact goes back to the station that wrote it. An arrow from the level goes down to the
   roadmap: the roadmap is built on the project artifacts.
5. **PLANNING.** The backlog card on the left; the PO orders it into the next stories, in the roadmap (4).
   The roadmap gives a story written in full to the test plan (5), and the story, with its test plan, goes
   down to the factory.
6. **The AI SOFTWARE FACTORY**, station 6, the dark band. Six steps (§8.1): five for each task, in parallel,
   and one for the whole story. Under them: "blocked → a role answers" and the loops L1, L2 and L3; the
   WRITES row lists its documents. On its left, the Project artifacts card: `/ship-phase` reads them.
7. **DEPLOY & TEST.** The story's build, on main, comes down to 7 Deploy & Test, then 8 Acceptance, then
   9 Release, then 10 Production deploy, the last step. L4 goes from the acceptance back up to the factory.
   L5 goes from 7 and 8, along the left edge, up to the backlog. No arrow leaves station 10.
8. **Below the levels:**
   8.1. the change requests and their four routes (§11);
   8.2. the decision log, where the roles steer the process (§19);
   8.3. the run monitor, with story v0.6's real run (§20);
   8.4. the git card, which points to §17;
   8.5. the release card (§21);
   8.6. the logging card (§18).
9. **The key.** Each part carries a status tag: built, partly, planned with its phase, or not planned. A
   dashed outline marks a part that is not built yet. Nothing is faded or grey.

## 2. The four levels

| # | Level | Stations | What it does | How often it runs |
|---|---|---|---|---|
| 1 | SPECIFICATION DESIGN | 1 Vision, 2 Architecture, 3 Use cases & UI design | Writes the project artifacts from the concept | Once for a new product, and again when a backlog item changes one of its documents |
| 2 | PLANNING | 4 Roadmap, 5 Test plan, and the backlog | Orders the backlog into stories, writes each story in full, and plans its tests | The roadmap when the backlog changes and before each epic; the test plan once per story |
| 3 | AI SOFTWARE FACTORY | 6, `/ship-phase vA.B` | Builds one story: its tasks, in waves | Once per story |
| 4 | DEPLOY & TEST | 7 Deploy & Test, 8 Acceptance, 9 Release, 10 Production deploy | Deploys the story's build to a test environment and tests it, accepts it, releases it and deploys the release to production | Once per story |

`/ship-phase vA.B` runs stations 5, 6, 8 and 9 for one story; the deploy agent of v7 runs 7 (from v7.1) and
10 (from v7.2). Until then a person does both by hand: Dev from the working copy, Stable from the tag.

## 3. The approach

| # | Principle of the target | Status | In Praxora today |
|---|---|---|---|
| 1 | Specification first | ✅ Built | The specification in `specification/` is the contract: VISION, ARCHITECTURE, ROADMAP, CONTRACTS, ACCESS, DEPLOYMENT, UX, TESTING. `/generate-issues` grounds each task in the real code; a request that breaks a non-goal is a conversation, not a task |
| 2 | AI does the work, the roles pass the gates | 🟡 Partly | The skills do the work at stations 5–9 (§7). The roles confirm each run's plan, answer the decisions and the forks' questions, and answer each manual check. Most gates are commits or the records of the acceptance, not approvals of their own (§6) |
| 3 | Small stories, smaller tasks | 🟡 Partly | A story becomes a few tasks (3 to 6 in v0.5–v0.7), each one commit `PRAX-###: title` with its autotests. A task is not split further |
| 4 | Parallel at two levels, merged one at a time | 🟡 Partly | The tasks of a wave run at once, at most 3 forks, each in its own git worktree; they are picked onto main one at a time and lint and tests run again. There is no story branch; the second level, task agents inside a task, comes in v8.4 |
| 5 | Two reviews per task, one per story | 🟡 Partly | The story review & fixes is built, and with the full check the whole epic's review in its last story. The automated review & fixes of each task comes in v5.3; the Manual Validation of each task runs at station 8 today, for the whole story, and before each task's pick from v8.3 |
| 6 | Checks on every change | ✅ Built | `uv run ruff check .` and `uv run pytest`, the design checks among the tests, run in every fork, after every pick onto main, after the review's fixes and on the commit to be released (D-084). Types are not checked |
| 7 | Every story ships | 🟡 Partly | Every story is accepted and released as `A.B.0` before the next one starts; the plain `/ship-phase` also reviews it. The deploy to a test environment and to production come in v7 |
| 8 | One door for change | 🟡 Partly | Two doors: the bug log and the decision log (D-025). The impact analysis and the triage come in v8.2 |
| 9 | Everything leaves a trace | ✅ Built | A document per step, a decision record per answer, an event per step and per tool call, and `reconcile.md`, which compares the events with git |
| 10 | Thoroughness is a setting | ✅ Built | Three commands and five presets in `.claude/pipeline/config.yaml` (D-073, D-078, D-082). Every preset keeps the acceptance and the gates before the release |
| 11 | Feedback closes the loop | 🟡 Partly | Each failure is fixed with a regression test; what 7 and 8 find goes to the backlog (L5); the pipeline's rules change by the roles' decisions. From v8.7 the monitor's figures propose a change of the rules, as an open decision |

## 4. The roles

Four roles approve the work; the skills and the forks do the AI's work. One person holds all four roles today:
every user can do everything, for now (D-004). The roles are not a setting of Praxora. v8.5 brings several
people in the four roles: D-088, open and due at v8.5, reopens D-004 and asks whether each person holds
named roles, a record answered only by a holder of its role. The diagrams name the role that acts at each
place, in its colour.

| # | Role | What it approves | Where it acts | Status | In Praxora today |
|---|---|---|---|---|---|
| 1 | Product Owner (PO) | The vision, the use cases and the look, the roadmap and its order, the backlog's order, the release, the production deploy | Stations 1, 3, 4, 9 and 10; the backlog | 🟡 Partly | One person: writes the vision and the stories with Claude, orders the backlog, starts `/ship-phase` and confirms its plan, waives a check, chooses when Stable moves |
| 2 | Solution Architect (SA) | The architecture, the contracts, the access table, the design decisions | Station 2; a held finding of the story review; the triage of a change request | 🟡 Partly | One person: keeps the specification with Claude and answers the design decisions in the decision log |
| 3 | Engineer (ENG) | The code: a fork's question, a task that failed, each task's Manual Validation, the deploys, the release | The factory (6); stations 7, 9 and 10 | 🟡 Partly | One person: answers a fork's question, decides a failed task, runs each manual check in `/owner-trial`, starts Dev, installs Stable |
| 4 | Quality Engineer (QE) | The testing strategy, the roadmap's Tests lines, the test plan, the tests after the deploy, and the acceptance: the story's testing report, read against the testing strategy | Stations 2, 4, 5, 7 and 8 | 🟡 Partly | One person: reads the test plan and the testing report, which `/test-plan`, `/owner-trial` and `/test-audit` write |
| 5 | AI agents | All the drafting, building, checking and reviewing | Every station | ✅ Built | The session that runs `/ship-phase` and its skills (§7), and the forks of `/execute-issues` |

The skill `/owner-trial` keeps its name. Today it runs the story's manual checks at station 8; in this model
those checks are the Manual Validation of each task, by an engineer, and the acceptance is the QE's review of
the testing report (§5, note 3).

## 5. The stations

| # | Level | Station | Writes | Skills | Roles | Gate | Status |
|---|---|---|---|---|---|---|---|
| 1 | SPECIFICATION DESIGN | **1 Vision** | `VISION.md` | `/spec-from-concept`, step 1: ⏳ from v0.20 | PO | G1 · Vision: 🟡 partly, v4.4 | ✅ Documents built; the skill ⏳ v0.20 |
| 2 | SPECIFICATION DESIGN | **2 Architecture** | `ARCHITECTURE.md`, `CONTRACTS.md`, `ACCESS.md`, `DEPLOYMENT.md`, `TESTING.md`, `CLAUDE.md` | `/spec-from-concept`, step 2: ⏳ from v0.20; `/design-options`, one design question at a time: ⏳ from v0.19 | SA, QE | G2 · Architecture: 🟡 partly, v4.4 | ✅ Documents built; the skills ⏳ v0.19, v0.20 |
| 3 | SPECIFICATION DESIGN | **3 Use cases & UI design** | `UX.md`, `design/brief.md`, the design handoff | `/spec-from-concept`, steps 3 and 6: ⏳ from v0.20; Claude Design for the mocks: ✅ (§16) | PO | G3 · Use cases: 🟡 partly, v4.4 | ✅ Documents built; the skill ⏳ v0.20 |
| 4 | PLANNING | **4 Roadmap** | `ROADMAP.md` | `/design-options`, a story written in full from its outline: ⏳ from v0.19; `/spec-from-concept`, step 5: ⏳ from v0.20 | PO, QE | G4 · Roadmap: 🟡 partly, v4.4 | ✅ Documents built; the skills ⏳ v0.19, v0.20 |
| 5 | PLANNING | **5 Test plan** | `vA.B-testing.md` § Test plan | `/test-plan`, run by `/ship-phase vA.B` as its first step: ✅ | QE | G5 · Test plan: ⏳ v8.3 | ✅ Built, for each story |
| 6 | AI SOFTWARE FACTORY | **6 `/ship-phase vA.B`** | `vA.B-issues.md`, a commit `PRAX-###` per task, `vA.B-execution-report.md`, `vA.B-code-review.md` | `/generate-issues`, `/upload-issues`, `/execute-issues`, `/review-and-fix-issues`: ✅ | A role answers a blocked fork; an engineer validates each task | G6 · Validated: ⏳ v8.3 | ✅ Built; two of its steps not yet (§8.1) |
| 7 | DEPLOY & TEST | **7 Deploy & Test** | A deploy report | The deploy agent: ⏳ from v7.1; the tests and the deploy report: ⏳ v8.6 | ENG, QE | G7 · Verified: ⏳ v8.3 | 🟡 Partly: a person runs Dev from the working copy |
| 8 | DEPLOY & TEST | **8 Acceptance** | `vA.B-testing.md` § Owner trial and § Audit | `/owner-trial`, `/test-audit`: ✅ | QE | G8 · Accepted: 🟡 partly, v8.3 | ✅ Built |
| 9 | DEPLOY & TEST | **9 Release** | `RELEASE.txt`, the tag `vA.B.0` | `/release-version`: ✅ | PO, ENG | G9 · Release: 🟡 partly, v4.3 | ✅ Built |
| 10 | DEPLOY & TEST | **10 Production deploy** | A deploy report | The deploy agent: ⏳ from v7.2 | PO, ENG | G10 · Production: ⏳ v7.2 | 🟡 Partly: a person installs the tag as Stable; the last step |

1. **The gates G1–G4 today.** A role reads the document and commits it; the commit is the approval, with no
   record of its own. v4.4 brings "the specification flow's statuses: the authoring skills, approvals, the
   approval gate and change proposals".
2. **The order of a run today.** `/ship-phase vA.B` runs 5, then the first steps of 6 (tasks, code and
   autotests, validation and fixes), then 8 (`/owner-trial`, then `/test-audit`) on the build a person runs in
   Dev (7), then the story review of 6, then 9. The acceptance comes before the story review so that the build
   is tried as soon as its last wave is on main. v8.1 runs the story review before 7 and 8.
3. **The acceptance, by the QE.** The QE reads the story's testing report, `vA.B-testing.md`, against the
   testing strategy, `TESTING.md`: the test plan, the answers of the Manual Validation and the audit of the
   tests, and accepts the story or sends it back. Today the report is built: `/owner-trial` writes the
   answers of the manual checks into it, for the whole story at once, and `/test-audit` writes its audit.
   The QE's acceptance of the report is not a record of its own, so G8 is partly built; it becomes one in v8.3.
4. **Stations 7 and 10.** v7.1's deploy agent puts a green main into the dev environment (7); v7.2 adds
   production, with a person's confirmation and rollback (10). For Praxora itself the two are done by hand
   today: Dev runs from the working copy, and a person installs a release's tag as Stable.

[AI-SDLC-FACTORY.md](../ai-sdlc/AI-SDLC-FACTORY.md) numbers its stations differently:

| # | The target's station | In Praxora's flow |
|---|---|---|
| 1 | 1 Plan: an epic's scope | 4 Roadmap writes the story in full |
| 2 | 2 Design: a story's solution design | 2 Architecture, for the whole project; `/design-options` (v0.19) for one design question |
| 3 | 3 Stories | The factory's "Tasks and waves": a story's tasks |
| 4 | 4 Test plan | 5 Test plan |
| 5 | 5 Factory, with Review 1 and Review 2 | 6, with "Automated review & fixes" and "Manual Validation" by an engineer |
| 6 | 6 Epic review | The factory's "Story review & fixes"; the whole epic is reviewed again in its last story |
| 7 | 7 Acceptance | 8 Acceptance: the QE's review of the testing report |
| 8 | 8 Release | 9 Release |
| 9 | 9 Deploy & Test | 7 Deploy & Test, to a test environment before the acceptance, and 10 Production deploy, the last step |

## 6. The quality gates

A word means two things here. In Praxora's documents a **gate** is an automated check: `uv run ruff check .`
and `uv run pytest`, the acceptance gates of `CLAUDE.md`. In the flow a **quality gate** G1–G10 is a role's
approval, one per station, with a record. In this section "gate" means G1–G10; Praxora's checks are called
lint and tests.

| # | Gate | Station | Who approves | Status | In Praxora today | Planned in |
|---|---|---|---|---|---|---|
| G1 | Vision | 1 Vision | PO | 🟡 Partly | The PO reads `VISION.md` and commits it; the commit is the approval, with no record of its own | v4.4, the approvals of the specification |
| G2 | Architecture | 2 Architecture | SA and QE | 🟡 Partly | The SA commits the architecture, the contracts and the access table, the QE the testing strategy; a design decision is a record of the decision log. `/design-options` records the choice among options | v0.19, v4.4 |
| G3 | Use cases | 3 Use cases & UI design | PO | 🟡 Partly | The PO commits `UX.md` and approves the design handoff (§16); the commit is the approval | v4.4 |
| G4 | Roadmap | 4 Roadmap | PO and QE | 🟡 Partly | The PO commits the story in full; `/generate-issues vA.B` does not start while a decision due at the story is open; the run's plan is a decision record (D-085 for v0.7) | v4.4 |
| G5 | Test plan | 5 Test plan | QE | ⏳ Planned | The test plan is committed with no approval | v8.3, the gate records |
| G6 | Validated | 6 the factory: Manual Validation | ENG | ⏳ Planned | A task is picked onto main when lint and tests pass in its fork and on main; its manual checks are answered at station 8, for the whole story, in `/owner-trial` | v8.3, the Manual Validation of each task before its pick |
| G7 | Verified | 7 Deploy & Test | ENG and QE | ⏳ Planned | No test environment: Dev runs from the working copy, and the manual checks run there | v8.3, the gate records; the tests in the environment in v8.6 |
| G8 | Accepted | 8 Acceptance | QE | 🟡 Partly | `/owner-trial` records each check's answer, confirmed, failed or waived, in `vA.B-testing.md`; a waiver is also a decision record; the run waits for every answer. The QE's acceptance of the report is not a record of its own | v8.3, the acceptance as a record |
| G9 | Release | 9 Release | PO and ENG | 🟡 Partly | Every gate runs on the commit to be released (D-084); a check not confirmed needs a waiver, named in `RELEASE.txt`. The release itself is not approved | v4.3, the release gate and waivers |
| G10 | Production | 10 Production deploy | PO and ENG | ⏳ Planned | No deploy: a person installs a release as Stable when they choose | v7.2, production with a person's confirmation |

The target's gates, G1–G9 of AI-SDLC-FACTORY.md, in Praxora's flow:

| # | The target's gate | In Praxora's flow |
|---|---|---|
| 1 | G1 Scope, at 1 Plan | G4 Roadmap |
| 2 | G2 Design, at 2 Design | G2 Architecture; one design question at a time with `/design-options` (v0.19) |
| 3 | G3 Story map, at 3 Stories | None: the tasks are generated and uploaded with no approval; the run's plan covers them |
| 4 | G4 Test plan | G5 Test plan |
| 5 | G5 Story, at 5 Factory | G6 Validated, the Manual Validation of each task |
| 6 | G6 Epic, at 6 Epic review | None: the story review fixes every HIGH and MEDIUM finding; a role decides only a finding that cannot be fixed now |
| 7 | G7 Accepted | G8 Accepted |
| 8 | G8 Release | G9 Release |
| 9 | G9 Verified, at 9 Deploy & Test | G7 Verified, after the deploy to a test environment, and G10 Production |

## 7. The skills

The skills are the files of `.claude/skills/`, each a `SKILL.md` that Claude Code runs when a role types its
command. They are project-independent: each reads Praxora's values from `.claude/pipeline/config.yaml` and its
rules from `.claude/pipeline/guide.md`. `/ship-phase` runs the others in order; each can also run on its own.
v1 packages them as one plugin, so that other products are built with them.

| # | Skill | Purpose | What it does | Station | Writes | Status |
|---|---|---|---|---|---|---|
| 1 | `/ship-phase` | Delivers one or more stories, end to end | Takes a story, an epic or a range, adds the earlier stories not yet released and skips the released ones; records the run's plan once a role confirms it; then, for each story, runs the skills below in order, with the checks the preset turns on, and pauses only for a role; opens and closes the run's event log and runs reconcile after each release | 5–9, the run | The plan's decision record; `tracking/runs/{run-id}/` | ✅ Built |
| 2 | `/ship-phase-fastest` | The same delivery, the fastest way | Runs `/ship-phase` with the preset of `ship_phase_preset_commands`: no test plan, no check after the acceptance, each fork running only its own files' tests, the gates once per batch; the acceptance and the release still run | 5–9 | As `/ship-phase` | ✅ Built |
| 3 | `/ship-phase-full-check` | The same delivery, with every check | Runs `/ship-phase` with every check on: the test audit, the plugins' checks, the story review and the whole epic's review in its last story | 5–9 | As `/ship-phase` | ✅ Built |
| 4 | `/test-plan` | Plans a story's tests before its tasks | Maps every DoD item and every Tests line of the story to an automated test (its layer, file, name and fixtures) or to a numbered manual check, as `TESTING.md` defines | 5 | `vA.B-testing.md` § Test plan | ✅ Built |
| 5 | `/generate-issues` | Splits a story into tasks | Writes the story's tasks grounded in the real code, with a dependency table and waves, each with its tests from the test plan; each open bug of the bug log becomes a task; does not start while a decision due at the story is open | 6.1 | `vA.B-issues.md` | ✅ Built |
| 6 | `/upload-issues` | Puts the tasks on GitHub | Creates each task as a GitHub issue, one at a time, with the labels `vA.B::phase`, `vA.B::size` and `vA.B::area` and its dependency comments | 6.1 | The GitHub issues; `vA.B-github-report.md` | ✅ Built |
| 7 | `/execute-issues` | Builds the tasks | Runs the waves: a fork of the session for each task, in its own git worktree, writes the code and the autotests, runs ruff and pytest and fixes each failure, and makes one commit; then picks the commits onto main one at a time, runs the gates again, pushes, closes the issues and collects the manual checks | 6.2, 6.3 | One commit per task; `vA.B-execution-report.md` | ✅ Built |
| 8 | `/owner-trial` | Runs the story's manual checks | Hands a person the story's checklist, the "Manual (owner)" checks of its tasks, with the commit to try and how to start it; runs the guide's read-only checks around it; records each answer, confirmed, failed or waived, with a failure record for each failed check, which is fixed at once (L4) | 8, and 6.5 today | `vA.B-testing.md` § Owner trial; the fix commits | ✅ Built |
| 9 | `/test-audit` | Checks the tests against the strategy and the plan | Checks that every DoD item is covered, every planned test present and passing, every contract pinned, with no network and no skipped test; ranks its findings for the story review | 8 | `vA.B-testing.md` § Audit | ✅ Built |
| 10 | `/review-and-fix-issues` | Reviews a story, or a whole epic, and fixes what it finds | Ranks every finding by its severity; fixes each HIGH and MEDIUM finding with a regression test, one commit each; ranks a LOW finding and defers it to its story (D-068); records what was done in the same document | 6.6 | `vA.B-code-review.md`, `vA.B-version-code-review.md`; the fix commits | ✅ Built |
| 11 | `/release-version` | Releases a story | Bumps the version (story `vA.B` → `A.B.0`, a fix → `A.B.C`), updates `VERSION`, `pyproject.toml` and `uv.lock`, writes the `RELEASE.txt` entry, the status line of `CLAUDE.md` and the story's Status in `ROADMAP.md`; commits, tags and pushes | 9 | The release commit; the annotated tag `vA.B.0` | ✅ Built |
| 12 | `/decision` | Keeps the decision log | Opens, answers, records, supersedes and lists the decisions, only through `uv run python -m tracking.decisions`, which generates `DECISIONS.md` again; only the orchestrating session runs it, never a fork | 1–10 | `.praxora/decisions.jsonl`, `specification/DECISIONS.md` | ✅ Built |
| 13 | `/harden-findings` | Fixes the findings the reviews left open | Sweeps the review documents for HIGH and MEDIUM findings still open, fixes each with a regression test and updates the reports; ships a patch release when asked | After 9, on its own | The fix commits; a patch `A.B.C` | ✅ Built |
| 14 | The plugins' checks: `agent-sdk-verifier-py`, `claude-security` | Check the Agent SDK application and its security | Run before the story review with the full check; their findings go into the review | 6.6 | Their findings, in the review | ✅ Built |
| 15 | Claude Design | Makes the page's mocks | Draws the screens of the brief, in the dark and the light theme, and exports the handoff (§16); a tool a role uses, not a skill | 3 | The design handoff | ✅ Built |
| 16 | `/design-options` | Answers one design question with options | Two or three options, a comparison, a recommendation and the role's recorded choice; also a story written in full from its outline | 2, 4 | `*-design.md`; a decision record | ⏳ v0.19 |
| 17 | `/spec-from-concept` | Writes a new product's specification from its concept | Six steps, from a concept in any language: the vision, the architecture, the use cases, the check, the roadmap, the design brief | 1–4 | `VISION.md` … `ROADMAP.md`, `design/brief.md` | ⏳ v0.20 |
| 18 | The independent reviewer | Reviews each task before its pick | A fresh agent checks the task's acceptance criteria, design, security and tests; each finding is fixed in the task's fork (L2) | 6.4 | Its findings | ⏳ v5.3 |
| 19 | The deploy agent | Deploys a story's build | Puts a green main into the dev environment (v7.1); deploys a release to production with a person's confirmation, rolls back, and shows the Deploy panel (v7.2) | 7, 10 | The deploy | ⏳ v7.1, v7.2 |
| 20 | The impact skill | Analyses a change request | Reads a bug or a request against the code and the specification and proposes its route: a fix in the story being built, a task of the next story, a new story; the PO and the SA triage it as a decision record | Change requests | The story's changes file; a Triage record | ⏳ v8.2 |

## 8. Inside the factory

![Inside Praxora's factory: story v0.6 as it ran: what the factory takes in, the run of /ship-phase on a time line of working minutes with its steps, the tasks of the two waves and their picks onto main, one task in detail through the six steps with what each writes and its events, and the whole story: Dev by hand, the acceptance, the story review & fixes, the release and the production deploy](praxora-software-factory.svg)

The diagram draws story v0.6 (Chat: text only) as it ran on 2026-12-08, from its event log
`tracking/runs/run-20261208-174852/events.jsonl`: three tasks in two waves, the acceptance with its manual
checks, the test audit, the story review with its 18 findings and six fix commits, and the release of v0.6.0.
The time line counts working minutes: the clock stops while the run waits for a person.

### 8.1 The six steps

| # | Step | What happens | Skill | Status |
|---|---|---|---|---|
| 1 | Tasks and waves | The story's tasks, as GitHub issues, ordered in waves by their dependencies | `/generate-issues`, `/upload-issues` | ✅ Built |
| 2 | Code and autotest generation | A fork of the session for each task, in its own git worktree, writes the code and the autotests the test plan gives the task (its layer, file and name), as one commit `PRAX-###: title` | `/execute-issues` | ✅ Built |
| 3 | Validation, autotests, fixes | In the fork: ruff validates the code, pytest runs the autotests (the design checks among them), and each failure is fixed before the commit, within the fork's attempts (L1). Then each task's commit is picked onto main one at a time, the gates run again on the result, and main is pushed | `/execute-issues` | ✅ Built |
| 4 | Automated review & fixes | A fresh AI reviewer for each task checks its acceptance criteria, design, security and tests; each finding is fixed in the task's fork, and the validation and autotests run again (L2) | The independent reviewer | ⏳ v5.3 |
| 5 | Manual Validation | An engineer validates each task by its validation plan: the manual checks the test plan gives the task, which the task carries in its acceptance criteria as "Manual (owner)" lines. Today the checks run at station 8, in `/owner-trial`, for the whole story, and the task's commit says `Refs #N` until then | `/owner-trial`, at 8 | 🟡 Partly; before each task's pick, with its gate G6, ⏳ v8.3 |
| 6 | Story review & fixes | `/review-and-fix-issues vA.B` reviews the story's code and fixes each HIGH and MEDIUM finding with a regression test (L3). Today after the acceptance (8) | `/review-and-fix-issues` | ✅ Built |

### 8.2 The agents of every station

| # | Agent of the target | Station in Praxora's flow | Status | In Praxora today |
|---|---|---|---|---|
| 1 | Planning agent | 4 Roadmap | 🟡 Partly | No skill yet: the story is written in `ROADMAP.md` by hand with Claude (Goal, Tasks, DoD, Tests); `/decision due vA.B` lists the decisions due. `/design-options` (v0.19) and `/spec-from-concept` (v0.20) will draft it |
| 2 | Design agent | 2 Architecture | ⏳ v0.19 | `/design-options`: two or three options, a comparison, a recommendation and the role's recorded choice |
| 3 | Story agent | 6.1 Tasks and waves | ✅ Built | `/generate-issues` writes `vA.B-issues.md`; `/upload-issues` creates the GitHub issues and writes `vA.B-github-report.md` |
| 4 | Test-plan agent | 5 Test plan | ✅ Built | `/test-plan` writes `vA.B-testing.md` § Test plan |
| 5 | Orchestrator | 6, and the run | ✅ Built | `/ship-phase` runs the plan and the steps; `/execute-issues` runs the waves, picks the commits onto main, closes the issues and writes `vA.B-execution-report.md` |
| 6 | Story lead | 6.2, one per task | 🟡 Partly | One fork of the session per task, in its own worktree, writes the task's code, autotests and documents and makes its one commit |
| 7 | Task agents: code, tests, documents | 6.2 | ⏳ v8.4 | The fork does every part itself; in v8.4 it starts the Agent SDK's subagents for them |
| 8 | AI reviewer, Review 1 | 6.4 Automated review & fixes | ⏳ v5.3 | The independent reviewer of v5.3 |
| 9 | Epic reviewer | 6.6 Story review & fixes | ✅ Built | `/review-and-fix-issues vA.B`; `/review-and-fix-issues vA` for the whole epic |
| 10 | Test auditor | 8 Acceptance | ✅ Built | `/test-audit`, on in the full check |
| 11 | Acceptance agent | 8 Acceptance | ✅ Built | `/owner-trial` |
| 12 | Release agent | 9 Release | ✅ Built | `/release-version` |
| 13 | Deploy agent | 7 Deploy & Test, 10 Production deploy | ⏳ v7.1 | The deploy agent and the environments of v7; production in v7.2 |
| 14 | Impact agent | Change requests | ⏳ v8.2 | The impact skill of v8.2 |

### 8.3 Parallel work

1. **Tasks ✅.** A wave is the set of tasks with no open dependency, from the dependency table of the issues
   file. At most 3 forks run at once (`max_parallel_forks`), each in its own git worktree.
2. **Inside a task ⏳ v8.4.** One fork works alone; v8.4 gives it task agents for the code, the autotests and
   the documents.
3. **Picks ✅.** The forks' commits are picked onto main one at a time, and lint and tests run on the result
   after each task (`gates_on_merged_result: after_each_issue`; once per batch in the fastest preset).
4. **Waves ✅.** A wave starts when the wave before it is on main. In v0.6, wave 1 (PRAX-021, PRAX-022) was on
   main at minute 53 of working time and wave 2 (PRAX-023) at minute 97.
5. **Limits ✅.** The forks at once and the attempts per task (2) are settings of `execute_issues` in
   `config.yaml`. A failed task holds the run until the ENG chooses to go on with the tasks that do not depend
   on it, or to stop.

### 8.4 One task, step by step

The diagram shows PRAX-022 of v0.6 (Markdown and highlighted code), with what each step writes and its events.

1. **The fork starts ✅** in its own worktree from main as picked so far (`issue.start`).
2. **Code and autotest generation ✅.** The fork writes the code, the autotests the test plan gives the task
   and the documents itself (`issue.implement.end`). The target's task agents, at the same time, come in
   v8.4 ⏳.
3. **Validation, autotests, fixes ✅.** Ruff and pytest run in the fork (`issue.validate.end`); a red run goes
   back to the fork, at most two attempts (L1). PRAX-022 was picked at its second attempt.
4. **Automated review & fixes ⏳ v5.3** is not there yet: the task goes on to its pick.
5. **Manual Validation 🟡.** A task with manual checks keeps its issue open (`Refs #N`) until the ENG answers
   them at station 8; PRAX-022 had none. From v8.3 the ENG validates each task before its pick ⏳.
6. **The pick onto main ✅.** The commit `PRAX-022: …` is cherry-picked onto main and lint and tests run again
   (`issue.commit`, `issue.merged`). The GitHub issue is closed with a comment (`issue.closed`).

A fork with a question stops and asks (`issue.question`); only that task and those that depend on it wait,
the ENG answers, and the answer is a decision record.

### 8.5 The story's review

1. **Deploy & Test and the acceptance come first ✅** (§5, note 2): as soon as the last wave is on main, a
   person runs the build in Dev and `/owner-trial` runs the manual checks (§6, G8).
2. **The test audit ✅** and **the plugins' checks ✅** (`agent-sdk-verifier-py`, `claude-security`) run with
   the full check.
3. **The story review & fixes ✅**, `/review-and-fix-issues vA.B`, ranks every finding. Each HIGH and MEDIUM
   finding is fixed with a regression test, as a commit on main `fix(<area>): … (code review #N)`. A LOW
   finding is ranked and deferred to its home story, never fixed (D-068). A finding that cannot be fixed now
   is held as an open decision, for the SA.
4. **The whole epic's review ✅**, `/review-and-fix-issues vA`, runs with the full check in the epic's last
   story in the plan, over every story of the epic built so far.
5. **In v0.6** the review raised 18 findings in 1h 18m of working time: 2 HIGH and 7 MEDIUM fixed, 9 LOW of
   which 8 are deferred and still open; the epic's review was skipped at this story by a decision (D-069).

What differs from the target: the review comes after the acceptance, so the manual checks run on code not yet
reviewed (v8.1 runs the review first ⏳); the fixes are commits on main, not fix tasks through the factory; and
no role approves the review.

## 9. The project artifacts and the backlog

### 9.1 The project artifacts

| # | Artifact | Path | Station | What it holds |
|---|---|---|---|---|
| 1 | VISION.md | `specification/VISION.md` | 1 | What Praxora is, for whom, the principles, the non-goals, the open questions and the glossary |
| 2 | ARCHITECTURE.md | `specification/ARCHITECTURE.md` | 2 | The server and its page, the chat, files, commits and terminal, the server API, the contracts' list, security, the acceptance gates |
| 3 | CONTRACTS.md | `specification/CONTRACTS.md` | 2 | Every route's request and response, every socket message, every file format |
| 4 | ACCESS.md | `specification/ACCESS.md` | 2 | What each route and socket may write, and which git operations it may run |
| 5 | DEPLOYMENT.md | `specification/DEPLOYMENT.md` | 2 | How Praxora runs: the Stable and Dev copies, the Linux box of v6.1, the projects' deployment of v7 |
| 6 | TESTING.md | `specification/TESTING.md` | 2 | The testing strategy and the format of each story's testing document |
| 7 | CLAUDE.md | `CLAUDE.md`, at the repository's root | 2 | The rules and the commands every Claude session reads |
| 8 | UX.md | `specification/UX.md` | 3 | Every screen, what a person can do on it, and its states |
| 9 | design/ HANDOFF | `specification/design/design_handoff_*/`, with `brief.md` | 3 | The approved look of the page (§16) |
| 10 | ROADMAP.md | `specification/ROADMAP.md` | 4 | The epics and their stories, in order |
| 11 | DECISIONS.md | `specification/DECISIONS.md`, generated from `.praxora/decisions.jsonl` | 1–10 | Every decision of the project; only `/decision` writes it |

A proposed feature waits in `specification/features/` until a phase of `ROADMAP.md` names it; it is not a
project artifact until then. The test plan is a document of one story, not a project artifact.

### 9.2 The backlog

The backlog is part of PLANNING. There is no one ordered list today (🟡 partly): the work waiting is kept in
four places, and GitHub holds only the tasks of the stories being built (D-003). The PO orders the backlog
into the next stories by writing or changing a phase of `ROADMAP.md`, at station 4.

| # | In the backlog | Where it is kept | How it leaves the backlog | Status |
|---|---|---|---|---|
| 1 | Bugs | `vA.B-bugs.md` of the release in use | A task of the next story (D-025), or a patch release `A.B.C` (D-050) | 🟡 Partly |
| 2 | New features | `specification/features/`, with a decision | A phase of `ROADMAP.md` names it | 🟡 Partly |
| 3 | New stories | An open decision of the decision log | `ROADMAP.md` gets a phase for it | 🟡 Partly |
| 4 | Deferred findings | The reviews' LOW findings, ranked in each review | Deferred to the story they belong to | 🟡 Partly |

## 10. Feedback loops

Each loop takes a failure back to the place where it is fixed. Station 10, the last step, sends none: a bug
found later, in daily use of a release, enters through the change requests, as a bug of the bug log (D-025).

| # | Loop | From → to | Status | In Praxora today |
|---|---|---|---|---|
| L1 | Red check → fix | Validation, autotests, fixes (6.3) → the same fork | ✅ Built | Lint or an autotest fails; the fork fixes it before its commit, at most two attempts; then the task fails and the ENG chooses to go on or to stop. PRAX-022 of v0.6 was picked at its second attempt |
| L2 | Findings → rework | Automated review & fixes (6.4) and Manual Validation (6.5) → the task's fork | ⏳ v5.3 | A reviewer's finding is fixed in the fork; a failed manual check sends the task back. Today a failed manual check is fixed at 8 (L4) |
| L3 | Finding → fix | Story review & fixes (6.6) → main | ✅ Built | Each HIGH and MEDIUM finding is fixed with a regression test, one commit each; a LOW finding is deferred (D-068); a finding that cannot be fixed now is held as an open decision |
| L4 | Failed check → fix at once | 8 Acceptance → the factory | ✅ Built | A failed check of the acceptance is a failure record `F{n}`, fixed at once inside the story with its test; the check is tried again. Nothing is released until every check is confirmed or waived |
| L5 | Bugs, new features, new stories → the backlog | 7 Deploy & Test and 8 Acceptance → the backlog | 🟡 Partly | What the deploy or the acceptance finds that is not fixed in the story: a bug goes to the bug log, a missing function to an open decision or a feature file. The places exist, but a role files each item by hand; `/owner-trial` fixes a failed check (L4) or records a waiver and files nothing in the backlog; the deploy agent comes in v7 |
| L6 | The rules change by the roles' decisions | The run monitor and the reviews → the pipeline's rules | 🟡 Partly | A role reads the monitor and changes `.claude/pipeline/config.yaml` or the guide by a decision: D-073 (which checks a story runs), D-082 (the plain `/ship-phase`), D-084 (the tests before a release). The figures do not lead to a change by themselves; from v8.7 a report of the figures across runs proposes one, as an open decision |

## 11. Change requests

In the target a change request is a Jira issue: the impact agent analyses it, the PO and the SA triage it, and
it takes one of four routes. Praxora has two doors and no triage (D-025): a failure met in daily use of a
release is a bug in `vA.B-bugs.md` of the release in use, with its steps; a missing function is an open
record of the decision log.

| # | Change request | Route | Status | In Praxora today |
|---|---|---|---|---|
| 1 | A bug in the story being built | Fixed at once, inside the story (L4) | 🟡 Partly | A failed check of the acceptance is fixed at once by Claude: a failure record `F{n}`, its fix commit `fix(<area>): … (owner trial, PRAX-###)` and its test; the check is tried again |
| 2 | A bug in a released version | A task of the next story, or a patch `A.B.C` | 🟡 Partly | The bug goes to `vA.B-bugs.md`; the next story's `/generate-issues` makes it a task, unless the PO carries it to a named story. A fix reaches Stable only between stories, as the next release or a patch right after it (D-050) |
| 3 | A new task inside the story being built | A scope change, then the next wave | ⏳ v8.1 | A story is fixed once its tasks are generated; a new need goes to a later story. v8.1 adds `/generate-issues --append`, its tasks joining the next wave |
| 4 | A new story or feature | The backlog, then the roadmap (4) | 🟡 Partly | An open decision record with the story it is due at, or a feature in `specification/features/`; the PO places it in the roadmap |

The impact agent and the triage by the PO and the SA come in v8.2 ⏳: the impact skill proposes the route, the
triage is a decision record, and the change request is a work item with its statuses (§12).

## 12. Work items on GitHub

The target keeps its work items in Jira. Praxora keeps them in its own files and on GitHub: GitHub only, with
no offline flow (D-003). Jira is not planned.

| # | Item | In Praxora | Status | Where it is kept | In git | The target's item |
|---|---|---|---|---|---|---|
| 1 | EPIC | A version: v0 Prototype … v8 SDLC improvements | ✅ Built | `ROADMAP.md`, one section per version, with its stories outlined | Its stories release as `A.B.0` | A milestone, with its epics |
| 2 | STORY | A phase `vA.B`, with its Goal, Tasks, DoD and Tests | ✅ Built | `ROADMAP.md`, written in full before its epic starts; the label `vA.B::phase` on GitHub | Released as `A.B.0`, tag `vA.B.0` | An epic: one deliverable slice |
| 3 | TASK | A GitHub issue `PRAX-###`, built as one commit | ✅ Built | `vA.B-issues.md`, then GitHub, with the labels `vA.B::phase`, `vA.B::size` and `vA.B::area` and its dependency comments | One commit `PRAX-###: title` | A story: one verifiable change |
| 4 | Sub-task | One task agent's work inside a task, from v8.4 | ⏳ v8.4 | — | Inside the task's one commit | A sub-task: one agent's work inside a story |
| 5 | Backlog | Bugs, new features, new stories, deferred findings (§9.2) | 🟡 Partly | Four places; no one ordered list | — | The backlog, in the PO's order |
| 6 | Bug | A failure record `F{n}` of the acceptance; a bug in `vA.B-bugs.md` of the release in use | 🟡 Partly | `vA.B-testing.md`; `vA.B-bugs.md` | A fix commit with its regression test | A bug |
| 7 | Change request | The bug log and the decision log today (§11); a work item of its own from v8.2 | ⏳ v8.2 | The story's changes file, from v8.2 | — | A change request |
| 8 | Review finding | A ranked row of `vA.B-code-review.md`; a deferred one names its home story | ✅ Built | `vA.B-code-review.md` | A fix commit `fix(<area>): … (code review #N)` | A review finding |

For example, the epic v0 (Prototype) holds the story v0.6 (Chat: text only), which was built as the three
tasks PRAX-021, PRAX-022 and PRAX-023 (§17).

The statuses:

| # | Item | Statuses in the target | Status | In Praxora |
|---|---|---|---|---|
| 1 | TASK | To Do → In Progress → AI review → Code review → Done; Blocked | 🟡 Partly | On GitHub, Open → Closed, with the comment of `/execute-issues`; open until the acceptance when it has manual checks. The steps between are events of the run: `issue.start`, `issue.implement.end`, `issue.validate.end`, `issue.commit`, `issue.merged`, `issue.end`, `issue.question`, `issue.blocked` |
| 2 | Sub-task | To Do → In Progress → Done | ⏳ v8.4 | — |
| 3 | STORY | Planned → Ready → In build → In review → Accepted → Released → Verified | 🟡 Partly | The story's Status in `ROADMAP.md`, set by `/release-version`; in the run, `phase.start`, `phase.decomposed`, `step.*` and `phase.end` |
| 4 | Change request | New → Analysed → Triaged → Routed | ⏳ v8.2 | — |
| 5 | Bug | Open → In Progress → Done | 🟡 Partly | In `vA.B-bugs.md`: open, then marked with its task, then fixed by `/release-version` |

How the integration works:

1. ✅ The pipeline talks to GitHub through `gh`, logged in as the repository's user. No token is written to a
   log, a document or a commit.
2. ✅ `/upload-issues` creates the labels, the issues and their dependency comments; `/execute-issues` comments
   on the issues and closes them.
3. ✅ `/generate-issues` reads the GitHub issue titles for the next `PRAX-###`; the ids are global and never
   reset.
4. ✅ Every commit of a task starts with its id (`PRAX-022: Markdown and highlighted code`).
5. 🟡 Reconcile compares the run's events with git, not with the GitHub issues.

## 13. The process in detail

![Praxora's SDLC: the process in detail, in five lanes: the roles, the run, the documents and git, GitHub, and the event log; one story of /ship-phase in a frame that repeats, each step with its station, level, status, the role that acts and its gate; the steps not built yet dashed where they belong; the change requests, the decision log and the run monitor below](praxora-sdlc-process.svg)

The rows follow the order of a run today (§5, note 2): the test plan first, Deploy & Test and the acceptance
before the story review & fixes. `vA.B` is the story, `{run-id}` the run's id. Below the story's frame, three
frames show the change requests, the decision log and the run monitor.

## 14. Each step: what Praxora runs and which role acts

| # | Step | Station | Status | What Praxora runs | Writes | The roles |
|---|---|---|---|---|---|---|
| 1 | Intake and run plan | — | ✅ Built | `/ship-phase` Step 0: orders the stories, adds the earlier ones not released, skips the released ones; checks `gh`, the remote and an unfinished run | The plan's decision record; `run.start`, `run.estimate` | PO: confirms the plan, the preset and the pauses; resumes an open run or starts a new one |
| 2 | The story, written in full | 4 | 🟡 Partly | Not a step of the run: the story is written in `ROADMAP.md` by hand, with Claude, before its epic starts; `/decision due vA.B` lists the decisions due. `/design-options` ⏳ v0.19 and `/spec-from-concept` ⏳ v0.20 | `ROADMAP.md` § vA.B: Goal, Tasks, DoD, Tests | PO writes it, the QE its Tests lines; each decision due at it is answered (G4) |
| 3 | Test plan | 5 | ✅ Built | `/test-plan vA.B`, the run's first step | `vA.B-testing.md` § Test plan | QE: keeps or replaces an existing plan (G5) |
| 4 | Tasks, then upload | 6.1 | ✅ Built | `/generate-issues vA.B`, then `/upload-issues` | `vA.B-issues.md`; the GitHub issues and labels; `vA.B-github-report.md` | PO: settles a task the story leaves unclear; SA: answers a design question |
| 5 | Code and autotests, validation and fixes | 6.2, 6.3 | ✅ Built | `/execute-issues`: the waves of forks, the code and the autotests, ruff and pytest in each fork, the picks onto main, lint and tests again | One commit per task; the decision records of the answers; `vA.B-execution-report.md` | ENG: answers a fork's question; decides a failed task |
| 6 | Automated review & fixes | 6.4 | ⏳ v5.3 | The independent reviewer of v5.3 | Its findings, fixed in the task's fork | — |
| 7 | Deploy & Test | 7 | 🟡 Partly | By hand: Dev from the working copy, `uv run praxora`, at the commit named. The deploy agent ⏳ v7.1 | — | ENG: starts Dev; QE: tests the build there (G7) |
| 8 | Acceptance, with the Manual Validation | 8, and 6.5 | ✅ Built | `/owner-trial vA.B`: the manual checks of every task, for the whole story | `vA.B-testing.md` § Owner trial; the fixes of failed checks | ENG: runs each check and answers it (G6); QE: reads the testing report and accepts the story (G8) |
| 9 | Test audit | 8 | ✅ Built | `/test-audit vA.B`, with the full check | `vA.B-testing.md` § Audit | QE: reads it with the report |
| 10 | Story review & fixes | 6.6 | ✅ Built | The plugins' checks (full check), then `/review-and-fix-issues vA.B` | `vA.B-code-review.md`; the fix commits | SA: decides a finding that cannot be fixed now |
| 11 | Epic review | 6.6 | ✅ Built | `/review-and-fix-issues vA`, with the full check, in the epic's last story | `vA.B-version-code-review.md`; the fix commits | SA: as in step 10 |
| 12 | Release | 9 | ✅ Built | Every gate, then `/release-version A.B.0` | `VERSION`, `pyproject.toml`, `uv.lock`, `RELEASE.txt`, `CLAUDE.md`, the story's Status in `ROADMAP.md`, the bug logs; the tag `vA.B.0`, pushed | PO: waives a check not confirmed (G9) |
| 13 | Production deploy | 10 | 🟡 Partly | By hand: `uv tool install --force …@vA.B.C` installs the tag as Stable. The deploy agent ⏳ v7.2 | — | PO: chooses when; ENG: installs it (G10) |
| 14 | Report and reconcile | — | ✅ Built | `/ship-phase` runs `runs.reconcile` after each release and at the end (D-059) | `tracking/runs/{run-id}/reconcile.md` | PO: reads the story's report in the chat |
| 15 | After the run | — | ✅ Built | The next story's `/generate-issues` turns each open bug into a task | — | Every role: reports a failure met in daily use of Stable (L5) |
| 16 | Change request | — | 🟡 Partly | No skill: a bug goes to `vA.B-bugs.md`, a missing function to an open decision (§11); the impact skill and the triage ⏳ v8.2 | `vA.B-bugs.md`; the decision log | PO and SA: choose the route, with no record of its own |

## 15. The documents

| # | Document of the target | Status | In Praxora | Written by |
|---|---|---|---|---|
| 1 | `ROADMAP.md` | ✅ Built | `specification/ROADMAP.md` | The PO with Claude; `/release-version` sets the story's Status |
| 2 | `ARCHITECTURE.md`, the contracts, the testing strategy | ✅ Built | `ARCHITECTURE.md`, `CONTRACTS.md`, `ACCESS.md` with `app/server/access.toml`, `DEPLOYMENT.md`, `UX.md`, `TESTING.md`, `specification/design/` | The SA and the QE with Claude; a task or a fix that changes a contract, with the test that pins it |
| 3 | `factory-rules.md` | ✅ Built | `.claude/pipeline/config.yaml`, `.claude/pipeline/guide.md`, `.claude/pipeline/ship-phase-commands.md` | A role, by a decision (D-073, D-082) |
| 4 | `decisions.jsonl` and `DECISIONS.md` | ✅ Built | `.praxora/decisions.jsonl` and the generated `specification/DECISIONS.md` | Only `/decision` |
| 5 | `EPIC/epic.md` | 🟡 Partly | The story's section of `ROADMAP.md`: Goal, Tasks, DoD, Tests | The PO with Claude |
| 6 | `EPIC/design.md` | ⏳ v0.19 | The `*-design.md` of `/design-options` | — |
| 7 | `EPIC/stories.md` | ✅ Built | `vA.B-issues.md`: the story's tasks | `/generate-issues` |
| 8 | `EPIC/jira-report.md` | ✅ Built | `vA.B-github-report.md`: `PRAX-###` → `#N` | `/upload-issues` |
| 9 | `EPIC/testing.md` | ✅ Built | `vA.B-testing.md`: Test plan, Owner trial, Audit | `/test-plan`, `/owner-trial`, `/test-audit` |
| 10 | `EPIC/execution-report.md` | ✅ Built | `vA.B-execution-report.md` | `/execute-issues` |
| 11 | `EPIC/code-review.md` | ✅ Built | `vA.B-code-review.md` | `/review-and-fix-issues vA.B` |
| 12 | `EPIC/changes.md` | ⏳ v8.2 | — ; the bugs go to `vA.B-bugs.md`; the story's changes file from v8.2 | The impact skill |
| 13 | `MILESTONE-review.md` | ✅ Built | `vA.B-version-code-review.md`: the whole epic's review | `/review-and-fix-issues vA` |
| 14 | `CHANGELOG.md`, `VERSION`, the build manifest | ✅ Built | `RELEASE.txt`, `VERSION`, `pyproject.toml`, `uv.lock` | `/release-version` |
| 15 | `EPIC/deploy-report.md` | ⏳ v8.6 | — ; a deploy report per deploy from v8.6 | The tests after each deploy of v7 |
| 16 | `runs/RUN/events.jsonl` | ✅ Built | `tracking/runs/{run-id}/events.jsonl` | Every skill, through `runs.emit`; the hooks |
| 17 | `runs/RUN/reconcile.md` | ✅ Built | `tracking/runs/{run-id}/reconcile.md` | `reconcile` |
| 18 | Jira | ❌ Not planned (D-003) | The GitHub issues and labels | `/upload-issues`, `/execute-issues` |

## 16. UI design

![UI design: how the page's look is made and kept: the use cases, the brief, the mocks in Claude Design, the handoff, the adoption into the static page, and the design checks in every test run](praxora-ui-design.svg)

The UI design is the second part of station 3. `UX.md` says what the page does; the design says how it looks.
In Praxora it was built in v0.1 and v0.2, with Claude Design for the mocks: the brief, the mocks and the
adoption were the tasks PRAX-001, PRAX-002 and PRAX-003 of story v0.1, and the design checks came in v0.2
(D-028). `/spec-from-concept` makes the brief its step 6, from v0.20.

| # | Step | What happens | Writes | Role |
|---|---|---|---|---|
| 1 | Use cases | `UX.md`: every screen, what a person can do on it, and its states | `UX.md` | PO |
| 2 | The brief | Written from `UX.md` for Claude Design: the screens, the states, the look wanted (PRAX-001) | `specification/design/brief.md` | PO |
| 3 | The mocks | Made in Claude Design, screen by screen, in the dark and the light theme (PRAX-002) | Claude Design's project | PO |
| 4 | The handoff | Its README, 71 screenshots per theme, the tokens, the Nocturne sheet and the clickable mocks; no skill may edit it (the project's hooks refuse an edit) | `specification/design/design_handoff_*/` | PO, at gate G3 (the look) |
| 5 | Adoption | The adoption notes; `tokens.css` copied byte for byte; the static page `app/web/` on sample data (PRAX-003) | `specification/design/README.md`, `app/web/` | ENG |
| 6 | The design checks | In every `uv run pytest`: the tokens, the base sheet, the colours, the fonts, the icons, the sizes, and the drift of 202 screens from their screenshots within the baselines (D-028) | `tests/design/drift.json` | QE |

1. **A later change of the look.** A new brief, `brief-update-v0_18.md`, and the second handoff,
   `design_handoff_praxora_v0_18`, for the Pipeline and Spec panels (2026-12-06). It adds screens and changes
   none of the first handoff's.
2. **The drift report.** `uv run python -m tests.design.report` puts each screen beside its screenshot, for a
   person to look at. `--lower` lowers a baseline the page now beats; a baseline is raised only by a decision
   (`--raise D-###`).
3. **Where `UX.md` and the handoff disagree.** `UX.md` says what the page does and wins, unless an adoption
   note accepts the handoff's version into `UX.md` (D-023: the docked panels).
4. **The target's solution design is another thing.** The target's station 2 designs one story: its
   components, contracts and decisions, approved by the SA. In Praxora the project's architecture is
   station 2, and a design question about one story goes to `/design-options` (v0.19).

## 17. Git

![Git: story v0.6 as it ran on 2026-12-08: the GitHub remote with each push, the one branch main with every commit of the story, the worktrees of the three tasks and their cherry-picks onto main, the Dev and Stable copies; who writes to git at each step, and the rules](praxora-git.svg)

How to read it:

1. **Four lanes**, from the top:
   1.1. GitHub, `origin`: the remote, the tasks as issues and the tags, with each push and what it carried;
   1.2. `main`, the one branch, with every commit of story v0.6 in order, each with its short hash and
   subject; the brackets under it name the skill that wrote the commits;
   1.3. the worktrees: each task's own branch, made from a commit of main, and its cherry-pick back onto
   main (the dashed line);
   1.4. the copies a person runs: Dev from the working copy, Stable from the tag.
2. **The colours of the commits:** dark grey for a step's document, blue for a task, red for a review's fix,
   black for a decision, green for the release, light grey for other work that landed on main meanwhile.
3. **Below:** who writes to git at each step, and the rules.

Story v0.6 step by step, as git recorded it:

| # | Step | Commits on main | Pushed, and what GitHub shows |
|---|---|---|---|
| 1 | `/test-plan` (station 5) | `ced8759` docs: v0.6 test plan | At once |
| 2 | `/upload-issues` | `188e176` docs: upload v0.6 issues to GitHub | At once; the issues #21, #22 and #23 opened with their labels |
| 3 | `/execute-issues`, wave 1: two forks at once, both from `188e176` | PRAX-021 made `15d89a6` in its worktree, picked onto main as `fbc5e69`. PRAX-022 needed two attempts, `32a5438` and `3a3f960`, picked as `b51b690` | After the wave, the gates green; #22 closed at once; #21 waited for the acceptance (`Refs #21`) |
| 4 | `/execute-issues`, wave 2, from `b51b690` | PRAX-023 made `fbd6b5e`, picked as `9a9e99e` | After the wave; #23 waited for the acceptance |
| 5 | `/owner-trial` (station 8) on `9a9e99e`, in Dev (station 7, by hand) | `0ae6a45` docs: v0.6 owner trial | At once; #21 and #23 closed |
| 6 | `/execute-issues`, then `/test-audit` (station 8) | `631e13b` docs: v0.6 execution report; `798185d` docs: v0.6 test audit | At once |
| 7 | `/review-and-fix-issues v0.6`, with `/decision` | `3cd1632` the review; five fixes, `fcdbad7` … `9e61ef0`; `556c01d` fixes applied; `b4fdc15` D-069; then `b9598d4`, `9838c0a`, `bc79547`, `7b79c84` for findings #13–#18 | The fixes together |
| 8 | Other work on the same branch | `e225ba3`, `78fae26` feat(tracking) | With the next push |
| 9 | `/release-version` (station 9) | `92d32ab` Release v0.6.0; the annotated tag `v0.6.0` | main, then the tag alone; a person installs it as Stable (station 10, by hand) |

Who writes to git, step by step:

| # | Writer | Its commit | When it pushes |
|---|---|---|---|
| 1 | `/test-plan` | `docs: vA.B test plan` | At once |
| 2 | `/upload-issues` | `docs: upload vA.B issues to GitHub` | At once; the issues are on GitHub |
| 3 | A fork (one task) | `PRAX-###: title`, with `Closes #N`, or `Refs #N` while a manual check is pending | Never: a fork does not push |
| 4 | `/execute-issues` | The fork's commit, cherry-picked onto main | After each wave, the gates green |
| 5 | `/owner-trial` | `docs: vA.B owner trial`; a fix is a commit of its own | At once |
| 6 | `/test-audit` | `docs: vA.B test audit` | At once |
| 7 | `/review-and-fix-issues` | `docs: vA.B code review`; `fix(area): … (code review #N)` per finding | The fixes together |
| 8 | `/decision` | `docs(decisions): D-### …`, or inside its step's commit | At once |
| 9 | `/release-version` | `Release vA.B.0` and the annotated tag `vA.B.0` | main, then that tag alone |

The rules:

1. One branch, main: no story branch and no pull request.
2. A fork works only in its worktree; it never pushes and never runs `gh`.
3. One commit per task, cherry-picked: a linear history with no merge commit. A conflict sends the task back
   to the next wave.
4. Never a commit on a red gate: the gates run in the fork, and on main after each pick.
5. A push after each wave, after each step's document and after the review's fixes; a release pushes its tag
   alone.
6. The project's hooks refuse an edit of `uv.lock`, `DECISIONS.md`, `decisions.jsonl`,
   `specification/history/` and the design handoffs.
7. Not in git: `tracking/runs/`, the run monitor's logs; `reconcile.md` checks the events against git.
8. Stable is a tag a person installs (`uv tool install --force git+ssh://…/praxora@vA.B.C`); Dev runs from
   the working copy (`uv run praxora`).
9. Praxora's server never changes the git state of an existing repository (ACCESS.md).

## 18. Logging

1. ✅ **The event log.** Each run has one append-only file, `tracking/runs/{run-id}/events.jsonl`.
   1.1. The skills append the events `run.*`, `version.*`, `phase.*`, `step.*`, `wave.*`, `issue.*`,
   `finding.*`, `release.*` and `gate.blocked` through `runs.emit`; `/ship-phase` starts, resumes and ends the
   run through `runs.run`. The events keep the names `version`, `phase` and `issue` for an epic, a story and
   a task.
   1.2. The hooks add a `tool.used` event for each Bash, Write and Edit call.
   1.3. An event never stops a step; a malformed line is set aside and counted. The run of v0.6 holds 932
   lines.
2. ✅ **The run monitor** follows the run live from this log and writes nothing (§20).
3. 🟡 **Reconcile.** `uv run python -m tracking.tracker.reconcile [<run-id>]` writes `reconcile.md`, after each
   release and at the end of the run (D-059): where the skills' events, the hooks' events and git disagree. It is
   never a gate. It does not read GitHub.
4. ✅ **The decision log** records every answer of a role (§19).
5. ✅ **The documents** of §15 are the readable account of each step.
6. ⏳ **In the window.** The `decision.*` and `criterion.*` events come in v3.3; the Run panel shows the log
   from v0.17.

## 19. The decision log

The decision log came in v0.3. It is `.praxora/decisions.jsonl`, an append-only log in git, and
`specification/DECISIONS.md`, generated from it. It holds 88 decisions, D-001 to D-088; seven are open (D-048,
D-051 to D-055, D-088). The roles steer the process through it. The rules:

1. ✅ Only `/decision` writes the log, through `uv run python -m tracking.decisions`, and only the orchestrating
   session runs it, never a fork.
2. ✅ Claude opens a decision; a role answers it; Claude never answers for a person.
3. ✅ The log is append-only: a changed decision is a new record that supersedes the old one, which stays.
4. ✅ `DECISIONS.md` is generated from the log and never edited by hand.
5. ✅ `/generate-issues vA.B` does not start while a decision due at `vA.B` or before it is open.
6. 🟡 The roles answer in the chat of Claude Code. The Decisions tab of the window comes in v0.15, the decision
   events and the queue in v4.1, the approvals in v4.4.

The kinds of record:

| # | Kind | Status | In Praxora today | A real record |
|---|---|---|---|---|
| 1 | Gate | ⏳ v4.4, v8.3 | No gate record; the acceptance's answers are in `vA.B-testing.md`. G1–G4 in v4.4, G5–G8 in v8.3 | — |
| 2 | Question | ✅ Built | A fork's question, a step a task needs from a person, a task left unclear | D-086: the step PRAX-028 runs with the acceptance, in one pause |
| 3 | Triage | ⏳ v8.2 | — ; the triage of a change request by the PO and the SA | — |
| 4 | Waiver | ✅ Built | A check of the acceptance waived, named in `RELEASE.txt`; a check of the run turned off | D-069: the epic's review skipped at v0.6 |
| 5 | Held finding | ✅ Built | An open record, due at the finding's home story | — |
| 6 | Run plan | ✅ Built | Step 0 of `/ship-phase` | D-085: the plan of `/ship-phase v0.7` with the default preset |
| 7 | Factory change (L6) | ✅ Built | A role's decision that changes the pipeline; from v8.7 also proposed by the monitor's figures | D-073, D-082, D-084 |

## 20. The run monitor

The run monitor is a local page, `tracking/dashboard/`, built in v0.4. It follows the active `/ship-phase` run
live, opens any earlier run from its Run menu or its History, and writes nothing. It is started with
`tracking/dashboard/start.sh --open` and stopped with `tracking/dashboard/stop.sh`; it serves on
`127.0.0.1:8420`. The page names the tasks "issues", as GitHub does.

The screenshots are of this repository's real runs, not of an example:

1. the top of the page: the run of `/ship-phase v0.7`, live, waiting at the acceptance: 2:00:10 of working
   time, with 20h 29m of waiting for a person not counted; 4 tasks done of 6 known; 1149 tests passed; ~93–147
   min to finish;
2. the charts: the finished run of v0.6, and the History with the runs of v0.5, v0.6 and v0.7.

[praxora_monitor_shots.py](praxora_monitor_shots.py) takes them again: `uv run python
docs/praxora-sdlc/praxora_monitor_shots.py`. It copies the runs into a temporary folder and never writes to
`tracking/runs/`.

![The run monitor on the live run of /ship-phase v0.7, waiting at the acceptance: the working time with the waiting apart, the node running now, the estimate to finish, the key figures, the run tree and the burn-down](praxora-monitor-run.png)

![The run monitor's charts on the finished run of v0.6: the burn-down, velocity, where the time went, the failure surface, the tests by story, the review findings, the token calculator, where the tokens went, and the history of the runs of v0.5, v0.6 and v0.7](praxora-monitor-charts.png)

### 20.1 What it collects

| # | Source | Status | In Praxora |
|---|---|---|---|
| 1 | The run | ✅ Built | `run.start` with the command, the plan, the tests before it and the git state; `run.estimate`; `run.resumed`; `run.end` |
| 2 | Stories and stations | ✅ Built | `phase.*`; `step.start`, `step.end`, `step.held` with the reason, `step.skipped` with the reason |
| 3 | Waves and tasks | ✅ Built | `wave.*`; `issue.*` with the size, the area, the fork, the files, the tests, the commit, the attempts |
| 4 | Reviews | ✅ Built | `finding.raised`, `finding.classified`, `finding.fixed`, `finding.deferred`; `finding.validate.end` for each fix's gate run |
| 5 | Gates and decisions | 🟡 Partly | `gate.blocked` for a red gate; the decision events come in v3.3 and v4.1 |
| 6 | Releases and deploys | 🟡 Partly | `release.tagged`, `release.pushed`; no deploy before v7 |
| 7 | Tool calls | ✅ Built | The hooks' `tool.used` for each Bash, Write and Edit call, the failed calls among them |
| 8 | Tokens | ✅ Built | Claude Code's transcripts in `~/.claude/projects/`, only read |
| 9 | Git and GitHub | 🟡 Partly | Git, read by reconcile; GitHub is not read |

### 20.2 What it shows, on the run of v0.6

| # | View | Status | In the run of v0.6 |
|---|---|---|---|
| 1 | Header | ✅ Built | 3h 57m of working time; the time waiting for a person shown apart and not counted |
| 2 | Key figures | ✅ Built | 3 of 3 tasks; 0 sent back; 964 tests passed; 8 of 18 findings open; 201 M tokens |
| 3 | Run tree | ✅ Built | Epic › story › step › wave › task, each with its status, time, fork and commit; the review's findings below it |
| 4 | Burn-down | ✅ Built | 3 tasks left until wave 1 was on main at minute 53; none left at minute 97 |
| 5 | Velocity | ✅ Built | A mean of 39m 19s per task; PRAX-022 needed two attempts |
| 6 | Where the time went | ✅ Built | `execute-issues` 1h 25m, `review-and-fix-issues` 1h 18m, `owner-trial` 11m 47s waiting for a person, `test-audit` 8m 21s, `generate-issues` 6m 06s, `test-plan` 4m 14s |
| 7 | Failure surface | ✅ Built | Nothing sent back, no red gate, no question |
| 8 | Tests by story | ✅ Built | 4 green gate runs and no red one; 85 green and 4 red test commands |
| 9 | Review findings | ✅ Built | 2 HIGH and 7 MEDIUM fixed; 9 LOW, 8 of them deferred |
| 10 | Where the tokens went, and the calculator | ✅ Built | $76.13 at the API's list price: `execute-issues` $27.46, the review $22.11; the forks PRAX-021 $8.58, PRAX-022 $4.92, PRAX-023 $11.61. The runs use the subscription: this is what the same tokens would cost on the API, not what was paid |
| 11 | History | ✅ Built | The runs of v0.5, v0.6 and v0.7 side by side (§20.3) |
| 12 | In the window | ⏳ v0.17 | The Run panel in v0.17; in full, with the reconcile report, in v3.1; live trackers in v3.2 |

### 20.3 The figures for the factory's own improvement (L6)

The History of the monitor, for the three runs in the screenshots:

| # | Figure | v0.5 | v0.6 | v0.7, at the acceptance | What a poor value points to |
|---|---|---|---|---|---|
| 1 | Working time | 5h 41m | 3h 57m | 2h 00m | The roadmap's sizes are off |
| 2 | Tasks done | 4 of 4 | 3 of 3 | 4 of 6 | — |
| 3 | First-pass rate | 100% | 67% | 100% | Tasks too big, or a specification with gaps |
| 4 | Sent back | 0 | 0 | 0 | Tasks of one wave that touch the same files |
| 5 | Tests passed | 898 | 964 | 1149 | — |
| 6 | Findings open, of raised | 2 of 10 | 8 of 18 | 0 of 0, the review to come | The forks let defects through; the review checklist needs a rule |
| 7 | Time per task | — | 39m 19s | 30m 25s | Tasks too big for one fork |
| 8 | Cost at the API's list price | — | $76.13 | $99.85 so far | Too much context for an agent, or a larger model than the task needs |

## 21. Versions, releases and RELEASE.txt

1. ✅ **A story is a minor version.** Story `vA.B` is released as `A.B.0`, with the annotated tag `vA.B.0`.
2. ✅ **A fix after a release is a patch** of the latest release: `0.9.0` → `0.9.1`, whichever story it fixes.
   It reaches Stable only between stories (D-050).
3. ✅ **An epic is the major number**: v1 releases as `1.B.0`.
4. ✅ **Never downgrade.** A release needs:
   4.1. every task closed, with no failed or awaiting task in the execution report;
   4.2. every manual check of the acceptance confirmed or waived;
   4.3. every gate, the whole suite, green on the commit to be released (D-084);
   4.4. 🟡 no approval of the release by a role: G9 as a release gate comes in v4.3.
5. ✅ **The release commit** updates `VERSION`, `pyproject.toml` and `uv.lock`, `RELEASE.txt`, `CLAUDE.md`, the
   story's Status in `ROADMAP.md` and the bug logs; `/release-version` tags it and pushes. From v0.7.0 the
   latest tag is Stable, the copy a person works with; installing it is station 10, by hand today
   (`uv tool install --force git+ssh://git@github.com/ichMaster/praxora@vA.B.C`).
6. ⏳ **Deploy & Test (7) and the production deploy (10)** come in v7: the deploy agent, the environments and
   green main to dev (v7.1); production with a person's confirmation, the rollback and the Deploy panel (v7.2).
   The tests in the environment and the deploy report come in v8.6 ⏳.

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

## 22. How thorough a run is

A preset sets the checks of a run (D-073, D-078, D-082). The three commands of
[ship-phase-commands.md](../../.claude/pipeline/ship-phase-commands.md), beside the target's presets:

| # | Check | `/ship-phase-fastest` | `/ship-phase` | `/ship-phase-full-check` | Status |
|---|---|---|---|---|---|
| 1 | Test plan (5) before the tasks | no | yes | yes | ✅ Built |
| 2 | Autotests in each fork | its own files' tests | the whole suite | the whole suite | ✅ Built |
| 3 | Lint and tests on main after each pick | once per batch | after each task | after each task | ✅ Built |
| 4 | Automated review & fixes of each task (6.4) | — | — | — | ⏳ v5.3 |
| 5 | Deploy & Test (7) | by hand | by hand | by hand | 🟡 Partly |
| 6 | The acceptance's manual checks (8) | yes | yes | yes | ✅ Built |
| 7 | Test audit | no | no | yes, the suite twice in parallel | ✅ Built |
| 8 | The plugins' checks: `agent-sdk-verifier-py`, `claude-security` | no | no | yes | ✅ Built |
| 9 | Story review & fixes (6.6), HIGH and MEDIUM | no | yes; each fix runs its own files' tests, every gate once after the last | yes; every gate after each fix | ✅ Built |
| 10 | The whole epic's review | no | no | yes, in the epic's last story | ✅ Built |
| 11 | Every gate on the commit to be released | yes | yes | yes | ✅ Built |
| 12 | Tests in the environment after the deploy | — | — | — | ⏳ v8.6 |

In all three, at most 3 forks run at once and a task gets at most two attempts; a LOW finding is never fixed.
The target's presets never skip a role's gate. Praxora's fastest command skips the story review, which no role
approves; it keeps the acceptance and the gates before the release.

## 23. What remains to be done

![What remains to be done: what is built today, the versions of the roadmap from v0.7 to v8 with what each brings to the SDLC and to which station, v8's SDLC improvements among them, and Jira, which no version covers](praxora-sdlc-roadmap.svg)

### 23.1 In the roadmap

Each version of `specification/ROADMAP.md`, in order, and the parts of the flow it brings. The stories of v0
are written in full; v1–v8 are outlines, each story written in full before its epic starts.

| # | Version | Name | Its stories | What it brings to the SDLC |
|---|---|---|---|---|
| 1 | v0.7–v0.13 | The window replaces VS Code | The chat with tools and permissions (v0.7, in its trial), files (v0.8), commits (v0.9), the terminal (v0.10), the chat's comfort, model and effort (v0.11, v0.12), commands, files and images (v0.13) | The work done in Praxora's own window; the pipeline put into a project (v0.13) |
| 2 | v0.14–v0.18 | The SDLC in the window | Documents (v0.14), the decision tracker, simplified (v0.15), the execution tracker (v0.16), the Run panel (v0.17), the Pipeline panel (v0.18) | The documents in two clicks; the Decisions tab; the tasks and the releases; the Run panel; installing the pipeline |
| 3 | v0.19 | Design options | One design question becomes two or three options, a comparison, a recommendation and the role's recorded choice, from the Spec panel | `/design-options` at stations 2 and 4; G2 as a recorded choice |
| 4 | v0.20 | Spec from concept | A concept, in any language, becomes the specification the pipeline builds from: six steps, from the vision to the design brief | `/spec-from-concept` at stations 1–4, for a new product |
| 5 | v1 | Pipeline plugin | Onboarding of a project (v1.1), its configuration (v1.2), the skills as one plugin (v1.3), Stoa shipped on the plugin (v1.4) | Another product built by the same pipeline |
| 6 | v2 | Specification flow, visualized | The flow model from the project's configuration (v2.1); the Spec panel: each step's documents and their history (v2.2) | Levels 1 and 2 as a flow in the window |
| 7 | v3 | Tracking | The Run panel in full: the charts, the history, the reconcile report (v3.1); live trackers (v3.2); the `decision.*` and `criterion.*` events (v3.3) | The monitor in the window, in full; the decision events |
| 8 | v4 | Decisions and validation | Decision events and the queue (v4.1); criteria with evidence (v4.2); the release gate and waivers (v4.3); approvals, the approval gate and change proposals (v4.4) | Gate records; G9 as a release gate; G1–G4 as approvals |
| 9 | v5 | Farm | Worktrees and the session manager (v5.1); the scheduler and the merge queue (v5.2); agent identity, the independent reviewer and blocking per task (v5.3) | The automated review & fixes of each task (6.4); a merge queue |
| 10 | v6 | Server | The Linux box and the containers (v6.1); several projects in one server (v6.2); other machines and users (v6.3); isolation per user (v6.4) | Several people, each with every right (D-004) |
| 11 | v7 | Deployment | The deploy agent, the environments, green main to dev (v7.1); production with a person's confirmation, the rollback and the Deploy panel (v7.2) | The deploy agent at stations 7 and 10; G10 as a person's confirmation |
| 12 | v8 | SDLC improvements | The story review before the acceptance and a new task inside the story being built (v8.1); the impact skill and the triage (v8.2); G5–G8 as gate records and the Manual Validation of each task before its pick (v8.3); task agents inside a task (v8.4); several people in the four roles (v8.5); tests in an environment and the deploy report (v8.6); L6 from the monitor's figures (v8.7) | The rest of the target, §23.2: every part of the flow but Jira |

Open decisions that bear on these versions: D-048 (how other users authenticate, due at v6.1), D-051 (whether
`/design-options` writes v4.4's change proposals), D-052, D-054 and D-055 (onboarding, due at v1.1), D-088
(several people in the four roles, due at v8.5).

### 23.2 v8, SDLC improvements

The parts of the target that no earlier version builds are one version, v8, after v7 (D-087): they build on
v4's gate records, v5's executors and blocking per task, v6's other users and v7's deploy agent. Each row is
an outline of ROADMAP.md §v8; each story is written in full before the epic starts.

| # | Part of the flow | Why no earlier version builds it | Phase | What v8 builds |
|---|---|---|---|---|
| 1 | The story review before the acceptance | Praxora runs 7 and 8 first, then the story review | v8.1 | `/ship-phase` runs the story review & fixes before Deploy & Test and the acceptance, so that the acceptance tries reviewed code |
| 2 | A new task inside the story being built | A story is fixed once its tasks are generated | v8.1 | `/generate-issues --append` for the story in progress, its tasks joining the next wave of `/execute-issues` |
| 3 | The impact agent and the triage | A bug goes to the bug log, a missing function to the decision log | v8.2 | A skill that reads a bug or a request against the code and the specification and proposes its route; the triage by the PO and the SA as a Triage record; the change request as a work item, New → Analysed → Triaged → Routed, in the story's changes file |
| 4 | G5–G8 as gate records | No version names them; v4.4 covers G1–G4 | v8.3 | A gate record opened by the step that needs it: `/generate-issues` waits for G5, the pick of a task for G6, the acceptance for G7, and the release for G8, the QE's acceptance of the report; each a switch of `ship_phase_steps` |
| 5 | The Manual Validation of each task before its pick | The manual checks run at 8, for the whole story, in `/owner-trial` | v8.3 | `/execute-issues` hands each task's manual checks to the ENG before its pick, blocking only that task, with G6 as its record |
| 6 | Task agents inside a task | One fork writes a task's code, autotests and documents | v8.4 | The fork starts the Agent SDK's subagents for the code, the autotests and the documents, each a sub-task, and joins their work into the one commit; a setting of `execute_issues` |
| 7 | Several people in the four roles | D-004: one person holds all four; every user can do everything, for now | v8.5 | Whether each person holds named roles, and a record is answered only by a holder of its role: D-088, open, due at v8.5 |
| 8 | Tests in an environment, the deploy report | v7 names the deploy and the rollback, not these tests | v8.6 | Smoke and end-to-end tests after each deploy of v7, and a deploy report for each deploy, read by G7 and the acceptance |
| 9 | L6 from the monitor's figures | The rules change by the roles' decisions (D-073, D-082) | v8.7 | At the end of each run, a report of the monitor's figures across runs, with a proposed change of `config.yaml` as an open decision |

### 23.3 Not in the roadmap

Only Jira: the pipeline runs through GitHub Issues, with no offline flow and no other tracker (D-003).

### 23.4 In short

1. **Built:** the project artifacts and the roadmap; the test plan; the factory's tasks, code and autotests,
   validation and fixes, and story review; the acceptance and the release; thirteen skills, the decision log,
   the run monitor, the event log with reconcile, and the presets.
2. **Next, in the roadmap's order:** the work moves into Praxora's window (v0.7–v0.18), levels 1 and 2 get
   their skills (v0.19, v0.20), the pipeline becomes a plugin for other products (v1), and then the gates as
   records (v4), the automated review & fixes of each task (v5.3), several users (v6), the deploy agent for
   stations 7 and 10 (v7), and the rest of the target (v8): the review before the acceptance, change requests
   with their triage, G5–G8 as records with the Manual Validation of each task, task agents, several people
   in the roles, tests in an environment and L6 from the figures.
3. **Not planned:** Jira (D-003).

## 24. Sources and how to draw again

The facts of this document come from:

1. [AI-SDLC-FACTORY.md](../ai-sdlc/AI-SDLC-FACTORY.md), the target;
2. [SHIP-PHASE-PROCESS.md](../SHIP-PHASE-PROCESS.md) and
   [ship-phase-commands.md](../../.claude/pipeline/ship-phase-commands.md), the process as it runs;
3. the skills of `.claude/skills/`, each `SKILL.md`;
4. [ROADMAP.md](../../specification/ROADMAP.md), the epics and their stories;
5. [DECISIONS.md](../../specification/DECISIONS.md), the decisions cited by their ids;
6. `RELEASE.txt`, the release of 0.6.0, and git's history of story v0.6;
7. the runs in `tracking/runs/`: `run-20261207-223551` (v0.5), `run-20261208-174852` (v0.6) and
   `run-20261209-204244` (v0.7).

The seven diagrams are drawn by [praxora_sdlc_svg.py](praxora_sdlc_svg.py) from the lists in it; each part's
status is a value in those lists. Change them together with this document and draw again:
`uv run python docs/praxora-sdlc/praxora_sdlc_svg.py`. The screenshots are taken again by
`uv run python docs/praxora-sdlc/praxora_monitor_shots.py`. The interactive version in `html/` is built from
this document, the diagrams and the screenshots by [praxora_sdlc_html.py](praxora_sdlc_html.py):
`uv run python docs/praxora-sdlc/praxora_sdlc_html.py`. Build it again after each change of the document or of
the diagrams. The presentation, `html/presentation.html`, is written by hand: change it with the document.
