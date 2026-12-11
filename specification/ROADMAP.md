# Roadmap — Praxora

Nine self-contained versions, built in order: **v0** Prototype (a desktop application for one project) →
**v1** Pipeline plugin → **v2** Specification flow → **v3** Tracking → **v4** Decisions and validation →
**v5** Farm → **v6** Server → **v7** Deployment → **v8** SDLC improvements. The specification flow comes right after the pipeline
plugin, first as a view of the flow; its statuses arrive with the event log (v3) and the decision tracker
(v4) (decided 2026-12-04, D-015). The farm comes late on purpose: it adds speed, while decisions and validation are
what the product is for. v8 comes last: it builds the parts of the AI SDLC target that no earlier version
builds, on what those versions bring (decided 2026-12-11, D-087).

**Versioning (`A.B.C`).** `A` = roadmap version (v0→0 … v8→8), `B` = phase within it, `C` = a post-release fix
on that phase. Roadmap phase `vA.B` → release `A.B.0`, tag `vA.B.0`; a fix after it bumps `C`. Releases are
cut per phase. Never bump a version without explicit confirmation; invoking `/release-version`, `/ship-phase`
or `/harden-findings --release` is that confirmation.

Many DoD items need the running application, a real Claude session or Stoa: those are **Manual (owner)**
checks. The owner performs or confirms them, and only then do they count as passed. Everything automated
runs against a fake SDK client and a temporary git repository (no network, no paid calls).

v0 descends from the original Prototype Specification, kept frozen for history only
([history/Praxora-Prototype-Specification.md](history/Praxora-Prototype-Specification.md)): its phase 1,
"Replace VS Code", is v0.5–v0.11, one phase per step, and its last step, a week of own use, is v0's success
criterion rather than a phase; its phases 2, 3 and 4 are v0.14, v0.15 and v0.16. v0.12, v0.13 and v0.17 have
no counterpart there: v0.12 and v0.13 give the chat the model, the effort, the context, the commands and the
attachments of the extension, and v0.17 brings the run monitor of v0.4 into the page. Four phases come before
all of them: the design mocks with the static page made from them (v0.1), the testing strategy (v0.2), the
decision log (v0.3) and the run monitor (v0.4).

---

## Status

v0.1 to v0.7 are built: the repository holds the specification, the delivery skills with their
configuration (`.claude/pipeline/`), the testing strategy with its test setup, the page (`app/web/`), the
decision log (`tracking/decisions/`, with `specification/DECISIONS.md` generated from it), the run monitor
(`tracking/tracker/`, `tracking/hooks/`, `tracking/dashboard/`), the skeleton: the one process
(`app/main.py`), the server (`app/server/`) and the page served from it, with the project list, the clone and
the project window, and the chat of text only: one Agent SDK session per open project, on the subscription,
behind a trust step, its replies streamed as Markdown, with its tool calls, diffs and permission prompts, the
four permission modes and the rules kept for the project. The next phase is v0.8. When a version's phases are written in full, its `vA.x` row
below becomes one row per phase.

**Renumbered on 2026-12-06.** The decision log became phase v0.3, before the run monitor, and every phase
after it moved up by one: the run monitor is v0.4, the Skeleton v0.5, the Run panel v0.17, and the first
Stable is v0.7.0. The specification and the implementation records of v0.1 and v0.2 use the new numbers;
their GitHub issues, release notes and the design handoff keep the old ones.

| Phase | Title | Status | Release |
|---|---|---|---|
| v0.1 | Design mocks | ✅ completed | `v0.1.0` (2026-12-05) |
| v0.2 | Testing strategy | ✅ completed | `v0.2.0` (2026-12-05) |
| v0.3 | Decision log | ✅ completed | `v0.3.0` (2026-12-07) |
| v0.4 | Run monitor | ✅ completed | `v0.4.0` (2026-12-07) |
| v0.5 | Skeleton | ✅ completed | `v0.5.0` (2026-12-08) |
| v0.6 | Chat: text only | ✅ completed | `v0.6.0` (2026-12-08) |
| v0.7 | Chat: tools and permissions | ✅ completed | `v0.7.0` (2026-12-11) |
| v0.8 | Files | ⏳ planned | — |
| v0.9 | Commits | ⏳ planned | — |
| v0.10 | Terminal | ⏳ planned | — |
| v0.11 | Chat: comfort | ⏳ planned | — |
| v0.12 | Chat: model, effort and context | ⏳ planned | — |
| v0.13 | Chat: commands, files and images | ⏳ planned | — |
| v0.14 | Documents | ⏳ planned | — |
| v0.15 | Decision tracker, simplified | ⏳ planned | — |
| v0.16 | Execution tracker | ⏳ planned | — |
| v0.17 | Run panel | ⏳ planned | — |
| v0.18 | Pipeline panel | ⏳ planned | — |
| v0.19 | Design options | ⏳ planned | — |
| v0.20 | Spec from concept | ⏳ planned | — |
| v1.x | Pipeline plugin (phases outlined; written in full before the version starts) | ⏳ planned | — |
| v2.x | Specification flow, visualized | ⏳ planned | — |
| v3.x | Tracking | ⏳ planned | — |
| v4.x | Decisions and validation | ⏳ planned | — |
| v5.x | Farm | ⏳ planned | — |
| v6.x | Server | ⏳ planned | — |
| v7.x | Deployment | ⏳ planned | — |
| v8.x | SDLC improvements | ⏳ planned | — |

---

## v0 — Prototype: a desktop application for one project

A desktop application for daily work on one project. v0.1–v0.4 prepare it before the server exists: the
approved design mocks and the static page made from them, the testing strategy, the decision log that records
every decision made on the way, and the run monitor that records and shows every later run of the delivery
pipeline. v0.5–v0.13 replace VS Code and the Claude Code
extension; v0.14–v0.16 add document access, a simplified decision tracker and a roadmap execution tracker;
v0.17 shows the pipeline's runs in the page; v0.18–v0.20 add the Pipeline panel, which installs the delivery
pipeline in a project, and the specification skills with their Spec panel. The application itself contains no
pipeline automation and no agent farm: a button that starts a skill sends the skill's command to the chat.

**Success criterion:** once v0.13 is released, the owner works in it for a full week and opens VS Code only
to edit code by hand, and one Stoa roadmap phase is shipped entirely from the application. It is not a
phase, and only v0.14's owner trial waits for it (§Development on Stoa below): the work goes on. Every
failure the owner meets is a bug in the bug log of the release in use, and every missing function an open
record in the decision log; both reach a following phase. Every phase generates code.

**Out of scope for v0:**
- Editing code in the application.
- The dashboard's charts and the reconcile report inside the page, and an execution tracker fed by the
  event log (v3; until then the dashboard of v0.4 shows the charts); the validation tracker.
- Decisions derived automatically from the event log, permissions, approvals or reviews (v4). In v0 a decision
  is recorded where it is made: by a delivery skill when it asks the owner (v0.3), and in Praxora by the
  agent's decision tools and by the owner (v0.15).
- More than one open project per window (v6), and more than one chat per window.
- A remote server, user accounts, any authentication beyond the launch token.
- The agent farm (v5).
- The server in a Docker container and the window as a separate application (v6.1,
  [DEPLOYMENT.md](DEPLOYMENT.md)): the prototype stays one process on the Mac.
- Git write operations from the interface.
- Search across the project, and a settings screen.

**Development on Stoa** (ARCHITECTURE §Testing and CI): Stoa is the only test project: it is in the projects
folder, with its concept, from v0.2, when `owner-trial` is built, and the application opens it from v0.5. From
v0.5 on, each phase's Manual (owner) checks run Dev with a project of the owner's choice open in it; the
pipeline makes no trial branch (D-075, [DEPLOYMENT.md](DEPLOYMENT.md)). The plugins' checks,
`agent-sdk-verifier-py` over the chat code (P10) and `claude-security`'s scan of the whole tree (P13), run
before the review of every phase while their entries of the pipeline configuration are on (D-077). Until v0.7
is released, development happens in VS Code; from `v0.7.0` on, Stable is the daily tool. The application
phases, v0.5–v0.16, are accepted on Stoa; v0.17 is accepted on this repository's own runs, because Stoa
records none before v1. v0.18 is accepted on Stoa, v0.19 on this repository, whose v1 phases it writes, and
v0.20 on a Stoa branch made from the commit that holds only the concept. Stoa may be built on a branch that is
never merged into its main branch and deleted later, to generate its code again when the skills or Praxora
gain new functions; the pipeline installs onto any branch (D-076).

Two steps on Stoa are the owner's and are not phases
([features/spec-from-concept.md](features/spec-from-concept.md) §Stoa):
- **Before v0.5:** a proof of concept of Stoa's specification, run by hand in Claude Code on a Stoa branch in
  a worktree of its own, deleted afterwards; Stoa's main branch keeps the concept only. Its findings go into
  the feature document.
- **Once v0.13 is released:** the pipeline installed in Stoa with `praxora pipeline install` (v0.13), Stoa's
  specification written in Praxora's chat, and Stoa's first phase, its static page made from its mocks as v0.1
  made `app/web/` here, shipped from the application, as v0's success criterion asks. v0.14's code is built
  meanwhile; its owner trial opens that phase's documents, so it waits for this step.

### v0.1 — Design mocks

**Status:** ✅ completed — released `v0.1.0` on 2026-12-05.

**Goal:** every v0 screen has an approved mock, and the page exists as static code made from it before the
server is built.

The owner makes the mocks in Claude Design; the phase then generates the page from them, as static code
with no server behind it. The layout follows the format matrix-agora used for its panel: a brief, the
delivered handoff as the source of truth for the look, and a README with the adoption notes.

**Tasks:**
- `specification/design/brief.md`: the brief for Claude Design, written from [UX.md](UX.md): what
  Praxora is and for whom; every v0 screen with its actions and states (loading, empty, error, connection
  lost); the header with the permission mode and the update notice; the constraints (one static page,
  plain JavaScript, no framework and no build step; the vendored xterm.js, highlight.js, markdown-it and
  diff2html; the pywebview window and an ordinary browser); and the later panels the layout must leave
  room for.
- The owner produces the mocks in Claude Design from the brief and commits the handoff into
  `specification/design/`.
- `specification/design/README.md`: what each file is, and the adoption notes: where the handoff differs
  from UX.md and which one wins, and what the page does not take from it (for example, a prototype that
  loads libraries from a CDN is a reference only).
- UX.md updated where the owner accepts a change the design brings.
- The static page, generated from the handoff in `app/web/`: `index.html`, `style.css` with the design's
  colours, type and spacing, and `app.js`. Every v0 screen of UX.md is laid out with its states, on sample
  data written into the page; there is no server and no request. Plain HTML, CSS and JavaScript, no
  framework, no build step and no CDN. v0.5 connects it to the server.

**DoD:**
- (Manual, owner) Every v0 screen in UX.md, with its states, has a mock in the handoff.
- (Manual, owner) The owner approves the handoff; its README names it the source of truth for the page's
  look.
- UX.md and the handoff agree, or the README's adoption notes say which one wins.
- (Manual, owner) The static page, opened from the file in a browser, shows every v0 screen and state as
  the handoff does.

**Tests:** none automated yet: the gates are `n/a` until v0.2 lands `pyproject.toml`; the owner checks the
static page against the handoff.

### v0.2 — Testing strategy

**Status:** ✅ completed — released `v0.2.0` on 2026-12-05.

**Goal:** every later phase knows how it is tested, and the test setup exists before the first line of
application code.

There is no testing document and no testing skill yet. This phase writes both, and the setup the gates
run on.

**Tasks:**
- `specification/TESTING.md`: the strategy. The test layers (unit, contract, integration over a temporary
  git repository and a temporary projects folder, the page) and what each one covers; what is faked (the
  Agent SDK through a fake client, GitHub through a local repository, the clock); the
  shared fixtures; where tests live and how they are named; the gates; how the page is tested (browser
  tests or owner checks only, decided here); the Manual (owner) checks and the trial on a Stoa trial
  branch; and the structure of the per-phase testing document.
- The per-phase testing document `specification/implementation/vA.B-testing.md`, one per phase, in the
  structure TESTING.md gives it, with three sections, each written by one skill:
  - `test-plan`, **Test plan**: each DoD item and each Tests line of the phase becomes an automated test
    (layer, fixture, file) or an owner check. It runs before `generate-issues`, which gives each issue
    its tests from the plan.
  - `owner-trial`, **Owner trial**: creates the Stoa trial branch and its worktree inside the projects folder,
    prints the Manual (owner) checklist, records each answer (confirmed, failed or waived, with a note), then
    removes the worktree and deletes the trial branch, which is never merged. `ship-phase` runs it as its
    owner's-trial step.
  - `test-audit`, **Audit**: after the phase, checks the tests against TESTING.md and the plan: every DoD
    item covered, every contract pinned by a test, no network, no real SDK, no skipped test.
    `review-and-fix-issues` takes it as an input.
- The three skills wired into `generate-issues`, `execute-issues`, `ship-phase` and
  `review-and-fix-issues`, and into CLAUDE.md §Delivery workflow.
- The pipeline configuration (added in the owner's trial, 2026-12-05): every project-specific name, branch,
  path, command and phase number the skills use moves into `.claude/pipeline/config.yaml`, and the project's
  rules for them (how each component is built, the review checklist, the security invariants, where each
  phase is tried) into `.claude/pipeline/guide.md`. No skill names a project value (VISION §Principles,
  project-independent); `owner-trial` takes any project of the projects folder.
- `pyproject.toml` (uv, Python 3.11+; dev `ruff`, `pytest`, `pytest-playwright` for the page tests, decided
  2026-12-05, D-022) and `tests/conftest.py` with the shared fixtures TESTING.md names (a temporary git repository
  with a commit, a branch and a tag; a temporary projects folder). The gates run from this phase on.
- Tests that run in several worktrees at once: `execute-issues` runs the issues of a wave in parallel
  worktrees, so tests use temporary folders and port 0 only, and write nothing to `~/.praxora` or the
  real projects folder (ARCHITECTURE §Delivery pipeline).

**DoD:**
- (Manual, owner) The owner approves TESTING.md.
- (Manual, owner) `/test-plan v0.5` writes the test plan of Skeleton with every DoD item mapped to a test
  or an owner check.
- (Manual, owner) `/owner-trial` creates a Stoa trial worktree in the projects folder and removes it with
  its branch, without touching Stoa's main branch.
- `uv run ruff check .` and `uv run pytest` run green.
- Two runs of `uv run pytest` at the same time, in two worktrees of the repository, both pass.

**Tests:** unit — the shared fixtures (the temporary repository has its commit, branch and tag; the
projects folder holds the repositories it was given); contract — the pipeline configuration (its keys and
their shapes, its paths, the guide's sections, no skill naming a value it holds); lint green.

### v0.3 — Decision log

**Status:** ✅ completed — released `v0.3.0` on 2026-12-07.

**Goal:** every decision made on the way, in the pipeline's runs and in the specification, is one record in
one list, and no phase starts while a decision due at it is open.

The decision log comes before the decision tracker and before the run monitor (decided 2026-12-06, D-024).
Decisions are made now, in the pipeline's runs and in conversation, and the specification records them as
"decided" lines in five documents. From this phase each one is a record in `.praxora/decisions.jsonl`, in the
format v0.15 uses, and `specification/DECISIONS.md` lists them all: the open ones with the phase they are due
at, and the decided ones with the answer, who decided and why. The delivery skills write the records through
the `decision` skill, so the decisions of the run monitor's own run (v0.4) are records too. The log starts
`tracking/`, the delivery tooling's folder, which the run monitor joins in v0.4. Nothing in `tracking/` imports
from `app/`; v0.15 serves the same file in Praxora's page through it, with no migration, and v4 turns it into
events of the log.

**Tasks:**
- `tracking/decisions/`, standard library only: the decision log.
  - the record and the file of CONTRACTS.md §`.praxora/decisions.jsonl`: one appended line per change, a
    decision's current state being its last line, ids `D-###` sequential and never renumbered, a line that
    does not parse reported and skipped; the recommended option with its reason, and the `group` of the
    records asked together as one table;
  - `specification/DECISIONS.md` generated again after each line, in the format CONTRACTS.md gives;
  - the open decisions due at a phase or before it (`due`);
  - one command for the skill: open, answer, record, supersede, list and due.
- The `decision` skill in `.claude/skills/`, project-independent like the others: it takes the log's paths and
  its command from `.claude/pipeline/config.yaml`, and writes only through the command. Only the orchestrating
  session writes the log; a fork never does.
- The delivery skills record the decisions they meet:
  - `ship-phase`: the plan the owner confirms (the phases, HARDEN, forks or sequential);
  - `generate-issues`: it does not start a phase while a decision due at it, or before it, is open; and an
    ambiguity the owner settles;
  - `execute-issues`: each owner step agreed at the start, the owner's answer to a fork's question, and going
    on or stopping after a failure;
  - `owner-trial` and `release-version`: each waived check, with its reason;
  - `review-and-fix-issues`: a fix-now-or-defer call the owner makes;
  - `harden-findings`: each held finding.
- `.claude/pipeline/guide.md`, who decides: an agent decides only reversible matters inside the approved scope,
  and its choices of implementation stay in its commits; a question for the owner, and any change of scope, of
  a contract or of the order of the phases, is a record.
- The decisions the specification already records: one record per decision, in date order, decided by the
  owner on its date, even when several documents state it. Each place keeps the result and names the id
  (`D-###`). VISION §Open questions keeps each open question as a link to its open record, with the phase it
  is due at where it has one. The feature documents in `specification/features/` count too: each decision the
  owner made in one is a record, and each one's open placement ("Where this … goes") and open questions are
  open records, due at the phase each names.
- `.claude/pipeline/config.yaml`: the log's path, the generated document's path and the command, with their
  shapes in the configuration's contract test.
- CLAUDE.md: the `decision` skill, and where the log and the list are.
- Not an issue: the `security-guidance` plugin, on for the project since 2026-12-06, is measured over this
  phase's run by the session that runs it (docs/ANTHROPIC-ENGINEERING-SKILLS.md P13): the findings it raised
  at edits, stops, commits and pushes, how many were real, and the waits and the usage it added to the forks
  and the steps. The measure goes to the owner with the trial's checklist.

**DoD:**
- (Manual, owner) The owner keeps `security-guidance`, keeps it without the review at every stop
  (`ENABLE_STOP_REVIEW=0`) or turns it off (`SECURITY_GUIDANCE_DISABLE=1`), from its measure over this
  phase; the choice is a record of the decision log.
- (Manual, owner) `specification/DECISIONS.md` lists every decision the specification records, once each and
  with its date, and each place in the specification names its id; the open questions of VISION and of the
  feature documents are open records.
- (Manual, owner) The owner answers an open question with `/decision answer` (the `Host` and `Origin` check,
  D-049, is due at v0.5): its record moves from Open to Decided in `DECISIONS.md`, and `/generate-issues` would no
  longer stop on it.
- `tracking/decisions/` imports only the standard library; `uv run ruff check .` and `uv run pytest` run
  green.

**Tests:** unit — the decision log (append-only lines, sequential ids never renumbered, the current state from
the last line, a recommendation and a group kept, answer and supersede, an answer to a record that is not open
refused, a line that does not parse skipped, the decisions due at a phase, `DECISIONS.md` over golden fixtures;
replay: the log read twice gives the same records and `DECISIONS.md` generated twice is the same file);
contract — every line of the repository's own `.praxora/decisions.jsonl` is a valid record, and the pipeline
configuration has the decision log's keys; the standard-library rule for the decision log; lint green.

### v0.4 — Run monitor

**Status:** ✅ completed — released `v0.4.0` on 2026-12-07.

**Goal:** every later run of the delivery pipeline is recorded as it happens and can be watched while it
runs.

The monitor watches the pipeline, not the application. It is adopted from agent-arena-sandbox's `codegen/`
folder, where the tracker, the hooks and the dashboard are built and tested against real `/ship-phase` runs,
and it joins the decision log of v0.3 in `tracking/`. Nothing in `tracking/` imports from `app/`; `app/`
imports from it only the decision log (v0.15) and the tracker's reducer, when v0.17 reads the runs. From this
phase on, every phase of v0 is shipped under it; `execute-issues` runs its issues in parallel forks, and the
monitor is how the owner follows them. v0.17 shows the same log in Praxora's own page, and v1 packs it into
the pipeline plugin.

**Tasks:**
- `tracking/tracker/`, from `codegen/tracker/`, standard library only:
  - the event schema: the envelope (`v`, `ts`, `run_id`, `type`, `scope`, `status`, `data`, `emitter`)
    and the event catalogue;
  - `emit`: appends one line to the run's `events.jsonl`, never raises and never blocks a pipeline step;
    several processes append at once without a torn line;
  - redaction of credential-shaped values, and the payload limit;
  - the run context (`runs/current`), and the question at the start of `/ship-phase` whether to resume
    an unfinished run or start a new one;
  - the reducer: the events become the run's state, with the ETA as a range;
  - `reconcile`: compares what the skills reported with what the hooks saw, and writes a report.
- The scope in Praxora's terms: run → version `vA` → phase `vA.B` → step → issue, and for an issue its
  wave and its fork (`execute-issues`).
- The runs folder `tracking/runs/<run-id>/events.jsonl`, gitignored. A fork writes to the log of the main
  working tree through its absolute path, never to its own worktree.
- `tracking/hooks/`: the `PostToolUse` and `SessionEnd` hooks, registered in `.claude/settings.json` with
  `$CLAUDE_PROJECT_DIR` paths. `PostToolUse` records what actually ran (tests, commits) independently of
  what the skills report; `SessionEnd` writes `run.aborted` for a run its session left open. `Stop` is not
  used: it fires after every response, so it would abort a run that waits for the owner. The hooks always
  exit 0.
- The monitor's hooks beside the others (docs/ANTHROPIC-ENGINEERING-SKILLS.md P14): the project's own
  (`.claude/hooks/project_hooks.py`: `protect` before an edit, `lint` after one) stay registered in the same
  file, and the hooks of the plugins installed for the project (`security-guidance`, `claude-security`)
  neither block the monitor's hooks nor lose their events.
- `tracking/dashboard/`: its own FastAPI server on `127.0.0.1:8420` and a page without a build step:
  - the run header with the deepest running node and the ETA range;
  - the KPI row;
  - the live run tree, with the waves;
  - the burn-down, the velocity, where the time went, the failure surface;
  - the tests by phase and the review findings;
  - a Table view for each chart;
  - `GET /api/state`, `/api/runs` and `/api/history`, and a socket that sends a snapshot on connect and on
    each change.

  The dashboard's dependencies (`fastapi`, `uvicorn`) join `pyproject.toml`.
- The skills emit their events, one line per place in a skill:
  - `ship-phase`: run, version, phase and step, and the step held while the owner tries the build;
  - `generate-issues`: the phase decomposed, with its issues and sizes;
  - `upload-issues`: the issues uploaded;
  - `execute-issues`: each issue's start, implementation, validation, commit, merge, send-back and end,
    with its wave and fork;
  - `review-and-fix-issues`: the findings; `harden-findings`: the sweep and its findings;
  - `release-version`: the tag and the push.
- CLAUDE.md: how to start the dashboard and how to read a run's health.
- Not taken from agent-arena-sandbox: the device bridge and the M5 firmware.

**DoD:**
- (Manual, owner) A synthetic run replayed into `tracking/runs/` shows live in the dashboard: the run
  tree with the deepest running node, an issue's wave and fork, the ETA range, and every panel with its
  Table view.
- (Manual, owner) In a new session, with the hooks registered and the project's plugins enabled
  (`security-guidance`, `claude-security`), every tool call records its `tool.used` event and the monitor's
  hooks block no tool call.
- (Manual, owner) `reconcile` over the replayed run writes its report.
- `tracking/tracker/` and `tracking/hooks/` import only the standard library; `uv run ruff check .` and
  `uv run pytest` run green.

**Tests:** unit — the schema (every event type, a malformed scope quarantined), `emit` (never raises;
whole lines from several processes at once), redaction, the run context and resume, the reducer over
golden fixtures (including waves, forks and sent-back issues), the ETA range, `reconcile`; replay: a run's
events reduced twice, or again from the first line after a restart, give the same state; the dashboard's
API over a fixture run; the standard-library rule for the tracker and the hooks; the settings register the
monitor's hooks beside the project's own; lint green.

### v0.5 — Skeleton

**Status:** ✅ completed — released `v0.5.0` on 2026-12-08.

**Goal:** the shell starts, opens a project from the projects folder and stops cleanly.

The first server code: the one-process start, the launch token and the project list, with the static page
of v0.1 connected to the server and tested as TESTING.md (v0.2) says.

**Tasks:**
- `pyproject.toml`: the dep `pywebview`, and the `praxora` command in `[project.scripts]`, so that Stable
  installs with `uv tool install` and `uv run praxora` starts Dev.
- `app/main.py`: start the server on `127.0.0.1` on a free port, then open the pywebview window on it at
  `/#<token>`; closing the window stops the server. The window's menu has Copy browser link, which puts
  the page's address with its token on the clipboard. In v6.1 the server moves into a container and this file
  becomes the client application.
- `app/server/auth.py`: a token generated at each launch; every `/api/*` route and every socket refuses a
  request without it. The page reads it from the URL fragment, keeps it in `sessionStorage` and sends it
  in the `Authorization` header and the `Sec-WebSocket-Protocol` header (ARCHITECTURE §Contracts). A
  request or a socket whose `Host` or `Origin` is not the server's own address is refused with
  `forbidden_origin` (D-049).
- `app/server/projects.py`: the projects folder from `~/.praxora/config.toml` (`projects_dir`, by default
  `~/praxora-projects`); `GET /api/projects` (each subfolder that is a git repository or a linked
  worktree), `POST /api/projects/clone` (a GitHub URL, cloned into a new subfolder with the owner's git
  credentials; the projects folder is created if it is missing), `POST /api/projects/open` (once per
  window). Until a project is open, the other routes and sockets answer that
  none is.
- `GET /api/project`: the open project's name, root path and current branch.
- `app/server/settings.py`: `GET /api/settings` and `PUT /api/settings`, the theme kept in
  `~/.praxora/settings.json` (`system` while the file is missing); both work before a project is open.
- `app/server/access.toml`: the access table from [ACCESS.md](ACCESS.md), with the rows of this phase's
  routes; each later phase adds the rows of its own routes and sockets. The server loads it at start,
  refuses to start if one of its routes or sockets is missing from it, and writes only through one write
  function that checks it.
- `app/web/`: the static page of v0.1, connected to the server: the project list with Open and Add from
  GitHub, then the project window with the project's name and branch, the rail and four empty panels (Chat,
  Files, Commits, Terminal); the docks, so that any panel opens on the left, on the right or at the bottom of
  the main one (UC-34); and the theme button, System, Light or Dark (UC-35, [UX.md](UX.md)); the
  sample data of the other screens stays until their phases replace it. The page opens in an ordinary browser
  too.

**DoD:**
- (Manual, owner) The window opens on the project list; Stoa opens from it and shows the four panels, its
  name and its branch.
- (Manual, owner) A GitHub repository added by its URL is cloned into the projects folder and appears in
  the list.
- (Manual, owner) Closing the window leaves no Praxora process and no listening port behind.
- (Manual, owner) Copy browser link opens the same page in an ordinary browser.
- (Manual, owner) A panel opened on the right from the rail's menu, and another dragged to the bottom, work
  beside the main panel and resize.
- (Manual, owner) Light, chosen with the theme button, is still on after the window is closed and Praxora
  starts again; System follows the system's appearance.
- A request without the token is refused; the server listens on `127.0.0.1` only; a request or a socket
  from another host or origin is refused, the token notwithstanding (D-049).
- The design checks pass on the page served from the server (TESTING.md §The design checks): the handoff's
  tokens, fonts, icons and sizes, and each screen's drift within its baseline, with the project list and the
  window in their handoff states from the server's test data.

**Tests:** unit — the token check (in the header, in the WebSocket subprotocol, missing, in a query string —
refused), the `Host` and `Origin` check (another host or origin, on a route and on a socket — refused; no
`Origin` from a client that sends none — checked by the token), the free-port choice, the project list over a temporary folder (git repositories and linked
worktrees only), the clone against a local repository standing in for GitHub (no network), a clone into a
missing projects folder creating it, a URL that is not GitHub's or starts with `-` refused, a clone into an
existing folder refused, a second open refused, the other routes refused before a project is open, `GET
/api/project` against a temporary git repository, the settings over a temporary home (a missing file is
`system`, a theme other than `system`, `light` or `dark` refused); the access table as a contract
(`access.toml` matches the real routes and the ACCESS.md rows of the phases built so far; a write the table
does not list is refused); page — the project list, and the open project's name and branch, built from the
hostile strings (TESTING.md §How the page is tested) and shown as text; every control of the project list
and the window reachable with the keyboard and named (TESTING.md §How the page is tested, Keyboard and
names, from this phase in every phase that connects a panel); design — the design checks on the
served page, and the fixtures for the project list's and the window's handoff screens mapped in
`tests/design/screens.py`; lint green.

### v0.6 — Chat: text only

**Status:** ✅ completed — released `v0.6.0` on 2026-12-08.

**Goal:** a prompt goes in and a streamed reply comes out. Proves the SDK integration.

The first Claude session in the application, run against Stoa. Tool calls are not shown yet; v0.7 adds
them.

**Tasks:**
- The `claude-agent-sdk` dependency; `app/server/chat.py`: one Agent SDK session in the project folder,
  with partial messages enabled and the project and user setting sources loaded.
- The session runs on the owner's Claude subscription: `ANTHROPIC_*` and `CLAUDE_CODE_USE_*` are cleared
  from the environment the CLI inherits, and the session stops with an error unless `system/init` reports
  `apiKeySource == "none"`.
- `WS /ws/chat`: `prompt` in; `session`, `user_prompt`, `text_delta`, `turn_end` and `error` out. Its row
  in `access.toml`.
- Reconnect: the session and its turn belong to the server. It keeps the messages of the window's session
  and sends them again to a page that connects; a new connection replaces the old one.
- The Chat tab: a prompt box and the streamed reply, rendered as Markdown with highlighted code
  (markdown-it and highlight.js, vendored).
- Not an issue: before the review, `agent-sdk-verifier-py` of the `agent-sdk-dev` plugin, installed for the
  project, checks the chat code against the Agent SDK; its findings are an input of `review-and-fix-issues`,
  checked against the code like the review's own (docs/ANTHROPIC-ENGINEERING-SKILLS.md P10; the guide's
  **Review** section). The same in each phase that changes the chat code: v0.7, v0.11, v0.12, v0.13.

**DoD:**
- (Manual, owner) A prompt on Stoa gets a reply that appears as it is generated.
- (Manual, owner) The session follows Stoa's `CLAUDE.md`: a question only that file answers is answered
  from it.
- (Manual, owner) An SDK failure shows as an error in the chat, not as a hang.
- (Manual, owner) Reloading the page during a reply keeps the reply going and shows it in full.
- (Manual, owner) With `ANTHROPIC_API_KEY` set in the shell that starts Praxora, the chat still runs on
  the subscription.

**Tests:** unit — with a fake SDK client: `session` first on connect, `user_prompt` echoed, deltas
forwarded in order, `turn_end` after the last one, an SDK
error becomes `error`; the session options (working directory, setting sources, partial messages) as a
contract; API credentials cleared from the CLI's environment, and a `system/init` with any `apiKeySource`
other than `none` stopping the session; a page that connects mid-turn gets the messages so far and then
the rest, and a second connection replaces the first; replay: a page that reconnects twice gets the same
messages both times, none of them twice; deltas emitted while a second page connects reach it
once each and in order, and the replaced connection is closed with a defined close code; a chat socket without
the token is refused; the fake client against the installed `ClaudeSDKClient` (its methods and their
signatures) as a contract; the v0.6 failure scripts of TESTING.md §What is faked (`stream_cut`,
`raises_mid_turn`, `connect_fails`, `no_init`, `api_key`, `limit_mid_turn`), each ending in a defined message
and session state; stopping the server disconnects the client and ends the running turn; lint green.

### v0.7 — Chat: tools and permissions

**Status:** ✅ completed — released `v0.7.0` on 2026-12-11.

**Goal:** the agent can do real work from the application.

After this phase is released, `v0.7.0` is the first **Stable**, installed with `uv tool install` from its tag
([DEPLOYMENT.md](DEPLOYMENT.md)): real work on Stoa moves into Praxora, later versions run as Dev (`uv run
praxora`) and are tried with a project of the owner's choice open in it, and the bug log starts.

**Tasks:**
- Tool cards from `tool_use` and `tool_result`: tool name, a short form of its input, a collapsible
  result. A subagent's calls are nested under the card of the Agent call that started it
  (`parent_tool_use_id`).
- The permission model of the Claude Code extension for VS Code (ARCHITECTURE §Chat): the SDK's
  tool-approval callback pauses the turn and sends `permission_request` with the SDK's suggested rules;
  the page offers Allow, one Allow button per suggested rule (labelled with the rule and where it is kept:
  this session or `.claude/settings.local.json`) and Deny with an optional note; `permission_response`
  resumes the turn, and `permission_resolved` records the answer on the card. A pending request, and the
  answers given so far, are sent again to a page that reconnects.
- Edit and Write show the diff before approval.
- The permission mode selector: default, accept edits, plan and bypass permissions (`set_mode`). Bypass
  permissions asks for confirmation, and the page shows it while it is on.
- The bug log, from this release: a failure in daily use is a bug in `specification/implementation/v0.7-bugs.md`
  (and in the file of each later release in use), in the format of ARCHITECTURE §Testing and CI; a missing
  function is an open record in the decision log.
- The recording command of TESTING.md §What is faked (run by the owner, never by a gate, on a small sample
  project kept for it) and the first recorded scripts; a chat failure written as a bug gets its session as
  a script and a test that replays it.

**DoD:**
- (Manual, owner) With a project open in Dev, the agent's edit shows its diff first; Allow writes it, Deny
  leaves the file untouched, and Deny's note reaches the agent.
- (Manual, owner) A call covered by a rule allowed for the session is not asked again in that session; a
  rule kept for the project appears in the project's `.claude/settings.local.json`.
- (Manual, owner) In plan mode the agent makes no edit; in bypass permissions mode no prompt appears and
  the page shows the mode.
- (Manual, owner) A subagent's tool calls appear under its Agent card.
- (Manual, owner) One real Stoa task is done from the application.

**Tests:** unit — with the fake SDK client: the tool cards' data from `tool_use` and `tool_result`, nesting by
`parent_tool_use_id`, the permission round-trip (allow, allow with a suggested rule passed back to the SDK
unchanged, deny with a note), `permission_resolved` after each answer, a pending request and the answers sent
again on reconnect, `set_mode` with each of the four modes; a request without an answer is never allowed
(no page connected, the chat socket closed, the window closed, a `permission_response` for an id that is not
pending or sent twice), and the callback never allows what no `permission_response` asked for; the
`odd_tool_input` script; a script recorded from a real session replays through the fake; lint green.

### v0.8 — Files

**Status:** ⏳ planned.

**Goal:** read what the agent wrote without leaving the application, and see every change made in
parallel — by the agent, in VS Code or in the terminal — before a view updates.

**Tasks:**
- `app/server/files.py`: `GET /api/tree?path=` (one folder; `.git` and ignored entries hidden) and
  `GET /api/file?path=` (content and type), both under the path rule.
- The code viewer: read-only, highlight.js, line numbers.
- Markdown: markdown-it with tables and code blocks, a toggle to the source, relative links to Markdown
  files opened inside the application, a link to a web address handed to the operating system; raw HTML is
  not rendered.
- `app/server/events.py` (ARCHITECTURE §Change detection): the file index (path, size, modification
  time, content hash), built at start and kept by a filesystem watcher and a periodic rescan; the git
  snapshot (branch, HEAD, branches, tags, uncommitted changes, ahead/behind as of the last fetch), read
  again when the git directory changes, a linked worktree's own and common directories included; the
  change set against the baseline, each file change marked as the agent's or as made outside Praxora.
- `WS /ws/events`: `changes` out, `update` in. The page shows the update notice and never updates a view
  before `update`.
- Open in VS Code on every file: `GET /api/file` returns the file's `vscode://` link
  ([DEPLOYMENT.md](DEPLOYMENT.md) §Open in VS Code); the server starts no program.
- The rows of the new routes and socket in `access.toml`, as ACCESS.md lists them.

**DoD:**
- (Manual, owner) Stoa's tree opens folder by folder with ignored files hidden; a spec document renders
  with its tables, and a relative link in it opens the linked document.
- (Manual, owner) A file edited in VS Code while Praxora is open shows in the update notice as made
  outside Praxora; the open file changes only after Update.
- (Manual, owner) An agent's edit shows in the notice as the agent's.
- (Manual, owner) A branch switch or a commit made in the terminal shows in the notice.
- (Manual, owner) Open in VS Code opens the file there.

**Tests:** unit — against a temporary repository and a linked worktree of it: `.git` and ignored entries (a
`.gitignore`, `.git/info/exclude`, a global excludes file) hidden, file types, the path rule (`..`, an
absolute path, a symlink out — rejected) as a contract; the change set between two snapshots (a file added,
modified, deleted; an ignored file skipped; a new commit, a branch switch, a tag); a change the watcher missed
found by the rescan; the baseline moved only by `update`; the change set sent again on reconnect; the
`vscode://` link built from the resolved path, and none for a path outside the project; the events socket
refusing a request without the token; the file index, the tree and the change set at the size of their limits
plus one, in a generated repository, with no timing assertion; lint green.

### v0.9 — Commits

**Status:** ⏳ planned.

**Goal:** see what landed, and what the agent changed since the last commit.

**Tasks:**
- `app/server/git.py`: `GET /api/git/log?skip=&limit=` (hash, date, author, subject, tags, branch; in pages),
  `GET /api/git/commit/{sha}` (changed files and a unified diff per file), `GET /api/git/status` (uncommitted
  changes as a diff, new files included). These routes write nothing and change no git state (ACCESS.md); git
  changes go through the chat or the terminal.
- The Commits tab: history loaded in pages, the commit view with diff2html, the working tree.
- The rows of the three routes in `access.toml`.

**DoD:**
- (Manual, owner) Stoa's history pages back to its first commit; a commit shows its files and diffs; an
  agent's uncommitted edit shows in the working tree.
- No commit, checkout, reset or push can be done from the interface.

**Tests:** unit — against a temporary repository with commits, a tag and a branch: log paging, a commit's
diff, the status diff with a new file, an invalid sha rejected, a repository with no commit, a detached HEAD;
each route leaves the repository unchanged, as the access table lists; lint green.

### v0.10 — Terminal

**Status:** ⏳ planned.

**Goal:** real shells in the project folder.

**Tasks:**
- `app/server/term.py` (ARCHITECTURE §Terminal): each terminal is the user's login shell on its own PTY
  in the project root, a session on the server. `GET /api/terminals`, `POST /api/terminals`,
  `DELETE /api/terminals/{id}`; `WS /ws/term/{id}` for input, output and resize. A page that connects
  reattaches to the same shell and gets its recent output from a scrollback buffer. No SSH.
- The Terminal tab: xterm.js with colours and resize; several terminals, each opened and closed by the
  owner. The shells keep running when another tab is shown or the page reloads.
- Every terminal is killed when the window closes.
- The rows of the new routes and socket in `access.toml`, as ACCESS.md lists them.

**DoD:**
- (Manual, owner) An interactive program (an editor, a pager, `claude`) works in the Terminal tab, with
  colours and resize.
- (Manual, owner) Two terminals run at the same time; closing one leaves the other running.
- (Manual, owner) Switching to another tab and back, or reloading the page, keeps the shells and their
  output.
- (Manual, owner) Closing the window leaves no shell process behind.

**Tests:** unit — a PTY starts in the project root, input reaches the shell and its output comes back, resize
reaches the PTY, two terminals stay apart, `DELETE` kills only its own shell, a second connection reattaches
to the same shell and gets the scrollback, every shell is killed when the server stops; a terminal route or
socket without the token is refused; lint green.

### v0.11 — Chat: comfort

**Status:** ⏳ planned.

**Goal:** the chat matches the VS Code extension for daily work.

**Tasks:**
- `GET /api/sessions`: the project's sessions, taken from the SDK's `list_sessions`, with resume
  (`resume`, which sends the resumed session's earlier messages, read with the SDK's
  `get_session_messages`) and new; the session id comes from the first system message.
- Stop: `interrupt` ends the running turn.
- `@` mentions: `GET /api/files/search?q=`, a fuzzy search over the file index (v0.8).
- The rows of `GET /api/sessions` and `GET /api/files/search` in `access.toml`.
- Second priority: the turn's todo list and its token usage.

**DoD:**
- (Manual, owner) Yesterday's Stoa session resumes with its history.
- (Manual, owner) Stop ends a long turn at once.
- (Manual, owner) `@` finds a file by a fragment of its name and puts its path in the prompt.

**Tests:** unit — with the fake SDK client: resume by session id with its earlier messages sent, `interrupt`;
the `stop_while_pending` script (TESTING.md §What is faked); a long script (thousands of deltas, hundreds of
tool calls) replayed complete and in order to a page that reconnects; the fuzzy search over plain data; lint
green.

### v0.12 — Chat: model, effort and context

**Status:** ⏳ planned.

**Goal:** the owner chooses the model and the effort of the chat, and sees how full the session's context is.

**Tasks:**
- The model: `set_model` on the chat socket calls the SDK's `set_model`, from the next turn on. The selector
  offers the models the SDK's server info lists, or the aliases `default`, `opus`, `sonnet` and `haiku` when
  it lists none; `session` carries the current model and the list.
- The effort: `set_effort` on the chat socket, one of `low`, `medium`, `high`, `xhigh` and `max`, or the
  CLI's default. The SDK takes `effort` only when the session connects, so the server reconnects the session
  with `resume` before the next turn; the history stays.
- The context: on connect, after a resume and after each turn, the server reads the SDK's
  `get_context_usage` and sends `context`: the tokens used, the limit, the percentage and the categories.
- The page: the model and effort selectors in the prompt box's footer, beside the permission mode, and the
  context meter with its categories on demand, as the design adoption (v0.1) draws them.

**DoD:**
- (Manual, owner) A model chosen in the middle of a Stoa session answers the next turn, and the history
  stays.
- (Manual, owner) An effort chosen between turns applies to the next turn, and the history stays.
- (Manual, owner) The context meter grows during a long session and falls after `/compact`.

**Tests:** unit — with the fake SDK client: `set_model` reaches the client; `set_effort` reconnects with
`resume` and the new `effort` between turns, never during one; `context` from a canned `get_context_usage`
answer; an unknown model or effort is `bad_request`; lint green.

### v0.13 — Chat: commands, files and images

**Status:** ⏳ planned.

**Goal:** the prompt box offers the slash commands and skills by name, and takes files and images; one
command puts the delivery pipeline's skills into a project, so that the list offers them there too.

**Tasks:**
- The `/` list: typing `/` at the start of the prompt opens the commands the SDK's server info lists —
  Claude Code's own commands that work in the session, and the project's and user's skills and commands —
  with their descriptions and argument hints, best match first. The server sends them as `commands` on
  connect and after a resume or a new session.
- `POST /api/attachments`: the page uploads a file the owner attaches with Attach, drops onto the chat or
  pastes; the server keeps it as `~/.praxora/attachments/<id>/<name>` and returns its id and kind. Its row in
  ACCESS.md and `access.toml`.
- `prompt` takes `attachments`: an image (PNG, JPEG, GIF, WebP) goes to the SDK as an image block of the
  message; any other file is named in the message by its kept path, and the agent reads it with its own Read
  tool.
- The page: the `/` list, the Attach button, the drop target and the attachment chips above the prompt box,
  as the design adoption (v0.1) draws them; the attachments shown with the message in the conversation.
- `praxora pipeline status <path>` and `praxora pipeline install <path>`
  ([features/pipeline-install.md](features/pipeline-install.md), decided 2026-12-06, D-030): the delivery
  skills, the testing skills and the `decision` skill, the configuration's and the guide's templates (written
  only when absent) and the manifest `.claude/pipeline/installed.json`, copied from the running Praxora into a
  project's `.claude/`. The plan is printed first; a skill file the owner changed is kept unless the owner
  takes the release's; Stable and Dev install onto any branch, the default branch included (D-076). It reads
  git and never changes the repository or commits. The skills and the templates become package data of the
  `praxora` package, and the decision log and the run monitor's emitter (`tracking/decisions/`,
  `tracking/tracker/`) modules of it with their commands, so that Stable installs them and the skills can call
  them in any project.
- The manifest's format in ARCHITECTURE §Contracts and CONTRACTS.md, pinned by a test; the command's line in
  ACCESS.md, beside the writes outside a project; the command in CLAUDE.md §Delivery workflow.

**DoD:**
- (Manual, owner) On a branch of Stoa, `praxora pipeline install` from Dev prints its plan and writes the
  skills, the templates and the manifest.
- (Manual, owner) `/` lists Claude Code's commands and Stoa's skills; a skill chosen from the list runs.
- (Manual, owner) A screenshot pasted into the prompt box reaches the agent, which describes it.
- (Manual, owner) A PDF from outside the project, attached, is read by the agent.
- An install leaves the project's HEAD, index and branches as they were.

**Tests:** unit — with the fake SDK client: `commands` from a canned server info; the `/` filter over plain
data; the upload's kinds and limits and where it is kept, under a temporary home folder; a prompt with an
image builds an image block, and one with another file names its kept path; an unknown attachment id is
`bad_request`; the pipeline's plan over plain data (a fresh project, an update, a changed file kept or taken,
a project's own skill with a pipeline skill's name, the configuration present and absent, a stale plan refused); integration — an install into a temporary git repository
writes only the plan's files and leaves HEAD and the index unchanged; contract — the manifest's format, and
the package data holds every skill of `.claude/skills/`; lint green.

### v0.14 — Documents

**Status:** ⏳ planned.

**Goal:** any spec document or report opens in two clicks.

Its owner trial opens the documents of a Stoa phase, so it waits for Stoa's first phase, shipped from the
application once v0.13 is released (v0 §Development on Stoa). The trial's `ops` issue depends on that step.

**Tasks:**
- `app/server/documents.py` and `GET /api/documents?q=`: the groups (Specification, Issues, Execution
  reports, Reviews, Release notes, Project guides) and the view by roadmap phase.
- `.praxora/documents.yaml`: each group mapped to path patterns; the defaults cover both layouts in use
  (`specification/` with `specification/implementation/`, and Lumi's
  `specification/roadmap/implementation/`).
- The Documents tab: the groups; one phase's issues file, execution report and review side by side; a
  recent list; a search by title (`q`).
- The row of `GET /api/documents` in `access.toml`.
- From the chat: an Open button on a tool card that wrote or edited a Markdown document; file paths in the
  agent's replies are links.

**DoD:**
- (Manual, owner) Every document of a Stoa phase opens from the Documents panel.
- (Manual, owner) Any spec document or report opens in two clicks.

**Tests:** unit — grouping over a temporary repository with and without `documents.yaml`, the phase view,
patterns that cannot reach outside the project, the search by title; lint green.

### v0.15 — Decision tracker, simplified

**Status:** ⏳ planned.

**Goal:** every question an agent asks is in one list with its answer.

The decision log of v0.3 already holds the records, and the delivery skills write to it. This phase gives it
to the agent and the owner in Praxora's page; there is no event log of decisions yet (ARCHITECTURE
§Decisions, simplified).

**Tasks:**
- `app/server/decisions.py`: reads and appends through the decision log of v0.3 (`tracking/decisions/`, the
  record, `.praxora/decisions.jsonl` and `specification/DECISIONS.md` as v0.3 left them); it is the first
  import from `tracking/` into `app/`. Praxora never commits the two files; they are committed with the
  work.
- Two custom tools given to the session through the SDK: `request_decision` pauses for the owner's
  answer, and takes the recommended option with its reason; `record_decision` logs a decision the agent made
  itself.
- The session is told, by a line appended to its system prompt, to put every question for the owner
  through `request_decision` and to log its own decisions through `record_decision`.
- While `request_decision` waits, the chat shows the question with a link to it (`decision_request`, sent
  again on reconnect).
- From the owner: a Record decision button on any chat message, and a form in the panel.
- The Decisions tab: the open queue on top with answer buttons, the recommended option marked; below it the
  history, filtered by document and status. It is live: each appended record arrives as `decision` over
  `/ws/events`, without Update.
- `GET /api/decisions`, `POST /api/decisions`, `POST /api/decisions/{id}/answer`. The two POST routes
  write only `.praxora/decisions.jsonl` and `specification/DECISIONS.md`, as ACCESS.md lists; their rows in
  `access.toml`.
- The change set marks the writes of the decision routes and tools as Praxora's own (`by: "praxora"`).

**DoD:**
- (Manual, owner) Every question an agent asked during a week is in the list with its answer.
- (Manual, owner) All decisions of the next Stoa phase are in the tracker.

**Tests:** unit — the routes append through the decision log of v0.3 (an answer to a record that is not open and
a supersede of an open one refused, `DECISIONS.md` generated again after each), both custom tools with the fake
SDK client (`request_decision` waits until it is answered, and its recommendation reaches the record and
`decision_request`), `decision_request` sent again on reconnect, a `decision` message for each appended record,
the appended system prompt line in the session options; lint green.

### v0.16 — Execution tracker

**Status:** ⏳ planned.

**Goal:** the panel matches the roadmap and the release tags with no manual input.

The tracker is derived from files and git only (ARCHITECTURE §Execution tracker).

**Tasks:**
- `app/server/roadmap.py` and `GET /api/roadmap`: the headings and Status lines of
  `specification/ROADMAP.md`, the implementation folder and the release tags.
- The tree: version, then phase, each Planned, In progress or Completed, derived from the artifacts (the
  release tag, then the issues file); the phase's Status line beside it, and a mismatch flagged.
- Per phase: whether the issues file, the execution report, the review and the release tag exist, each
  linked to the Documents panel or to the commit; the issue count from the issues file's summary table;
  phases released out of the total.
- A changed file or a new tag reaches the tracker through the update notice (v0.8). Read-only.
- The row of `GET /api/roadmap` in `access.toml`.

**DoD:**
- (Manual, owner) The tracker shows Stoa's roadmap with statuses that match its release tags.

**Tests:** unit — the roadmap parser over fixtures (versions, phases, Status lines, and lines it does not
read, such as a "Depends on" line, skipped), the status derived
from the artifacts, a Status line that disagrees with them flagged, the issue count from a summary table,
the release tags of a temporary repository; lint green.

### v0.17 — Run panel

**Status:** ⏳ planned.

**Goal:** the owner follows a pipeline run of the open project in Praxora's own page while it runs.

The run monitor of v0.4 shows a run on its own dashboard page. This phase shows the same log in the page,
for the open project (ARCHITECTURE §Run panel). The server reads the project's runs folder and reduces each
run with the tracker's reducer (`tracking/tracker/`, standard library only). Besides the decision log
(v0.15), this is the one import from `tracking/` into `app/`; `tracking/` still imports nothing from
`app/`. In v0 the runs folder is `tracking/runs/` in the project root, the layout of this repository; from
v1 it is the folder the plugin's configuration names. The dashboard keeps its charts until v3.1 brings them
into the panel.

**Tasks:**
- `app/server/runs.py`:
  - the open project's runs folder, and the run list: id, command, plan, start, end and status, newest
    first, with the active run (`current`) marked;
  - one run's state from the tracker's reducer: the run header (the deepest running node and the ETA
    range), the KPI row, and the run tree (version, phase, step, wave, issue), with each issue's fork,
    attempts, send-backs and merged commit;
  - a malformed line is set aside and counted, never fatal; a log being written is read up to its last
    whole line;
  - it never writes the runs folder and runs no git.
- `GET /api/runs` and `GET /api/runs/{run_id}`. A `run_id` must match `run-YYYYMMDD-HHMMSS` and name a
  folder inside the runs folder.
- Live updates: the server watches the runs folder (the watcher and the periodic rescan of v0.8) and sends
  `run` with the run's new state over `/ws/events`, at most once a second per run. The Run panel shows it
  at once: a run's log only grows, and the panel follows a run as the chat follows a turn. The update
  notice still covers the project's files and git; the runs folder is gitignored and is not in the change
  set.
- The Run panel (UX.md UC-28, UC-29):
  - the run list;
  - the run header, the KPI row and the run tree with the waves and the forks;
  - from an issue, its merged commit in Commits; from a phase, its issues file in Documents.
- The rows of the two routes in `access.toml`, as ACCESS.md lists them: they write nothing and run no git.
- The routes and the `run` message as CONTRACTS.md gives them.

**DoD:**
- (Manual, owner) A synthetic run replayed into the open project's `tracking/runs/` shows in the Run panel
  as it is written: the run header, the KPI row and the tree with waves and forks. They show the same state
  the dashboard of v0.4 shows for the same log.
- (Manual, owner) During the owner's trial of this phase, Dev with this repository open (it must be in the
  projects folder) shows in its Run panel the run that is shipping the phase, held at the trial step.
- (Manual, owner) A project without a runs folder shows the empty state, which names the folder.
- `tracking/` imports nothing from `app/`, and `app/` imports from `tracking/` only the decision log and the
  tracker's reducer;
  `uv run ruff check .` and `uv run pytest` run green.

**Tests:** unit — the run list and one run's state over the golden fixtures of v0.4 (the state equals the
tracker reducer's; waves, forks, sent-back issues, an aborted run), a malformed line set aside, a log read
while it is written, a `run_id` that does not match the pattern or leaves the runs folder refused, the
`run` message at most once a second, the missing folder; the access test with the two routes; the import
rule; lint green.

### v0.18 — Pipeline panel

**Status:** ⏳ planned.

**Goal:** the owner installs or updates the delivery pipeline in the open project from a panel, with one
button.

The command of v0.13 installs the pipeline from a terminal; this phase gives it the Pipeline panel
([features/pipeline-install.md](features/pipeline-install.md), decided 2026-12-06, D-030). The panel and the Spec
panel of v0.19–v0.20 look as the owner's second handoff from Claude Design shows, made from
[design/brief-update-v0_18.md](design/brief-update-v0_18.md) and adopted here. v1.1 adds onboarding to the
panel, and v1.3 turns Install into the plugin's installation.

**Tasks:**
- The adoption of the second handoff: the owner's mocks of the Pipeline and Spec panels in their own folder
  in `specification/design/`, and the README's notes (what each file is, where the mocks differ from UX.md
  and which one wins). Done before the phase, on 2026-12-06: the mocks in `design_handoff_praxora_v0_18/`,
  the notes in the README, and both panels on the static page in `app/web/`, on sample data; the phase
  connects the Pipeline panel to the server, and v0.19 and v0.20 the Spec panel.
- `app/server/pipeline.py`, over the pure logic of v0.13: `GET /api/pipeline`, `POST /api/pipeline/plan` and
  `POST /api/pipeline/install`, in the shapes of CONTRACTS.md; their rows in `access.toml`. The plan is
  written nowhere; the install takes the plan's id and the owner's choices, and refuses a plan the project has
  outgrown (`stale_plan`). The v0.1 page's state of a project not on a trial branch goes, with its screen's
  drift baseline: the install takes any branch (D-076).
- The Pipeline panel (UC-36): the status; Install or Update; the plan in a dialog, file names as text; for
  each skill file the owner changed, Keep, Take or Diff, the diff shown as in Commits; Confirm. Its entry in
  the rail.

**DoD:**
- (Manual, owner) The README adopts the mocks of both panels: each file named, and each difference from
  UX.md settled.
- (Manual, owner) On a branch of Stoa, Install shows the plan and writes the skills, the templates and the
  manifest; the `/` list then shows the skills.
- (Manual, owner) After a skill file is changed by hand on that branch, Update offers Keep, Take and Diff, and
  keeps the owner's file on Keep.
- The routes write only what ACCESS.md lists, and an install leaves HEAD, the index and the branches as they
  were; `uv run ruff check .` and `uv run pytest` run green.

**Tests:** unit — the routes over the logic of v0.13 (the status, a plan written nowhere, an install with
the owner's choices, `stale_plan`); integration — an install through the route into a
temporary git repository writes only the plan's files and leaves HEAD and the index unchanged; contract —
the routes' shapes and the access test with the three routes; page — the panel's states (not installed,
installed, an update, changed files, an incomplete configuration, an error) and the plan dialog, file names
rendered as text, no outside request; lint green.

### v0.19 — Design options

**Status:** ⏳ planned.

**Goal:** one design question becomes two or three worked options, a comparison, a recommendation and the
owner's recorded choice, started from the Spec panel and written into the specification.

The `design-options` skill ([features/design-options.md](features/design-options.md), placed here
2026-12-06): a phase written in full from its outline line, a new feature placed in the roadmap, or an open
record of the decision log decided. Fresh read-only architects each design one option; the session rates
them on seven criteria and recommends one; the owner chooses. Its first real use is writing v1's phases in
full, at the end of v0.

**Tasks:**
- `.claude/skills/design-options/SKILL.md`, project-independent, as the feature document gives it. The
  method (options, gates, criteria, decision rule) and the dependency check in one file of the skill, which
  `spec-from-concept` (v0.20) reads too.
- `spec.features` in the configuration; the guide's **Design** section (Praxora's thresholds and order of the
  criteria); the guide's **Writing a version** section names `/design-options vA.B`; `KEYS` and
  `GUIDE_SECTIONS` in the contract test; CONTRACTS.md §The pipeline configuration.
- A specification skill's run in the run monitor's log: `run.start` with the skill's steps as its plan,
  `step.start`, `step.held` while the owner answers, `step.end`; a step's scope is `step` alone. The
  tracker's reducer and the dashboard take such a run (CONTRACTS.md §The event log).
- The runs routes read the open project's runs folder from its configuration (`runs.dir`), and
  `tracking/runs/` when it has none.
- `request_decision` takes `detail`, Markdown shown with the question (the comparison table) and rendered
  without raw HTML; `decision_request` carries it. The log does not keep it; the design document does.
- The Spec panel (UC-37): Design options with its target (a phase, a feature and its idea, or an open
  record), which sends the skill's command to the chat; the run's steps as they happen; the open question
  with its comparison, the recommended option marked, and its answer; the design document and the commit
  when the run ends. Its entry in the rail.
- `*-design.md` in the default groups of `.praxora/documents.yaml`; ARCHITECTURE §Delivery pipeline;
  CLAUDE.md §Delivery workflow.
- The skill file and its evals written with `skill-creator` (docs/ANTHROPIC-ENGINEERING-SKILLS.md P12); the
  evals need the real model, so the owner runs them, outside the gates.
- From this phase a design question goes through `design-options`. Until now `engineering:architecture` was
  run by hand, with only the decision recorded in the decision log (P6); CLAUDE.md §Delivery workflow says
  so.

**DoD:**
- (Manual, owner) From the Spec panel, Design options on an open record gives three options that differ, a
  comparison in which every cell has a level, a fact and its evidence, and a recommendation that names the
  criterion that decided it; the owner's choice answers the record, and each place that names its id holds
  the result. No file under `sources` changed.
- (Manual, owner) Design options on v1's first outline phase writes it in full, answering the questions of
  the guide's **Writing a version** section, and `/test-plan` then runs on it without asking for a missing
  section.
- (Manual, owner) The run's steps show in the Spec panel as they happen, and a step that waits for the owner
  shows as held.
- `uv run ruff check .` and `uv run pytest` run green.

**Tests:** contract — the skill reads the configuration and names no project value; `spec.features` exists;
the guide has a **Design** section and a skill sends the reader to it; a specification skill's events pass
the schema; unit — the tracker's reducer over a golden specification-skill run (steps at the top, a held
step), the runs folder from a project's configuration, `detail` carried by `decision_request`; page — the
Spec panel's states (no run, a running step, a held step with its question, an ended run), the comparison
rendered as Markdown without raw HTML; lint green. No automated test runs the skill: that needs a real Claude
session, so its behaviour is the owner's check.

### v0.20 — Spec from concept

**Status:** ⏳ planned.

**Goal:** a project's concept, in any language, becomes the specification the pipeline builds from, in
English, from the Spec panel; the owner chooses from recommendations instead of answering questions.

The `spec-from-concept` skill ([features/spec-from-concept.md](features/spec-from-concept.md), placed here
2026-12-06): six steps, from the vision to the design brief, each ending with its diff and one commit, and
decision tables answered at once. It is written from two runs on Stoa: the proof of concept before v0.5 and
the owner's run after v0.13 (§Development on Stoa). The owner tries it on a Stoa branch made from the commit
that holds only the concept: the specification, and from it the code, are generated there from scratch, and
the owner makes the branch and deletes it after the trial (`owner-trial` makes none, D-075).

**Tasks:**
- `.claude/skills/spec-from-concept/SKILL.md`, project-independent; it reads the method and the dependency
  check of v0.19.
- The templates of VISION, ARCHITECTURE (with the repository layout and the page's folder), ROADMAP (its
  first phase the static page, as v0.1 here), the screens and use cases, CONTRACTS, ACCESS, DEPLOYMENT (with
  its section for when something goes wrong) and TESTING, with Praxora's values removed, installed with the
  pipeline (v0.13, v0.18).
- `spec.deployment` in the configuration; CONTRACTS.md §The pipeline configuration; `KEYS` in the contract
  test.
- Decision tables: `request_decision` takes a table, rows that share one `group`, each with its question,
  options and recommended option, and waits until every row is answered.
  `POST /api/decisions/groups/{group}/answer` answers a whole table at once; its row in `access.toml`.
- The Spec panel (UC-38, UC-39): Spec from concept with the concept files, which sends the skill's command
  to the chat; the steps as they happen, each with its commit; the open table with every row's
  recommendation, Accept all, and a change per row.
- ARCHITECTURE §Specification flow takes the skill's steps; v2's Spec panel extends this one.
- The skill file and its evals written with `skill-creator`, as in v0.19 (P12).

**DoD:**
- (Manual, owner) On a Stoa branch made from the commit that holds only the concept, Spec from concept
  writes, in English, VISION, ARCHITECTURE with the contracts, access, deployment and testing documents, the
  use cases, ROADMAP with its first version's phases in full, the design brief and the adoption of the
  owner's handoff (the owner may commit the handoff of the owner's run), and the configuration and the
  guide; the concept is in the frozen folder; `/test-plan` runs on the first phase and `/generate-issues`
  decomposes it.
- (Manual, owner) The first phase is the static page, as v0.1 here: made from the adopted handoff in the
  page's folder of the generated repository layout (as `app/web/` here), every first-version screen and state
  on sample data, no server and no request, in its DoD the owner's check of the page opened from the file next
  to the handoff, and in its Tests the design checks against the project's handoff (TESTING.md §The design
  checks). The page itself is built when the owner's run ships Stoa's first phase (§Development on Stoa): the
  branch of the trial is never pushed, so `ship-phase` does not run on it.
- (Manual, owner) Outside Step 1's constraints, every question was a row of a decision table, and Accept
  all answered a whole table at once.
- (Manual, owner) The check of Step 4 ran before the roadmap was written, and the dependency check before
  each of its levels.
- `uv run ruff check .` and `uv run pytest` run green.

**Tests:** contract — the skill and the templates name no Praxora value; the configuration has
`spec.deployment`; the group route's shape and the access test with it; unit — a table request waits for
every row, a group answered whole and with changed rows, a row that is not open refused, `DECISIONS.md`
after a group; page — the table with its recommendations, Accept all and a changed row, rendered as text;
lint green. No automated test runs the skill; its behaviour is the owner's check.

---

## v1 — Pipeline plugin

**Status:** ⏳ planned.

The delivery skills leave this repository and become one Claude Code plugin that any project installs.
Today they live in `.claude/skills/`; since v0.2 they name no project value and read
`.claude/pipeline/config.yaml` and `.claude/pipeline/guide.md` (ARCHITECTURE §Delivery pipeline; VISION
§Principles, project-independent). v1 packages them, and each project supplies those two files. The source is this repository's skills, adapted from
matrix-agora and of the same family as Lumi's. From v1 on, Praxora and Stoa both run the pipeline from the
plugin.

**Success criterion:** Praxora ships its own next phase, and Stoa ships one of its phases, from the same
plugin, with no skill file edited for either project.

**What it delivers:**
- The plugin: the delivery skills (`generate-issues` with its reconcile step, `upload-issues`,
  `execute-issues`, `review-and-fix-issues`, `release-version`, `harden-findings`, `ship-phase` with its
  wrappers `ship-phase-full-check` and `ship-phase-fastest`), the testing skills of v0.2 (`test-plan`,
  `owner-trial`, `test-audit`), the `decision` skill with the decision log of v0.3 (`tracking/decisions/`),
  the specification skills (`design-options` of v0.19, `spec-from-concept` of v0.20, `onboard-project` of
  v1.1), and the run monitor of v0.4 (the tracker, the hooks and the dashboard).
- The project configuration of v0.2 as the plugin's contract (issue prefix, gate commands, source directories,
  spec paths, the implementation folder, the decision log's paths and command, the runs folder, the checks a
  phase runs (`ship_phase_steps`) and how its issues run (`execute_issues`)), with what the plugin adds to it.
- Praxora's and Stoa's own `.claude/skills/` replaced by the plugin and one configuration file each.
- The pipeline started from Praxora's chat as a slash command; its results show in the Documents (v0.14)
  and Roadmap (v0.16) panels from files and tags, and its runs in the Run panel (v0.17), from the runs
  folder the configuration names.
- The tracker stays one package that the plugin and Praxora's server both use; where it is published is
  settled when v1 is written in full.

**Out of scope for v1:** the dashboard's charts in the Run panel, and the execution tracker fed by the event
log (v3); the statuses of decisions and criteria (v4); the farm, with one SDK session per executor (v5; the
skills' own waves of forks are already in the skills); a pipeline runner of its own beyond the chat.

**Phases** (an outline; each phase is written in full, with Goal, Tasks, DoD and Tests, before the version
starts):
- v1.1 — Onboarding: the `onboard-project` skill, which assesses a project against what the pipeline needs
  and adapts it ([features/project-onboarding.md](features/project-onboarding.md), placed here 2026-12-06),
  with its part of the Pipeline panel: Onboard, the readiness table and the run's log. Its `--assess` on
  matrix-agora gives v1.2 a second project's needs. `claude-code-setup` is run again on the onboarded project
  and its list compared with the skill's assessment (docs/ANTHROPIC-ENGINEERING-SKILLS.md P16); onboarding
  writes into the project's `CLAUDE.md` that its delivery work goes to the pipeline's skills first (P9).
- v1.2 — Configuration: the v0.2 configuration and guide checked against those needs, and the values the
  plugin adds (the run monitor's hooks and folder).
- v1.3 — The plugin: the skills packaged as one plugin, installed for Praxora and loaded by its chat
  sessions through the project settings; the Pipeline panel's Install (v0.18) and `praxora pipeline install`
  install it in a project and remove the copies of v0.13 that are unchanged
  ([features/pipeline-install.md](features/pipeline-install.md) §From v1.3); a change to a skill measured by
  a pipeline run on a small fixture project, with the real model and outside the gates
  (docs/TESTING-GUIDANCE.md G11), and by `skill-creator`'s evals; `plugin-dev`'s `plugin-validator` run on
  the packaged plugin and its `skill-reviewer` on each skill (docs/ANTHROPIC-ENGINEERING-SKILLS.md P12).
  Anthropic's `engineering` plugin stays outside it: a step uses one of its skills only where
  `optional_skills` names it (P8).
- v1.4 — Stoa on the plugin: Stoa's copies of v0.13 replaced by the plugin, and one Stoa phase shipped from
  the plugin.

Depends on: v0.

## v2 — Specification flow, visualized

**Status:** ⏳ planned.

The specification is where the pipeline starts: the vision or mission, the architecture, the roadmap and
the feature documents (ARCHITECTURE §Specification flow). v2 shows that flow in the Spec panel and records
no status of its own (decided 2026-12-04, D-015). The statuses arrive with the versions that can carry them: the
step running now with the event log (v3); the approvals, the approval gate, change proposals and the
intake answers as decision records with the decision tracker (v4).

**Success criterion:** the Spec panel shows the specification flows of Praxora and Stoa as they are in
their repositories, with no manual input.

**What it delivers:**
- The flow model: the steps of ARCHITECTURE §Specification flow (those of `spec-from-concept` since v0.20, then
  approval, change and reconcile) and the documents of each, taken from the spec paths in the project
  configuration (v1), so that Lumi's layout (`MISSION.md`) and Praxora's (`VISION.md`) both show.
- The Spec panel of v0.19–v0.20 extended: the flow step by step; for each document whether it exists, when
  it last changed and by which commit, with links to Documents and Commits.
- The reconcile record per phase: whether the spec was reconciled with the code before the phase, taken
  from the issues file's reconcile notes.
- Read-only, from files and git only, like the execution tracker (v0.16); a change reaches it through the
  update notice.

**Out of scope for v2:** which step runs now (v3); every status, the approvals, the approval gate, change
proposals and the guided intake (v4).

**Phases** (an outline; each phase is written in full, with Goal, Tasks, DoD and Tests, before the version
starts):
- v2.1 — The flow model: the steps and their documents from the project configuration, parsed over both
  layouts.
- v2.2 — The Spec panel: the flow, each step's documents and their history, the reconcile record.

Depends on: v1.

## v3 — Tracking

**Status:** ⏳ planned.

The run monitor of v0.4 records every run of the delivery skills in `runs/<run-id>/events.jsonl` and shows it
on its own dashboard page; v0.17 shows the open project's runs in Praxora's Run panel, and v1 packs the
monitor into the plugin, so every project's runs are recorded. v3 makes the log the source of Praxora's
trackers (ARCHITECTURE §Event log): the Run panel gets the dashboard's charts and the reconcile report, the
execution tracker and the Spec panel go live, and the log grows the event families the later versions need.
Two independent sources write the log, as they do from v0.4: the agent emits a skill event at each transition
in a skill, and Claude Code's settings-file hooks record every tool call, which the agent cannot skip. Git
adds what landed.

**Success criterion:** a `ship-phase` run on Stoa shows in Praxora's Run panel with the dashboard's charts and
in its Roadmap panel as it happens, step by step, wave by wave and issue by issue, and the reconcile report
explains every place where skill events, hook events and git disagree.

**What it delivers:**
- The Run panel (v0.17) in full: the dashboard's charts (the burn-down, the velocity, where the time went,
  the failure surface, the tests by phase, the review findings), each with its Table view, and the history
  across runs. The dashboard's own page stays for this repository's tooling.
- The reconcile report in the Run panel.
- The execution tracker (v0.16) shows live steps and issues instead of files and tags.
- The first statuses of the specification flow: `spec.*` events show in the Spec panel (v2) which step
  runs now and in which session.
- The `decision.*` and `criterion.*` event families defined for v4.

**Out of scope for v3:** decisions and criteria with their statuses, the release gate and the spec
approvals (v4); the farm's executors as sessions of their own (v5).

**Phases** (an outline; each phase is written in full, with Goal, Tasks, DoD and Tests, before the version
starts):
- v3.1 — The Run panel in full: the dashboard's charts, the history across runs and the reconcile report.
- v3.2 — Live trackers: the execution tracker and the Spec panel from the log; `spec.*` events.
- v3.3 — The `decision.*` and `criterion.*` families for v4.

Depends on: v2.

## v4 — Decisions and validation

**Status:** ⏳ planned.

The two trackers the product is for (VISION §Principles): every decision is a record with an author, and
an acceptance criterion counts as verified only when an independent record agrees with the agent's claim
(ARCHITECTURE §Decision tracker, §Validation tracker). Both are reductions of the event log (v3). The
specification flow gets its statuses here.

**Success criterion:** one Stoa phase is released through the release gate: every criterion verified or
waived, every decision of the phase in the tracker with its author and rationale, and the phase's spec
documents approved.

**What it delivers:**
- Decisions as `decision.requested`, `decision.made` and `decision.superseded` events. The decision log of
  v0.3 is migrated into them with its ids kept, and `specification/DECISIONS.md` is generated from the log.
- The sources that feed the queue by themselves: spec intake answers, approvals, consequential permission
  requests, ambiguous reconciles, held findings, contract changes, waivers, production releases.
- Who may decide: an agent decides only reversible matters inside the approved scope, and logs them;
  anything irreversible or scope-changing goes to the owner.
- The validation tracker: the acceptance criteria of the issues files with the statuses pending, claimed,
  verified, failed and waived; verified only when the hook and git agree; the evidence for each criterion
  type (functional, tests, contract, gates, manual).
- The release gate: a phase is not released while any criterion is neither verified nor waived; a waiver
  is an owner decision.
- The statuses of the specification flow: the specification skills of v0.19–v0.20 extended (decided
  2026-12-06, D-041), each answer a decision event, each document's approval as a decision, the approval gate
  (nothing is built from an unapproved spec), and change proposals with a diff, a reason and a status.
- The two-way interface: the open queue with one-click answers and the searchable history; the
  Validation panel; the statuses in the Spec panel.

**Out of scope for v4:** decisions and criteria from parallel agents (v5 adds the agent id to every
event).

**Phases** (an outline; each phase is written in full, with Goal, Tasks, DoD and Tests, before the version
starts):
- v4.1 — Decision events: the migration of the v0.15 file, the sources that feed the queue, the queue and
  the history over the log.
- v4.2 — Validation: criteria with statuses and evidence, and the Validation panel.
- v4.3 — The release gate and waivers.
- v4.4 — The specification flow's statuses: the authoring skills, approvals, the approval gate and change
  proposals.

Depends on: v3.

## v5 — Farm

**Status:** ⏳ planned.

The issues of one phase run in parallel, each in its own git worktree with its own agent session; the phases
themselves stay sequential (ARCHITECTURE §Agent farm). The skills already run a phase's waves as forks inside
one chat (ARCHITECTURE §Delivery pipeline); the farm moves the executors into Praxora, each a session of its
own that outlives the chat turn, shows in the Run tree and blocks only its own issue. The farm adds speed, so
it comes after the decisions and the validation the product is for.

**Success criterion:** a Stoa phase with independent issues runs with three executors at once, the merged
result passes the gates, and the Run tree shows every agent and its worktree.

**What it delivers:**
- The scheduler: it reads the dependency tree from the issues file; an issue is ready when all its
  dependencies are merged.
- Isolation: one worktree and one SDK session per executor; the session manager goes from one session to
  one per worktree.
- The merge queue: finished issues are integrated one at a time and the gates run again on the merged
  result; on a conflict or a red gate the issue goes back to its executor.
- The concurrency limit: per project, three executors by default; no spending limit (decided
  2026-12-04, D-005).
- Agent identity: every event carries the agent id and the worktree.
- The independent review: the reviewer runs in a fresh session that has not seen the implementation.
- The human in the loop: an agent's question goes to the decision queue and blocks only its own issue.

**Out of scope for v5:** several projects open at once and remote users (v6).

**Phases** (an outline; each phase is written in full, with Goal, Tasks, DoD and Tests, before the version
starts):
- v5.1 — Worktrees and the session manager.
- v5.2 — The scheduler and the merge queue.
- v5.3 — Agent identity, the independent reviewer and blocking per issue.

Depends on: v4.

## v6 — Server

**Status:** ⏳ planned.

The same server moves to a host and serves a browser; the pywebview window becomes one client among
others (ARCHITECTURE §From the prototype to the full version). Nothing is rewritten: authentication and
project isolation are added. Development moves from the Mac to an always-on Linux box, as Lumi's did
([DEPLOYMENT.md](DEPLOYMENT.md) §v6.1): the repositories, the projects folder, Docker with the
Stable and Dev containers and the logins live on the box, and the Mac keeps only the applications and VS
Code.

**Success criterion:** the owner develops Praxora and Stoa on the Linux box from the Mac's applications,
with nothing of either left on the Mac, and works on both from a browser on another machine, both projects
open at once, with the same panels as in the desktop window.

**What it delivers:**
- The Linux box and the containers, moved out of the prototype (decided 2026-12-04, D-007):
  - development moves from the Mac to the box;
  - the server runs in a Docker container per environment, Stable and Dev, published on the box's
    `127.0.0.1`;
  - the window becomes an application on the Mac, Praxora and Praxora Dev, which reaches its container
    through an SSH tunnel and reads the token over the same connection;
  - the projects folder is on the box's disk and mounted into the containers at the same path;
  - "Open in VS Code" opens a VS Code Remote-SSH window on the box;
  - the repositories and the logins move once ([DEPLOYMENT.md](DEPLOYMENT.md) §v6.1).
- Several projects open at once: one server holds several open projects, each with its own chat session,
  terminals and file index, and the page switches between them (decided 2026-12-04, D-017).
- The server on a host, reached over an encrypted connection; authentication takes the place of the launch
  token for a browser on another machine.
- Several users: for now every user can do everything; there are no roles or permissions (decided
  2026-12-04, D-004).
- How other users authenticate to Claude: Anthropic's approval to offer subscription login, or API keys
  (VISION §Open questions, D-048); decided before this version's phases are written.
- A security pass before this version's phases are written: `claude-security` builds the threat model again,
  for a server reached from other machines, and scans the tree; its findings feed the phases
  (docs/ANTHROPIC-ENGINEERING-SKILLS.md P13).
- Isolation: the terminals run in a container per user, or under strict access control.

**Out of scope for v6:** roles and permissions; deployment (v7).

**Phases** (an outline; each phase is written in full, with Goal, Tasks, DoD and Tests, before the version
starts):
- v6.1 — The Linux box and the containers: development moves from the Mac; the server in a Docker
  container per environment on the box, the window an application on the Mac reaching it through an SSH
  tunnel. The window and the server can then be at different versions: a protocol version the server sends
  first and the page checks, with a contract test (docs/TESTING-GUIDANCE.md G10).
- v6.2 — Several open projects in one server.
- v6.3 — Other machines and users: the encrypted connection for a browser, and authentication.
- v6.4 — Users and isolation: the terminals in a container per user.

Depends on: v5.

## v7 — Deployment

**Status:** ⏳ planned.

Code reaches an environment only through a gate, never by editing the environment in place
([DEPLOYMENT.md](DEPLOYMENT.md) §Projects' deployment). The deploy agent comes from Lumi: a small service on
the host, run on a timer. Its actions are `deploy.*` events in the event log.

**Success criterion:** a Stoa release reaches production after the owner's confirmation, and a rollback
to the previous tag works.

**What it delivers:**
- Green main goes to dev by itself: the deploy agent ships only a commit whose CI checks are green, in the
  project's existing CI.
- A release tag goes to production after the owner confirms; the confirmation is a decision record.
- Rollback is a redeploy of the previous tag.
- The Deploy panel: which tag runs where, the confirmations and the history of deploys.

**Out of scope for v7:** a CI system of Praxora's own (VISION §Non-goals).

**Phases** (an outline; each phase is written in full, with Goal, Tasks, DoD and Tests, before the version
starts):
- v7.1 — The deploy agent: the environments, green main to dev, `deploy.*` events.
- v7.2 — Production: the owner's confirmation, rollback and the Deploy panel.

Depends on: v6.

## v8 — SDLC improvements

**Status:** ⏳ planned.

The parts of the AI SDLC target ([AI-SDLC-FACTORY.md](../docs/ai-sdlc/AI-SDLC-FACTORY.md)) that no earlier
version builds, as [PRAXORA-SDLC.md](../docs/praxora-sdlc/PRAXORA-SDLC.md) §23.2 lists them, in one version
(decided 2026-12-11, D-087). They change the delivery skills of the plugin (v1) and the decision log, and they
come last because they build on what the earlier versions bring: the gate records of v4, the executors and the
blocking per issue of v5, the other users of v6 and the deploy agent of v7.

**Success criterion:** a Stoa story runs the whole flow of the target: each task validated by a person before
its pick; the story reviewed before its acceptance; a change request analysed, triaged and routed; the deploy
tested in its environment and reported; and each of the gates G5–G8 a record, answered by a holder of its role.

**What it delivers:**
- The story's order: the story review & fixes (step 6.6) runs before Deploy & Test (station 7) and the
  acceptance (station 8), so that the acceptance tries reviewed code; a new task inside the story being built
  (`/generate-issues --append`), its tasks joining the next wave of `/execute-issues`.
- Change requests: a skill that reads a bug or a request against the code and the specification and proposes
  its route (a fix in the story being built, a task of the next story, a new story); the triage by the PO and
  the SA as a decision record of its own kind; the change request as a work item with the statuses New,
  Analysed, Triaged and Routed, kept in the story's changes file.
- Gate records and the validation of each task: the Manual Validation (step 6.5) of each task by the ENG
  before its pick, from the test plan's manual checks, blocking only its own task; G5 (the test plan approved
  by the QE before the issues are generated), G6 (a task validated), G7 (the build verified at Deploy & Test)
  and G8 (the QE's acceptance of the testing report) as gate records, each opened by the step that needs it
  and each a switch of `ship_phase_steps`.
- Task agents: the fork of a task starts the Agent SDK's subagents for its code, its autotests and its
  documents, each a sub-task of the task, and joins their work into the task's one commit; a setting of
  `execute_issues`.
- Several people in the four roles: whether a person holds named roles, and a record is answered only by a
  holder of its role (D-088, due at v8.5; D-004 reopened).
- Tests in an environment: smoke and end-to-end tests after each deploy of v7, and a deploy report for each
  deploy, read by G7 and by the acceptance.
- L6 from the figures: at the end of each run, a report of the run monitor's figures across runs, with a
  proposed change of the pipeline configuration as an open decision.

**Out of scope for v8:** Jira (D-003: GitHub only); a CI system of Praxora's own (VISION §Non-goals); roles as
permissions of the server beyond who may answer a record.

**Phases** (an outline; each phase is written in full, with Goal, Tasks, DoD and Tests, before the version
starts):
- v8.1 — The story's order: the story review before the acceptance; a new task inside the story being built.
- v8.2 — Change requests: the impact skill, the triage as a decision record, the change request as a work
  item with its statuses.
- v8.3 — Gate records and the validation of each task: the Manual Validation before the pick; G5–G8 as gate
  records.
- v8.4 — Task agents: the subagents of a task's fork, as its sub-tasks.
- v8.5 — Several people in the four roles (D-088).
- v8.6 — Tests in an environment: the tests after each deploy, and the deploy report.
- v8.7 — L6 from the figures: the pipeline's rules proposed from the monitor's figures.

Depends on: v7.
