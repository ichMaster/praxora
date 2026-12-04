# Praxora — Prototype Specification

2026-12-04 · Vitalii Bondarenko

## Goal and success criterion

The prototype is a desktop application for daily work on one project. Its first phase replaces VS Code and the Claude Code extension; three further phases add document access, a simplified decision tracker and a roadmap execution tracker. It contains no pipeline automation, event log or agent farm.

**Success criterion of phase 1:** the owner works in it for a full week and opens VS Code only to edit code by hand.

## Scope

Phase 1 delivers four panels in one window, for one project chosen at start. Phases 2 to 4 add three more: Documents, Decisions and Roadmap.

| Panel | What it does |
| --- | --- |
| Chat | A Claude Code session in the format of the VS Code extension: streamed replies, tool cards, permission prompts with diff, `@` file mentions, session list, stop button |
| Files | Project tree, read-only code viewer with syntax highlighting, rendered Markdown |
| Commits | Commit history, the files and diff of each commit, the uncommitted changes |
| Terminal | A real shell in the project folder |

## Architecture

A local server does all the work; the pywebview window only shows its page.

```text
 pywebview window
    |
    |-- one web page, no build step
    |
    |  HTTP /api/*      WebSocket /ws/chat      WebSocket /ws/term
    v
 Local server  (FastAPI on 127.0.0.1, random port)
    |-- chat      --> Claude Agent SDK (Python) --> Claude Code session in the project folder
    |-- files     --> filesystem, read-only
    |-- git       --> git CLI: log, show, diff, status
    |-- terminal  --> PTY
```

- **The window holds no logic.** The same page must open in an ordinary browser; this is the path to the server version.
- **The server binds to localhost only.** A token generated at each launch guards the API and both sockets.
- **One process.** `main.py` starts the server on a free port, then opens the window on it; closing the window stops the server, the agent session and the terminal.

## Chat

The chat reproduces the Claude Code extension for VS Code, driven by the Claude Agent SDK.

- **Streaming.** Partial messages are enabled, so text appears as it is generated.
- **Tool cards.** Each tool call is a card: tool name, a short form of its input, a collapsible result.
- **Permission prompt.** The SDK's tool-approval callback pauses the turn and the page shows Allow, Allow for this session and Deny. Edit and Write show the diff before approval.
- **Permission mode.** A selector for default, accept edits and plan.
- **File mentions.** Typing `@` opens a fuzzy search over the project tree.
- **Sessions.** A list of the project's sessions with resume and new; the session id comes from the first system message.
- **Stop.** A button interrupts the running turn.
- **Project settings.** The session loads the project and user setting sources, so skills, `CLAUDE.md`, hooks and slash commands work as in VS Code. Without that option the SDK loads none of them.
- **Second priority.** The todo list of the turn and its token usage.

## Files

The Files panel is for reading what the agent wrote, not for editing it.

- **Tree.** Loaded one folder at a time; ignored files are hidden by the project's `.gitignore`.
- **Code viewer.** Read-only, with syntax highlighting and line numbers.
- **Markdown.** Rendered with tables and code blocks; a toggle shows the source. A relative link to another Markdown file opens inside the application.
- **Refresh.** An open file reloads when it changes on disk, so an agent's edit is visible at once.
- **Open in VS Code.** A button on every file, for the rare manual edit.

## Commits

The Commits panel shows history and diffs, and performs no git writes.

- **History.** Hash, date, author, subject, tags and branch for each commit, loaded in pages.
- **Commit view.** The list of changed files and a unified diff per file.
- **Working tree.** The uncommitted changes as a diff, to see what the agent has done since the last commit.
- **Read-only.** No commit, checkout, reset or push from the interface; those go through the chat or the terminal.

## Terminal

The Terminal panel is a real shell, not a command box.

- **Implementation.** xterm.js on the page, a pseudo-terminal on the server, one WebSocket between them.
- **Start.** The user's login shell, opened in the project root.
- **Behaviour.** Colours, resize, interactive programs. The shell keeps running when another panel is shown.
- **Limits.** One terminal in the prototype; it is killed when the window closes.

## Server API

Seven HTTP endpoints and two WebSockets cover phase 1; each later phase adds its own endpoints.

| Endpoint | Purpose |
| --- | --- |
| `GET /api/project` | Project name, root path, current branch |
| `GET /api/tree?path=` | One folder of the tree |
| `GET /api/file?path=` | File content and type |
| `GET /api/git/log?skip=&limit=` | A page of commit history |
| `GET /api/git/commit/{sha}` | Changed files and diff of one commit |
| `GET /api/git/status` | Uncommitted changes as a diff |
| `GET /api/sessions` | The project's chat sessions |
| `WS /ws/chat` | The chat session |
| `WS /ws/term` | Terminal input and output |

Messages on the chat socket:

| Direction | Types |
| --- | --- |
| Client to server | `prompt`, `permission_response`, `interrupt`, `set_mode`, `resume` |
| Server to client | `text_delta`, `tool_use`, `tool_result`, `permission_request`, `turn_end`, `error` |

Every path parameter is resolved against the project root and rejected if it leaves it.

## Stack and repository layout

Python on the server and a page without a build step, the same shape as the agent-arena-sandbox dashboard.

| Layer | Choice |
| --- | --- |
| Server | Python 3.11+, FastAPI, uvicorn |
| Agent engine | `claude-agent-sdk` (Python) |
| Window | pywebview |
| Page | Plain JavaScript, no framework and no bundler |
| Page libraries | xterm.js, highlight.js, markdown-it, diff2html, vendored into the repository |
| Checks | `ruff`, `pytest` |

```text
app/
  main.py            start the server, open the window
  server/
    chat.py          Agent SDK session and the chat socket
    files.py         tree and file content
    git.py           log, commit, status
    term.py          PTY and the terminal socket
    auth.py          launch token
  web/
    index.html  app.js  style.css
    vendor/
tests/
specification/
pyproject.toml  README.md  CLAUDE.md
```

Tests run the file and git services against a temporary repository and the chat against a fake SDK client. No test calls a paid API.

## Implementation phases

Four phases, each ending with something the owner uses daily. Phase 1 replaces VS Code; phases 2 to 4 add the first Praxora features in simplified form. Each of them adds one server module (`documents.py`, `decisions.py`, `roadmap.py`) and one panel.

| Phase | Name | Delivers | Done when |
| --- | --- | --- | --- |
| 1 | Replace VS Code | Chat, Files, Commits, Terminal | The owner works a week without VS Code, except for manual code edits |
| 2 | Documents | Direct access to the project's documents and pipeline artifacts | Any spec document or report opens in two clicks |
| 3 | Decision tracker, simplified | A list of decisions with an open queue | Every question an agent asked during a week is in the list with its answer |
| 4 | Execution tracker | Roadmap execution: versions, phases, status, artifacts | The panel matches the roadmap and the release tags with no manual input |

### Phase 1: replace VS Code

Eight steps, the riskiest part first. Each step ends with something usable.

1. **Skeleton.** Server, window, token, an empty page with four tabs. Proves the shell starts and stops cleanly.
2. **Chat, text only.** A prompt goes in and a streamed reply comes out. Proves the SDK integration.
3. **Chat, tools and permissions.** Tool cards, the permission prompt, the diff for edits. Proves the agent can do real work from the application.
4. **Files.** Tree, code viewer, Markdown render, refresh on change.
5. **Commits.** History, commit diff, working tree.
6. **Terminal.**
7. **Chat, comfort.** Sessions and resume, stop, `@` mentions, permission modes.
8. **A week of own use.** The gaps found are fixed before phase 2 starts.

### Phase 2: documents

The Documents panel opens the documents the pipeline reads and writes in one click, without browsing the tree.

- **Groups.** Specification (mission, architecture, roadmap, features), Issues, Execution reports, Reviews, Release notes, Project guides (`README.md`, `CLAUDE.md`, `docs/`).
- **By roadmap phase.** For one phase, its issues file, execution report and review are listed side by side.
- **Configuration.** `.praxora/documents.yaml` maps each group to path patterns. The defaults follow the Lumi layout: `specification/` and `specification/roadmap/implementation/`.
- **From the chat.** A tool card that wrote or edited a Markdown document has an Open button, and file paths in the agent's replies are links.
- **Finding.** A recent list and a search by title.
- **Endpoint.** `GET /api/documents`.

### Phase 3: decision tracker, simplified

Decisions are kept in one append-only file and shown as an open queue and a history. There is no event log yet.

- **Record.** Id, date, question, options, chosen option, decided by, rationale, links to a document or an issue, status (open, decided, superseded).
- **Storage.** `.praxora/decisions.jsonl` in the project. `specification/DECISIONS.md` is generated from it.
- **From the agent.** The server gives the session two custom tools through the SDK: `request_decision` pauses for the owner's answer, and `record_decision` logs a decision the agent made itself.
- **From the owner.** A Record decision button on any chat message, and a form in the panel.
- **Panel.** The open queue on top with answer buttons; below it the history, filtered by document and status.
- **Endpoints.** `GET /api/decisions`, `POST /api/decisions`, `POST /api/decisions/{id}/answer`.
- **Not yet.** Decisions derived automatically from permissions, approvals or reviews.

### Phase 4: execution tracker

The tracker shows how far the roadmap is executed, derived from files and git only.

- **Sources.** The headings and Status lines of `specification/ROADMAP.md`, the implementation folder, the release tags.
- **Tree.** Version, then phase, each with a status: Planned, In progress or Closed.
- **Artifacts per phase.** Whether the issues file, the execution report, the review and the release tag exist; each one links to the Documents panel or to the commit.
- **Counts.** Issues per phase from the summary table of its issues file, and phases released out of the total.
- **Behaviour.** Read-only; it refreshes when a file changes or a tag appears.
- **Endpoint.** `GET /api/roadmap`.
- **Not yet.** Live progress by step and issue during a run; that needs the event log.

## Development and testing on Stoa

The prototype is developed and tested on one real project, Stoa, from the first day the application can run a chat.

- **One subject.** Stoa is the only test project. It starts with a specification written for this process: mission, architecture and a roadmap with phases in the Lumi format.
- **Two copies of Praxora.** The stable copy is the last tagged release and is the daily tool. The dev copy is the working tree where the next version is built. Until the application can do real work (phase 1, step 3), development happens in VS Code and there is no second copy.
- **Stoa main.** Real work on Stoa happens on its main branch, and only with the stable copy.
- **Trial branch.** A dev version is tried on a temporary Stoa branch in a separate worktree. The branch is deleted after the trial and is not merged. The owner may merge one as an ordinary feature branch after reading its diff; that is decided case by case.
- **Promotion.** A dev version that behaves well on the trial branch is tagged and becomes the stable copy.
- **Friction log.** Every return to VS Code and every manual workaround is written down in one line with its reason, in `docs/FRICTION.md` of the Praxora repository. These lines become the issues of the next phase.
- **Separate repositories.** Praxora imports nothing from Stoa, and Stoa nothing from Praxora.

A prototype phase is accepted when Stoa has been taken through it:

| Phase | Accepted on Stoa when |
| --- | --- |
| 1 | One roadmap phase of Stoa is shipped entirely from the application |
| 2 | Every document of that Stoa phase opens from the Documents panel |
| 3 | All decisions of the next Stoa phase are in the tracker |
| 4 | The tracker shows Stoa's roadmap with statuses that match its release tags |

## Out of scope for the prototype

- Editing code in the application.
- The event log and hooks, live run progress, the validation tracker.
- Decisions derived automatically from the pipeline.
- More than one project per window, and more than one terminal.
- A remote server, user accounts, any authentication beyond the launch token.
- The agent farm and worktrees.
- Git write operations from the interface.
- Search across the project, and a settings screen.

## Path to the full version

Nothing in the prototype is thrown away; each later version adds to the same server and the same page.

- **Tracking.** The event log, hooks and reducer from agent-arena-sandbox become server modules. The execution tracker then shows live steps and issues instead of files and tags.
- **Decisions.** The decisions file becomes `decision.*` events, and permission prompts, approvals and waivers feed the queue automatically.
- **Validation.** The acceptance criteria in the issues files gain statuses and evidence.
- **Server version.** The same server moves to a host, a browser replaces the pywebview window, and authentication and project isolation are added. The terminal then needs a container or strict access control.
- **Farm.** The session manager goes from one session to one per worktree.

The full design is in the Full Version Specification.
