---
name: owner-trial
description: Run the owner's trial of a phase build on Stoa - create the trial branch trial/vA.B from Stoa's main branch in a new worktree inside the projects folder, hand the owner the phase's Manual (owner) checklist, record each answer (confirmed, failed or waived) in the Owner trial section of vA.B-testing.md, then remove the worktree and delete the branch, never touching Stoa's main branch. ship-phase runs it as its owner's-trial step.
---

# Skill: Owner Trial

Give the owner a clean, throwaway copy of Stoa to try the phase build on, record their answers, and remove
the copy afterwards. The copy is a **trial branch in its own git worktree** inside the projects folder. Its
lifecycle:
- it is made from Stoa's main branch and opened in Dev;
- it is never merged or pushed;
- it is deleted when the trial ends.

Stoa's main branch and its main working tree are only read; Stable is never touched
([DEPLOYMENT.md](../../../specification/DEPLOYMENT.md) §The owner's trial,
[TESTING.md](../../../specification/TESTING.md) §The owner's checks and the trial).

## Usage

```
/owner-trial <phase> [--reuse] [--cleanup]
```

- `/owner-trial v0.4`: create the trial of v0.4, run its checklist with the owner, record it, clean up.
- `--reuse`: the branch `trial/vA.B` and its worktree already exist from an earlier, interrupted trial of
  this phase; use them instead of refusing.
- `--cleanup`: only remove the trial's worktree and branch (Step 5), for a trial that ended without it.

Under `/ship-phase` it is step 4, the owner tries it, for the phases tried on Stoa (v0.4–v0.15). v0.2 runs it
once, as its DoD asks, to prove the round trip; before v0.4 there is no Dev to open in it.

## Instructions

### Step 0: The checks and the build

1. **The phase:** normalize the argument to `vA.B`.
2. **The checklist,** from the first source that has it:
   - the **Owner checks** of the Test plan in `specification/implementation/vA.B-testing.md`;
   - else the phase's **Manual (owner)** DoD items in ROADMAP.md §vA.B, and the Manual (owner) criteria of
     its issues still `awaiting owner`.

   Number them. Note the read-only checks Claude can run itself.
3. **The build:** Praxora's current commit (`git rev-parse --short HEAD`). The tree must be clean and pushed,
   so the owner tries exactly what is recorded.

### Step 1: Find Stoa and record its state

1. **The projects folder:** `projects_dir` from `~/.praxora/config.toml`, read with Python's `tomllib`,
   with `~` expanded; `~/praxora-projects` when the file or the key is missing. On the owner's Mac it is
   `~/development`.
2. **Stoa:** the folder `stoa` in the projects folder. The file system may ignore case, so `Stoa` is the same
   folder. It must be a git repository with a `main` branch. If it is missing, stop: Stoa is the owner's
   repository, and this skill never clones or creates it.
3. **Record, before anything changes:**
   - `git -C <stoa> rev-parse main`: main's commit;
   - `git -C <stoa> worktree list --porcelain`;
   - `git -C <stoa> branch --list`;
   - `git -C <stoa> status --porcelain`. The owner's uncommitted work in the main worktree is theirs:
     note it, never touch it.
4. **Refuse,** unless `--reuse`, if the branch `trial/vA.B` or the folder `<projects_dir>/stoa-trial-vA.B`
   already exists. Show what exists, and offer `--reuse` or `--cleanup`.

### Step 2: Create the trial

```bash
git -C "<stoa>" worktree add -b "trial/vA.B" "<projects_dir>/stoa-trial-vA.B" main
```

This is the only command that changes Stoa: it adds one branch and one worktree. It never checks out,
commits, resets, merges or pushes anything in Stoa's main worktree.

### Step 3: Hand the checklist to the owner

Give the owner one message:

- **Where:** the worktree path and the branch.
- **How to start Dev** (from v0.4): in this repository, `uv run praxora`, then open `stoa-trial-vA.B` from
  the project list.

  Before v0.4 there is no Dev. The trial is the round trip itself, and the owner may look at the worktree in
  VS Code.
- **The checklist:** numbered, one line per check, and which ones Claude will verify read-only itself.
- **What to answer:** each check `confirmed`, `failed` with what happened, or `waived` with the reason.

Then wait for the owner's answers. Never record a check the owner has not answered, and never record one as
passed on Claude's own observation.

### Step 4: Record the answers

Write the **Owner trial** section of `specification/implementation/vA.B-testing.md`, in TESTING.md's
structure. Create the document with its title line if it does not exist, and never touch the other sections.

- **Build:** Praxora's commit. **Stoa:** branch, main's commit, worktree path.
- **One row per check:** `#`, the check, `confirmed`, `failed` or `waived`, and the owner's note.

A **failed** check is not recorded as the end of the trial:
1. The orchestrator fixes it on Praxora's branch (`fix(<area>): … (owner trial, PRAX-###)`, gates green,
   pushed).
2. The owner tries again in the same worktree, after restarting Dev.
3. The row is updated, and its note keeps the failure and names the fix commit.

The trial ends when every check is `confirmed` or `waived`.

### Step 5: Clean up

1. Show the owner what the trial worktree holds that is not on main: `git -C <worktree> status --short` and
   `git -C <stoa> log --oneline main..trial/vA.B`. The trial is throwaway by design; say what will be
   discarded.
2. Remove the trial:

   ```bash
   git -C "<stoa>" worktree remove --force "<projects_dir>/stoa-trial-vA.B"
   git -C "<stoa>" branch -D "trial/vA.B"
   git -C "<stoa>" worktree prune
   ```

3. **Verify read-only** that Stoa is back to its state of Step 1:
   - main's commit is unchanged;
   - the worktree list and the branch list are the same;
   - the main worktree's `status --porcelain` is the same.
4. Add the **Cleanup** line to the Owner trial section: worktree removed, branch deleted, main at {sha} before
   and after.
5. Commit `docs: vA.B owner trial`, with the running model's `Co-Authored-By` trailer, and push.

### Step 6: Report

Report:
- each check and its result;
- the fix commits made during the trial;
- the cleanup's verification.

Under `/ship-phase`, continue with closing the issues and the execution report (`execute-issues` Steps 3
and 5).

## Important Rules

- **Stoa's main branch is read-only.** In Stoa, the only commands that change anything are `worktree add -b
  trial/vA.B`, `worktree remove`, `branch -D trial/vA.B` and `worktree prune`. Never check out, commit,
  reset, merge, rebase, stash or push in Stoa.
- **Only the trial's own branch and worktree** are created or deleted, never another one.
- **Never push the trial branch, never merge it.**
- **Never touch Stable** (`uv tool install …`), whichever phase is tried.
- **The owner answers every check.** Claude's read-only checks support an answer; they never replace it.
- **Clean up every time.** A trial that cannot finish now still ends with `--cleanup` before the next one
  starts.
- **Paths quoted, git as separate arguments.** Never build a git command from an unquoted string.
