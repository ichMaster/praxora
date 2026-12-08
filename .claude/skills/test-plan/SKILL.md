---
name: test-plan
description: Write the Test plan section of a phase's testing document (vA.B-testing.md in the implementation folder) before its issues are generated - every DoD item and every Tests line of the roadmap phase mapped to an automated test (layer, file, name, fixtures) or to a Manual (owner) check, as the project's testing strategy defines. generate-issues then gives each issue its tests from the plan. Paths come from .claude/pipeline/config.yaml. Use it, rather than a general testing-strategy skill, for requests such as "test plan for vA.B", "how will vA.B be tested", "map the DoD of vA.B to tests".
---

# Skill: Test Plan

Plan how a phase is tested **before** its issues exist. Every DoD item and every Tests line of the roadmap
phase becomes one row of the plan:
- an automated test, with its layer, its file and name, and its fixtures;
- or a Manual (owner) check, which becomes a numbered item of the owner's trial.

The plan is the **Test plan** section of the phase's testing document, in the structure the testing strategy
gives it (§The per-phase testing document). `/generate-issues` reads it and gives each issue its tests;
`/test-audit` checks the result against it.

## Configuration

Read `.claude/pipeline/config.yaml` before anything else. This skill names no project path:

| Here | In the configuration |
|---|---|
| the roadmap | `spec.roadmap` |
| the architecture, the contracts, the access table, the UX | `spec.architecture`, `spec.contracts`, `spec.access`, `spec.ux` |
| the testing strategy | `spec.testing` |
| the testing document | `vA.B-testing.md` in the folder `spec.implementation` |
| the real code and tests | `sources` |

The guide (`project.guide`), section **Tests**, has the project's own test rules.

## Usage

```
/test-plan <phase>
```

- `/test-plan vA.B`: plan the tests of phase vA.B.

Under `/ship-phase` it runs before `/generate-issues` for each phase
`ship_phase_steps.test_plan_before_issues` turns it on for: its `enabled` (`true` or `false`) and an optional
`from_phase` (`vA.B`, the first phase it runs in).

## Instructions

### Step 0: Read the inputs

1. **The phase.** Normalize the argument to `vA.B`. It must be a `### vA.B` heading in the roadmap with Goal,
   Tasks, DoD and Tests. A phase that is only an outline line is not written yet: say so and stop (the guide's
   **Writing a version** section says what writing it answers).
2. **What to test:**
   - the roadmap §vA.B: its Tasks, its DoD (the **Manual (owner)** items included) and its Tests line;
   - the contracts the phase adds or changes, in the architecture's §Contracts and in the contracts document;
   - the access table rows whose phase is vA.B;
   - for the user interface, the use cases and states the phase builds, in the UX document.
3. **How to test:** the testing strategy: the layers, the fakes, the shared fixtures, the layout and names, and
   the user-interface rules.
4. **What exists:** the real test folder, every `conftest.py` or other fixture file in it (the fixtures and
   their signatures), and the build file. The earlier phases' testing documents and code reviews, for the
   conventions in use and the findings deferred to this phase (their **Architecture impact** notes and
   `DEFER → vA.B` rows).
5. **An existing plan.** If the testing document already has a Test plan section, show it and ask whether to
   replace it or keep it. Never overwrite it silently. The other sections are never touched.

### Step 1: List the items

Make one item per thing to verify, in this order, and keep the roadmap's wording:

1. Each DoD item. An item marked **Manual (owner)** is an owner item; an automated DoD item (the gates, a
   check that something is refused) is a test item.
2. Each test named in the Tests line: split the line at its commas and semicolons, one item per test.
3. Each contract the phase adds or changes, and each access table row of the phase, if no item above covers
   it: one contract item each.
4. Each finding deferred to this phase by an earlier review (`DEFER → vA.B`): one item each, so its fix gets
   its test.
5. For a phase that builds user-interface behaviour: each use case step and each state the UX document gives
   the phase, if no item above covers it: one interface item each.

### Step 2: Map each item

For each test item, choose:

- **Layer:** one of the testing strategy's layers. Prefer the lowest layer that can show the behaviour: a unit
  test before an integration test, an integration test before a browser test.
- **Test:** the file and the test name, by the strategy's layout and naming. The name says the behaviour:
  `test_an_empty_name_is_refused`.
- **Fixtures:** the existing fixtures by name. A fixture the phase needs and does not have is listed under
  **New fixtures** with what it gives and which fixture file it goes in, by the strategy's rule for adding one.
- **What is faked:** only what the strategy's list of fakes allows; everything else is real.

For each owner item: layer `owner`, test `trial check N`, numbered in DoD order. Add a read-only check Claude
can run from the terminal, if there is one: a port or process left behind, a file present, `git worktree list`.

An item that cannot be tested without the network, a paid API or a real external session is an owner item; say
why in the row.

### Step 3: Write the plan

1. Create the testing document if it does not exist, with the title line and the strategy link of the
   strategy's structure. Write only the **Test plan** section, after the title or in place of the old one:
   - the table `# | Source | Item | Layer | Test | Fixtures`, with Source `DoD`, `DoD (Manual)`, `Tests`,
     `Contract`, `Review` or `UX`;
   - **New fixtures**;
   - **Owner checks**: the numbered checklist the trial will run.
2. Rows are numbered once and never renumbered.
3. Check the plan against the phase:
   - every DoD item and every Tests item has a row;
   - every row has a test or an owner check;
   - no planned test name appears twice.
4. Commit `docs: vA.B test plan`, with the running model's `Co-Authored-By` trailer, and push.

### Step 4: Report

Report:
- the path;
- the counts by layer and the owner checks;
- the new fixtures;
- any item that had to become an owner check, and why.

Under `/ship-phase`, continue with `/generate-issues vA.B`.

## Important Rules

- **Every DoD item and every Tests item has a row.** Nothing in the phase is left without a test or an owner
  check.
- **Plan, don't write tests.** The tests are written by the issues that build the code.
- **Only the Test plan section.** The Owner trial and Audit sections belong to `owner-trial` and `test-audit`.
- **No network, no paid API, no real external session** in a planned automated test.
- **The lowest layer that shows the behaviour.** A browser test only for what only the browser can show.
- **Ask before replacing** an existing plan.
