# Testing — Praxora

How every phase is tested (decided 2026-12-05, D-021, v0.2): the test layers, what is faked, the shared fixtures,
where tests live, the gates, the owner's checks and trial, and the per-phase testing document that the three
testing skills write. ARCHITECTURE.md §Testing and CI is the summary of this document.

## Principles

- **No network and no paid API in a gate.** The Agent SDK is faked; GitHub is a local repository; the page
  is opened from the file or from a server on `127.0.0.1`. Installing the tools (`uv sync`, a browser for
  Playwright) may need the network once; running the gates never does.
- **Real git, real files.** git runs as the real CLI against temporary repositories, and files are real files
  in temporary folders. Neither is faked.
- **Parallel worktrees.** `execute-issues` runs the issues of a wave in parallel git worktrees, so every
  test must pass while another copy of the suite runs at the same time:
  - temporary folders only (`tmp_path`);
  - port 0 for any server;
  - nothing written to the real home folder, to `~/.praxora`, to the real projects folder or to the user's
    git configuration. The `isolated_home` fixture enforces this for every test.
- **Tests ship with the code.** Every code issue adds or extends tests. A contract change updates its test in
  the same commit (ARCHITECTURE.md §Contracts).
- **No skipped tests.** A test that cannot run is removed or fixed, not skipped. An expected failure is a
  bug, not an `xfail`; pytest runs with `xfail_strict = true` and `--strict-markers`.
- **A test that fails without a code change is a bug.** It is fixed or removed in the next commit, like a
  skipped test; no plugin reruns failing tests. The usual causes are a shared port, a shared folder, a wait
  without a condition and the real clock, and the fix removes the cause.
- **Size, not speed.** A test checks behaviour at a size, never how long something takes. The size is the
  smallest that shows the behaviour, usually a limit of CONTRACTS.md plus one. Speed is the owner's
  observation, written as a bug in the release's bug log when it is a problem.
- **Not in the gates:**
  - a test against the real Agent SDK, even one marked and deselected by default: it is a skipped test under
    another name (recording a session is a separate command, §What is faked);
  - a timing assertion;
  - a screenshot of the page compared with an earlier screenshot of itself: the page is compared only with the
    design handoff's screenshots (§The design checks);
  - a coverage percentage: the test plan maps every DoD item and Tests line to a test, and `test-audit` checks
    it;
  - a test of the model's answers. Praxora's tests stop at the SDK's boundary: the session options, the
    environment, the messages in and out, the permission callback, and how the page renders what comes back.

## The layers

| Layer | What it covers | How it runs | From |
|---|---|---|---|
| Unit | The pure logic, on plain data: path resolution, the clone URL check, ignore rules, the git output parsers, the change set, the chat message mapping, the permission round-trip, the fuzzy file search, document grouping, decision records, the roadmap parser, the run state | A function call; no server, no browser | v0.5 |
| Contract | The seams of ARCHITECTURE.md §Contracts: each route's and socket message's shape against its example in CONTRACTS.md, the launch token rule, the access table (`access.toml` = ACCESS.md = the real routes), the file formats, the pipeline configuration (v0.2), the fake SDK client against the real one (v0.6) | The server in-process (FastAPI's `TestClient`); a file read against its format | v0.2 |
| Integration | The server against a temporary git repository and a temporary projects folder: a route end to end, the file index and the change set, the terminals, the chat over the fake SDK client | `TestClient`, or uvicorn on port 0 where a real socket or process matters (`app/main.py`, the terminals) | v0.5 |
| Page | The page in a real browser: every screen and state renders without an error; what the page does on a click; every control reachable with the keyboard and named (v0.5); what it must never do: raw HTML from data, a request outside its own files or the server; the look against the design handoff (§The design checks) | Playwright (pytest-playwright) in the installed Chrome; the static page from the file now, the page served on port 0 from v0.5 | v0.2 |
| Owner | What needs the running application, a real Claude session or Stoa, and the look where a measure cannot judge it: the design report's screens next to the handoff (§The design checks) | The owner, in Dev with a project of the owner's choice open (§The owner's checks and the trial) | v0.1 |

The tracking code (`tracking/`) is tested in the same layers: unit tests for the decision log (v0.3) and
for the event schema, the redaction and the reducer (v0.4), and integration tests for the hooks and the
dashboard (v0.4).

**Replay** (decided 2026-12-07, D-044). A state built from a log or a stream is built the same way every time, so
its tests give it the same input twice and compare the two results:
- the decision log (v0.3): `.praxora/decisions.jsonl` read twice gives the same records, and `DECISIONS.md`
  generated twice is the same file;
- the run monitor's reducer (v0.4): a run's `events.jsonl` reduced twice, or again from its first line after a
  restart, gives the same run state;
- the chat's replay (v0.6): a page that reconnects twice gets the same messages and the same pending requests,
  none of them twice.

## What is faked

- **The Agent SDK** (from v0.6): a fake client, `tests/fakes/sdk.py`, with the same methods as
  `ClaudeSDKClient` that the chat uses: `connect`, `query`, `receive_response`, `interrupt`,
  `set_permission_mode`, `set_model` and the rest. It replays a script of messages (`system/init` with
  `apiKeySource`, partial messages, tool uses, results) and calls the permission callback where the script
  says. The server takes the client factory as a parameter, so a test passes the fake one.
  - **The permission step** (v0.7). A script's `permission` step calls the options' `can_use_tool` with the
    call's tool and input and a `ToolPermissionContext` holding its `tool_use_id`, its `agent_id` and its
    suggestions, read from the CLI's form with the SDK's own `PermissionUpdate.from_dict`. It runs in a task of
    its own, as the SDK runs it, and the turn waits for its result unless the step says not to (two calls
    waiting at once; `answered` waits later). It first passes the hold point `permission:<tool_use_id>`. The
    result is checked as the SDK checks it, a denied call's `tool_result` is the denial's message with
    `is_error`, as the CLI sends it, and every call is recorded with its result: `fake.permissions()`. Every
    mode the server sets is recorded too: `fake.modes()`. `{cwd}` in a script is the session's working
    directory, so a script names the test project's files.
  - **The tool scripts** (v0.7): `tool_calls` (a Read and a Bash call with results, asked about by no
    callback), `edit_permission` (an Edit and a Write that wait for approval), `bash_rules` (a Bash call with
    a rule suggested for the session, for `.claude/settings.local.json` and for the shared settings, which is
    not offered), `subagents` (two Agent calls whose subagents make calls, two of them waiting for approval at
    once) and `outside_paths` (an Edit and Writes whose path leaves the project, for the path rule of the
    diff).
  - **Kept equal to the real client.** The fake builds its messages from the SDK's own message and
    content-block classes, imported from `claude_agent_sdk`, so a renamed field fails when a script is
    loaded. `tests/contract/test_sdk_fake.py` compares the fake's public methods and their signatures with the
    installed `ClaudeSDKClient` (`inspect.signature`). Importing the SDK's classes is allowed; no test
    constructs or connects the real client, or starts the CLI.
  - **An SDK upgrade** is its own commit: it updates `uv.lock`, records the scripts again and fixes the fake.
  - **Scripts are data:** `tests/fakes/scripts/<name>.json`, loaded by name through the `fake_sdk` fixture,
    never Python inside a test.
  - **The failure scripts.** Each one has a test that the page gets a defined message and the session is
    left in a defined state:

    | Script | What the fake plays | From |
    |---|---|---|
    | `stream_cut` | The stream stops in the middle of a turn, with no `turn_end` and no result message | v0.6 |
    | `raises_mid_turn` | The client raises during `receive_response`, after some deltas | v0.6 |
    | `connect_fails` | `connect` raises | v0.6 |
    | `connect_held` | `connect` waits at a hold point, as a slow start of Claude Code does | v0.6 |
    | `no_init` | `connect` succeeds, but `system/init` never arrives | v0.6 |
    | `api_key` | `system/init` reports an `apiKeySource` other than `none` | v0.6 |
    | `limit_mid_turn` | The usage limit is reached in the middle of a turn | v0.6 |
    | `odd_tool_input` | A tool call whose input the page cannot show in short form: empty, very long, not JSON-like | v0.7 |
    | `stop_while_pending` | The owner stops the turn while a tool call or a permission request is pending | v0.11 |

  - **Recorded scripts** (from v0.7). The recording command, `uv run python -m tests.fakes.record <name>
    --prompt <text>` (`tests/fakes/record.py`), run by the owner and never by a gate, copies the small sample
    project kept for it (`tests/fakes/sample/`, never Stoa, so no project's content enters this repository) to
    a temporary folder outside any repository and runs one real session there, with the server's own session
    options but the copy's own setting sources only (`project` and `local`: the owner's user settings, whose
    allow rules would decide which calls are asked, do not load), on the subscription: the environment
    cleared of `ANTHROPIC_*` and `CLAUDE_CODE_USE_*`, the
    settings files checked, and nothing written unless `system/init` reports `apiKeySource == "none"`. The
    owner answers each tool-approval call in the terminal. It writes `tests/fakes/scripts/recorded/<name>.json`
    in the fake's script format: each SDK message the fake can play as a step (a subagent's with its
    `parent`), each tool-approval call as a `permission` step with the owner's answer under `answer`, in the
    shape of a `permission_response`, and the prompt as the script's `prompt`; the session id is dropped, and
    the absolute paths of the copy, the temporary folder and the home folder are replaced by `{cwd}`, `{tmp}`
    and `{home}`. What the replacement cannot catch stops it: when the script holds the owner's login name,
    home folder's name, host name, git user name or e-mail, or an environment value that looks private, the
    command names what it found and where, and writes nothing. A test loads it by name, `recorded/<name>`,
    through `fake_sdk`. The command takes the client
    factory as a parameter, so `tests/contract/test_sdk_fake.py` drives it with the fake client; no test runs
    it with the real one. The owner reads the file before it is committed. The scripts are recorded again on
    each SDK upgrade.
  - **Regressions from real use** (from v0.7). When a chat failure seen in daily use is written as a
    bug (`vA.B-bugs.md`), its fix adds the session's messages as a script and a test that replays it.
- **GitHub** (from v0.5): a local bare repository stands in for the clone source. The test's own git
  configuration (inside `isolated_home`) maps `https://github.com/` to it with `url.<path>.insteadOf`, so
  the clone route sees a real GitHub URL, the URL check runs as it does for the owner, and git clones from
  the local repository.
- **The clock:** code that needs the time takes it from a parameter (`now: Callable[[], datetime]`), and a
  test passes a fixed clock. No test sleeps to wait for something; it waits for the condition with a
  timeout.
- **Never faked:** the git CLI, the file system, the PTY (v0.10) and the browser.

## The shared fixtures

In `tests/conftest.py` (v0.2):

| Fixture | Gives |
|---|---|
| `isolated_home` (autouse) | `HOME` and git's global configuration (`GIT_CONFIG_GLOBAL`) in an empty temporary folder; `GIT_CONFIG_NOSYSTEM=1`; git's location variables (`GIT_DIR`, `GIT_INDEX_FILE` and the rest of `GIT_LOCATION`, which git exports to its hooks) cleared, and `run_git` drops them too; the run monitor's runs folder (`PRAXORA_RUNS_DIR`, v0.4) in another temporary folder, so no test, and no hook or command a test runs, writes `tracking/runs/`. Every test runs inside it. |
| `git` | `git(cwd, *args) → stdout`: git with an argument list and a fixed test identity; on a non-zero exit raises `GitError`, a `CalledProcessError` whose message holds the folder and git's own error output. Also importable as `tests.conftest.run_git`. |
| `git_repo` | A `GitRepo` with `path`, `main_sha`, `branch`, `branch_sha` and `tag`: a commit on `main`, the branch `feature` one commit ahead, the annotated tag `v0.1.0`, a clean working tree. |
| `projects_dir` | A factory: `projects_dir(repos=("stoa",), plain=(), worktrees=None, detached=())` makes a temporary projects folder with one git repository per name in `repos` and a plain folder per name in `plain`, and returns its path; each `name: repository` of `worktrees` is a linked worktree of that repository in the folder, on a new branch `name` (v0.5), and each name in `detached`, a repository or a worktree, is left on a detached HEAD (v0.5). |
| `runs_dir` (v0.4) | The test's temporary runs folder, the one `isolated_home` set. |
| `run_log` (v0.4) | A run in `runs_dir`: `start()` begins it with `run.start`, `emit(type, scope, status, *, emitter, **data)` appends one event through the emitter on a clock that moves thirty seconds at each event, `raw(text)` appends a line as it is; `run_log(name)` copies the golden run `name` and makes it the active run. Its class, `RunLog`, and the golden runs' helpers are in `tests/tracking/conftest.py`; the tracking and the page tests (the dashboard's) use it. |
| `server` (v0.5) | A `Server`: the application of one launch (`create_app`) for the projects folder `tmp_path / "projects"` and the isolated home, called in the process, with `app`, `token` (`TEST_TOKEN`), `port` (`TEST_PORT`), `home`, `projects_dir` and `url`; `client`, a `TestClient` that sends the token, and `bare`, one that sends none, both with `Host: 127.0.0.1:<port>`; `auth()` the token's header; `open(name, confirm=False)` posts `/api/projects/open`; `routes()` every `/api/*` route as `(method, path)`, a path parameter filled with `x`, so a contract test covers the routes of later phases. |
| `live_server` (v0.5) | A `LiveServer`: the same application served on `127.0.0.1` at a port the system chose, in a thread, with a new token: `url`, `port`, `token`, `link` (the address the window opens), `home`, `projects_dir`, `auth()`. `hold(route)` keeps a route's answers until `release(route=None)` passes them on, or `refuse(route=None)` answers them with an error so they never reach the server (v0.5, PRAX-020); `fail(route, status=500, code="internal", message="failed by the test")` answers a route with the error body until `heal(route=None)` (a route is `PATH` or `METHOD PATH`); `control.alias(real, shown)` writes `shown` in place of `real` in every `/api/` answer until `control.unalias()` (PRAX-020); `stop()` takes the server down and `start()` brings it back on the same port with the same token. From v0.6 (PRAX-023) `hold("WS /ws/chat")` holds the chat socket's handshake (refused: the handshake fails), `drop_chat(code=1011)` closes the open chat socket from the server's side while the server keeps running, and `fake` is the test's `FakeSDK` when it uses `fake_sdk`. The page tests and the window tests use it; `tests.conftest.serve(home, projects, fake=None)` makes one outside a test (the design report). |
| `github_remote` (v0.5) | A `GitHubRemote`: GitHub replaced by bare repositories in a temporary folder, through `url.<base>/.insteadOf` for both `https://github.com/` and `git@github.com:` in the isolated global git configuration, so a clone of a GitHub URL needs no network. It holds `praxora-tests/sample` (`README.md` and `src/app.py` on `main`): `https` and `ssh` are its two URLs, `owner`, `name` and `path` (the bare repository); `missing` is the HTTPS URL of a repository that does not exist; `add(name, *, owner=None, files=None)` adds another repository and returns its HTTPS URL. |
| `hostile_repo` (v0.5) | A `HostileRepo`: a git repository in the projects folder whose folder name, file name, file content, `README.md`, commit message, author, branch and annotated tag hold the hostile strings of `tests/hostile.py`, where git and the file system accept the characters (git strips `<`, `>` and the quotes at the ends of an author name), with `path`, `projects_dir`, `name`, `branch`, `tag`, `commit` and `author`. |
| `slow_clone` (v0.5) | A `SlowClone`: the server's clone runs a stand-in for `git clone` (a Python script, no git and no network) that makes its folder and `.git`, writes its PID, and waits until the test lets it fail with git's exit code 128, 30 s at most: `wait()` returns the PID once it has started, `release()` lets it fail. A test lists, opens or closes the window while a clone runs (code review v0.5 #1, #2). |
| `fake_sdk` (v0.6; v0.7) | A `FakeSDK`, the fake client's factory (§What is faked): `script(name, …)` the scripts of the next clients, `hold(point)`, `release(point)` and `wait(point)` for a script's hold points, and what the clients recorded: `clients`, `queries`, `options`, `env`; from v0.7 `permissions()`, every call of the tool-approval callback with its context and result (`None` while it waits), and `modes()`, every permission mode set. `server` and `live_server` take its factory when the test uses it; without it their factory refuses to make a client, so no test starts the real `claude` CLI. |

In `tests/tracking/conftest.py` (v0.3), for the tracking tests:

| Fixture | Gives |
|---|---|
| `decision_log` (v0.3) | The decision log of a temporary project (`.praxora/`, `specification/`), on a fixed clock. |

The golden runs, `tests/tracking/golden/runs/<name>/` (v0.4), are data: a recorded `events.jsonl` and the
`state.json` it reduces to four hours after the run started. `uv run python -m tests.tracking.golden` names
each state that differs, and `--write` writes it again, only when the reducer's output is meant to change.
They are `sequential`, `waves`, `aborted`, `resumed`, `quarantine` and `hostile`: the `waves` run with HTML in
an issue title, a finding title, a question and a failure's reason, which the dashboard's page shows as text.

In `tests/page/conftest.py` (v0.2):

| Fixture | Gives |
|---|---|
| `browser_type_launch_args` | The installed Chrome (`channel="chrome"`) when it exists, else Playwright's Chromium; `--browser-channel` overrides it. |
| `open_page` | `open_page(query) → Loaded`: loads `app/web/index.html?<query>` and waits for the window. `Loaded` holds `page`, `errors` (console errors and uncaught page errors) and `outside_requests` (every request, and every WebSocket, for anything outside `app/web/`). From v0.5 it opens the page from the server. |
| `design_state` (v0.5) | A `DesignState` over `live_server`, `open_page`, `github_remote` (so a clone that reached git would never reach the network) and `fake_sdk` (so the chat starts no `claude` CLI): `load(state, query)` puts the server into a state of `tests/design/states.py` (`""` for none: no projects folder, no project open), loads the page with `query` and takes the state's steps on it (the clone it asks for), and returns the `Loaded`; `apply(state)` only puts the server into it. The states hold the mocks' sample data: the listed repositories and their branches (`list`), `empty`, `missing`, each clone error (`err-url`, `err-exists`, `err-git`), a clone held while git clones (`cloning`), the list held (`loading`) or failing (`error`), and Stoa open on `main` (`open`); from v0.6 the chat of Stoa on `main`, over `fake_sdk`: a new session (`chat-empty`), its socket held (`chat-loading`), and a session that cannot start (`chat-error`, the script `no_cli` and a prompt the page sends); from v0.7 (PRAX-026) the mocks' conversation, played by the fake's `design_*` scripts and answered by the page's own steps (`State.steps`: a message sent, a button clicked, a condition waited for): a turn running with its Bash call allowed by a rule and two subagents at work (`chat-running`), two prompts waiting, one inside an Agent card (`chat-permission`), the turn ended (`chat-ended`), and the mode menu (`chat-mode`) with the confirmation of Bypass permissions over it (`chat-bypass`); the answers name the mocks' projects folder `/Users/ada/Projects`. `tests/design/screens.py` maps each screen of the project list and the window to its state (the chat's v0.7 states in `CHAT_STATES`, whose screens keep their sample query until the later phase `CHAT_LATER` names), and `tests.design.report` renders them through the same code. At the end a held clone is refused, never run. |

**Adding a fixture:**
- A fixture used by one test file stays in that file.
- A fixture used by several files of one folder goes into that folder's `conftest.py`.
- A fixture used across folders goes into `tests/conftest.py`.

A shared fixture is added to the tables above in the same commit.

## Where tests live and how they are named

```text
tests/
  conftest.py               # the shared fixtures
  test_fixtures.py          # the shared fixtures themselves
  hostile.py                # the hostile strings the page tests render (v0.5)
  server/test_<module>.py   # unit and integration tests of app/server/<module>.py (v0.5 on)
  contract/test_<contract>.py   # one file per contract of ARCHITECTURE.md §Contracts (v0.2 on:
                            # test_pipeline_config.py)
  design/                   # the design checks' code and data: the screen map, the drift baselines, the report
  page/
    conftest.py             # the page fixtures
    test_static_page.py     # every screen and state renders; nothing remote (v0.2)
    test_design.py          # the handoff's tokens, sheet, fonts, icons and sizes (§The design checks)
    test_design_drift.py    # each screen against its handoff screenshot (§The design checks)
    test_<panel>.py         # one panel's behaviour (v0.5 on)
  tracking/test_<module>.py # the decision log (v0.3), the run monitor (v0.4)
  fakes/                    # the fakes: sdk.py and scripts/<name>.json (v0.6)
  test_main.py              # app/main.py: the one process, the window, the shutdown (v0.5)
  test_project_hooks.py     # .claude/hooks/project_hooks.py: the kept paths refused, the lint handed back
```

- Test names say the behaviour, not the function: `test_a_url_that_is_not_githubs_is_refused`, not
  `test_check_url_2`.
- `tests/` is a package, so a test imports a helper as `from tests.conftest import run_git`.

## The gates

| Gate | Command | When |
|---|---|---|
| Lint | `uv run ruff check .` | any Python change |
| Tests | `uv run pytest` | any change; it includes the page tests |

- One test: `uv run pytest tests/test_fixtures.py::test_git_repo_has_its_commit_branch_and_tag`.
- Without the page tests, for a quick run while working: `uv run pytest --ignore=tests/page`. The gate is
  always the full run.
- **Ruff** checks `E F W I B UP` at line length 110; `app`, `tests` and `tracking` are first-party.
- **The design report** (not a gate): `uv run python -m tests.design.report` (§The design checks).
- **The browser:** on the owner's Mac the page tests use the installed Google Chrome. Where Chrome is not
  installed, run `uv run playwright install chromium` once.
- **CI:** none in the prototype; the gates run locally, and `execute-issues` reruns them on every merged
  result.

## How the page is tested

- **Playwright, inside `uv run pytest`** (decided by the owner on 2026-12-05, D-022). The page tests check
  behaviour; the design checks (§The design checks) check the look against the handoff:
  - every screen and state renders without a console error or a page error;
  - a click does what UX.md says;
  - the page never puts data into the DOM as HTML;
  - the page never loads anything from outside its own files or the server.
- **The static page** (v0.1–v0.4) is opened from the file; `test_static_page.py` loads every state of
  every panel, every docked layout and the window switches. The panels' states come from the page itself
  (`PX.panels[id].states`), so a new state is tested without changing the test.
- **From v0.5** the same fixtures open the page from the server on port 0, with the token in the URL
  fragment. A panel's behaviour gets its own `test_<panel>.py`.
- **The v0.1 review's findings** that v0.5 fixes are tested in this layer:
  - typed text, focus and scroll positions survive a repaint (finding 1);
  - `h()` refuses a string handler and an unsafe URL (finding 2);
  - the page has no inline script under the server's CSP (finding 3).
- **Hostile content** (from v0.5; each panel in its own phase). One set of strings, `tests/hostile.py`, written
  to break the rule that data is never rendered as HTML, served through `hostile_repo` and, from v0.6, through
  the fake SDK:
  - a project, folder and file name with `<img src=x onerror=alert(1)>`;
  - file content and a diff with `<script>` and `</textarea>`;
  - Markdown with raw HTML, a `javascript:` link and an image with an `onerror` attribute;
  - a commit message, an author name, a branch name and a tag name with HTML;
  - an agent reply, a tool input and a tool result with HTML (v0.6, v0.7); from v0.7 a tool's name, a
    suggested rule and the owner's denial note with HTML too (the fake's `hostile_tools`);
  - terminal output with escape sequences that set the window title or write a link (v0.10).

  Each panel's page test renders them and checks that no element was created from them, no dialog opened and
  no request left the page and the server.
- **Keyboard and names** (from v0.5; each panel in its own phase, decided 2026-12-07, D-045). Over every state of the
  panel, each control (a button, a link, a field, anything the owner clicks) is reachable with Tab, being a
  native control or having `tabindex="0"`, and has a name: its text, `aria-label`, or a `<label>`. A control
  shown only as an icon needs `aria-label`. The order of focus and whether focus can be seen are the owner's
  check in the trial: a test cannot judge them.
- **The look** — colours, spacing, type against the design handoff — is checked by §The design checks, and
  the owner looks at the design report where a number cannot say whether a difference matters.

## The design checks

Decided by the owner on 2026-12-06 (D-028): the page is built to the design handoff in `specification/design/`, and
the gates measure how far it is from it. There is no skill of its own: `test-plan`, `test-audit`,
`review-and-fix-issues` and `owner-trial` apply these rules (`.claude/pipeline/guide.md`). The code and the
data are in `tests/design/`; the tests are `tests/page/test_design.py` and `tests/page/test_design_drift.py`.

| # | Check | Fails when | Test |
|---|---|---|---|
| 1 | The tokens | `app/web/tokens.css` is not byte for byte each handoff's `praxora-tokens.css` | `test_design.py` |
| 2 | The base sheet | The vendored Nocturne differs from the handoffs' sheet other than by its first-line note and the removed Google Fonts import | `test_design.py` |
| 3 | Colours | The page's CSS or JavaScript (outside `tokens.css` and `vendor/`) writes a colour instead of a token: a hex value, a colour function with numbers, or a named colour on a colour property | `test_design.py` |
| 4 | Fonts | A font other than Inter and JetBrains Mono is declared; in any state, an element with text, or a text field, is set in another font; a font file fails to load | `test_design.py` |
| 5 | Icons | In any state, an icon has no glyph in the vendored Phosphor | `test_design.py` |
| 6 | Sizes | A size the handoff's README gives differs on the page: the header, the toolbar, the reconnect banner, the rail and its items, the side columns, the docks, the dialogs, the compact layout below 760px. Each row cites its README line, and the test checks that the line holds the number | `test_design.py` |
| 7 | The drift | A screen's drift is more than the tolerance above or below its baseline | `test_design_drift.py` |

Each check has a test that plants the fault it looks for (a colour literal, another font, an icon name Phosphor
does not have, a header 4px taller), so a clean result means something.

**The drift.**
- **The screens.** `tests/design/screens.py` maps every screenshot of every handoff, in both themes, to the
  state of the page that shows the same screen, or lists it as not compared with the reason (the first
  handoff's open queue, superseded by the second's; the token sheet). A handoff added to `specification/design/`
  fails `test_every_screenshot_is_mapped` until its screenshots are mapped.
- **The measure.** The page is rendered at 1440×872: the screenshots' 1440×900 less the window's title bar
  (28px), which every screenshot carries above the header. Animations are stopped and the static page's
  switcher is hidden. The comparison runs in the browser, on a blank page, from the two PNGs: no image library
  and no request. A pixel differs when one colour channel differs by more than 40 of 255; the drift is the
  percentage of differing pixels, to two decimals. The 202 screens take about 30 seconds.
- **Never zero.** The drift holds the sample data, the anti-aliasing of small text (the handoff was rendered
  with other copies of the fonts) and what the page has beyond the handoff (the Pipeline and Spec rail entries
  on the first handoff's screens, the theme button). The baseline records it per screen, and the test catches
  a change from it. Measured on 2026-12-06: from 0.06% (a loading state) to 9.06% (Spec's comparison); a
  header 4px taller adds 0.8 to 4.5 points to a screen; two runs give the same numbers, and turning the GPU
  off moves them by 0.04 at most.
- **The baselines,** `tests/design/drift.json`: the `threshold` (40), the `tolerance` (0.5 points), each
  screen's `recorded` (its first measurement) and `baseline`, and `raised`.
- **The ratchet.**
  - **Above** the baseline by more than the tolerance: the page moved away from the design. Fix the page.
    If the change is wanted, the owner decides it: a record in the decision log, then `--only <screen>
    --raise D-###`, which keeps the decision's id in `raised`. A baseline above its recorded value with no
    raise fails `test_a_baseline_is_raised_only_by_a_recorded_decision`.
  - **Below** it by more than the tolerance: the page came closer. `--lower` lowers the baseline, in the same
    commit, so the page cannot drift back.
  - **A new screen** (a new handoff, a newly mapped state): `--record`.
- **The report,** `uv run python -m tests.design.report [--only TEXT] [--theme dark|light]`, writes an HTML
  page into a new temporary folder and prints its path: each screen's handoff screenshot, the page, the
  differing pixels in red, the drift and the baseline, highest first. The same command lowers, records and
  raises baselines.
- **The owner's eye.** The drift says how much differs, not whether it matters. The owner's trial of a phase
  that changes the page includes the report: the owner looks at its highest screens next to the handoff.

**From v0.5,** when the server serves the page:
- the design checks run on the page opened from the server on port 0, like every page test;
- a panel connected to the server takes its states from the server's test data, not from the page: the phase
  that connects it writes the fixtures that put the server into the state of each of its handoff screens (a
  projects folder, a repository, a fake SDK script, a decision log), with the mocks' sample data, and maps them
  in `tests/design/screens.py`; `test-plan` lists them;
- a panel not connected yet keeps the static page's sample data, and its query, until its phase;
- the drift on the served page stays within its baselines (the DoD of v0.5).

**Another project** (v0.20): `spec-from-concept` gives the first phase of a project's roadmap, its static page,
the same checks against the project's own handoff.

## The owner's checks and the trial

The ROADMAP DoD items marked **Manual (owner)** need the running application, a real Claude session, Stoa
or the owner's eye. Claude may run read-only checks from the terminal: a file present, a port or process
left behind, `git worktree list`. Everything in the window, in a live Claude session or on Stoa is done or
confirmed by the owner, and recorded as `confirmed`, `failed` or `waived`, never as passed by Claude.

**Nothing left behind.** Before the owner starts the build, Claude records the running `praxora` and `claude`
processes and the listening ports (`pgrep -fl`, `lsof -nP -iTCP -sTCP:LISTEN`); after the window closes it
checks, read-only, that no new one is left. The `claude` processes of the session running the trial are in the
first list, so only a new one counts. The result goes into the trial's Left behind line.

| Phases | Where the owner tries the build |
|---|---|
| v0.1 | The static page, opened from the file in a browser, next to the handoff. |
| v0.2–v0.4 | No application to try: the owner checks TESTING.md and the testing skills (v0.2), the decision log (v0.3) and the run monitor's dashboard (v0.4). |
| v0.5–v0.16 | Dev (`uv run praxora`) with a project of the owner's choice open. |
| v0.17 | Dev with this repository open, on its own pipeline runs. |
| v0.18 | Dev with a project of the owner's choice open. |
| v0.19 | Dev with this repository open: `design-options` writes v1's first phase in full. |
| v0.20 | Dev with a project that holds only its concept. |

**The trial** (from v0.5), run by `owner-trial`. The pipeline's skills run from the root of the project being
built, so the build tried is this repository at the commit `owner-trial` names (D-075):
1. `owner-trial vA.B` gives the owner the checklist, the commit and how to start the build.
2. The owner starts Dev from this repository, opens the project they choose, and runs the checks.
3. `owner-trial` records each answer, and what the read-only checks after the trial found.

The pipeline makes no trial branch or worktree of another project; what the owner opens in Dev is theirs.

**A phase that changes the page** (v0.1, and from v0.5 each phase that connects a panel): the owner's
checklist includes the design report (§The design checks), and the owner looks at its highest screens next to
the handoff.

A check that fails is fixed on Praxora's branch (`fix(<area>): … (owner trial, PRAX-###)`) and asked again.
Its **failure record** goes into the Owner trial section with the fields of a bug of the bug log (ARCHITECTURE.md
§Testing and CI): what was expected, what happened, the steps that reproduce it, the cause, the fix and the
test that now covers it. `execute-issues` writes the same record for a failed fork or a red gate after a merge,
in the execution report. Stable is never touched by a trial.

## The per-phase testing document

Each phase has one testing document, `specification/implementation/vA.B-testing.md`, from v0.3 on. It has
three sections, each written by one skill at its point in the pipeline (ARCHITECTURE.md §Delivery pipeline):

| Section | Skill | When |
|---|---|---|
| Test plan | `test-plan vA.B` | before `generate-issues`, which gives each issue its tests from the plan |
| Owner trial | `owner-trial vA.B` | the owner's trial, after the last wave of `execute-issues` |
| Audit | `test-audit vA.B` | after the trial, before `review-and-fix-issues`, which takes it as an input |

A skill writes only its own section, and leaves the others as they are.

The document's structure:

```markdown
# vA.B — Testing

Phase **vA.B — {title}**. The strategy is [TESTING.md](../TESTING.md).

## Test plan

_Written by `test-plan` on {date}._

| # | Source | Item | Layer | Test | Fixtures |
|---|--------|------|-------|------|----------|
| 1 | DoD | A request without the token is refused | contract | `tests/contract/test_token.py::test_a_request_without_the_token_is_refused` | `server` |
| 2 | Tests | The clone into a missing projects folder creates it | integration | `tests/server/test_projects.py::test_a_clone_creates_a_missing_projects_folder` | `projects_dir`, `github_remote` |
| 3 | DoD (Manual) | The window opens on the project list | owner | trial check 1 | — |

**New fixtures:** {name: what it gives, which conftest} or none.

**Owner checks:** {numbered list, the trial's checklist}.

## Owner trial

_Written by `owner-trial` on {date}._

- **Build:** {project} at {commit}. **Tried with:** {what the owner tried it with, in their words}.

| # | Check | Result | Note |
|---|-------|--------|------|
| 1 | The window opens on the project list | confirmed | |
| 2 | Closing the window stops the server | confirmed | failed first (F1), fixed in a1b2c3d |

**Failures:** none, or one record per failed check:

### F1: The server keeps running after the window closes
- **Found:** {date}; trial check 2
- **Expected:** closing the window stops the server, the session and the terminals
- **Actual:** the port stayed open; the owner saw `praxora` in the process list
- **Steps:** start Dev, open a project, close the window, run `lsof -nP -iTCP -sTCP:LISTEN`
- **Cause:** {the root cause, checked against the code}
- **Fix:** a1b2c3d
- **Test:** `tests/test_main.py::test_closing_the_window_stops_the_server`

- **Left behind:** no process or port (or what the read-only checks after the trial found).

## Audit

_Written by `test-audit` on {date}._

| Check | Result | Detail |
|-------|--------|--------|
| Every DoD item and Tests line has a test or an owner check | ✓ | |
| Every planned test exists and passes | ✓ | |
| Every contract the phase touched is pinned by a test | ✓ | |
| No test touches the network or a real Agent SDK | ✓ | |
| No skipped or xfailed test | ✓ | |
| Every page rule of TESTING.md has a test | ✓ | |
| The design checks pass; every baseline raised in the phase names an owner decision | ✓ | |
| Every owner check is confirmed or waived | ✓ | |

**Findings:**

| # | Severity | Finding | Recommendation |
|---|----------|---------|----------------|
| 1 | 🟠 MEDIUM | … | FIX NOW / DEFER → {home} |
```

- **Item ids:** the plan's rows are numbered once and never renumbered. A row added later takes the next
  number.
- **Severities** are the review's: 🔴 HIGH, 🟠 MEDIUM, 🟡 LOW. The review copies each finding into its own
  ranked table.
