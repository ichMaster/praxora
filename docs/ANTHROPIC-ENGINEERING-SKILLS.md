# Anthropic's plugins and Praxora's delivery skills

What the skills of Anthropic's `engineering` plugin do, how each can help Praxora, how they map onto the
project's own delivery skills in `.claude/skills/`, and what to integrate (§1–§3); then Anthropic's other
plugins for development and which of them to use (§4). Written 2026-12-05. This file is
advice for the owner; it is not part of the specification, and nothing in it is decided until it reaches
ARCHITECTURE.md, TESTING.md, `.claude/pipeline/guide.md` or a skill file.

**The plugin.** `engineering` 1.2.0, author Anthropic, from Anthropic's `knowledge-work-plugins` catalog (also
the public repository `anthropics/knowledge-work-plugins`). It is written mainly for Cowork and works in
Claude Code. It is not installed in this repository: Claude Code downloads it from the owner's claude.ai
account into `~/.claude/plugins/synced/…/engineering~g2/`, and Anthropic updates it there without a commit
in this repository.

**What its skills are.** Each skill is one Markdown file of one or two pages: a list of steps and an output
format. None of them knows anything about the project; what they produce comes from the files Claude reads
and from what the owner says. The plugin also declares MCP servers (Slack, Linear, Asana, Atlassian, Notion,
GitHub, PagerDuty, Datadog and others); with them, some skills read pull requests, tickets or metrics by
themselves. Without them, every skill still works from the files and the terminal.

## 1. The skills, and how each can help Praxora

| # | Skill | What it does | How it can help Praxora |
|---|---|---|---|
| 1 | `engineering:architecture` | Writes an architecture decision record: context, decision, options with a table (complexity, cost, scalability, familiarity), trade-offs, consequences, follow-up actions. Also evaluates a proposed design. | The analysis for an open question before it is decided: the `Origin` check of [TESTING-GUIDANCE.md](TESTING-GUIDANCE.md) G7, VISION's open question on how other users authenticate (v6), the tracker's packaging in v1. The result is recorded the way Praxora records decisions (a "decided YYYY-MM-DD" line; the decision record from v0.14), not as an ADR file. |
| 2 | `engineering:system-design` | Designs a system in five steps: requirements, a high-level design, a deep dive (data model, API, caching, queues, error handling and retries), scale and reliability, trade-offs. | Little. Writing a version in full is a conversation that already asks these questions; the ones that must not be skipped (failure and recovery, state and restart, concurrency, limits) are kept as `.claude/pipeline/guide.md` §Writing a version (§2.2, row 2). |
| 3 | `engineering:code-review` | Reviews a diff, a pull request or a file in four dimensions: security (injection, XSS, CSRF, path traversal, SSRF, insecure deserialization, secrets), performance (N+1, quadratic paths, unbounded loops, leaks), correctness (edge cases, races, error handling), maintainability. Ends with a verdict. | A short generic review of one file or one change outside a phase. For a phase, `review-and-fix-issues` is deeper (§2). Its generic dimensions name a few checks the project's review list lacks (§3, P2). |
| 4 | `engineering:debug` | Debugs in four steps: reproduce, isolate, diagnose, fix. | A failure in daily use of Stable, a failed fork in `execute-issues`, a red gate after a merge, a failed owner check. Its report (expected and actual behaviour, steps, root cause, fix, the test that prevents it) is a format the pipeline's failure records lack (P3). |
| 5 | `engineering:testing-strategy` | Outlines a test strategy by layer (unit, integration, end to end) and by component type (API, data pipeline, frontend, infrastructure); lists what to cover and what to skip. | Little beyond TESTING.md, which is more specific. Two of its items are missing from TESTING.md: accessibility checks for the page, and idempotency tests for code that replays or appends records (P2). |
| 6 | `engineering:tech-debt` | Lists technical debt in six categories (code, architecture, tests, dependencies, documentation, infrastructure) and orders it by `(impact + risk) × (6 − effort)`, each scored 1 to 5. | Little. Its sweep between versions is the whole-tree review at each version boundary, and the findings no step fixes go to the owner as decisions, not into a scored list (§2.2, row 4; P5). |
| 7 | `engineering:documentation` | Structures a README, API documentation, a runbook, an architecture document or an onboarding guide. | Little. The procedures Praxora needs are written in DEPLOYMENT.md, in the project's style: the two copies, switching Stable, and §When something goes wrong (§2.2, row 5). |
| 8 | `engineering:deploy-checklist` | A checklist before, during and after a deploy, with rollback triggers decided in advance. | Little. The return to the previous Stable is done (P4); for v6.1 and v7, the checks after a deploy and the rollback triggers are the guide's question **Deploy and undo** (§2.2, row 6). |
| 9 | `engineering:incident-response` | Triage with SEV1–SEV4, status updates, a postmortem with a timeline and five whys. | Little. Praxora has one owner until v6, and a bug's block in the bug log holds what its postmortem holds, for a failure in daily use and for a failed run (§2.2, row 7). |
| 10 | `engineering:standup` | Turns commits, pull requests and tickets into "yesterday, today, blockers". | Little: there is no team and no stand-up. |

## 2. Mapping onto the delivery skills

### 2.1 The steps the pipeline has

Each row is one of Praxora's delivery skills, the Anthropic skill that covers the same ground, and what the
Anthropic skill can add. The Claude Code built-ins `code-review` and `security-review` are Anthropic's too,
though not part of the plugin; they appear where they overlap.

| # | Praxora skill | Step | Overlapping Anthropic skill | What it can add or improve |
|---|---|---|---|---|
| 1 | `ship-phase` | Runs the whole pipeline for a phase, a version or a range | — | Nothing. The run monitor (v0.3) already reports a run. |
| 2 | `test-plan` | Maps every DoD item and Tests line to a test or an owner check | `engineering:testing-strategy` | Accessibility as a page-layer item; idempotency as a unit-test item for the tracker's reducer, `decisions.jsonl` (v0.14) and the chat's replay. The mapping itself is already more precise than the plugin's plan format. |
| 3 | `generate-issues` | Splits a phase into issues with dependencies, reconciled with the code | `engineering:system-design` | For a phase that brings a new component (v0.5 the chat, v0.9 the terminals, v0.13 the documents), its deep-dive list asks how each issue handles errors and retries. The guide's Decompose section has no such question. |
| 4 | `upload-issues` | Puts the issues on GitHub with labels and dependencies | — (the plugin's Linear, Asana and Jira connectors) | Nothing. The pipeline is GitHub only (decided 2026-12-04). |
| 5 | `execute-issues` | Runs the issues in waves of forks, merges, reruns the gates | `engineering:debug` | A structured record of a failure: a failed fork, a conflict, a red gate after a merge. Step 4 now keeps the worktree and comments on the issue; it records no root cause. |
| 6 | `owner-trial` | The owner's checks on a Stoa trial branch | `engineering:debug` | The same failure record for a check the owner marks `failed`, next to the `fix(<area>): … (owner trial, PRAX-###)` commit. |
| 7 | `test-audit` | Checks the phase's tests against TESTING.md and the test plan | `engineering:testing-strategy`, `engineering:tech-debt` (its test-debt category) | Little. The audit's checks are stricter than both. |
| 8 | `review-and-fix-issues` | Reviews the phase, writes the ranked document, fixes the FIX NOW items | `engineering:code-review`; the built-ins `code-review` and `security-review` | The plugin's skill: checks the guide's Review section lacks (insecure deserialization, unbounded growth, quadratic paths, a maintainability pass). The built-in `code-review`: a second review that does not start from the guide's list, as an extra input (P7). Neither replaces the skill: neither writes the ranked document, fixes with regression tests or gates the release. |
| 9 | `harden-findings` | Fixes the HIGH and MEDIUM findings still open in the reviews | `engineering:tech-debt` | Nothing. What it does not fix (LOW findings, `DEFER → backlog` items) goes to the owner as decisions at the version boundary (P5). |
| 10 | `release-version` | Bumps the version, writes the changelog, tags, pushes | `engineering:deploy-checklist`; `engineering:documentation` | Done (P4): the report prints the way back, the install command with the previous release, and the notes mark a `Format change:`. From v6.1 and v7, rollback triggers for the box and for the projects' deployments, by the guide's question **Deploy and undo**. |

### 2.2 The work the pipeline does not cover

| # | Work | Anthropic skill | When it matters for Praxora |
|---|---|---|---|
| 1 | Deciding an open question | `engineering:architecture` | Whenever VISION or ARCHITECTURE has an open question; the result is recorded as the project records decisions |
| 2 | Writing a version in full | `engineering:system-design` | Not needed. The questions it asks are kept as `.claude/pipeline/guide.md` §Writing a version, in the project's words, for every version (decided 2026-12-06) |
| 3 | A failure in daily use, outside a run | `engineering:debug` | Not needed. A failure in daily use is a bug in the release's bug log, `specification/implementation/vA.B-bugs.md`, with what was expected, what happened, the steps, the cause, the fix and its regression test; `generate-issues` makes each open bug an issue (decided 2026-12-06) |
| 4 | A debt sweep between versions | `engineering:tech-debt` | Not needed. At each version boundary, before the next version is written in full, `/review-and-fix-issues` with no argument reviews the whole tree, the outdated dependencies are checked, and every finding still open (LOW, `DEFER → backlog`) goes to the owner as an open record in the decision log: which phase takes it, or none (`.claude/pipeline/guide.md` §Writing a version; decided 2026-12-06) |
| 5 | Runbooks | `engineering:documentation` | Not needed. The owner's procedures are in `specification/DEPLOYMENT.md` §When something goes wrong: return Stable to the previous release, a run that stopped half way, a window that hangs, a bug in Stable that blocks the work (decided 2026-12-06) |
| 6 | A deploy and its rollback | `engineering:deploy-checklist` | Not needed. When v6.1 and v7 are written in full, they answer the question **Deploy and undo** of `.claude/pipeline/guide.md` §Writing a version (what is checked right after a deploy, which result undoes it, the command); DEPLOYMENT.md already has the undo for each (decided 2026-12-06) |
| 7 | An incident and its postmortem | `engineering:incident-response` | Not needed. A failure in daily use, and a `/ship-phase` run that fails because of a skill, the guide or the configuration, is a bug in the bug log, whose block holds what a postmortem holds: what happened, the cause, the fix and its test (ARCHITECTURE.md §Testing and CI). For v6, who is told of a failure is a question of `.claude/pipeline/guide.md` §Writing a version (decided 2026-12-06) |
| 8 | A status report | `engineering:standup` | Not needed |

## 3. Proposal: what to replace, what to integrate

### 3.1 The constraints

- **The plugin is outside the repository.** It comes from the owner's claude.ai account, and Anthropic changes
  it without a commit here. A delivery skill that calls it would behave differently on another machine, for
  another account, or after an update nobody reviewed.
- **v1's success criterion** is that Praxora and Stoa ship phases from the same pipeline plugin "with no skill
  file edited for either project". The pipeline plugin must work for a project whose owner has never
  enabled Anthropic's plugin, so it cannot depend on it.
- **The Anthropic skills are generic templates.** Praxora's skills are written for their step, and know the
  specification, the access table, the gates and the owner's role. None of the plugin's skills is deeper on
  the same step.
- **Decisions have one format.** Praxora records a decision as a "decided YYYY-MM-DD" line, and from v0.14 as
  a decision record (ARCHITECTURE §Contracts). ADR files would be a second format.
- **Two skills for one request.** "Review this" or "write a test plan" now matches both a project skill and a
  plugin skill, and Claude may pick the plugin's.

### 3.2 The proposals

**P1. Replace none of the ten delivery skills.** Each one does more on its step than the plugin's skill:
`review-and-fix-issues` against `engineering:code-review` is the clearest case (the project's checklist, the
ranked document, the fixes with tests, the gate before release).

**P2. Move the useful checks into the project's own files, in the project's words.**
- `.claude/pipeline/guide.md` §Review, new questions:
  - Insecure deserialization: is every YAML file the server reads (`documents.yaml`, v0.13) loaded with a safe
    loader? Is a JSON body or a JSONL line size-limited before it is parsed?
  - Unbounded growth: do the session messages the server keeps for a reconnecting page (v0.5), a terminal's
    scrollback (v0.9) or the file index (v0.7) grow without a limit in a long session?
  - Quadratic paths: the change set between two snapshots, the fuzzy file search, the roadmap parser on a
    large file.
  - A maintainability pass: duplicated logic between modules, names that do not say what a thing is.
- TESTING.md, the Page layer: an accessibility check (every control reachable by keyboard and labelled), as a
  page test or as an owner check.
- TESTING.md, the Unit layer: idempotency, the same input replayed twice gives the same state, for the
  tracker's reducer, `decisions.jsonl` and the chat's replay.

Copy no text from the plugin; write the checks for Praxora. If text is ever copied, check the catalog's
license first.

**P3. A failure record in `execute-issues` and `owner-trial`.** When a fork fails, a gate goes red after a
merge or an owner check fails, the skill writes, in the execution report or in the Owner trial section:
expected and actual behaviour, the steps that reproduce it, the root cause, the fix, and the test that now
covers it. The format is the plugin's debug report, written into the skill's own templates.

**P4. Rollback in `release-version`** (done 2026-12-06). From the installed release on
(`release.installed.from`), the report prints, next to the install command for the new Stable, the same
command with the previous tag, so that a bad release is undone with one command; the release notes mark a
`Format change:` the previous release may not read. DEPLOYMENT.md §When something goes wrong, procedure 1,
uses it. When v6.1 and v7 are written in full, their
checks after a deploy and their rollback triggers answer the guide's question **Deploy and undo**;
`engineering:deploy-checklist` is not used.

**P5. The backlog as decisions.** The findings no step fixes (LOW, and `DEFER → backlog`) are not scored: at
each version boundary, after a review of the whole tree, each one goes to the owner as an open record in the
decision log, which phase takes it or none (`.claude/pipeline/guide.md` §Writing a version; decided
2026-12-06). The `(impact + risk) × (6 − effort)` score is not used: for a few findings it gives a precision the
estimates do not have.

**P6. Use `architecture` by hand, outside the pipeline; keep `system-design`'s questions in the guide.** Run
`architecture` when an open question is decided. Keep its analysis in the conversation, and record only the
decision, in the project's format. Add no `docs/adr/` folder. `system-design` is not used: the questions it
would ask when a version is written in full are `.claude/pipeline/guide.md` §Writing a version (decided
2026-12-06).

**P7. An optional second review.** `review-and-fix-issues` gets an opt-in flag (for example
`--second-review`) that also runs the built-in `/code-review high` on the phase's diff and merges its findings
into the same ranked document, without duplicates, each one checked like the skill's own. The guide's list
shapes what the skill looks for; a second review that does not start from it finds other things. It costs
another review's tokens, so it stays opt-in. The `max` and `ultra` levels are used only when the owner asks.

**P8. No dependency in the pipeline plugin (v1).** The v1 plugin names no Anthropic plugin skill and needs
none installed. What P2–P5 take from the plugin lives in the pipeline plugin's own skills or in a project's
`guide.md`.

**P9. Make the project's skills win for their own requests.** If Claude picks a plugin skill where a project
skill was meant, first make the project skills' descriptions name the requests they own ("review the phase",
"test plan for vA.B"). Turning the plugin off for this repository is a second option, to be checked first:
the plugin comes from the account, and a project setting may not reach it.

### 3.3 Not recommended

- Replacing `review-and-fix-issues` with `engineering:code-review` or `/code-review`: the project's checklist,
  the document, the fixes and the release gate would be lost.
- ADR files beside the decision record (P6).
- The plugin's Linear, Jira or Slack connectors in the pipeline: the pipeline is GitHub only.
- `standup` (there is no team; §2.2, row 8) and `incident-response` (the bug log holds what a postmortem
  holds; §2.2, row 7).

### 3.4 Order

| Proposal | Where | When |
|---|---|---|
| P1 Replace none | — | Now |
| P2 The checks, in the project's words | `guide.md` §Review; TESTING.md | Before the v0.4 review |
| P3 The failure record | `execute-issues`, `owner-trial` | Before v0.4's execution |
| P4 Rollback line | `release-version` | Done 2026-12-06 |
| P5 The backlog as decisions | `guide.md` §Writing a version | Done 2026-12-06; first used before v1 is written |
| P6 Architecture by hand; the version questions in the guide | `guide.md` §Writing a version | The guide section: done 2026-12-06. `architecture`: when a question is decided |
| P7 The second review | `review-and-fix-issues` | When the owner wants it; try it on one phase first |
| P8 No dependency | The v1 plugin | v1.3 |
| P9 Descriptions | The project skills' front matter | If the wrong skill is picked in practice |

## 4. Anthropic's other plugins for development

**The catalog.** `claude-plugins-official` is Anthropic's plugin catalog for Claude Code. It is already known
on the owner's Mac, as a copy in `~/.claude/plugins/marketplaces/claude-plugins-official`, read on
2026-12-05. It lists 316 plugins:
- 41 written by Anthropic, in its `plugins/` folder;
- 14 written by other vendors and kept in Anthropic's repository, in `external_plugins/`;
- the rest in the vendors' own repositories.

The claude.ai directory adds the `knowledge-work-plugins` set, to which `engineering` belongs. A plugin from
the catalog is installed with `/plugin install <name>@claude-plugins-official`. The descriptions below come
from the catalog and from the list of each plugin's files; the plugins' files were not read in full.

**What a plugin does inside Praxora.** Praxora's chat session loads the project and user setting sources
(ARCHITECTURE §Chat). A plugin enabled for the user is therefore also active in every chat Praxora opens, on
every project, with its skills, agents and hooks. A plugin with hooks is safer installed for one project
than for the user.

### 4.1 The plugins

The verdicts:
- **Use:** worth installing now or in the phase named.
- **Later:** worth it in the phase or version named, not before.
- **With care:** useful, but its hooks or its changes need checking first (§4.2).
- **No:** not for Praxora, with the reason.

**Review and code quality**

| # | Plugin | What it contains | For Praxora |
|---|---|---|---|
| 1 | `code-review` | `/code-review`: a pull-request review by several agents, with a confidence score per finding to drop false ones | **No.** The built-in `/code-review` covers the same, under the same command name. |
| 2 | `pr-review-toolkit` | `/review-pr` and six agents: `code-reviewer` (the project's guidelines and `CLAUDE.md`), `code-simplifier`, `comment-analyzer`, `pr-test-analyzer` (test coverage of a change), `silent-failure-hunter` (swallowed errors, bad fallbacks), `type-design-analyzer` | **Use, two agents.** `silent-failure-hunter` for the code where a lost error hangs the chat: the socket handlers, the SDK calls, the git subprocesses, the file watcher. `pr-test-analyzer` as a second opinion before `test-audit`. The other four overlap `review-and-fix-issues` and `/simplify` (P11). |
| 3 | `code-simplifier` | One agent that simplifies recently changed code | **No.** The built-in `/simplify` does this, and the review's `cleanup (/simplify)` home already names it. |

**Security**

| # | Plugin | What it contains | For Praxora |
|---|---|---|---|
| 4 | `security-guidance` | Hooks only, on `SessionStart`, `UserPromptSubmit`, `PostToolUse` and `Stop`: pattern warnings when a file is edited, a model review of the diff when a turn stops, a commit reviewer; more than 25 classes (injection, XSS, SSRF, secrets in code) | **With care.** It checks code at the moment it is written, which suits a server that guards a token, paths and an agent. It runs on every edit and every stop, in every fork of `execute-issues`, so it adds time and tokens to each, and it shares `PostToolUse` with the run monitor's hooks. Try it on one phase (P13). |
| 5 | `claude-security` | A scan by a team of agents: the attack surface, a threat model, each finding checked, patches checked by other agents; a GitHub Action for pull requests; triage of other scanners' results. Hooks on `PreToolUse`, `PostToolUse`, `PostToolUseFailure`, `PermissionRequest` and `UserPromptExpansion` | **Later, with care.** A threat model and a scan before v0.6.0, the first Stable, when the chat starts making real tool calls on Stoa, and again before v6, when the server is shared. Its `PermissionRequest` hook must be checked first: Praxora's approvals go through the SDK's callback and nothing may answer them for the owner (P13, P14). |

**Development workflows**

| # | Plugin | What it contains | For Praxora |
|---|---|---|---|
| 6 | `feature-dev` | `/feature-dev` and three agents: `code-explorer` (traces how a feature works), `code-architect` (a plan of files and data flow), `code-reviewer` | **No.** It is its own cycle (explore, design, build, review) beside `generate-issues` and `execute-issues`, without the issues, the gates or the owner's checks. |
| 7 | `code-modernization` | `/modernize` and 12 more commands, eight agents: assessment, business rules mined from old code, a plan, an upgrade or a rewrite with proof that behaviour is kept | **No.** Praxora is new code. |
| 8 | `ralph-loop` | A `Stop` hook that sends the same prompt again until the task is done | **No.** It runs outside the pipeline's gated steps, and its `Stop` hook would interfere with the run monitor. |
| 9 | `commit-commands` | `/commit`, `/commit-push-pr`, `/clean_gone` | **No.** The pipeline commits in its own format, one commit per issue on `main`; the built-in `/ship` covers pull requests. |

**Claude Code setup**

| # | Plugin | What it contains | For Praxora |
|---|---|---|---|
| 10 | `claude-code-setup` | One skill that reads a repository and suggests hooks, skills, MCP servers and subagents | **Use, once.** Its list is a check of the pipeline from outside; nothing is applied without the owner. |
| 11 | `claude-md-management` | An audit of `CLAUDE.md` and `/revise-claude-md`, which records what a session learned | **With care.** `CLAUDE.md` follows the project's own rules and is updated by `release-version`. Use the audit, and make the changes by hand. |
| 12 | `hookify` | Hooks from rules written in Markdown or found in a conversation; hooks on `PreToolUse`, `PostToolUse`, `Stop`, `UserPromptSubmit` | **With care.** It could enforce the pipeline's "never" rules: no `git reset --hard` beyond the one allowed case, no `git clean`, no printing `.env`. It shares events with the run monitor's hooks, and by P8 such rules belong in the v1 plugin itself (P14). |
| 13 | `plugin-dev` | Seven skills (plugin structure, hooks, commands, agents, skills, MCP, settings), agents `plugin-validator`, `skill-reviewer`, `agent-creator`, the command `/create-plugin` | **Later, v1.3.** `plugin-validator` on the packaged pipeline plugin, `skill-reviewer` on its skills, the hook skill for packaging the run monitor's hooks (P12). |
| 14 | `skill-creator` | Creating and improving skills, and measuring them with evals and repeated runs | **Later, v1.** Already available here as `anthropic-skills:skill-creator`. Its evals are a way to measure a skill change ([TESTING-GUIDANCE.md](TESTING-GUIDANCE.md) G11, P12). |

**Building on Claude**

| # | Plugin | What it contains | For Praxora |
|---|---|---|---|
| 15 | `agent-sdk-dev` | Agents `agent-sdk-verifier-py` and `agent-sdk-verifier-ts`, which check an Agent SDK application's configuration against the SDK's documentation; `/new-sdk-app` | **Use, v0.5 and v0.6.** `agent-sdk-verifier-py` on `app/server/chat.py` after each phase that changes it, as an input to the review (P10). |
| 16 | `mcp-server-dev` | Skills for building MCP servers (remote HTTP, MCPB, local) and MCP applications, with tool design patterns | **Later, v0.14.** The decisions phase gives the agent custom tools through the SDK (`request_decision`); its tool design patterns apply there. |
| 17 | `mcp-tunnels` | A private MCP server reached through an Anthropic tunnel | **No.** From v6.1 the Mac reaches the box through an SSH tunnel. |

**The page**

| # | Plugin | What it contains | For Praxora |
|---|---|---|---|
| 18 | `frontend-design` | A skill for building interfaces that do not look generic | **No.** The page's look comes from the approved design handoff in `specification/design/`; a second source of design would diverge from it. |
| 19 | `playground` | Interactive single-file HTML pages with controls and a live preview | **No**, or by hand only: a quick way to try a layout question before it goes to Claude Design. |

**Language servers**

| # | Plugin | What it contains | For Praxora |
|---|---|---|---|
| 20 | `pyright-lsp` | Pyright as a language server for `.py` files: type errors, go to definition, find references | **Use, now.** It gives Claude type errors and navigation in `app/` and `tracking/`. It needs the `pyright-langserver` command on the path (the npm package `pyright`). It is not a gate: ruff stays the lint gate, and adding a type-check gate is a separate decision (P10). |
| 21 | `typescript-lsp` | The TypeScript and JavaScript language server | **No.** The page is plain JavaScript in a few files, without a build. |
| 22 | Other language servers | `gopls`, `rust-analyzer`, `clangd`, `jdtls`, `kotlin`, `csharp`, `php`, `ruby`, `lua`, `swift` | **No.** Not Praxora's languages. |

**Reports and output styles**

| # | Plugin | What it contains | For Praxora |
|---|---|---|---|
| 23 | `session-report` | An HTML report of the sessions in `~/.claude/projects`: tokens, cache, subagents, skills, the most expensive prompts | **Use, by hand.** What a `/ship-phase` run costs, beside what the run monitor shows; useful for G11's measurements. |
| 24 | `receipts` | A report of what was shipped with Claude Code and each project's share of the usage | **No.** |
| 25 | `project-artifact` | A project status page published as a claude.ai artifact | **No.** The Roadmap panel (v0.15) and the run monitor show the status. |
| 26 | `explanatory-output-style`, `learning-output-style` | Output styles that explain choices or ask the user to write parts of the code | **No.** |

**Other vendors' plugins in Anthropic's repository**

| # | Plugin | For Praxora |
|---|---|---|
| 27 | `github` | **Installed, not working.** Its MCP server fails with "Authorization header is badly formatted". The pipeline uses `gh` and does not need it: fix its token or remove it, so that the error stops (P15). |
| 28 | `playwright` (Microsoft) | **By hand only.** Claude drives the page in a browser, useful to reproduce a page bug while debugging. The gates stay `pytest-playwright`, and checks in the window stay the owner's. |
| 29 | `context7` | **Optional.** Current documentation of FastAPI, xterm.js and other libraries while writing code. It sends the queries to an outside service. |
| 30 | `serena` | **No.** Code navigation over a language server; `pyright-lsp` covers it. |
| 31 | `gitlab`, `linear`, `asana` | **No.** The pipeline is GitHub only. |
| 32 | `terraform`, `firebase`, `laravel-boost` | **No.** Not Praxora's stack. |
| 33 | `telegram`, `discord`, `imessage`, `fakechat` | **No.** Message channels for Claude Code (`telegram` is installed from the account). |

**The `knowledge-work-plugins` set (claude.ai)**

| # | Plugin | For Praxora |
|---|---|---|
| 34 | Engineering | §1–§3. |
| 35 | Design | **Later.** Its accessibility audit is a way to write the page's accessibility checks (P2). |
| 36 | Product Management | **No.** Specifications and roadmaps follow Praxora's own format (VISION non-goals). |
| 37 | Data, Plugin Management, the rest | **No.** |

### 4.2 The proposals

**P10. Install `pyright-lsp` and `agent-sdk-dev` for this project now.** Install them for the project, not
for the user, so that they do not load in every Praxora chat. Run `agent-sdk-verifier-py` on the chat code
after v0.5 and after v0.6, and give its findings to `review-and-fix-issues` as an input.

**P11. Two agents of `pr-review-toolkit` as optional review inputs.** Use `silent-failure-hunter` on the
phase's diff in the review, and `pr-test-analyzer` before `test-audit`. As with P7, they are opt-in, and each
finding is checked and merged into the skill's own document; neither agent replaces a step.

**P12. `plugin-dev` and `skill-creator` for v1.** In v1.3, run `plugin-validator` on the packaged pipeline
plugin and `skill-reviewer` on each of its skills. When skill changes are measured (G11), use
`skill-creator`'s evals.

**P13. Security, in two steps.**
- `claude-security` (a threat model and a scan) once before v0.6.0, the first Stable, and once before v6. Its
  findings go into a review document as `review-and-fix-issues` writes them.
- `security-guidance` on one phase, installed for the project; measure the time and the tokens it adds to
  each fork before keeping it.

**P14. Check every plugin with hooks before it is enabled.** For `security-guidance`, `claude-security`,
`hookify` and anything else with hooks, check two things:
- that no hook answers a permission request in a Praxora chat (the rule: approval comes from the owner's
  answer or the mode the owner chose);
- that the run monitor's hooks still record every event.

The pipeline's "never" rules are better shipped as hooks of the v1 plugin itself than through `hookify`
(P8).

**P15. Fix or remove the `github` plugin.** Its MCP server fails at every start, and the pipeline does not
use it.

### 4.3 Order

| # | Proposal | When |
|---|---|---|
| 1 | P10 `pyright-lsp`, `agent-sdk-dev` | Now; the verifier after v0.5 and v0.6 |
| 2 | P11 `pr-review-toolkit` agents | From the v0.4 review, if the owner wants them |
| 3 | P12 `plugin-dev`, `skill-creator` | v1 |
| 4 | P13 `claude-security`, `security-guidance` | Before v0.6.0 and before v6; `security-guidance` on one phase |
| 5 | P14 The hooks check | Before any plugin with hooks is enabled |
| 6 | P15 The `github` plugin | Now |
