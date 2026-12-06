# Testing — Praxora

How every phase is tested (decided 2026-12-05, v0.2): the test layers, what is faked, the shared fixtures,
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
  - a screenshot comparison (§How the page is tested);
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
| Page | The page in a real browser: every screen and state renders without an error; what the page does on a click; what it must never do: raw HTML from data, a request outside its own files or the server | Playwright (pytest-playwright) in the installed Chrome; the static page from the file now, the page served on port 0 from v0.5 | v0.2 |
| Owner | What needs the running application, a real Claude session or Stoa, and the page's look against the design handoff | The owner, on a Stoa trial branch (§The owner's checks and the trial) | v0.1 |

The tracking code (`tracking/`) is tested in the same layers: unit tests for the decision log (v0.3) and
for the event schema, the redaction and the reducer (v0.4), and integration tests for the hooks and the
dashboard (v0.4).

## What is faked

- **The Agent SDK** (from v0.6): a fake client, `tests/fakes/sdk.py`, with the same methods as
  `ClaudeSDKClient` that the chat uses: `connect`, `query`, `receive_response`, `interrupt`,
  `set_permission_mode`, `set_model` and the rest. It replays a script of messages (`system/init` with
  `apiKeySource`, partial messages, tool uses, results) and calls the permission callback where the script
  says. The server takes the client factory as a parameter, so a test passes the fake one.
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
    | `no_init` | `connect` succeeds, but `system/init` never arrives | v0.6 |
    | `api_key` | `system/init` reports an `apiKeySource` other than `none` | v0.6 |
    | `limit_mid_turn` | The usage limit is reached in the middle of a turn | v0.6 |
    | `odd_tool_input` | A tool call whose input the page cannot show in short form: empty, very long, not JSON-like | v0.7 |
    | `stop_while_pending` | The owner stops the turn while a tool call or a permission request is pending | v0.11 |

  - **Recorded scripts** (from v0.7). A recording command, run by the owner and never by a gate, starts a
    real session on a small sample project kept for it (never Stoa, so no project's content enters this
    repository) and writes the SDK messages it receives to a script file, with absolute paths replaced by a
    placeholder and the session id dropped. The owner reads the file before it is committed. The scripts are
    recorded again on each SDK upgrade.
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
| `isolated_home` (autouse) | `HOME` and git's global configuration (`GIT_CONFIG_GLOBAL`) in an empty temporary folder; `GIT_CONFIG_NOSYSTEM=1`; git's location variables (`GIT_DIR`, `GIT_INDEX_FILE` and the rest of `GIT_LOCATION`, which git exports to its hooks) cleared, and `run_git` drops them too. Every test runs inside it. |
| `git` | `git(cwd, *args) → stdout`: git with an argument list and a fixed test identity; on a non-zero exit raises `GitError`, a `CalledProcessError` whose message holds the folder and git's own error output. Also importable as `tests.conftest.run_git`. |
| `git_repo` | A `GitRepo` with `path`, `main_sha`, `branch`, `branch_sha` and `tag`: a commit on `main`, the branch `feature` one commit ahead, the annotated tag `v0.1.0`, a clean working tree. |
| `projects_dir` | A factory: `projects_dir(repos=("stoa",), plain=())` makes a temporary projects folder with one git repository per name in `repos` and a plain folder per name in `plain`, and returns its path. |

In `tests/page/conftest.py` (v0.2):

| Fixture | Gives |
|---|---|
| `browser_type_launch_args` | The installed Chrome (`channel="chrome"`) when it exists, else Playwright's Chromium; `--browser-channel` overrides it. |
| `open_page` | `open_page(query) → Loaded`: loads `app/web/index.html?<query>` and waits for the window. `Loaded` holds `page`, `errors` (console errors and uncaught page errors) and `outside_requests` (every request, and every WebSocket, for anything outside `app/web/`). From v0.5 it opens the page from the server. |

**Adding a fixture:**
- A fixture used by one test file stays in that file.
- A fixture used by several files of one folder goes into that folder's `conftest.py`.
- A fixture used across folders goes into `tests/conftest.py`.

A shared fixture is added to the tables above in the same commit. Planned fixtures, each added by its phase:
- `server` (v0.5): the app with a projects folder and a token, and a `TestClient` that sends the token;
- `github_remote` (v0.5): the bare repository and the `insteadOf` mapping;
- `hostile_repo` (v0.5): a git repository whose folder name, file names, file content, commit message,
  author, branch and tag hold the hostile strings of `tests/hostile.py` (§How the page is tested), where git
  and the file system accept the characters;
- `fake_sdk` (v0.6): the fake client, with a script loaded by name from `tests/fakes/scripts/`.

## Where tests live and how they are named

```text
tests/
  conftest.py               # the shared fixtures
  test_fixtures.py          # the shared fixtures themselves
  hostile.py                # the hostile strings the page tests render (v0.5)
  server/test_<module>.py   # unit and integration tests of app/server/<module>.py (v0.5 on)
  contract/test_<contract>.py   # one file per contract of ARCHITECTURE.md §Contracts (v0.2 on:
                            # test_pipeline_config.py)
  page/
    conftest.py             # the page fixtures
    test_static_page.py     # every screen and state renders; nothing remote (v0.2)
    test_<panel>.py         # one panel's behaviour (v0.5 on)
  tracking/test_<module>.py # the decision log (v0.3), the run monitor (v0.4)
  fakes/                    # the fakes: sdk.py and scripts/<name>.json (v0.6)
  test_main.py              # app/main.py: the one process, the window, the shutdown (v0.5)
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
- **The browser:** on the owner's Mac the page tests use the installed Google Chrome. Where Chrome is not
  installed, run `uv run playwright install chromium` once.
- **CI:** none in the prototype; the gates run locally, and `execute-issues` reruns them on every merged
  result.

## How the page is tested

- **Playwright, inside `uv run pytest`** (decided by the owner on 2026-12-05). The page tests check
  behaviour, not pixels:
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
  - an agent reply, a tool input and a tool result with HTML (v0.6, v0.7);
  - terminal output with escape sequences that set the window title or write a link (v0.10).

  Each panel's page test renders them and checks that no element was created from them, no dialog opened and
  no request left the page and the server.
- **The look** — colours, spacing, type against the design handoff — is the owner's check, not a test.
  There are no screenshot comparisons in the gates.

## The owner's checks and the trial

The ROADMAP DoD items marked **Manual (owner)** need the running application, a real Claude session, Stoa
or the owner's eye. Claude may run read-only checks from the terminal: a file present, a port or process
left behind, `git worktree list`. Everything in the window, in a live Claude session or on Stoa is done or
confirmed by the owner, and recorded as `confirmed`, `failed` or `waived`, never as passed by Claude.

**Nothing left behind.** Before the owner starts the build, Claude records the running `praxora` and `claude`
processes and the listening ports (`pgrep -fl`, `lsof -nP -iTCP -sTCP:LISTEN`); after the window closes it
checks, read-only, that no new one is left. The `claude` processes of the session running the trial are in the
first list, so only a new one counts. The result goes into the trial's Cleanup line.

| Phases | Where the owner tries the build |
|---|---|
| v0.1 | The static page, opened from the file in a browser, next to the handoff. |
| v0.2–v0.4 | No application to try: the owner checks TESTING.md and the testing skills (v0.2), the decision log (v0.3) and the run monitor's dashboard (v0.4). |
| v0.5–v0.16 | Dev (`uv run praxora`) on a Stoa trial branch. |
| v0.17 | Dev with this repository open, on its own pipeline runs. |
| v0.18 | Dev on a Stoa trial branch. |
| v0.19 | Dev with this repository open: `design-options` writes v1's first phase in full. |
| v0.20 | Dev on a Stoa trial branch made from the commit that holds only the concept (`owner-trial --base`). |

**The trial on Stoa** (v0.5–v0.16, v0.18, v0.20), run by `owner-trial`. The skill takes the trial project, its
branches, the projects folder and the phases from the `trial` section of `.claude/pipeline/config.yaml`, so it
tries a build on any project of the projects folder (`--project`); for Praxora the values are these:
1. Stoa is in the projects folder (`projects_dir` in `~/.praxora/config.toml`; on the owner's Mac,
   `~/development`).
2. `owner-trial vA.B` creates the branch `trial/vA.B` from Stoa's main branch, in a new worktree
   `<projects_dir>/stoa-trial-vA.B`.
3. The owner starts Dev from this repository, opens the trial worktree and runs the checks.
4. `owner-trial` records each answer.
5. `owner-trial` removes the worktree and deletes the branch. The branch is never merged or pushed, and
   Stoa's main branch is never checked out, committed to or reset.

A check that fails is fixed on Praxora's branch (`fix(<area>): … (owner trial, PRAX-###)`) and asked again.
Stable is never touched by a trial.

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

- **Build:** {project} at {commit}. **Trial project:** {trial project}, branch {trial branch} from
  {base branch} at {sha}, worktree {path}.

| # | Check | Result | Note |
|---|-------|--------|------|
| 1 | The window opens on the project list | confirmed | |

- **Cleanup:** worktree removed, branch deleted; {base branch} at {sha} before and after; no process or port
  left behind (or what was found).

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
