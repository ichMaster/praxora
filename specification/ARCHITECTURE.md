# Architecture — Praxora

## Overview

One server owns all the work and all the state; the client is a page that renders what the server sends.
Before any server code, four phases fix how it will look, how it will be tested, how its decisions are
recorded and how its own build is watched: the design mocks and the static page made from them (v0.1,
[design/](design/)), the testing strategy (v0.2, [TESTING.md](TESTING.md)), the decision log (v0.3,
§Decisions) and the run monitor (v0.4, §Event log). Then two axes grow on the one server.
**The application** grows panel by panel: chat, files, commits and terminal (v0.5–v0.13), then documents,
decisions and the roadmap tracker (v0.14–v0.16), and the pipeline's runs (v0.17). **The pipeline** grows
version by version: the skills plugin (v1), the view of the specification flow (v2), the event log as the
source of Praxora's trackers (v3), the decision and validation trackers (v4), the agent farm (v5), the server
in a Docker container on the Linux box, then for other machines (v6, [DEPLOYMENT.md](DEPLOYMENT.md)) and the
projects' deployment (v7). Nothing in the prototype is thrown away; each later version adds to the same server
and the same page.

The prototype (v0):

```text
  pywebview window
    |
    |-- one web page (app/web), no build step
    |
    |  HTTP /api/*     WebSocket /ws/chat     WebSocket /ws/term/{id}     WebSocket /ws/events
    v
  Local server  (FastAPI on 127.0.0.1, a free port, in the window's process)
    |-- projects  --> the projects folder: the list, git clone of a GitHub repository
    |-- chat      --> Claude Agent SDK (Python) --> Claude Code session in the project folder
    |-- files     --> filesystem: tree and content
    |-- events    --> file index + git snapshot --> the change set and the update notice
    |-- git       --> git CLI: any command, as the access table allows
    |-- terminals --> one PTY per terminal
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

The prototype is **one process**: `app/main.py` starts the server on a free port, then opens the window
on it; closing the window stops the server, a clone in progress (its git and its folder), the agent session
and the terminals. From v6.1 the server runs
in a Docker container on the Linux box and the window is an application on the Mac
([DEPLOYMENT.md](DEPLOYMENT.md) §v6.1).

| From | To | Protocol / port | Purpose |
|---|---|---|---|
| pywebview window | local server | HTTP, `127.0.0.1:<free port>` | the page, opened at `/#<token>`, and `/api/*` |
| the page | local server | WebSocket `/ws/chat` | the chat session |
| the page | local server | WebSocket `/ws/term/{id}` | one terminal session on the server |
| the page | local server | WebSocket `/ws/events` | the change set and the update notice |
| local server | filesystem | watcher + periodic rescan | the file index (§Change detection) |
| local server | Claude Code | the Agent SDK's subprocess | the agent session, working in the project folder |
| Claude Code | Anthropic API | HTTPS :443, outbound | model calls, on the owner's Claude subscription (§Configuration and secrets) |
| local server | git CLI | subprocess | any git command, as the access table allows ([ACCESS.md](ACCESS.md)) |
| local server | the projects folder | filesystem, git CLI | the project list; `git clone` of a project added from GitHub, with the owner's own git credentials |
| local server | the user's login shell | PTY | each terminal |
| the page | VS Code | a `vscode://` link, handed to the operating system by the window or the browser | Open in VS Code, for a manual edit |
| the owner's browser | the run monitor (`tracking/dashboard/`, v0.4) | HTTP and WebSocket, `127.0.0.1:8420` | a live pipeline run, beside the application |
| **Inbound from the network** | — | **nothing** | the server binds to `127.0.0.1` only |

## Tech stack

| Technology | Used by | Purpose |
|---|---|---|
| Python 3.11+ with uv | server, `main.py`, `tracking/` | one language for the server; deps pinned in `pyproject.toml` / `uv.lock`; the `praxora` command, installed as Stable with `uv tool install` |
| Docker and compose | the server, from v6.1 | one image; one container per environment, Stable and Dev ([DEPLOYMENT.md](DEPLOYMENT.md)) |
| A macOS application packager (chosen in v6.1) | the client application, from v6.1 | the applications Praxora and Praxora Dev |
| FastAPI + uvicorn | server | the HTTP API, the WebSockets and the static page |
| `claude-agent-sdk` (Python) | chat | the agent engine: the session, streamed partial messages, the tool-approval callback, custom tools (v0.15) |
| pywebview | window | a native window that shows the page and holds no logic |
| git CLI | git service | history, diffs, status, branches and tags; any git command, as the access table allows |
| PTY | terminal | a real shell, not a command box |
| Plain JavaScript, HTML, CSS | page | no framework, no bundler, no build step |
| xterm.js, highlight.js, markdown-it, diff2html | page | terminal, code highlighting, Markdown, diffs; vendored into `app/web/vendor/` |
| ruff + pytest | gates | lint and the unit and contract tests; the Agent SDK is faked, no test calls a paid API |
| Playwright (pytest-playwright) | gates, from v0.2 | the page tests, in the installed Chrome, inside `uv run pytest` ([TESTING.md](TESTING.md)) |

The stack has the same shape as the agent-arena-sandbox dashboard: Python on the server and a page without
a build step.

**The server stays in Python** (decided 2026-12-04, D-001). It does not move to the TypeScript Agent SDK when the
web client grows:

- The code Praxora reuses is Python: the hooks, tracker and dashboard server of agent-arena-sandbox, and
  Lumi. pywebview is a Python library, and the PTY is in Python's standard library.
- Everything the prototype needs from the Agent SDK is in the Python SDK: partial messages, the
  tool-approval callback, setting sources, in-process custom tools, resume and fork, the session list,
  interrupt and the permission mode, with `ClaudeSDKClient` holding one long session per window.
- The Python SDK accepts 10 hook events as code callbacks against TypeScript's 33. The run monitor (v0.4)
  takes its hook events from Claude Code's settings-file hooks, as agent-arena-sandbox does, and those work
  the same under either SDK.
- The page talks to the server only through §Contracts. A larger client can move to TypeScript with a
  build step on its own, with its message types generated from the server's Pydantic models.

**Revisit** only if Praxora needs an Agent SDK capability that the TypeScript SDK has, the Python SDK
lacks, and settings-file hooks cannot provide. Even then, a small TypeScript process for that one
capability comes before moving the server.

## Components

- **Window** (`app/main.py`, v0.5): starts the server, opens the pywebview window on it at `/#<token>`
  (§Contracts), and stops everything when the window closes; it hands a `vscode://` link, and a link to a web
  address, to the operating system. In v6.1 it becomes the client application on the Mac
  ([DEPLOYMENT.md](DEPLOYMENT.md) §v6.1). **The window holds no logic**: the same page must open in an
  ordinary browser, which is the path to the server version (v6). Its menu has **Copy browser link**, which
  puts the page's address, token included, on the clipboard when the owner asks, so the page opens in a
  browser too.
- **Page** (`app/web/`; static in v0.1, served from v0.5): `index.html`; `app.js` and `style.css`, the window
  (the header, the rail, the docks, the overlays); `tokens.css`, the design's tokens in both themes; one
  script and one stylesheet per panel in `panels/`; and the vendored fonts, icons and libraries in `vendor/`.
  It renders what the server sends and keeps no state the server does not have. It does what [UX.md](UX.md)
  describes and looks as the approved design handoff in `specification/design/` (v0.1) shows.
- **Server** (`app/server/`, v0.5): FastAPI on `127.0.0.1` on a free port; from v6.1 in a container on the
  Linux box. One module per concern: `auth.py` (the launch token), `projects.py` (the projects folder, the
  clone, the open project), `chat.py` (the Agent SDK session and the chat socket), `files.py` (tree and file
  content), `events.py` (the file index, the git snapshot and the events socket), `git.py` (log, commit,
  status), `term.py` (the terminals: one PTY each, their routes and socket); later `documents.py` (v0.14),
  `decisions.py` (v0.15), `roadmap.py` (v0.16), `runs.py` (v0.17) and `pipeline.py` (the install's logic in
  v0.13, its routes in v0.18).
- **Access table** (`app/server/access.toml`, v0.5): what each route and socket may write in the project
  and which git operations it may run; the server loads it at start and enforces it. Its readable copy is
  [ACCESS.md](ACCESS.md).
- **Projects** (`app/server/projects.py`, v0.5; decided 2026-12-04, D-008). The projects live in one folder on the
  server: `projects_dir` in `~/.praxora/config.toml`, by default `~/praxora-projects`. Each subfolder that is
  a git repository, or a linked worktree of one (a `.git` folder or a `.git` file), is a project. The window
  starts on the project list; the owner opens a project from it, or adds one from GitHub by its URL, which the
  server clones into the folder. A window holds one project for its whole life; another project is another
  launch of Praxora, on its own port. From v6.1 the server outlives the window, so opening another project
  replaces the open one after the owner confirms. Several projects open at once in one server arrive with v6
  (§From the prototype to the full version).
- **The open project.** Its root is the base for every path parameter, the working directory of the agent
  session and of the terminal, and the repository the git service reads. Until a project is open, only
  `GET /api/projects`, `POST /api/projects/clone`, `POST /api/projects/open` and the settings routes
  answer; every other route and socket answers `no_project`.
- **Stoa:** the real project Praxora is developed and tested on (§Testing and CI). A separate repository;
  neither imports anything from the other.

## Chat (v0.6, v0.7, v0.11–v0.13)

The chat reproduces the Claude Code extension for VS Code, driven by the Claude Agent SDK.

- **Streaming (v0.6).** Partial messages are enabled, so text appears as it is generated.
- **Project settings (v0.6; v0.7).** The session loads the **project, local and user setting sources**, so
  skills, `CLAUDE.md`, hooks and slash commands work as in VS Code, and a rule the owner keeps for the project,
  which the CLI writes to `.claude/settings.local.json` (the `local` source, v0.7; code review v0.6 #9),
  applies in the next session too. Without that option the SDK loads none of them.
- **The trust step (v0.6; code review v0.6 #1, D-067).** The CLI runs headless, which skips Claude Code's own
  workspace-trust prompt, so Praxora asks instead. A project whose `.claude/` or `.mcp.json` holds something
  (hooks, MCP servers, allow rules, `env`, plugins, commands the CLI runs, skills, agents, slash commands with
  what their frontmatter grants, scripts and other files; `.claude/settings.local.json` is read like
  `.claude/settings.json`) loads its own setting sources, project and local, only once the owner trusts it:
  until then the session loads the user source alone, and the Chat panel names what trusting would load. The
  list fails closed: a frontmatter is read as YAML and every key but `name` and `description` is named; a link
  in `.claude/` is named with its target and never followed; a FIFO, a device or a settings file over 1 MiB is
  never read and must be trusted. The page sends Trust with the digest of the list it showed, and a list that
  changed since is refused (`stale_settings`) and shown again, so the owner trusts only what was shown (the
  commit security review of the trust step). The owner's Trust is kept per project, by its root, in
  `~/.praxora/settings.json`; the next turn connects a client with the project's sources and resumes the
  session. A project with only its `CLAUDE.md` loads its sources at once: there is nothing to trust. Trust is
  per folder, as in Claude Code: a later change of a trusted project's settings is not asked about again. A
  rule the owner keeps for the project (v0.7) in a session that loads the project's own sources also adds its
  root to `trusted_projects`, so the file the CLI writes the rule to does not make a project that had nothing
  to trust ask for trust in the next session; a session that does not load them trusts nothing more.
- **One chat per window** (decided 2026-12-04, D-009). The window holds one chat session at a time.
- **Subagents (v0.7).** The agent may start as many subagents as it decides, through Claude Code's own
  Agent tool, inside the one session. Their tool calls and permission prompts appear nested under the card
  of the Agent call that started them (`parent_tool_use_id`).
- **Reconnect (v0.6).** The session and its running turn belong to the server, not to the socket (decided
  2026-12-04, D-010). When the chat socket drops — a page reload, a laptop asleep — the turn goes on. The server
  keeps the messages of the session in memory and, when a page connects, sends them again in order (the
  answered permission prompts and the errors included), followed by every pending `permission_request`. A new
  connection replaces the old one, so one page at a time drives the chat. Everything stops when the window
  closes; from v6.1 the session lives as long as its container.
- **Tool cards (v0.7).** Each tool call is a card: tool name, a short form of its input, a collapsible
  result.
- **Permissions (v0.7).** The same model as the Claude Code extension for VS Code (decided 2026-12-04, D-011).
  The allow and deny rules already in the project, local and user settings apply first, as in the extension.
  For any other call the SDK's tool-approval callback pauses the turn, and the page offers:
  - **Allow**: this call only;
  - **Allow with a rule**: one button per rule the SDK suggests for the call (for Bash a command prefix
    such as `Bash(npm test:*)`; for an edit, accepting edits for the rest of the session), labelled with
    the rule and where it is kept: this session, or the project's `.claude/settings.local.json`, which the
    CLI writes;
  - **Deny**: with an optional note that tells Claude what to do instead.

  Edit and Write show the diff before approval.
- **Permission modes (v0.7).** Default, accept edits, plan and bypass permissions (`set_mode`), as in the
  extension. Bypass permissions runs every tool without a prompt; choosing it asks for confirmation, and
  the page shows that it is on for as long as it is. The mode belongs to the session: the server sets it on
  the connected client at once (the SDK's `set_permission_mode`), so it applies from the next tool call, the
  running turn's included, and passes it to every client it connects later. A rule the owner keeps that sets
  a mode (accept edits for the rest of the session) makes it the session's mode too, and so does a mode the
  CLI reports itself in `system/init` or `system/status` (back to the mode before Plan once the owner allows
  the agent's plan, or into Plan).
- **Sessions (v0.11).** A list of the project's sessions with resume and new, taken from the SDK's
  `list_sessions`. Resuming one sends its earlier messages, read with the SDK's `get_session_messages`,
  never from Claude Code's files directly. The session id comes from the first system message.
- **Stop (v0.11).** A button interrupts the running turn.
- **File mentions (v0.11).** Typing `@` opens a fuzzy search over the file index (`GET /api/files/search`,
  §Change detection).
- **Second priority (v0.11).** The todo list of the turn and its token usage.
- **Model and effort (v0.12).** The owner chooses the session's model, which the SDK's `set_model` changes
  from the next turn on, and its effort (`low` … `max`). The SDK takes the effort only when the session
  connects, so a new effort reconnects the session with `resume` before the next turn.
- **Context (v0.12).** On connect, after a resume and after each turn, the server reads the SDK's
  `get_context_usage`: the tokens used, the limit and the categories that fill it, as `/context` shows them.
- **Commands (v0.13).** Typing `/` opens the commands the SDK's server info lists: Claude Code's own commands
  that work in the session and the project's and user's skills and commands, with their descriptions.
- **Files and images (v0.13).** The owner attaches files, drops them or pastes images. Each one is uploaded
  (`POST /api/attachments`) and kept in `~/.praxora/attachments/`; an image goes to the SDK as an image
  block of the message, and any other file is named by its kept path, so the agent reads it with its own
  Read tool.

## Files (v0.8)

The Files panel is for reading what the agent wrote, not for editing it.

- **Tree.** Loaded one folder at a time. The files git ignores are hidden, by git's own rules: the
  `.gitignore` files, `.git/info/exclude` and the user's global excludes file.
- **Code viewer.** Read-only, with syntax highlighting and line numbers.
- **Markdown.** Rendered with tables and code blocks; a toggle shows the source. A relative link to
  another Markdown file opens inside the application.
- **Changes.** The open file and the tree change only when the owner accepts the update notice; a change
  from the agent, from VS Code or from the terminal is announced the same way (§Change detection).
- **Open in VS Code.** A link on every file, for a manual edit: `GET /api/file` returns the file's
  `vscode://` link, and the application or the browser hands it to VS Code ([DEPLOYMENT.md](DEPLOYMENT.md)
  §Open in VS Code). The server starts no program on the host.

## Commits (v0.9)

The Commits panel shows history and diffs, and performs no git writes.

- **History.** Hash, date, author, subject, tags and branch for each commit, loaded in pages.
- **Commit view.** The list of changed files and a unified diff per file.
- **Working tree.** The uncommitted changes as a diff, to see what the agent has done since the last
  commit.
- **Read-only.** No commit, checkout, reset or push from the panel. Through the chat the user may have the
  agent run any git command; the terminal is a real shell.

## Terminal (v0.10)

The Terminal panel is a real shell, not a command box.

- **Implementation.** xterm.js on the page, a pseudo-terminal on the server, one WebSocket per terminal
  between them.
- **Start.** The user's login shell, opened in the project root.
- **A session on the server** (decided 2026-12-04, D-012). The shell belongs to the server, not to the page's
  connection. Another panel shown, a page reload or a dropped socket leaves it running; a page that
  connects again reattaches to the same shell, and the server sends its recent output again from a
  scrollback buffer.
- **No SSH.** The page reaches the shell over `WS /ws/term/{id}`, guarded by the launch token; no SSH server,
  host account or key is involved. A browser cannot open an SSH connection, so SSH would still need a relay
  over a WebSocket and a second set of accounts. To reach another machine, the owner runs `ssh` inside the
  shell. From v6.1 the shells run in the environment's container on the Linux box, and later in a container
  per user.
- **Several terminals** (decided 2026-12-04, D-013). The owner may open several terminals, each its own shell
  and its own session on the server, and close any of them. All of them are killed when the window closes.
- **Behaviour.** Colours, resize, interactive programs.

## Change detection (v0.8)

The owner may change the project in parallel outside Praxora — in VS Code, in the terminal or with any
other tool — while the agent changes it from the chat (decided 2026-12-04, D-014). Praxora notices every change,
shows the owner what changed, and updates its views only when the owner agrees. `app/server/events.py`
holds this.

- **File index.** The server keeps an index of the project's files that git does not ignore (the rules of
  §Files), without `.git`, which feeds only the git snapshot: path, size, modification time and a content
  hash. It is built at start, kept current by a filesystem watcher, and checked by a periodic rescan, because
  a watcher can miss events. It lives in memory only. The same index serves the `@` file search (v0.11).
- **Git snapshot.** The server keeps the git state: the current branch and HEAD commit, the branches and tags,
  the uncommitted changes, and ahead/behind against the upstream as of the last fetch. It is read again when
  the git directory changes: `.git`, or for a linked worktree its own git directory and the common one (`git
  rev-parse --git-dir --git-common-dir`). Praxora never fetches; a fetch is the user's, made through the chat,
  the terminal or VS Code.
- **Change set.** The current index and git snapshot are compared with the **baseline**, the state the
  page last showed. The result is the change set: files added, modified or deleted, and git changes —
  the branch switched, new commits, tags added or removed, the uncommitted changes changed, ahead/behind.
  A file change that matches a tool call of the agent is marked as the agent's; a write of Praxora's own
  (the decision files, v0.15) as Praxora's; every other change as made outside Praxora.
- **The update notice.** The server sends the change set over `WS /ws/events`. The page never reloads a
  view by itself: it shows a notice of what changed, naming the open file if it is among them, with an
  Update button. Update sends `update`; the server moves the baseline to the current state, and the page
  fetches its views again. On reconnect the server sends the change set since the baseline again.
- **Not the runs.** The runs folder (v0.17) is gitignored, so it is not in the index or the change set; a
  run's progress reaches the Run panel live (§Run panel).
- **Not the decision queue.** A new or answered decision reaches the Decisions panel live (§Decisions,
  simplified); the two decision files show in the change set as Praxora's own.
- **Open in VS Code.** The file's `vscode://` link opens it in VS Code. The edits made there come back
  through the update notice.

## Server API

Fifteen HTTP endpoints and three WebSocket routes cover v0.5–v0.13; each later phase adds its own
endpoints. Their request and response shapes and every socket message are in [CONTRACTS.md](CONTRACTS.md).

| Endpoint | Purpose | From |
|---|---|---|
| `GET /api/projects` | The projects in the projects folder: name, current branch | v0.5 |
| `POST /api/projects/clone` | Clone a GitHub repository into the projects folder | v0.5 |
| `POST /api/projects/open` | Open a project in this window, once (from v6.1, replace the open one after the owner confirms) | v0.5 |
| `GET /api/project` | The open project: name, root path, current branch | v0.5 |
| `GET /api/settings`, `PUT /api/settings` | Praxora's settings: the theme | v0.5 |
| `GET /api/tree?path=` | One folder of the tree | v0.8 |
| `GET /api/file?path=` | File content, type and its `vscode://` link | v0.8 |
| `WS /ws/events` | The change set and the update notice (§Change detection) | v0.8 |
| `GET /api/git/log?skip=&limit=` | A page of commit history | v0.9 |
| `GET /api/git/commit/{sha}` | Changed files and diff of one commit | v0.9 |
| `GET /api/git/status` | Uncommitted changes as a diff | v0.9 |
| `GET /api/terminals` | The open terminals | v0.10 |
| `POST /api/terminals` | Start a new shell in the project root | v0.10 |
| `DELETE /api/terminals/{id}` | Kill one terminal | v0.10 |
| `GET /api/sessions` | The project's chat sessions | v0.11 |
| `GET /api/files/search?q=&limit=` | The `@` file search over the file index | v0.11 |
| `POST /api/attachments` | Keep a file the owner attaches to a chat message | v0.13 |
| `WS /ws/chat` | The chat session | v0.6 |
| `WS /ws/term/{id}` | One terminal's input and output | v0.10 |
| `GET /api/documents?q=` | Documents by group and by roadmap phase, filtered by title | v0.14 |
| `GET /api/decisions`, `POST /api/decisions`, `POST /api/decisions/{id}/answer` | The decision queue and history | v0.15 |
| `GET /api/roadmap` | Roadmap execution state | v0.16 |
| `GET /api/runs` | The open project's pipeline runs | v0.17 |
| `GET /api/runs/{run_id}` | One run's state: header, KPI row, run tree | v0.17 |

Messages on the chat socket:

| Direction | Types |
|---|---|
| Client to server | `prompt`, `permission_response`, `interrupt`, `set_mode`, `resume` |
| Server to client | `session`, `user_prompt`, `text_delta`, `tool_use`, `tool_result`, `permission_request`, `permission_resolved`, `decision_request`, `turn_end`, `error` |

`tool_use` and `tool_result` carry `parent_tool_use_id`, which places a subagent's call under its Agent card.
`permission_request` carries the SDK's suggested rules; `permission_response` carries Allow, one of those
rules unchanged, or Deny with an optional note. When a page connects, the server first sends the messages of
the session so far (`permission_resolved` and `error` included), then every pending `permission_request`
(§Chat). `session` (the session id, the permission mode, whether a turn runs) comes first on connect and again
on each change; `user_prompt` echoes a prompt so that a page that connects later shows it too.

Messages on the events socket:

| Direction | Types |
|---|---|
| Server to client | `changes` (the change set since the baseline); `decision` (a decision record, v0.15); `run` (a run's new state, v0.17) |
| Client to server | `update` (the owner accepted; move the baseline) |

Messages on a terminal socket:

| Direction | Types |
|---|---|
| Client to server | `input`, `resize` |
| Server to client | `output` (the scrollback first, on connect), `exit` |

Every `/api/*` request and every socket carries the launch token; the static page needs none. Until a project
is open, every route and socket other than `GET /api/projects`, `POST /api/projects/clone`, `POST
/api/projects/open` and the settings routes answers `no_project`. Every path parameter is resolved against the project root and
rejected if it leaves it. What each route and socket may write, and which git operations it may run, is in
[ACCESS.md](ACCESS.md).

## Documents (v0.14)

The Documents panel opens the documents the pipeline reads and writes in two clicks, without browsing the
tree.

- **Groups.** Specification (mission, architecture, roadmap, features), Issues, Execution reports,
  Reviews, Release notes, Project guides (`README.md`, `CLAUDE.md`, `docs/`).
- **By roadmap phase.** For one phase, its issues file, execution report and review are listed side by
  side.
- **Configuration.** `.praxora/documents.yaml` in the project maps each group to path patterns. The
  defaults cover both layouts in use: `specification/` with `specification/implementation/` (Praxora and
  Stoa), and `specification/roadmap/implementation/` (Lumi).
- **From the chat.** A tool card that wrote or edited a Markdown document has an Open button, and file
  paths in the agent's replies are links.
- **Finding.** A recent list and a search by title.

## Decisions, simplified (v0.3, v0.15)

Decisions are kept in one append-only file and listed in one generated document. The file comes with the
delivery pipeline's tooling (v0.3), so that the decisions of every run and of the specification are records
before Praxora can show them; Praxora shows them as an open queue and a history from v0.15 (decided
2026-12-06, D-024). There is no event log of decisions yet.

- **Record.** Id, date, question, options, the recommended option with its reason, chosen option, decided
  by, rationale, links to a document, a phase, an issue or a commit, the phase it is due at, the group of the
  records asked together as one table, status (open, decided, superseded).
- **Storage.** `.praxora/decisions.jsonl` in the project, one line per change: a decision requested,
  decided or superseded, keyed by its id. A decision's current state is its last line. Lines are only
  appended, one at a time, and ids are sequential and never renumbered. `specification/DECISIONS.md` is
  generated again after each line. These lines become the `decision.*` events of v4.
- **One writer.** `tracking/decisions/` (standard library only) is the only code that writes the two files:
  the `decision` skill runs its command, `python -m tracking.decisions` with the verbs `open`, `answer`,
  `record`, `supersede`, `list` and `due` (v0.3), and Praxora's server imports it (v0.15). A change it
  refuses writes nothing; `due` exits non-zero while a record is open at the phase, which is how
  `generate-issues` stops.
- **From the delivery skills (v0.3).** Through the `decision` skill, a skill records each question it puts
  to the owner with the answer, each waived check, each held finding and each owner step agreed at the start
  of a run (the pipeline guide's **Decisions** section lists the steps). `generate-issues`
  does not start a phase while a decision due at it, or before it, is open. Only the orchestrating session
  writes; a fork never does. Who decides: an agent decides only reversible matters inside the approved scope,
  and its choices of implementation stay in its commits; a question for the owner, and any change of scope,
  of a contract or of the order of the phases, is a record.
- **From daily use (v0.7).** A function the owner misses is a gap, and a gap is an open record: whether to add
  it, and in which phase. A failure is a bug in the bug log instead (§Testing and CI).
- **From the specification (v0.3).** A decision the specification states is one record, and each document
  that states it names its id (`D-###`), or its successor's once it is superseded; VISION §Open questions
  links to the open records.
- **Commits.** A delivery skill commits the two files with the step that made the decision. Praxora never
  commits them: they show as uncommitted changes and are committed with the work, by the owner or by the
  agent through the chat.
- **From the agent** (v0.15). The server gives the session two custom tools through the SDK: `request_decision`
  pauses for the owner's answer, and `record_decision` logs a decision the agent made itself. From v0.19 a
  request carries a comparison to show with it, and from v0.20 a whole table of rows, answered at once in the
  Spec panel.
- **From the owner** (v0.15). A Record decision button on any chat message, and a form in the panel.
- **The agent is told to use them.** A line appended to the session's system prompt asks the agent to put
  every question for the owner through `request_decision` and to log its own decisions through
  `record_decision`.
- **Panel.** The open queue on top with answer buttons; below it the history, filtered by document and
  status.
- **Live.** The queue does not wait for the update notice: each appended record reaches the page as a
  `decision` message over `WS /ws/events`, and the panel shows it at once. While `request_decision` waits,
  the chat shows the question with a link to it (`decision_request` on the chat socket, sent again to a
  page that reconnects). The two files still show in the change set as Praxora's own, for the Files panel.
- **Not yet.** Decisions derived automatically from the event log, permissions, approvals or reviews (v4).

## Execution tracker (v0.16)

The tracker shows how far the roadmap is executed, derived from files and git only.

- **Sources.** The headings and Status lines of `specification/ROADMAP.md`, the implementation folder,
  the release tags.
- **Tree.** Version, then phase, each with a status derived from its artifacts: Completed when its release
  tag `vA.B.0` exists, In progress when its issues file exists, Planned otherwise. The phase's Status line
  in ROADMAP.md is shown beside it, and a mismatch (completed without a tag, or a tag with a planned
  Status line) is flagged.
- **Artifacts per phase.** Whether the issues file, the execution report, the review and the release tag
  exist; each one links to the Documents panel or to the commit.
- **Counts.** Issues per phase from the summary table of its issues file, and phases released out of the
  total.
- **Behaviour.** Read-only; a changed file or a new tag reaches it through the update notice (§Change
  detection).
- **Not yet.** Live progress by step and issue in this panel (v3); from v0.17 the Run panel shows a run's
  progress beside it.

## Run panel (v0.17)

The run monitor of v0.4 in Praxora's own page: the open project's pipeline runs, shown as they are written.
`app/server/runs.py` holds it.

- **Source.** The open project's runs folder: `tracking/runs/` in v0, the layout of this repository; from v1
  the folder the plugin's configuration names. One run is `<run-id>/events.jsonl`, and `current` names the
  active run ([CONTRACTS.md](CONTRACTS.md) §The event log).
- **Reducer.** Each run is reduced with the tracker's reducer (`tracking/tracker/`, standard library only),
  so the panel shows the state the dashboard shows. Besides the decision log (§Decisions), it is the one
  import from `tracking/` into `app/`; `tracking/` imports nothing from `app/`. A malformed line is set aside and counted; a log being written
  is read up to its last whole line.
- **State.** The run list (id, command, plan, start, end, status); for one run, the run header (the deepest
  running node and the ETA range), the KPI row and the run tree (version, phase, step, wave, issue), each
  issue with its fork, attempts, send-backs and merged commit.
- **Live.** The server watches the runs folder with the watcher and the rescan of §Change detection. When a
  run's log grows, it sends `run` with the run's new state over `WS /ws/events`, at most once a second per
  run, and the page shows it at once. A run's log only grows, and the panel follows a run as the chat
  follows a turn; it adds to what it shows and never replaces a view of the project. The runs folder is
  gitignored, so it is outside the file index and the change set.
- **Read-only.** It never writes the runs folder and runs no git.
- **Not yet.** The dashboard's charts, the history across runs and the reconcile report (v3.1); the
  dashboard of v0.4 shows them until then.

## Target design (v1–v8)

### Roles

One human role, five agent roles and the deploy agent. An agent role is a configured Claude Code session,
not a separate program; the deploy agent is a small service.

| Role | Who | Responsibility |
|---|---|---|
| Owner | Human | Approves the spec, makes decisions, confirms manual checks, confirms production releases |
| Spec agent | Agent | Drafts the spec from the owner's intent, reconciles it with the code |
| Planner | Agent | Decomposes a roadmap phase into dependency-ordered issues with acceptance criteria |
| Executor | Agent, many | Implements one issue in its own worktree: code, tests, gates, one commit |
| Reviewer | Agent | Reviews a finished phase in a fresh session, ranks findings, fixes the fix-now ones |
| Release agent | Agent | Bumps the version, writes the changelog, tags |
| Deploy agent | Service | Moves green builds to dev and confirmed tags to production |

- **Several users (v6).** For now every user can do everything: each user has all of the owner's rights,
  and there are no roles or permissions (decided 2026-12-04, D-004).
- **State is derived.** Every panel is a reduction of the event log plus git; the server keeps no second
  copy that can drift.
- **Documents live in the repository** as Markdown: the spec, the issues files, the execution and review
  reports.
- **The server is the same program locally and remotely.** Moving to a host adds authentication and
  project isolation, not a rewrite.

### Specification flow (v2–v4)

A spec is written in a guided dialogue, approved by the owner, and changed only through recorded
proposals. The file names below are the Lumi layout; a project's configuration may name others.

It is built in three steps (decided 2026-12-04, D-015), after the skills that write it:

- **v0.19–v0.20, the skills** (decided 2026-12-06, D-034 and D-040). `spec-from-concept` writes a new project's specification
  from its concept, and `design-options` changes an existing one, one target at a time; the Spec panel starts
  them and shows their runs. v0.20 rewrites the steps below as `spec-from-concept`'s steps.
- **v2, the view.** The Spec panel shows the steps below and, for each, its documents: whether they
  exist, when they last changed and by which commit. It reads files and git only, records nothing and has
  no status.
- **v3, the live state.** `spec.*` events in the event log show which step runs now, and in which session.
- **v4, the statuses.** The spec authoring skills, the intake answers and the approvals as decision
  records, the approval gate, and change proposals with their status.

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

Each roadmap phase passes through its steps in a fixed order. The code is reviewed and fixed at two levels, each
review with its own report: every phase, once it is built and tried; and every version of a run's plan once,
in its last phase of the plan, before that phase's release (D-064).
The pipeline runs **through GitHub only** (decided 2026-12-04, D-003): a project has a GitHub remote and `gh`
is logged in. There is no offline flow.

| Step | Skill | Output |
|---|---|---|
| 1 | `generate-issues` | A dependency-ordered issues file with acceptance criteria per issue, reconciled against the real code before it is written |
| 2 | `upload-issues` | GitHub issues with labels and dependencies |
| 3 | `execute-issues` | The issues in parallel waves by the dependency table; one commit per issue, gates green on the merged result, the issue closed, an execution report |
| 4 | `review-and-fix-issues vA.B` | `vA.B-code-review.md`: the phase's code reviewed, every finding ranked; every HIGH and MEDIUM finding fixed with a regression test; a LOW finding is never fixed, only deferred to its home (D-068) |
| 5 | `review-and-fix-issues vA` | Only in the last phase of a version in the run's plan. `vA.B-version-code-review.md`: the code of every phase of the version so far reviewed again, every finding ranked, the open findings of the earlier reviews included; only the HIGH and MEDIUM findings fixed, with regression tests; the fixes ship in the phase's release |
| 6 | `release-version` | Version bump, changelog, tag `vA.B.0` |

- **One orchestrating skill**, `ship-phase`, sequences the steps.
- **`harden-findings`** runs on its own, outside the steps: it reads the review documents and fixes the HIGH
  and MEDIUM findings they still list as open, and with `--release` ships the fixes as a patch.
- **The run monitor** (v0.4, §Event log). Each skill emits one event per transition, the hooks record every
  Bash, Write and Edit call, and the dashboard shows a run live: where it is now, the waves and their forks,
  the ETA range, the failures, the findings and the tokens spent.
- **The decision log** (v0.3, §Decisions). The `decision` skill records each decision a run meets in
  `.praxora/decisions.jsonl`, and `specification/DECISIONS.md` lists them; `generate-issues` does not start a
  phase while a decision due at it is open.
- **Waves of forks** (decided 2026-12-04, D-016). `execute-issues` reads the issues file's dependency table and
  runs every issue whose dependencies are done at the same time, each in a forked subagent: a copy of the
  orchestrating session with its full context (the specification, the issues file, the earlier results)
  that works in its own git worktree. The orchestrator merges the commits one at a time by cherry-pick,
  reruns the gates on the merged result after each, and sends an issue back on a conflict or a red gate.
  At most three forks run at once by default. Phases stay sequential. Issues that change the same file
  are never in one wave, so `generate-issues` names each issue's files and makes such issues dependent.
- **The testing skills** (built in v0.2, used from v0.3, [TESTING.md](TESTING.md)):
  - `test-plan` runs before step 1, and `generate-issues` gives each issue its tests from the plan;
  - `owner-trial` is the owner's trial between steps 3 and 4: it hands the owner the phase's checklist for
    the build of the project being built, and records the answers (the skills run from that project's root,
    so it makes no trial branch of another project; D-075);
  - `test-audit` runs before step 4, and `review-and-fix-issues` takes its findings as input.

  All three write one document per phase, `vA.B-testing.md`, in the structure TESTING.md gives it.
- **The issues file and GitHub.** The issues file is the generated record in the repository; GitHub
  Issues hold each issue's status and its link to the closing commit.
- **Hand-offs are gated.** Release happens only when fix-now items are committed, the gates are green and
  the owner has confirmed the manual checks.
- **Project-independent skills** (decided 2026-12-05, D-020, in v0.2's owner trial). No skill names a project, branch,
  path or command. Each reads `.claude/pipeline/config.yaml`: the project's name and branch, the issue prefix
  and areas, the spec paths, the source folders and shared files, the gate commands, the trial project and its
  branches, the installed release. The project's own rules for the skills (how each component is built, the
  review checklist, the security invariants, where each phase is tried) are in `.claude/pipeline/guide.md`. From
  v1 the skills ship as one plugin, and each project supplies these two files. Until then, `praxora pipeline
  install` (v0.13) and the Pipeline panel's Install (v0.18) copy them into a project, with a manifest of what
  they copied ([features/pipeline-install.md](features/pipeline-install.md)). The specification skills
  (`design-options` v0.19, `spec-from-concept` v0.20, `onboard-project` v1.1) are started from the Spec and
  Pipeline panels, whose buttons send the skill's command to the chat, and they write their steps to the run
  monitor's log, which the panels show.
- **Gates never call paid APIs.** Models and external services are mocked in tests.

This repository builds itself with the same skills, in `.claude/skills/`, with Praxora's values and rules in
`.claude/pipeline/` (CLAUDE.md §Delivery workflow). v1 packages them as the plugin.

### Agent farm (v5)

The farm runs the issues of one phase in parallel; phases themselves stay sequential.

The delivery skills already run a phase's independent issues at once (§Delivery pipeline, waves of
forks): forked subagents inside one chat session, each in its own worktree. The farm moves this into
Praxora itself. Each executor is its own SDK session held by the session manager, it outlives the chat
turn that started it, it appears in the Run tree and the event log under its own id, and its question
blocks only its own issue. The reviewer is the opposite of a fork: a fresh session without the
implementation's context.

- **Scheduler.** It reads the dependency tree from the issues file. An issue becomes ready when all its
  dependencies are merged.
- **Isolation.** Each executor works in its own git worktree with its own SDK session.
- **Merge queue.** Finished issues are integrated one at a time. The gates run again on the merged result;
  on a conflict or a red gate the issue goes back to its executor.
- **Concurrency limit.** Configurable per project, three executors by default.
- **Cost.** For now no spending limit per run or per agent (decided 2026-12-04, D-005); the concurrency limit is
  the only bound.
- **Identity.** Every event carries the agent id and the worktree, so the log always shows who did what.
- **Independent review.** The reviewer runs in a fresh session that has not seen the implementation being
  reviewed.
- **Human in the loop.** A question from an agent goes to the owner's decision queue. An agent waiting
  for an answer blocks only its own issue.

### Event log (v0.4, v0.17, v3)

One append-only JSONL file per run is the backbone; every tracker and every panel is a reduction of it.
The event log, the hooks, the reducer and the dashboard come from agent-arena-sandbox's `codegen/`.

- **v0.4, the run monitor.** They arrive as delivery tooling in `tracking/`: the skills emit, the hooks
  record, and the dashboard on `127.0.0.1:8420` shows a run live. Nothing in `tracking/` imports from
  `app/`. The log is `tracking/runs/<run-id>/events.jsonl`, gitignored. The emit command never stops a step:
  it always exits 0, and prints the reason of an event it did not write on stderr, so the skill sends it again
  corrected. A run's clock counts only its working time: not the time it waits for the owner, nor the time
  between sessions.
- **v0.17.** Praxora's server reads the open project's runs with the tracker's reducer, and the Run panel
  shows them live (§Run panel).
- **v1.** The plugin carries the tracker and the hooks, so every project's runs are recorded; the
  project's configuration file names its runs folder.
- **v3.** The log becomes the source of the trackers: the Run panel gets the dashboard's charts and the
  reconcile report, and the execution tracker and the Spec panel go live.

| Source | Written by | Records |
|---|---|---|
| Skill events | The agent, at each transition in a skill | What a step means: issue, attempt, test counts, findings, tags |
| Hook events | The Claude Code harness, on every Bash, Write and Edit call | What was actually run or written; the agent cannot skip it |
| Git | Commits and tags | What landed |
| Transcripts | Claude Code, for each session and subagent | The tokens each assistant message spent: only its `model` and `usage` are read, never a prompt, a reply or a tool's output |

- **Tree.** run, version `vA`, phase `vA.B`, step, issue; an issue also carries its wave and its fork
  (§Delivery pipeline). Every node has a start, an end, a status and a payload.
- **Write rules.** One write per line, schema-validated, credential-shaped values redacted, at most 4096
  bytes.
- **Tokens.** The dashboard reads the transcripts of the sessions a run's hook events name, under Claude
  Code's configuration folder (`CLAUDE_CONFIG_DIR`, else `~/.claude`), and the reducer, given their usage,
  attributes each message to the step, issue (a fork's) or review fix it was written in, priced at the API's
  list price (`tracking/tracker/usage.py`); the runs use the subscription, so the price is an equivalent,
  not a bill (CONTRACTS.md §Runs, `panels.tokens`).
- **Reconcile report.** It compares skill events, hook events and git, and reports where they disagree, in
  `tracking/runs/<run-id>/reconcile.md` (`python -m tracking.tracker.reconcile`); a report, never a gate.
- **Required for the farm.** Hook events carry the issue and the agent id, and skill events are emitted at
  the transition, not batched after the work.
- **New event families.** `decision.*`, `criterion.*`, `spec.*` and `deploy.*` join the existing pipeline
  events.

### Decision tracker (v4)

A decision is a first-class record in the event log, not a sentence lost in a report. The v0.15 file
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

### Validation tracker (v4)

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

The projects' deployment (green main to dev, a release tag to production after the owner confirms,
rollback by the previous tag, the deploy agent and the Deploy panel) is in
[DEPLOYMENT.md](DEPLOYMENT.md) §Projects' deployment, beside Praxora's own environments.

### SDLC improvements (v8)

The parts of the AI SDLC target that no earlier version builds (ROADMAP §v8; decided 2026-12-11, D-087;
docs/praxora-sdlc/PRAXORA-SDLC.md §23.2). Each changes the delivery skills of the plugin, the decision log or
both; none adds an agent loop of Praxora's own.

- **The story's order.** `/ship-phase` runs the story review & fixes before Deploy & Test and the acceptance;
  `/generate-issues --append` adds a task to the story being built, and `/execute-issues` takes it in its next
  wave.
- **Change requests.** A skill reads a bug or a request against the code and the specification and proposes
  its route; the triage by the PO and the SA is a decision record of its own kind; the change request is a work
  item with the statuses New, Analysed, Triaged and Routed, kept in the story's changes file.
- **Gate records.** G5 (the test plan), G6 (each task's Manual Validation, before its pick, blocking only its
  own task), G7 (the build verified at Deploy & Test) and G8 (the acceptance of the testing report) are
  records of the decision log, each opened by the step that needs it and each a switch of `ship_phase_steps`.
- **Task agents.** A task's fork starts the Agent SDK's subagents for the code, the autotests and the
  documents, as sub-tasks, and makes the task's one commit; a setting of `execute_issues`.
- **Roles.** When several people share a project, a person may hold named roles, and a record is answered
  only by a holder of its role (D-088, due at v8.5; D-004 reopened).
- **Tests in an environment.** Smoke and end-to-end tests run after each deploy of v7, and each deploy writes
  a deploy report.
- **L6 from the figures.** At the end of each run, a report of the run monitor's figures across runs proposes
  a change of the pipeline configuration, as an open decision.

### Client application

The client is one web page with eleven panels; the prototype delivers the first five, simplified forms of the
next two, and the Run panel without its charts. The client does not include a code editor; a file opens in an
external editor for manual changes. What the client does, screen by screen, is in [UX.md](UX.md).

| Panel | Purpose | Arrives in |
|---|---|---|
| Chat | A Claude Code session in the format of the VS Code extension | v0 |
| Files | Project tree, code viewer, rendered Markdown | v0 |
| Commits | History and diffs | v0 |
| Terminal | A shell in the project folder | v0 |
| Documents | Spec documents and pipeline artifacts, by group and by roadmap phase | v0 |
| Decisions | The open queue and the history | v0 simplified, v4 full |
| Roadmap | Roadmap execution by version and phase | v0 from files and tags, v3 live |
| Run | The run monitor of v0.4 inside the page: the live run tree (version, phase, step, wave, issue, fork), the ETA range; then the charts and the reconcile report | v0.17 run tree, v3 charts |
| Spec | The specification flow and its documents; then the step running now; then approvals, statuses and change proposals | v2 view, v3 live, v4 statuses |
| Validation | Criteria by phase and issue, with evidence | v4 |
| Deploy | Environments, tags, confirmations | v7 |

### From the prototype to the full version

- **Tracking.** The reducer that feeds the Run panel from v0.17 also feeds the execution tracker, which
  then shows live steps and issues instead of files and tags (v3); the tracker and the hooks reach every
  project through the plugin (v1).
- **Decisions.** The decisions file becomes `decision.*` events, and permission prompts, approvals and
  waivers feed the queue automatically.
- **Validation.** The acceptance criteria in the issues files gain statuses and evidence.
- **Server version.** The same server moves into a Docker container on the Linux box, where development moves
  from the Mac (v6.1); then a browser on another machine replaces the pywebview window, and authentication and
  project isolation are added, with a container per user for the terminals.
- **Several projects.** In v0 a window opens one project, and another project is another launch of Praxora. In
  v6 one server holds several open projects, each with its own chat session, terminal and file index, and the
  page switches between them (decided 2026-12-04, D-017).
- **Farm.** The session manager goes from one session to one per worktree.

## Contracts

Changing any of these updates this document when the list changes, CONTRACTS.md for the shapes, and the test
that pins it, in the same commit; a change to the access table also updates ACCESS.md and `access.toml`. The
shapes themselves (each route's request and response, each socket message, each file format) are written out
in [CONTRACTS.md](CONTRACTS.md):

- **The HTTP API surface** (§Server API): paths, query parameters and response shapes; one size limit, 1 MiB,
  for a JSON request body and a socket message, over which the server answers `too_large` before it parses
  anything (v0.6; code review v0.5 #9).
- **The chat socket messages** (§Server API): the types in each direction and their fields,
  `parent_tool_use_id` and the permission rules included, the short form of a tool call's input and the diff
  of an Edit or a Write (v0.7), the messages sent again on connect, and the close code `4000` of a connection
  another page replaced (v0.6).
- **The terminal routes and socket messages** (v0.10): list, start and kill; input, resize, output and exit;
  the scrollback sent on connect.
- **The events socket messages** (v0.8): `changes` with the change set (files added, modified, deleted, each
  the agent's, Praxora's own or outside Praxora; the git changes) and `update`. The page never updates a view
  of the project before `update`. From v0.17, `run` with a run's new state, which the Run panel shows at once.
- **The launch token rule** (decided 2026-12-04, D-018): generated at each launch; required on every `/api/*`
  route and on every socket. The window opens the page at `/#<token>`: the fragment never reaches the
  server, so the token is in no request line and no log. The page keeps it in `sessionStorage` and sends
  it in the `Authorization: Bearer` header on HTTP and in the `Sec-WebSocket-Protocol` header on a
  socket, where the server checks it before accepting. The static page holds no data and needs no token. The
  window's Copy browser link (v0.5) puts the address with its token on the clipboard, at the owner's request
  only. A `Host` or `Origin` that is not the server's own is refused before the token is checked (D-049).
  Pinned by a test that calls each route and socket without it, with it in a query string, and from another
  host and origin.
- **`~/.praxora/config.toml`** (v0.5): `projects_dir`, the projects folder; `~/praxora-projects` when the file
  or the key is missing, the file does not parse or the value is not a path. From v6.1, `[environments.stable]` and `[environments.dev]` with their box and port
  ([DEPLOYMENT.md](DEPLOYMENT.md)).
- **`~/.praxora/settings.json`** (v0.5): Praxora's own settings, written only by `PUT /api/settings`: the
  theme, `system`, `light` or `dark`.
- **The environments** (v6.1): the token file `~/.praxora/<env>/token` (mode 0600, a new token at each start
  of the container), the published ports on `127.0.0.1` only, the mounts, and no Docker socket in the
  container. Pinned by tests of the token file, of the application's start sequence and of the compose file,
  when v6.1 is written.
- **The event log** (v0.4): the event envelope and catalogue, the scope (run, version, phase, step, issue,
  with the wave and the fork), the append rule, the runs folder of the main working tree, the reduced state
  (CONTRACTS.md §Runs) and the reconcile report's place. Pinned by `tests/contract/test_event_log.py` (the
  catalogue against CONTRACTS.md, the standard-library rule, every start ended, the reduced state against
  §Runs) and the tracker's tests over the golden runs of `tests/tracking/golden/runs/`. From v0.17 the run state the server sends is pinned by the run tests over the same golden
  fixtures.
- **The path rule:** every path parameter is resolved against the project root and rejected if it leaves
  it (`..`, an absolute path, a symlink out). Pinned by traversal tests.
- **The access table** (decided 2026-12-04, D-019): [ACCESS.md](ACCESS.md) lists, for every route and socket,
  the project paths it may write and the git operations it may run. The server may run any git command,
  and routes may write to the project, but only as the table allows: the server loads the same table from
  `app/server/access.toml` at start and refuses any write it does not list. No route changes the git
  state of an existing repository (no commit, checkout, reset, merge, push, tag, ref or index change);
  the clone route (v0.5) only creates a new repository in the projects folder, and the decision routes
  (v0.15) are the only ones that write project files. The chat and the terminals may do anything:
  through the chat the user may have the agent run any git command, and each terminal is a real shell.
  Pinned by a test that checks that ACCESS.md, `access.toml` and the real routes match, and that calls
  every route against a temporary repository and finds only the changes the table lists.
- **The Agent SDK session options:** the working directory is the project root, the setting sources are
  project, local and user, the project's two, `project` and `local` (the project's
  `.claude/settings.local.json`, v0.7), only once the owner trusts its settings or when it has none (the
  trust step, §Chat), partial messages are on, the permission mode is the session's, `default` until the owner
  chooses another (`set_mode`, v0.7), passed to the CLI at every connect (which overrides a `defaultMode` the
  loaded settings set, so the session runs in the mode the page shows) and set on the connected client at once
  with the SDK's `set_permission_mode`; the CLI starts with `--allow-dangerously-skip-permissions`, which lets
  the owner choose bypass permissions later in the session and turns nothing on by itself, as the extension's
  own setting does; tool approval goes through the callback (v0.7: the session's `can_use_tool`, which the CLI
  asks about every call no rule of the loaded settings, or the mode, decides; its result is only ever built
  from the owner's `permission_response`, or is a denial when the turn ends or the window closes first; in
  v0.6 there was none, and the CLI refused a tool that needed approval), and the session runs on the
  subscription (the cleared environment, the settings check and the `apiKeySource` check, below). The
  permission modes are the extension's four, bypass permissions included, and a rule the owner picks goes back
  to the SDK unchanged.
  From v0.15 the session also gets the two decision tools and one line appended to its system
  prompt that tells the agent to use them. Pinned with the fake SDK client.
- **`.praxora/documents.yaml`** (v0.14): the group names, the pattern syntax and the defaults.
- **The decision record and `.praxora/decisions.jsonl`** (v0.3; the tools v0.15): the fields, `due`
  included, a `document` link that stays inside the project, append-only lines of at most 64 KiB, ids never
  renumbered; `specification/DECISIONS.md` generated from it in one format; the command
  `python -m tracking.decisions`, its verbs and exit codes; from v0.15 the custom tools `request_decision`
  and `record_decision`. Pinned by the decision log's tests and by a test that reads this repository's own
  log.
- **The roadmap format the tracker reads** (v0.16): `## vA` version headings, `### vA.B` phase headings, the
  `**Status:**` line of a version and of a phase, the phases only outlined, the issues file's summary table, and
  release tags `vA.B.C`; any other line of a version or a phase is skipped. Praxora's own
  [ROADMAP.md](ROADMAP.md) and its delivery skills use the same format.
- **The pipeline configuration** (v0.2, decided 2026-12-05, D-020): `.claude/pipeline/config.yaml`, every
  project-specific name, branch, path, command and phase number the delivery skills use, and the guide it
  names, `.claude/pipeline/guide.md`, with the project's rules for them. No skill names a value the
  configuration holds. Its optional `optional_skills` names a skill of a plugin outside the repository that a
  step may use when the session lists it; the pipeline never needs one (decided 2026-12-06, D-026). Each
  skill's description names the requests it owns, so a request in plain words reaches it before a plugin's
  skill (decided 2026-12-07, D-043). Its `decisions` section names the decision log, its document and its
  command, which the `decision` skill runs (v0.3), and the guide's **Decisions** section says which steps of
  the skills are records. Its `runs` section (v0.4) names the run monitor's folder, the emit command the
  skills write their events with, the run context's command `ship-phase` starts, resumes and ends a run with,
  and the reconcile command it runs after each phase's release and at the end of the run (D-059). Its
  `ship_phase_steps` and `execute_issues` sections are the owner's trade of a run's time against its
  thoroughness (decided 2026-12-08, D-073): `ship_phase_steps` turns each step of a phase that can be left out
  (the test plan, the test audit, each plugin's check, which runs in every phase when it is on (D-077), the
  phase's review, the version's review, every gate before the release) on or off, and lists the severities
  each review fixes and the tests each of its fixes runs; `execute_issues` sets the forks, the attempts an
  issue gets, the tests a fork runs and when the gates run on the merged result. A check that is off is a
  `step.skipped` of the run, and the run monitor counts no time for it. Its `ship_phase_presets` section names
  sets of these settings for one run, chosen with `ship-phase --preset <name>` (D-078): runs without the long
  reviews for some phases, then a run with every check, whose version's review covers the phases shipped
  without one. A plain `ship-phase` takes `ship_phase_default_preset`, which reviews only the phase it built,
  and the wrapper skills of `ship_phase_preset_commands`, `ship-phase-full-check` and `ship-phase-fastest`,
  run it with a preset of their own (D-082). Before each release `ship-phase` runs every gate, the whole test
  suite, on the commit to be released, when `ship_phase_steps.all_gates_before_release` is on (D-084). Pinned
  by `tests/contract/test_pipeline_config.py`, and the skills' events by `tests/contract/test_event_log.py`.

## Data and state files

- **Praxora's configuration:** `~/.praxora/config.toml`, written by the owner (`projects_dir`). Praxora
  reads it and never writes it.
- **Praxora's settings** (v0.5): `~/.praxora/settings.json`, the choices the owner makes in the page (the
  theme), written by Praxora.
- **In the project:** `.praxora/documents.yaml` (v0.14), written by the owner and only read by Praxora;
  `.praxora/decisions.jsonl` and the generated `specification/DECISIONS.md` (v0.3), written through
  `tracking/decisions/` only: by the `decision` skill and, from v0.15, by Praxora.
- **Agent sessions:** kept by Claude Code itself. Praxora lists them through the SDK's `list_sessions` and
  resumes them (v0.11); it never reads Claude Code's session files directly and keeps no copy.
- **Attachments** (v0.13): `~/.praxora/attachments/<id>/`, one folder per file the owner attaches, written
  by Praxora. They are kept, so that a resumed session still finds them; the owner removes them.
- **Praxora's own state:** the file index, the git snapshot and the baseline (§Change detection), the
  messages of the chat session (§Chat) and the terminals' scrollback (§Terminal) live in the server's
  memory only and end with it; so does the launch token. From v6.1 the token is also in
  `~/.praxora/<env>/token`, and the container's Claude and `gh` logins are in its home volume
  ([DEPLOYMENT.md](DEPLOYMENT.md)).
- **From v0.4:** `tracking/runs/<run-id>/events.jsonl` in this repository, one append-only file per run of the
  delivery pipeline, gitignored; from v1 in each project's runs folder. Praxora's server reads it from v0.17
  and never writes it.

## Configuration and secrets

- **The projects folder:** `projects_dir` in `~/.praxora/config.toml`, by default `~/praxora-projects`;
  the owner opens a project from it, one per window (§Components).
- **The launch token:** generated at each launch and held in memory. In v0 it is never written to disk; from
  v6.1 the server writes it to the environment's token file (mode 0600) for the application to read. It is
  never in a log, argv, an environment variable or a compose file, and it reaches the page in the URL fragment
  (§Contracts), never in a query string.
- **Git credentials for a clone:** the owner's own git configuration (SSH keys or a credential helper);
  from v6.1 the box user's git credentials, mounted read-only into the container. Praxora stores none.
- **Claude credentials: the owner's Claude subscription, never an API key** (decided 2026-12-04, D-002). The
  session uses the machine's Claude Code login (a claude.ai account), or `CLAUDE_CODE_OAUTH_TOKEN` from
  `claude setup-token`; from v6.1 the login made once in the environment's container and kept in its
  home volume. Praxora never reads, stores or logs any of them. The guard against being billed to an
  API key has three layers, the first and the last as in matrix-agora:
  - the environment the SDK's CLI inherits is cleared of `ANTHROPIC_*` and `CLAUDE_CODE_USE_*`. The SDK
    gives the CLI Praxora's own environment with `ClaudeAgentOptions.env` over it, so `env` can only add or
    override: the server removes the variables from its own process before it makes each client (v0.6),
    and Praxora itself never reads them;
  - a settings file the CLI loads may set the same variables in its `env`, which the CLI applies itself
    after the server cleared its own, or an `apiKeyHelper`. So before each turn the server reads the
    settings files of the loaded sources (the project's `.claude/settings.json` and, from v0.7,
    `.claude/settings.local.json`, and the owner's in `CLAUDE_CONFIG_DIR`, else `~/.claude/settings.json`)
    and refuses the prompt with `not_subscription`
    before any CLI starts while one of them sets an `apiKeyHelper` or one of those variables, or is there,
    not empty and not a JSON object the server can read (the check fails closed, since the CLI's parser may
    still apply such a file). The message names the file and the keys, never a value; once the file no
    longer sets them, the next prompt runs (v0.6, code review #2);
  - the session stops with an error unless the CLI's `system/init` reports `apiKeySource == "none"`. This
    also catches an `apiKeyHelper` in the project's or the user's settings, which Praxora loads. The CLI
    sends `system/init` at the start of each turn, so the first prompt has reached it when the check runs:
    the server reads each `system/init` before it forwards any text of its turn, stops a turn whose source
    is not `none` (interrupt, then disconnect) and refuses every later prompt with `not_subscription`. The
    first `system/init` of a connected client must come within a wait (30 s), or the turn ends with
    `sdk_failed`.
- **The subscription and other users.** The Agent SDK documentation
  ([overview](https://code.claude.com/docs/en/agent-sdk/overview.md),
  [quickstart](https://code.claude.com/docs/en/agent-sdk/quickstart.md)): "Unless previously approved,
  Anthropic does not allow third party developers to offer claude.ai login or rate limits for their
  products, including agents built on the Claude Agent SDK." v0 offers no login to anyone: it is the
  owner's own tool on the owner's machine. Before Praxora serves other users (v6), this needs Anthropic's
  approval or API keys (VISION.md §Open questions).
- **Per-project configuration:** `.praxora/` in the project (from v0.14); the pipeline's configuration
  `.claude/pipeline/config.yaml` and its guide (from v0.2; the plugin's from v1).

## Security and access

| Threat | Protection |
|---|---|
| Another machine calls the server | It binds to `127.0.0.1` only; from v6.1 its container is published on the box's `127.0.0.1` only, and the Mac reaches it through an SSH tunnel |
| The container (v6.1) reaches beyond what it needs | It runs as the owner's user, sees only its mounts, and has no Docker socket; the image holds no secret ([DEPLOYMENT.md](DEPLOYMENT.md) §Security) |
| Another local process, or a web page in a browser, calls the server | The launch token on every `/api/*` route and every socket; it reaches the page in the URL fragment, which no request carries |
| A path parameter escapes the project | Every path is resolved against the project root and rejected if it leaves it |
| A clone URL or a project name injects a git option or escapes the projects folder | Only a GitHub URL is accepted, and it is passed to git after `--`; a clone runs in a hidden folder of the projects folder and takes its new direct subfolder only when it has succeeded; a project name is a direct subfolder name |
| A route writes a file or changes git state it should not | The access table ([ACCESS.md](ACCESS.md), loaded from `app/server/access.toml`): the server refuses a write the table does not list, and a test checks every route against a temporary repository. Git changes to a project happen only through the chat or the terminal |
| The agent edits or runs something unapproved | The SDK's tool-approval callback with the VS Code extension's permission model: Allow, Allow with a rule the SDK suggests, or Deny, with the diff shown for Edit and Write. Bypass permissions is the owner's confirmed choice, and the page shows it while it is on |
| The session is silently billed to an API key | `ANTHROPIC_*` and `CLAUDE_CODE_USE_*` cleared from the CLI's environment; a prompt refused while a loaded settings file sets them or an `apiKeyHelper`; the session stops unless `system/init` reports `apiKeySource == "none"` |
| A project written by someone else runs its hooks, MCP servers or `env` at the first prompt | The trust step (§Chat): a project's own settings load only once the owner trusts them, after the Chat panel names what they hold |
| Agent replies, files or diffs inject script into the page | They are rendered as text, highlighted code or Markdown without raw HTML |
| The terminals | Real shells with the user's rights, reached only over the token-guarded socket, with no SSH. From v6.1 they run in the environment's container on the Linux box, and other users get a container each |
| Tests spend money | No test calls a paid API; the chat runs against a fake SDK client |

The prototype has no authentication beyond the launch token, no user accounts and no remote server. Those
arrive with v6.

**The `Host` and `Origin` check** (v0.5; decided 2026-12-07, D-049). Besides the launch token, the server
refuses a request to `/api/*` or a socket whose `Host` header is not its own address, or whose `Origin`
header, when the browser sends one, is not its own page: against DNS rebinding and cross-site requests, so
that a leaked token alone does not let a page of another site in. Pinned by a contract test; from v6.1 the
allowed names come from the environment's configuration.

## Repository layout

```text
praxora/
  CLAUDE.md                 # instructions for Claude Code
  LICENSE
  README.md
  VERSION                   # the current version, written by /release-version
  RELEASE.txt               # the release notes, newest first, written by /release-version
  pyproject.toml            # v0.2: uv, dev ruff and pytest; v0.4: fastapi, uvicorn; v0.5: pywebview,
                            # the praxora command; v0.6: claude-agent-sdk
  specification/
    VISION.md               # why and for whom, principles, non-goals, glossary
    ARCHITECTURE.md         # this file: components, mechanisms, contracts
    ROADMAP.md              # versions and phases with Goal/Tasks/DoD/Tests
    ACCESS.md               # the access table: what each route may write, which git operations it may run
    CONTRACTS.md            # the data contracts: every route's shapes, every socket message, the file formats
    DEPLOYMENT.md           # Stable and Dev on the Mac (v0); the Linux box, the containers, the apps (v6.1)
    UX.md                   # the client's functionality: screens, actions, states
    design/                 # v0.1: the brief for Claude Design, the approved handoff, adoption notes
    TESTING.md              # v0.2: the testing strategy and the per-phase testing document format
    DECISIONS.md            # v0.3: every decision, generated from .praxora/decisions.jsonl
    history/                # the original Full and Prototype specifications (+ Ukrainian copies), frozen
    implementation/         # per phase: issues, reports, testing documents (by the skills); bug logs (v0.7)
  app/
    main.py                 # v0.5: bind port 0, start the server, open the window, stop with it
    server/
      app.py                # v0.5: create_app: the routes, the page with its CSP, the error body, the table check
      errors.py             # v0.5: the error body and its codes
      auth.py               # v0.5: the launch token, the Host and Origin check
      access.py             # v0.5: the access table's loader, its start check and its one write function
      access.toml           # v0.5: the access table the server enforces (= ACCESS.md)
      settings.py           # v0.5: GET and PUT /api/settings over ~/.praxora/settings.json
      config.py             # v0.5: ~/.praxora/config.toml
      projects.py           # v0.5: the projects folder, the clone, the open project
      chat.py               # v0.6: the Agent SDK session and the chat socket
      files.py              # v0.8: tree and file content
      events.py             # v0.8: the file index, the git snapshot, the events socket
      git.py                # v0.9: log, commit, status
      term.py               # v0.10: the terminals, one PTY each
      documents.py          # v0.14
      decisions.py          # v0.15: the decision routes and tools, over tracking/decisions/
      roadmap.py            # v0.16
      runs.py               # v0.17: the open project's runs, read with the tracker's reducer
      pipeline.py           # v0.13: the pipeline's status, plan and install; v0.18: its routes
    web/
      index.html  app.js  style.css  tokens.css   # v0.1: static, from the design handoff; v0.5: served
      panels/               # v0.1: one script and one stylesheet per screen
      vendor/               # v0.1: fonts, Phosphor icons, Nocturne; later xterm.js, highlight.js, markdown-it, diff2html
  tracking/                 # v0.3: the decision log; v0.4: the run monitor (from agent-arena-sandbox's codegen/)
    tracker/                # the event schema, emit, redaction, the reducer, reconcile (standard library only)
    hooks/                  # the PostToolUse(Failure) and SessionEnd hooks (standard library only)
    decisions/              # v0.3: the decision log, DECISIONS.md and the command (standard library only)
    dashboard/              # FastAPI on 127.0.0.1:8420 and a page without a build step; start.sh and stop.sh
    runs/                   # one folder per run with its events.jsonl (gitignored)
  tests/
  docs/                     # advice for the owner, outside the specification
  .praxora/decisions.jsonl  # v0.3: the decision log, one line per change of a decision
  .claude/settings.json     # the project's plugins and hooks; v0.4: the run monitor's hooks
  .claude/hooks/            # project_hooks.py: protect (kept paths refused before an edit), lint (ruff after one)
  .claude/skills/           # the delivery skills (CLAUDE.md §Delivery workflow)
  .claude/pipeline/         # v0.2: config.yaml, the project's values for the skills; guide.md, its rules
```

## Testing and CI

Automated gates need no network and no paid API: the chat runs against a fake SDK client, and the file and
git services run against a temporary git repository.

| Gate | Command | When |
|---|---|---|
| Lint | `uv run ruff check .` | any Python change |
| Tests | `uv run pytest` (single test: `uv run pytest tests/test_x.py::test_name`) | any Python change |

The gates run from v0.2 on; `uv run pytest` includes the page tests. The full strategy (the test layers,
the fakes, the fixtures, the owner's trial, the per-phase testing document and the testing skills) is
[TESTING.md](TESTING.md); this section is its summary.

- **Unit tests** cover the pure logic: path resolution, the project list and the clone URL check, ignore
  rules, the git output parsers, the change set between two index and git snapshots, the chat message mapping,
  the fuzzy file search, the documents grouping, the decision records, the roadmap parser, the run list and
  run state. A state built from a log or a stream (the decision log, the run state, the chat's replay) is
  built twice from the same input and must come out the same.
- **Contract tests** pin the seams in §Contracts; a contract change updates the test in the same commit. From
  v0.2 they pin the pipeline configuration; from v0.6 the fake SDK client against the real one.
- **Integration tests** run the server against a temporary git repository and a temporary projects folder,
  with the Agent SDK replaced by a fake client and GitHub by a local repository; git and the file system are
  real.
- **Page tests** run the page in the installed Chrome with Playwright, inside `uv run pytest`: every screen
  and state renders without an error, a click does what UX.md says, every control is reachable with the
  keyboard and named (from v0.5), and the page never renders data as HTML or loads anything remote; each panel renders a set of hostile strings written to break that rule. The look
  against the design handoff is the owner's check.
- **The fake SDK client** is built from the SDK's own classes and pinned to its signatures; its scripts are
  data files, including a script per failure the chat must survive and scripts recorded from real sessions
  (TESTING.md §What is faked).
- **No flaky and no timed tests:** a test that fails without a code change is fixed or removed; tests check
  behaviour at a size, never speed.
- **Parallel worktrees:** tests use temporary folders and port 0 only, and an autouse fixture points `HOME` at
  a temporary folder, so suites in several worktrees run at once.
- **CI:** none in the prototype; the gates run locally.
- **Manual (owner) checks** are the DoD items that need the running application, a real Claude session or
  Stoa. The owner performs or confirms them.
- **Development on Stoa.** Stoa is the only test project: it is in the projects folder from v0.2, when
  `owner-trial` is built, and the application opens it from v0.5. It starts with a specification written for
  this process: mission, architecture and a roadmap with phases in the Lumi format. Until the application can
  do real work (v0.7), development happens in VS Code and there is no Stable. From then on **Stable** (the
  last tagged release) is the daily tool and real work on Stoa happens on its main branch only with it; from
  v0.5 on the owner tries **Dev** with a project of their choice open in it, and a build that behaves well in
  the trial is tagged and becomes Stable.
- **The two copies, Stable and Dev** (decided 2026-12-04, D-007). Stable is installed with
  `uv tool install git+ssh://git@github.com/ichMaster/praxora@vA.B.C` and runs as `praxora`; moving it to
  a new tag is the same command with `--force`. Dev runs from this repository with `uv run praxora`. Both
  read the same `~/.praxora/config.toml`, so both list the same projects.
  From v6.1 each becomes a Docker container on the Linux box with an application on the Mac
  ([DEPLOYMENT.md](DEPLOYMENT.md)); a Docker build needs the network, so it is never an acceptance gate.
- **Bug log** (from v0.7, decided 2026-12-06, D-025). A failure found in daily use of a release is a bug in
  `specification/implementation/vA.B-bugs.md`, the file of the release in use (`vA.B.0` and its patches).
  - **A bug** is a `### BUG-### — {title}` block: when and where it was found; what was expected; what
    happened; the steps that reproduce it; the cause, once known; the fix, with its commit and the regression
    test that follows the steps; the release or the phase that fixes it; and its status, `open`, `fixed` or
    `won't fix` (an owner's decision, with its record's id).
  - **Ids** `BUG-###` are numbered across the project and never reused. A table at the top of each file lists
    its bugs: id, title, found, status, fixed in.
  - **Where it goes.** `generate-issues` makes each open bug an issue of the phase it generates, unless the
    owner carried it to a named phase, and writes the issue's id into the bug. `release-version` lists the
    bugs a release fixes in its notes and marks them `fixed` in that release.
  - **Failures of the pipeline.** A `/ship-phase` run that stops or does damage because of a skill, the guide
    or the configuration is a bug too, in the bug log of the latest release, found `in the pipeline`. Its fix
    is the change to the skill, the guide or the configuration, with a test where one can pin it (the pipeline
    configuration's contract test); its block says what the run did, from the run's event log from v0.4.
  - **Failures inside a run** that the phase's own code caused are not bugs: a failed fork, a red gate after a
    merge or a failed owner check is a failure record with the same fields (expected, actual, steps, cause, fix, the test that covers it), in
    the phase's execution report or in the Owner trial section of its testing document (decided 2026-12-07, D-046).
- **Gaps.** A function the owner misses in daily use is not a bug: it is an open record in the decision log
  (§Decisions), whether to add it and in which phase. A gap decided in is written into that phase's Tasks in
  the roadmap in the same change.
