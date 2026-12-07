# Feature: the `design-options` skill

**Status:** approved, 2026-12-06: the owner placed it in a phase of its own, ROADMAP §v0.19, with its part of
the Spec panel (§Where this skill goes). Proposed 2026-12-05; revised 2026-12-06 so that a new feature ends in
the roadmap (§Placement of a new feature), and to read the bug logs, the decision log's records and the
guide's **Writing a version** section.

**Source.** Steps 2–4 of Anthropic's `feature-dev` plugin, applied to the specification instead of the code:
explore with several agents, ask the open questions, have two or three architects with different priorities
propose designs, compare them, and let the owner choose. The comparison follows the options table of
`engineering:architecture`. Both are described in
[docs/ANTHROPIC-ENGINEERING-SKILLS.md](../../docs/ANTHROPIC-ENGINEERING-SKILLS.md) §1 and §4.

## Goal

A delivery skill that turns one design question into two or three worked options, a comparison, a
recommendation and the owner's recorded choice, and writes the chosen design into the specification. For a
new feature it also places the feature in the roadmap, where the pipeline builds it. It writes no code.

## Why

- **A feature reaches the pipeline only through the roadmap.** `test-plan` and `generate-issues` read a
  phase's section in the roadmap and nothing else. A feature described anywhere else is never built.
- **Phases are written in full by hand.** The roadmap keeps each phase of v1–v7 as an outline line until it
  is written in full (Goal, Tasks, DoD, Tests) before its version starts. No skill does that writing. It
  happens in a conversation, and the options that were weighed are not kept.
- **Open questions are decided by hand.** The vision and the architecture carry open questions. Each is
  decided in a conversation, and only the result reaches the specification.
- **Every decision is a record with an author** (VISION §Principles). A design chosen inside a conversation
  has no record of what else was considered or who chose.
- **One drafting agent anchors on its first idea.** Architects that start from the same brief, each with a
  different priority, produce designs that differ, and the comparison shows what each one costs.

## What it is not

- **Not a code tool.** It implements nothing; `generate-issues` and `execute-issues` build what it designs.
- **Not `feature-dev`.** It has no implementation step and no review step. Its output is specification text
  and a decision.
- **Not the spec agent's intake** (ARCHITECTURE §Specification flow, v4.4). The intake writes a new
  project's specification from the owner's idea, one topic at a time. This skill changes an existing
  specification at one target: a phase, a feature or a question.
- **Not for a new project.** A concept becomes a specification with `spec-from-concept`
  ([spec-from-concept.md](spec-from-concept.md)), which uses this skill's method in its architecture step.

## Usage

```
/design-options vA.B                        # write phase vA.B in full from its outline line
/design-options feature <name> "<idea>"     # design a new feature and place it in the roadmap
/design-options question D-###              # decide one open record of the decision log
/design-options question "<text>"           # open a record for the question, then decide it
```

- `<name>`: a short kebab-case name for the feature. It names the design document and, when one is
  written, the feature document.
- `--architects 2|3`: the number of architects; 3 by default.
- From the Spec panel (v0.19), **Design options** with its target sends the same command to the chat (UX.md
  UC-37).
- `--priorities "<a>; <b>; <c>"`: replaces the default priorities (Step 3).

| # | Target | Starts from | Ends in |
|---|---|---|---|
| 1 | A phase | Its outline line in the roadmap | The phase's section, written in full |
| 2 | A feature | The owner's idea | A roadmap entry (§Placement of a new feature); a feature document only when §The feature document requires one |
| 3 | A question | An open record of the decision log (`D-###`), or a question that becomes one | The record answered in the decision log, the result in each place of the specification that names its id, and the mechanism in the architecture |

## The steps

Nothing but the decision log and the run's log is written before Step 5: the brief, the answers and the
options stay in the session until the design document records them, and the answers and the choice are
records of the decision log as they are made (§Records). Each step writes its start, its wait for the owner
and its end to the run monitor's log (CONTRACTS.md §The event log, a specification skill's run), so that the
Spec panel shows the run as it goes.

**Step 0. Read.**
- **Input:** the target and the flags; the configuration and the guide; the vision's principles and
  non-goals; the architecture with its contracts; the roadmap. By target:
  - a phase: its version's outline; the review documents and testing documents of the earlier phases; the
    open bugs of the bug logs (`vA.B-bugs.md` in the implementation folder) that the phase's scope covers;
    the open records of the decision log due at the phase or before it; and the guide's **Writing a
    version** section;
  - a feature: the owner's idea, the roadmap's Status table, the implementation folder and the screens
    document;
  - a question: its record in the decision log, or the text of a question that has none yet, and the places
    in the specification that name the record's id.
- **Does:** checks that the target may be changed; for the first phase of a version, checks that the steps
  the guide's **Writing a version** section takes at the boundary between two versions have run: a review of
  the whole tree dated after the last release (`branch-YYYY-MM-DD-code-review.md` in the implementation
  folder), and every finding still open sent to the owner as a record; for a feature, looks for a phase that
  already covers the idea; for a question that has no record, opens one; collects what the specification
  already says about the target.
- **Output:** the brief: the target, what the specification says about it, the principles and non-goals that
  bear on it, and for a feature the phases it can still go into (§Placement of a new feature). Or a stop with
  its reason: the target is a released phase, a phase in progress or a frozen document, a phase already
  covers the idea (the phase is named), or the boundary steps of the version have not run (each is named).

**Step 1. Explore.**
- **Input:** the brief and the repository.
- **Does:** starts two or three read-only subagents at once, each on one aspect:
  - the code the target touches;
  - the specification and the contracts the target touches;
  - the review documents, the testing documents and the bug logs.

  Each returns at most ten key files with the reason for each. The session then reads those files itself
  and compares the specification with the code. Where they differ, the code wins (ARCHITECTURE
  §Specification flow, step 8).
- **Output:** the key files with their reasons, read by the session; the list of differences between the
  specification and the code; a short summary of both, shown to the owner.

**Step 2. Questions.**
- **Input:** the brief, the key files and the differences.
- **Does:** lists what the specification leaves open: the scope's edges, error handling, the contracts and
  routes touched, what later versions will need; for a feature, also before which phase the owner needs it.
  Shows them as one numbered list and waits for the owner. If the owner answers "your call", gives its
  recommendation and waits for an explicit yes.
- **Output:** one answer per question, each with its author and date (§Records).

**Step 3. Options.**
- **Input:** the brief, the answers, the key files, the principles, the non-goals and the guide's **Design**
  section, and for a phase the guide's **Writing a version** section, the same for every architect; and one
  priority per architect:
  - **the smallest change:** the least new mechanism, the most reuse of what exists;
  - **the clean design:** the shape the later versions need (ARCHITECTURE §Target design), even if it is
    larger now;
  - **the balance** between the two.
- **Does:** starts the architects at once. They are fresh subagents, not forks, so that they do not share
  the session's own idea, and they have read-only tools. Each designs one option for its priority. For a
  phase or a feature, the session runs the dependency check (§The dependency check) on each option's
  roadmap lines. It drops an option that fails a gate (§Criteria) and keeps the reason.
- **Output:** two or three options. Each has:
  - the design, and the files it changes;
  - by target: a phase's Tasks, DoD and Tests, with the answers to the questions of the guide's **Writing a
    version** section for each new component the phase brings (failure and recovery, deploy and undo, state
    and restart, concurrency, limits, access, contracts, the owner's checks, decisions); a feature's
    placement (§Placement of a new feature) and the lines it adds to the roadmap (Tasks, DoD, Tests); a
    question's decision and the mechanism it adds to the architecture;
  - the facts for each criterion of §Criteria: what it leaves outside the code; the contracts, routes,
    sockets, writes, git operations and dependencies it adds or changes; its DoD items, automated or left to
    the owner; the assumptions it did not check; the rework it needs in later versions; its issues with their
    sizes; when it is built and the steps it adds for the owner;
  - the principles or non-goals it strains;
  - for a phase or a feature: its dependency table (§The dependency check).

  Also the dropped options, each with the gate it fails.

**Step 4. Compare.**
- **Input:** the options from Step 3; the thresholds and the order of the criteria from the guide's
  **Design** section.
- **Does:** checks each option's facts against the files and marks what it could not check "unverified".
  Rates every option on the seven criteria of §Criteria and builds one table: a row per option, a column per
  criterion, each cell with its level, its fact and its evidence. For a feature, two more columns: the
  placement, and when the pipeline builds it. Applies the decision rule (§Criteria), writes the
  recommendation, shows the table and the recommendation, and waits for the owner.
- **Output:** the comparison, the recommendation and the owner's choice: one option, and for a feature its
  placement, or a combination the owner names explicitly. The choice is recorded with its author and date.

**Step 5. Write.**
- **Input:** the choice, and everything the earlier steps produced: the brief, the differences, the
  questions and answers, the options, the comparison and the recommendation.
- **Does:**
  - writes the design document, `<topic>-design.md` in the implementation folder: `vA.B-design.md` for a
    phase, `<name>-design.md` for a feature, `D-###-design.md` for a question. It holds all the inputs
    above, the choice with who made it and when, and the ids of the decision log's records;
  - runs the dependency check again on the chosen option against the roadmap as it is now, since the
    roadmap may have changed since Step 3. The roadmap is changed only when no violation is left, or the owner
    accepts one explicitly;
  - changes the specification, by target:
    - a phase: its section in the roadmap, written in full (Goal, Tasks, DoD, Tests, a "Depends on" line),
      Status unchanged; and the version's section of the architecture's target design, as the guide's
      **Writing a version** section requires;
    - a feature: the roadmap entry its placement names (§Placement of a new feature), with the "Depends on"
      lines it changes; the screens document
      when it adds or changes a screen; the architecture when it adds a mechanism; the feature document only
      when §The feature document requires one, linked from the roadmap entry;
    - a question: the result in each place of the specification that names the record's id (the record
      itself was answered in Step 4), and the mechanism in the architecture;
  - writes a contract that the chosen design changes as a Task of the phase ("the contract X becomes …"),
    not into the contracts document. The issue that builds it changes the architecture, the contracts
    document and the test that pins it in one commit (CLAUDE.md, §Contracts);
  - checks that no file under `sources` changed, runs the gates, shows the owner the diff, and commits once
    the owner confirms.
- **Output:** the design document; the changed specification files; one commit, `docs: <topic> design`,
  pushed if a remote exists.

**Step 6. Report.**
- **Input:** the choice, the commit and the files changed.
- **Does:** writes the report in the chat. It changes no file.
- **Output:** the choice, the files changed, the commit, and what comes next:
  - a phase: `test-plan vA.B`;
  - a feature: the phase that holds it, and that `ship-phase vA.B` builds it only after every earlier phase
    that is not yet released;
  - a question: the phase the decision changes, if any.

## Criteria

Step 4 rates every option the same way: the gates first, then seven criteria, then one decision rule. The
criteria, their scale and the rule are in the skill and hold for any project. The thresholds of each level
and the order of the criteria are project values, in the guide's **Design** section; the values below are
Praxora's.

### Gates

An option that fails a gate is dropped in Step 3 and listed with the gate it fails. It is not rated.

1. **Principles and non-goals.** It breaks no principle of the vision and builds nothing a non-goal excludes.
2. **Security.** It weakens none of the guide's **Security** invariants.
3. **Free gates.** Every automated test it needs runs with no network and no paid call; what cannot run that
   way is an owner check.
4. **The owner's constraints from Step 2.** A feature the owner needs before a given phase is built at or
   before that phase.
5. **Dependencies.** For a phase or a feature, the dependency check finds no violation in the option's roadmap
   lines (§The dependency check).

### The seven criteria

Each criterion is a cost, rated Low, Medium or High. Each cell of the table holds the level, the fact behind
it and its evidence: a file, a contract, a route, a phase or a principle. A fact the session could not check
against the files is marked "unverified" and counts under Unknowns. A criterion that does not apply to the
target (the size of a question that needs no build) is "n/a" and counts as Low.

| # | Criterion | The question it answers | Measured by | Low | Medium | High |
|---|---|---|---|---|---|---|
| 1 | Reversibility | What it costs to undo if the choice is wrong | What the option leaves outside the code | Code only | A new file format or configuration key that a later change must migrate | Data written into the owner's projects, or a format that other programs read |
| 2 | Contracts and access | What it adds that other parts depend on | The contracts it adds or changes (ARCHITECTURE §Contracts); new routes, sockets, writes and git operations; new dependencies, vendored ones included | None | Additive: a new route, message or field that nothing reads yet, or a new dependency | An existing contract changes shape, or a new write or git operation (a new access-table row) |
| 3 | Verification | What it costs to prove that it works, at every phase | The DoD items pinned by an automated test against those left to the owner; whether the existing fakes cover it | Every item automated with the existing fakes | A fake to extend (a new SDK script, a new fixture), or one new owner check | Two or more new owner checks, or behaviour that only a real Claude session shows |
| 4 | Unknowns | What may turn out false during the build | The assumptions not checked against the code or the documentation: the SDK's behaviour, a library's, the platform's | None | Each one can be checked before the phase starts, in the documentation or a short spike | One can only be learnt during the build |
| 5 | Later versions | What it costs later | The rework the target design (ARCHITECTURE §Target design) needs, with the version named | None | An adaptation in a named version | A rewrite in a named version |
| 6 | Size | What it costs to build now | Its issues, sized as `generate-issues` sizes them (S, M, L) | Two issues or fewer, none L | Fits one phase | Needs more than one phase, or two L issues or more |
| 7 | The owner's time | When the owner gets the result, and what it costs in daily use | The phase that builds it (§Placement of a new feature); the steps the owner takes on each use (the screens document) | Built in the next phase; no new step | Built later in the current version, or one new step | Built in a later version, or a new step on every use |

### The decision rule

1. An option that is no worse than every other option on all seven criteria is recommended.
2. Otherwise, the option with the fewest High cells is recommended.
3. On a tie, the criteria are taken in the guide's order, and the first criterion where the options differ
   decides.
4. The recommendation names the criterion that decided it and what each other option does better.

There is no summed score: the criteria are in different units, and a weighted sum would hide the trade-off
the owner chooses between. The recommendation does not choose for the owner (§Rules).

**Praxora's order of the criteria** (the guide's **Design** section):
1. reversibility: data in the owner's projects and a published file format cost the most to correct;
2. contracts and access: each change updates the architecture, the contracts document, the access table and
   their tests, and widens what the security invariants guard;
3. verification: an owner check costs the owner's time at every trial;
4. unknowns;
5. later versions;
6. size;
7. the owner's time. When the owner needs a result by a given phase, that is Gate 4, not this criterion.

## Placement of a new feature

The pipeline builds the phases in roadmap order, one at a time, and `ship-phase` adds every earlier
unreleased phase to its plan. Where a feature is placed therefore decides when it is built.

| # | Placement | When it fits | What is written | When it is built |
|---|---|---|---|---|
| 1 | A task of a phase that has not started | The phase's goal covers the feature | Lines in the phase's Tasks, DoD and Tests. A new route or write adds its access-table row as a Task line | With that phase |
| 2 | A new phase at the end of a version that is not released | The feature has a goal of its own | A `### vA.B` section written in full (Goal, Tasks, DoD, Tests, Status) and its row in the Status table | After every earlier phase |
| 3 | A version whose phases are still outline lines | The feature is not needed before that version | An outline line (a new one, or added to an existing one) and an item in the version's list of what it delivers, each linking the feature document | After that version's phases are written in full (`/design-options vA.B`) |

Every placement passes the dependency check: the phase that holds the feature comes after every phase that
delivers what the feature needs, and no later phase loses something it needs.

Never:
- a released phase;
- a phase in progress (it has a testing document or an issues file in the implementation folder): its test
  plan and its issues would no longer match its section.

A new phase between two phases that have not started renumbers every later phase. The skill offers it only as
an option for the owner to choose, because the numbers are in documents, issue labels and the trial's
configuration. If the owner chooses it, the roadmap's Status records the renumbering, as it did on
2026-12-06, when the decision log became v0.3.

If the owner needs the feature before a given phase, only a task of a phase that has not started, at or
before that phase, meets the need. When no such phase exists, the skill says so and the owner decides.

## The dependency check

Every change to the roadmap starts with this check: a phase written in full, a feature placed, a phase
renumbered or moved. `spec-from-concept` runs the same check before it writes a new roadmap
([spec-from-concept.md](spec-from-concept.md)), and from v4.4 a change proposal to the roadmap runs it too.

- **Input:** the roadmap with its "Depends on" lines; the architecture's components and contracts; the use
  cases with their versions; the implementation folder (which phases are released or in progress); the change
  to be made.
- **Does:**
  - for each phase, lists what it needs (components, contracts, routes, data, use cases, tools) and the phase
    that delivers each one. A phase's needs are read from its Tasks, DoD and Tests, and its "Depends on"
    line where it has one;
  - finds the violations:
    - a need delivered by a later phase, or by none;
    - a cycle;
    - a phase that the change would leave without something it needs;
    - a "Depends on" line that names a phase the phase does not need, or misses one it does;
    - a change to a released phase or a phase in progress;
  - for the change, lists the phases it touches and every phase that depends on them.
- **Output:** the dependency table (phase, needs, delivered by); the violations, each with a recommended fix
  (move a task, split a phase, add a task, choose another placement) in a decision table; the "Depends on"
  line of each phase the change touches. The table goes into the design document.

The roadmap gets a "Depends on" line per phase as phases are written in full or changed; a phase written
before this check has none until a change touches it. The roadmap's format lets a phase hold lines the
execution tracker does not read (CONTRACTS.md §The roadmap format), so the line breaks no parser.

## The feature document

A feature document (in the configuration's `spec.features` folder) is written only when:
- the design needs more than lines in a phase's section: steps, formats or records of its own; or
- the feature is placed in a version whose phases are still outline lines: the document keeps the chosen
  design until the phase is written in full.

Otherwise the roadmap entry is the feature's whole specification, and the design document keeps the options.
This document is a feature document under the first rule: the skill's steps and records do not fit a phase's
section.

## Records

| # | When | Where the answers and the choice are recorded |
|---|---|---|
| 1 | In every run | Each question the owner answers, and the choice, as a record of the decision log through the `decision` skill; a question left open is an open record due at the phase that needs it, so `generate-issues` stops on it. The design document names the ids (`D-###`). |
| 2 | From v0.15, in a Praxora chat | The same records, raised through `request_decision` with the recommended option, so that they reach the Decisions panel and, from v0.19, the Spec panel with the comparison as `detail`; a choice the skill makes itself (a file name, an order) through `record_decision` |
| 3 | From v4.4 | The same records as `decision.*` events. The change to the specification is a change proposal with its diff, the comparison as its reason and a status; it is written only when the owner approves it. |

## Configuration and guide

- **`spec.features`** in the pipeline configuration: the feature documents' folder, `specification/features/`
  in this repository. This changes the configuration's contract: CONTRACTS.md §The pipeline configuration and
  the `KEYS` of `tests/contract/test_pipeline_config.py`, in the same commit.
- **A guide section, Design:** the project's rules for every option and its values for the criteria. For
  Praxora:
  - an option states how it keeps the guide's **Security** invariants; whether it adds a route, a socket, a
    write or a git operation, and so changes the access table; which test layer pins it (TESTING.md); and
    that the window still holds no logic;
  - the thresholds of each criterion's levels and the order of the criteria (§Criteria).

  The section is added to `GUIDE_SECTIONS` in the same test.
- **The skill file** reads `.claude/pipeline/config.yaml` and names no project value, as
  `test_every_skill_reads_the_configuration` and `test_no_skill_names_a_project_value` require. It says "the
  roadmap", "the architecture", "the vision" and "the screens document", never their file names.

## Rules

- Writes no code, no tests and nothing under the configuration's `sources`.
- Never chooses for the owner, and never answers a record of the decision log without the owner's answer.
- Never edits a frozen document, or the section of a released phase or a phase in progress.
- Never places a feature in a released phase or a phase in progress, and renumbers phases only when the
  owner chooses it.
- Never changes the roadmap before the dependency check, or with a violation the owner has not accepted.
- Three architects at most, each a fresh subagent with read-only tools.
- English only, in the project's style: literal sentences, no metaphors.

## Tasks, DoD and Tests

In the roadmap: ROADMAP §v0.19 holds the skill's Tasks, DoD and Tests, the Spec panel's part for it, and the
events its run writes.

## Where this skill goes (the owner's decision)

The two options follow §Placement of a new feature. The phase numbers are those after the renumbering of
2026-12-06.

| # | Option | Where | For | Against |
|---|---|---|---|---|
| 1 | A | A task of v1.3, "The plugin": v1's phases are still outline lines (the third placement), so v1.3's outline line links this document | No change to v0's scope | v1's own phases are written in full before v1 starts, so without the skill |
| 2 | B | A new phase at the end of v0 (the second placement), whose section links this document | v1 is the first version written with the skill, and the skill is in the plugin from v1.3 | Adds a phase to v0; it is built after v0.18 |

**Decided by the owner, 2026-12-06 (D-034): B, a phase of its own, v0.19,** with its part of the Spec panel. The
first real use of the skill is writing v1's phases in full, which happens at the end of v0; under A, that
first use would be lost.

## Open questions

- [x] Should `ship-phase` stop on a phase that is still an outline line, and name `/design-options vA.B` in
  its message? **Decided (2026-12-06, D-035): it already stops**, and sends the reader to the guide's **Writing a
  version** section; once this skill exists, that section names it, and no skill changes.
- [x] Should the architects run on a cheaper model than the session? **Decided (2026-12-06, D-036): the session's
  model.** VISION records no cost limit (decided 2026-12-04, D-005).
- [x] Should the design document of a question or a feature go into the implementation folder, or into a
  folder of its own? **Decided (2026-12-06, D-037): the implementation folder**, which already holds documents of no
  single phase: the review of the whole tree (`branch-YYYY-MM-DD-code-review.md`) and the bug logs.
- [ ] Is this skill the way v4.4's change proposals are written, once the specification is approved? To
  decide when v4.4 is written in full. Open: D-051, due v4.4.
