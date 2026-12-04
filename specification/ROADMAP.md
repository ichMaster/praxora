# Roadmap — Praxora

Eight self-contained versions, built in order: **v0** Prototype (a desktop application for one project) →
**v1** Pipeline plugin → **v2** Tracking → **v3** Decisions and validation → **v4** Specification flow →
**v5** Farm → **v6** Server → **v7** Deployment. The farm comes late on purpose: it adds speed, while
decisions and validation are what the product is for.

**Versioning (`A.B.C`).** `A` = roadmap version (v0→0 … v7→7), `B` = phase within it, `C` = a
post-release fix on that phase. Roadmap phase `vA.B` → release `A.B.0`, tag `vA.B.0`; a fix after it bumps
`C`. Releases are cut per phase. Never bump a version without explicit confirmation.

Many DoD items need the running application, a real Claude session or Stoa: those are **Manual (owner)**
checks. The owner performs or confirms them, and only then do they count as passed. Everything automated
runs against a fake SDK client and a temporary git repository (no network, no paid calls).

v0 follows the original Prototype Specification
([history/Praxora-Prototype-Specification.md](history/Praxora-Prototype-Specification.md)): its phase 1,
"Replace VS Code", is v0.1–v0.8, one phase per step; its phases 2, 3 and 4 are v0.9, v0.10 and v0.11.

---

## Status

Nothing is built yet: the repository holds the specification and the delivery skills. The next phase is
v0.1.

| Phase | Title | Status | Release |
|---|---|---|---|
| v0.1 | Skeleton | ⏳ planned | — |
| v0.2 | Chat: text only | ⏳ planned | — |
| v0.3 | Chat: tools and permissions | ⏳ planned | — |
| v0.4 | Files | ⏳ planned | — |
| v0.5 | Commits | ⏳ planned | — |
| v0.6 | Terminal | ⏳ planned | — |
| v0.7 | Chat: comfort | ⏳ planned | — |
| v0.8 | A week of own use | ⏳ planned | — |
| v0.9 | Documents | ⏳ planned | — |
| v0.10 | Decision tracker, simplified | ⏳ planned | — |
| v0.11 | Execution tracker | ⏳ planned | — |
| v1.x | Pipeline plugin (phases written before the version starts) | ⏳ planned | — |
| v2.x | Tracking | ⏳ planned | — |
| v3.x | Decisions and validation | ⏳ planned | — |
| v4.x | Specification flow | ⏳ planned | — |
| v5.x | Farm | ⏳ planned | — |
| v6.x | Server | ⏳ planned | — |
| v7.x | Deployment | ⏳ planned | — |

---

## v0 — Prototype: a desktop application for one project

A desktop application for daily work on one project. v0.1–v0.8 replace VS Code and the Claude Code
extension; v0.9–v0.11 add document access, a simplified decision tracker and a roadmap execution tracker.
It contains no pipeline automation, event log or agent farm.

**Success criterion (v0.8):** the owner works in it for a full week and opens VS Code only to edit code by
hand.

**Out of scope for v0:**
- Editing code in the application.
- The event log and hooks, live run progress, the validation tracker.
- Decisions derived automatically from the pipeline.
- More than one project per window, and more than one terminal.
- A remote server, user accounts, any authentication beyond the launch token.
- The agent farm and worktrees.
- Git write operations from the interface.
- Search across the project, and a settings screen.

**Development on Stoa** (ARCHITECTURE §Testing and CI): Stoa is the only test project from v0.2. Until
v0.3 is released, development happens in VS Code. From `v0.3.0` on, the stable copy is the daily tool, and
each phase's Manual (owner) checks run the dev copy on a Stoa trial branch in a separate worktree. A v0
phase is accepted when Stoa has been taken through it (the DoD of v0.8, v0.9, v0.10 and v0.11).

### v0.1 — Skeleton

**Status:** ⏳ planned.

**Goal:** the shell starts and stops cleanly.

The first code: the uv project, the one-process start, the launch token and an empty page with four tabs.

**Tasks:**
- `pyproject.toml` (uv, Python 3.11+; deps `fastapi`, `uvicorn`, `pywebview`; dev `ruff`, `pytest`).
- `app/main.py`: one project, chosen at start; start the server on `127.0.0.1` on a free port, then open
  the pywebview window on it; closing the window stops the server.
- `app/server/auth.py`: a token generated at each launch; every `/api/*` route and every socket refuses a
  request without it.
- `GET /api/project`: project name, root path, current branch.
- `app/web/`: `index.html`, `app.js`, `style.css` with four empty tabs (Chat, Files, Commits, Terminal)
  and the project's name and branch. The page opens in an ordinary browser too.

**DoD:**
- (Manual, owner) The window opens on a Stoa checkout and shows the four tabs, Stoa's name and its branch.
- (Manual, owner) Closing the window leaves no Praxora process and no listening port behind.
- A request without the token is refused; the server listens on `127.0.0.1` only.

**Tests:** unit — the token check (with and without the token), the free-port choice, `GET /api/project`
against a temporary git repository; lint green.

### v0.2 — Chat: text only

**Status:** ⏳ planned.

**Goal:** a prompt goes in and a streamed reply comes out. Proves the SDK integration.

The first Claude session in the application, run against Stoa. Tool calls are not shown yet; v0.3 adds
them.

**Tasks:**
- The `claude-agent-sdk` dependency; `app/server/chat.py`: one Agent SDK session in the project folder,
  with partial messages enabled and the project and user setting sources loaded.
- `WS /ws/chat`: `prompt` in; `text_delta`, `turn_end` and `error` out.
- The Chat tab: a prompt box and the streamed reply, rendered as Markdown.

**DoD:**
- (Manual, owner) A prompt on Stoa gets a reply that appears as it is generated.
- (Manual, owner) The session follows Stoa's `CLAUDE.md`: a question only that file answers is answered
  from it.
- (Manual, owner) An SDK failure shows as an error in the chat, not as a hang.

**Tests:** unit — with a fake SDK client: deltas forwarded in order, `turn_end` after the last one, an SDK
error becomes `error`; the session options (working directory, setting sources, partial messages) as a
contract; a chat socket without the token is refused; lint green.

### v0.3 — Chat: tools and permissions

**Status:** ⏳ planned.

**Goal:** the agent can do real work from the application.

After this phase is released, `v0.3.0` is the first **stable copy**: real work on Stoa moves into Praxora,
later versions are built in a dev copy and tried on a Stoa trial branch, and the friction log starts.

**Tasks:**
- Tool cards from `tool_use` and `tool_result`: tool name, a short form of its input, a collapsible
  result.
- The SDK's tool-approval callback pauses the turn and sends `permission_request`; the page shows Allow,
  Allow for this session and Deny; `permission_response` resumes the turn. A pending request is denied
  when the socket closes.
- Edit and Write show the diff before approval.
- `docs/FRICTION.md`, with its one-line format: what made the owner leave the application, and why.

**DoD:**
- (Manual, owner) On a Stoa trial branch, the agent's edit shows its diff first; Allow writes it, Deny
  leaves the file untouched.
- (Manual, owner) Allow for this session is not asked again for the same tool in that session.
- (Manual, owner) One real Stoa task is done from the application.

**Tests:** unit — with the fake SDK client: the tool cards' data from `tool_use` and `tool_result`, the
permission round-trip (allow, allow for this session, deny), a pending request denied when the socket
closes; lint green.

### v0.4 — Files

**Status:** ⏳ planned.

**Goal:** read what the agent wrote without leaving the application.

**Tasks:**
- `app/server/files.py`: `GET /api/tree?path=` (one folder; entries ignored by `.gitignore` hidden) and
  `GET /api/file?path=` (content and type), both under the path rule.
- The code viewer: read-only, highlight.js, line numbers.
- Markdown: markdown-it with tables and code blocks, a toggle to the source, relative links to Markdown
  files opened inside the application; raw HTML is not rendered.
- Refresh: an open file reloads when it changes on disk.
- Open in VS Code on every file.

**DoD:**
- (Manual, owner) Stoa's tree opens folder by folder with ignored files hidden; a spec document renders
  with its tables, and a relative link in it opens the linked document.
- (Manual, owner) An agent's edit to the open file appears without a manual reload.
- (Manual, owner) Open in VS Code opens the file there.

**Tests:** unit — against a temporary repository: ignored entries hidden, file types, the path rule (`..`,
an absolute path, a symlink out — rejected) as a contract; lint green.

### v0.5 — Commits

**Status:** ⏳ planned.

**Goal:** see what landed, and what the agent changed since the last commit.

**Tasks:**
- `app/server/git.py`: `GET /api/git/log?skip=&limit=` (hash, date, author, subject, tags, branch; in
  pages), `GET /api/git/commit/{sha}` (changed files and a unified diff per file), `GET /api/git/status`
  (uncommitted changes as a diff). Only `log`, `show`, `diff` and `status` run.
- The Commits tab: history loaded in pages, the commit view with diff2html, the working tree.

**DoD:**
- (Manual, owner) Stoa's history pages back to its first commit; a commit shows its files and diffs; an
  agent's uncommitted edit shows in the working tree.
- No commit, checkout, reset or push can be done from the interface.

**Tests:** unit — against a temporary repository with commits, a tag and a branch: log paging, a commit's
diff, the status diff, an invalid sha rejected; the read-only rule as a contract; lint green.

### v0.6 — Terminal

**Status:** ⏳ planned.

**Goal:** a real shell in the project folder.

**Tasks:**
- `app/server/term.py`: the user's login shell on a PTY in the project root; `WS /ws/term` for input,
  output and resize.
- The Terminal tab: xterm.js with colours and resize. The shell keeps running when another tab is shown.
- One terminal; it is killed when the window closes.

**DoD:**
- (Manual, owner) An interactive program (an editor, a pager, `claude`) works in the Terminal tab, with
  colours and resize.
- (Manual, owner) Switching to another tab and back keeps the shell and its output.
- (Manual, owner) Closing the window leaves no shell process behind.

**Tests:** unit — the PTY starts in the project root, input reaches the shell and its output comes back,
resize reaches the PTY, the shell is killed on shutdown; a terminal socket without the token is refused;
lint green.

### v0.7 — Chat: comfort

**Status:** ⏳ planned.

**Goal:** the chat matches the VS Code extension for daily work.

**Tasks:**
- `GET /api/sessions`: the project's sessions, with resume (`resume`) and new; the session id comes from
  the first system message.
- Stop: `interrupt` ends the running turn.
- `@` mentions: a fuzzy search over the project tree.
- The permission mode selector: default, accept edits, plan (`set_mode`).
- Second priority: the turn's todo list and its token usage.

**DoD:**
- (Manual, owner) Yesterday's Stoa session resumes with its history.
- (Manual, owner) Stop ends a long turn at once.
- (Manual, owner) `@` finds a file by a fragment of its name and puts its path in the prompt.
- (Manual, owner) In plan mode the agent makes no edit.

**Tests:** unit — with the fake SDK client: resume by session id, `interrupt`, `set_mode`; the fuzzy search
over plain data; lint green.

### v0.8 — A week of own use

**Status:** ⏳ planned.

**Goal:** the prototype's success criterion: a full week in Praxora, with VS Code opened only to edit code
by hand.

An owner-run phase. Its issues come from `docs/FRICTION.md`: the gaps found during the week are fixed
before v0.9 starts.

**Tasks:**
- The owner works on Stoa with the stable copy for a week and logs every return to VS Code and every
  manual workaround in `docs/FRICTION.md`.
- Each logged gap becomes an issue and is fixed, or is moved to a named later phase.
- One roadmap phase of Stoa is shipped entirely from the application.

**DoD:**
- (Manual, owner) A full week without VS Code, except for manual code edits.
- (Manual, owner) One Stoa roadmap phase shipped entirely from the application.
- Every `docs/FRICTION.md` line is fixed or carried to a named phase.

**Tests:** a regression test for each fix; lint green.

### v0.9 — Documents

**Status:** ⏳ planned.

**Goal:** any spec document or report opens in two clicks.

**Tasks:**
- `app/server/documents.py` and `GET /api/documents`: the groups (Specification, Issues, Execution
  reports, Reviews, Release notes, Project guides) and the view by roadmap phase.
- `.praxora/documents.yaml`: each group mapped to path patterns; the defaults follow the Lumi layout
  (`specification/`, `specification/roadmap/implementation/`).
- The Documents tab: the groups; one phase's issues file, execution report and review side by side; a
  recent list; a search by title.
- From the chat: an Open button on a tool card that wrote or edited a Markdown document; file paths in the
  agent's replies are links.

**DoD:**
- (Manual, owner) Every document of a Stoa phase opens from the Documents panel.
- (Manual, owner) Any spec document or report opens in two clicks.

**Tests:** unit — grouping over a temporary repository with and without `documents.yaml`, the phase view,
patterns that cannot reach outside the project, the search by title; lint green.

### v0.10 — Decision tracker, simplified

**Status:** ⏳ planned.

**Goal:** every question an agent asks is in one list with its answer.

Decisions are kept in one append-only file; there is no event log yet (ARCHITECTURE §Decisions,
simplified).

**Tasks:**
- `app/server/decisions.py`: the record (id, date, question, options, chosen option, decided by,
  rationale, links, status: open, decided, superseded) in `.praxora/decisions.jsonl`;
  `specification/DECISIONS.md` generated from it.
- Two custom tools given to the session through the SDK: `request_decision` pauses for the owner's
  answer; `record_decision` logs a decision the agent made itself.
- From the owner: a Record decision button on any chat message, and a form in the panel.
- The Decisions tab: the open queue on top with answer buttons; below it the history, filtered by document
  and status.
- `GET /api/decisions`, `POST /api/decisions`, `POST /api/decisions/{id}/answer`.

**DoD:**
- (Manual, owner) Every question an agent asked during a week is in the list with its answer.
- (Manual, owner) All decisions of the next Stoa phase are in the tracker.

**Tests:** unit — append-only writes, sequential ids that are never renumbered, the status changes,
`DECISIONS.md` generation, both custom tools with the fake SDK client (`request_decision` waits until it
is answered); lint green.

### v0.11 — Execution tracker

**Status:** ⏳ planned.

**Goal:** the panel matches the roadmap and the release tags with no manual input.

The tracker is derived from files and git only (ARCHITECTURE §Execution tracker).

**Tasks:**
- `app/server/roadmap.py` and `GET /api/roadmap`: the headings and Status lines of
  `specification/ROADMAP.md`, the implementation folder and the release tags.
- The tree: version, then phase, each Planned, In progress or Closed.
- Per phase: whether the issues file, the execution report, the review and the release tag exist, each
  linked to the Documents panel or to the commit; the issue count from the issues file's summary table;
  phases released out of the total.
- Refresh when a file changes or a tag appears. Read-only.

**DoD:**
- (Manual, owner) The tracker shows Stoa's roadmap with statuses that match its release tags.

**Tests:** unit — the roadmap parser over fixtures (versions, phases, Status lines), the artifact checks,
the issue count from a summary table, the release tags of a temporary repository; lint green.

---

## v1 — Pipeline plugin

**Status:** ⏳ planned.

The delivery skills become one project-independent plugin with a configuration file: issue prefix, gate
commands, source directories, spec paths (ARCHITECTURE §Delivery pipeline). The source is this
repository's `.claude/skills/`, adapted from matrix-agora and of the same family as Lumi's. Its phases are
written into this file before the version starts. Depends on: v0.

## v2 — Tracking

**Status:** ⏳ planned.

The event log, hooks and reducer from agent-arena-sandbox as server modules, and the Run tree panel. The
execution tracker shows live steps and issues instead of files and tags (ARCHITECTURE §Event log). Its
phases are written before the version starts. Depends on: v1.

## v3 — Decisions and validation

**Status:** ⏳ planned.

Both trackers in full: decisions as `decision.*` events fed by permission prompts, approvals and waivers;
acceptance criteria with statuses and evidence; the two-way interface; the release gate on criteria
(ARCHITECTURE §Decision tracker, §Validation tracker). Its phases are written before the version starts.
Depends on: v2.

## v4 — Specification flow

**Status:** ⏳ planned.

Spec authoring skills, the approval gate, change proposals and the Spec panel (ARCHITECTURE §Specification
flow). Its phases are written before the version starts. Depends on: v3.

## v5 — Farm

**Status:** ⏳ planned.

Worktrees, the scheduler, the merge queue and agent identity in events; the session manager goes from one
session to one per worktree (ARCHITECTURE §Agent farm). Its phases are written before the version starts.
Depends on: v4.

## v6 — Server

**Status:** ⏳ planned.

A remote server, a browser client, authentication and several projects. The terminal then needs a
container or strict access control. Its phases are written before the version starts. Depends on: v5.

## v7 — Deployment

**Status:** ⏳ planned.

The deploy agent and the Deploy panel: green main to dev, a confirmed release tag to production, rollback
as a redeploy of the previous tag (ARCHITECTURE §Deployment). Its phases are written before the version
starts. Depends on: v6.
