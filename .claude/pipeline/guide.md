# Praxora — the pipeline guide

The project's own rules for the delivery skills in `.claude/skills/`. The skills are project-independent: they
take every name, branch, path and command from [config.yaml](config.yaml), and each one reads the section of
this guide it names. A rule here adds to the skill; it never removes a step of it. This guide restates
CLAUDE.md and the specification for the skills; where they disagree, the specification wins and this guide is
fixed.

## Implement

How `execute-issues` builds each component. Follow CLAUDE.md and ARCHITECTURE.md.

- **`app/main.py`:** the one process. It starts the server on `127.0.0.1` on a free port, opens the
  pywebview window on it at `/#<token>`, hands `vscode://` links to the operating system, and stops the
  server, the agent session and every terminal when the window closes.
- **`tracking/`** (from v0.3): the run monitor. `tracker/` and `hooks/` import only the standard library, and
  nothing in `tracking/` imports from `app/`; from v0.16 `app/` imports the tracker's reducer and nothing else
  from `tracking/`.
- **`app/server/`:** FastAPI, one module per concern (`auth.py`, `projects.py`, `chat.py`, `files.py`,
  `git.py`, `term.py`, `events.py`; later `documents.py`, `decisions.py`, `roadmap.py`, `runs.py`).
  - The launch token on every `/api/*` route and every socket.
  - A view of the project updates only after the owner's Update on the update notice (ARCHITECTURE §Change
    detection), while the chat, the Decisions queue (v0.14) and the Run panel (v0.16) are live.
  - Every path parameter under the path rule.
  - Every write and every git operation of a route follows the access table (`specification/ACCESS.md` =
    `app/server/access.toml`); a new route or a new write updates both and the test in the same commit.
  - Git runs with an argument list, never a shell string.
  - The chat session uses the Agent SDK with the project root as its working directory, the project and user
    setting sources, partial messages, and the tool-approval callback with the VS Code extension's permission
    model. The chat session and the terminals live on the server and outlive a page's connection.
  - Keep the decisions pure so they test with plain data.
- **`app/web/`:** plain JavaScript, no framework, no bundler, no CDN; the libraries are vendored in
  `app/web/vendor/`. The page renders what the server sends, does what UX.md describes, looks as the design
  handoff in `specification/design/` shows, and must also work in an ordinary browser. Agent replies, files
  and diffs are rendered as text, highlighted code or Markdown without raw HTML.
- **Scope:** inside the issue, the phase and the version's out-of-scope list.
- **The configuration:** the commit that adds a source folder (`tracking/` in v0.3) or a file most issues
  change (`app/server/access.toml` in v0.4) adds it to `sources` or `shared_files` in `config.yaml`.

## Decompose

How `generate-issues` splits a phase.

- **The gate issue** that everything builds on: in v0.2, `pyproject.toml` with the shared test fixtures; in
  v0.4, the one-process start and the launch token; in v0.5, the chat session behind a fake SDK client.
- **An owner-run phase** may be smaller: v0.1 is the brief, the owner's mocks in Claude Design, their adoption
  and the static page generated from them. The adoption and the static page depend on the owner's mocks.
- **Pure decision logic**, unit-tested with plain data: path resolution, ignore rules, git output parsing, the
  chat message mapping, the permission round-trip, the fuzzy file search, document grouping, decision records,
  the roadmap parser.
- **The access table:** an issue that adds a route or socket, or a new write or git operation, updates
  `specification/ACCESS.md`, `app/server/access.toml` and the test that pins them, in the same issue.
- **Owner-run steps:** the mocks in Claude Design; a trial of Dev on a Stoa trial branch.
- **Fences:** no tool cards in v0.5; no git writes from the interface in any phase; nothing from v0's
  out-of-scope list or VISION.md's non-goals.
- **What the reconcile step notes in the real code:** the module and function names, signatures, route
  paths, socket message fields and the Agent SDK options in use.

## Tests

What every test of this project keeps to (TESTING.md has the whole strategy).

- The Agent SDK is faked (`tests/fakes/sdk.py` from v0.5); git runs against a temporary repository; GitHub is
  a local bare repository; no test touches the network or a paid API, or starts a real Claude session.
- Tests pass when several worktrees run them at once: temporary folders only, port 0, nothing written to
  `~/.praxora` or the real projects folder. `uv run` creates each worktree's own environment on first use.
- The gates exist from v0.2 (`pyproject.toml`); before it they are `n/a`.

## Test audit

The project's checks that `test-audit` adds to its own.

- **No real Agent SDK:** no test constructs or connects the real `ClaudeSDKClient` or starts the `claude` CLI.
  Importing the SDK's message and content-block classes (in `tests/fakes/`) and reading the client's
  signatures (in `tests/contract/test_sdk_fake.py`) is allowed. The chat's tests construct the fake client
  with a script from `tests/fakes/scripts/`; no test reads `ANTHROPIC_*` variables.
- **Contracts:** a contract the phase changed has a test in `tests/contract/` changed in the same commit; the
  access table test passes.
- **The page rules** (from v0.4, once the page is served): each rule of TESTING.md §How the page is tested that
  the phase touched has a page test (renders without error, clicks do what UX.md says, no data as HTML, no
  remote request). The page fixture's request check must be in use.
- **Isolation:** no `Path.home()` outside the home guard, no absolute path into the owner's folders.

## Security

The invariants every issue, fix and review keeps.

- The server binds to `127.0.0.1` only, and the launch token guards every `/api/*` route and every socket.
  The token reaches the page only in the URL fragment, never in a query string.
- Every path parameter is resolved against the project root and rejected if it leaves it.
- No route changes the git state of an existing repository, and no route writes beyond the access table (the
  clone route creates a new repository in the projects folder; the decision routes write their two files).
  The agent writes through approved tool calls or the permission mode the owner chose; the owner writes
  through the terminals.
- No code path approves a tool call for the owner; approval comes from the owner's answer or the permission
  mode they chose.
- The session runs on the owner's Claude subscription, never an API key: the CLI's environment is cleared of
  `ANTHROPIC_*` and `CLAUDE_CODE_USE_*`, and the session stops unless `system/init` reports
  `apiKeySource == "none"`.
- The launch token and Claude credentials never go into logs, argv, commits or issue comments. Never print
  `.env` or any credential file.
- Praxora imports nothing from Stoa.

## Review

What `review-and-fix-issues` looks for, highest risk first.

- **The launch token and binding:**
  - Is the token required on every `/api/*` route and on every socket, including routes added in this phase?
    Does a socket check it before accepting any message?
  - Is the token taken only from the `Authorization` header and the WebSocket subprotocol, never from a query
    string? Does it appear in a log line, an error message, a response body or a `repr`?
  - Does the server bind to `127.0.0.1` only, whatever the configuration?
- **The path rule:**
  - Is every path parameter resolved against the project root before use? Try `..`, an absolute path, a
    symlink that points out, an encoded separator.
  - Do the `documents.yaml` patterns (v0.13) stay inside the project?
- **Projects (v0.4):**
  - Can a clone URL or a project name reach git as an option, or put a folder outside the projects folder? Is
    a URL that is not GitHub's refused?
  - Does any route or socket other than the project routes answer before a project is open? Can a second open
    switch the window's project?
- **Read-only and subprocesses:**
  - Does any route write a project file, or change git state (a commit, checkout, reset, merge, push, tag, ref
    or the index), that the access table does not list for it? Does any write bypass the server's write
    function? Do `specification/ACCESS.md`, `app/server/access.toml` and the real routes still match?
  - Can a `sha`, `path` or other parameter reach git as an option (a value starting with `-`)?
  - Is every subprocess called with an argument list, never a shell string?
- **The chat and the Agent SDK:**
  - Is the working directory the project root, and are the project and user setting sources loaded?
  - Can the session end up billed to an API key: an `ANTHROPIC_*` or `CLAUDE_CODE_USE_*` variable reaching
    the CLI, an `apiKeyHelper` in the loaded settings, or a missing `apiKeySource == "none"` check?
  - Does the turn keep running when the chat socket drops, and does a page that reconnects get every message
    and every pending permission request? Is a waiting request denied when the window closes or the turn is
    stopped? Can a stale or forged `permission_response` approve a different request?
  - Does a rule the owner picks reach the SDK unchanged, and does a session rule stay inside the session? Is
    bypass permissions entered only through the owner's confirmed choice, and shown while it is on?
  - Are a subagent's calls placed under the right Agent card, and do its permission prompts go through the
    same callback?
  - Does `interrupt` really stop the turn? Can a second `prompt` start while a turn runs?
  - Does an SDK exception kill the socket handler, or leave the page waiting without `error` or `turn_end`?
    Are the deltas forwarded in order?
  - Does any test reach a real Claude session?
- **The page:**
  - Can an agent reply, a file, a Markdown document or a diff inject HTML or script into the page?
  - Does the page hold state or logic the server does not have, so that it would break in an ordinary
    browser?
  - Is every library loaded from `app/web/vendor/`, never from a CDN?
- **Lifecycle:**
  - Does closing the window stop the server, the agent session and the terminals? Does a crash in one of them
    leave a port, a process or a zombie behind?
  - Is the free port chosen without a race with the server's bind?
- **The container and the applications (v6.1):**
  - Is the port published on `127.0.0.1` only? Is there a Docker socket in the container? Does it run as the
    owner's user?
  - Does the image or a log hold a secret: the token, a Claude or `gh` login, an `.env`?
  - Is the token file mode 0600, replaced at each start, and never echoed? Does `praxora-deploy stable` refuse
    anything but a release tag, and build from a clean checkout of it?
  - Is the projects folder mounted at the same path, so worktrees and `vscode://` links stay valid?
- **The run monitor (v0.3):** do `tracker/` and `hooks/` import only the standard library? Can `emit` or a
  hook fail a pipeline step or block a tool call? Do forks in worktrees write to the main tree's log? Are
  credential-shaped values redacted?
- **Files (v0.7):** are git's ignore rules honored (nested `.gitignore` files, `.git/info/exclude`, the
  global excludes)? What happens on a binary or very large file?
- **Change detection (v0.7):** does the rescan find a change the watcher missed? Does a view ever update
  before the owner's `update`? Is the baseline moved only by `update`, and is the change set sent again on
  reconnect? Is a change marked as the agent's only when it matches a tool call? Does a large project make the
  index slow or heavy? Does anything in it fetch or otherwise change git state?
- **Commits (v0.8):** an empty repository, a detached HEAD, a repository without tags, a merge commit, paging
  past the end?
- **Terminals (v0.9):** is resize applied? When a socket drops, is the same shell kept, and its scrollback
  sent to the page that reconnects? Do two terminals stay apart, does `DELETE` kill only its own shell, and is
  every shell killed when the window closes?
- **Documents, decisions, roadmap (v0.13–v0.15):**
  - Are `decisions.jsonl` writes append-only and atomic, and are ids never renumbered?
  - Is `DECISIONS.md` only ever generated, never edited by hand?
  - Does `request_decision` block only its own turn?
  - Does a malformed `ROADMAP.md` or issues file degrade the panel instead of crashing it?
- **The Run panel (v0.16):** can a `run_id` reach a folder outside the runs folder? Does a malformed line, or
  a log being written, break the panel? Does the server ever write the runs folder? Is `run` sent at most once
  a second per run? Does `app/` import from `tracking/` anything but the tracker's reducer?
- **Secrets and logging:** do the launch token or Claude credentials appear in logs, argv, exceptions or
  commits?

**Typical FIX NOW:** a route without the token, a path that escapes the project, a git write, script injected
into the page, a process or port left behind, a crash that kills the chat socket.

**Components** a review can be scoped to: `app`, `tracking`, `server`, `web`, `tests`.

**DEFER homes:** a later phase (`v0.2`…`v0.16`), a version (`v1`…`v7`), `backlog` or `cleanup (/simplify)`.

## Owner trial

Where the owner tries each phase (its Manual (owner) DoD says the same).

- **v0.1:** the static page, opened from the file in a browser next to the design handoff.
- **v0.2–v0.3:** no application to try: the owner checks TESTING.md and the testing skills (v0.2), and the run
  monitor's dashboard (v0.3).
- **v0.4–v0.15:** Dev (`uv run praxora` from this repository) on a Stoa trial branch, in its own worktree in
  the projects folder; `owner-trial` makes and removes it. Before v0.4 there is no Dev to open in it.
- **v0.16:** this repository open in Dev.
- **Never touched:** Stoa's main branch, and Stable (`uv tool install …`).
- **Read-only checks around a trial** (from v0.4, when there is a build to start; TESTING.md §The owner's
  checks and the trial): before the owner starts Dev, record the `praxora` and `claude` processes and the
  listening ports (`pgrep -fl praxora`, `pgrep -fl claude`, `lsof -nP -iTCP -sTCP:LISTEN`); after the window
  closes, run them again and report any process or port that is new. The `claude` processes of the session
  running the trial are in the first list.

## Release

- From v0.6.0 every release, a patch included, is the new Stable: the version the owner uses for real work on
  Stoa (DEPLOYMENT.md).
- From v6.1, when Praxora runs on the Linux box, the owner moves Stable with `praxora-deploy stable v<version>`
  on the box instead of the install command (DEPLOYMENT.md §v6.1).
