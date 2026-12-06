# Guidance for TESTING.md

Advice for the next revisions of [specification/TESTING.md](../specification/TESTING.md), written 2026-12-05
after TESTING.md was adopted in v0.2. TESTING.md stays the strategy; this file is not a source of truth. When
an item below is adopted, it goes into TESTING.md (and the summary in ARCHITECTURE.md §Testing and CI) in one
commit, and its row in §4 is marked with that commit or with the phase that took it.

The advice comes from one question: what a testing strategy must cover for a product that has an AI agent
write code and that is split into a client (the page) and a server.

## 1. What such a strategy covers, and where TESTING.md stands

| # | Topic | What the strategy must say | TESTING.md now |
|---|-------|----------------------------|----------------|
| 1 | Principles | What is automated and what the owner checks; no network and no paid call in a gate; what is never faked | Covered (§Principles, §What is faked) |
| 2 | Layers | Unit, contract, integration, page, owner: what each covers and how it runs | Covered (§The layers) |
| 3 | The model in tests | How the agent engine is replaced, how the replacement is kept equal to the real one, which failures it can play | Partly: the fake client is described; nothing keeps it equal to the real SDK; no list of failure scripts |
| 4 | Quality of generated code | How the agent's output is measured, outside the gates | Not Praxora's in v0 (§2); missing for the delivery pipeline (G11) |
| 5 | Security | Path rule, token, access table, API key, permission callback, rendering data as text | Mostly covered; missing: hostile-content fixtures (G5), the no-answer permission cases (G4) |
| 6 | Client and server | Contracts, streaming, reconnect, ordering, versions | Contracts covered; reconnect is in the v0.6, v0.7 and v0.10 Tests lines; missing: replay and live messages racing (G7), version checks for v6.1 (G10) |
| 7 | Size and resources | Large repositories, long sessions, processes and sockets left behind | Partly: terminals are killed on shutdown (v0.10 Tests); nothing on size (G8) or on the chat session's shutdown (G6) |
| 8 | Test data | Fixtures, sample projects, recorded sessions, regressions from real use | Fixtures covered; recorded sessions and regressions from real use missing (G3) |
| 9 | Owner checks | What needs a human, where it runs, how a result is recorded | Covered (§The owner's checks and the trial) |
| 10 | Gates and process | What runs on every change and before a release; DoD to test mapping; audit; unreliable tests | Covered, except a rule for a test that fails without a code change (G9) |

## 2. Two questions, kept apart

A product of this kind answers two different questions, and its tests must not mix them:

1. **Does the product work?** The server, the page, the protocol between them, git, the files and the
   permissions. The answer is deterministic, so it is checked by the gates on every change.
2. **How good is the code the model writes?** The answer varies from run to run and costs model calls, so it
   is measured by runs on a set of tasks (evals), outside the gates.

For Praxora the second question mostly does not apply in v0. The agent loop, its tools and its permissions
belong to the Agent SDK (CLAUDE.md, "The engine is the Agent SDK"); Praxora does not write prompts or tools of
its own for the chat. What Praxora owns, and what its tests must pin, is the boundary around the SDK: the
session options, the environment, the messages in and out, the permission callback, and how the page renders
what comes back. The one place where Praxora itself has an agent write code is the delivery pipeline
(`.claude/skills/`), which is G11.

## 3. Recommended additions

Each item gives what to add, why, where it goes in TESTING.md and the phase that needs it first.

### G1. Keep the fake SDK client equal to the real one (v0.6)

**Why.** `tests/fakes/sdk.py` copies `ClaudeSDKClient` by hand. When an SDK upgrade renames a method, changes
a signature or changes a message field, every chat test stays green while the application is broken.

**What to add.**
- The fake builds its messages from the SDK's own message and content-block classes, imported from
  `claude_agent_sdk`, not from look-alike classes of its own. A renamed field then fails at construction.
- A contract test compares the fake's public methods and their signatures with the installed
  `ClaudeSDKClient` (`inspect.signature`), with no network and without starting the CLI.
- An SDK upgrade is its own commit: it updates `uv.lock`, reruns the recordings of G3 and fixes the fake in the
  same commit.

**Where.** §What is faked, the Agent SDK paragraph.

### G2. A list of failure scripts for the fake (v0.6, v0.7, v0.11)

**Why.** The v0.6 Tests line has one failure case: an SDK error becomes `error`. The cases that make a chat
hang or lose a reply are the ones between a normal reply and a clean error.

**What to add.** A named script for each case, each with a test that the page gets a defined message and the
session is left in a defined state:
- the stream stops in the middle of a turn, with no `turn_end` and no result message;
- the client raises during `receive_response`, after some deltas;
- `connect` fails, and `connect` succeeds but `system/init` never arrives;
- `system/init` reports an `apiKeySource` other than `none` (already in the v0.6 Tests line);
- the model's rate or usage limit is reached in the middle of a turn;
- the owner stops a turn (v0.11) while a tool call or a permission request is pending;
- a tool call arrives with input the page cannot show in short form (empty, very long, not JSON-like).

**Where.** §What is faked; a table of scripts and the case each one plays.

### G3. Scripts as data, recorded sessions, regressions from real use (v0.6, v0.7)

**Why.** A hand-written script shows what the author expects the SDK to send. A recorded one shows what it
sends.

**What to add.**
- The fake's scripts are data files, `tests/fakes/scripts/<name>.json`, not Python code inside the tests.
- A recording command, run by the owner and never by a gate, starts a real session on Stoa and writes the SDK
  messages it receives to a script file. It replaces absolute paths with a placeholder and drops the session
  id. The owner reads the file before it is committed, because it holds real model output and project
  content.
- Recordings are made again on each SDK upgrade (G1).
- From v0.7, when a chat failure seen in daily use is written as a bug (`vA.B-bugs.md`), its fix adds the
  session's messages as a script and a test that replays it.

**Where.** §What is faked and §The shared fixtures (a `fake_sdk` fixture that loads a script by name).

### G4. No answer is never an allow (v0.7)

**Why.** The v0.7 Tests line covers the three answers: allow, allow with a rule and deny. The risky cases are
the ones where no answer arrives. A server that resolves them by itself would let the agent act without the
owner.

**What to add.** Tests that, outside bypass permissions mode:
- a permission request with no page connected stays pending; it is not allowed or denied by the server;
- the chat socket closing while a request is pending leaves it pending (it is sent again on reconnect, as
  v0.7 already tests);
- the window closing while a request is pending ends the turn without allowing the call;
- a `permission_response` for an id that is not pending, or sent twice, changes nothing;
- the callback never returns an allow that no `permission_response` asked for.

In bypass permissions mode the callback is not called; a test pins that the mode is only set by `set_mode`
and is shown by the page while it is on.

**Where.** §The layers, the Unit and Contract rows; or a short §The permission boundary.

### G5. Hostile-content fixtures for the page (v0.5, then each panel's phase)

**Why.** The rule is that agent replies, files, diffs and git data are rendered as text, highlighted code or
Markdown without raw HTML. The rule is tested best with data written to break it.

**What to add.** One shared set of strings and one fixture repository that holds them:
- a file name and a folder name containing `<img src=x onerror=alert(1)>`;
- file content and a diff with `<script>` and `</textarea>`;
- Markdown with raw HTML, a `javascript:` link and an image with an `onerror` attribute;
- a commit message, an author name, a branch name and a tag name containing HTML;
- an agent reply, a tool input and a tool result containing HTML (served by the fake SDK, G3);
- a terminal output with escape sequences that set the window title or write a link (v0.10).

Each panel's page test renders them and checks that no element was created from them, no dialog opened and
no request left the page and the server.

**Where.** §How the page is tested, and a `hostile_repo` fixture in §The shared fixtures.

### G6. Nothing left behind when the window closes (v0.5, v0.6, v0.10)

**Why.** The application is one process that starts others: the CLI behind the SDK, the shells, the
uvicorn server. A process left behind keeps running with the owner's rights.

**What to add.**
- A test that stopping the server calls the chat client's `disconnect` (the fake records the call) and ends
  the running turn.
- The v0.10 test that every shell is killed when the server stops stays as written.
- The owner check after each trial includes a read-only look for a left-behind `claude` process, shell or
  listening port (`pgrep`, `lsof`), which Claude may run.

**Where.** §The layers, the Integration row, and §The owner's checks and the trial.

### G7. Socket ordering between replay and live messages (v0.6)

**Why.** A page that connects in the middle of a turn gets the messages so far and then the rest (v0.6 Tests
line). A delta that arrives while the server is still sending the replay can be sent twice, lost or sent out
of order.

**What to add.**
- A test where the fake emits deltas while a second page connects, and the page receives every message once,
  in order.
- A test that the first connection, replaced by the second, is closed with a defined close code and that the
  page shows it.
- A decision, in ARCHITECTURE.md §Security and access, on whether the server checks the `Origin` and `Host`
  headers of a socket and of `/api/*`. The launch token is the guard today; if a header check is added, a
  contract test pins it.

**Where.** §The layers, the Integration row.

### G8. Size, without timing assertions (v0.8, v0.11)

**Why.** Real projects are larger than the test repositories, and long sessions are larger than the
scripts. Timing assertions fail on a busy machine, so a gate checks behaviour at size, not speed.

**What to add.**
- A generated repository with tens of thousands of files in `tmp_path`: the file index, the search and the
  tree routes return complete or limited answers as CONTRACTS.md says, and the change set after one edit
  holds one change.
- A long script (thousands of deltas, hundreds of tool calls): the replay to a reconnecting page is complete
  and in order.
- Speed stays an owner observation, written as a bug in the release's bug log when it is a problem.

**Where.** §The layers, the Integration row.

### G9. A test that fails without a code change (now)

**Why.** TESTING.md forbids skipped and expected-failure tests and waiting with `sleep`. It does not say what
to do with a test that fails sometimes.

**What to add.** A test that fails once without a code change is a bug: it is fixed or removed in the next
commit, like a skipped test. No plugin reruns failing tests. The usual causes are a shared port, a shared
folder, a wait without a condition and the real clock; the fix removes the cause.

**Where.** §Principles, next to "No skipped tests".

### G10. Client and server versions (v6.1)

**Why.** Until v6.1 the server serves its own page, so the two always match. From v6.1 the window is an
application on the Mac and the server is a container on the Linux box, and the two can be at different
versions.

**What to add.** When v6.1 is written in full: a protocol version that the server sends first and the page
checks, a defined message in the page when they do not match, and a contract test of what the page does with
a socket message type it does not know.

**Where.** §The layers, the Contract row, when v6.1 is written.

### G11. Measuring the delivery pipeline's own code generation (v1)

**Why.** The skills in `.claude/skills/` have an agent write Praxora's code. A change to a skill is a change
to a prompt, and no test checks it today; the owner sees its effect only in the next real run.

**What to add**, when v1 extracts the pipeline into a plugin:
- a small fixture project with a two-phase roadmap, kept for this purpose;
- a skill change is followed by a pipeline run on it, with the real model, outside the gates;
- each run records: the gates green at the end, the issues closed, the review findings by severity, the
  owner's fixes, the tokens and the wall time (the run monitor already keeps most of this in
  `tracking/runs/`);
- each run is compared with the previous one, and the run is repeated before a conclusion, because results
  vary between runs.

**Where.** Not TESTING.md: the testing section of the v1 plugin.

## 4. Adoption

Every item was adopted on 2026-12-05, in v0.2's owner trial, in the commit that marks this table. Three were
changed on the way; the change is in the row.

| Item | First phase | Adopted |
|------|-------------|---------|
| G1 The fake equal to the real SDK | v0.6 | TESTING.md §What is faked; the v0.6 Tests line. The audit rule in `.claude/pipeline/guide.md` now allows importing the SDK's classes and reading its signatures |
| G2 Failure scripts | v0.6, v0.7, v0.11 | TESTING.md §What is faked, the table of scripts; the v0.6, v0.7 and v0.11 Tests lines |
| G3 Scripts as data, recordings, regressions | v0.6, v0.7 | TESTING.md §What is faked and §The shared fixtures; the v0.7 Tasks and Tests line. Changed: recordings are made on a small sample project, not on Stoa, so no project's content enters this repository |
| G4 No answer is never an allow | v0.7 | The v0.7 Tests line |
| G5 Hostile-content fixtures | v0.5 | TESTING.md §How the page is tested and §The shared fixtures (`hostile_repo`, `tests/hostile.py`); the v0.5 Tests line; v0.5 plan rows 63–64 |
| G6 Nothing left behind | v0.5, v0.6, v0.10 | TESTING.md §The owner's checks and the trial (processes and ports recorded before a trial and compared after); the v0.6 Tests line; v0.5 already had it (plan rows 3–4) and v0.10 keeps its shells test |
| G7 Replay and live ordering; the Origin decision | v0.6 | The v0.6 Tests line. Changed: the `Host` and `Origin` check is a security decision, an open question in VISION.md and ARCHITECTURE.md §Security and access, before v0.5's issues |
| G8 Size without timing | v0.8, v0.11 | TESTING.md §Principles; the v0.8 and v0.11 Tests lines. Changed: the size is a limit of CONTRACTS.md plus one, not tens of thousands of files |
| G9 A test that fails without a code change | now | TESTING.md §Principles |
| G10 Client and server versions | v6.1 | The v6.1 outline line in ROADMAP.md |
| G11 The pipeline's own code generation | v1 | The v1.2 outline line in ROADMAP.md |

`test-plan` makes a plan's rows from the phase's DoD and Tests line, not from TESTING.md: an item takes effect
for a phase once it is in that phase's Tests line. TESTING.md holds the rules, the fakes and the fixtures those
tests use. §5 is TESTING.md §Principles, "Not in the gates".

## 5. What not to add

- **A live test in the gates.** A test marked to run against the real SDK and deselected by default is a
  skipped test under another name. Recording (G3) is a separate command the owner runs.
- **Timing assertions** in the gates (G8).
- **Screenshot comparison.** Already decided in §How the page is tested: the look is the owner's check.
- **A coverage percentage as a gate.** The test plan's mapping of every DoD item and Tests line to a test,
  checked by `test-audit`, says what must be tested; a percentage says only how much code ran.
- **Tests of the model's answers.** Whether Claude answers well is the SDK's and the model's concern. Praxora's
  tests stop at the boundary in §2.
