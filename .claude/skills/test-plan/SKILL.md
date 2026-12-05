---
name: test-plan
description: Write the Test plan section of a phase's testing document (specification/implementation/vA.B-testing.md) before its issues are generated - every DoD item and every Tests line of the ROADMAP phase mapped to an automated test (layer, file, name, fixtures) or to a Manual (owner) check, as TESTING.md defines. generate-issues then gives each issue its tests from the plan.
---

# Skill: Test Plan

Plan how a phase is tested **before** its issues exist. Every DoD item and every Tests line of the ROADMAP
phase becomes one row of the plan:
- an automated test, with its layer, its file and name, and its fixtures;
- or a Manual (owner) check, which becomes a numbered item of the owner's trial.

The plan is the **Test plan** section of `specification/implementation/vA.B-testing.md`, in the structure
[TESTING.md](../../../specification/TESTING.md) §The per-phase testing document gives it.
`/generate-issues` reads it and gives each issue its tests; `/test-audit` checks the result against it.

## Usage

```
/test-plan <phase>
```

- `/test-plan v0.4`: plan the tests of phase v0.4 (Skeleton).

Under `/ship-phase` it runs before `/generate-issues` for each phase from v0.3 on.

## Instructions

### Step 0: Read the inputs

1. **The phase.** Normalize the argument to `vA.B`. It must be a `### vA.B` heading in
   [ROADMAP.md](../../../specification/ROADMAP.md) with Goal, Tasks, DoD and Tests. A phase that is only an
   outline line is not written yet: say so and stop.
2. **What to test:**
   - ROADMAP.md §vA.B: its Tasks, its DoD (the **Manual (owner)** items included) and its Tests line;
   - the contracts the phase adds or changes, in [ARCHITECTURE.md](../../../specification/ARCHITECTURE.md)
     §Contracts and [CONTRACTS.md](../../../specification/CONTRACTS.md);
   - the access table rows whose phase is vA.B, in [ACCESS.md](../../../specification/ACCESS.md);
   - for the page, the use cases and states the phase builds, in [UX.md](../../../specification/UX.md).
3. **How to test:** [TESTING.md](../../../specification/TESTING.md): the layers, the fakes, the shared
   fixtures, the layout and names, and the page rules.
4. **What exists:** the real `tests/` folder, `tests/conftest.py` and every folder's `conftest.py` (the fixtures
   and their signatures), and `pyproject.toml`. The earlier phases' testing documents and code reviews, for
   the conventions in use and the findings deferred to this phase (their **Architecture impact** notes and
   `DEFER → vA.B` rows).
5. **An existing plan.** If `vA.B-testing.md` already has a Test plan section, show it and ask whether to
   replace it or keep it. Never overwrite it silently. The other sections are never touched.

### Step 1: List the items

Make one item per thing to verify, in this order, and keep the ROADMAP's wording:

1. Each DoD item. An item marked **Manual (owner)** is an owner item; an automated DoD item (the gates, a
   check that the server refuses something) is a test item.
2. Each test named in the Tests line: split the line at its commas and semicolons, one item per test.
3. Each contract the phase adds or changes, and each access table row of the phase, if no item above covers
   it: one contract item each.
4. Each finding deferred to this phase by an earlier review (`DEFER → vA.B`): one item each, so its fix gets
   its test.
5. For a phase that builds page behaviour: each use case step and each state UX.md gives the phase, if no item
   above covers it: one page item each.

### Step 2: Map each item

For each test item, choose:

- **Layer:** unit, contract, integration or page, by TESTING.md §The layers. Prefer the lowest layer that
  can show the behaviour: unit before integration, integration before page.
- **Test:** `tests/<folder>/test_<module>.py::test_<behaviour>`, by TESTING.md §Where tests live. The name
  says the behaviour: `test_a_url_that_is_not_githubs_is_refused`.
- **Fixtures:** the existing fixtures by name. A fixture the phase needs and does not have is listed under
  **New fixtures** with what it gives and which `conftest.py` it goes in, by TESTING.md's rule for adding
  one.
- **What is faked:** only what TESTING.md §What is faked allows: the Agent SDK, GitHub and the clock. Never git,
  the file system, the PTY or the browser.

For each owner item: layer `owner`, test `trial check N`, numbered in DoD order. Add a read-only check Claude
can run from the terminal, if there is one: a port or process left behind, a file present, `git worktree list`.

An item that cannot be tested without the network, a paid API or a real Claude session is an owner item; say
why in the row.

### Step 3: Write the plan

1. Create `specification/implementation/vA.B-testing.md` if it does not exist, with the title line and the
   strategy link of TESTING.md's structure. Write only the **Test plan** section, after the title or in place
   of the old one:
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
- **No network, no paid API, no real SDK** in a planned automated test (TESTING.md §Principles).
- **The lowest layer that shows the behaviour.** A page test only for what only the browser can show.
- **Ask before replacing** an existing plan.
