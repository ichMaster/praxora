---
name: owner-trial
description: Run the owner's trial of a phase build of this repository - hand the owner the phase's Manual (owner) checklist with the commit to try and how to start it, run the guide's read-only checks around the trial, record each answer (confirmed, failed or waived) in the Owner trial section of the phase's testing document, with a failure record for each failed check, and commit it. It creates no branch or worktree and changes no other repository. Paths and commands come from .claude/pipeline/config.yaml and its guide. ship-phase runs it as its owner's-trial step. Use it for requests such as "let me try vA.B", "start the owner's trial of vA.B", "record the owner's checks of vA.B".
---

# Skill: Owner Trial

Give the owner the phase's checklist for the build of **this repository**, the project being built, and record
their answers. The skills run from the root of the project being built, so the build the owner tries is this
repository at its current commit. Where the owner tries it, and on what, is the owner's choice; the guide's
**Owner trial** section says how the build is started and what each phase is tried with. This skill creates no
branch or worktree, changes no other repository, and never touches the owner's installed release.

## Configuration

Read `.claude/pipeline/config.yaml` before anything else. This skill names no project, branch, folder or
command:

| Here | In the configuration |
|---|---|
| the roadmap | `spec.roadmap` |
| the installed release | `release.installed.name` |
| the optional skill for a failure | `optional_skills.failure`, when it is set and the session lists the skill |
| the testing document | `vA.B-testing.md` in the folder `spec.implementation` |
| the testing strategy | `spec.testing` |
| the issue ids | `issues.prefix`, as `{prefix}-###` |
| the decisions | the `decision` skill, over `decisions.log` |

The guide (`project.guide`), section **Owner trial**, says how the build is started, what each phase is tried
with, the read-only checks around a trial and what is never touched; section **Decisions**, which answers are
records.

## Usage

```
/owner-trial <phase>
```

- `/owner-trial vA.B`: hand the owner the checklist of phase vA.B for this repository's current commit, record
  the answers, commit them.

Under `/ship-phase` it is step 4, the owner tries it, in every phase. Any phase may run it on its own.

## Instructions

### Step 0: The checks and the build

1. **The phase:** normalize the argument to `vA.B`.
2. **The checklist,** from the first source that has it:
   - the **Owner checks** of the Test plan in the phase's testing document;
   - else the phase's **Manual (owner)** DoD items in the roadmap §vA.B, and the Manual (owner) criteria of its
     issues still `awaiting owner`.

   Number them. Note the read-only checks Claude can run itself.
3. **The build:** this repository's current commit (`git rev-parse --short HEAD`). The tree must be clean and
   pushed, so the owner tries exactly what is recorded.

### Step 1: Hand the checklist to the owner

Before the message, run the read-only checks the guide's **Owner trial** section lists for before a trial, if
any, and keep their output for Step 3.

Give the owner one message:

- **The build:** the commit, and how to start it, as the guide's **Owner trial** section says for the phase. A
  phase with nothing to start (the guide says which) is tried by what it names.
- **The checklist:** numbered, one line per check, and which ones Claude will verify read-only itself.
- **What to answer:** each check `confirmed`, `failed` with what happened, or `waived` with the reason; and,
  in a few words, what they tried it with.

Then wait for the owner's answers. Never record a check the owner has not answered, and never record one as
passed on Claude's own observation.

### Step 2: Record the answers

Write the **Owner trial** section of the testing document, in the testing strategy's structure. Create the
document with its title line if it does not exist, and never touch the other sections.

- **Build:** this repository's commit. **Tried with:** what the owner says they tried it with, in their words.
- **One row per check:** `#`, the check, `confirmed`, `failed` or `waived`, and the owner's note.
- **A waived check** is also a record: `/decision record`, the check as the question, the owner's reason as
  the rationale, with a `phase` link. It goes into the commit of Step 3.

A **failed** check is not recorded as the end of the trial:
1. Write its **failure record** under the section's **Failures**, before the fix: the fields of a bug report,
   so that a failure in a trial reads the same as one found in use.
2. The orchestrator fixes it on this repository's branch (`fix(<area>): … (owner trial, {prefix}-###)`, gates
   green, pushed).
3. The owner tries again, after restarting the build.
4. The row is updated: its note keeps the failure and names the record (`F{n}`) and the fix commit, and the
   record gets its **Fix** and **Test**.

```markdown
### F{n}: {short title}
- **Found:** {date}; trial check N
- **Expected:** {what the check says should happen}
- **Actual:** {what happened, in the owner's words}
- **Steps:** {the owner's steps in the build that reproduce it}
- **Cause:** {the root cause, checked against the code}
- **Fix:** {the commit}
- **Test:** {the automated test that now covers it, by name, or why only the owner's check can}
```

`F{n}` numbers the trial's failures in order. A check that fails again after its fix gets a new record.

**The cause, with an optional skill.** When `optional_skills.failure` names a skill the session lists (it comes
from a plugin outside the repository), run it on the failed check before the fix. Check the cause it finds
against the code, and write it into the record's **Cause**, with the plugin's name and the version its
manifest gives. Without the key or the skill, the record's **Cause** is the one found by reading the code.

The trial ends when every check is `confirmed` or `waived`.

### Step 3: After the trial

1. Run the read-only checks the guide's **Owner trial** section lists for after a trial, if any, and compare
   them with their output from before it: anything the build left behind is reported to the owner.
2. Add the **Left behind** line to the Owner trial section: what the checks of item 1 found, or `nothing`.
3. Commit `docs: vA.B owner trial`, with the decision log and its document when a check was waived, and the
   running model's `Co-Authored-By` trailer, and push.

### Step 4: Report

Report:
- each check and its result;
- the failure records, with their fix commits and tests;
- what the checks after the trial found.

Under `/ship-phase`, continue with closing the issues and the execution report (`execute-issues` Steps 3
and 5).

## Important Rules

- **This repository's build only.** The trial is of the project being built, at a commit that is pushed. The
  skill creates no branch or worktree and runs no command that changes another repository; what the owner
  opens in the build is theirs.
- **Never touch the installed release** (`release.installed`), whichever phase is tried.
- **The owner answers every check.** Claude's read-only checks support an answer; they never replace it.
