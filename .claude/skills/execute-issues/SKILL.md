---
name: execute-issues
description: Execute one phase's GitHub issues (label vA.B::phase) in waves by the issues file's dependency table - the issues of a wave run at once, each in a forked subagent that carries this session's full context and works in its own git worktree - then merge them one commit per issue, rerun the gates on the merged result, push, close, collect the owner's manual checks and write vA.B-execution-report.md. Paths, gates, the issue prefix and the fork count come from .claude/pipeline/config.yaml. Use it for requests such as "implement phase vA.B", "execute the issues of vA.B", "work through the open issues", "run the next wave".
---

# Skill: Execute GitHub Issues

Execute one phase's GitHub issues in **waves**, by the dependency table of the phase's issues file. A wave
is every open issue whose dependencies are done. The issues of a wave run at the same time, each in a
**forked subagent**: a copy of this session that starts with its full context (the specification, the
issues file, `CLAUDE.md`, the pipeline configuration and guide, this skill and the results of the earlier
waves) and works in its **own git worktree**. This session is the orchestrator:

- it plans the waves and starts the forks;
- it merges their commits one at a time, one commit per issue;
- it reruns the gates on the merged result;
- it pushes, closes the issues, collects the owner's checks and writes the execution report.

## Configuration

Read `.claude/pipeline/config.yaml` before anything else. This skill names no project, path or command:

| Here | In the configuration |
|---|---|
| `{prefix}` | `issues.prefix`: issue ids are `{prefix}-###` |
| `{impl}` | `spec.implementation`, the folder of the per-phase documents |
| the gates | every command in `gates`; all must be green to commit |
| the specification | the `spec` paths: the roadmap, the architecture, the vision, the contracts document, the access table, the testing strategy, the UX document, the design handoff |
| the shared files | `shared_files`: two issues that change one never run in the same wave |
| the fork count | `execute_issues.max_parallel_forks`, unless `--parallel` or `--sequential` |
| the attempts an issue gets | `execute_issues.max_attempts_per_issue`: a conflict or a red gate sends an issue back until it has had this many attempts |
| the tests a fork runs | `execute_issues.tests_in_each_fork`: `all`, the `gates.tests` command; or `changed_files`, the tests of the files the issue changed, through `commands.test_one` |
| when the gates run on the merged result | `execute_issues.gates_on_merged_result`: `after_each_issue`, after every pick; or `once_per_batch`, once after the batch's picks |
| the run's preset | `--preset <name>`, which `ship-phase` passes from its run: each value of `ship_phase_presets.<name>` replaces the same value of `ship_phase_steps` or `execute_issues` for this call, and the rest keep the configuration's; without it, the configuration's own |
| the run monitor's log | `runs.dir`, in the orchestrator's working tree, which a fork's events reach too |
| `{emit}` | `runs.emit`: the command that appends one event to the active run's log |
| the release files | `release.version_file`, `release.notes_file`, `release.manifest` |
| the optional skill for a failure | `optional_skills.failure`, when it is set and the session lists the skill |
| the decisions | the `decision` skill, over `decisions.log`; this session only |

The guide (`project.guide`): section **Implement** says how each component is built, **Tests** what every test
keeps to, **Security** the invariants every issue keeps, **Owner trial** where each phase is tried, and
**Decisions** which answers of the owner are records.

## Usage

```
/execute-issues <label|phase> [--issue {prefix}-###] [--parallel N] [--sequential] [--preset <name>] [--dry-run]
```

The label is the phase label exactly as it appears on GitHub (`vA.B::phase`). A bare `vA.B` also works.

- `/execute-issues vA.B::phase`: every open issue of phase vA.B, in waves, at most
  `execute_issues.max_parallel_forks` forks at once.
- `--parallel 5`: at most five forks at once.
- `--sequential`: no forks and no worktrees. This session runs the issues one at a time, in wave order, on
  the current branch. Use it when the session cannot fork, or to follow every step.
- `--issue {prefix}-007`: that issue only, in this session, without a fork (its dependencies must be done).
- `--dry-run`: show the waves without changing anything.
- `--preset <name>`: read the settings with that preset of `ship_phase_presets` applied; `ship-phase` passes
  its run's.

## Instructions

### Step 0: Verify prerequisites

1. **Branch:** note the current branch. The forks start from its current commit, and their commits are
   merged back onto it.
2. **Clean tree:** run `git status`. If the only uncommitted files are this phase's issues file or GitHub
   report in `{impl}`, commit them first (`docs: add vA.B issues`). Any other uncommitted change: stop and
   ask.
3. **GitHub:** `gh` is authenticated and the repo has a remote.
4. **Fetch the open issues:** `gh issue list --label "vA.B::phase" --state open --limit 100`.
5. **Read the phase files:** the issues file `{impl}vA.B-issues.md`, and `{impl}vA.B-github-report.md` for
   the `{prefix}-###` → `#number` mapping.
6. **Read the spec:** the roadmap §vA.B (Goal, Tasks, DoD, Tests), the architecture (mechanisms and
   contracts), the vision (non-goals), the contracts document (the shapes the phase touches), the access
   table, the testing strategy and, for the user interface, the UX document (the screens and their states)
   and the design handoff, plus `CLAUDE.md` and the guide: the rules that are easy to break.
7. **Green baseline:** run the gates, so a later failure can be attributed. Never start on a red suite.
8. **Read everything before the first fork.** A fork starts with a copy of this session's context as it is
   at that moment. Read the files of steps 5 and 6 in full, not in excerpts, before Step 2, so that every
   fork starts with the phase's specification, the issues file and the baseline already in its context.
9. **Forks available:** the Agent tool with `subagent_type: "fork"` and `isolation: "worktree"`. If this
   session cannot start them, say so and run with `--sequential`.

### Step 1: Plan the waves

1. **Dependencies.** Read the `Dependencies` column of the issues file's **Issues Summary Table**; the
   Dependency Tree drawing must agree with it. If they disagree, stop and ask. Map each `{prefix}-###` to its
   GitHub number from the issue titles (`{prefix}-###: {title}`).
2. **Done.** An issue is done when it is closed on GitHub, or when its commit is already on the current
   branch (`git log --oneline --grep "^{prefix}-###:"`), which covers an issue committed with `Refs #N` that
   waits for the owner's checks.
3. **Waves.**
   - Wave 1 is every open issue whose dependencies are all done.
   - Each later wave is every remaining issue whose dependencies are done once the earlier waves are
     merged.
   - An issue whose dependency failed is `blocked`.
4. **Shared files.** Two issues that change the same file cannot be in one wave: their commits would conflict
   on merge. Compare each issue's **Files** line, or the files its Description and "What needs to be done"
   name, and look in particular at the `shared_files`. Move the later issue in table order to the next wave,
   and say so in the plan. The merge step still catches what this check misses.
5. **Concurrency.** At most N forks run at once (`--parallel N`; `execute_issues.max_parallel_forks` by
   default). A wave larger than N runs in batches of N; a batch is merged before the next one starts.
6. **`ops` issues** (the owner's steps) are never forked. **Agree every dependency on one at the start**,
   before the first wave: for each `ops` issue that another issue depends on, ask the owner whether the
   step is already done (the `ops` issue is then closed as done) or at which point of the plan it will be
   done. The plan shows it there, and the run waits there only as agreed; nothing is asked mid-run. Each
   agreement is a record (`/decision record`, with the `ops` issue as an `issue` link), committed at once,
   alone, before the first wave. An `ops` issue that nothing depends on (the trial) waits for Step 3.
7. **`--issue`:** only that issue, in this session; its dependencies must be done.
8. **Resuming:** done issues are excluded, so a re-run resumes where the last one stopped.

Show the plan and ask for confirmation; under `/ship-phase` show it without asking, since the run's plan
was confirmed at its start. The owner steps of item 6 are agreed either way. With `--dry-run`, stop here.

```
Wave 1: {prefix}-010 (the gate)
Wave 2: {prefix}-011, {prefix}-012   both depend only on {prefix}-010
Wave 3: {prefix}-013                 depends on {prefix}-011; moved from wave 2: it shares {file} with {prefix}-012
Owner:  {prefix}-009 (ops)           agreed at the start: already done
Owner:  {prefix}-014 (ops)           the trial, after the last wave
Forks:  at most N at once
```

### Step 2: Run each wave

Each transition of a wave and of an issue is an event in the run monitor's log (§Events, below).

#### 2a. Start the forks

Print `--- Wave k: {prefix}-###, {prefix}-### ---` and write `wave.start`. Note the current commit (`git
rev-parse HEAD`). Then, **in one message**, call the Agent tool once for each issue of the batch, so that they
run at the same time, and write each issue's `issue.start` with the fork's agent id as the Agent tool returns
it:

- `subagent_type: "fork"`: the fork starts with this session's full context.
- `isolation: "worktree"`: the fork works in its own git worktree, made from the current commit, which
  already holds the earlier waves.
- `description`: `{prefix}-### {short title}`.
- `prompt`: the fork brief below, with the issue's whole section from the issues file pasted in.

**The fork brief:**

```
You are a fork executing one issue, {prefix}-### (#N), in your own git worktree. Execute it yourself; start
no further agents.

Base commit: {hash}. First check that your worktree's HEAD is this commit (git rev-parse HEAD); if it is
not, stop and report it.

{the issue's section from vA.B-issues.md, verbatim}

{only when the issue was sent back: the conflict or the red gate of the earlier attempt}

1. Implement the issue as the execute-issues rules "Implement" say, inside your worktree only.
2. Validate it as the rules "Validate" say: the gates and the acceptance criteria, in your worktree, the
   tests as {tests_in_each_fork} says. Run the read-only checks you can. Do not ask the owner anything: list the
   Manual (owner) checks.
3. If the issue is unclear, do not guess: commit nothing and reply with status `question` and the
   question.
4. If the gates are green, make ONE commit as the rules "Commit" say: `Closes #N` when the issue has no
   Manual (owner) criteria, `Refs #N` when it has. If they are still red after your best effort, commit
   nothing.
5. Do not push, do not run gh, do not run /decision or write the decision log or its document, do not
   edit the issues file or any report, and do not write outside your worktree, except to append events to
   the run monitor's log in the orchestrator's tree (step 6).
6. Write your events with {emit}, run from your worktree: it finds the orchestrator's working tree through
   git and appends to its log, never to a log of your own. Each is one call,
   {emit} <type> --emitter skill:execute-issues --scope {scope} --status S --data '<JSON object>':
   issue.implement.end (ok or fail; files_changed, the count of files changed) when the implementation is
   done; issue.validate.end (ok or fail; attempt {attempt}, pytest {passed, failed, duration_s}, ruff
   {errors}) after each run of the gates; issue.commit (ok; sha, files, the count of files in the commit)
   after the commit. The command always exits 0, and you go on whatever it prints; but a line it prints after `refused: ` names an event it did not write and why: correct that event and send it once more.
7. Reply with: status (committed / failed / question); the worktree path, branch and commit hash; the
   files changed; the gate results; the Manual (owner) checks still to do; the read-only checks you ran;
   any place where the code and the architecture disagree. When failed, also: what was expected, what
   happened (the failing test or gate and its message), the steps that reproduce it, and the cause as far
   as you found it.
```

In the brief, `{tests_in_each_fork}` is `all: the whole tests gate` or `changed_files: the lint gate, and only
the tests of the files you changed (the test files you added or changed, and those of the modules you
changed), run with` followed by `commands.test_one`, as `execute_issues.tests_in_each_fork` sets; `{emit}` is
the configured command, `{scope}` the issue's scope
(`version=vA,phase=vA.B,step=execute-issues,wave=k,issue={prefix}-###`) and `{attempt}` its attempt: 1, then
one more each time it is sent back, up to `execute_issues.max_attempts_per_issue`.

Forks run in the background. Wait until every fork of the batch has reported; never act on a result that
has not arrived. While they run, change nothing in this working tree.

#### 2b. Merge, one issue at a time

Take the reports in table order. For each fork with status `committed`:

1. **Pick:** `git cherry-pick <hash>` onto the current branch. The issue stays one commit and the history
   stays linear, with no merge commits.
2. **Conflict:** `git cherry-pick --abort`. The issue is **sent back**: it runs again in the next wave as
   a new fork, on top of the merged result, with the conflict named in its brief.
3. **Gates on the merged result**, as `execute_issues.gates_on_merged_result` sets:
   - `after_each_issue`: run the gates after this pick. If they are red, check that `HEAD` is the commit just
     picked and drop it with `git reset --hard HEAD~1`: the tree was clean before the pick and nothing is
     pushed yet. Then send the issue back the same way, with a failure record (Step 4).
   - `once_per_batch`: pick every committed issue of the batch first (each conflict sent back as in item 2),
     then run the gates once on the result. Green: every pick of the batch is merged. Red: check that the
     commits since the batch's base commit (noted in 2a) are only the batch's picks, return to it with `git
     reset --hard <base>`, and pick the batch again as `after_each_issue` does, so the red gate names its
     issue.
4. **The last attempt:** an issue sent back when it has had `execute_issues.max_attempts_per_issue` attempts
   is `failed` (Step 4).
5. **Clean up:** once its commit is on the branch, or once it is sent back, remove the fork's worktree and
   branch (`git worktree remove <path>`, `git branch -D <branch>`). Only a failed fork's worktree is kept
   (Step 4).
6. **Events:** `issue.merged` once the pick is on the branch with green gates; `issue.sent_back` and
   `issue.end` `fail` for an issue sent back; `issue.failed` and `issue.end` `fail` for a failed one.

A fork with status `question`: ask the owner, record the answer (`/decision record`, with the issue as an
`issue` link, committed at once, alone), then run the issue again in the next wave with the answer in its
brief. Its dependents wait; the other issues go on. Write `issue.question` with the question, then `issue.end`
`skip`; the issue's next run starts with a new `issue.start`.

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
  {each gate: pass, fail or n/a; manual: confirmed by owner}

  ### Acceptance criteria
  {checklist}
  EOF
  )"
  ```

- **Manual (owner) checks still to do:** leave the issue open, comment with the pending checklist and log
  it as `awaiting owner`. It counts as done for its dependents: its commit is merged with green gates.

Then write, for each issue closed, `issue.closed` and `issue.end` `ok`; for each one awaiting the owner,
`issue.end` `held`; and last, `wave.end` with the batch's issues merged and sent back.

#### 2d. Log progress

Print one status line per issue as its fork reports and as it is merged. Add to the execution log: the
issue id and title, the wave, the commit, the files, the gate results, the Manual (owner) checks and the
status (`completed` / `awaiting owner` / `sent back` / `failed` / `blocked`).

Then plan the next wave from what is done now, including the issues sent back, and repeat Step 2 until no
open issue is left but the `ops` issues, the `awaiting owner` ones and the failed or blocked ones.

#### `--sequential` and `--issue`

This session runs each issue itself, in wave order, on the current branch: Implement → Validate → Commit
→ `git push` → close it as in 2c. There is no fork, no worktree and no cherry-pick. It writes each issue's
events itself, the fork's included: `issue.start` with `fork` `null`, and no `wave` in the scope and no
`wave.*` events, since no wave runs at once.

### Events

While a run is active (`ship-phase` starts it), every transition is one event in the run monitor's log. The
contracts document (`spec.contracts`, §The event log) gives the catalogue. Each event is one call:

```
{emit} <type> --emitter skill:execute-issues --scope <key=value,…> [--status S] [--data '<JSON object>']
```

- **The scope:** `version` (`vA`), `phase` (`vA.B`), `step` (`execute-issues`; `owner-trial` for the issues
  Step 3 closes under `ship-phase`), `issue` (`{prefix}-###`), and `wave` (k, from 1) when the issues run in
  waves. A `wave.*` event has no `issue`; a blocked issue has no `wave`, and neither has an issue Step 3
  closes, since no wave is open in the owner's trial.
- **Never a stop.** The command always exits 0, and with no active run it writes nothing. Whatever it prints,
  the step goes on; but a line it prints after `refused: ` names an event it did not write and why: correct that event and send it once more, at once, before the next event of its scope: a wave or an issue
  whose start was refused is never opened, and the monitor sets aside every later event of it.
- **A `*.start` event has no status:** `wave.start` and `issue.start` are written without `--status`.

| When | Event | Written by | Status; data |
|---|---|---|---|
| a wave or a batch starts (2a) | `wave.start` | this session | no status; `issues`: the ids |
| a fork starts, or this session starts an issue | `issue.start` | this session | no status; `size`, `area`, `fork`: the agent id, `null` without a fork |
| the implementation is done | `issue.implement.end` | the fork | `ok` or `fail`; `files_changed`: the count |
| each run of the gates | `issue.validate.end` | the fork | `ok` or `fail`; `attempt`, `pytest` `{passed, failed, duration_s}` (the tests gate), `ruff` `{errors}` (the lint gate) |
| the commit | `issue.commit` | the fork | `ok`; `sha`, `files`: the count |
| the pick is on the branch with green gates (2b) | `issue.merged` | this session | `ok`; `sha` on the branch |
| a conflict, or a red gate after the pick (2b) | `issue.sent_back`, then `issue.end` | this session | `fail`; `reason` (`conflict` or `red_gate`), `attempt`; then `attempts` |
| a fork failed, or an issue sent back after its last attempt (`execute_issues.max_attempts_per_issue`) | `issue.failed`, then `issue.end` | this session | `fail`; `attempt`, `reason`; then `attempts` |
| a fork asked a question | `issue.question`, then `issue.end` | this session | `held`; `question`; then `skip`, `attempts` |
| a dependency failed | `issue.blocked` | this session | `skip`; `blocked_by` |
| the issue is closed on GitHub (2c, Step 3) | `issue.closed` | this session | `ok`; `gh_number` |
| merged and closed, or merged and awaiting the owner | `issue.end` | this session | `ok` or `held`; `attempts` |
| the batch is merged, pushed and closed (2c) | `wave.end` | this session | `ok`; `merged` and `sent_back`: the ids |

### The rules for each issue (forks and this session alike)

#### Implement

- Follow `CLAUDE.md`, the architecture and the guide's **Implement** section: how each component is built.
- Keep every invariant of the guide's **Security** section.
- **Contract changes** (the architecture's §Contracts) update the architecture, the contracts document and
  the test that pins the contract, in the same commit.
- **Scope:** stay inside the issue, the phase and the version's out-of-scope list; don't add what no phase
  asks for. Follow the existing style.

#### Validate

1. **Gates:** every command in `gates` must be green. A fork with `execute_issues.tests_in_each_fork`
   `changed_files` runs the lint gate and only the tests of the files it changed; the whole suite then runs on
   the merged result (2b). This session, running an issue itself (`--sequential`, `--issue`), always runs
   every gate: no merged result follows to run the rest.
2. **Tests:** every code issue adds or extends tests, as the guide's **Tests** section says: what the testing
   strategy fakes is faked, and no test touches the network or a paid API. Tests must pass when several
   worktrees run them at once: temporary folders only, port 0, nothing written to the owner's home or the
   real projects folder.
3. **Manual (owner) criteria:**
   - **Your share:** run the read-only checks you can from the terminal (a port or process left behind, a
     file present).
   - **The owner's share:** list the rest; Step 3 asks the owner once, after the last wave.
   - **Live sessions** of a paid or external service started for a check happen only when the owner asks.
   - **Recording:** record each item as `confirmed by owner` or `pending owner`, never as `pass` on your own.
4. **Acceptance criteria:** walk each criterion against the phase DoD in the roadmap §vA.B.

A gate the configuration does not list yet is recorded as `n/a`. Never commit on a red gate.

#### Commit

```bash
git add {specific files created or modified}
git commit -m "$(cat <<'EOF'
{prefix}-###: {title}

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

- **Where:** with the build of this repository, as the phase's Manual (owner) DoD and the guide's **Owner
  trial** section say. **Run `/owner-trial vA.B`**: it hands the checklist over with the commit and how to
  start the build, and records each answer in the Owner trial section of `{impl}vA.B-testing.md`. Never touch
  the installed release.
- **Recording:** each check is `confirmed by owner`, `waived` or `pending owner`. A waived check is also a
  record, `/decision record` with its reason, which goes into the execution report's commit (Step 5).
- **Confirmed or waived:** close the issue with the summary of 2c, and write its `issue.closed`.
- **A check fails:** fix it on the current branch, one commit with gates green
  (`fix(<area>): … (owner trial, {prefix}-###)`), push, and ask again. It gets a failure record (Step 4).

### Step 4: Handle failures

- **A fork failed:** it committed nothing. Keep its worktree for inspection and name its path in the log.
  Comment on the GitHub issue with its failure record. Its dependents are `blocked`, each with its
  `issue.blocked` (§Events).
- **The failure record.** A failed fork, a red gate after a merge (2b) and a failed owner check (Step 3)
  each get one, with the fields of a bug report, so that a failure during a run reads the same as one found
  in use. Start it in the execution log when the failure happens, complete it when the fix lands, and copy
  it into the report's Failures section (Step 5):

  ```markdown
  ### F{n}: {short title}
  - **Found:** {date}; {the fork of {prefix}-### in wave k | the gates after picking {prefix}-### | owner check N}
  - **Expected:** {what should have happened}
  - **Actual:** {what happened: the failing test or gate and its message, or the owner's words}
  - **Steps:** {the commands, or the owner's steps, that reproduce it}
  - **Cause:** {the root cause, checked against the code}
  - **Fix:** {the commit | sent back, then the commit of the run that passed | none: the issue failed, its worktree kept at {path}}
  - **Test:** {the test that now covers it, by name, or why no test can}
  ```

  - `F{n}` numbers the phase's failures in the order they happen.
  - A conflict on a pick is not a failure: the Waves table names it.
  - An owner check that `/owner-trial` runs is recorded in the Owner trial section of the testing document,
    in the same fields; the report's Failures section points there instead of copying it.
- **The cause, with an optional skill.** When `optional_skills.failure` names a skill the session lists (it
  comes from a plugin outside the repository), run it on a failed fork's worktree, or on a red gate after a
  merge (2b). Check the cause it finds against the code, as this session checks its own work, and write it
  into the record's **Cause**, with the plugin's name and the version its manifest gives. The skill is an
  input: it decides nothing and writes no document of its own. When the key is missing or the session does
  not list the skill, skip this; nothing else changes.
- **This session failed** (`--sequential`, `--issue`, or a fix in Step 3): do not commit broken code.
  Revert with `git checkout -- .` for tracked files, and delete **by name** the new files this issue
  created. Never `git clean`.
- **Never** run `git reset --hard` beyond dropping the one commit just picked in 2b.
- Log the failure, and ask the user whether to go on with the issues that don't depend on the failed one,
  or stop. The answer is a record (`/decision record`, with the failed issue as an `issue` link), committed
  at once, alone.

### Step 4b: No automatic version bump

Never change the version file, the release notes, the build file's version or tags here. That is
`/release-version`, on explicit confirmation. A phase with failed, blocked, remaining or `awaiting owner`
issues is **not** releasable; say so in the report.

### Step 5: Write the execution report

Write `{impl}vA.B-execution-report.md`:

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
| 1 | {prefix}-010 | {prefix}-010 | — |
| 2 | {prefix}-011, {prefix}-012 | {prefix}-011 | {prefix}-012 (conflict in {file}) |

## Issues

| # | ID | Title | Wave | Status | Commit | Files | Gates | Manual |
|---|----|-------|------|--------|--------|-------|-------|--------|
| 1 | {prefix}-010 | ... | 1 | completed | a1b2c3d | 4 | {gate} ✓ … | confirmed |

## Detailed Results

### {prefix}-010: ...
**Status:** completed · **Wave:** 1 · **Commit:** a1b2c3d · **GitHub:** #5
**Gates:** [x] {each gate} (on the merged result)
**Manual (owner):** {each check: confirmed by owner / waived / pending owner}
**Failures:** {F{n}, …, or none}

## Failures

{each failure record of Step 4, in order; or "none"}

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
- **Merge one issue at a time**, by cherry-pick, and run the gates on the merged result after each, or once
  after the batch's picks with `execute_issues.gates_on_merged_result` `once_per_batch`.
- **One issue = one commit.** Never mix work across ids; no merge commits. A fix from the owner's trial is
  its own `fix(…)` commit.
- **At most N forks at once** (`--parallel N`, `execute_issues.max_parallel_forks` by default).
- **No broken code.** Commit only when the gates are green.
- **Tests ship with the feature.** What the testing strategy fakes is faked, no test or gate calls the network
  or a paid API, and tests run in several worktrees at once.
- **Manual checks need the owner.** Never report a manual DoD check as passed without the owner's
  confirmation, and never `Closes #N` an issue with pending owner checks.
- **Contracts are kept in step.** A contract change updates the architecture, the contracts document and its
  pinning test in the same commit.
- **The guide's Security section** holds for every issue: its invariants are never traded for a green gate.
- **Secrets stay out:** never print `.env` or any credential file, and never put a credential in a log, argv,
  a commit or an issue comment. To check that a value is set, test it without echoing it.
- **The trial project stays apart.** A trial never touches its base branch.
- **Ask on ambiguity.** If an issue is unclear, ask rather than guess; a fork replies with a question
  instead.
- **Progress updates.** Print a status line when a wave starts, as each fork reports and after each merge.
