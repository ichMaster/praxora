---
name: execute-issues
description: Execute one phase's GitHub issues (label vA.B::phase) in waves by the issues file's dependency table - the issues of a wave run at once, each in a forked subagent that carries this session's full context and works in its own git worktree - then merge them one commit per issue, rerun the gates on the merged result, push, close, collect the owner's manual checks and write vA.B-execution-report.md.
---

# Skill: Execute GitHub Issues

Execute one phase's GitHub issues in **waves**, by the dependency table of the phase's issues file. A wave
is every open issue whose dependencies are done. The issues of a wave run at the same time, each in a
**forked subagent**: a copy of this session that starts with its full context (the specification, the
issues file, `CLAUDE.md`, this skill and the results of the earlier waves) and works in its **own git
worktree**. This session is the orchestrator:

- it plans the waves and starts the forks;
- it merges their commits one at a time, one commit per issue;
- it reruns the gates on the merged result;
- it pushes, closes the issues, collects the owner's checks and writes the execution report.

## Usage

```
/execute-issues <label|phase> [--issue PRAX-###] [--parallel N] [--sequential] [--dry-run]
```

The label is the phase label exactly as it appears on GitHub (`v0.5::phase`). A bare `v0.5` also works.

- `/execute-issues v0.5::phase`: every open issue of phase v0.5, in waves, at most three forks at once.
- `--parallel 5`: at most five forks at once.
- `--sequential`: no forks and no worktrees. This session runs the issues one at a time, in wave order, on
  the current branch. Use it when the session cannot fork, or to follow every step.
- `--issue PRAX-007`: that issue only, in this session, without a fork (its dependencies must be done).
- `--dry-run`: show the waves without changing anything.

## Instructions

### Step 0: Verify prerequisites

1. **Branch:** note the current branch. The forks start from its current commit, and their commits are
   merged back onto it.
2. **Clean tree:** run `git status`. If the only uncommitted files are this phase's issues file or GitHub
   report under `specification/implementation/`, commit them first (`docs: add vA.B issues`). Any other
   uncommitted change: stop and ask.
3. **GitHub:** `gh` is authenticated and the repo has a remote.
4. **Fetch the open issues:** `gh issue list --label "vA.B::phase" --state open --limit 100`.
5. **Read the phase files:** the issues file `specification/implementation/vA.B-issues.md`, and
   `vA.B-github-report.md` for the `PRAX-###` → `#number` mapping.
6. **Read the spec:** [specification/ROADMAP.md](../../../specification/ROADMAP.md) §vA.B (Goal, Tasks,
   DoD, Tests), [specification/ARCHITECTURE.md](../../../specification/ARCHITECTURE.md) (mechanisms and
   contracts), [specification/VISION.md](../../../specification/VISION.md) (non-goals),
   [specification/CONTRACTS.md](../../../specification/CONTRACTS.md) (the shapes of the routes, messages
   and files the phase touches), [specification/ACCESS.md](../../../specification/ACCESS.md) (the access
   table), `specification/TESTING.md` (from v0.2) and, for the page,
   [specification/UX.md](../../../specification/UX.md) (the screens and their states) and the design
   handoff in `specification/design/` (from v0.1), plus `CLAUDE.md`: the gates and the rules that are easy
   to break.
7. **Green baseline:** run the automated gates that apply (see `CLAUDE.md` **Acceptance gates**), so a
   later failure can be attributed. Never start on a red suite.
8. **Read everything before the first fork.** A fork starts with a copy of this session's context as it is
   at that moment. Read the files of steps 5 and 6 in full, not in excerpts, before Step 2, so that every
   fork starts with the phase's specification, the issues file and the baseline already in its context.
9. **Forks available:** the Agent tool with `subagent_type: "fork"` and `isolation: "worktree"`. If this
   session cannot start them, say so and run with `--sequential`.

### Step 1: Plan the waves

1. **Dependencies.** Read the `Dependencies` column of the issues file's **Issues Summary Table**; the
   Dependency Tree drawing must agree with it. If they disagree, stop and ask. Map each `PRAX-###` to its
   GitHub number from the issue titles (`PRAX-###: {title}`).
2. **Done.** An issue is done when it is closed on GitHub, or when its commit is already on the current
   branch (`git log --oneline --grep "^PRAX-###:"`), which covers an issue committed with `Refs #N` that
   waits for the owner's checks.
3. **Waves.**
   - Wave 1 is every open issue whose dependencies are all done.
   - Each later wave is every remaining issue whose dependencies are done once the earlier waves are
     merged.
   - An issue whose dependency failed is `blocked`.
4. **Shared files.** Two issues that change the same file cannot be in one wave: their commits would conflict
   on merge. Compare each issue's **Files** line, or the files its Description and "What needs to be done"
   name, and look in particular at the shared files: `app/server/access.toml`, `specification/ACCESS.md`,
   `specification/ARCHITECTURE.md`, `specification/CONTRACTS.md`, `pyproject.toml` and `tests/conftest.py`.
   Move the later issue in table order to the next wave, and say so in the plan. The merge step still catches
   what this check misses.
5. **Concurrency.** At most N forks run at once (`--parallel N`; three by default, the same bound as the
   farm in ARCHITECTURE §Agent farm). A wave larger than N runs in batches of N; a batch is merged before
   the next one starts.
6. **`ops` issues** (the owner's steps) are never forked. **Agree every dependency on one at the start**,
   before the first wave: for each `ops` issue that another issue depends on, ask the owner whether the
   step is already done (the `ops` issue is then closed as done) or at which point of the plan it will be
   done. The plan shows it there, and the run waits there only as agreed; nothing is asked mid-run. An
   `ops` issue that nothing depends on (the trial) waits for Step 3.
7. **`--issue`:** only that issue, in this session; its dependencies must be done.
8. **Resuming:** done issues are excluded, so a re-run resumes where the last one stopped.

Show the plan and ask for confirmation; under `/ship-phase` show it without asking, since the run's plan
was confirmed at its start. The owner steps of item 6 are agreed either way. With `--dry-run`, stop here.

```
Wave 1: PRAX-010 (the gate)
Wave 2: PRAX-011, PRAX-012   both depend only on PRAX-010
Wave 3: PRAX-013             depends on PRAX-011; moved from wave 2: it shares app/server/chat.py with PRAX-012
Owner:  PRAX-009 (ops)       agreed at the start: already done
Owner:  PRAX-014 (ops)       the trial, after the last wave
Forks:  at most 3 at once
```

### Step 2: Run each wave

#### 2a. Start the forks

Print `--- Wave k: PRAX-###, PRAX-### ---`. Note the current commit (`git rev-parse HEAD`). Then, **in one
message**, call the Agent tool once for each issue of the batch, so that they run at the same time:

- `subagent_type: "fork"`: the fork starts with this session's full context.
- `isolation: "worktree"`: the fork works in its own git worktree, made from the current commit, which
  already holds the earlier waves.
- `description`: `PRAX-### {short title}`.
- `prompt`: the fork brief below, with the issue's whole section from the issues file pasted in.

**The fork brief:**

```
You are a fork executing one issue, PRAX-### (#N), in your own git worktree. Execute it yourself; start
no further agents.

Base commit: {hash}. First check that your worktree's HEAD is this commit (git rev-parse HEAD); if it is
not, stop and report it.

{the issue's section from vA.B-issues.md, verbatim}

{only when the issue was sent back: the conflict or the red gate of the earlier attempt}

1. Implement the issue as the execute-issues rules "Implement" say, inside your worktree only.
2. Validate it as the rules "Validate" say: lint, tests and the acceptance criteria, in your worktree.
   Run the read-only checks you can. Do not ask the owner anything: list the Manual (owner) checks.
3. If the issue is unclear, do not guess: commit nothing and reply with status `question` and the
   question.
4. If the gates are green, make ONE commit as the rules "Commit" say: `Closes #N` when the issue has no
   Manual (owner) criteria, `Refs #N` when it has. If they are still red after your best effort, commit
   nothing.
5. Do not push, do not run gh, do not edit the issues file or any report, and do not write outside your
   worktree, except to append events to the main tree's tracking/runs/<run-id>/events.jsonl (from v0.3).
6. Reply with: status (committed / failed / question); the worktree path, branch and commit hash; the
   files changed; the gate results; the Manual (owner) checks still to do; the read-only checks you ran;
   any place where the code and ARCHITECTURE.md disagree.
```

Forks run in the background. Wait until every fork of the batch has reported; never act on a result that
has not arrived. While they run, change nothing in this working tree.

#### 2b. Merge, one issue at a time

Take the reports in table order. For each fork with status `committed`:

1. **Pick:** `git cherry-pick <hash>` onto the current branch. The issue stays one commit and the history
   stays linear, with no merge commits.
2. **Conflict:** `git cherry-pick --abort`. The issue is **sent back**: it runs again in the next wave as
   a new fork, on top of the merged result, with the conflict named in its brief.
3. **Gates on the merged result:** run lint and tests. If they are red, check that `HEAD` is the commit
   just picked and drop it with `git reset --hard HEAD~1`: the tree was clean before the pick and nothing
   is pushed yet. Then send the issue back the same way.
4. **Twice:** an issue sent back twice is `failed` (Step 4).
5. **Clean up:** once its commit is on the branch, or once it is sent back, remove the fork's worktree and
   branch (`git worktree remove <path>`, `git branch -D <branch>`). Only a failed fork's worktree is kept
   (Step 4).

A fork with status `question`: ask the owner, then run the issue again in the next wave with the answer
in its brief. Its dependents wait; the other issues go on.

#### 2c. Push and close

When every pick of the batch is done and the gates are green on the result, `git push`. Then, for each
issue merged in this batch:

- **No Manual (owner) criteria:** close the issue with a summary. If the push has already closed it
  through `Closes #N`, post the same summary with `gh issue comment` instead.

  ```bash
  gh issue close {number} --comment "$(cat <<'EOF'
  ## Implementation Summary

  **Commit:** {hash or "none (owner steps only)"}
  **Wave:** {k}
  **Files changed:** {count}

  ### What was done
  {bullets}

  ### Validation
  {lint / tests: pass, fail or n/a; manual: confirmed by owner}

  ### Acceptance criteria
  {checklist}
  EOF
  )"
  ```

- **Manual (owner) checks still to do:** leave the issue open, comment with the pending checklist and log
  it as `awaiting owner`. It counts as done for its dependents: its commit is merged with green gates.

#### 2d. Log progress

Print one status line per issue as its fork reports and as it is merged. Add to the execution log: the
issue id and title, the wave, the commit, the files, the gate results, the Manual (owner) checks and the
status (`completed` / `awaiting owner` / `sent back` / `failed` / `blocked`).

Then plan the next wave from what is done now, including the issues sent back, and repeat Step 2 until no
open issue is left but the `ops` issues, the `awaiting owner` ones and the failed or blocked ones.

#### `--sequential` and `--issue`

This session runs each issue itself, in wave order, on the current branch: Implement → Validate → Commit
→ `git push` → close it as in 2c. There is no fork, no worktree and no cherry-pick.

### The rules for each issue (forks and this session alike)

#### Implement

Follow `CLAUDE.md` and ARCHITECTURE.md. Route by component:

- **`app/main.py`:** the one process. It starts the server on `127.0.0.1` on a free port, opens the
  pywebview window on it at `/#<token>`, hands `vscode://` links to the operating system, and stops the
  server, the agent session and every terminal when the window closes.
- **`tracking/`** (from v0.3): the run monitor. `tracker/` and `hooks/` import only the standard library, and
  nothing in `tracking/` imports from `app/`; from v0.16 `app/` imports the tracker's reducer and nothing else
  from `tracking/`.
- **`app/server/`:** FastAPI, one module per concern (`auth.py`, `projects.py`, `chat.py`, `files.py`,
  `git.py`, `term.py`, `events.py`; later `documents.py`, `decisions.py`, `roadmap.py`, `runs.py`). The launch
  token on every `/api/*` route and every socket; a view of the project updates only after the owner's Update
  on the update notice (ARCHITECTURE §Change detection), while the chat, the Decisions queue (v0.14) and the
  Run panel (v0.16) are live; every path parameter under the path rule; every write and every git operation of
  a route follows the access table (`specification/ACCESS.md` = `app/server/access.toml`), and a new route or
  a new write updates both and the test in the same commit; git runs with an argument list, never a shell
  string. The chat session uses the Agent SDK with the project root as its working directory, the project and
  user setting sources, partial messages, and the tool-approval callback with the VS Code extension's
  permission model. The chat session and the terminals live on the server and outlive a page's connection.
  Keep the decisions pure so they test with plain data.
- **`app/web/`:** plain JavaScript, no framework, no bundler, no CDN; the libraries are vendored in
  `app/web/vendor/`. The page renders what the server sends, does what [UX.md](../../../specification/UX.md)
  describes, looks as the design handoff in `specification/design/` shows, and must also work in an
  ordinary browser.
  Agent replies, files and diffs are rendered as text, highlighted code or Markdown without raw HTML.
- **Contract changes** (ARCHITECTURE.md §Contracts) update ARCHITECTURE.md, `specification/CONTRACTS.md`
  and the test that pins the contract, in the same commit.
- **Scope:** stay inside the issue, the phase and v0's out-of-scope list; don't add what no phase asks
  for. Follow the existing style.

#### Validate

1. **Lint:** `uv run ruff check .` must be clean.
2. **Tests:** `uv run pytest` must exit 0. Every code issue adds or extends tests. The Agent SDK is faked,
   git runs against a temporary repository, and no test touches the network or a paid API. Tests must
   pass when several worktrees run them at once: temporary folders only, port 0, nothing written to
   `~/.praxora` or the real projects folder. `uv run` creates each worktree's own environment on first
   use.
3. **Manual (owner) criteria:**
   - **Your share:** run the read-only checks you can from the terminal (a port or process left behind, a
     file present).
   - **The owner's share:** list the rest; Step 3 asks the owner once, after the last wave.
   - **Live Claude sessions** started for a check happen only when the owner asks.
   - **Recording:** record each item as `confirmed by owner` or `pending owner`, never as `pass` on your own.
4. **Acceptance criteria:** walk each criterion against the phase DoD in ROADMAP.md §vA.B.

Gates that don't apply yet (there is no `pyproject.toml` before v0.2 lands it) are recorded as `n/a`. Never
commit on a red gate.

#### Commit

```bash
git add {specific files created or modified}
git commit -m "$(cat <<'EOF'
PRAX-###: {title}

{1-2 sentence summary of what was implemented}

Closes #{github-issue-number}

Co-Authored-By: <the running model's trailer> <noreply@anthropic.com>
EOF
)"
```

- **Manual checks still pending:** write `Refs #N` instead of `Closes #N`, so that pushing doesn't close an
  issue the owner hasn't verified.
- **`ops` issue with no repo artifact:** it has no commit; Step 3 closes it once the owner confirms.

### Step 3: The owner's checks, once, after the last wave

Collect the Manual (owner) checks of every `awaiting owner` issue and the steps of the `ops` issues into
one numbered checklist, with the commit to try. When `ship-phase` runs this skill, this step is its step
4 (the owner tries it): hand the list over and continue there.

- **Where:** as the phase's Manual (owner) DoD says. For v0.4–v0.15: Dev (`uv run praxora`) on a Stoa trial
  branch in a separate worktree. **Run `/owner-trial vA.B`**: it makes the branch and the worktree, hands
  the checklist over, records each answer in the Owner trial section of `vA.B-testing.md`, and removes the
  worktree with its branch. v0.1 is the static page, opened from the file in a browser next to the handoff;
  v0.2–v0.3 have no application to try (TESTING.md and the testing skills; the dashboard); v0.16 is tried
  with this repository open in Dev. Never touch Stoa's main branch or Stable.
- **Recording:** each check is `confirmed by owner`, `waived` or `pending owner`.
- **Confirmed or waived:** close the issue with the summary of 2c.
- **A check fails:** fix it on the current branch, one commit with gates green
  (`fix(<area>): … (owner trial, PRAX-###)`), push, and ask again.

### Step 4: Handle failures

- **A fork failed:** it committed nothing. Keep its worktree for inspection and name its path in the log.
  Comment on the GitHub issue with what failed. Its dependents are `blocked`.
- **This session failed** (`--sequential`, `--issue`, or a fix in Step 3): do not commit broken code.
  Revert with `git checkout -- .` for tracked files, and delete **by name** the new files this issue
  created. Never `git clean`.
- **Never** run `git reset --hard` beyond dropping the one commit just picked in 2b.
- Log the failure, and ask the user whether to go on with the issues that don't depend on the failed one,
  or stop.

### Step 4b: No automatic version bump

Never change `VERSION`, `RELEASE.txt`, `pyproject.toml`'s version or tags here. That is `/release-version`,
on explicit confirmation. A phase with failed, blocked, remaining or `awaiting owner` issues is **not**
releasable; say so in the report.

### Step 5: Write the execution report

Write `specification/implementation/vA.B-execution-report.md`:

```markdown
# Phase vA.B — Execution Report

**Date:** {date}
**Branch:** {branch}
**Label:** vA.B::phase
**Target release:** vA.B.0
**Executed by:** Claude Code ({N} forks at most, or sequential)

## Summary

| Status | Count |
|--------|-------|
| Completed | {n} |
| Awaiting owner | {n} |
| Failed | {n} |
| Blocked | {n} |
| Remaining | {n} |

## Waves

| Wave | Issues | Merged | Sent back |
|------|--------|--------|-----------|
| 1 | PRAX-010 | PRAX-010 | — |
| 2 | PRAX-011, PRAX-012 | PRAX-011 | PRAX-012 (conflict in app/server/chat.py) |

## Issues

| # | PRAX ID | Title | Wave | Status | Commit | Files | Gates | Manual |
|---|---------|-------|------|--------|--------|-------|-------|--------|
| 1 | PRAX-010 | ... | 1 | completed | a1b2c3d | 4 | lint ✓ tests ✓ | confirmed |

## Detailed Results

### PRAX-010: ...
**Status:** completed · **Wave:** 1 · **Commit:** a1b2c3d · **GitHub:** #5
**Gates:** [x] lint · [x] tests (on the merged result)
**Manual (owner):** {each check: confirmed by owner / waived / pending owner}

## Next Steps
{remaining, blocked or awaiting-owner issues, their dependencies, any kept worktree, and whether the phase is
releasable}
```

Commit the report (`docs: vA.B execution report`, with the trailer) and push.

## Important Rules

- **Waves by the dependency table.** An issue starts only when each of its dependencies is closed or has
  its commit merged with green gates. The issues of one wave change no file in common.
- **A fork carries the full context and works only in its worktree.** It never pushes, never runs `gh`,
  never asks the owner and never starts agents. This session alone merges, pushes, and talks to GitHub
  and the owner.
- **Merge one issue at a time**, by cherry-pick, and run the gates on the merged result after each.
- **One issue = one commit.** Never mix work across ids; no merge commits. A fix from the owner's trial is
  its own `fix(…)` commit.
- **At most N forks at once** (`--parallel N`, three by default).
- **No broken code.** Commit only when the gates that apply are green.
- **Tests ship with the feature.** The Agent SDK is faked, git runs against a temporary repository, no
  test or gate calls the network or a paid API, and tests run in several worktrees at once.
- **Manual checks need the owner.** Never report a manual DoD check as passed without the owner's
  confirmation, and never `Closes #N` an issue with pending owner checks.
- **Contracts stay stable.** A contract change updates ARCHITECTURE.md, CONTRACTS.md and its pinning test
  in the same commit.
- **Security invariants:**
  - The server binds to `127.0.0.1` only, and the launch token guards every `/api/*` route and every
    socket. The token reaches the page only in the URL fragment, never in a query string.
  - Every path parameter is resolved against the project root and rejected if it leaves it.
  - No route changes the git state of an existing repository, and no route writes beyond the access
    table (the clone route creates a new repository in the projects folder; the decision routes write
    their two files). The agent writes through approved tool calls or the permission mode the owner
    chose; the owner writes through the terminals.
  - No code path approves a tool call for the owner; approval comes from the owner's answer or the
    permission mode they chose.
  - The session runs on the owner's Claude subscription, never an API key: the CLI's environment is
    cleared of `ANTHROPIC_*` and `CLAUDE_CODE_USE_*`, and the session stops unless `system/init` reports
    `apiKeySource == "none"`.
- **Secrets stay out:**
  - The launch token and Claude credentials never go into logs, argv, commits or issue comments.
  - Never print `.env` or any credential file. To check that a value is set, test it without echoing it.
- **Stoa stays separate.** Praxora imports nothing from Stoa; a trial never touches Stoa's main branch.
- **Ask on ambiguity.** If an issue is unclear, ask rather than guess; a fork replies with a question
  instead.
- **Progress updates.** Print a status line when a wave starts, as each fork reports and after each merge.
