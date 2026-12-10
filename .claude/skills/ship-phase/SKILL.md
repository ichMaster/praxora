---
name: ship-phase
description: Full GitHub-backed delivery pipeline over roadmap phases. Takes one selector or a comma-separated list of phases, versions or ranges (vA.B, vA, vA.B-vA.D) as targets - missing earlier phases are added, the set is sorted into roadmap order, and released phases are skipped. Per phase - test-plan, generate-issues (with reconcile), upload-issues, execute-issues (parallel waves, each issue a forked subagent in its own worktree), the owner tries the build (owner-trial), test-audit, review-and-fix-issues vA.B (the phase's code review and fixes), in the last phase of each version in the plan also review-and-fix-issues vA (every phase of the version so far reviewed again), then release-version A.B.0; each check on or off as set in ship_phase_steps, for a run by a preset (--preset, else the default preset). Gated; stops on failure; pauses only for the owner. Use it for requests such as "ship vA.B", "deliver vA.B end to end", "run the whole pipeline on vA". Project values come from .claude/pipeline/config.yaml.
---

# Skill: Ship Phase — the full delivery pipeline

Drive the whole loop over the roadmap's phases. **Each phase is released before the next one is
generated**, so the next phase's issues are reconciled against the real, post-fix implementation. The code is
reviewed at two levels, each review with its own report, in the phases the configuration turns it on for
(`ship_phase_steps.phase_code_review_and_fixes`, `ship_phase_steps.whole_version_code_review_and_fixes`):
- **every phase**, once it is built and the owner has tried it: `review-and-fix-issues vA.B`,
  `vA.B-code-review.md`;
- **every version of the plan, once**, in its last phase of the plan, after that phase's review and before its
  release: `review-and-fix-issues vA --at vA.B`, `vA.B-version-code-review.md`, every phase of the version built
  so far reviewed again as one whole, only the findings of the severities its `fix_severities` lists fixed.

So `/ship-phase vA.F-vA.J` reviews each of vA.F … vA.J on its own, and the whole of vA once, in vA.J; a
plan of one phase, `/ship-phase vA.C`, has both reviews in vA.C. The fixes ship in the release of the phase
that made them.

**What a phase runs is the owner's trade of run time against thoroughness**, set in the configuration, never
chosen by this skill: `ship_phase_steps` turns each check (the test plan, the test audit, the plugins' checks,
the phase's review, the version's review) on or off, and names the severities each review fixes;
`execute_issues` sets how `execute-issues` runs the issues. A **preset** of `ship_phase_presets`, named with
`--preset`, changes them for one run: each value it names replaces the configuration's for that run. A run
whose command names no preset takes `ship_phase_default_preset`; a wrapper command of
`ship_phase_preset_commands` runs this skill with a preset of its own. A check that is off for a phase is not
run, and its step is `step.skipped` (§The run's events). The building, the owner's trial and the release
always run.

## Configuration

Read `.claude/pipeline/config.yaml` before anything else. This skill names no project, branch, path or
command:

| Here | In the configuration |
|---|---|
| `{prefix}` | `issues.prefix`: issue ids are `{prefix}-###` |
| `{impl}` | `spec.implementation`, the folder of the per-phase documents |
| the roadmap, the architecture, the testing strategy | `spec.roadmap`, `spec.architecture`, `spec.testing` |
| the bug logs | every `vA.B-bugs.md` in `{impl}` |
| the gates | every command in `gates` |
| the checks a phase runs | `ship_phase_steps`: `test_plan_before_issues` (step 0b), `test_audit_after_owner_trial` (4b), `plugin_checks_before_phase_review` (the start of 5: one entry per plugin's check, which the guide's **Review** section names), `phase_code_review_and_fixes` (5) and `whole_version_code_review_and_fixes` (5b), each step, and each entry of the plugins' checks, with `enabled`; the two reviews' `fix_severities` |
| the gates before each release | `ship_phase_steps.all_gates_before_release`: `enabled` `true`, every gate on the commit to be released, in step 6; `false`, none beyond the last step's |
| the default preset | `ship_phase_default_preset`: the preset a run takes when `--preset` names none; empty, none |
| the run's preset | `ship_phase_presets.<name>`, when `--preset <name>` names it, else the default preset: each value it names replaces the same value of `ship_phase_steps` or `execute_issues` for this run, and the rest keep the configuration's |
| "a step is on for vA.B" | its `enabled` is `true` once the run's preset is applied: a step runs in every phase of the run or in none, and so does each plugin's check |
| the installed release | `release.installed`: its `name`, which every release becomes, and its `install` command |
| the fork count, and how the issues are run | `execute_issues.max_parallel_forks`; `execute-issues` reads the rest of `execute_issues` itself |
| `{run}` | `runs.run`: the run context's command (`pending`, `start`, `resume`, `new`, `finish`) |
| `{emit}` | `runs.emit`: the command that appends one event to the active run's log |
| `{reconcile}` | `runs.reconcile`: the command that writes a run's reconcile report, where the skills' events, the hooks' events and git disagree, and prints its path |

The guide (`project.guide`), section **Owner trial**, says where each phase is tried.

**The loop:**

```
PLAN = selectors → phases → de-duplicated → + missing earlier phases → sorted into roadmap order
       → minus already-released (tag vA.B.0 exists)

for each PHASE vA.B in PLAN (in order):
    0. RECONCILE  — ground vA.B in the real implementation + all prior fixes (inside generate-issues)
   0b. test-plan vA.B               (when test_plan_before_issues is on for vA.B: every DoD item → a test
                                     or an owner check)
    1. generate-issues vA.B         (each issue's tests come from the plan)
    2. upload-issues @{impl}vA.B-issues.md
    3. execute-issues vA.B::phase   (waves by the dependency table: one fork per issue, each with the full
                                     context in its own worktree → merge one commit per issue → gates on
                                     the merged result → push → close the code issues)
    4. OWNER TRIES it               ← the owner's pause: the Manual (owner) DoD, confirmed or waived
                                      (plus any owner step agreed at the start of step 3):
                                      owner-trial vA.B on this repository's build
   4b. test-audit vA.B              (when test_audit_after_owner_trial is on for vA.B: the tests against
                                     the strategy and the plan)
    5. review-and-fix-issues vA.B   ← THE PHASE'S REVIEW, when phase_code_review_and_fixes is on for vA.B:
                                      vA.B-code-review.md, the audit's findings and the plugins' checks
                                      (plugin_checks_before_phase_review) included → the severities of its
                                      fix_severities fixed, never a LOW
   5b. review-and-fix-issues vA --at vA.B
                                    ← THE REVIEW OF vA, only in the last phase of vA in the PLAN, when
                                      whole_version_code_review_and_fixes is on for it: vA.1 … vA.B
                                      reviewed again as one whole, vA.B-version-code-review.md, the earlier
                                      reviews' open findings included → the severities of its
                                      fix_severities fixed; the fixes ship in A.B.0
    6. release-version A.B.0        ← RELEASE PER PHASE (tag vA.B.0), the new installed release
    → REPORT the phase to chat, with {reconcile}'s report so far
→ END OF RUN: {run} finish, {reconcile} <run-id> → overall summary to chat
```

This skill is a **thin orchestrator**. It sequences the sub-skills, adds the gating, and releases per
phase; each sub-skill keeps its own discipline.

> **This pipeline releases.** Invoking `/ship-phase` is the explicit opt-in to the automated per-phase
> releases (real tags and pushes) and to the two reviews' fixes. `/release-version` still never downgrades. The
> sub-skills' routine confirmations (the upload, the wave plan, the changelog) are skipped: the plan confirmed
> at the start covers them. The owner steps that issues depend on are agreed at the start of
> `execute-issues`. To build without releasing, use the individual skills.

> **The order** (a build that behaves well in the owner's trial is tagged and becomes the installed release):
> 1. the phase's code is built (its code issues closed, gates green);
> 2. **the owner tries it** where the phase's Manual (owner) DoD and the guide's **Owner trial** section say —
>    with the build of this repository — and confirms or waives the phase's Manual (owner) DoD;
> 3. **the phase's code review and fixes** (`review-and-fix-issues vA.B`);
> 4. **in the last phase of a version in the plan, the version's code review and fixes**
>    (`review-and-fix-issues vA --at vA.B`): the code of every phase of the version so far reviewed again as one
>    whole, every finding ranked, those of the severities its `fix_severities` lists fixed, each with its
>    regression test;
> 5. **release** — the tag, which is the new installed release (the owner moves it with
>    `release.installed.install`).
>
> A fix found in the owner's trial ships in the phase's own `A.B.0`. A failure found in daily use is a bug in
> the bug log of the release in use and becomes an issue of a following phase; a function the owner misses
> is an open record of the decision log. The version's review's fixes ship in the phase's own `A.B.0`, with no
> review or trial of their own: each is a review finding with its regression test.

## Usage

```
/ship-phase <selector>[,<selector>…] [--preset <name>] [--parallel N | --sequential]
```

A **selector** is a phase (`vA.B`, or a bare `A.B`), a version (`vA` = all its phases), or a range
(`vA.B-vA.D`). Pass one, or a comma-separated list of any mix; whitespace around commas is ignored.

- `/ship-phase vA.D`: ship phase vA.D, plus any earlier phases that aren't released yet.
- `/ship-phase vA`: ship every phase of version vA that isn't released yet, each with its review, and the whole
  of vA reviewed once, in its last phase; then a summary.
- `/ship-phase vA.D,vA.C`: ships vA.C → vA.D (reordered).
- `--preset <name>`: run with the preset `ship_phase_presets.<name>` applied, for this run only; without it,
  the default preset (`ship_phase_default_preset`). A wrapper command (`ship_phase_preset_commands`) passes
  its own. Every sub-skill that reads a setting (`generate-issues`, `execute-issues`, `test-audit`,
  `review-and-fix-issues`) is called with the same `--preset`. A name the configuration does not have stops
  the run before its plan: list the presets it has.
- `--parallel N` / `--sequential` pass through to `execute-issues`: at most N forks at once
  (`execute_issues.max_parallel_forks` by default), or no forks at all.

> **The list is a target, not the whole plan.** The roadmap is cumulative: a phase builds on every phase
> before it. So missing earlier phases are **added automatically**, and anything already released is skipped.
> On a repo released through `vA.C.0`, `/ship-phase vA.D` does exactly one phase's work.
>
> A phase that is only outlined (a `- vA.B — …` line under its version, until it is written in full as a
> `### vA.B` section) cannot be shipped: name it and stop. The guide's **Writing a version** section says
> what writing it answers.

## Instructions

### Step 0: Scope, baseline and the plan

1. **Parse the selector list.** Split on commas and trim. Each element is a phase (`vA.B`), a version
   (`vA`), or a range.
2. **Resolve against the roadmap.** The phase universe is the `### vA.B` headings of the roadmap, grouped
   under their `## vA` version headings, **in file order**. A version selector expands to all its phases; a
   range to every phase it spans.
3. **Reject nothing silently.** If an element doesn't resolve to a real roadmap phase or version (a typo, a
   version that doesn't exist, a reversed range, a version with no phases written), name it and ask. Never
   drop it and ship the rest.
4. **Expand, de-duplicate and fill.** Resolve the elements to a set of phases. Then add **every earlier
   roadmap phase** before the latest one that isn't already in the set. These are requirements, not scope
   creep: report them at confirmation but don't ask permission.
5. **Sort into roadmap order.** The set is never a running order: `/ship-phase vA.D,vA.C` ships vA.C first.
   If the order differs from what was typed, say so.
6. **Skip released phases** (tag `vA.B.0` exists). A phase that is partly done (issues file or GitHub
   issues exist, but no tag) resumes from its remaining steps. The sub-skills are idempotent: generate asks
   before overwriting, upload skips existing issues, execute skips closed ones, release refuses a downgrade.
7. **Preconditions:**
   - `gh` is authenticated and the repo has a GitHub remote. If either is missing, stop and ask the user
     to run `gh auth login` or `gh repo create`. There is no offline flow.
   - The tree is clean.
   - The gates are green; a gate the configuration doesn't list is `n/a`. Never start on a red suite.
8. **An unfinished run.** Run `{run} pending`. It prints `null`, or the run a stopped session left open: its
   id, its command, its start and last event, its event count, the nodes still open, the step held, whether
   its last line is torn, and `closed_by_session` when the session's end closed it. When it names a run, the
   owner chooses at confirmation (item 10) whether to **resume** it, which opens it again, or to start a
   **new** run, which closes the old one as aborted if it is still open; show them what it printed.
   Never choose for them.
9. **Flag the owner's work up front.** Every phase's DoD has **Manual (owner)** checks, and some phases have
   owner-run steps (`ops` issues) that other issues need. Tell the user at confirmation that the run **will
   pause** for them.
10. **Confirm the plan once.** Show:
   - the ordered phase list, grouped by version;
   - the filled-in phases, any reordering and the skips;
   - how `execute-issues` runs: in waves of at most N forks, or sequentially, with the other
     `execute_issues` settings where they are not the thorough ones;
   - the run's preset, named, or the default one, and the checks each phase runs, as `ship_phase_steps` sets
     them with the preset applied: a step that is off for a phase of the plan is named with that phase, so the
     owner sees what the run leaves out before it starts;
   - the expected owner pauses: the trials, and the owner steps other issues depend on, which
     `execute-issues` agrees with the owner at its start;
   - when item 8 found an unfinished run, the choice: resume it, or start a new run.

   Then record the plan the owner confirmed with `/decision record` (the guide's **Decisions** section): the
   question as asked, the options offered, the owner's choice and reason, and a `phase` link for each phase of
   the plan. It is committed at once, alone, so the run starts on a clean tree.

   Then start the run's log (§The run's events): `{run} resume <run-id>` when the owner chose to resume;
   otherwise `{run} new …` when item 8 found a run and `{run} start …` when it did not, each with
   `--command "<the command as typed>" --plan <the plan's phases, comma-separated> --tests <the baseline's
   passing tests>`. It prints the run's id. A new run then writes its `run.estimate`.

   Then run. Don't re-confirm before each sub-step; pause only for the blockers in the rules below.

**Worked example:** `/ship-phase vA.D,vA.B` on a repo where every phase up to `vA.A.0` is tagged.

```
selectors : vA.D · vA.B
expanded  : vA.D | vA.B
filled    : vA.C                     ← missing below vA.D
skipped   : … vA.A                   ← already released
ordered   : vA.B → vA.C → vA.D     (vA.D was listed first; roadmap order is required)

PLAN: vA.B → vA.C → vA.D, each with its review; vA.D also with the review of version vA → summary
Owner pauses: each phase's Manual (owner) DoD, tried with the build of this repository
```

### The run's events

The run monitor records the run as it happens, one event per transition, in the log of the run `{run}`
started. The contracts document (`spec.contracts`, §The event log) gives the catalogue and the scope each
level needs. Each event is one call:

```
{emit} <type> --emitter skill:ship-phase --scope <key=value,…> [--status S] [--data '<JSON object>']
```

- **The scope:** `version` is `vA`, `phase` is `vA.B`, and `step` is the name of the sub-skill the step runs:
  `test-plan`, `generate-issues`, `upload-issues`, `execute-issues`, `owner-trial` (step 4), `test-audit`,
  `review-and-fix-issues` (the phase's review), `review-version` (the version's review, `review-and-fix-issues
  vA`, in the last phase of the version in the plan) or `release-version`.
- **An event never stops a step.** `{emit}` and `{run}` always exit 0, and with no active run they write
  nothing. Whatever they print, the step goes on; but an event `{emit}` refuses is noted in the runs folder and
  printed after `refused: `, with the reason: correct that event and send it once more, at once, before the
  next event of its scope, since a node whose start was refused is never opened and the monitor sets aside
  every later event of it. A `*.start` event has no status: it is written without `--status`.
- **The sub-skills write their own events** (`phase.decomposed`, `issue.*`, `wave.*`, `finding.*`,
  `release.*`), into the same run. This skill writes the frame around them:

| When | Event | Scope | Status; data |
|---|---|---|---|
| a new run, once `{run}` has started it | `run.estimate` | none | `source` `roadmap`; `phases`, one `{id, issues_low, issues_high, duration_s, review_s}` per phase of the plan, with `version_review_s` on the last phase of each version in the plan, each `0` when `ship_phase_steps`, with the run's preset, turns that review off for the phase; `total`, their sums |
| before the first phase of a version | `version.start` | `version` | — |
| before a phase's first step | `phase.start` | `version`, `phase` | — |
| around each step of Step 1 | `step.start`, then `step.end` | `version`, `phase`, `step` | `step.start` none; `step.end` `ok`, or `fail` when the step failed |
| while the step waits for the owner: the trial, an owner step, a question | `step.held` | the step's | `held`; `reason`, one line. The step's next event resumes it |
| a step the owner skips (a decision record), or one `ship_phase_steps` turns off for the phase | `step.skipped` | `version`, `phase`, `step` | `skip`; `reason`, naming the decision, or the key (`ship_phase_steps.phase_code_review_and_fixes is off for vA.B`), with the preset when the run's preset turned it off |
| a gate red at a hand-off or in a step | `gate.blocked` | the step's | `fail`; `gate` (its name in `gates`), `reason` |
| a phase of the plan found released when a resumed run reaches it | `phase.skipped` | `version`, `phase` | `skip`; `reason` |
| after a phase's release | `phase.end` | `version`, `phase` | `ok`; `tag` |
| after the last phase of a version | `version.end` | `version` | `ok` |
| at the end, before the overall summary | `{run} finish --phases N --issues N` | none | writes `run.end` `ok`, with the phases released and the issues closed, and releases the active run |

- **The estimate is a prior.** For each phase, `issues_low` and `issues_high` are the count of its issues file
  when it exists (both the same), else 2 and 5, the usual decomposition (`generate-issues`); `duration_s` is
  an hour per issue of `issues_high`, without the reviews; `review_s` is an hour, the phase's review and its
  fixes, and `version_review_s`, on the last phase of each version in the plan, an hour, the version's review;
  a review `ship_phase_steps` (with the run's preset) turns off for the phase is `0`, which the monitor counts
  as no review. The monitor replaces them with the run's own time per issue as issues are done and with its
  own reviews as they end, and each phase's `phase.decomposed` narrows the count.
- **A resumed run:** a node that `{run} pending` listed as open is not started again. Its next event continues
  it, and its end closes it.
- **A stop** (Important Rules): the failed step ends `fail`, after a `gate.blocked` when a gate is red. The run
  stays open, so the next `/ship-phase` finds it with `{run} pending`, and the owner may resume it.

### Step 1: For each phase, the steps, gated

Run the phases **strictly in sequence**: phase N+1 starts only after phase N is **released**. Invoke each
sub-skill through the **Skill tool**, with the run's preset as `--preset` when it reads a setting, and follow
its instructions fully. Each phase and each step is framed by its events (§The run's events): `phase.start`
before step 0b, `step.start` and `step.end` around each step, `step.held` while the owner tries the build in
step 4, and `phase.end` after the release.

0. **RECONCILE.** This happens inside `generate-issues` (its Step 0.5). It reads the real code, the
   earlier execution reports, the earlier code-review docs ("Fixes applied", "Architecture impact") and
   the open bugs of the bug logs. Where fixes moved the code away from the architecture, the code is ground truth.
0b. **`test-plan vA.B`** (when `ship_phase_steps.test_plan_before_issues` is on for vA.B) writes the Test
   plan section of `{impl}vA.B-testing.md`:
   every DoD item and Tests line mapped to a test or an owner check (the testing strategy), and commits it.
1. **`generate-issues vA.B`** writes `{impl}vA.B-issues.md`, giving each issue its tests from the plan.
2. **`upload-issues @{impl}vA.B-issues.md`** creates the GitHub issues, labels and dependency comments, and
   `vA.B-github-report.md`, and commits them.
3. **`execute-issues vA.B::phase`** runs the code issues in waves by the issues file's dependency table.
   The issues of a wave run at once, each in a forked subagent that carries the full context and works in
   its own git worktree; their commits are merged one per issue, the gates run again on the merged result,
   and the issues are pushed. An issue without owner checks is closed; one with Manual (owner) checks stays
   open as `awaiting owner`, and the `ops` issues wait, for step 4.
4. **The OWNER TRIES it.** This is `execute-issues` Step 3, run here. Give the owner the phase's Manual
   (owner) DoD and the checks `execute-issues` collected as one short checklist, with the commit to try, and
   wait for their word: each check confirmed, or waived. Fix what the trial finds first (one `fix(<area>): …
   (owner trial, {prefix}-###)` commit each, gates green) before the review. Then finish `execute-issues` as
   its Steps 3 and 5 say: close each issue whose checks are confirmed or waived, the `ops` issues included,
   and write, commit and push `vA.B-execution-report.md`.

   The trial is **`owner-trial vA.B`**: it hands the checklist over with the commit and how to start the
   build, and records each answer in the testing document.
4b. **`test-audit vA.B`** (when `ship_phase_steps.test_audit_after_owner_trial` is on for vA.B) writes the
   Audit section of the testing document: the phase's tests against the testing strategy and the plan, with
   ranked findings.
5. **`review-and-fix-issues vA.B`**, the phase's review, when `ship_phase_steps.phase_code_review_and_fixes` is
   on for vA.B, writes `{impl}vA.B-code-review.md`: the phase's code reviewed, the audit's findings and the
   plugins' checks (`ship_phase_steps.plugin_checks_before_phase_review`) included, every finding ranked; it
   fixes every finding of a severity its `fix_severities` lists (with regression tests), defers the others to
   their homes, and records them in that same doc.
5b. **`review-and-fix-issues vA --at vA.B`**, the version's review, **only in the last phase of version vA in
    the plan**, when `ship_phase_steps.whole_version_code_review_and_fixes` is on for that phase; the other
    phases go from step 5 to the release. It writes `{impl}vA.B-version-code-review.md`: the code of every
    phase of the version built so far, this one included, reviewed again as one whole, with the earlier
    reviews' open findings, and the phases an earlier run shipped without a review; every finding ranked, only
    those of a severity its `fix_severities` lists fixed (with regression tests), the others recorded with
    their homes. A finding of a listed severity it cannot fix now is held, as an open record. Its fixes ship
    in this phase's `A.B.0`, never as a patch of their own. Its step in the run's log is `review-version`.
    When the owner skips it, the skip is a decision record, and the step is `step.skipped` with the decision
    in its reason.
6. **`release-version A.B.0`** bumps the version, updates the phase's Status in the roadmap, tags `vA.B.0`
   and pushes. When `ship_phase_steps.all_gates_before_release` is on for the phase, every command in `gates`
   runs first, in the release's step, on the commit to be released: the whole test suite, never only the
   tests of some files. A green run of every gate on that same commit earlier in this run, with nothing
   committed since, counts. A red gate stops the run with `gate.blocked`, and nothing is released. It is no
   step of its own: off, nothing runs for it and no `step.skipped` is written.

**A step that is off for the phase** (`ship_phase_steps`, after the run's preset) is not run: write its
`step.skipped` with the key in its reason, and go on to the next step. Its hand-off below is then the next
check's, or the release's. A plugin's check that is off is no step of its own: the phase's review names it in
its document as not run.

**Gate the hand-offs:**

- generate only after the test plan is committed (when the test plan is on for the phase);
- upload only after generate wrote the file;
- execute only after the issues exist;
- the owner's trial only after every code issue is merged with green gates (closed, or open as
  `awaiting owner`);
- the test audit, the review and the release only after the owner has tried the build (each check confirmed
  or waived), every issue is closed and the execution report is committed;
- review only after the test audit is committed (when the test audit is on for the phase);
- the version's review only after the phase's review, when it runs, is committed with its fixes and the gates
  are green;
- release only after the last check the phase runs is committed with its fixes (or held) and the gates are
  green: with `ship_phase_steps.all_gates_before_release` on, every gate on the commit to be released (step 6);
- start the next phase only after this one is released.

**Every phase boundary ends pushed and clean.** Before the next phase, check that `git status` is clean and
there are no unpushed commits, and `git push` if there are. This skill **stops on failure by design**, so a
stop must never leave a phase's work on one machine only.

### Step 2: REPORT each phase to chat

After each release, report:

- the `{prefix}-###` range → GitHub numbers;
- the execution commit range and the gate status;
- the manual checks the owner confirmed or waived, and where they were tried;
- the phase's review: its findings by severity, fixed (with commits), held or deferred (with homes); or the
  steps `ship_phase_steps` turned off for the phase;
- in the last phase of a version in the plan, the version's review: the same, and the earlier findings it found
  gone;
- any "Architecture impact" notes;
- the release tag, and whether it is the new installed release;
- the run so far, reconciled: run `{reconcile}` (the active run) and give the report's path it prints and the
  report's **Result:** line. It is a report, never a gate, and always exits 0: a disagreement goes into the
  report, and one that points to a defect in a skill or the tracker becomes a finding of the next review.

Then continue with the next phase.

### Step 3: END OF RUN

Once the last phase in the plan is released, end the run's log with `{run} finish`, the phases released and
the issues closed (§The run's events), reconcile the whole run with `{reconcile} <run-id>` (the run's id, since
`{run} finish` released it), and give a short **overall summary**:
- the phases shipped, and the phases skipped as already released;
- each phase's review and each version's review: the findings fixed, and the HIGH/MEDIUM findings held, with
  their records;
- the reconcile report's path and its **Result:** line;
- anything that stopped early and what remains, and what's next.

## Important Rules

- **The order is fixed:** build → the owner's trial → the test audit → the phase's review and fixes → (in the
  last phase of a version in the plan) the version's review and fixes → release; a step `ship_phase_steps`
  turns off for the phase drops out, and the order of the rest stays.
- **Release per phase (`A.B.0`)**, after it is built, tried by the owner, reviewed and fixed.
  Never batch phases into one release; never release mid-phase.
- **A review's fixes ship in the release of its phase**, with no review or trial of their own; nothing is
  hand-built outside the pipeline.
- **Next phase only after the previous one is released.** This strict order is what makes reconciliation
  meaningful. Only the issues inside a phase run in parallel, as `execute-issues` plans its waves.
- **The checks run as `ship_phase_steps` sets them**, with the run's preset applied, and only so:
  `review-and-fix-issues vA.B` in every phase the phase's review is on for; `review-and-fix-issues vA --at
  vA.B` in the last phase of version vA in the plan, before its release, when the version's review is on for
  that phase. Each review has its report. Never leave out a check the configuration and the run's preset turn
  on; to leave one out of a single run, the owner names a preset that turns it off, or skips it as a decision
  record.
- **Every phase boundary ends pushed and clean.**
- **Stop on failure; don't paper over it.** A failed sub-skill or a red gate halts the run. Report what
  completed and what remains. Never release a phase whose gates aren't green. The run's log stays open, for
  the owner to resume.
- **Resume or new is the owner's choice.** When `{run} pending` names an unfinished run, ask; never choose.
- **Every transition is an event, and no event stops a step** (§The run's events).
- **Pause for the owner** only for their trial and owner-run steps: manual DoD checks are confirmed (or
  waived) by the owner, never assumed. Never touch the installed release.
- **Pause for real decisions:** an id or tag collision, an overwrite-or-append prompt, a held review
  finding, a failure. Routine confirmations run straight through. What the owner decides at a pause is a
  record, through `/decision`; an open decision due at a phase stops that phase's `generate-issues`.
- **Delegate, never duplicate.** This skill sequences `test-plan`, `generate-issues`, `upload-issues`,
  `execute-issues`, `owner-trial`, `test-audit`, `review-and-fix-issues` (per phase, and per version) and
  `release-version`, and adds gating; it has no logic of its own.
- **The plan is roadmap-ordered and dependency-complete, always.** De-duplicate, fill the earlier phases,
  sort into roadmap file order, then drop the released ones. Report the fill, the reordering and the skips.
