---
name: ship-phase
description: Full GitHub-backed delivery pipeline over ROADMAP phases. Takes one selector or a comma-separated LIST of phases/versions/ranges (e.g. v0.7, v0, v0.5-v0.8). The list names TARGETS - missing earlier phases are added automatically, the set is de-duplicated, sorted into roadmap order, and already-released phases are skipped. Per phase - test-plan (from v0.3), generate-issues (with reconcile), upload-issues, execute-issues (the issues in parallel waves by the dependency table, each in a forked subagent with the full context and its own worktree), the OWNER TRIES the build (owner-trial on a Stoa trial branch for the application phases), test-audit (from v0.3), review-and-fix-issues, then release-version A.B.0. At the END of the run a HARDEN sweep runs BY DEFAULT (opt out with --no-harden). Gated; stops on failure; pauses only for the owner's trial and owner-run steps.
---

# Skill: Ship Phase — the full delivery pipeline

Drive the whole loop over the ROADMAP's phases. **Each phase is released before the next one is
generated**, so the next phase's issues are reconciled against the real, post-fix implementation. The
hardening sweep of deferred findings runs **by default once at the end of the run**; pass `--no-harden` to
skip it.

**The loop:**

```
PLAN = selectors → phases → de-duplicated → + missing earlier phases → sorted into roadmap order
       → minus already-released (tag vA.B.0 exists)

for each PHASE vA.B in PLAN (in order):
    0. RECONCILE  — ground vA.B in the real implementation + all prior fixes (inside generate-issues)
   0b. test-plan vA.B               (from v0.3: every DoD item → a test or an owner check)
    1. generate-issues vA.B         (each issue's tests come from the plan)
    2. upload-issues @specification/implementation/vA.B-issues.md
    3. execute-issues vA.B::phase   (waves by the dependency table: one fork per issue, each with the full
                                     context in its own worktree → merge one commit per issue → gates on
                                     the merged result → push → close the code issues)
    4. OWNER TRIES it               ← the owner's pause: the Manual (owner) DoD, confirmed or waived
                                      (plus any owner step agreed at the start of step 3);
                                      owner-trial vA.B on a Stoa trial branch for v0.4–v0.15
   4b. test-audit vA.B              (from v0.3: the tests against TESTING.md and the plan)
    5. review-and-fix-issues vA.B   (review → ranked doc, the audit's findings included → fix-now fixes)
    6. release-version A.B.0        ← RELEASE PER PHASE (tag vA.B.0); from v0.6.0 the new Stable
    → REPORT the phase to chat
→ END OF RUN: HARDEN (harden-findings <plan scope> --release) — BY DEFAULT, skipped with --no-harden
→ overall summary to chat
```

This skill is a **thin orchestrator**. It sequences the sub-skills, adds the gating and the end-of-run
hardening, and releases per phase; each sub-skill keeps its own discipline.

> **This pipeline releases.** Invoking `/ship-phase` is the explicit opt-in to the automated per-phase
> releases (real tags and pushes) and to the HARDEN sweep. `/release-version` still never downgrades. The
> sub-skills' routine confirmations (the upload, the wave plan, the changelog) are skipped: the plan confirmed
> at the start covers them. The owner steps that issues depend on are agreed at the start of
> `execute-issues`. To build without releasing, use the individual skills.

> **The order** (ARCHITECTURE.md §Testing and CI — a dev version that behaves well on its trial branch is
> tagged and becomes Stable):
> 1. the phase's code is built (its code issues closed, gates green);
> 2. **the owner tries it** where the phase's Manual (owner) DoD says — for v0.4–v0.15, with Dev on a Stoa
>    trial branch in a separate worktree, deleted afterwards; v0.1 is the static page opened in a browser,
>    v0.2–v0.3 have no application to try, and v0.16 is tried on this repository's own runs — and confirms
>    or waives the phase's Manual (owner) DoD;
> 3. **code review and fixes** (`review-and-fix-issues`);
> 4. **release** — the tag, which from `v0.6.0` on is the new Stable (the owner switches it with
>    `uv tool install --force …@vA.B.C`; from v6.1 `praxora-deploy stable vA.B.C` on the box).
>
> A fix found in the owner's trial ships in the phase's own `A.B.0`. A gap found in daily use is a line in
> `docs/FRICTION.md` and becomes an issue of a following phase. HARDEN's fixes ship as one patch on the
> latest release, with no review or trial of their own: each is a review finding with its regression test,
> and moving Stable to the patch stays the owner's step.

## Usage

```
/ship-phase <selector>[,<selector>…] [--no-harden] [--parallel N | --sequential]
```

A **selector** is a phase (`v0.7`, or a bare `0.7`), a version (`v0` = all its phases), or a range
(`v0.5-v0.8`). Pass one, or a comma-separated list of any mix; whitespace around commas is ignored.

- `/ship-phase v0.7`: ship phase v0.7, plus any earlier phases that aren't released yet.
- `/ship-phase v0`: ship every v0 phase that isn't released yet, then HARDEN, then a summary.
- `/ship-phase v0.9,v0.8 --no-harden`: ships v0.8 → v0.9 (reordered), with no HARDEN sweep.
- `--parallel N` / `--sequential` pass through to `execute-issues`: at most N forks at once (three by
  default), or no forks at all.

> **The list is a target, not the whole plan.** The roadmap is cumulative: the Files panel (v0.7) needs the
> skeleton and the chat (v0.4–v0.6), and v0.9 cannot be built before v0.8. So missing earlier phases are
> **added automatically**, and anything already released is skipped. On a repo released through `v0.8.0`,
> `/ship-phase v0.9` does exactly one phase's work.
>
> A phase that is only outlined (v1–v7 list their phases as `- vA.B — …` lines until each is written in
> full as a `### vA.B` section) cannot be shipped: name it and stop.

## Instructions

### Step 0: Scope, baseline and the plan

1. **Parse the selector list.** Split on commas and trim. Each element is a phase (`vA.B`), a version
   (`vA`), or a range. Record whether `--no-harden` was passed.
2. **Resolve against the ROADMAP.** The phase universe is the `### vA.B` headings of
   [specification/ROADMAP.md](../../../specification/ROADMAP.md), grouped under their `## vA` version
   headings, **in file order**. A version selector expands to all its phases; a range to every phase it
   spans.
3. **Reject nothing silently.** If an element doesn't resolve to a real ROADMAP phase or version (a typo,
   `v9`, a reversed range `v0.8-v0.5`, a version with no phases written), name it and ask. Never drop it
   and ship the rest.
4. **Expand, de-duplicate and fill.** Resolve the elements to a set of phases. Then add **every earlier
   roadmap phase** before the latest one that isn't already in the set. These are requirements, not scope
   creep: report them at confirmation but don't ask permission.
5. **Sort into roadmap order.** The set is never a running order: `/ship-phase v0.9,v0.8` ships v0.8 first.
   If the order differs from what was typed, say so.
6. **Skip released phases** (tag `vA.B.0` exists). A phase that is partly done (issues file or GitHub
   issues exist, but no tag) resumes from its remaining steps. The sub-skills are idempotent: generate asks
   before overwriting, upload skips existing issues, execute skips closed ones, release refuses a downgrade.
7. **Preconditions:**
   - `gh` is authenticated and the repo has a GitHub remote. If either is missing, stop and ask the user
     to run `gh auth login` or `gh repo create`. There is no offline flow.
   - The tree is clean.
   - The automated gates are green, or `n/a` before v0.2 lands `pyproject.toml`. Never start on a red
     suite.
8. **Flag the owner's work up front.** Every phase's DoD has **Manual (owner)** checks; in v0.1 the owner
   makes the mocks in Claude Design before the static page is generated from them. Tell the user at
   confirmation that the run **will pause** for them.
9. **Confirm the plan once.** Show:
   - the ordered phase list, grouped by version;
   - the filled-in phases, any reordering and the skips;
   - whether HARDEN runs;
   - how `execute-issues` runs: in waves of at most N forks, or sequentially;
   - the expected owner pauses: the trials, and the owner steps other issues depend on, which
     `execute-issues` agrees with the owner at its start.

   Then run. Don't re-confirm before each sub-step; pause only for the blockers in the rules below.

**Worked example:** `/ship-phase v0.9,v0.7` on a repo where `v0.1.0` … `v0.6.0` are tagged.

```
selectors : v0.9 · v0.7
expanded  : v0.9 | v0.7
filled    : v0.8                     ← missing below v0.9
skipped   : v0.1 … v0.6              ← already released
ordered   : v0.7 → v0.8 → v0.9     (v0.9 was listed first; roadmap order is required)

PLAN: v0.7, v0.8, v0.9 → HARDEN v0.7-v0.9 → summary
Owner pauses: each phase's Manual (owner) DoD (v0.7, v0.8 and v0.9 with Dev on a Stoa trial branch,
v0.6.0 being Stable)
```

### Step 1: For each phase, the steps, gated

Run the phases **strictly in sequence**: phase N+1 starts only after phase N is **released**. Invoke each
sub-skill through the **Skill tool** and follow its instructions fully.

0. **RECONCILE.** This happens inside `generate-issues` (its Step 0.5). It reads the real code, the
   earlier execution reports, the earlier code-review docs ("Fixes applied", "Architecture impact") and
   `docs/FRICTION.md`. Where fixes moved the code away from ARCHITECTURE.md, the code is ground truth.
0b. **`test-plan vA.B`** (from v0.3) writes the Test plan section of
   `specification/implementation/vA.B-testing.md`: every DoD item and Tests line mapped to a test or an owner
   check ([TESTING.md](../../../specification/TESTING.md)), and commits it.
1. **`generate-issues vA.B`** writes `specification/implementation/vA.B-issues.md`, giving each issue its
   tests from the plan.
2. **`upload-issues @specification/implementation/vA.B-issues.md`** creates the GitHub issues, labels and
   dependency comments, and `vA.B-github-report.md`, and commits them.
3. **`execute-issues vA.B::phase`** runs the code issues in waves by the issues file's dependency table.
   The issues of a wave run at once, each in a forked subagent that carries the full context and works in
   its own git worktree; their commits are merged one per issue, the gates run again on the merged result,
   and the issues are pushed. An issue without owner checks is closed; one with Manual (owner) checks stays
   open as `awaiting owner`, and the `ops` issues wait, for step 4.
4. **The OWNER TRIES it.** This is `execute-issues` Step 3, run here. Give the owner the phase's Manual
   (owner) DoD and the checks `execute-issues` collected as one short checklist, with the commit to try, and
   wait for their word: each check confirmed, or waived. Fix what the trial finds first (one `fix(<area>): …
   (owner trial, PRAX-###)` commit each, gates green) before the review. Then finish `execute-issues` as its
   Steps 3 and 5 say: close each issue whose checks are confirmed or waived, the `ops` issues included, and
   write, commit and push `vA.B-execution-report.md`.

   For the phases tried on Stoa (v0.4–v0.15), the trial is **`owner-trial vA.B`**:
   - it creates the trial branch and its worktree in the projects folder;
   - it hands the checklist over and records each answer in the testing document;
   - it removes the worktree and the branch.
4b. **`test-audit vA.B`** (from v0.3) writes the Audit section of the testing document: the phase's tests
   against TESTING.md and the plan, with ranked findings.
5. **`review-and-fix-issues vA.B`** writes the ranked review doc, the audit's findings included, fixes only
   the FIX NOW items (with regression tests) and records them in that same doc.
6. **`release-version A.B.0`** bumps the version, updates the phase's Status in ROADMAP.md, tags `vA.B.0`
   and pushes.

**Gate the hand-offs:**

- generate only after the test plan is committed (from v0.3);
- upload only after generate wrote the file;
- execute only after the issues exist;
- the owner's trial only after every code issue is merged with green gates (closed, or open as
  `awaiting owner`);
- review only after the owner has tried the build (each check confirmed or waived), every issue is closed,
  the execution report is committed, and, from v0.3, the test audit is committed;
- release only after the review's fix-now items are committed and the gates are green;
- start the next phase only after this one is released.

**Every phase boundary ends pushed and clean.** Before the next phase, check that `git status` is clean and
there are no unpushed commits, and `git push` if there are. This skill **stops on failure by design**, so a
stop must never leave a phase's work on one machine only.

### Step 2: REPORT each phase to chat

After each release, report:

- the `PRAX-###` range → GitHub numbers;
- the execution commit range and the gate status;
- the manual checks the owner confirmed or waived, and where they were tried;
- the review findings (fixed now / deferred, with homes);
- any "Architecture impact" notes;
- the release tag, and whether it is the new Stable.

Then continue with the next phase.

### Step 3: END OF RUN — HARDEN (default; `--no-harden` skips it)

Once the last phase in the plan is released, invoke **`harden-findings <first>-<last> --release`** through
the Skill tool, with the run's phase range.

- **What it does:** fixes every still-unfixed 🔴 HIGH / 🟠 MEDIUM finding from the run's review docs, each
  with a regression test, updates the docs in place, and ships a patch release on the latest phase (e.g.
  `v0.8.1`).
- **Held findings:** its escape hatch applies, so a fix that can't land cleanly is held with a reason, not
  forced.
- **With `--no-harden`:** skip it, and list the outstanding HIGH/MEDIUM findings and their homes in the
  summary.

Then give a short **overall summary**: phases shipped, phases skipped as already released, the HARDEN
outcome, anything that stopped early and what remains, and what's next.

## Important Rules

- **The order is fixed:** build → the owner's trial → review and fixes → release.
- **Release per phase (`A.B.0`)**, after it is built, tried by the owner, reviewed and fix-now-fixed.
  Never batch phases into one release; never release mid-phase.
- **HARDEN's fixes are one patch** on the latest release, with no review or trial of their own; nothing is
  hand-built outside the pipeline.
- **Next phase only after the previous one is released.** This strict order is what makes reconciliation
  meaningful. Only the issues inside a phase run in parallel, as `execute-issues` plans its waves.
- **HARDEN runs once at the end of the run, by default.** Invoking the skill is the consent; `--no-harden`
  is the opt-out.
- **Every phase boundary ends pushed and clean.**
- **Stop on failure; don't paper over it.** A failed sub-skill or a red gate halts the run. Report what
  completed and what remains. Never release a phase whose gates aren't green.
- **Pause for the owner** only for their trial and owner-run steps: manual DoD checks are confirmed (or
  waived) by the owner, never assumed. Never touch Stoa's main branch or Stable.
- **Pause for real decisions:** an id or tag collision, an overwrite-or-append prompt, a held HARDEN
  finding, a failure. Routine confirmations run straight through.
- **Delegate, never duplicate.** This skill sequences `test-plan`, `generate-issues`, `upload-issues`,
  `execute-issues`, `owner-trial`, `test-audit`, `review-and-fix-issues`, `release-version` and
  `harden-findings`, and adds gating; it has no logic of its own.
- **The plan is roadmap-ordered and dependency-complete, always.** De-duplicate, fill the earlier phases,
  sort into ROADMAP file order, then drop the released ones. Report the fill, the reordering and the skips.
