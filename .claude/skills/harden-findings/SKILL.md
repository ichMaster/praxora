---
name: harden-findings
description: Sweep the code-review reports in the implementation folder for still-unfixed HIGH/MEDIUM findings, fix each with a regression test, update the reports in place, and (opt-in) ship the result as a patch release. Runs standalone, or at the end of a /ship-phase run. Paths and commands come from .claude/pipeline/config.yaml. Use it for requests such as "fix the deferred findings", "harden vA.B-vA.D", "sweep the open review findings".
---

# Skill: Harden Findings

Close out the serious code-review findings that were **deferred** (real, but not fixed at review time).
Sweep the review reports, fix every remaining **🔴 HIGH / 🟠 MEDIUM** finding with a regression test,
record the results in the same reports, and optionally cut a patch release so the hardening ships.

The **invocation of whatever ran this skill** carries the consent:

- **Called directly:** invoking it is the consent.
- **Called from `/ship-phase`:** the orchestrator's own invocation is the consent. By default every phase
  runs it as a step, `harden-findings vA` over the phase's whole version, after the phase's review and before
  its release, so the fixes ship in that release; `--no-harden` opts out.

## Configuration

Read `.claude/pipeline/config.yaml` before anything else. This skill names no project path or command:

| Here | In the configuration |
|---|---|
| `{impl}` | `spec.implementation`, the folder of the review reports |
| the gates | every command in `gates` |
| the architecture, the contracts document | `spec.architecture`, `spec.contracts` |
| the version file | `release.version_file` |
| the decisions | the `decision` skill, over `decisions.log` |
| `{emit}` | `runs.emit`: the command that appends one event to the active run's log |

The guide (`project.guide`): section **Implement** for the fixes, **Tests** for their tests, **Security** for
the invariants every fix keeps, **Decisions** which questions are records.

## Usage

```
/harden-findings [scope] [--release]
```

- `scope` is an optional filter: a phase (`vA.B`), a version (`vA`), a range (`vA.B-vA.D`), or omitted for
  **all** `{impl}*code-review*.md` reports.
- `--release` cuts the patch release automatically once the fixes land: the next `A.B.C` on the latest
  release, whichever phases the fixes touch (e.g. version `A.D.0` → `A.D.1`, tag `vA.D.1`); versions never go
  back, so a fix to an earlier phase's code also ships as a patch on the latest release. Without it, finish by
  **recommending** `/release-version`. Never bump a version without explicit consent.

Examples: `/harden-findings` · `/harden-findings vA` · `/harden-findings vA.B-vA.D --release`

## Instructions

### Step 0: Baseline and the finding list

1. **Tree and baseline:** check the tree is clean and the gates are green. Never harden on a red suite: fix a
   clear flake first (its own commit) or raise it.
2. **Collect** the code-review reports, filtered by `scope` if given.
3. **Select** every finding with severity **🔴 HIGH or 🟠 MEDIUM** whose Status is not FIXED, **regardless of
   its `DEFER → <home>`**. Ignore 🟡 LOW; it stays deferred to its documented home.
   - Exception: a finding homed to a phase that **hasn't been built yet** stays deferred, since its code
     doesn't exist. List it as outstanding.
4. **Order** the queue HIGH before MEDIUM, then by report.
5. Show the queue (finding, severity, source report, proposed fix), then proceed and write `harden.start`
   (§Events). If it is empty, say so, write `harden.skipped`, and stop.

### Step 1: Fix each finding, gated

For each finding, in order:

1. **Implement the fix** following `CLAUDE.md`, the architecture and the guide. One finding, one minimal
   change.
2. **Add a regression test that would have caught the bug.** A race gets a test that drives the
   interleaving; an escape gets a test with the escaping input; a missing check gets a test that calls the
   code without what it checks. What the testing strategy fakes is faked.
3. **Validate:** the gates green. Commit only passing code.
4. **Commit** one focused change, `fix(<area>): … (code review #N)`, with the running model's
   `Co-Authored-By` trailer. A **contract change** carries the architecture and contracts updates and the
   pinning test in the same commit.
5. **Update the source report in place:**
   - Flip the finding's Status to `✅ FIXED — <commit>`.
   - Extend its **"Fixes applied"** section with the change, the test and the verification.
   - Add an **"Architecture impact"** note if documented behavior changed; the next reconcile reads it.
   - If the finding was homed to a later phase, note there that it is **already addressed**, so it isn't
     redone.
6. Write its `harden.finding.fixed`.

**Escape hatch:** if a fix can't land safely now (it needs a design decision, or would grow into a large
change), **do not force a half-baked fix**. Leave the finding deferred, record *why* it is held in the
report, and raise it with the user. Prefer fixing; hold only when a clean landing isn't possible. A held
finding is an open record of the decision its fix needs: `/decision open`, with the options, a recommendation,
the finding's home as `--due` when it is a phase, and the report as a `document` link. It goes into the
commit of Step 2. Write its `harden.finding.held`.

### Step 2: Final validation and the optional patch release

1. Re-run the gates once after the sweep. They must be green and deterministic.
2. Commit the report updates (`docs: harden findings`), with the decision log and its document when a
   finding was held, and push if a remote exists. Write `harden.end`: `ok` when the gates are green, else
   `fail`.
3. **Release:** if `--release` was passed, or the user confirms when asked, invoke `/release-version` for
   the patch bump on the latest release. Otherwise recommend the command and stop. Under `/ship-phase`, as a
   step before the phase's release, there is no patch to ask about or recommend: the next step tags the
   phase's `A.B.0` with the fixes in it.

### Events

While a run is active (`ship-phase` starts it), the sweep is one node of the run monitor's log (the contracts
document, `spec.contracts`, §The event log). Under `ship-phase` it runs as the phase's `harden-findings` step,
and each event carries that step's scope, `version=vA,phase=vA.B,step=harden-findings`; run on its own, its
events carry no scope. Each event is one call:

```
{emit} <type> --emitter skill:harden-findings [--scope <the step's scope>] [--status S] --data '<JSON object>'
```

| When | Event | Status; data |
|---|---|---|
| the queue is shown (Step 0) | `harden.start` | `range`: the scope argument, or `all` |
| the queue is empty (Step 0) | `harden.skipped` | `skip`; `reason` |
| a fix is committed (Step 1) | `harden.finding.fixed` | `ok`; `finding`, `sha` |
| a finding is held (Step 1) | `harden.finding.held` | `held`; `finding`, `reason` |
| the report updates are committed (Step 2) | `harden.end` | `ok` or `fail`; `fixed` and `held`: the counts |

A finding's id is the one its review wrote: `vA.B-N`, the phase of its report and its row in the ranked
table. The patch release writes its own events (`release-version`). The command always exits 0, and with no active run it writes nothing; whatever it prints, the step
goes on. Each argument is quoted, and a `'` inside the single-quoted JSON is written `'\''`.

### Step 3: Report to chat

Summarize:

- the findings fixed (severity, commit for each);
- the findings **held** by the escape hatch, with why;
- the findings still deferred because their phase isn't built;
- the LOW findings left untouched;
- the final gate status;
- the patch tag, or the recommended `/release-version` command; under `/ship-phase`, that the fixes ship in
  the phase's release.

## Important Rules

- **Only HIGH and MEDIUM.** LOW findings stay deferred to their documented homes.
- **Invocation is consent**, at whatever level the invocation happened. The **release** is never
  implicit: a patch needs `--release` or an explicit confirmation, and only on an already-released phase.
  From `release.installed.from` on, the patch becomes the new installed release (`/release-version` Step 7).
- **One finding = one focused commit**, each with a regression test. No test calls the network or a paid
  API.
- **Green before, green after.** Start green, commit only passing code, and end with a full green run.
- **Update the same review docs in place**: Status, "Fixes applied", "Architecture impact". No new
  parallel documents.
- **Contracts stay recorded.** A contract change updates the architecture, the contracts document and its
  test in the same commit.
- **Stop on failure.** A red gate on any fix halts the sweep. Report what landed and what remains; never
  paper over it.
