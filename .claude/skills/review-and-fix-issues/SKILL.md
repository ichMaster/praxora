---
name: review-and-fix-issues
description: Code-review a phase, a component or the current branch, write a criticality-ranked recommendations doc in specification/implementation/, implement the fix-now items with regression tests, then record what was done in the SAME doc. Never releases.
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
test audit (the Audit section of `vA.B-testing.md`, from v0.3), or a line in `docs/FRICTION.md`, is an input
to the review; a friction line it fixes is marked with the fix commit. The fixes ship with the release, never
on their own.

This skill fixes only small, in-scope, high-value findings. It **never** bumps the version or cuts a
release (that stays with `/release-version`), and it never pulls deferred or larger work forward without
flagging it.

## Usage

```
/review-and-fix-issues [target]
```

- `/review-and-fix-issues v0.5`: review what the phase delivered (through its tag `v0.5.0` if released).
- `/review-and-fix-issues server`: scope the review to one component (`app` / `tracking` / `server` / `web` /
  `tests`).
- `/review-and-fix-issues`: review the **current branch**, i.e. everything built so far.

## Instructions

### Step 0: Scope and a green baseline

1. **Resolve the target:**
   - a phase (`vA.B`) / a version (`vA`) or its tag: the commits whose subjects carry that phase's `PRAX-###`
     ids, plus the files they touched;
   - a component;
   - no argument: the whole working tree.
2. **Clean tree:** check `git status` is clean and note the branch.
3. **Green baseline:** run the automated gates (`uv run ruff check .`, `uv run pytest`). If the suite is
   **red or flaky**, say so. Fix a clear flake first (small, its own commit) or raise it and ask. **Never
   review or fix on top of a red suite.**
4. **The test audit** (a phase target, from v0.3): read the Audit section of
   `specification/implementation/vA.B-testing.md`, written by `/test-audit`. Each of its findings becomes a
   finding of this review, with the audit's severity unless the review has a reason to change it. Under
   `/ship-phase`, a missing audit stops the review: run `/test-audit vA.B` first.

### Step 1: Critical code review

Read the in-scope code and take the highest-risk areas first. Be **adversarial**: hunt for *real*
defects, not restatements of what works.

- **The launch token and binding:**
  - Is the token required on every `/api/*` route and on every socket, including routes added in this
    phase? Does a socket check it before accepting any message?
  - Is the token taken only from the `Authorization` header and the WebSocket subprotocol, never from a
    query string? Does it appear in a log line, an error message, a response body or a `repr`?
  - Does the server bind to `127.0.0.1` only, whatever the configuration?
- **The path rule:**
  - Is every path parameter resolved against the project root before use? Try `..`, an absolute path, a
    symlink that points out, an encoded separator.
  - Do the `documents.yaml` patterns (v0.13) stay inside the project?
- **Projects (v0.4):**
  - Can a clone URL or a project name reach git as an option, or put a folder outside the projects
    folder? Is a URL that is not GitHub's refused?
  - Does any route or socket other than the project routes answer before a project is open? Can a second
    open switch the window's project?
- **Read-only and subprocesses:**
  - Does any route write a project file, or change git state (a commit, checkout, reset, merge, push,
    tag, ref or the index), that the access table does not list for it? Does any write bypass the
    server's write function? Do `specification/ACCESS.md`, `app/server/access.toml` and the real routes
    still match?
  - Can a `sha`, `path` or other parameter reach git as an option (a value starting with `-`)?
  - Is every subprocess called with an argument list, never a shell string?
- **The chat and the Agent SDK:**
  - Is the working directory the project root, and are the project and user setting sources loaded?
  - Can the session end up billed to an API key: an `ANTHROPIC_*` or `CLAUDE_CODE_USE_*` variable reaching
    the CLI, an `apiKeyHelper` in the loaded settings, or a missing `apiKeySource == "none"` check?
  - Does the turn keep running when the chat socket drops, and does a page that reconnects get every
    message and every pending permission request? Is a waiting request denied when the window closes or
    the turn is stopped? Can a stale
    or forged `permission_response` approve a different request?
  - Does a rule the owner picks reach the SDK unchanged, and does a session rule stay inside the session?
    Is bypass permissions entered only through the owner's confirmed choice, and shown while it is on?
  - Are a subagent's calls placed under the right Agent card, and do its permission prompts go through
    the same callback?
  - Does `interrupt` really stop the turn? Can a second `prompt` start while a turn runs?
  - Does an SDK exception kill the socket handler, or leave the page waiting without `error` or
    `turn_end`? Are the deltas forwarded in order?
  - Does any test reach a real Claude session?
- **The page:**
  - Can an agent reply, a file, a Markdown document or a diff inject HTML or script into the page?
  - Does the page hold state or logic the server does not have, so that it would break in an ordinary
    browser?
  - Is every library loaded from `app/web/vendor/`, never from a CDN?
- **Lifecycle:**
  - Does closing the window stop the server, the agent session and the terminals? Does a crash in one of
    them leave a port, a process or a zombie behind?
  - Is the free port chosen without a race with the server's bind?
- **The container and the applications (v6.1):**
  - Is the port published on `127.0.0.1` only? Is there a Docker socket in the container? Does it run as
    the owner's user?
  - Does the image or a log hold a secret: the token, a Claude or `gh` login, an `.env`?
  - Is the token file mode 0600, replaced at each start, and never echoed? Does `praxora-deploy stable`
    refuse anything but a release tag, and build from a clean checkout of it?
  - Is the projects folder mounted at the same path, so worktrees and `vscode://` links stay valid?
- **The run monitor (v0.3):** do `tracker/` and `hooks/` import only the standard library? Can `emit` or a
  hook fail a pipeline step or block a tool call? Do forks in worktrees write to the main tree's log? Are
  credential-shaped values redacted?
- **Files (v0.7):** are git's ignore rules honored (nested `.gitignore` files, `.git/info/exclude`, the
  global excludes)? What happens on a binary or very large file?
- **Change detection (v0.7):** does the rescan find a change the watcher missed? Does a view ever update
  before the owner's `update`? Is the baseline moved only by `update`, and is the change set sent again
  on reconnect? Is a change marked as the agent's only when it matches a tool call? Does a large project
  make the index slow or heavy? Does anything in it fetch or otherwise change git state?
- **Commits (v0.8):** an empty repository, a detached HEAD, a repository without tags, a merge commit,
  paging past the end?
- **Terminals (v0.9):** is resize applied? When a socket drops, is the same shell kept, and its
  scrollback sent to the page that reconnects? Do two terminals stay apart, does `DELETE` kill only its
  own shell, and is every shell killed when the window closes?
- **Documents, decisions, roadmap (v0.13–v0.15):**
  - Are `decisions.jsonl` writes append-only and atomic, and are ids never renumbered?
  - Is `DECISIONS.md` only ever generated, never edited by hand?
  - Does `request_decision` block only its own turn?
  - Does a malformed `ROADMAP.md` or issues file degrade the panel instead of crashing it?
- **The Run panel (v0.16):** can a `run_id` reach a folder outside the runs folder? Does a malformed line,
  or a log being written, break the panel? Does the server ever write the runs folder? Is `run` sent at
  most once a second per run? Does `app/` import from `tracking/` anything but the tracker's reducer?
- **Secrets and logging:** do the launch token or Claude credentials appear in logs, argv, exceptions or
  commits?
- **Spec drift:** does the code diverge from the ARCHITECTURE.md contracts or the ROADMAP, or add what no
  phase asks for?

For each finding, capture:

- a **concrete failure scenario** (inputs → wrong result or crash);
- a `file:line` anchor;
- a **severity**: 🔴 HIGH / 🟠 MEDIUM / 🟡 LOW;
- a **proposed fix**.

Cross-check against ROADMAP.md and ARCHITECTURE.md. If a gap is already scheduled for a later phase, note
that instead of treating it as new.

### Step 2: Write the recommendations document (the plan)

Write **one** doc at `specification/implementation/<scope>-code-review.md`, e.g. `v0.5-code-review.md`,
`server-code-review.md`, or `branch-code-review.md` for the whole tree. Include:

- a header: date, reviewer, **scope**, method;
- a **criticality-ranked summary table**: `# | Severity | Finding | Recommendation | Status`.
  Recommendation is `FIX NOW` or `DEFER → <home>`; Status starts as `⏳ pending`;
- for each finding, its failure scenario and proposed fix;
- a short **"What's solid"** section, to keep the review balanced;
- **suggested next actions**.

Decide **FIX NOW vs DEFER** honestly:

- **FIX NOW** means real, small, self-contained, high-value and in scope now: a route without the token, a
  path that escapes the project, a git write, script injected into the page, a process or port left
  behind, a crash that kills the chat socket.
- **DEFER →** means larger work, or work a later phase already owns. Give the home: a later phase
  (`v0.2`…`v0.16`, or a version `v1`…`v7`), `backlog` (no phase owns it) or `cleanup (/simplify)`. Do
  **not** pull it forward.

Commit the doc as the plan (`docs: vA.B code review`) **and push it** if a remote exists. The review is worth
keeping even if the fix pass is interrupted.

### Step 3: Implement the FIX NOW items, with tests

For each **FIX NOW** finding, in criticality order:

1. Implement the fix following `CLAUDE.md` and ARCHITECTURE.md. Keep it minimal.
2. **Add a regression test that would have caught the bug**, with the Agent SDK faked and git on a
   temporary repository. For a race, drive the interleaving explicitly.
3. **Validate:** lint and tests green. Commit only passing code.
4. **Commit** one focused change per finding: `fix(<area>): … (code review #N)`, with the running model's
   `Co-Authored-By` trailer. **Then push.** Never leave a landed fix unpushed.
5. **A contract change** updates ARCHITECTURE.md, CONTRACTS.md and the pinning test in the **same** commit.

If a fix turns out bigger than "fix now" (it touches a contract broadly or needs a design decision),
**stop and re-classify it as DEFER** in the doc, with the reason, and move on. Don't half-land it.

### Step 4: Update the SAME document (the result)

Edit the doc **in place**:

- **Status column:** flip it to `✅ FIXED — <commit>` for each applied fix; keep `⏳ deferred` for the rest.
- **"Fixes applied" section:** for each fix, give the change, the regression test and the verification
  (final gate status).
- **"Architecture impact" note:** add one for any fix that **changed a documented contract or
  design-relevant behavior**, and make sure ARCHITECTURE.md reflects it. The next
  `/generate-issues` reads these notes.
- **"Suggested next actions":** update them. Fixes on an already-released phase suggest a patch release on the
  latest release, whichever phase the fixes touch (`VERSION` `0.9.0` → `/release-version 0.9.1`); deferred
  items are carried into their phase.

Commit the update (`docs: vA.B code review — fixes applied`) **and push**.

### Step 5: Report

Summarize:

- findings by severity;
- which were **fixed** (with commits) and which **deferred** (with homes);
- the final gate status.

If fixes landed on an already-released phase, suggest a patch on the latest release (`VERSION` `0.9.0` →
`/release-version 0.9.1`), but do **not** run it. Offer a deeper pass with `/code-review high` for
confirmation.

## Important Rules

- **One document, updated in place.** Recommendations and results share a single doc.
- **Fix only the FIX NOW items.** Never pull deferred work forward without re-classifying it in the doc.
- **Every fix ships a regression test**, with the Agent SDK faked and git on a temporary repository. No test
  calls the network or a paid API.
- **Green before, green after.** Commit only code that passes the gates.
- **Record architecture deltas.** A contract change updates ARCHITECTURE.md, CONTRACTS.md and its test in
  the same commit, and gets an "Architecture impact" note.
- **Never release.** No version bump, no tag.
- **Never leave work unpushed** (when a remote exists). This skill can stop mid-way, so "the next step will
  push it" is not a safe assumption.
- **Ask on genuine ambiguity**: an unclear scope, or a borderline fix-now-vs-defer call.
