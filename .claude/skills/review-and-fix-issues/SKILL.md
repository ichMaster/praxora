---
name: review-and-fix-issues
description: Code-review a phase, the whole version built so far, a component or the current branch, write a criticality-ranked recommendations doc in the implementation folder, fix the findings with regression tests (the severities the configuration's ship_phase_steps lists, by default HIGH and MEDIUM; a LOW finding is never fixed, only ranked and deferred to its home), then record what was done in the SAME doc. ship-phase runs it on a phase (vA.B-code-review.md), and once per version of its plan, in that version's last phase, on the whole version so far (vA.B-version-code-review.md), as that section turns each review on. Never releases. The project's review checklist, paths and commands come from .claude/pipeline/config.yaml and its guide. Use it, rather than a general code-review skill, for requests such as "review phase vA.B", "review the whole version vA", "review the branch", "review and fix", "what is wrong in vA.B".
---

# Skill: Review & Fix Issues

One loop over the codebase: **review → recommend → fix → record.**

1. Run a critical code review.
2. Write a single recommendations document that ranks every finding by criticality and marks each **FIX NOW**
   or **DEFER →**, by the fix rule below.
3. Implement the fix-now items with regression tests.
4. **Update that same document in place**, marking what was fixed and adding a "Fixes applied" section.

The recommendations and the results live in **one document** per review.

Under `/ship-phase` it runs after the owner has tried the phase build and the test audit (the order: build →
the owner's trial → test audit → the phase's review → the version's review, in the last phase of a version in
the plan → release):

1. **The phase's review** (`vA.B`), in each phase `ship_phase_steps.phase_code_review_and_fixes` turns it on
   for: the code the phase delivered, in `{impl}vA.B-code-review.md`. A finding from the owner's trial, a
   finding of the phase's test audit (the Audit section of `vA.B-testing.md`, when
   `ship_phase_steps.test_audit_after_owner_trial` is on for the phase), a finding of the plugins' checks
   (`ship_phase_steps.plugin_checks_before_phase_review`), or an open bug given to this phase in a bug log, is
   an input; a bug it fixes is marked with the fix commit.
2. **The version's review** (`vA --at vA.B`), **once per version of the plan**, in its last phase vA.B, when
   `ship_phase_steps.whole_version_code_review_and_fixes` turns it on for that phase, once that phase's review,
   if it runs, is done: the code of **every phase of the version built so far**, this one included, reviewed
   again as one whole, in `{impl}vA.B-version-code-review.md`. The earlier reviews' open findings are its
   inputs.

A review's fixes ship with the release of its phase, never on their own. This skill **never** bumps the version or
cuts a release (that stays with `/release-version`).

**The fix rule:**

| Severity | The phase's review | The version's review |
|---|---|---|
| 🔴 HIGH, 🟠 MEDIUM | FIX NOW when the phase's review's `fix_severities` lists it, else DEFER | FIX NOW when the version's review's `fix_severities` lists it, else DEFER |
| 🟡 LOW | DEFER: ranked and recorded, never fixed | DEFER: ranked and recorded, never fixed |

The configuration lists both HIGH and MEDIUM unless the owner has made a review lighter. A severity it does not
list is ranked, given its home and recorded, like a LOW finding.

A LOW finding is never fixed in a review, however small: it is ranked, given its home and recorded. A
finding's severity is its **impact on the project**, never the size or the difficulty of its fix (Step 1).

A finding of a listed severity that **cannot** be fixed now, because its code belongs to a phase not built yet
or its fix needs a decision the owner makes, is **held**: `DEFER → <home>`, with an open record of that
decision (Step 3). A finding of a listed severity is never deferred without one.

## Configuration

Read `.claude/pipeline/config.yaml` before anything else. This skill names no project, path or command:

| Here | In the configuration |
|---|---|
| `{prefix}` | `issues.prefix`: issue ids are `{prefix}-###` |
| `{impl}` | `spec.implementation`, the folder of the per-phase documents |
| the gates | every command in `gates` |
| the roadmap, the architecture, the contracts document | `spec.roadmap`, `spec.architecture`, `spec.contracts` |
| the bug logs | every `vA.B-bugs.md` in `{impl}` |
| the version file | `release.version_file` |
| the severities each review fixes | `ship_phase_steps.phase_code_review_and_fixes.fix_severities`, `ship_phase_steps.whole_version_code_review_and_fixes.fix_severities` (a component's or the branch's review: the phase's) |
| the tests after each fix | `ship_phase_steps.phase_code_review_and_fixes.tests_for_each_fix`, `ship_phase_steps.whole_version_code_review_and_fixes.tests_for_each_fix` (a component's or the branch's review: the phase's): `all`, every gate after each fix; `changed_files`, the lint gate and only the tests of the files the fix changed, through `commands.test_one`, after each fix, and every gate once after the last |
| the phases with a test audit, and with each plugin's check | `ship_phase_steps.test_audit_after_owner_trial`, and each entry of `ship_phase_steps.plugin_checks_before_phase_review` (one per plugin's check): each `enabled`: `true`, every phase; `false`, none |
| the run's preset | `--preset <name>`, which `ship-phase` passes from its run: each value of `ship_phase_presets.<name>` replaces the same value of `ship_phase_steps` or `execute_issues` for this call, and the rest keep the configuration's; without it, the configuration's own |
| the decisions | the `decision` skill, over `decisions.log` |
| `{emit}` | `runs.emit`: the command that appends one event to the active run's log |

The guide (`project.guide`): section **Review** is the project's checklist, its typical FIX NOW findings, what a
version's review looks at, its components and its DEFER homes; **Security** the invariants; **Implement** and
**Tests** the rules for the fixes; **Decisions** which answers of the owner are records.

## Usage

```
/review-and-fix-issues [target] [--at vA.B] [--preset <name>]
```

- `/review-and-fix-issues vA.B`: the phase's review: what the phase delivered (through its tag `vA.B.0` if
  released), in `{impl}vA.B-code-review.md`.
- `/review-and-fix-issues vA`: the version's review: every phase of version vA built so far, in
  `{impl}vA.B-version-code-review.md`. `vA.B` is the latest of them: `--at vA.B` names it (`/ship-phase` passes
  the phase it ships); without it, the latest phase of vA with an execution report.
- `/review-and-fix-issues <component>`: scope the review to one component the guide's **Review** section
  names.
- `/review-and-fix-issues`: review the **current branch**, i.e. everything built so far.
- `--preset <name>`: read the settings with that preset of `ship_phase_presets` applied; `ship-phase` passes
  its run's.

A component's or the branch's review follows the phase's column of the fix rule.

## Instructions

### Step 0: Scope and a green baseline

1. **Resolve the target:**
   - a phase (`vA.B`) or its tag: the commits whose subjects carry that phase's `{prefix}-###` ids, the fixes of
     its owner's trial, plus the files they touched;
   - a version (`vA`): the same for every phase of vA through `vA.B`, together with the fixes of their reviews:
     the version's code as it stands now;
   - a component;
   - no argument: the whole working tree.
2. **Clean tree:** check `git status` is clean and note the branch.
3. **Green baseline:** run the gates. If the suite is **red or flaky**, say so. Fix a clear flake first
   (small, its own commit) or raise it and ask. **Never review or fix on top of a red suite.**
4. **The test audit** (a phase target, when the test audit is on for the phase): read the Audit section of
   `{impl}vA.B-testing.md`, written by `/test-audit`. Each of its findings becomes a finding of this review,
   with the audit's severity unless the review has a reason to change it. Under `/ship-phase`, a missing audit
   stops the review: run `/test-audit vA.B` first. A phase the audit is off for is reviewed without it; the
   document's header says so.
5. **The plugins' checks** (a phase target): of the checks the guide's **Review** section names, run each
   whose entry of `ship_phase_steps.plugin_checks_before_phase_review` is on, in every phase, and take its
   findings as inputs. The document's header names each check whose entry is off as not run, off in
   the configuration or in the run's preset.
6. **The earlier reviews** (a version target): read every review document of the version's phases so far,
   `{impl}vA.*-code-review.md` and `{impl}vA.*-version-code-review.md`, this phase's review included. Check each
   finding whose Status is not `✅ FIXED` against the code:
   - **still there:** it is a finding of this review, ranked again, and its row names its first id (`vA.B-N`);
   - **gone:** find the commit that removed it; set its Status in its own document to `✅ FIXED — <commit>`, and
     name it in this review's "What's solid".

   A phase whose review was off in its run has no review document: its code is reviewed here with the rest,
   and the header names it as reviewed for the first time. Under `/ship-phase`, a phase's review that runs in
   the same run and is not yet committed stops the version's review: it runs after it.

### Step 1: Critical code review

Read the in-scope code and take the highest-risk areas first. Be **adversarial**: hunt for *real*
defects, not restatements of what works.

- **The project's checklist:** every item of the guide's **Review** section that the scope touches, and
  every invariant of its **Security** section.
- **Spec drift:** does the code diverge from the architecture's contracts or the roadmap, or add what no
  phase asks for?
- **A version's review** reads the whole version, not only the latest phase, and looks first where the phases
  meet, as the guide's **Review** section says.

For each finding, capture:

- a **concrete failure scenario** (inputs → wrong result or crash);
- a `file:line` anchor;
- a **severity**, by the finding's **impact on the project**: what goes wrong, for whom, how often and how
  badly. Never by how small, easy or hard its fix is; a small fix does not lower a finding, and a large one
  does not raise it:
  - 🔴 **HIGH:** it breaks an invariant of the guide's **Security** section, loses or corrupts the owner's
    data or work, or stops what the phase delivers;
  - 🟠 **MEDIUM:** a wrong result or a broken function the owner meets in normal use, a contract the code does
    not keep, or a cost the owner pays in normal use (a resource left behind, a slow or blocked step);
  - 🟡 **LOW:** an effect that is contained, rare or only cosmetic: an edge case with a clear way out, a
    misleading message, a limit that matters only at a scale the project does not reach yet, code quality;
- a **proposed fix**.

Cross-check against the roadmap and the architecture. If a gap is already scheduled for a later phase, note
that instead of treating it as new.

### Step 2: Write the recommendations document (the plan)

Write **one** doc in `{impl}`:
- a phase: `vA.B-code-review.md`;
- a version: `vA.B-version-code-review.md`;
- a component: `<component>-code-review.md`;
- the whole tree: `branch-YYYY-MM-DD-code-review.md`, dated so that a later whole-tree review keeps the earlier
  one.

Include:

- a header: date, reviewer, **scope** (a version's review lists its phases and their commit range), method;
- a **criticality-ranked summary table** of **every** finding: `# | Severity | Finding | Recommendation |
  Status`. Recommendation is `FIX NOW` or `DEFER → <home>`; Status starts as `⏳ pending`. A finding carried from
  an earlier review names its first id in the Finding cell;
- for each finding, its failure scenario and proposed fix;
- a short **"What's solid"** section, to keep the review balanced;
- **suggested next actions**.

Decide **FIX NOW vs DEFER by the fix rule**:

- **FIX NOW:** every finding of a severity the review's `fix_severities` lists, and nothing else (the guide's
  **Review** section lists the project's typical ones).
- **DEFER →:** every LOW finding, every finding of a severity the review's `fix_severities` does not list, and
  a finding of a listed severity that is held (Step 3). Give the home: a later phase, a version, `backlog` (no
  phase owns it) or `cleanup (/simplify)`. Do **not** pull a deferred finding forward.

Commit the doc as the plan (`docs: vA.B code review`, or `docs: vA version review at vA.B`) **and push it** if a
remote exists. The review is worth keeping even if the fix pass is interrupted. Then write the findings'
events (§Events).

### Step 3: Implement the FIX NOW items, with tests

For each **FIX NOW** finding, in criticality order:

1. Implement the fix following `CLAUDE.md`, the architecture and the guide. Keep it minimal.
2. **Add a regression test that would have caught the bug**, with what the testing strategy fakes faked. For a
   race, drive the interleaving explicitly.
3. **Validate,** as the review's `tests_for_each_fix` says: `all`, every gate green; `changed_files`, the lint
   gate and the tests of the files the fix changed, its regression test included, green. Commit only passing
   code. After each run on the fix, green or red, write its `finding.validate.end`.
4. **Commit** one focused change per finding: `fix(<area>): … (code review #N)`, or `(version review #N)` in a
   version's review, with the running model's `Co-Authored-By` trailer. With `all`, **then push**, and write
   its `finding.fixed`. With `changed_files`, the fix waits for the last one.
5. **A contract change** updates the architecture, the contracts document and the pinning test in the
   **same** commit.

**With `changed_files`, after the last fix:** run every gate once. If one is red, find the fix that broke it,
repair it in one more commit with that finding's subject, and run every gate again. Once they are green, push
the fixes together and write each one's `finding.fixed`. A fix is never pushed before every gate has passed on
it.

**A fix that cannot land cleanly now** (its code belongs to a phase not built yet, it touches a contract broadly,
or it needs a design decision): **stop and re-classify it as DEFER** in the doc, with the reason, and move on.
Don't half-land it. A finding of a listed severity re-classified this way is **held**: open a record of the decision
its fix needs (`/decision open`, with the options, a recommendation, `--due` its home when that is a phase, and
the review document as a `document` link); it goes into the commit of Step 4. Its `finding.classified` is
written again, now `defer` with its home.

### Step 4: Update the SAME document (the result)

Edit the doc **in place**:

- **Status column:** flip it to `✅ FIXED — <commit>` for each applied fix; keep `⏳ deferred` for the rest, and
  name the record of each held finding.
- **"Fixes applied" section:** for each fix, give the change, the regression test and the verification
  (final gate status).
- **"Architecture impact" note:** add one for any fix that **changed a documented contract or
  design-relevant behavior**, and make sure the architecture reflects it. The next `/generate-issues` reads
  these notes.
- **"Suggested next actions":** update them. Fixes on an already-released phase suggest a patch release on the
  latest release, whichever phase the fixes touch (version `A.B.0` → `/release-version A.B.1`); deferred items
  are carried into their phase.

Commit the update (`docs: vA.B code review — fixes applied`, or `docs: vA version review at vA.B — fixes
applied`), with the earlier documents Step 0 changed and the decision log and its document when a finding is
held, **and push**. Then write each deferred finding's `finding.deferred`.

### Events

While a run is active (`ship-phase` starts it), each finding of a phase's review and of a version's review is
followed in the run monitor's log (the contracts document, `spec.contracts`, §The event log). Each event is one
call:

```
{emit} <type> --emitter skill:review-and-fix-issues --scope version=vA,phase=vA.B,step=<the step> \
  [--status S] --data '<JSON object>'
```

The step is `review-and-fix-issues` in the phase's review and `review-version` in the version's review; the phase
is the one `ship-phase` ships.

| When | Event | Status; data |
|---|---|---|
| the plan is committed (Step 2) | `finding.raised` | `finding`, `severity` (`HIGH`, `MEDIUM` or `LOW`), `title` |
| right after it | `finding.classified` | `finding`, `disposition` (`fix-now` or `defer`), `home` when deferred |
| each run of the gates on a fix (Step 3) | `finding.validate.end` | `ok` or `fail`; `finding`, `attempt` (1, 2, … for that finding), `pytest` `{passed, failed, duration_s}` (the tests gate), `ruff` `{errors}` (the lint gate) |
| a fix is committed and pushed (Step 3) | `finding.fixed` | `ok`; `finding`, `sha` |
| the results are committed (Step 4) | `finding.deferred` | `skip`; `finding`, `home` |

- **A finding's id** is `vA.B-N`: the phase and its row in the ranked table; in a version's review,
  `vA.B-version-N`. `harden-findings` names it the same way, so the monitor follows it to its end.
- **A finding carried from an earlier review** keeps its first id: the version's review writes its
  `finding.classified` and its end (`finding.fixed` or `finding.deferred`), never a second `finding.raised`.
- **Only a phase's or a version's review** writes them; a review of a component or of the branch has no phase
  to write them under.
- **A finding found after the plan** (a commit's security review of a fix, a fix that shows another defect)
  takes the next row of the ranked table and its events as above. When its review step has already ended,
  `ship-phase` starts it again (`step.start`) for them and ends it after.
- The command always exits 0, and with no active run it writes nothing; whatever it prints, the step
  goes on; but a line it prints after `refused: ` names an event it did not write and why:
  correct that event and send it once more. Each argument is quoted, and a `'` inside the single-quoted JSON is written `'\''`.

### Step 5: Report

Summarize:

- findings by severity;
- which were **fixed** (with commits), which **held** (with their records) and which **deferred** (with homes);
- in a version's review, the earlier findings it found gone, and the commits that removed them;
- the final gate status.

If fixes landed on an already-released phase, suggest a patch on the latest release (version `A.B.0` →
`/release-version A.B.1`), but do **not** run it. Offer a deeper pass with `/code-review high` for
confirmation.

## Important Rules

- **One document per review, updated in place.** Recommendations and results share a single doc; under
  `/ship-phase` the last phase of a version in the plan has two, its own review and its version's.
- **The fix rule decides FIX NOW.** Every finding of a severity the review's `fix_severities` lists is fixed,
  unless it is held with an open record; a LOW finding is never fixed, in either review. Never pull deferred
  work forward without re-classifying it in the doc.
- **Every fix ships a regression test**, with what the testing strategy fakes faked. No test calls the network
  or a paid API.
- **Green before, green after.** Commit only code that passes the gates, or, with `tests_for_each_fix`
  `changed_files`, its own files' tests; push only after every gate.
- **Record architecture deltas.** A contract change updates the architecture, the contracts document and its
  test in the same commit, and gets an "Architecture impact" note.
- **Never release.** No version bump, no tag.
- **Never leave work unpushed** (when a remote exists). This skill can stop mid-way, so "the next step will
  push it" is not a safe assumption. With `tests_for_each_fix` `changed_files`, the fixes are pushed together
  once every gate is green after the last one.
- **Ask on genuine ambiguity**: an unclear scope, or a borderline call on a LOW finding. The owner's call is a
  record (`/decision record`, with a `phase` link and the review document as a `document` link); it goes
  into the commit of the review document.
