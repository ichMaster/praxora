---
name: generate-issues
description: Decompose one roadmap phase (vA.B) into a dependency-ordered issues file (vA.B-issues.md in the implementation folder), grounded in the real current code. The output feeds /upload-issues, then /execute-issues. Paths, the issue prefix and the areas come from .claude/pipeline/config.yaml. Use it for requests such as "generate the issues for vA.B", "break phase vA.B into issues", "decompose vA.B".
---

# Skill: Generate Phase Issues

Decompose one roadmap **phase** (`vA.B`) into a small, dependency-ordered **issues file**,
`vA.B-issues.md` in the implementation folder. The file is the input to `/upload-issues` →
`/execute-issues`. The pipeline runs through GitHub only.

## Configuration

Read `.claude/pipeline/config.yaml` before anything else. This skill names no project, path or prefix:

| Here | In the configuration |
|---|---|
| `{prefix}` | `issues.prefix`: issue ids are `{prefix}-###` |
| `{impl}` | `spec.implementation`, the folder of the per-phase documents |
| the areas | the keys of `issues.areas`, each with what it covers |
| the roadmap, the vision, the architecture | `spec.roadmap`, `spec.vision`, `spec.architecture` |
| the contracts, the access table, the UX, the design | `spec.contracts`, `spec.access`, `spec.ux`, `spec.design` |
| the testing strategy | `spec.testing` |
| the bug logs | every `vA.B-bugs.md` in the folder `spec.implementation` |
| the frozen folders | `spec.frozen`: never read as a source of truth |
| the real code | `sources` |
| the phases with a test plan | `ship_phase_steps.test_plan_before_issues`: `enabled`: `true`, every phase; `false`, none |
| the run's preset | `--preset <name>`, which `ship-phase` passes from its run: each value of `ship_phase_presets.<name>` replaces the same value of `ship_phase_steps` or `execute_issues` for this call, and the rest keep the configuration's; without it, the configuration's own |
| the decisions | the `decision` skill, over `decisions.log` |
| `{emit}` | `runs.emit`: the command that appends one event to the active run's log |

The guide (`project.guide`), section **Decompose**, has the project's own rules for splitting a phase: its
gate issues, its pure decision logic, its owner-run steps and its fences. Section **Tests** has its test rules,
and **Decisions** which answers of the owner are records.

## Usage

```
/generate-issues <phase> [--preset <name>]
```

- `/generate-issues vA.B`, or a bare `A.B`: roadmap phase vA.B → `{impl}vA.B-issues.md`.
- `--preset <name>`: read the settings with that preset of `ship_phase_presets` applied; `ship-phase` passes
  its run's.

One file per phase. Issue ids (`{prefix}-###`) are **globally sequential** across phase files **and across
regeneration runs**. Never reset them.

## Instructions

### Step 0: Read inputs

1. Normalize the argument to `vA.B` and check it exists as a `### vA.B` heading in the roadmap. For anything
   else, name it and ask. A phase that appears only in a version's outline (a `- vA.B — …` line, not a
   `### vA.B` heading with Goal, Tasks, DoD and Tests) is not written yet: say so and stop. The guide's
   **Writing a version** section says what writing it answers.
   **Then, before anything else, the decisions due:** run `/decision due vA.B`. While it lists an open
   decision due at the phase or before it, do not start the phase: show the owner the records, with their
   options and recommendations, and wait until each is answered (`/decision answer`). An answer that changes
   the phase's scope is read before the roadmap below.
2. Read the roadmap §`vA.B`: the phase's **Goal**, description, **Tasks**, **DoD** (including which items are
   **Manual (owner)**) and **Tests**, plus the version heading (`## vA`) it sits under and that version's
   **Out of scope** list.
3. Read the architecture for the mechanisms and **Contracts** the phase touches, and the vision for the
   principles and **non-goals**. Read the contracts document for the shapes the phase touches, and the access
   table. For any user-interface work, read the UX document and the design handoff. For the tests, read the
   testing strategy and the **Test plan** section of `{impl}vA.B-testing.md`, written by `/test-plan` (for the
   phases `ship_phase_steps.test_plan_before_issues` turns it on for, after the run's preset). If the plan is
   missing for such a phase, stop and ask for `/test-plan vA.B` first. A phase it is off for has no plan: each
   issue's tests come from the roadmap §vA.B's DoD and Tests line directly. The scope fence is the phase
   itself, the version's out-of-scope list and the non-goals: never pull a later phase's work in early, and
   never add what no phase asks for.
4. Read `CLAUDE.md` for the rules that are easy to break, and the guide's **Decompose** and **Tests**
   sections. The frozen folders are never a source of truth.
5. **Find the next free `{prefix}-###` id. Never restart the numbering.** Check both sources and continue
   from the higher:

   ```bash
   # (a) GitHub: survives a wiped working tree (skip if the repo has no remote)
   gh issue list --state all --limit 1000 --json title \
     --jq '.[].title | capture("{prefix}-(?<n>[0-9]+)").n' 2>/dev/null | sort -n | tail -1

   # (b) local issues files: covers ids drafted but not uploaded
   grep -rhoE '{prefix}-[0-9]+' --include='*-issues.md' {impl} 2>/dev/null \
     | grep -oE '[0-9]+' | sed 's/^0*//' | sort -n | tail -1
   ```

   Pass the directory with `--include`, not a `*-issues.md` glob. Under zsh an unmatched glob aborts the
   command before `2>/dev/null` applies, and `{impl}` may not exist yet.

   The next id is `max(a, b) + 1`, zero-padded to three digits. Start at `{prefix}-001` only if both sources
   come back empty. Say in the report which sources were checked: with no remote, or with `gh`
   unauthenticated, (b) alone governs.
6. If `{impl}vA.B-issues.md` already exists, ask whether to overwrite or append.

### Step 0.5: Reconcile with the real implementation

Ground the phase in what was actually built and fixed, not only in what the specification describes. Review
fixes and hardening in earlier phases may have moved the code away from the docs.

1. Read the **real current code** this phase builds on, the `sources`. Note what the guide's **Decompose**
   section says to note: the actual names, signatures and interfaces in use.
2. Read the earlier phases' `{impl}*-execution-report.md` and `*code-review*.md`, especially their
   **"Fixes applied"** and **"Architecture impact"** notes.
3. Read the bug logs, if any exist. Each open bug without an issue becomes an issue of this phase, unless its
   block carries it to a named later phase; the issue's acceptance criteria include a regression test that
   follows the bug's steps. Write the issue's id into the bug's block. No open bug is left without an issue or
   a phase.
4. Where the architecture or the roadmap is stale relative to a landed fix, the **code is ground truth** for
   this phase's issues. Note the drift, and put the architecture's correction into the issue that touches that
   contract.
5. For owner-run tasks (the guide's owner-run steps), ask the owner what is already done. A task that is
   already done becomes a verification-only issue, not new work.

### Step 1: Decompose the phase

Turn the phase's tasks into a small set of issues, typically **2–5**. An owner-run phase may be smaller. Don't
pad. Each issue is a coherent, independently verifiable slice:

- **Size** by complexity:
  - **S:** one function or file.
  - **M:** a feature across a few files.
  - **L:** a new component or a contract change.
- **Area:** one key of `issues.areas`, by what each one covers. The `ops` area is for steps the owner
  performs; its issue lists the owner's checks as **Manual (owner):** items.
- **Dependencies are the execution plan.** `execute-issues` runs every issue whose dependencies are done at
  the same time, each in its own worktree, and merges them one at a time. So declare every real dependency and
  no false one: an issue that uses a function, route, fixture or file another issue adds depends on it, and
  two issues that change the same file either depend on each other or become one issue. Name each issue's
  files on its **Files** line. A dependency on an `ops` issue is real only when the work needs what the owner
  produces; `execute-issues` agrees each one with the owner before its first wave.
- **Order by dependency.** The first issue is usually the gate that everything builds on (the guide names the
  project's).
- **Tests in every code issue.** Keep decision logic pure so it can be unit-tested with plain data (the guide
  lists the project's). What the testing strategy fakes is faked, and no test touches the network or a paid
  API.
- **Tests from the plan** (when the phase has one). Each row of the Test plan goes to exactly one issue: the
  issue that builds what the row tests.
  - The issue's **Tests:** criterion names the rows by number, with their files and names, and its **Files**
    line includes the test files.
  - An owner row becomes a **Manual (owner):** criterion of its issue.
  - A new fixture goes to the first issue that needs it.
  - No row is left without an issue. A test the issue needs that the plan lacks is added to the issue, and
    named in the report so the plan can be updated.
- **Manual DoD checks** from the roadmap go into the acceptance criteria as **Manual (owner):** items. The
  executor cannot pass them on its own.
- **Contract changes:** a change to anything in the architecture's **§Contracts** carries the architecture
  update, the contracts document update and the test that pins it, in the **same** issue. The same holds for
  every rule of the guide's **Decompose** section that ties files together (the access table).
- **Owner-run (`ops`) issues:**
  - List the exact steps from the roadmap (where it is tried, what to try).
  - Mark which checks Claude can run read-only from the terminal (a port or process left behind, a file
    present).
  - Name any repo artifact the issue produces (e.g. a bug's block, or a decision record).
- **Stay within the phase:** the guide's fences, the version's out-of-scope list and the vision's non-goals.

### Step 2: Write the issues file

Write `{impl}vA.B-issues.md` in English. Use **exactly** this format, with the links made relative from the
issues file to the roadmap and the architecture:

````markdown
# vA.B — Issues

Issues for phase **vA.B — {title}** (version **vA — {version title}**), derived from the Tasks and DoD in
[the roadmap]({roadmap}) §vA.B and the contracts in [the architecture]({architecture}). This file
covers one phase; ids continue from the previous phase ({prefix}-{prev} → **{prefix}-{first}…{last}**).

{1–3 sentences: what the phase delivers, what it builds on, what it leaves for later phases.}

## Issues Summary Table

| # | ID | Title | Size | Area | Phase | Dependencies |
|---|----|-------|------|------|-------|--------------|
| 1 | {prefix}-{first} | {title} | M | {area} | vA.B | -- |
| 2 | {prefix}-{…} | {title} | S | {area} | vA.B | {prefix}-{first} |

**Size legend:** S = one function or file · M = a feature across a few files · L = a new component or a contract change

---

## Dependency Tree

```
{prefix}-{first} ({gate})
  |
  +-- {prefix}-{…} (…)
  |
  +-- {prefix}-{…} (…)  => {phase DoD}
```

**Waves** (computed from the Dependencies column; the issues of one wave change no file in common):
Wave 1: {prefix}-{first} · Wave 2: {prefix}-{…}, {prefix}-{…} · Wave 3: {prefix}-{…}.

---

## vA.B — {title}

### {prefix}-{id} — {Title}

**Description:**
{1–3 sentences.}

**Files:** {every file it creates or changes}

**What needs to be done:**
- {bullet}

**Dependencies:** {issue ids, or None}

**Expected result:**
{one sentence}

**Acceptance criteria:**
- [ ] {functional criterion}
- [ ] **Tests:** {plan rows #n, #m: {test file}::{test name}; what is faked}
- [ ] **Contract:** {contract + the test that pins it + the architecture and contracts updates} — *(only if a contract changes)*
- [ ] **Gates:** {which gates apply}
- [ ] **Manual (owner):** {DoD check from the roadmap §vA.B} — *(only where the DoD needs the running application or the trial project)*

---

{repeat the `### {prefix}-{id} …` block per issue}

## vA.B scope notes

**Critical path:** {prefix}-{…} → … → {prefix}-{…}.
**Phase DoD (roadmap §vA.B):** {restate the DoD}.
**Contracts touched:** {contracts + their tests, or "none"}.
**Owner steps:** {the owner's trial and any other owner step, or "none"}.
**Not in this phase:** {nearby work that belongs to a later phase or to no phase}.
**Generated later:** `vA.B-github-report.md` (on upload), `vA.B-execution-report.md` (on execution).
````

### Step 3: Report

Show the user the file path, the issue count, the `{prefix}-###` range, the critical path, the waves, and
which id sources were checked. Suggest the next step:

```
/upload-issues @{impl}vA.B-issues.md
```

Do **not** create GitHub issues or commit here. This skill only writes the local file, so the user can
read and edit it first.

### Events

While a run is active (`ship-phase` starts it), the decomposition is one event in the run monitor's log (the
contracts document, `spec.contracts`, §The event log). Once the issues file is written:

```
{emit} phase.decomposed --emitter skill:generate-issues --scope version=vA,phase=vA.B --status ok \
  --data '{"issues": [{"id": "{prefix}-###", "size": "M", "wave": 1, "title": "…"}, …]}'
```

One entry per issue of the file: its id, its size, its wave from the **Waves** line, and its title. The command always exits 0, and with no active run it writes nothing; whatever it prints, the step
goes on; but a line it prints after `refused: ` names an event it did not write and why:
correct that event and send it once more. Each argument is quoted, and a `'` inside the single-quoted JSON is written `'\''`.

## Important Rules

- **One file per phase**, `{impl}vA.B-issues.md`.
- **Ids are globally sequential** (`{prefix}-###`) across phase files and regeneration runs. Resolve the next
  id as `max(GitHub, local issues files) + 1`.
- **Tests in every code issue**, with what the testing strategy fakes faked. Manual DoD checks are labeled
  **Manual (owner):**.
- **Contract change = the architecture + the contracts document + the pinning test**, all in the same issue.
- **Stay within the phase**, outside the version's out-of-scope list and the vision's non-goals.
- **Dependencies are exact.** They decide which issues run at once; two issues that change the same file
  are never independent.
- **Honor the DoD.** Together, the issues must satisfy the phase DoD in the roadmap §vA.B.
- **Ask on ambiguity.** If a task is under-specified, ask before inventing scope. The owner's answer is a
  record (`/decision record`, with a `phase` link), committed at once, alone.
- **No phase with an open decision due.** `/decision due vA.B` comes first; the phase waits for its answers.
- **Don't touch GitHub.** `/upload-issues` does that.
