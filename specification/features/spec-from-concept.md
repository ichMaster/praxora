# Feature: the `spec-from-concept` skill

**Status:** approved, 2026-12-06: the owner placed it in a phase of its own, ROADMAP §v0.20, with its part of
the Spec panel (§Where this skill goes). Proposed and revised the same day with the owner's decisions (§The
owner's proposal and decisions). The two runs on Stoa before it are in ROADMAP §Development on Stoa.

**Origin.** The owner's five steps of 2026-12-06: the vision, the architecture, the roadmap, the use cases,
the design.

**Related.** [design-options.md](design-options.md): this skill uses its method of options, criteria and a
decision rule in Step 2, and `design-options` changes the specification this skill writes, one target at a
time, once it exists.

## Goal

A skill that turns a project's concept document, in any language, into the specification the delivery
pipeline builds from, in English: the vision, the architecture with its contracts, access table, deployment
and testing strategy, the use cases, the roadmap with its first version written in full, the design brief
with the adopted mocks, and the pipeline's configuration and guide. The roadmap's first phase is the static
page made from the mocks, as Praxora's v0.1 made `app/web/`. The owner mostly chooses from recommendations
instead of answering questions. The skill writes no application code: `ship-phase` builds the page.

## Why

- **A concept is not an input of the pipeline.** `test-plan` and `generate-issues` read a roadmap phase
  written in full; every skill reads the pipeline's configuration and guide. A concept has none of these.
- **Praxora made the step by hand**, in four commits: the concepts (`f9bc32e`), the split into VISION,
  ARCHITECTURE and ROADMAP (`beacf79`), UX, ACCESS, CONTRACTS and DEPLOYMENT (`a628479`), and a review that
  fixed their inconsistencies (`e29e577`). The steps and the options weighed were not recorded.
- **Stoa needs the same step.** Its repository holds only the concept (`stoa-concept.md` in Ukrainian,
  `stoa-concept.en.md` in English, 522 lines each), and Praxora's roadmap counts on Stoa's specification
  (§Where this skill goes).
- **The owner wants to choose, not to answer.** A concept already holds proposals: Stoa's decision queue
  (§12.4) lists its 49 open questions in the order the phases need them, most with a proposal, and "accept
  the proposal" is a valid answer there.

## What it is not

- **Not `design-options`.** That skill changes an existing specification at one target. This one writes a
  specification that does not exist yet, and calls on the same method only for the architecture.
- **Not the intake of v4.4** (ARCHITECTURE §Specification flow). It has no decision records of its own and
  no approval gate; v4.4 adds them (§Records).
- **Not a code tool.** The static page made from the mocks (Praxora's `app/web/`) is written as the roadmap's
  first phase (Step 5) and built by the pipeline, `ship-phase` on that phase, as Praxora's v0.1 built it.

## Usage

```
/spec-from-concept <concept file> [<more concept files>]   # start, or resume at the first step not done
/spec-from-concept --step <name>                           # run or rerun one step
```

- `<name>`: `vision`, `architecture`, `use-cases`, `check`, `roadmap` or `design`.
- More concept files are copies of the concept in other languages, or concepts of parts of the project.
- Which steps are done is read from the run's design document (§Records) and the files that exist.
- From the Spec panel (v0.20), **Spec from concept** with the concept files sends the same command to the
  chat, and **Run step** on a finished step sends `--step <name>` (UX.md UC-38).

## How the owner takes part

- **Constraints, once.** Step 1 asks at most five questions, only about facts that the owner alone knows:
  where the project runs, who uses it, and any limit on the stack or on cost. The language is not asked: the
  specification is in English.
- **Decision tables everywhere else.** Each decision is a row: the options, the recommendation, the criterion
  that decided it, and what the other options cost (§Criteria for a new project). The concept's own
  proposals are the default recommendations, unless a gate or a criterion rejects one; the table says so.
- **One answer per table.** The owner answers "accept all", or names the rows that change ("D4: B"). From
  v0.20 the table is one `request_decision` with its rows, and the Spec panel answers it at once (UX.md
  UC-39).
- **An open question only where no recommendation is possible**, such as a matter of taste or a fact the
  skill cannot know. The skill says why it cannot recommend.
- **Every step ends with a diff.** The owner reviews the documents the step changed; the step commits once
  the owner approves.

## The steps

| # | Step | Writes | The owner's part |
|---|---|---|---|
| 1 | 1. Vision and transfer | VISION in full; ARCHITECTURE and ROADMAP as drafts; the configuration's paths; the concept in the frozen folder | Answers the constraints; chooses in the vision's decision table; approves |
| 2 | 2. Architecture, in three rounds | ARCHITECTURE; the contracts, access, deployment and testing documents; the guide's Security, Tests, Test audit and Review sections | Chooses one architecture, then answers two decision tables |
| 3 | 3. Use cases | The actors, the screens and the use cases | Chooses each case's priority; approves the first version's cases |
| 4 | 4. Check | The fixes to steps 1–3 | Chooses in the fixes' decision table; approves |
| 5 | 5. Roadmap, in two levels | ROADMAP, with the dependency check before each level; the rest of the configuration and the guide | Approves the plan of versions, then the first version's phases |
| 6 | 6. Design | The design brief; the adoption of the owner's mocks | Makes the mocks in Claude Design; approves the adoption |

**Step 1. Vision and transfer.**
- **Input:** the concept files, in any language; the project's CLAUDE.md and README; the CLAUDE.md and the
  specification of every sibling project the concept names; the set of specification documents the pipeline
  expects (the configuration's `spec` keys); the pipeline installed in the project
  ([pipeline-install.md](pipeline-install.md)), so that the configuration's template, the `decision` skill
  and its command exist. Without it, the skill stops and names the install command.
- **Does:**
  - maps every section of the concept to the document that will hold it, and every open question to the
    step that decides it, or to the phase that needs it when the concept orders its questions;
  - lists the concept's assumptions, marks the one that would hurt most if false, and recommends the
    cheapest way to check it before building;
  - asks the constraints (§How the owner takes part);
  - drafts the vision: one sentence, what is built, for whom, the principles, the non-goals with the reason
    for each, the first version's scope (what the owner can do after it), the open questions with the step
    or phase that decides each, and the glossary. The choices in it (what the first version covers, which
    principle wins where two conflict) go into a decision table;
  - once the owner approves: writes VISION in full, in English; writes ARCHITECTURE and ROADMAP as drafts
    that hold the concept's content under their own headings, each section marked with the step that
    finishes it; writes the configuration's specification paths, its implementation folder and the decision
    log's keys (the log, its generated list and its command), so that every answer from this step on is a
    record of the project's own log; moves the
    concept files, in their own languages, to the frozen folder, only when the transfer table places every
    section; and updates CLAUDE.md, which now names the specification documents as the source and the
    concept as frozen (a rule that kept language copies of the concept in sync is removed).
- **Output:** VISION; the drafts of ARCHITECTURE and ROADMAP; the configuration with its paths; the concept in
  the frozen folder; the transfer table, the assumptions and the constraints in the design document; one
  commit.

**Step 2. Architecture, in three rounds.** Each round uses the method of `design-options` Steps 3–4 with the
criteria of §Criteria for a new project: options, the gates, one table, the decision rule, a recommendation,
and the owner's choice in one answer. Each round ends with its diff and one commit.

- **Round A, the shape.**
  - **Input:** VISION with the first version's scope, the constraints, the drafts, and the concept's
    technical proposal.
  - **Does:** two or three architects, fresh read-only subagents with the priorities smallest, the shape
    the later versions need, and the balance, each propose a whole architecture: what runs where (one
    process, a client and a server, several services); the client (a web page, a desktop window, a command
    line, an API only); the protocol (request and response, server push over SSE or WebSocket); where the
    data lives (files, an embedded database, a database server); identity and access; where it runs (one
    computer, a host on the local network, a container). These are chosen together, because each depends on
    the others. The concept's own proposal is one of the options.
  - **Output:** ARCHITECTURE's overview, processes, ports and protocols, and components; the model in the
    deployment document.
- **Round B, the technology.**
  - **Input:** the chosen shape; the constraints; the stacks of the sibling projects.
  - **Does:** one decision table: the language and its version, the framework, the storage engine, the
    page's approach, the main libraries, the test tools and the packaging.
  - **Output:** ARCHITECTURE's tech stack and repository layout, with the folder the page lives in
    (Praxora: `app/web/`) and where its libraries are vendored; the gate commands in the configuration.
- **Round C, the interfaces and the operation.**
  - **Input:** rounds A and B; the first version's scope.
  - **Does:** derives the contracts the first version needs (routes, socket messages, file formats, each with
    its shape), the access table, the security invariants, the deployment with its environments and its
    procedures for when something goes wrong (each with the check, the result that undoes a deploy or a
    release, and the command that undoes it), and the testing strategy (the layers, the fakes, the gates).
    Most of this follows from A, B and the scope; a decision table holds only the choices that have real
    alternatives.
  - **Output:** ARCHITECTURE's contracts and security; the contracts, access, deployment and testing
    documents; the guide's **Security**, **Tests** and **Test audit** sections, and its **Review** section
    (the components and the checklist, from the contracts and the security invariants).

**Step 3. Use cases.**
- **Input:** VISION; the architecture with its contracts; the concept's sections on participants, content,
  permissions and the interface.
- **Does:**
  - lists the actors, and the use cases with the actor, the goal and one line each;
  - recommends a priority for each case: the first version, a later version, or out of scope by a named
    non-goal;
  - writes the first version's cases in full: the main flow, the alternatives and errors, the screen and the
    route or message it uses (named from the architecture), and how the owner checks it. A later case stays
    one line until its version is written in full;
  - lists the screens the first version's cases need, with their states;
  - notes each case that needs something the architecture does not have, for Step 4.
- **Output:** the screens and use cases document (`spec.ux`), with ids UC-01, UC-02, …; the priorities and the
  owner's answers recorded (§Records); one commit.

**Step 4. Check.**
- **Input:** VISION, the architecture and its documents, the use cases, the design document, the frozen
  concept.
- **Does:** a fresh subagent that wrote none of the documents checks that:
  - every section and open question of the concept is placed, decided, or carried to a named step or phase;
  - every use case keeps to the principles and non-goals, and every first-version case is served: its screen
    exists, and its route, message or file format is in the architecture's contracts;
  - every contract is used by a case or a component, and every write is in the access table;
  - the terms are those of the glossary, and the documents do not contradict one another.

  The session sorts the findings: a plain error is fixed; a finding that is a choice (add a route, or move
  the case to a later version) goes into a decision table with a recommendation.
- **Output:** the fixes to the documents of steps 1–3; the findings in the design document and the owner's
  answers recorded (§Records); one commit. The roadmap starts from documents that agree.

**Step 5. Roadmap, in two levels.** The dependency check (§The dependency check) runs before each level is
written.
- **Level 1, the plan.**
  - **Input:** VISION, the architecture, the use cases with their priorities, the concept's plan as drafted
    in Step 1.
  - **Does:** writes the versions in order. For each: what the owner can do after it (its use cases), its
    success criterion, its number of phases, and the versions it depends on. "When" is the order and the size,
    not dates. Where the order is a real choice (an API before the page, or a thin slice through every layer
    first), it offers two sequences with the criteria table and a recommendation.
  - **Output:** the plan of versions with their dependencies, approved; one commit.
- **Level 2, the detail.**
  - **Input:** the approved plan, the testing strategy, the first version's use cases.
  - **Does:** writes the first version's phases in full (Goal, Tasks, DoD, Tests, Status, and a
    "Depends on" line), each answering the questions of the guide's **Writing a version** section for the
    components it brings, with each DoD item taken from a use case and each Tests line on the testing
    strategy's layers. The first phase is the static page (below). Later versions keep outline lines and are
    written in full before they start (`/design-options vA.B`). Writes the Status table, tags each use case
    with its version, and fills the rest of the configuration (the issue prefix, the sources, the trial, the
    first phase with a test plan, the installed release) and the guide's **Implement**, **Decompose**,
    **Design**, **Owner trial** (the first phase is tried by opening the static page from the file next to
    the handoff) and **Release** sections.
  - **The first phase, the static page**, written as Praxora's v0.1 was: the page generated from the handoff
    that Step 6 adopts, in the page's folder of the repository layout (Praxora: `app/web/`). Its Tasks:
    - the index page, its styles with the handoff's colours, type, spacing and tokens, and its script;
    - every first-version screen of the use cases with its states (loading, empty, error, connection lost),
      on sample data written into the page, and a switcher of screens and states;
    - no server and no request: it opens from the file in a browser, with its libraries vendored as round B
      chose and nothing from a CDN;
    - the design README's section on the static page: where it is, how it opens, how to switch screens and
      states.

    Its DoD: the owner opens the page from the file next to the handoff and confirms every screen and state.
    Its Tests: the testing strategy's page layer over the opened file (every state renders without an error,
    no request leaves the page) and the design checks against the handoff, as Praxora's TESTING.md §The design
    checks has them: the tokens and the base sheet equal to the handoff's, no colour outside the tokens, only
    the handoff's fonts and icons, the README's sizes, and each screen's drift from its screenshot within a
    baseline; the gates green. The later phases connect the page to the server. A client
    with no page (a command line, an API only) has no static page, and Step 6 writes no brief.
  - **Output:** ROADMAP; the use cases tagged with versions; the configuration and the guide complete; one
    commit.

**Step 6. Design.**
- **Input:** the screens and use cases; the client chosen in round A; the first version's phases.
- **Does:**
  - writes the design brief: every first-version screen with its actions and states (loading, empty, error,
    connection lost), the constraints from round B, and the later screens the layout must leave room for;
  - waits while the owner makes the mocks in Claude Design from the brief and commits the handoff to the
    design folder;
  - adopts the handoff: writes the design README (what each file is, that the handoff is the source of truth
    for the look, where it differs from the screens document and which one wins, what the page does not take
    from it, such as a prototype that loads libraries from a CDN), and updates the screens document where the
    owner accepts a change the design brings;
  - reports: what was decided, what stays open and which phase needs it, and the next command, `ship-phase`
    on the first phase, which builds the static page from the handoff in the page's folder (Praxora:
    `app/web/`).
- **Output:** the brief; the README with the adoption notes; the updated screens document; one commit.

## The dependency check

The check is defined in [design-options.md](design-options.md) §The dependency check, and both skills read it
from one place. Here it runs twice: before Level 1 of Step 5, on the plan of versions, and before Level 2, on
the first version's phases. Each phase of the new roadmap gets its "Depends on" line from it. A change is
written only when the dependency table has no violation left, or the owner accepts one explicitly.

## Criteria for a new project

The structure is that of `design-options` §Criteria: gates first, then seven criteria rated Low, Medium or
High, each cell with its fact and evidence, then the same decision rule. The criteria differ, because a new
project has no contracts and no target design to measure against yet.

**Gates:**
1. **The vision:** it breaks no principle and builds nothing a non-goal excludes.
2. **The first version's scope:** it serves everything the vision puts in the first version. Step 4 then
   checks the architecture against the use cases one by one.
3. **Free gates:** every automated test it needs runs with no network and no paid call.
4. **The constraints** from Step 1.

**Criteria:**

| # | Criterion | The question it answers | Low | Medium | High |
|---|---|---|---|---|---|
| 1 | Reversibility | What is costly to change later | It sits behind one module | A stored format, or a protocol between the project's own parts | Data that other programs store, or a protocol other programs use |
| 2 | Security surface | Who can reach it, and what protects it | One computer only | The local network, with a token or a login | The internet, or accounts for other people |
| 3 | Simplicity | What runs, and how it is started, updated and backed up | One process, started by one command | Two processes or a separate client, or a manual step per update | Several services or a broker, or manual steps on every run |
| 4 | Testability | Whether the gates can test its behaviour | In process, with the chosen test tools | Needs a fake of an outside service | Only a real outside service shows the behaviour |
| 5 | Familiarity | What the owner must learn | The stack of the owner's other projects | One new technology | A new language or framework |
| 6 | Growth | What the later versions in the plan need | No rework | An adaptation in a named version | A rewrite in a named version |
| 7 | First use | How soon the owner uses it daily | After the first version | During the second version | Later |

**The default order** of the criteria, for the decision rule's tie-break: reversibility, security surface,
simplicity, testability, familiarity, growth, first use.

These criteria serve only a project that has no specification yet: they stay in the skill and in the run's
design document. Step 5 writes into the new project's guide, section **Design**, the thresholds and the order
of the criteria of `design-options` (design-options.md §Criteria), with which `design-options` later rates
each change to the specification.

## Records

| # | When | Where the answers and the choices are recorded |
|---|---|---|
| 1 | Always | The run's design document, `spec-design.md` in the implementation folder: a section per step, with the constraints, the transfer table, every decision table, the options with their criteria tables, the check's findings and the dependency tables |
| 2 | In every run | Each answer the owner gives, and each table row the owner accepts, as a record of the decision log through the `decision` skill; a question carried to a phase is an open record due at that phase, so `generate-issues` stops on it until it is answered. The design document names the ids (`D-###`), and VISION's open questions link their open records |
| 3 | From v0.15, in a Praxora chat | The same records, raised through `request_decision` with the recommended option, so that they reach the Decisions panel; from v0.20 a whole table at once, answered in the Spec panel |
| 4 | From v4.4 | The same records as `decision.*` events; each document's approval is a decision, and the approval gate holds the first phase until every document is approved |

## Stoa

**The runs** (decided by the owner, 2026-12-06, D-039):
1. **A proof of concept before Praxora's Skeleton phase** (v0.5 since the renumbering of 2026-12-06), the
   first phase whose owner checks run on Stoa. This document's procedure, run by hand in Claude Code on a test
   branch of Stoa. Everything on the branch is deleted afterwards; Stoa's main branch keeps the concept only.
   The branch is in a worktree of its own, made and removed with the commands `owner-trial` uses, so that
   Stoa's main branch and its main working tree are never touched. Its records go into its design document
   only: Stoa has no decision log and no `decision` skill yet. ROADMAP §Development on Stoa names this step.
2. **The owner's run from Praxora.** The owner generates Stoa's specification anew in Praxora's chat, as part of
   the work on Stoa, and that run is also a trial of Praxora's prototype. It starts once v0.13 is released and
   the pipeline is installed in Stoa (`praxora pipeline install`, [pipeline-install.md](pipeline-install.md)),
   so that its records go into Stoa's own decision log. It ends with Stoa's first phase, its static page as
   Praxora's `app/web/`, shipped from the application, before v0.14's owner trial, whose DoD opens that phase's
   documents (ROADMAP §Development on Stoa).
3. **The trials before that run.** The owner's trials of the earlier application phases run on trial branches
   made from Stoa's main branch, which holds only the concept; that is enough for them (decided by the owner,
   2026-12-06, D-039). v0.13's trial installs the pipeline in its own trial worktree first.

**What the proof of concept keeps.** Before the branch is deleted, its design document and the findings (the
questions that should have been recommendations, the steps that went wrong, the time each step took) are
written into §Findings of this document. They are the input of the phase that builds the skill.

**The concept and its transfer:**
- `stoa-concept.md` (Ukrainian, the canonical copy) and `stoa-concept.en.md`; the specification is written in
  English, and both copies are frozen.
- §1–3 and §10 go to VISION; §4–7 to the architecture and to the use cases (the agents, the test agent and
  Lumi are actors); §8 to the screens; §9 is round A's option "the concept's proposal"; §11's 49 questions go
  to the steps or phases that need them; §12 is the draft of the roadmap's plan.
- **The default recommendations:** the proposals in the decision queue (§12.4). The first rows are those that
  Stoa's v0.1 needs: question 33 (the stack; proposal: Python 3.12, uv, FastAPI, ruff, pytest), 34 (network
  and port), 27 (logins and tokens), 9, 7 and 1. Question 37 (the language of the documents) is answered by
  the rule: English.
- **The sibling projects:** matrix-agora and lumi. Their stack is the baseline of Familiarity, and the persona
  rule from Stoa's CLAUDE.md is a constraint that round A's options must meet (gate 4).

## Findings

Empty until the proof of concept runs.

## Anthropic's skills it uses

The skill depends on no plugin (docs/ANTHROPIC-ENGINEERING-SKILLS.md, P8): it carries these methods in its
own text.

| # | Where | From | What it takes |
|---|---|---|---|
| 1 | Step 1 | `product-management:product-brainstorming`, its assumption testing | The concept's assumptions, the one that would hurt most if false, and the cheapest check |
| 2 | Steps 1 and 3 | `product-management:write-spec` | A completeness check: non-goals with reasons, requirements by priority with acceptance criteria, open questions with who answers them |
| 3 | Step 2, round A | `engineering:system-design` | The order of work: requirements, high-level design, details, scale, trade-offs |
| 4 | Step 2 | `engineering:architecture` | The options table, as `design-options` uses it |
| 5 | Step 2, round C | `engineering:testing-strategy` | The draft of the testing strategy |
| 6 | Building the skill | `skill-creator` | The skill file and its evals |

The Product Management plugin is Anthropic's (knowledge-work-plugins, 1.2.0) and is not installed here; its
`roadmap-update` skill is not used, because its Now/Next/Later format and RICE or MoSCoW scores do not fit
phases with Goal, Tasks, DoD and Tests.

## Configuration and guide

- **The configuration.** The skill fills `.claude/pipeline/config.yaml`, which the pipeline's install wrote
  from its template: the specification paths and the decision log's keys in Step 1, the gates in Step 2, the
  rest in Step 5.
- **The guide.** Written by the install from its template, with every section the contract test lists. Step 2
  fills **Security**, **Tests**, **Test audit** and **Review**; Step 5 fills **Implement**, **Decompose**,
  **Design**, **Owner trial** and **Release**; **Writing a version** stays as the template has it.
- **A new key, `spec.deployment`:** Praxora's configuration has no key for its deployment document yet. With
  `spec.features` from design-options.md, this changes the configuration's contract: CONTRACTS.md §The
  pipeline configuration and the `KEYS` of `tests/contract/test_pipeline_config.py`, in one commit.
- **The skill file** names no project value, as the contract test requires.

## Rules

- Writes the specification in English, whatever the concept's language; the concept is frozen in its own
  languages.
- Writes no application code; the static page (Praxora's `app/web/`) is the roadmap's first phase, built by
  `ship-phase`.
- Never decides for the owner: "accept all" is an explicit answer, and a recommendation stays a
  recommendation until the owner accepts it.
- Asks open questions only for Step 1's constraints and where no recommendation is possible, and says why.
- Moves the concept to the frozen folder only when the transfer table places every section, and never edits
  a frozen file.
- Writes the roadmap only after the check of Step 4 and the dependency check.
- Ends every step, or round, with the owner's approval of its diff and one commit.
- Three architects at most per round, each a fresh subagent with read-only tools.

## Tasks, DoD and Tests

In the roadmap: ROADMAP §v0.20 holds the skill's Tasks, DoD and Tests, the Spec panel's part for it (the steps
and the decision tables), and the owner's trial on a Stoa branch made from the commit that holds only the
concept.

## The owner's proposal and decisions

The owner proposed five steps; this design changed some, and the owner decided the rest on 2026-12-06.

| # | The owner's step | In this design | Why, or who decided |
|---|---|---|---|
| 1 | 1. The vision; create VISION, ARCHITECTURE and ROADMAP; archive the concept | Step 1. Added: the transfer table before the archive, ARCHITECTURE and ROADMAP as marked drafts, the constraints asked once | Nothing in the concept is lost, and no later step reads the frozen concept |
| 2 | 2. Architecture, contracts, access and deployment: several options, worked iteratively, with recommendations and criteria | Step 2, in three fixed rounds: the shape, the technology, the interfaces and operation; recommendations first, one answer per table | Few steps, and the owner chooses. Round A chooses the shape as a whole, because its parts depend on each other |
| 3 | 3. The roadmap: a simple plan first, then the detail | Step 5, in two levels. "When" is the order and the size; only the first version is written in full | Dates are not reliable; phases written in full long before they start no longer match the code |
| 4 | 4. The use cases and their approval | Step 3, before the roadmap | Decided by the owner. The roadmap gives each case its version, and each DoD item comes from a case |
| 5 | — | Step 4, the check, right after the use cases and before the roadmap | Decided by the owner. Praxora needed a whole commit to fix its documents' inconsistencies (`e29e577`) |
| 6 | — | The dependency check before every change to the roadmap | Decided by the owner |
| 7 | 5. The mocks and the final HTML | Step 6: the brief, the owner's mocks in Claude Design, their adoption; the final static HTML page is the roadmap's first phase | Decided by the owner: a person makes the mocks, Claude adopts them, and the final HTML is made from the adopted handoff, as in Praxora's v0.1 |
| 8 | — | English only, whatever the concept's language | Decided by the owner |
| 9 | — | Stoa: a proof of concept before the Skeleton phase on a test branch that is deleted, then the owner's run in Praxora's chat | Decided by the owner (§Stoa) |

## Where this skill goes (the owner's decision)

The phase numbers here are those after the renumbering of 2026-12-06.

The owner's run from Praxora needs the chat to write files with approved tools (from `v0.7.0`, when Stable is
the daily tool) and the pipeline in Stoa (`praxora pipeline install`, v0.13), so it starts once v0.13 is
released. It must end, with Stoa's first phase shipped from the application, before v0.14's owner trial,
whose DoD opens the documents of a Stoa phase; v0.15, v0.16 and v0's success criterion need Stoa's decisions
and roadmap too.

A skill in Praxora's `.claude/skills/` is not loaded by a chat on Stoa: until the plugin of v1.3, a run of
the skill on Stoa needs the skills installed in Stoa ([pipeline-install.md](pipeline-install.md)).

| # | Option | Where | For | Against |
|---|---|---|---|---|
| 1 | A | A task of v0.13, whose DoD already runs a skill from the `/` list on Stoa | The owner's run uses the skill, and is that DoD's check | A delivery skill inside a chat phase; v0.13 ends just before v0.14 |
| 2 | B | A new phase at the end of v0, after `design-options` and after both runs | The skill is written from two runs, the proof of concept and the owner's run; it reads the method of `design-options` | The owner's run follows this document by hand, without the skill |
| 3 | C | A task of v1.3, "The plugin" | The skill reaches Stoa through the plugin, with no copy | After v0; the owner's run is by hand, as in B |

**Decided by the owner, 2026-12-06 (D-040): B, a phase of its own, v0.20,** after `design-options` (v0.19), with its
part of the Spec panel. The proof of concept tries the procedure, the owner's run from Praxora tries it again
inside the application, and the skill is written from both design documents. The owner tries the skill on a
Stoa branch made from the commit that holds only the concept, where the specification, and from it the code,
are generated from scratch; the branch is deleted after the trial.

## Open questions

- [x] Should the run's design document go in the implementation folder, or into a folder of its own?
  **Decided (2026-12-06, D-037): the implementation folder**, as for `design-options`.
- [x] Does v4.4 extend this skill, or replace it with the intake in Praxora's chat? **Decided (2026-12-06, D-041):
  v4.4 extends it.** The steps stay; the answers and the approvals become `decision.*` events, and the
  approval gate holds the first phase (§Records).
- [x] The method shared with `design-options`: one file that both skills read, or a copy in each? **Decided
  (2026-12-06, D-042): one file** that both skills read.
