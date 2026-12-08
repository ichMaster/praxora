# User experience — Praxora

What the client does, written as use cases: what the owner wants, what starts it, each step of what the
owner does and what the page shows, the variations and errors, and the result. This document describes
functionality only. How it looks (layout proportions, colours, type, icons) is the design's: the brief for
Claude Design is written from this document, and the approved handoff lives in [design/](design/) (v0.1).
How the server does it is in [ARCHITECTURE.md](ARCHITECTURE.md); the data each screen receives is in
[CONTRACTS.md](CONTRACTS.md). Each use case is marked with the phase that delivers it
([ROADMAP.md](ROADMAP.md)). A change to what the client does updates this document in the same commit.

## Rules the client keeps

- **It shows what the server sends.** The page keeps no state the server does not have, and it works the
  same in the Praxora window and in an ordinary browser.
- **Nothing changes under the owner's eyes.** After any change to the project, a view already shown keeps what
  it shows until the owner presses Update on the update notice (UC-15). The chat, the Decisions queue (v0.15),
  the Run panel (v0.17) and the runs of the Spec panel (v0.19) and the Pipeline panel (v1.1) follow a turn, a
  question and a run as they happen; they change nothing else on the screen.
- **Content is never raw HTML.** Agent replies, files and diffs are shown as text, highlighted code or
  rendered Markdown.
- **No editor and no git buttons.** A file opens in VS Code for a manual edit. Git changes are made
  through the chat or a terminal; no screen commits, checks out, resets or pushes.
- **One project and one chat per window** (v0). Another project is another launch of Praxora.

## Screens

- **Projects** (v0.5): the first screen of every window. The projects in the projects folder, Open, and
  Add from GitHub.
- **The window menu** (v0.5): **Copy browser link** puts the page's address, with its token, on the
  clipboard, so the same page opens in a browser.
- **The project window** (v0.5): after a project is opened, for the rest of the window's life.
  - **The header**, always visible: the project's name and current branch; the permission mode, marked
    clearly when it is Bypass permissions (v0.7); the update notice when there is one (v0.8); the
    connection state when the server cannot be reached; the theme button (v0.5, UC-35).
  - **The panels**, one in the main area at a time, and up to three more docked beside it, on the left, on
    the right and at the bottom (UC-34): Chat, Files, Commits and Terminal (v0.5, empty until their phases),
    Documents (v0.14), Decisions (v0.15), Roadmap (v0.16), Run (v0.17), Pipeline (v0.18), Spec (v0.19).
    Wherever a panel moves, it keeps what it shows: the conversation, the open file, the scroll position, the
    running shells.
- **Light and dark** (v0.5): the page follows the system's appearance until the owner picks Light or Dark
  with the theme button at the right of the header, on the project list and in the project window (UC-35).
- **Links between panels:** a file path in the chat opens the file in Files (v0.14); the Open button of a tool
  card that wrote a Markdown document opens it in Documents (v0.14); a question the agent asks opens in
  Decisions (v0.15); an artifact in the Roadmap opens in Documents or Commits (v0.16); an issue in the Run
  panel opens its commit in Commits, and a phase its issues file in Documents (v0.17); a step of a run in the
  Spec panel opens its commit in Commits, the run's design document in Documents, and the run its turn in
  Chat (v0.19).

## Use cases

| Area | Use cases |
|---|---|
| Projects | UC-01 Open a project · UC-02 Add a project from GitHub |
| Window | UC-34 Open a panel beside the main one · UC-35 Choose light or dark |
| Chat | UC-03 Ask the agent · UC-04 Come back to a running reply · UC-05 Follow the agent's work · UC-06 Answer a permission prompt · UC-07 Change the permission mode · UC-08 Stop a turn · UC-09 Resume a session or start a new one · UC-10 Point the agent at a file · UC-11 See the turn's plan and usage · UC-30 Choose the model and the effort · UC-31 See how full the context is · UC-32 Run a command from the list · UC-33 Attach a file or an image |
| Files | UC-12 Read a file · UC-13 Read a Markdown document · UC-14 Edit a file by hand |
| Changes | UC-15 See changes made in parallel and update the views |
| Commits | UC-16 Review the history and one commit · UC-17 See what changed since the last commit |
| Terminal | UC-18 Work in a terminal · UC-19 Run several terminals |
| Documents | UC-20 Open a spec document or report · UC-21 Review one phase's documents · UC-22 Open a document the agent wrote |
| Decisions | UC-23 Answer a question the agent asks · UC-24 Record a decision · UC-25 Find a past decision |
| Roadmap | UC-26 See how far the roadmap is · UC-27 Find a phase whose Status line is wrong |
| Run | UC-28 Watch a pipeline run · UC-29 Look back at a finished run |
| Pipeline | UC-36 Install or update the pipeline |
| Spec | UC-37 Design a phase, a feature or a question · UC-38 Write a specification from a concept · UC-39 Answer a decision table |

### Projects

#### UC-01 Open a project (v0.5)

**Starts when** the owner starts Praxora: `praxora` for Stable, `uv run praxora` for Dev
([DEPLOYMENT.md](DEPLOYMENT.md)).

1. The window opens on the Projects screen: every git repository in the projects folder, each with its
   name and current branch.
2. The owner chooses a project and presses **Open**.
3. The window becomes the project window for that project, with the Chat panel shown.

**Variations**
- The projects folder holds no repository: the screen names the folder and offers Add from GitHub
  (UC-02).
- The projects folder does not exist: the screen says so and names it; Add from GitHub creates it.
- The project was removed after the list was shown: Open shows the reason, and the list is shown again as
  it is now.
- The owner wants another project: there is no way back to the list in this window; another launch of
  Praxora opens another window.

**Result:** the window holds this project until it is closed.

#### UC-02 Add a project from GitHub (v0.5)

**Starts when** the owner presses **Add from GitHub** on the Projects screen.

1. The owner pastes a repository URL, HTTPS or SSH, and presses **Clone**.
2. The screen shows that git is cloning; Clone is unavailable until it ends.
3. The new project appears in the list, named after the repository, with its current branch.
4. The owner opens it (UC-01).

**Errors**, shown next to the field, which keeps the URL:
- the URL is not a GitHub URL;
- a folder with that name already exists in the projects folder;
- git failed, with git's message (no access to the repository, the repository does not exist, no
  network).

**Result:** one new folder in the projects folder; nothing else changes.

### Window

#### UC-34 Open a panel beside the main one (v0.5)

**Starts when** the owner right-clicks a panel in the rail, or drags its icon onto an edge of the window.

1. The menu offers **Open in the main area**, **Open on the left**, **Open on the right** and **Open at the
   bottom**; dragging shows the four places and marks the one under the pointer.
2. The panel opens there, under a header that moves it to another place or to the main area, or closes it.
   The main panel keeps working beside it.
3. The owner drags a dock's boundary to resize it (the sides from 260 to 720 px, the bottom from 140 to
   560 px).
4. A side dock, or a main area, narrower than 760 px shows the panel's compact layout; a bottom dock keeps
   its full layout, as the design handoff draws it under a compact main area (`10-docked-03`).

**Variations**
- The panel was in the main area: the main area shows the next panel that is not docked.
- The place is taken: the panel already there closes, and the new one takes its place.
- A link to a docked panel opens it where it is.

**Result:** the owner sees up to four panels at once, for example the chat beside the files. The
arrangement is the page's view state, like a scroll position.

#### UC-35 Choose light or dark (v0.5)

**Starts when** the owner clicks the theme button at the right of the header, on the project list or in the
project window.

1. The menu offers **System**, which follows the system's appearance, **Light** and **Dark**, and marks the
   current one.
2. The page switches at once. Under System it switches again whenever the system's appearance changes.

**Variations**
- The page opened in a browser with Copy browser link shows the same theme.

**Result:** the server keeps the choice in `~/.praxora/settings.json`; the next launch opens with it.

### Chat

#### UC-03 Ask the agent (v0.6)

**Starts when** the owner writes in the prompt box of the Chat panel.

1. The owner writes a message, on several lines if needed, and sends it. A message that starts with `/`
   runs a slash command or a skill of the project, as in the extension.
2. The message appears in the conversation. While the turn runs, a new message cannot be sent.
3. The reply appears as it is generated, rendered as Markdown with highlighted code.
4. When the turn ends, the prompt box is available again.

**Variations**
- The SDK fails: the conversation shows the error, and the turn ends.
- The session would be billed to an API key instead of the owner's Claude subscription: the session stops
  before the first reply, and the conversation says why.
- The project has its own settings the owner has not trusted yet (`.claude/`, `.mcp.json`): above the prompt
  box the panel says that the session runs with the owner's own settings only, and lists what the project's
  would add: its hooks with their commands, its MCP servers, its allow rules, its `env` keys, its plugins, the
  commands the CLI would run, its skills, agents and slash commands with what they grant, and its other
  files. The owner may still send messages. Trust this
  project loads them from the next message, and the notice goes; the answer is kept for the project. If the
  project's settings changed after the list was shown, nothing is trusted: the notice says so above the list as
  it is now, and the owner reads it again before Trust this project.

**Result:** the message and the reply are in the conversation, and the server keeps them.

#### UC-04 Come back to a running reply (v0.6)

**Starts when** the page reloads, or its connection drops, while a turn runs.

1. The page shows that the connection is lost and reconnects by itself.
2. The conversation is shown again in full, from the server.
3. The reply that was running goes on appearing from where it is now.

**Variations**
- Permission prompts were waiting: they are shown again, still waiting (UC-06).
- The window was closed: the session has ended, and there is nothing to come back to.

**Result:** nothing of the conversation is lost.

#### UC-05 Follow the agent's work (v0.7)

**Starts when** the agent calls a tool during a turn.

1. The call appears as a card: the tool's name and a short form of its input.
2. When the call finishes, the card holds its result, collapsed; the owner opens it to read it.
3. Edit and Write cards show the change as a diff.
4. When the agent starts a subagent through the Agent tool, the Agent card holds the subagent's own cards
   in the order they happen. Several subagents may run at once, each in its own Agent card.

**Result:** the owner sees every call the agent and its subagents made, and what each returned.

#### UC-06 Answer a permission prompt (v0.7)

The same choices as the Claude Code extension for VS Code.

**Starts when** the agent, or one of its subagents, wants to run a tool that no allow or deny rule covers,
and the permission mode is not Bypass permissions.

1. The call waits. The prompt appears under the call's card, inside the Agent card for a subagent.
2. The prompt shows the tool and its input; for Edit and Write, the diff of the change.
3. The owner chooses one:
   - **Allow**: this call only;
   - **Allow with a rule**: one button per rule offered for this call, each naming the rule and where it
     is kept, for this session or for this project. For Bash the rule is a command prefix such as
     `npm test`; for an edit, accepting edits for the rest of the session;
   - **Deny**, with an optional note that tells Claude what to do instead.
4. The prompt closes, and its answer stays on the card.
5. An allowed call runs, and its card shows the result. A denied call shows as denied, and the agent
   reads the note.

**Variations**
- A rule for this session: later calls the rule covers run without a prompt until the session ends.
- A rule for this project: it is also saved in the project's `.claude/settings.local.json`, which the card
  names. Git usually ignores that file, so it does not show in the update notice.
- Several prompts at once, from several subagents: each waits under its own card and is answered on its
  own, in any order.
- The page reloads while a prompt waits: the prompt is shown again; the call still waits.
- The turn is stopped (UC-08) or the window closes: a waiting call is denied.

**Result:** the call runs or not, exactly as the owner answered.

#### UC-07 Change the permission mode (v0.7)

**Starts when** the owner opens the permission mode selector.

1. The selector shows the four modes of the extension and the current one:
   - **Default**: prompts as the rules say (UC-06);
   - **Accept edits**: file edits run without a prompt; other tools prompt as in Default;
   - **Plan**: the agent plans and makes no edit;
   - **Bypass permissions**: every tool runs without a prompt.
2. The owner chooses a mode. It applies from the next tool call, the running turn included.
3. Bypass permissions asks for confirmation first. While it is on, the header shows it on every panel.

**Variations**
- The owner cancels the confirmation: the mode stays as it was.

**Result:** the mode holds for the window's session until the owner changes it.

#### UC-08 Stop a turn (v0.11)

**Starts when** a turn runs and the owner wants it to end.

1. The owner presses **Stop**.
2. The turn ends at once. The conversation marks it as stopped, and a call that was running shows as
   interrupted.
3. The prompt box is available again.

**Variations**
- A permission prompt was waiting: its call is denied, and the prompt closes.

**Result:** the agent does nothing more until the next message.

#### UC-09 Resume a session or start a new one (v0.11)

**Starts when** the owner opens the session list.

1. The list shows the project's sessions, each with the date and the summary the SDK gives, the current
   one marked.
2. **Resume** replaces the conversation with that session's history; the next message continues it.
3. **New** starts an empty conversation.

**Variations**
- A turn is running: switching is unavailable until the turn ends or the owner stops it (UC-08).

**Result:** one session is shown at a time, and the window's chat is that session.

#### UC-10 Point the agent at a file (v0.11)

**Starts when** the owner types `@` in the prompt box.

1. A list opens with the project's files that match what is typed after `@`, the best match first. Files
   that git ignores are not in it.
2. The owner chooses a file with the keyboard or the pointer.
3. The file's path, relative to the project root, takes the place of what was typed.

**Variations**
- The owner closes the list: the typed text stays as it is.

**Result:** the message names the file exactly.

#### UC-11 See the turn's plan and usage (v0.11, second priority)

1. While a turn runs, its todo list shows each item with its state (pending, in progress, completed) as
   the agent updates it.
2. When the turn ends, its token usage is shown.

**Result:** the owner sees what the agent plans and what the turn used. Usage is shown, never capped.

#### UC-30 Choose the model and the effort (v0.12)

**Starts when** the owner opens the model selector or the effort selector in the prompt box.

1. The model selector lists the models the session can use, the current one marked. The effort selector
   lists Low, Medium, High, Extra high and Max, and the CLI's default.
2. The owner chooses one. It applies from the next turn; a running turn ends with what it started with.
3. The prompt box shows the model and the effort the next turn will use.

**Variations**
- The subscription cannot use the chosen model: the next turn shows the SDK's error (UC-03), and the owner
  chooses another.

**Result:** the session goes on with its history, on the model and the effort the owner chose.

#### UC-31 See how full the context is (v0.12)

1. The prompt box shows how much of the session's context is used, as a share of its limit.
2. Opened, the meter lists what fills the context (the system prompt, the tools, the memory files, the
   messages), with the tokens of each.
3. It changes after each turn, after a resume, and after Claude Code compacts the conversation.

**Variations**
- The context is nearly full: the meter says so; `/compact` (UC-32) or a new session (UC-09) frees it.

**Result:** the owner sees when to compact or to start a new session.

#### UC-32 Run a command from the list (v0.13)

**Starts when** the owner types `/` at the start of the prompt box.

1. A list opens with the commands of the session: Claude Code's own commands that work in it, and the
   project's and user's skills and commands, each with its description; the best match for what follows
   `/` first.
2. The owner chooses one with the keyboard or the pointer.
3. `/name ` takes the place of what was typed, with the command's argument hint shown until the owner types.
4. The owner adds the arguments and sends the message (UC-03).

**Variations**
- The owner closes the list: the typed text stays as it is.

**Result:** the owner runs a command or a skill without remembering its exact name.

#### UC-33 Attach a file or an image (v0.13)

**Starts when** the owner presses **Attach** in the prompt box, drops files onto the chat, or pastes an
image.

1. Each file appears as a chip above the prompt box: an image with a thumbnail, any other file with its
   name and size. A chip can be removed before sending.
2. The owner sends the message. An image goes to the agent with it; any other file is kept by Praxora and
   named in the message, and the agent reads it.
3. The conversation shows the message with its attachments.

**Variations**
- A file over its limit (an image over 5 MiB, any file over 32 MiB): its chip says so, and the message
  cannot be sent with it.

**Result:** the agent sees the screenshot, or reads the document, the owner gave it.

### Files

#### UC-12 Read a file (v0.8)

**Starts when** the owner opens the Files panel.

1. The panel shows the top folder of the project. Files that git ignores are not shown.
2. Opening a folder shows its entries; folders open one at a time.
3. Choosing a file shows it read-only, with syntax highlighting and line numbers.

**Variations**
- A binary file, or one too large to show: its name and size, and Open in VS Code.
- The file was deleted after the tree was shown: the panel says so; the update notice lists it.

**Result:** the owner reads the file as it is on disk.

#### UC-13 Read a Markdown document (v0.8)

1. A Markdown file opens rendered, with its headings, tables and code blocks.
2. A toggle shows the source, and back.
3. A relative link to another Markdown file opens that file in the same panel. A link to a web address
   opens in the system browser.

**Variations**
- A link to a file that does not exist: the panel says so.

**Result:** a spec document reads as a document, and its links lead to the documents they name.

#### UC-14 Edit a file by hand (v0.8)

**Starts when** the owner wants to change a file that is open in Files.

1. The owner presses **Open in VS Code**.
2. VS Code opens the file. Nothing in Praxora changes.
3. The owner edits the file in VS Code and saves it.
4. The update notice lists the file as made outside Praxora (UC-15). The view shows the old content until
   Update.

**Variations**
- No application opens `vscode://` links (VS Code is not installed): the operating system says so;
  nothing in Praxora changes.

**Result:** the edit is on disk, and Praxora shows it after Update.

### Changes

#### UC-15 See changes made in parallel and update the views (v0.8)

The owner may change the project in VS Code or a terminal while the agent changes it from the chat. The
client never changes a view by itself; it says what changed and waits.

**Starts when** anything changes the project's files or its git state: the agent, VS Code, a terminal,
another program, a commit, a checkout, a tag.

1. The update notice appears in the header, on every panel.
2. Opened, it lists:
   - the files added, modified or deleted, each marked as **the agent's** or **made outside Praxora**;
   - the open file first, if it is among them;
   - the git changes: the branch switched, new commits, tags added or removed, the uncommitted changes
     changed, and ahead/behind as of the last fetch.
3. Until the owner presses **Update**, every view already shown keeps what it shows, and later changes
   join the same notice.
4. The owner presses **Update**. Every view shows the current state, and the notice clears.

**Variations**
- A view opened after a change (a file or folder not shown before) shows the current state at once.
- The open file was deleted: after Update the panel says the file no longer exists.
- The branch was switched: after Update the header, the tree, the open file and Commits show the new
  branch.
- The page reloads: the views load the current state, and the notice still lists every change since the
  last Update until the owner presses it.
- Ahead/behind changes only when the owner fetches, through the chat, a terminal or VS Code; Praxora never
  fetches.

**Result:** the views change only when the owner says so, and the owner sees who changed what.

### Commits

#### UC-16 Review the history and one commit (v0.9)

**Starts when** the owner opens the Commits panel.

1. The history shows the newest commits first: hash, date, author, subject, tags and branch.
2. Scrolling down loads older commits, back to the first one.
3. Choosing a commit shows its changed files and a unified diff for each.

**Variations**
- The repository has no commit yet: the panel says so.
- HEAD is detached: the header shows the commit instead of a branch.

**Result:** the owner sees what landed and when.

#### UC-17 See what changed since the last commit (v0.9)

1. **Working tree** in the Commits panel shows the uncommitted changes as a diff, file by file, new files
   included: what the agent, or the owner, has done since the last commit.
2. The owner commits through the chat or a terminal.
3. The update notice lists the new commit. After Update the working tree is empty, and the commit is at
   the top of the history.

**Result:** the owner reviews the work before it is committed, with no git action from the panel.

### Terminal

#### UC-18 Work in a terminal (v0.10)

**Starts when** the owner opens the Terminal panel.

1. The panel shows a terminal: the owner's login shell in the project folder. On the first opening it
   starts one.
2. The shell works as in any terminal: colours, interactive programs (an editor, a pager, `claude`), and
   a size that follows the panel.
3. Switching panels or reloading the page leaves the shell running; after a reload the terminal shows its
   recent output again.
4. Files and git changed from the shell come back through the update notice (UC-15).

**Variations**
- The shell exits (the owner types `exit`): the terminal says so, and the owner closes it or opens a new
  one.

**Result:** a real shell in the project, kept on the server.

#### UC-19 Run several terminals (v0.10)

1. **New terminal** starts another shell in the project folder, with its own output.
2. The owner switches between the terminals; each keeps its output and its running program.
3. Closing a terminal ends its shell; the others keep running.
4. Closing the window ends every shell.

**Result:** as many shells as the work needs, side by side on the server.

### Documents

#### UC-20 Open a spec document or report (v0.14)

**Starts when** the owner opens the Documents panel.

1. The panel shows the groups: Specification, Issues, Execution reports, Reviews, Release notes, Project
   guides (`README.md`, `CLAUDE.md`, `docs/`).
2. Choosing a group lists its documents; choosing a document opens it rendered, as in Files.
3. **Search** by title narrows the list; **Recent** lists the documents changed most recently.

**Result:** any spec document or report is two clicks away.

#### UC-21 Review one phase's documents (v0.14)

1. The owner chooses **By roadmap phase**, then a phase.
2. The phase's issues file, execution report and review are shown side by side.

**Variations**
- A document the phase has not produced yet is shown as not written yet.

**Result:** what was planned, what was done and what the review found, in one view.

#### UC-22 Open a document the agent wrote (v0.14)

1. A tool card that wrote or edited a Markdown document has **Open**; it opens the document rendered in
   Documents.
2. A file path in the agent's reply is a link that opens the file in Files.

**Result:** the owner reads what the agent wrote without looking for it.

### Decisions

#### UC-23 Answer a question the agent asks (v0.15)

**Starts when** the agent asks the owner to decide (the `request_decision` tool).

1. The question joins the open queue in the Decisions panel, with its options; the recommended option, when
   the agent gives one, is marked, with its reason.
2. The chat shows that the turn waits for this decision, with a link to it.
3. The owner chooses an option in one click, with an optional rationale.
4. The decision moves to the history as decided by the owner, and the turn goes on with the answer.

**Variations**
- The page reloads while the question waits: it is still in the queue, and the turn still waits.
- The owner stops the turn (UC-08): the question stays open in the queue; it can still be answered.
- The question is a row of a decision table (v0.20): the Spec panel shows the whole table (UC-39), and
  answering the row here answers it there.

**Result:** the decision is recorded with its author, and the two decision files show as uncommitted
changes.

#### UC-24 Record a decision (v0.15)

**Starts when** the owner wants to keep a decision made in the conversation or elsewhere.

1. The owner presses **Record decision** on a chat message, or opens the form in the Decisions panel.
2. The form asks for the question, the options, the chosen option, the rationale and links to a document
   or an issue; from a chat message, the message fills in the context.
3. The owner saves it, and it appears in the history as decided by the owner.

**Variations**
- A required field is empty: the form names it and saves nothing.
- The agent records a decision it made itself (the `record_decision` tool): it appears in the history as
  decided by the agent.

**Result:** the decision is in the history and in `specification/DECISIONS.md`, committed with the work.

#### UC-25 Find a past decision (v0.15)

1. The history lists the decided and superseded decisions.
2. Filters by document and by status narrow it.
3. Each decision shows its question, options, chosen option, who decided, the rationale and its links.

**Result:** the owner finds why something was decided, and by whom.

### Roadmap

#### UC-26 See how far the roadmap is (v0.16)

**Starts when** the owner opens the Roadmap panel.

1. The panel shows each version, then each phase, with its status: **Completed** when its release tag
   exists, **In progress** when its issues file exists, **Planned** otherwise. The phase's Status line
   from ROADMAP.md is beside it.
2. Each phase shows whether its issues file, execution report, review and release tag exist, each a link
   to Documents or to the commit in Commits, and its number of issues.
3. The totals show the phases released out of the total.

**Variations**
- A file or a tag changes: the panel changes through the update notice (UC-15).

**Result:** the state of the roadmap, read from the repository with no manual input.

#### UC-27 Find a phase whose Status line is wrong (v0.16)

1. A phase whose Status line disagrees with its artifacts is marked: completed without a tag, or a tag
   with a planned Status line.
2. The owner corrects ROADMAP.md through the chat or by hand.
3. After Update the mark is gone.

**Result:** the roadmap file and the tags say the same thing.

### Run

#### UC-28 Watch a pipeline run (v0.17)

**Starts when** a pipeline run is under way in the open project, started from the chat or a terminal, and
the owner opens the Run panel.

1. The panel shows the project's runs, newest first; the active run is marked and selected.
2. The run header shows what runs now, the deepest running node (for example
   `v0.8 › execute-issues › wave 2 › PRAX-012`), and the ETA as a range.
3. The KPI row shows the phases and issues done out of those planned, the issues sent back, and the test
   counts.
4. The run tree shows each version, phase, step, wave and issue with its status and time; an issue also
   shows its fork and its attempts.
5. As the run writes its log, the header, the KPI row and the tree change in place. The panel only adds to
   what it shows, and no other view changes.

**Variations**
- The run waits for the owner (the owner's trial, a fork's question): the step or the issue shows as
  held, with the reason. A red gate that stops the run shows its step as failed, with the reason.
- An issue is sent back to the next wave: its node shows the reason (a conflict or a red gate) and the
  attempt.
- The project has no runs folder: the empty state names `tracking/runs/` and says that runs appear there
  when the pipeline runs with the run monitor; from v1, any project with the plugin.
- A line of the log is malformed: the panel shows how many lines were set aside, and the rest of the run as
  usual.
- The session that ran the pipeline ended in the middle: the run shows as failed, with the reason.

**Result:** the owner sees where the run is and what it has done without leaving the window.

#### UC-29 Look back at a finished run (v0.17)

1. The owner selects a run in the list.
2. The panel shows its final header, KPI row and tree: what each phase released, which issues failed or
   were sent back, and how long each step took.
3. An issue's merged commit opens in Commits; a phase opens its issues file in Documents.

**Variations**
- The commit is not in the repository any more (the history was rewritten): the link says the commit was
  not found.

**Result:** a run's outcome, read from its log.

### Pipeline

#### UC-36 Install or update the pipeline (v0.18)

**Starts when** the owner opens the Pipeline panel in a project.

1. The panel shows the project's pipeline: not installed; installed, with its version; an update available,
   with both versions; the files changed in the project since the install; the configuration's keys and the
   guide's sections the project lacks.
2. The owner presses **Install** or **Update**. The panel shows the plan: the files to add, to replace and to
   keep. Nothing is written yet.
3. For each skill file the owner changed in the project, the plan offers **Keep** (the project's file),
   **Take** (the release's file) and **Diff**, which shows the two as a unified diff. **Confirm** is
   unavailable until each of these files has Keep or Take.
4. The owner presses **Confirm**. The files of the plan are written, and the update notice reports them.
5. The panel shows the version now installed, and what the configuration and the guide still lack.

**Variations**
- The project changed after the plan was shown: Confirm is refused, and the panel shows the plan again as it
  is now.
- A skill of the project's own has a pipeline skill's name: the plan shows it as a conflict, and it is never
  written.
- In Dev, the project is not on a trial branch: Install is unavailable, and the panel says why.
- The configuration or the guide exists: the plan keeps it, and the panel lists what it lacks.

**Result:** the project has the pipeline of the running release and a manifest of what was written; the
files show as uncommitted changes, which the owner commits through the chat or a terminal.

### Spec

#### UC-37 Design a phase, a feature or a question (v0.19)

**Starts when** the owner wants a phase written in full, a new feature placed in the roadmap, or an open
decision decided.

1. The owner opens the Spec panel, presses **Design options** and chooses the target: a phase still
   outlined, a feature with its name and idea, or an open record of the decision log. The panel shows the
   command it will send.
2. The panel sends the skill's command to the chat, and the run appears in the panel with its steps and a
   link to its turn in Chat.
3. Each step shows as it starts and ends. When the skill asks the owner, its step is held and the panel shows
   the question: the open points of the target as a numbered list, then the comparison, a row per option,
   each cell with its level, its fact and its evidence, and the recommended option marked with the
   criterion that decided it.
4. The owner answers in the panel, or in the chat. Each open point takes an answer or **Your call**, which
   leaves it to the agent; **Answer** is unavailable while a point has neither.
5. When the run ends, the panel links the design document (Documents) and the commit (Commits).

**Variations**
- The target cannot be changed (a released phase, a phase in progress, a frozen document): the run stops at
  its first step, and the panel shows the reason.
- A turn is running in the chat: Design options is unavailable until it ends.
- The owner stops the turn (UC-08): the run shows as stopped at its step.

**Result:** the specification holds the chosen design, and the decision log the owner's answers and choice.

#### UC-38 Write a specification from a concept (v0.20)

**Starts when** a project holds only a concept, and the pipeline is installed in it (UC-36).

1. The owner presses **Spec from concept** and chooses the concept files. The panel shows the command it
   will send.
2. The run shows its six steps: vision, architecture, use cases, check, roadmap, design.
3. A step that asks the owner shows a decision table (UC-39). Each step ends with its diff, which the owner
   reviews in Changes, and one commit, linked from the step.
4. At the design step the run is held while the owner makes the mocks in Claude Design and commits the
   handoff; the owner says so in the chat.
5. When the run ends, the panel names the next command, `ship-phase` on the first phase, with **Send to the
   chat**.

**Variations**
- The pipeline is not installed: the run stops at its first step and names the Pipeline panel.
- The owner runs one step again: **Run step** on a finished step.
- The run was stopped: Spec from concept starts again at the first step not done.

**Result:** the project's specification in English, with the pipeline's configuration and guide, ready for
the pipeline.

#### UC-39 Answer a decision table (v0.20)

**Starts when** a skill's run asks a decision table (UC-37, UC-38; from v1.1 the onboarding).

1. The Spec panel shows the table: a row per decision, each with its question, its options and the
   recommended option with its reason.
2. The owner presses **Accept all**, or chooses another option in the rows that differ, with an optional
   rationale, and presses **Answer**.
3. Every row becomes a decision decided by the owner, and the run goes on.

**Variations**
- A row has no recommendation: Accept all is unavailable until the owner chooses in that row.
- The page reloads while the table waits: it is shown again, and the run still waits.
- The rows are also in the Decisions queue (UC-23); a row answered there shows as answered here.

**Result:** one answer for the whole table; each row is a record of the decision log with its author.

## States every screen has

- **Loading:** shown while the server prepares the data.
- **Empty:** says what is missing and, where there is one, the action that fills it.
- **Error:** the server's reason in plain words; the rest of the window keeps working.
- **Connection lost:** the page says it is reconnecting, keeps showing the last state and reconnects by
  itself; nothing the server holds is lost.
- **Server gone:** in a browser, after the window that started the server was closed, the page says that
  Praxora is no longer running.

## Later versions

Panels that later versions add, listed so that the layout leaves room for them. Their use cases are
written with their phases.

- **Onboarding** (v1.1): the Pipeline panel gets **Onboard**: the project's readiness table, the adaptation's
  steps as they run, each with its diff and commit, and its decision tables (UC-39).
- **The plugin** (v1.3): Install installs the plugin in the project and removes the copies of v0.13 that are
  unchanged.
- **Spec in full** (v2): the Spec panel of v0.19–v0.20 also shows the specification flow step by step, with
  each step's documents, whether they exist and when they last changed; from v3 the step running now; from v4
  the approvals, each document's status and the pending change proposals.
- **Run in full** (v3): the Run panel of v0.17 gets the dashboard's charts (the burn-down, the velocity,
  where the time went, the failures, the tests and the review findings), the history across runs and the
  reconcile report. The Roadmap panel then shows its live steps and issues too.
- **Decisions in full** (v4): the queue is also fed by permission prompts, approvals and waivers.
- **Validation** (v4): the acceptance criteria by phase and issue, each with its status and a link to its
  evidence.
- **The Linux box** (v6.1): the window becomes an application on the Mac, and the server runs in a
  container on the box ([DEPLOYMENT.md](DEPLOYMENT.md) §v6.1). The chat and the terminals outlive a
  closed window. Opening another project replaces the open one after the owner confirms, never while a
  chat turn runs. A restarted container refuses the old token, and the owner opens the window again from
  the application.
- **Several projects and users** (v6): a browser client with a login; several projects open at once, with
  a way to switch between them.
- **Deploy** (v7): the environments, which tag runs where, and the confirmations of production releases.

## Not in the client

- A code editor.
- Git actions: commit, checkout, reset, merge, push, tag.
- A settings screen and a search across the project (v0).
- More than one chat per window.
