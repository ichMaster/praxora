---
name: generate-issues
description: Decompose one ROADMAP phase (vA.B) into a dependency-ordered issues file at specification/implementation/vA.B-issues.md, grounded in the real current code. The output feeds /upload-issues, then /execute-issues.
---

# Skill: Generate Phase Issues

Decompose one ROADMAP **phase** (`vA.B`) into a small, dependency-ordered **issues file** at
`specification/implementation/vA.B-issues.md`. The file is the input to `/upload-issues` →
`/execute-issues`. The pipeline runs through GitHub only.

## Usage

```
/generate-issues <phase>
```

- `/generate-issues v0.5` or `/generate-issues 0.4`: ROADMAP phase **v0.5** (Chat: text only) →
  `specification/implementation/v0.5-issues.md`

One file per phase. Issue ids (`PRAX-###`) are **globally sequential** across phase files **and across
regeneration runs**. Never reset them.

## Instructions

### Step 0: Read inputs

1. Normalize the argument to `vA.B` and check it exists as a `### vA.B` heading in
   [specification/ROADMAP.md](../../../specification/ROADMAP.md). For anything else, name it and ask. A
   phase that appears only in a version's outline (a `- vA.B — …` line under v1–v7, not a `### vA.B`
   heading with Goal, Tasks, DoD and Tests) is not written yet: say so and stop.
2. Read ROADMAP.md §`vA.B`: the phase's **Goal**, description, **Tasks**, **DoD** (including which items are
   **Manual (owner)**) and **Tests**, plus the version heading (`## vA`) it sits under and that version's
   **Out of scope** list.
3. Read [specification/ARCHITECTURE.md](../../../specification/ARCHITECTURE.md) for the mechanisms and
   **Contracts** the phase touches, and [specification/VISION.md](../../../specification/VISION.md) for the
   principles and **non-goals**. Read [specification/CONTRACTS.md](../../../specification/CONTRACTS.md) for
   the shapes of the routes, messages and files the phase touches, and
   [specification/ACCESS.md](../../../specification/ACCESS.md) for the access table. For any work on the page,
   read [specification/UX.md](../../../specification/UX.md), what each screen shows and does, and the design
   handoff in `specification/design/` (from v0.1). For the tests, read `specification/TESTING.md` (from v0.2)
   and the **Test plan** section of `specification/implementation/vA.B-testing.md`, written by `/test-plan`
   (from v0.3). If the plan is missing for v0.3 or later, stop and ask for `/test-plan vA.B` first.
   The scope fence is the phase itself, the version's out-of-scope list and the non-goals: never pull a later
   phase's work in early, and never add what no phase asks for.
4. Read `CLAUDE.md` for the acceptance gates and the rules that are easy to break.
   (`specification/history/` is frozen — never read it as a source of truth.)
5. **Find the next free `PRAX-###` id. Never restart the numbering.** Check both sources and continue
   from the higher:

   ```bash
   # (a) GitHub: survives a wiped working tree (skip if the repo has no remote)
   gh issue list --state all --limit 1000 --json title \
     --jq '.[].title | capture("PRAX-(?<n>[0-9]+)").n' 2>/dev/null | sort -n | tail -1

   # (b) local issues files: covers ids drafted but not uploaded
   grep -rhoE 'PRAX-[0-9]+' --include='*-issues.md' specification/implementation/ 2>/dev/null \
     | grep -oE '[0-9]+' | sed 's/^0*//' | sort -n | tail -1
   ```

   Pass the directory with `--include`, not a `*-issues.md` glob. Under zsh an unmatched glob aborts the
   command before `2>/dev/null` applies, and `specification/implementation/` may not exist yet.

   The next id is `max(a, b) + 1`, zero-padded to three digits. Start at `PRAX-001` only if both sources
   come back empty. Say in the report which sources were checked: with no remote, or with `gh`
   unauthenticated, (b) alone governs.
6. If `specification/implementation/vA.B-issues.md` already exists, ask whether to overwrite or append.

### Step 0.5: Reconcile with the real implementation

Ground the phase in what was actually built and fixed, not only in what the specification describes. Review
fixes and hardening in earlier phases may have moved the code away from the docs.

1. Read the **real current code** this phase builds on: `app/` (`main.py`, `server/`, `web/`), `tracking/`,
   `tests/` and `pyproject.toml`. Note the actual module and function names, signatures, route paths, socket
   message fields and the Agent SDK options in use.
2. Read the earlier phases' `specification/implementation/*-execution-report.md` and `*code-review*.md`,
   especially their **"Fixes applied"** and **"Architecture impact"** notes.
3. Read `docs/FRICTION.md` if it exists. A line not yet marked that falls inside this phase's scope becomes
   an issue of this phase; mark the line with the issue's id. A line outside it is carried to the phase
   that owns it, or to `backlog`, and marked so. No line is left unmarked.
4. Where ARCHITECTURE.md or ROADMAP.md is stale relative to a landed fix, the **code is ground truth** for
   this phase's issues. Note the drift, and put the ARCHITECTURE.md correction into the issue that touches
   that contract.
5. For owner-run tasks (the mocks in Claude Design, a trial on Stoa), ask the owner what
   is already done. A task that is already done becomes a verification-only issue, not new work.

### Step 1: Decompose the phase

Turn the phase's tasks into a small set of issues, typically **2–5**. An owner-run phase may be smaller: v0.1
is the brief, the owner's mocks, their adoption and the static page generated from them. Don't pad. Each issue
is a coherent, independently verifiable slice:

- **Size** by complexity:
  - **S:** one function or file.
  - **M:** a feature across a few files.
  - **L:** a new component or a contract change.
- **Area**, one of:
  - `app`: `app/main.py` (the one process, the window, the shutdown).
  - `tracking`: `tracking/` (the run monitor, from v0.3), the hooks in `.claude/settings.json` and the
    emit steps in `.claude/skills/`.
  - `server`: `app/server/`.
  - `web`: `app/web/`, including the vendored libraries.
  - `config`: `pyproject.toml`, `.gitignore`, `.github/workflows/`.
  - `tests`.
  - `docs`: the `specification/` files, README.md, CLAUDE.md, `docs/`.
  - `ops`: steps the owner performs — the mocks in Claude Design, a trial of Dev on a Stoa trial
    branch.
    Its issue lists the owner's checks as **Manual (owner):** items.
- **Dependencies are the execution plan.** `execute-issues` runs every issue whose dependencies are done at
  the same time, each in its own worktree, and merges them one at a time. So declare every real dependency and
  no false one: an issue that uses a function, route, fixture or file another issue adds depends on it, and
  two issues that change the same file either depend on each other or become one issue. Name each issue's
  files on its **Files** line. A dependency on an `ops` issue is real only when the work needs what the owner
  produces (in v0.1, the adoption and the static page need the owner's mocks); `execute-issues` agrees each
  one with the owner before its first wave.
- **Order by dependency.** The first issue is usually the gate that everything builds on. In v0.2 that is
  `pyproject.toml` with the shared test fixtures; in v0.4 the one-process start and the launch token; in v0.5
  it is the chat session behind a fake SDK client.
- **Tests in every code issue.** Keep decision logic pure so it can be unit-tested with plain data: path
  resolution, ignore rules, git output parsing, the chat message mapping, the permission round-trip, the
  fuzzy file search, document grouping, decision records, the roadmap parser. The Agent SDK is faked, git
  runs against a temporary repository, and no test touches the network or a paid API.
- **Tests from the plan** (from v0.3). Each row of the Test plan goes to exactly one issue: the issue that
  builds what the row tests.
  - The issue's **Tests:** criterion names the rows by number, with their files and names, and its **Files**
    line includes the test files.
  - An owner row becomes a **Manual (owner):** criterion of its issue.
  - A new fixture goes to the first issue that needs it.
  - No row is left without an issue. A test the issue needs that the plan lacks is added to the issue, and
    named in the report so the plan can be updated.
- **Manual DoD checks** from ROADMAP.md go into the acceptance criteria as **Manual (owner):** items. The
  executor cannot pass them on its own.
- **Contract changes:** a change to anything in ARCHITECTURE.md **§Contracts** carries the ARCHITECTURE.md
  update, the CONTRACTS.md update and the test that pins it, in the **same** issue.
- **Access table:** an issue that adds a route or socket, or a new write or git operation, updates
  `specification/ACCESS.md`, `app/server/access.toml` and the test that pins them, in the **same** issue.
- **Owner-run (`ops`) issues:**
  - List the exact steps from ROADMAP.md (which Stoa trial branch, what to try).
  - Mark which checks Claude can run read-only from the terminal (a port or process left behind, a file
    present).
  - Name any repo artifact the issue produces (e.g. `docs/FRICTION.md` lines).
- **Stay within the phase.** No tool cards in v0.5, no git writes from the interface in any phase,
  nothing from v0's out-of-scope list or VISION.md's non-goals.

### Step 2: Write the issues file

Write `specification/implementation/vA.B-issues.md` in English. Use **exactly** this format:

````markdown
# vA.B — Issues

Issues for phase **vA.B — {title}** (version **vA — {version title}**), derived from the Tasks and DoD in
[ROADMAP.md](../ROADMAP.md) §vA.B and the contracts in [ARCHITECTURE.md](../ARCHITECTURE.md). This file
covers one phase; ids continue from the previous phase (PRAX-{prev} → **PRAX-{first}…{last}**).

{1–3 sentences: what the phase delivers, what it builds on, what it leaves for later phases.}

## Issues Summary Table

| # | ID | Title | Size | Area | Phase | Dependencies |
|---|----|-------|------|------|-------|--------------|
| 1 | PRAX-{first} | {title} | M | server | vA.B | -- |
| 2 | PRAX-{…} | {title} | S | web | vA.B | PRAX-{first} |

**Size legend:** S = one function or file · M = a feature across a few files · L = a new component or a contract change

---

## Dependency Tree

```
PRAX-{first} ({gate})
  |
  +-- PRAX-{…} (…)
  |
  +-- PRAX-{…} (…)  => {phase DoD}
```

**Waves** (computed from the Dependencies column; the issues of one wave change no file in common):
Wave 1: PRAX-{first} · Wave 2: PRAX-{…}, PRAX-{…} · Wave 3: PRAX-{…}.

---

## vA.B — {title}

### PRAX-{id} — {Title}

**Description:**
{1–3 sentences.}

**Files:** {every file it creates or changes}

**What needs to be done:**
- {bullet}

**Dependencies:** {PRAX ids, or None}

**Expected result:**
{one sentence}

**Acceptance criteria:**
- [ ] {functional criterion}
- [ ] **Tests:** {plan rows #n, #m: `tests/…::test_…`; the SDK faked, git on a temporary repository}
- [ ] **Contract:** {contract + the test that pins it + the ARCHITECTURE.md and CONTRACTS.md updates} — *(only if a contract changes)*
- [ ] **Gates:** {which of lint / tests apply}
- [ ] **Manual (owner):** {DoD check from ROADMAP.md §vA.B} — *(only where the DoD needs the running application or Stoa)*

---

{repeat the `### PRAX-{id} …` block per issue}

## vA.B scope notes

**Critical path:** PRAX-{…} → … → PRAX-{…}.
**Phase DoD (ROADMAP.md §vA.B):** {restate the DoD}.
**Contracts touched:** {contracts + their tests, or "none"}.
**Owner steps:** {the owner's trial and any other owner step, or "none"}.
**Not in this phase:** {nearby work that belongs to a later phase or to no phase}.
**Generated later:** `vA.B-github-report.md` (on upload), `vA.B-execution-report.md` (on execution).
````

### Step 3: Report

Show the user the file path, the issue count, the `PRAX-###` range, the critical path, the waves, and
which id sources were checked. Suggest the next step:

```
/upload-issues @specification/implementation/vA.B-issues.md
```

Do **not** create GitHub issues or commit here. This skill only writes the local file, so the user can
read and edit it first.

## Important Rules

- **One file per phase**, at `specification/implementation/vA.B-issues.md`.
- **Ids are globally sequential** (`PRAX-###`) across phase files and regeneration runs. Resolve the next id
  as `max(GitHub, local issues files) + 1`.
- **Tests in every code issue**, with the Agent SDK faked and git on a temporary repository. Manual DoD
  checks are labeled **Manual (owner):**.
- **Contract change = ARCHITECTURE.md + CONTRACTS.md + the pinning test**, all in the same issue.
- **Stay within the phase**, outside v0's out-of-scope list and VISION.md's non-goals.
- **Dependencies are exact.** They decide which issues run at once; two issues that change the same file
  are never independent.
- **Honor the DoD.** Together, the issues must satisfy the phase DoD in ROADMAP.md §vA.B.
- **Ask on ambiguity.** If a task is under-specified, ask before inventing scope.
- **Don't touch GitHub.** `/upload-issues` does that.
