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
- **`tracking/`** (from v0.3): the decision log (v0.3) and the run monitor (v0.4). `tracker/`, `hooks/` and `decisions/`
  import only the standard library, and nothing in `tracking/` imports from `app/`; `app/` imports the
  decision log from v0.15 and the tracker's reducer from v0.17, and nothing else from `tracking/`.
- **`app/server/`:** FastAPI, one module per concern (`auth.py`, `projects.py`, `chat.py`, `files.py`,
  `git.py`, `term.py`, `events.py`; later `documents.py`, `decisions.py`, `roadmap.py`, `runs.py`,
  `pipeline.py`).
  - The launch token on every `/api/*` route and every socket.
  - A view of the project updates only after the owner's Update on the update notice (ARCHITECTURE §Change
    detection), while the chat, the Decisions queue (v0.15), the Run panel (v0.17) and the runs shown in the
    Spec panel (v0.19) are live.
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
  change (`app/server/access.toml` in v0.5) adds it to `sources` or `shared_files` in `config.yaml`.

## Writing a version

How a version's outlined phases are written in full before the version starts: each `- vA.B — …` line of the
roadmap becomes a `### vA.B` section with Goal, Tasks, DoD and Tests. No skill does it; the owner and Claude
write it in a conversation, and the skills stop on a phase that is only outlined.

Before it is written, at the boundary between two versions:

1. **The whole tree is reviewed:** `/review-and-fix-issues` with no argument. Each review sees only its own
   phase's changes, so duplication between modules, dead code and drift between the code and the
   specification across phases show only here. Its FIX NOW items are fixed as the skill says.
2. **The dependencies are checked:** `uv tree --outdated --depth 1` lists the direct dependencies that have a
   newer release (it needs the network, so it is never a gate). An upgrade worth taking is a finding of that
   review.
3. **Every finding still open goes to the owner:** the LOW findings and the `DEFER → backlog` items of every
   code review, and what the whole-tree review deferred. Each is an open record in the decision log: which
   phase takes it, or none. A finding taken is written into that phase's Tasks in the roadmap.

For each new component the version brings (a process, a session, a store, a connection, a container), the
written phases answer:

- **Failure and recovery:** what can fail (a process, a session, a connection, a write, an outside service),
  what the owner sees when it does, and how the work goes on: which steps are retried and which are refused.
  For a component other users use (from v6), who is told of a failure, and how.
- **Deploy and undo:** for a version that deploys (Praxora on the box from v6.1, the projects from v7), what is
  checked right after a deploy, which result of that check undoes it, decided before the deploy, and the
  command that undoes it.
- **State and restart:** what lives only in memory and ends with the process, what is on disk, and what each
  restart keeps (the window, the server, the container, the machine).
- **Concurrency:** what runs at the same time (sessions, forks, users, writers of one file), and what keeps
  them from overwriting each other.
- **Limits:** what grows with use (messages, logs, scrollback, files, runs, users), and the limit of each,
  written as a number a test can pin.
- **Access:** who may reach the component (the launch token, `127.0.0.1`, other users from v6), and what it
  may write (the access table).
- **Contracts:** each new route, message or file format, in ARCHITECTURE §Contracts and CONTRACTS.md.
- **The owner's checks:** what only the owner can confirm, as the phase's Manual (owner) DoD items.
- **Decisions:** each choice between options made while writing is a record in the decision log, and an
  open one is due at the phase that needs it.

The version's section of ARCHITECTURE §Target design is updated in the same change.

## Decompose

How `generate-issues` splits a phase.

- **The gate issue** that everything builds on: in v0.2, `pyproject.toml` with the shared test fixtures; in
  v0.5, the one-process start and the launch token; in v0.6, the chat session behind a fake SDK client.
- **An owner-run phase** may be smaller: v0.1 is the brief, the owner's mocks in Claude Design, their adoption
  and the static page generated from them. The adoption and the static page depend on the owner's mocks.
- **Pure decision logic**, unit-tested with plain data: path resolution, ignore rules, git output parsing, the
  chat message mapping, the permission round-trip, the fuzzy file search, document grouping, decision records,
  the roadmap parser.
- **The access table:** an issue that adds a route or socket, or a new write or git operation, updates
  `specification/ACCESS.md`, `app/server/access.toml` and the test that pins them, in the same issue.
- **Owner-run steps:** the mocks in Claude Design; the owner's trial of Dev.
- **"Not an issue"** in a phase's Tasks marks a step of the run, not work to build: a measure of a plugin
  (v0.3, taken by the session that runs the phase and given to the owner with the trial's checklist), a
  plugin's check before the review (v0.6, v0.7, v0.11–v0.13, when its entry of
  `ship_phase_steps.plugin_checks_before_phase_review` is on for the phase; §Review, the plugins' checks). It
  becomes no issue; the scope notes name it.
- **Fences:** no tool cards in v0.6; no git writes from the interface in any phase; nothing from v0's
  out-of-scope list or VISION.md's non-goals.
- **What the reconcile step notes in the real code:** the module and function names, signatures, route
  paths, socket message fields and the Agent SDK options in use.

## Tests

What every test of this project keeps to (TESTING.md has the whole strategy).

- The Agent SDK is faked (`tests/fakes/sdk.py` from v0.6); git runs against a temporary repository; GitHub is
  a local bare repository; no test touches the network or a paid API, or starts a real Claude session.
- Tests pass when several worktrees run them at once: temporary folders only, port 0, nothing written to
  `~/.praxora` or the real projects folder. `uv run` creates each worktree's own environment on first use.
- The gates exist from v0.2 (`pyproject.toml`); before it they are `n/a`.
- The page keeps to the design handoff: the design checks of TESTING.md §The design checks pass. A change that
  raises a screen's drift above its baseline is fixed, or goes to the owner as a decision before the baseline
  is raised (`uv run python -m tests.design.report --only <screen> --raise D-###`); a drift that falls below
  its baseline is lowered with `--lower` in the same commit. A newly adopted handoff's screenshots are mapped
  in `tests/design/screens.py` and recorded with `--record`.
- From v0.5, a phase that connects a panel to the server writes the fixtures that put the server into the
  state of each of the panel's handoff screens, with the mocks' sample data, and maps them in
  `tests/design/screens.py`; `test-plan` lists them as the phase's design items.

## Test audit

The project's checks that `test-audit` adds to its own.

- **No real Agent SDK:** no test constructs or connects the real `ClaudeSDKClient` or starts the `claude` CLI.
  Importing the SDK's message and content-block classes (in `tests/fakes/`) and reading the client's
  signatures (in `tests/contract/test_sdk_fake.py`) is allowed. The chat's tests construct the fake client
  with a script from `tests/fakes/scripts/`; no test reads `ANTHROPIC_*` variables.
- **Contracts:** a contract the phase changed has a test in `tests/contract/` changed in the same commit; the
  access table test passes.
- **The page rules** (from v0.5, once the page is served): each rule of TESTING.md §How the page is tested that
  the phase touched has a page test (renders without error, clicks do what UX.md says, every control reachable
  with the keyboard and named, no data as HTML, no remote request). The page fixture's request check must be in use.
- **Isolation:** no `Path.home()` outside the home guard, no absolute path into the owner's folders.
- **The design checks:** `tests/page/test_design.py` and `tests/page/test_design_drift.py` pass; every
  baseline raised in the phase (`raised` in `tests/design/drift.json`) names an owner decision in the decision
  log; a handoff adopted in the phase has every screenshot mapped; a phase that connected a panel mapped its
  handoff screens to its fixtures.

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

**The plugins' checks** (docs/ANTHROPIC-ENGINEERING-SKILLS.md P10, P13). Before the review of every phase, run
each check whose entry of `ship_phase_steps.plugin_checks_before_phase_review` in `.claude/pipeline/config.yaml`
is on for the run (a preset of `ship_phase_presets` may turn it off), and take its findings as inputs, each
checked against the code and ranked like the review's own, with the plugin's name and version. A check that is
off runs in no phase; no list of phases decides it (D-077). Each check, by its entry:
- `agent_sdk_verifier_on_chat_code`: `agent-sdk-verifier-py` (the `agent-sdk-dev` plugin) over the chat code
  (`app/server/chat.py` and what it calls);
- `security_scan_of_whole_repository`: `claude-security`'s threat model and scan over the whole tree.

A plugin the session does not list is named in the review document as not run; the review goes on without it.

- **The launch token and binding:**
  - Is the token required on every `/api/*` route and on every socket, including routes added in this phase?
    Does a socket check it before accepting any message?
  - Is the token taken only from the `Authorization` header and the WebSocket subprotocol, never from a query
    string? Does it appear in a log line, an error message, a response body or a `repr`?
  - Does the server bind to `127.0.0.1` only, whatever the configuration?
- **The path rule:**
  - Is every path parameter resolved against the project root before use? Try `..`, an absolute path, a
    symlink that points out, an encoded separator.
  - Do the `documents.yaml` patterns (v0.14) stay inside the project?
- **Projects (v0.5):**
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
  - Does the page drift from the design handoff: a colour, font or size that is not the handoff's, a drift
    baseline raised without the owner's decision? Read the design report's highest screens.
  - Can every control of the states the phase touched be reached with the keyboard, and does each have a
    name (from v0.5; TESTING.md §How the page is tested)?
- **Input, growth and size:**
  - Is every YAML file read with `yaml.safe_load` (`.praxora/documents.yaml`, v0.14; the pipeline
    configuration)? Is anything read with `pickle`, `eval` or `yaml.load`?
  - Is a request body, a socket message or a line of a log Praxora reads (`.praxora/decisions.jsonl`, v0.3; a
    run's `events.jsonl`, v0.4) refused or skipped above a size limit before it is parsed? Does one malformed
    or oversized line stop the rest of the file from being read?
  - Can anything grow without a limit in a long session: the messages the server keeps for a page that
    reconnects (v0.6), the file index (v0.8), a terminal's scrollback (v0.10)? Where is the limit, and what is
    dropped when it is reached?
  - Does work grow faster than its input: the change set between two snapshots (v0.8), the fuzzy file search
    (v0.11), the roadmap parser on a large file (v0.16)? Look for a search or a comparison inside a loop over
    the same items.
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
- **The decision log (v0.3):** does only `tracking/decisions/` write `.praxora/decisions.jsonl`, and only by
  appending? Are ids never reused or renumbered? Does a fork never write the log? Does `generate-issues` stop
  on an open decision due at its phase?
- **The run monitor (v0.4):** do `tracker/` and `hooks/` import only the standard library? Can `emit` or a
  hook fail a pipeline step or block a tool call? Do forks in worktrees write to the main tree's log? Are
  credential-shaped values redacted?
- **Files (v0.8):** are git's ignore rules honored (nested `.gitignore` files, `.git/info/exclude`, the
  global excludes)? What happens on a binary or very large file?
- **Change detection (v0.8):** does the rescan find a change the watcher missed? Does a view ever update
  before the owner's `update`? Is the baseline moved only by `update`, and is the change set sent again on
  reconnect? Is a change marked as the agent's only when it matches a tool call? Does a large project make the
  index slow or heavy? Does anything in it fetch or otherwise change git state?
- **Commits (v0.9):** an empty repository, a detached HEAD, a repository without tags, a merge commit, paging
  past the end?
- **Terminals (v0.10):** is resize applied? When a socket drops, is the same shell kept, and its scrollback
  sent to the page that reconnects? Do two terminals stay apart, does `DELETE` kill only its own shell, and is
  every shell killed when the window closes?
- **Documents, decisions, roadmap (v0.14–v0.16):**
  - Are `decisions.jsonl` writes append-only and atomic, and are ids never renumbered?
  - Is `DECISIONS.md` only ever generated, never edited by hand?
  - Does `request_decision` block only its own turn?
  - Does a malformed `ROADMAP.md` or issues file degrade the panel instead of crashing it?
- **The Run panel (v0.17):** can a `run_id` reach a folder outside the runs folder? Does a malformed line, or
  a log being written, break the panel? Does the server ever write the runs folder? Is `run` sent at most once
  a second per run? Does `app/` import from `tracking/` anything but the tracker's reducer?
- **The Pipeline panel (v0.18) and the pipeline command (v0.13):** does an install write anything outside
  the plan, overwrite a file the owner changed without the owner's choice, or touch a skill of the project's
  own? Is a stale plan refused? Does any git command it runs change the repository? The install takes any
  branch, the default branch included (D-076).
- **The specification skills (v0.19–v0.20):** does a skill name a project value? Does a button do more than
  send the skill's command to the chat? Is `detail` rendered without raw HTML? Does a group answer write
  nothing when one row is refused?
- **Secrets and logging:** do the launch token or Claude credentials appear in logs, argv, exceptions or
  commits?
- **Maintainability** (the lowest risk; usually `DEFER → cleanup (/simplify)`):
  - Is the same logic written twice, in two modules or two functions, where one should call the other?
  - Does each name say what the thing is: a function by what it does or returns, a value by what it holds?

**The version's review** (`review-and-fix-issues vA`, which `ship-phase` runs once per version of its plan, in
the version's last phase) reads every phase of the version so far as one whole, and looks first where the
phases meet:
- a later phase that changed a route, a message, a file format or a fixture an earlier phase's code or tests
  rely on, without changing them;
- the same logic written again in a later phase instead of calling the earlier one;
- an item of this checklist or an invariant of **Security** that one phase keeps and another does not (a route
  added later without the token, a later write the access table does not list);
- the findings the earlier reviews of the version left open.

**Typical FIX NOW:** every finding of a severity the review's `fix_severities` lists (in
`ship_phase_steps.phase_code_review_and_fixes` and `ship_phase_steps.whole_version_code_review_and_fixes`;
HIGH and MEDIUM unless the owner has made a review lighter), such as a route without the token, a path that
escapes the project, a git write, script injected into the page, a process or port left behind, a crash that
kills the chat socket. A LOW finding is never fixed in a review, however small: it is ranked and deferred to
its home (D-068). A finding's severity is its impact on Praxora and its owner, never the size of its fix
(D-066): a break of the subscription rule, the launch token, the path rule or the access table is HIGH.

**Components** a review can be scoped to: `app`, `tracking`, `server`, `web`, `tests`.

**DEFER homes:** a later phase (`v0.2`…`v0.20`), a version (`v1`…`v7`), `backlog` or `cleanup (/simplify)`.

## Owner trial

What the owner tries each phase with (its Manual (owner) DoD says the same). The build is always this
repository at the commit `owner-trial` names; the skills run from the root of the project being built, and
the pipeline makes no trial branch or worktree of another project.

- **How the build starts** (from v0.5): Dev, `uv run praxora` from this repository. The owner opens in it the
  project they choose for the checks.
- **v0.1:** the static page, opened from the file in a browser next to the design handoff.
- **v0.2–v0.4:** no application to try: the owner checks TESTING.md and the testing skills (v0.2), the
  decision log (v0.3) and the run monitor's dashboard (v0.4).
- **v0.5–v0.16, v0.18:** Dev with a project of the owner's choice open.
- **v0.17, v0.19:** Dev with this repository open (v0.19: the skill writes v1's first phase in full).
- **v0.20:** Dev with a project that holds only its concept: the specification, and from it the code, are
  generated there from scratch.
- **The design report** for a phase that changes the page (v0.1, and from v0.5 each phase that connects a
  panel): Claude runs `uv run python -m tests.design.report` and gives the owner the report's path as a check
  of the list; the owner looks at its highest screens next to the handoff.
- **Never touched:** Stable (`uv tool install …`).
- **Read-only checks around a trial** (from v0.5, when there is a build to start; TESTING.md §The owner's
  checks and the trial): before the owner starts Dev, record the `praxora` and `claude` processes and the
  listening ports (`pgrep -fl praxora`, `pgrep -fl claude`, `lsof -nP -iTCP -sTCP:LISTEN`); after the window
  closes, run them again and report any process or port that is new. The `claude` processes of the session
  running the trial are in the first list.

## Release

- Every release, a patch included, is the new Stable: the version the owner uses for real work
  (DEPLOYMENT.md).
- From v6.1, when Praxora runs on the Linux box, the owner moves Stable with `praxora-deploy stable v<version>`
  on the box instead of the install command (DEPLOYMENT.md §v6.1).

## Decisions

Who decides, and which steps of the skills are records of the decision log (the `decision` skill; the log, the
document and the command are `decisions` in the configuration; ARCHITECTURE.md §Decisions, simplified; the
record in CONTRACTS.md §`.praxora/decisions.jsonl`).

- **Who decides.** An agent decides only reversible matters inside the approved scope, and its choices of
  implementation stay in its commits, not in the log. A question for the owner, and any change of scope, of a
  contract or of the order of the phases, is a record, decided by the owner (`--by owner`). A record decided
  by the agent (`--by agent`) is one the owner left to it in so many words.
- **The records the skills write**, each through `/decision` at the step that meets it:
  - `ship-phase`: the plan the owner confirms (the phases, forks or sequential);
  - `generate-issues`: before anything else, `due vA.B`, and it does not start the phase while a record due at
    it, or before it, is open; an ambiguity of the phase the owner settles;
  - `execute-issues`: each owner step agreed at the start, the owner's answer to a fork's question, going on
    or stopping after a failure, and each waived owner check;
  - `owner-trial` and `release-version`: each waived check, with its reason;
  - `review-and-fix-issues`: a fix-now-or-defer call the owner makes; each held HIGH or MEDIUM finding, as an
    open record of the decision its fix needs;
  - `harden-findings`: each held finding, as an open record of the decision its fix needs.
- **A record from a skill:** the question as it was put to the owner, the options offered, the answer as
  `chosen`, the owner's reason as `rationale` (their words, one or two sentences), and links to the phase,
  the issue and the document it concerns. A waived check is a record of its own: the check as the question,
  `waive` among the options, the reason as the rationale.
- **Not a record:** a routine confirmation the run's plan already covers; an implementation choice; a failure,
  which is a failure record of the run or a bug in the bug log. From v0.7 a function the owner misses in
  daily use is an open record: whether to add it, and in which phase.
- **Only the orchestrating session** runs `/decision`. A fork never writes the log or the document; a question
  it meets comes back to the orchestrator as its status `question`.
- **Commits.** The skill that records a decision commits the log and the document with the commit of the step
  that made it; when that step makes no commit of its own, the two files are committed at once, alone, so the
  tree stays clean for the next step.
- **The specification.** A decision the specification states names its id (`D-###`) where it is stated; an
  open question of VISION.md or of a feature document links to its open record. An answer updates each place
  that names the id.
