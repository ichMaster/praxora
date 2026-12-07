---
name: owner-trial
description: Run the owner's trial of a phase build on a throwaway branch of a trial project - create the trial branch from the project's base branch in a new worktree in the projects folder, hand the owner the phase's Manual (owner) checklist, record each answer (confirmed, failed or waived) in the Owner trial section of the phase's testing document, then remove the worktree and delete the branch, never touching the base branch. The project, the branches, the folders and the commands come from .claude/pipeline/config.yaml. ship-phase runs it as its owner's-trial step. Use it for requests such as "let me try vA.B", "start the owner's trial of vA.B", "clean up the trial of vA.B".
---

# Skill: Owner Trial

Give the owner a clean, throwaway copy of a project to try the phase build on, record their answers, and
remove the copy afterwards. The copy is a **trial branch in its own git worktree** in the projects folder. Its
lifecycle:
- it is made from the trial project's base branch and opened in the build being tried;
- it is never merged or pushed;
- it is deleted when the trial ends.

The trial project's base branch and its own working tree are only read, and the owner's installed release is
never touched.

## Configuration

Read `.claude/pipeline/config.yaml` before anything else. This skill names no project, branch, folder or
command; it takes each one from there:

| Here | In the configuration |
|---|---|
| the trial project | `trial.project`, unless `--project` names another |
| the base branch | `trial.base_branch`, unless `--base` names another |
| the trial branch | `trial.branch`, with `{phase}` filled in |
| the trial worktree | `trial.worktree`, with `{project}` and `{phase}` filled in, inside the projects folder |
| the projects folder | the key `trial.projects_dir.key` of the TOML file `trial.projects_dir.file`, with `~` expanded; `trial.projects_dir.default` when the file or the key is missing |
| the phases tried on a trial branch | `trial.phases` |
| how the owner starts the build | `trial.start` |
| the installed release | `release.installed.name` |
| the optional skill for a failure | `optional_skills.failure`, when it is set and the session lists the skill |
| the testing document | `vA.B-testing.md` in the folder `spec.implementation` |
| the testing strategy | `spec.testing` |
| the issue ids | `issues.prefix`, as `{prefix}-###` |
| the decisions | the `decision` skill, over `decisions.log` |

The guide (`project.guide`), section **Owner trial**, says where each phase is tried and what is never
touched; section **Decisions**, which answers are records.

## Usage

```
/owner-trial <phase> [--project <name>] [--base <branch>] [--reuse] [--cleanup]
```

- `/owner-trial vA.B`: create the trial of phase vA.B on the trial project, run its checklist with the owner,
  record it, clean up.
- `--project <name>`: try the build on another project, a folder in the projects folder.
- `--base <branch>`: make the trial branch from another branch of the project.
- `--reuse`: the trial branch and its worktree already exist from an earlier, interrupted trial of this phase;
  use them instead of refusing.
- `--cleanup`: only remove the trial's worktree and branch (Step 5), for a trial that ended without it.

Under `/ship-phase` it is step 4, the owner tries it, for the phases in `trial.phases`. Any phase may run it on
its own, to try a build on a project.

## Instructions

### Step 0: The checks and the build

1. **The phase:** normalize the argument to `vA.B`.
2. **The checklist,** from the first source that has it:
   - the **Owner checks** of the Test plan in the phase's testing document;
   - else the phase's **Manual (owner)** DoD items in the roadmap (`spec.roadmap`) §vA.B, and the Manual
     (owner) criteria of its issues still `awaiting owner`.

   Number them. Note the read-only checks Claude can run itself.
3. **The build:** this repository's current commit (`git rev-parse --short HEAD`). The tree must be clean and
   pushed, so the owner tries exactly what is recorded.

### Step 1: Find the trial project and record its state

1. **The projects folder,** as the configuration gives it. Read the TOML file with Python's `tomllib`.
2. **The trial project:** its folder in the projects folder. The file system may ignore case, so a folder
   that differs only in case is the same folder. It must be a git repository with the base branch. If either
   is missing, stop: the project is the owner's repository, and this skill never clones or creates it.
3. **Record, before anything changes:**
   - `git -C <project> rev-parse <base>`: the base branch's commit;
   - `git -C <project> worktree list --porcelain`;
   - `git -C <project> branch --list`;
   - `git -C <project> status --porcelain`. The owner's uncommitted work in the project's own working tree is
     theirs: note it, never touch it.
4. **Refuse,** unless `--reuse`, if the trial branch or the trial worktree's folder already exists. Show what
   exists, and offer `--reuse` or `--cleanup`.

### Step 2: Create the trial

```bash
git -C "<project>" worktree add -b "<trial branch>" "<projects folder>/<trial worktree>" "<base>"
```

This is the only command that changes the trial project: it adds one branch and one worktree. It never checks
out, commits, resets, merges or pushes anything in the project's own working tree.

### Step 3: Hand the checklist to the owner

Give the owner one message:

- **Where:** the worktree path and the trial branch.
- **How to start the build:** `trial.start` in this repository, then open the trial worktree in it. A phase
  with nothing to start yet (the guide's **Owner trial** section says which) is tried by the round trip itself,
  and the owner may look at the worktree in an editor.
- **The checklist:** numbered, one line per check, and which ones Claude will verify read-only itself.
- **What to answer:** each check `confirmed`, `failed` with what happened, or `waived` with the reason.

Before the message, run the read-only checks the guide's **Owner trial** section lists for before a trial, if
any, and keep their output for Step 5.

Then wait for the owner's answers. Never record a check the owner has not answered, and never record one as
passed on Claude's own observation.

### Step 4: Record the answers

Write the **Owner trial** section of the testing document, in the testing strategy's structure. Create the
document with its title line if it does not exist, and never touch the other sections.

- **Build:** this repository's commit. **Trial project:** its name, the trial branch, the base branch and its
  commit, the worktree path.
- **One row per check:** `#`, the check, `confirmed`, `failed` or `waived`, and the owner's note.
- **A waived check** is also a record: `/decision record`, the check as the question, the owner's reason as
  the rationale, with a `phase` link. It goes into the commit of Step 5.

A **failed** check is not recorded as the end of the trial:
1. Write its **failure record** under the section's **Failures**, before the fix: the fields of a bug report,
   so that a failure in a trial reads the same as one found in use.
2. The orchestrator fixes it on this repository's branch (`fix(<area>): … (owner trial, {prefix}-###)`, gates
   green, pushed).
3. The owner tries again in the same worktree, after restarting the build.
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

### Step 5: Clean up

1. Show the owner what the trial worktree holds that is not on the base branch: `git -C <worktree> status
   --short` and `git -C <project> log --oneline <base>..<trial branch>`. The trial is throwaway by design; say
   what will be discarded.
2. Remove the trial:

   ```bash
   git -C "<project>" worktree remove --force "<projects folder>/<trial worktree>"
   git -C "<project>" branch -D "<trial branch>"
   git -C "<project>" worktree prune
   ```

3. **Verify read-only** that the trial project is back to its state of Step 1:
   - the base branch's commit is unchanged;
   - the worktree list and the branch list are the same;
   - the project's own working tree has the same `status --porcelain`.
4. Run the read-only checks the guide's **Owner trial** section lists for after a trial, if any, and compare
   them with their output from before it: anything the build left behind is reported to the owner.
5. Add the **Cleanup** line to the Owner trial section: worktree removed, branch deleted, the base branch at
   {sha} before and after, and what the checks of item 4 found.
6. Commit `docs: vA.B owner trial`, with the decision log and its document when a check was waived, and the
   running model's `Co-Authored-By` trailer, and push.

### Step 6: Report

Report:
- each check and its result;
- the failure records, with their fix commits and tests;
- the cleanup's verification.

Under `/ship-phase`, continue with closing the issues and the execution report (`execute-issues` Steps 3
and 5).

## Important Rules

- **The base branch is read-only.** In the trial project, the only commands that change anything are
  `worktree add -b <trial branch>`, `worktree remove`, `branch -D <trial branch>` and `worktree prune`. Never
  check out, commit, reset, merge, rebase, stash or push there.
- **Only the trial's own branch and worktree** are created or deleted, never another one.
- **Never push the trial branch, never merge it.**
- **Never touch the installed release** (`release.installed`), whichever phase is tried.
- **The owner answers every check.** Claude's read-only checks support an answer; they never replace it.
- **Clean up every time.** A trial that cannot finish now still ends with `--cleanup` before the next one
  starts.
- **Paths quoted, git as separate arguments.** Never build a git command from an unquoted string.
