---
name: review-and-fix-issues
description: Code-review a phase, a component or the current branch, write a criticality-ranked recommendations doc in the implementation folder, implement the fix-now items with regression tests, then record what was done in the SAME doc. Never releases. The project's review checklist, paths and commands come from .claude/pipeline/config.yaml and its guide. Use it, rather than a general code-review skill, for requests such as "review phase vA.B", "review the branch", "review and fix", "what is wrong in vA.B".
---

# Skill: Review & Fix Issues

One loop over the codebase: **review → recommend → fix → record.**

1. Run a critical code review.
2. Write a single recommendations document that ranks findings by criticality and marks each **FIX NOW**
   or **DEFER →**.
3. Implement the fix-now items with regression tests.
4. **Update that same document in place**, marking what was fixed and adding a "Fixes applied" section.

The recommendations and the results live in **one document**.

Under `/ship-phase` it runs **after** the owner has tried the phase build (the order: build → the owner's
trial → test audit → review and fixes → release). A finding from the owner's trial, a finding of the phase's
test audit (the Audit section of `vA.B-testing.md`, from `phases.testing_from`), or an open bug given to this phase in a bug
log, is an input to the review; a bug it fixes is marked with the fix commit. The fixes ship with the
release, never on their own.

This skill fixes only small, in-scope, high-value findings. It **never** bumps the version or cuts a
release (that stays with `/release-version`), and it never pulls deferred or larger work forward without
flagging it.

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
| the decisions | the `decision` skill, over `decisions.log` |
| `{emit}` | `runs.emit`: the command that appends one event to the active run's log |

The guide (`project.guide`): section **Review** is the project's checklist, its typical FIX NOW findings, its
components and its DEFER homes; **Security** the invariants; **Implement** and **Tests** the rules for the
fixes; **Decisions** which answers of the owner are records.

## Usage

```
/review-and-fix-issues [target]
```

- `/review-and-fix-issues vA.B`: review what the phase delivered (through its tag `vA.B.0` if released).
- `/review-and-fix-issues <component>`: scope the review to one component the guide's **Review** section
  names.
- `/review-and-fix-issues`: review the **current branch**, i.e. everything built so far.

## Instructions

### Step 0: Scope and a green baseline

1. **Resolve the target:**
   - a phase (`vA.B`) / a version (`vA`) or its tag: the commits whose subjects carry that phase's
     `{prefix}-###` ids, plus the files they touched;
   - a component;
   - no argument: the whole working tree.
2. **Clean tree:** check `git status` is clean and note the branch.
3. **Green baseline:** run the gates. If the suite is **red or flaky**, say so. Fix a clear flake first
   (small, its own commit) or raise it and ask. **Never review or fix on top of a red suite.**
4. **The test audit** (a phase target, from `phases.testing_from`): read the Audit section of
   `{impl}vA.B-testing.md`, written by `/test-audit`. Each of its findings becomes a finding of this review,
   with the audit's severity unless the review has a reason to change it. Under `/ship-phase`, a missing audit
   stops the review: run `/test-audit vA.B` first.

### Step 1: Critical code review

Read the in-scope code and take the highest-risk areas first. Be **adversarial**: hunt for *real*
defects, not restatements of what works.

- **The project's checklist:** every item of the guide's **Review** section that the scope touches, and
  every invariant of its **Security** section.
- **Spec drift:** does the code diverge from the architecture's contracts or the roadmap, or add what no
  phase asks for?

For each finding, capture:

- a **concrete failure scenario** (inputs → wrong result or crash);
- a `file:line` anchor;
- a **severity**: 🔴 HIGH / 🟠 MEDIUM / 🟡 LOW;
- a **proposed fix**.

Cross-check against the roadmap and the architecture. If a gap is already scheduled for a later phase, note
that instead of treating it as new.

### Step 2: Write the recommendations document (the plan)

Write **one** doc at `{impl}<scope>-code-review.md`, e.g. `vA.B-code-review.md`, `<component>-code-review.md`,
or `branch-YYYY-MM-DD-code-review.md` for the whole tree, dated so that a later whole-tree review keeps the
earlier one. Include:

- a header: date, reviewer, **scope**, method;
- a **criticality-ranked summary table**: `# | Severity | Finding | Recommendation | Status`.
  Recommendation is `FIX NOW` or `DEFER → <home>`; Status starts as `⏳ pending`;
- for each finding, its failure scenario and proposed fix;
- a short **"What's solid"** section, to keep the review balanced;
- **suggested next actions**.

Decide **FIX NOW vs DEFER** honestly:

- **FIX NOW** means real, small, self-contained, high-value and in scope now (the guide's **Review** section
  lists the project's typical ones).
- **DEFER →** means larger work, or work a later phase already owns. Give the home: a later phase, a version,
  `backlog` (no phase owns it) or `cleanup (/simplify)`. Do **not** pull it forward.

Commit the doc as the plan (`docs: vA.B code review`) **and push it** if a remote exists. The review is worth
keeping even if the fix pass is interrupted. Then write each finding's `finding.raised` and
`finding.classified` (§Events).

### Step 3: Implement the FIX NOW items, with tests

For each **FIX NOW** finding, in criticality order:

1. Implement the fix following `CLAUDE.md`, the architecture and the guide. Keep it minimal.
2. **Add a regression test that would have caught the bug**, with what the testing strategy fakes faked. For a
   race, drive the interleaving explicitly.
3. **Validate:** the gates green. Commit only passing code.
4. **Commit** one focused change per finding: `fix(<area>): … (code review #N)`, with the running model's
   `Co-Authored-By` trailer. **Then push.** Never leave a landed fix unpushed. Write its `finding.fixed`.
5. **A contract change** updates the architecture, the contracts document and the pinning test in the
   **same** commit.

If a fix turns out bigger than "fix now" (it touches a contract broadly or needs a design decision),
**stop and re-classify it as DEFER** in the doc, with the reason, and move on. Don't half-land it. Its
`finding.classified` is written again, now `defer` with its home.

### Step 4: Update the SAME document (the result)

Edit the doc **in place**:

- **Status column:** flip it to `✅ FIXED — <commit>` for each applied fix; keep `⏳ deferred` for the rest.
- **"Fixes applied" section:** for each fix, give the change, the regression test and the verification
  (final gate status).
- **"Architecture impact" note:** add one for any fix that **changed a documented contract or
  design-relevant behavior**, and make sure the architecture reflects it. The next `/generate-issues` reads
  these notes.
- **"Suggested next actions":** update them. Fixes on an already-released phase suggest a patch release on the
  latest release, whichever phase the fixes touch (version `A.B.0` → `/release-version A.B.1`); deferred items
  are carried into their phase.

Commit the update (`docs: vA.B code review — fixes applied`) **and push**. Then write each deferred finding's
`finding.deferred`.

### Events

While a run is active (`ship-phase` starts it), each finding of a phase's review is followed in the run
monitor's log (the contracts document, `spec.contracts`, §The event log). Each event is one call:

```
{emit} <type> --emitter skill:review-and-fix-issues --scope version=vA,phase=vA.B,step=review-and-fix-issues \
  [--status S] --data '<JSON object>'
```

| When | Event | Status; data |
|---|---|---|
| the plan is committed (Step 2) | `finding.raised` | `finding`, `severity` (`HIGH`, `MEDIUM` or `LOW`), `title` |
| right after it | `finding.classified` | `finding`, `disposition` (`fix-now` or `defer`), `home` when deferred |
| a fix is committed and pushed (Step 3) | `finding.fixed` | `ok`; `finding`, `sha` |
| the results are committed (Step 4) | `finding.deferred` | `skip`; `finding`, `home` |

- **A finding's id** is `vA.B-N`: the phase and its row in the ranked table. `harden-findings` names it the
  same way, so the monitor follows it to its end.
- **Only a phase's review** writes them; a review of a component or of the branch has no phase to write them
  under.
- The command always exits 0, and with no active run it writes nothing; whatever it prints, the step
  goes on. Each argument is quoted, and a `'` inside the single-quoted JSON is written `'\''`.

### Step 5: Report

Summarize:

- findings by severity;
- which were **fixed** (with commits) and which **deferred** (with homes);
- the final gate status.

If fixes landed on an already-released phase, suggest a patch on the latest release (version `A.B.0` →
`/release-version A.B.1`), but do **not** run it. Offer a deeper pass with `/code-review high` for
confirmation.

## Important Rules

- **One document, updated in place.** Recommendations and results share a single doc.
- **Fix only the FIX NOW items.** Never pull deferred work forward without re-classifying it in the doc.
- **Every fix ships a regression test**, with what the testing strategy fakes faked. No test calls the network
  or a paid API.
- **Green before, green after.** Commit only code that passes the gates.
- **Record architecture deltas.** A contract change updates the architecture, the contracts document and its
  test in the same commit, and gets an "Architecture impact" note.
- **Never release.** No version bump, no tag.
- **Never leave work unpushed** (when a remote exists). This skill can stop mid-way, so "the next step will
  push it" is not a safe assumption.
- **Ask on genuine ambiguity**: an unclear scope, or a borderline fix-now-vs-defer call. The owner's call is a
  record (`/decision record`, with a `phase` link and the review document as a `document` link); it goes
  into the commit of the review document.
