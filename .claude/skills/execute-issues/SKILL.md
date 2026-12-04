---
name: execute-issues
description: Execute one phase's GitHub issues (label vA.B::phase) sequentially in dependency order - implement, run the acceptance gates, get owner confirmation for manual DoD checks, commit, push, close - then write vA.B-execution-report.md.
---

# Skill: Execute GitHub Issues

Execute one phase's GitHub issues sequentially. For each one: implement, validate, commit, push and close.
Then write an execution report.

## Usage

```
/execute-issues <label|phase> [--issue PRAX-###] [--dry-run]
```

The label is the phase label exactly as it appears on GitHub (`v0.2::phase`). A bare `v0.2` also works.

- `/execute-issues v0.2::phase`: execute every open issue of phase v0.2.
- `/execute-issues v0.2::phase --issue PRAX-007`: one issue (its dependencies must already be closed).
- `/execute-issues v0.2::phase --dry-run`: show the execution plan without changing anything.

## Instructions

### Step 0: Verify prerequisites

1. **Branch:** note the current branch.
2. **Clean tree:** run `git status`. If the only uncommitted files are this phase's issues file or GitHub
   report under `specification/implementation/`, commit them first (`docs: add vA.B issues`). Any other
   uncommitted change: stop and ask.
3. **GitHub:** `gh` is authenticated and the repo has a remote.
4. **Fetch the open issues:** `gh issue list --label "vA.B::phase" --state open --limit 100`.
5. **Read the phase files:** the issues file `specification/implementation/vA.B-issues.md`, and
   `vA.B-github-report.md` for the `PRAX-###` → `#number` mapping.
6. **Read the spec:** [specification/ROADMAP.md](../../../specification/ROADMAP.md) §vA.B (Goal, Tasks,
   DoD, Tests), [specification/ARCHITECTURE.md](../../../specification/ARCHITECTURE.md) (mechanisms and
   contracts) and [specification/VISION.md](../../../specification/VISION.md) (non-goals), plus `CLAUDE.md`:
   the gates and the rules that are easy to break.
7. **Green baseline:** run the automated gates that apply (see `CLAUDE.md` **Acceptance gates**), so a
   later failure can be attributed. Never start on a red suite.

### Step 1: Build the execution queue

- **Order:** parse `PRAX-###` ids from the issue titles (`PRAX-###: {title}`) and order them by the issues
  file's Dependency Tree. Issues with no unmet dependency go first.
- **Resuming:** closed issues are already excluded (`--state open`), so a re-run resumes where the last one
  stopped.
- **`--issue`:** execute only that issue, after checking that its dependencies are closed.

Show the plan and ask for confirmation. With `--dry-run`, stop here.

### Step 2: Execute each issue (loop)

#### 2a. Announce

Print `--- Starting PRAX-###: {title} ---`.

#### 2b. Read the issue

Read its detailed section in the issues file: what needs to be done and the acceptance criteria.

#### 2c. Implement

Follow `CLAUDE.md` and ARCHITECTURE.md. Route by component:

- **`app/main.py`:** the one process. It starts the server on `127.0.0.1` on a free port, opens the
  pywebview window on it, and stops the server, the agent session and the terminal when the window closes.
- **`app/server/`:** FastAPI, one module per concern (`auth.py`, `chat.py`, `files.py`, `git.py`,
  `term.py`; later `documents.py`, `decisions.py`, `roadmap.py`). The launch token on every `/api/*` route
  and both sockets; every path parameter under the path rule; the git service runs only `log`, `show`,
  `diff` and `status`, with an argument list, never a shell string. The chat session uses the Agent SDK
  with the project root as its working directory, the project and user setting sources, partial messages,
  and the tool-approval callback. Keep the decisions pure so they test with plain data.
- **`app/web/`:** plain JavaScript, no framework, no bundler, no CDN; the libraries are vendored in
  `app/web/vendor/`. The page renders what the server sends and must also work in an ordinary browser.
  Agent replies, files and diffs are rendered as text, highlighted code or Markdown without raw HTML.
- **Contract changes** (ARCHITECTURE.md §Contracts) update ARCHITECTURE.md and the test that pins the
  contract, in the same commit.
- **Scope:** stay inside the phase and outside v0's out-of-scope list; don't add what no phase asks for.
  Follow the existing style.

#### 2d. Validate

1. **Lint:** `uv run ruff check .` must be clean.
2. **Tests:** `uv run pytest` must exit 0. Every code issue adds or extends tests. The Agent SDK is faked,
   git runs against a temporary repository, and no test touches the network or a paid API.
3. **Manual (owner) criteria:**
   - **Your share:** run the read-only checks you can from the terminal (a port or process left behind, a
     file present).
   - **The owner's share:** for the rest, print a numbered checklist and ask the owner to perform and
     confirm it. From `v0.3.0` on, the owner runs the dev copy on a Stoa trial branch in a separate
     worktree; before that, on a Stoa checkout. Never touch Stoa's main branch or the stable copy.
   - **Live Claude sessions** started for a check happen only when the owner asks.
   - **Recording:** record each item as `confirmed by owner` or `pending owner`, never as `pass` on your own.
4. **Acceptance criteria:** walk each criterion against the phase DoD in ROADMAP.md §vA.B.

Gates that don't apply yet (there is no `pyproject.toml` before v0.1 lands it) are recorded as `n/a`. Never
commit on a red gate.

#### 2e. Commit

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
- **`ops` issue with no repo artifact:** it has no commit; go straight to 2g once the owner confirms.

#### 2f. Push

`git push`.

#### 2g. Close or hold the issue

- **All criteria met:** close the issue with a summary.

  ```bash
  gh issue close {number} --comment "$(cat <<'EOF'
  ## Implementation Summary

  **Commit:** {hash or "none (owner steps only)"}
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

- **Owner checks still pending:** leave the issue open. Comment with the pending checklist, mark it
  `awaiting owner` in the log, and continue with issues that don't depend on it.

#### 2h. Log progress

Add to the execution log: the issue id and title, commit, files, gate results, manual checks, and status
(`completed` / `awaiting owner` / `failed` / `skipped`).

### Step 3: Handle failures

If implementation or validation fails:

1. Do not commit broken code.
2. Revert: `git checkout -- .` for tracked files, and delete **by name** the new files this issue created.
   Never `git clean`.
3. Comment on the GitHub issue explaining what failed.
4. Log the failure.
5. Ask the user whether to continue with the next issue (if nothing depends on the failed one) or stop.

### Step 3b: No automatic version bump

Never change `VERSION`, `RELEASE.txt`, `pyproject.toml`'s version or tags here. That is `/release-version`,
on explicit confirmation. A phase with failed, skipped or `awaiting owner` issues is **not** releasable;
say so in the report.

### Step 4: Write the execution report

Write `specification/implementation/vA.B-execution-report.md`:

```markdown
# Phase vA.B — Execution Report

**Date:** {date}
**Branch:** {branch}
**Label:** vA.B::phase
**Target release:** vA.B.0
**Executed by:** Claude Code

## Summary

| Status | Count |
|--------|-------|
| Completed | {n} |
| Awaiting owner | {n} |
| Failed | {n} |
| Skipped | {n} |
| Remaining | {n} |

## Issues

| # | PRAX ID | Title | Status | Commit | Files | Gates | Manual |
|---|---------|-------|--------|--------|-------|-------|--------|
| 1 | PRAX-001 | ... | completed | a1b2c3d | 4 | lint ✓ tests ✓ | confirmed |

## Detailed Results

### PRAX-001: ...
**Status:** completed · **Commit:** a1b2c3d · **GitHub:** #5
**Gates:** [x] lint · [x] tests
**Manual (owner):** {each check: confirmed by owner / pending owner}

## Next Steps
{remaining or awaiting-owner issues, their dependencies, and whether the phase is releasable}
```

Commit the report (`docs: vA.B execution report`, with the trailer) and push.

## Important Rules

- **One issue at a time**, in dependency order. Never start an issue whose dependencies aren't closed.
- **One issue = one commit.** Never mix work across ids.
- **No broken code.** Commit only when the gates that apply are green.
- **Tests ship with the feature.** The Agent SDK is faked, git runs against a temporary repository, and no
  test or gate calls the network or a paid API.
- **Manual checks need the owner.** Never report a manual DoD check as passed without the owner's
  confirmation, and never `Closes #N` an issue with pending owner checks.
- **Contracts stay stable.** A contract change updates ARCHITECTURE.md and its pinning test in the same
  commit.
- **Security invariants:**
  - The server binds to `127.0.0.1` only, and the launch token guards every `/api/*` route and both
    sockets.
  - Every path parameter is resolved against the project root and rejected if it leaves it.
  - No git write and no file write from the interface; the agent writes only through approved tool calls,
    the owner through the terminal.
  - No code path approves a tool call for the owner; approval comes from the owner's answer or the
    permission mode they chose.
- **Secrets stay out:**
  - The launch token and Claude credentials never go into logs, argv, commits or issue comments.
  - Never print `.env` or any credential file. To check that a value is set, test it without echoing it.
- **Stoa stays separate.** Praxora imports nothing from Stoa; a trial never touches Stoa's main branch.
- **Ask on ambiguity.** If an issue is unclear, ask rather than guess.
- **Progress updates.** Print a short status line after each issue.
