# Architecture — Praxora

## Overview

One server owns all the work and all the state; the client is a page that renders what the server sends.
Two axes grow on that one server. **The application** grows panel by panel: chat, files, commits and
terminal (v0.1–v0.8), then documents, decisions and the roadmap tracker (v0.9–v0.11). **The pipeline**
grows version by version: the skills plugin (v1), the event log and hooks (v2), the decision and validation
trackers (v3), the specification flow (v4), the agent farm (v5), the remote server (v6) and deployment
(v7). Nothing in the prototype is thrown away; each later version adds to the same server and the same
page.

The prototype (v0):

```text
 pywebview window
    |
    |-- one web page (app/web), no build step
    |
    |  HTTP /api/*      WebSocket /ws/chat      WebSocket /ws/term
    v
 Local server  (FastAPI on 127.0.0.1, random port)
    |-- chat      --> Claude Agent SDK (Python) --> Claude Code session in the project folder
    |-- files     --> filesystem, read-only
    |-- git       --> git CLI: log, show, diff, status
    |-- terminal  --> PTY
```

The full version (§Target design):

```text
 Client  (one web page; a pywebview window locally, a browser remotely)
    |
    |  HTTP /api/*   +   WebSocket (chat, terminal, live state)
    v
 Server  (FastAPI)
    |-- Session manager ---> Claude Agent SDK ---> agent sessions, one per worktree
    |-- Pipeline runner ---> skills plugin + project configuration
    |-- Tracker -----------> events.jsonl (append-only) --> reduce --> state
    |-- Hooks -------------> independent record of every tool call
    |-- Git service -------> log, diff, worktrees, tags
    |-- Terminal service --> one PTY per terminal
    v
 Storage
    |-- project repository:  specification/, issues, reports, code
    |-- runs/<run-id>/events.jsonl
```

## Processes, ports and protocols

The prototype is **one process**: `app/main.py` starts the server on a free port, then opens the window on
it; closing the window stops the server, the agent session and the terminal.

| From | To | Protocol / port | Purpose |
|---|---|---|---|
| pywebview window | local server | HTTP, `127.0.0.1:<random port>` | the page and `/api/*` |
| the page | local server | WebSocket `/ws/chat` | the chat session |
| the page | local server | WebSocket `/ws/term` | terminal input and output |
| local server | Claude Code | the Agent SDK's subprocess | the agent session, working in the project folder |
| Claude Code | Anthropic API | HTTPS :443, outbound | model calls, on the owner's Claude Code login |
| local server | git CLI | subprocess | log, show, diff, status |
| local server | the user's login shell | PTY | the terminal |
| local server | VS Code | subprocess | Open in VS Code, for a manual edit |
| **Inbound from the network** | — | **nothing** | the server binds to `127.0.0.1` only |

## Tech stack

| Technology | Used by | Purpose |
|---|---|---|
| Python 3.11+ with uv | server, `main.py` | one language for the server; deps pinned in `pyproject.toml` / `uv.lock` |
| FastAPI + uvicorn | server | the HTTP API, both WebSockets and the static page |
| `claude-agent-sdk` (Python) | chat | the agent engine: the session, streamed partial messages, the tool-approval callback, custom tools (v0.10) |
| pywebview | window | a native window that shows the page and holds no logic |
| git CLI | git service | read-only history, diffs and status |
| PTY | terminal | a real shell, not a command box |
| Plain JavaScript, HTML, CSS | page | no framework, no bundler, no build step |
| xterm.js, highlight.js, markdown-it, diff2html | page | terminal, code highlighting, Markdown, diffs; vendored into `app/web/vendor/` |
| ruff + pytest | gates | lint and the unit and contract tests; the Agent SDK is faked, no test calls a paid API |

The stack has the same shape as the agent-arena-sandbox dashboard: Python on the server and a page without
a build step.

## Components

- **Window** (`app/main.py`, v0.1): starts the server, opens the pywebview window on it, and stops
  everything when the window closes. **The window holds no logic**: the same page must open in an ordinary
  browser, which is the path to the server version (v6).
- **Page** (`app/web/`, v0.1): one `index.html`, `app.js` and `style.css` with the vendored libraries. It
  renders what the server sends and keeps no state the server does not have.
- **Server** (`app/server/`, v0.1): FastAPI on `127.0.0.1` on a random port. One module per concern:
  `auth.py` (the launch token), `chat.py` (the Agent SDK session and the chat socket), `files.py` (tree
  and file content), `git.py` (log, commit, status), `term.py` (the PTY and the terminal socket); later
  `documents.py` (v0.9), `decisions.py` (v0.10) and `roadmap.py` (v0.11).
- **Project:** one per window, chosen at start. Its root is the base for every path parameter, the
  working directory of the agent session and of the terminal, and the repository the git service reads.
- **Stoa:** the real project Praxora is developed and tested on (§Testing and CI). A separate repository;
  neither imports anything from the other.

## Chat (v0.2, v0.3, v0.7)

The chat reproduces the Claude Code extension for VS Code, driven by the Claude Agent SDK.

- **Streaming (v0.2).** Partial messages are enabled, so text appears as it is generated.
- **Project settings (v0.2).** The session loads the **project and user setting sources**, so skills,
  `CLAUDE.md`, hooks and slash commands work as in VS Code. Without that option the SDK loads none of them.
- **Tool cards (v0.3).** Each tool call is a card: tool name, a short form of its input, a collapsible
  result.
- **Permission prompt (v0.3).** The SDK's tool-approval callback pauses the turn and the page shows
  Allow, Allow for this session and Deny. Edit and Write show the diff before approval.
- **Sessions (v0.7).** A list of the project's sessions with resume and new; the session id comes from the
  first system message.
- **Stop (v0.7).** A button interrupts the running turn.
- **File mentions (v0.7).** Typing `@` opens a fuzzy search over the project tree.
- **Permission mode (v0.7).** A selector for default, accept edits and plan.
- **Second priority (v0.7).** The todo list of the turn and its token usage.

## Files (v0.4)

The Files panel is for reading what the agent wrote, not for editing it.

- **Tree.** Loaded one folder at a time; ignored files are hidden by the project's `.gitignore`.
- **Code viewer.** Read-only, with syntax highlighting and line numbers.
- **Markdown.** Rendered with tables and code blocks; a toggle shows the source. A relative link to
  another Markdown file opens inside the application.
- **Refresh.** An open file reloads when it changes on disk, so an agent's edit is visible at once.
- **Open in VS Code.** A button on every file, for the rare manual edit.

## Commits (v0.5)

The Commits panel shows history and diffs, and performs no git writes.

- **History.** Hash, date, author, subject, tags and branch for each commit, loaded in pages.
- **Commit view.** The list of changed files and a unified diff per file.
- **Working tree.** The uncommitted changes as a diff, to see what the agent has done since the last
  commit.
- **Read-only.** No commit, checkout, reset or push from the interface; those go through the chat or the
  terminal.

## Terminal (v0.6)

The Terminal panel is a real shell, not a command box.

- **Implementation.** xterm.js on the page, a pseudo-terminal on the server, one WebSocket between them.
- **Start.** The user's login shell, opened in the project root.
- **Behaviour.** Colours, resize, interactive programs. The shell keeps running when another panel is
  shown.
- **Limits.** One terminal in the prototype; it is killed when the window closes.

## Server API

Seven HTTP endpoints and two WebSockets cover v0.1–v0.8; each later phase adds its own endpoints.

| Endpoint | Purpose | From |
|---|---|---|
| `GET /api/project` | Project name, root path, current branch | v0.1 |
| `GET /api/tree?path=` | One folder of the tree | v0.4 |
| `GET /api/file?path=` | File content and type | v0.4 |
| `GET /api/git/log?skip=&limit=` | A page of commit history | v0.5 |
| `GET /api/git/commit/{sha}` | Changed files and diff of one commit | v0.5 |
| `GET /api/git/status` | Uncommitted changes as a diff | v0.5 |
| `GET /api/sessions` | The project's chat sessions | v0.7 |
| `WS /ws/chat` | The chat session | v0.2 |
| `WS /ws/term` | Terminal input and output | v0.6 |
| `GET /api/documents` | Documents by group and by roadmap phase | v0.9 |
| `GET /api/decisions`, `POST /api/decisions`, `POST /api/decisions/{id}/answer` | The decision queue and history | v0.10 |
| `GET /api/roadmap` | Roadmap execution state | v0.11 |

Messages on the chat socket:

| Direction | Types |
|---|---|
| Client to server | `prompt`, `permission_response`, `interrupt`, `set_mode`, `resume` |
| Server to client | `text_delta`, `tool_use`, `tool_result`, `permission_request`, `turn_end`, `error` |

Every request and both sockets carry the launch token. Every path parameter is resolved against the
project root and rejected if it leaves it.

## Documents (v0.9)

The Documents panel opens the documents the pipeline reads and writes in one click, without browsing the
tree.

- **Groups.** Specification (mission, architecture, roadmap, features), Issues, Execution reports,
  Reviews, Release notes, Project guides (`README.md`, `CLAUDE.md`, `docs/`).
- **By roadmap phase.** For one phase, its issues file, execution report and review are listed side by
  side.
- **Configuration.** `.praxora/documents.yaml` in the project maps each group to path patterns. The
  defaults follow the Lumi layout: `specification/` and `specification/roadmap/implementation/`.
- **From the chat.** A tool card that wrote or edited a Markdown document has an Open button, and file
  paths in the agent's replies are links.
- **Finding.** A recent list and a search by title.

## Decisions, simplified (v0.10)

Decisions are kept in one append-only file and shown as an open queue and a history. There is no event log
yet.

- **Record.** Id, date, question, options, chosen option, decided by, rationale, links to a document or
  an issue, status (open, decided, superseded).
- **Storage.** `.praxora/decisions.jsonl` in the project. `specification/DECISIONS.md` is generated from
  it.
- **From the agent.** The server gives the session two custom tools through the SDK: `request_decision`
  pauses for the owner's answer, and `record_decision` logs a decision the agent made itself.
- **From the owner.** A Record decision button on any chat message, and a form in the panel.
- **Panel.** The open queue on top with answer buttons; below it the history, filtered by document and
  status.
- **Not yet.** Decisions derived automatically from permissions, approvals or reviews (v3).

## Execution tracker (v0.11)

The tracker shows how far the roadmap is executed, derived from files and git only.

- **Sources.** The headings and Status lines of `specification/ROADMAP.md`, the implementation folder,
  the release tags.
- **Tree.** Version, then phase, each with a status: Planned, In progress or Closed.
- **Artifacts per phase.** Whether the issues file, the execution report, the review and the release tag
  exist; each one links to the Documents panel or to the commit.
- **Counts.** Issues per phase from the summary table of its issues file, and phases released out of the
  total.
- **Behaviour.** Read-only; it refreshes when a file changes or a tag appears.
- **Not yet.** Live progress by step and issue during a run; that needs the event log (v2).

## Target design (v1–v7)

### Roles

One human role and six agent roles. An agent role is a configured Claude Code session, not a separate
program.

| Role | Who | Responsibility |
|---|---|---|
| Owner | Human | Approves the spec, makes decisions, confirms manual checks, confirms production releases |
| Spec agent | Agent | Drafts the spec from the owner's intent, reconciles it with the code |
| Planner | Agent | Decomposes a roadmap phase into dependency-ordered issues with acceptance criteria |
| Executor | Agent, many | Implements one issue in its own worktree: code, tests, gates, one commit |
| Reviewer | Agent | Reviews a finished phase in a fresh session, ranks findings, fixes the fix-now ones |
| Release agent | Agent | Bumps the version, writes the changelog, tags |
| Deploy agent | Service | Moves green builds to dev and confirmed tags to production |

- **State is derived.** Every panel is a reduction of the event log plus git; the server keeps no second
  copy that can drift.
- **Documents live in the repository** as Markdown: the spec, the issues files, the execution and review
  reports.
- **The server is the same program locally and remotely.** Moving to a host adds authentication and
  project isolation, not a rewrite.

### Specification flow (v4)

A spec is written in a guided dialogue, approved by the owner, and changed only through recorded
proposals. The file names below are the Lumi layout; a project's configuration may name others.

1. **Intake.** The owner states the idea in chat. The spec agent asks questions one topic at a time; each
   answer is stored as a decision record.
2. **Mission.** `specification/MISSION.md`: goals, principles and non-goals. The non-goals are the scope
   fence for every later step.
3. **Architecture.** `specification/ARCHITECTURE.md`: mechanisms and a Contracts section. A contract is
   any seam that a test pins.
4. **Roadmap.** `specification/ROADMAP.md`: versions and phases in build order. Each phase carries a
   Goal, Tasks, a Definition of Done, Tests and a Status line.
5. **Feature documents.** `specification/features/*.md` for a feature too large for a roadmap section.
6. **Approval gate.** The owner approves each document. The approval is a decision record; nothing is
   built from an unapproved spec.
7. **Change.** After approval, a spec change is a proposal with a diff and a reason. A contract change
   carries the architecture update and its pinning test in the same issue.
8. **Reconcile.** Before each phase the spec agent compares the spec with the code and earlier review
   notes. Where they differ, the code wins and the spec is corrected.

### Delivery pipeline (v1)

Each roadmap phase passes through six steps in a fixed order, and a hardening sweep closes the run.

| Step | Skill | Output |
|---|---|---|
| 1 | `generate-issues` | A dependency-ordered issues file with acceptance criteria per issue |
| 2 | `reconcile-issues` | The same file corrected against the real code, with dated marks |
| 3 | `upload-issues` (optional) | GitHub issues with labels and dependencies |
| 4 | `execute-issues` | One commit per issue, gates green, an execution report |
| 5 | `review-and-fix-issues` | A ranked review document; fix-now findings fixed with regression tests |
| 6 | `release-version` | Version bump, changelog, tag `A.B.0` |
| End of run | `harden-findings` | Deferred HIGH and MEDIUM findings fixed, a patch release |

- **Two orchestrating skills** sequence the steps: `ship-phase` with GitHub and `ship-solution` offline
  from existing issues files.
- **Hand-offs are gated.** Release happens only when fix-now items are committed, the gates are green and
  the owner has confirmed the manual checks.
- **Skills ship as one plugin.** A project supplies a configuration file: issue prefix, gate commands,
  source directories, spec paths.
- **Gates never call paid APIs.** Models and external services are mocked in tests.

This repository builds itself with the same skills, in `.claude/skills/`, written for Praxora's own paths
(CLAUDE.md §Delivery workflow). v1 extracts them into the project-independent plugin.

### Agent farm (v5)

The farm runs the issues of one phase in parallel; phases themselves stay sequential.

- **Scheduler.** It reads the dependency tree from the issues file. An issue becomes ready when all its
  dependencies are merged.
- **Isolation.** Each executor works in its own git worktree with its own SDK session.
- **Merge queue.** Finished issues are integrated one at a time. The gates run again on the merged result;
  on a conflict or a red gate the issue goes back to its executor.
- **Concurrency limit.** Configurable per project, three executors by default.
- **Identity.** Every event carries the agent id and the worktree, so the log always shows who did what.
- **Independent review.** The reviewer runs in a fresh session that has not seen the implementation being
  reviewed.
- **Human in the loop.** A question from an agent goes to the owner's decision queue. An agent waiting
  for an answer blocks only its own issue.

### Event log (v2)

One append-only JSONL file per run is the backbone; every tracker and every panel is a reduction of it.
The event log, hooks and reducer come from agent-arena-sandbox and become server modules.

| Source | Written by | Records |
|---|---|---|
| Skill events | The agent, at each transition in a skill | What a step means: issue, attempt, test counts, findings, tags |
| Hook events | The Claude Code harness, on every tool call | What was actually run or written; the agent cannot skip it |
| Git | Commits and tags | What landed |

- **Tree.** run, phase, version, step, issue. Every node has a start, an end, a status and a payload.
- **Write rules.** One write per line, schema-validated, credential-shaped values redacted, at most 4096
  bytes.
- **Reconcile report.** It compares skill events, hook events and git, and reports where they disagree.
- **Required for the farm.** Hook events carry the issue and the agent id, and skill events are emitted at
  the transition, not batched after the work.
- **New event families.** `decision.*`, `criterion.*`, `spec.*` and `deploy.*` join the existing pipeline
  events.

### Decision tracker (v3)

A decision is a first-class record in the event log, not a sentence lost in a report. The v0.10 file
becomes `decision.*` events.

| Field | Content |
|---|---|
| Id | Sequential per project, never renumbered |
| Question | What had to be decided |
| Options | The alternatives considered, with the agent's recommendation |
| Chosen | The option taken |
| Decided by | The owner, or an agent by name |
| Rationale | Why, in one or two sentences |
| Links | The spec section, issue, finding or release it belongs to |
| Status | Open, decided or superseded |

- **Where decisions come from.** Spec intake answers, approvals, consequential permission requests,
  ambiguous reconciles, held findings, contract changes, waivers, production releases.
- **Who may decide.** An agent decides only reversible matters inside the approved scope, and logs them.
  Anything irreversible or scope-changing goes to the owner.
- **Events.** `decision.requested`, `decision.made`, `decision.superseded`.
- **Interface.** A queue of open decisions with one-click answers, and a searchable history filtered by
  spec section, phase or issue.
- **Export.** `specification/DECISIONS.md` is generated from the log, so the repository carries its own
  decision history.

### Validation tracker (v3)

The unit of validation is the acceptance criterion, and a criterion is verified only when an independent
record agrees with the agent's claim.

| Criterion type | Evidence that verifies it |
|---|---|
| Functional | Named tests passing in a run the hook observed, plus the commit |
| Tests | The test files added, present in the commit and passing |
| Contract | The pinning test and the architecture update in the same commit |
| Gates | Lint, type-check and test commands observed by the hook with a green result |
| Manual (owner) | The owner's confirmation with a note |

- **Statuses.** Pending, claimed, verified, failed, waived. Claimed means the agent said so; verified
  means the hook and git agree.
- **View.** Phase Definition of Done, then issues, then criteria, each with its status and a link to its
  evidence.
- **Release gate.** A phase is not released while any criterion is neither verified nor waived. A waiver
  is an owner decision and is recorded as one.
- **Events.** `criterion.claimed`, `criterion.verified`, `criterion.failed`, `criterion.waived`.

### Deployment (v7)

Code reaches an environment only through a gate, never by editing the environment in place.

1. **Green main goes to dev by itself.** The deploy agent ships only a commit whose CI checks are green.
2. **A release tag goes to production after the owner confirms.** The confirmation is a decision record.
3. **Rollback is a redeploy of the previous tag.**

The deploy agent is a small service on the host, run on a timer. Its actions enter the event log as
`deploy.*` events, and the Deploy panel shows which tag runs where.

### Client application

The client is one web page with ten panels; the prototype delivers the first five and simplified forms of
two more. The client does not include a code editor; a file opens in an external editor for manual
changes.

| Panel | Purpose | Arrives in |
|---|---|---|
| Chat | A Claude Code session in the format of the VS Code extension | v0 |
| Files | Project tree, code viewer, rendered Markdown | v0 |
| Commits | History and diffs | v0 |
| Terminal | A shell in the project folder | v0 |
| Documents | Spec documents and pipeline artifacts, by group and by roadmap phase | v0 |
| Decisions | The open queue and the history | v0 simplified, v3 full |
| Roadmap and run tree | Roadmap execution, then the live state of the pipeline: phase, step, issue, agent | v0 from files and tags, v2 live |
| Validation | Criteria by phase and issue, with evidence | v3 |
| Spec | Spec status, approvals and pending change proposals | v4 |
| Deploy | Environments, tags, confirmations | v7 |

### From the prototype to the full version

- **Tracking.** The event log, hooks and reducer become server modules. The execution tracker then shows
  live steps and issues instead of files and tags.
- **Decisions.** The decisions file becomes `decision.*` events, and permission prompts, approvals and
  waivers feed the queue automatically.
- **Validation.** The acceptance criteria in the issues files gain statuses and evidence.
- **Server version.** The same server moves to a host, a browser replaces the pywebview window, and
  authentication and project isolation are added. The terminal then needs a container or strict access
  control.
- **Farm.** The session manager goes from one session to one per worktree.

## Contracts

Changing any of these updates this document and the test that pins it, in the same commit:

- **The HTTP API surface** (§Server API): paths, query parameters and response shapes.
- **The chat socket messages** (§Server API): the types in each direction and their fields.
- **The terminal socket messages** (v0.6): input, output and resize.
- **The launch token rule:** generated at each launch; required on every `/api/*` route and on both
  sockets. Pinned by a test that calls each route and socket without it.
- **The path rule:** every path parameter is resolved against the project root and rejected if it leaves
  it (`..`, an absolute path, a symlink out). Pinned by traversal tests.
- **The read-only rule:** the git service runs only `log`, `show`, `diff` and `status`, and no route
  writes to the project. Pinned by a test.
- **The Agent SDK session options:** the working directory is the project root, the setting sources are
  project and user, partial messages are on, and tool approval goes through the callback. Pinned with the
  fake SDK client.
- **`.praxora/documents.yaml`** (v0.9): the group names, the pattern syntax and the defaults.
- **The decision record and `.praxora/decisions.jsonl`** (v0.10): the fields, append-only lines, ids never
  renumbered; `specification/DECISIONS.md` generated from it; the custom tools `request_decision` and
  `record_decision`.
- **The roadmap format the tracker reads** (v0.11): `## vA` version headings, `### vA.B` phase headings,
  the `**Status:**` line, the issues file's summary table, and release tags `vA.B.C`. Praxora's own
  [ROADMAP.md](ROADMAP.md) and its delivery skills use the same format.

## Data and state files

- **In the project** (written by Praxora from v0.9): `.praxora/documents.yaml` (v0.9),
  `.praxora/decisions.jsonl` (v0.10), and the generated `specification/DECISIONS.md` (v0.10).
- **Agent sessions:** kept by Claude Code itself; Praxora lists and resumes them (v0.7) and keeps no
  copy.
- **Praxora's own state:** none on disk in the prototype. The launch token lives in the process memory
  only.
- **From v2:** `runs/<run-id>/events.jsonl`, one append-only file per run.

## Configuration and secrets

- **The project:** chosen at start; one per window.
- **The launch token:** generated at each launch, held in memory, never written to disk or a log.
- **Claude credentials:** the Agent SDK session uses the Claude Code login of the machine. Praxora never
  reads, stores or logs them.
- **Per-project configuration:** `.praxora/` in the project (from v0.9); the pipeline plugin's
  configuration file (from v1): issue prefix, gate commands, source directories, spec paths.

## Security and access

| Threat | Protection |
|---|---|
| Another machine calls the server | It binds to `127.0.0.1` only |
| Another local process, or a web page in a browser, calls the server | The launch token on every `/api/*` route and both sockets |
| A path parameter escapes the project | Every path is resolved against the project root and rejected if it leaves it |
| The interface rewrites history or pushes | No git write from the interface; the git service runs only read commands |
| The agent edits or runs something unapproved | The SDK's tool-approval callback: the owner answers Allow, Allow for this session or Deny, with the diff shown for Edit and Write; the permission mode selector |
| Agent replies, files or diffs inject script into the page | They are rendered as text, highlighted code or Markdown without raw HTML |
| The terminal | A real shell with the user's rights, guarded by the launch token. The server version (v6) needs a container or strict access control |
| Tests spend money | No test calls a paid API; the chat runs against a fake SDK client |

The prototype has no authentication beyond the launch token, no user accounts and no remote server. Those
arrive with v6.

## Repository layout

```text
praxora/
  CLAUDE.md                 # instructions for Claude Code
  LICENSE
  README.md
  pyproject.toml            # v0.1: uv; deps fastapi, uvicorn, pywebview (+ claude-agent-sdk, v0.2);
                            # dev ruff, pytest
  specification/
    VISION.md               # why and for whom, principles, non-goals, glossary
    ARCHITECTURE.md         # this file: components, mechanisms, contracts
    ROADMAP.md              # versions and phases with Goal/Tasks/DoD/Tests
    history/                # the original Full and Prototype specifications (+ Ukrainian copies), frozen
    implementation/         # issues files and reports (generated by the skills)
  app/
    main.py                 # v0.1: start the server, open the window
    server/
      auth.py               # v0.1: the launch token
      chat.py               # v0.2: the Agent SDK session and the chat socket
      files.py              # v0.4: tree and file content
      git.py                # v0.5: log, commit, status
      term.py               # v0.6: the PTY and the terminal socket
      documents.py          # v0.9
      decisions.py          # v0.10
      roadmap.py            # v0.11
    web/
      index.html  app.js  style.css
      vendor/               # xterm.js, highlight.js, markdown-it, diff2html
  tests/
  docs/
    FRICTION.md             # the friction log (from v0.3)
  .claude/skills/           # the delivery skills (CLAUDE.md §Delivery workflow)
```

## Testing and CI

Automated gates need no network and no paid API: the chat runs against a fake SDK client, and the file and
git services run against a temporary git repository.

| Gate | Command | When |
|---|---|---|
| Lint | `uv run ruff check .` | any Python change |
| Tests | `uv run pytest` (single test: `uv run pytest tests/test_x.py::test_name`) | any Python change |

Before v0.1 lands `pyproject.toml`, the gates are `n/a`, not passed.

- **Unit tests** cover the pure logic: path resolution, ignore rules, the git output parsers, the chat
  message mapping, the fuzzy file search, the documents grouping, the decision records, the roadmap parser.
- **Contract tests** pin the seams in §Contracts; a contract change updates the test in the same commit.
- **CI:** none in the prototype; the gates run locally.
- **Manual (owner) checks** are the DoD items that need the running application, a real Claude session or
  Stoa. The owner performs or confirms them.
- **Development on Stoa.** Stoa is the only test project, from the first day the application can run a
  chat (v0.2). It starts with a specification written for this process: mission, architecture and a
  roadmap with phases in the Lumi format. Until the application can do real work (v0.3), development happens in VS Code and there is
  no second copy. From then on the **stable copy** (the last tagged release) is the daily tool and real
  work on Stoa happens on its main branch only with it; a **dev copy** is tried on a temporary Stoa
  **trial branch** in a separate worktree, deleted after the trial and not merged (the owner may merge one
  as an ordinary feature branch after reading its diff). A dev version that behaves well on its trial
  branch is tagged and becomes the stable copy.
- **Friction log.** Every return to VS Code and every manual workaround is written in one line with its
  reason in `docs/FRICTION.md`. These lines become the issues of the next phase.
