# Praxora — brief for Claude Design

This brief asks for the mocks of Praxora's v0 page: every screen, with its states. It is written from
[UX.md](../UX.md), which describes what each screen does; this brief adds what the design needs to know.
The handoff that comes back is the source of truth for the page's look ([README.md](README.md), written
when it is adopted).

## What Praxora is

Praxora is a desktop application for one developer, the owner, working on one software project with the
Claude Code agent. In one window it holds a chat with the agent, the project's files, its commits, its
terminals, its specification documents, a decision tracker, a roadmap tracker and a view of the delivery
pipeline's runs. It replaces VS Code with the Claude Code extension for daily work, except for editing code
by hand, which still happens in VS Code.

- **One window, one project.** The window opens on a list of projects; after one is opened, the window
  belongs to it until it is closed. Another project is another window.
- **Used all day, next to VS Code and a terminal.** Dense, calm and readable for hours; text and code are
  the content; nothing decorative competes with them.
- **The page shows what the server sends.** It is one HTML page in a native macOS window (pywebview), and the
  same page opens in an ordinary browser.

## Frame and layout

- **Size:** design for a 1440×900 window and check that it holds at 1280×800.
- **Theme:** one theme, light or dark, as you propose. Name the colours as tokens (background, surface,
  border, text, muted text, accent, success, warning, danger, diff added, diff removed) so that a second
  theme can be added later.
- **Type:** one interface typeface and one monospace typeface for code, diffs, terminals, paths and
  hashes.
- **The header**, always visible in the project window: the project's name and current branch (or the
  commit when HEAD is detached); the permission mode, marked strongly when it is **Bypass permissions**; the
  **update notice** when there is one; the connection state when the server cannot be reached.
- **The panels**, one shown at a time: **Chat, Files, Commits, Terminal, Documents, Decisions, Roadmap,
  Run.** Switching panels keeps what each one shows. The navigation must leave room for about four more
  panels that later versions add (Spec, Validation, Deploy, and a project switcher), so plan for twelve
  entries.
- **The window menu** is the native macOS menu bar, not part of the page: its **Copy browser link** item
  needs no mock.

## Screens and what the owner does on them

Each item names the use case in UX.md that describes it in full.

### Projects (UC-01, UC-02)

- The list of git repositories in the projects folder, each with its name and current branch; **Open** on
  each.
- **Add from GitHub:** a field for a repository URL and **Clone**; while git clones, the screen shows it and
  Clone is unavailable; errors appear next to the field, which keeps the URL (not a GitHub URL, the folder
  exists, git's own message).
- Empty: the folder holds no repository (names the folder, offers Add from GitHub); the folder does not
  exist.

### Chat (UC-03 … UC-11)

- **The conversation:** the owner's messages and the agent's replies, rendered as Markdown with highlighted
  code blocks, appearing as they are generated. A multi-line prompt box; a message starting with `/` runs a
  command. While a turn runs, the prompt box is unavailable and **Stop** is shown.
- **Tool cards:** each tool call is a card with the tool's name and a short form of its input; when it
  finishes it holds its result, collapsed, which the owner opens. Edit and Write cards show the change as a
  diff. An **Agent** card holds a subagent's own cards, nested, in order; several Agent cards may run at
  once.
- **The permission prompt**, under the waiting call's card (inside its Agent card for a subagent): the tool,
  its input or diff, and the choices **Allow**; **Allow with a rule**, one button per offered rule, each
  naming the rule and where it is kept (this session, or this project in `.claude/settings.local.json`);
  **Deny**, with an optional note. After the answer, the prompt closes and the answer stays on the card.
  Several prompts may wait at once.
- **The permission mode selector:** Default, Accept edits, Plan, Bypass permissions; Bypass asks for
  confirmation first, and the header then shows it on every panel.
- **A stopped turn** (marked as stopped; a running call shows as interrupted), **an error** from the SDK,
  and **the refusal** when the session would be billed to an API key instead of the subscription.
- **The session list:** the project's sessions with date and summary, the current one marked; **Resume**
  and **New**; unavailable while a turn runs.
- **The `@` list:** typing `@` in the prompt box opens a list of matching files, best match first.
- **The turn's todo list** (pending, in progress, completed) while it runs, and its **token usage** when it
  ends. Second priority: keep them small.
- **Links out of the chat:** a file path in a reply is a link that opens the file in Files; a card that
  wrote a Markdown document has **Open** (UC-22); **Record decision** on a chat message, and a line in the
  chat when a turn waits for a decision, linking to it (UC-23, UC-24).
- **After a reload or a dropped connection** (UC-04): the conversation is shown again in full, a running
  reply goes on appearing, and waiting prompts are shown again.

### Files (UC-12 … UC-14)

- A tree of the project, folders opening one at a time; a file opens read-only with syntax highlighting
  and line numbers; **Open in VS Code** for the open file.
- A Markdown file opens rendered (headings, tables, code blocks), with a toggle to its source.
- A binary or too-large file shows its name, size and Open in VS Code; a deleted file says it no longer
  exists.

### The update notice (UC-15)

- In the header, on every panel, when the project changed. Opened, it lists the files added, modified or
  deleted, each marked **the agent's** or **made outside Praxora**, the open file first; and the git
  changes (branch switched, new commits, tags, uncommitted changes, ahead/behind). **Update** applies it;
  until then every view keeps what it shows.
- This is the main rule of the page: nothing changes under the owner's eyes. The notice must be visible
  without being alarming.

### Commits (UC-16, UC-17)

- The history, newest first: hash, date, author, subject, tags and branch; more loads on scroll.
- A chosen commit: its changed files and a unified diff for each.
- **Working tree:** the uncommitted changes as a diff, file by file, new files included.
- Empty: no commit yet. No git buttons anywhere: commits are made through the chat or a terminal.

### Terminal (UC-18, UC-19)

- A terminal showing a shell in the project folder, with colours; several terminals, switched by tabs or a
  list; **New terminal**; closing one; a shell that has exited says so.

### Documents (UC-20 … UC-22)

- Groups: Specification, Issues, Execution reports, Reviews, Release notes, Project guides. A group lists
  its documents; a document opens rendered. **Search** by title and **Recent**.
- **By roadmap phase:** a phase's issues file, execution report and review side by side; one not written
  yet is shown as such.

### Decisions (UC-23 … UC-25)

- **The open queue:** questions the agent asked, each with its options, chosen in one click, with an
  optional rationale. It updates live.
- **The record form:** question, options, chosen option, rationale, links; a required field left empty is
  named.
- **The history:** decided and superseded decisions, filtered by document and status; each shows its
  question, options, chosen option, who decided (owner or agent), the rationale and its links.

### Roadmap (UC-26, UC-27)

- Each version, then each phase, with its status (Completed, In progress, Planned) and its Status line from
  the roadmap; whether its issues file, execution report, review and release tag exist, each a link; its
  number of issues; the totals (phases released out of the total).
- A phase whose Status line disagrees with its artifacts is marked.

### Run (UC-28, UC-29)

- The project's runs of the delivery pipeline, newest first, the active one marked. It updates live.
- **The run header:** what runs now, as a path (`v0.7 › execute-issues › wave 2 › PRAX-012`), and the ETA as
  a range.
- **The KPI row:** phases and issues done out of planned, issues sent back, test counts.
- **The run tree:** version → phase → step → wave → issue, each with its status and time; an issue shows
  its fork and attempts. Statuses: planned, running, held (waits for the owner, with the reason), done,
  sent back (with the reason and attempt), failed (with the reason).
- Empty: no runs folder (names `tracking/runs/`); a note when malformed log lines were set aside.

## States every screen has

Show each screen in these states where they apply (UX.md §States every screen has):

- **Loading** while the server prepares the data.
- **Empty:** says what is missing and the action that fills it, where there is one.
- **Error:** the server's reason in plain words; the rest of the window keeps working.
- **Connection lost:** the page says it is reconnecting and keeps showing the last state.
- **Server gone:** in a browser, after the window was closed, the page says Praxora is no longer running.

## Constraints

- **The page is built by hand from the handoff:** one static page in plain HTML, CSS and JavaScript, with
  no framework, no build step and no CDN. Prefer what plain CSS does well; avoid effects that need a
  library.
- **Libraries the page will use**, so design their areas to match them: xterm.js (terminals), highlight.js
  (code), markdown-it (Markdown), diff2html (diffs, unified).
- **Content is text.** Agent replies, files and diffs are shown as text, highlighted code or rendered
  Markdown, never as embedded HTML.
- **Not in the page:** a code editor, any git action button (commit, checkout, reset, push, tag), a
  settings screen, a search across the project, more than one chat.

## Sample data

Use realistic content so the mocks read like the real thing: a project named `stoa` on branch `main`, a
trial branch such as `trial/v0.7`, issue ids `PRAX-010` … `PRAX-014`, a roadmap with versions v0–v7 and
phases such as `v0.7 — Files`, paths such as `app/server/chat.py` and `specification/ROADMAP.md`, a Bash
call `uv run pytest`, and an Edit call with a short diff.

## What to bring back

- The mocks of every screen above, in each of its states.
- The design tokens: colours, type (families, sizes, weights, line heights), spacing, radii, borders.
- The exported prototype (HTML and CSS) if there is one, and an image of each screen and state.
