# Anthropic's plugins and Praxora's delivery skills

What the skills of Anthropic's `engineering` plugin do and how each can help Praxora (§1); how they map onto the
project's delivery skills in `.claude/skills/` and the skills the roadmap adds (§2); the constraints on
integrating them (§3); Anthropic's other plugins for development (§4); and, in one place, every recommended
change, what is not recommended, what is done, and the order (§5). §1–§4 describe and assess; only §5
recommends. Written 2026-12-05, revised 2026-12-06. This file is advice for the owner; it is not part of the
specification, and nothing in it is decided until it reaches ARCHITECTURE.md, TESTING.md,
`.claude/pipeline/guide.md`, a feature document or a skill file.

**The plugin.** `engineering` 1.2.0 (checked again on 2026-12-06), author Anthropic, from Anthropic's
`knowledge-work-plugins` catalog (also the public repository `anthropics/knowledge-work-plugins`). It is
written mainly for Cowork and works in Claude Code. It is not installed in this repository: Claude Code
downloads it from the owner's claude.ai account into `~/.claude/plugins/synced/…/engineering~g2/`, and
Anthropic updates it there without a commit in this repository.

**What its skills are.** Each skill is one Markdown file of one or two pages: a list of steps and an output
format. None of them knows anything about the project; what they produce comes from the files Claude reads
and from what the owner says. The plugin also declares MCP servers (Slack, Linear, Asana, Atlassian, Notion,
GitHub, PagerDuty, Datadog and others); with them, some skills read pull requests, tickets or metrics by
themselves. Without them, every skill still works from the files and the terminal.

**What changed since 2026-12-05.** The roadmap was renumbered: the decision log is v0.3, the run monitor
v0.4, the Skeleton v0.5, the chat v0.6–v0.7 and v0.11–v0.13, and the first Stable `v0.7.0`. The testing
skills (`test-plan`, `owner-trial`, `test-audit`) and TESTING.md were built in v0.2. A failure in daily use is
a bug in the release's bug log, and each version boundary has its review and its questions (guide §Writing a
version). The roadmap placed the proposed features: the pipeline command (v0.13), the Pipeline panel (v0.18),
`design-options` (v0.19), `spec-from-concept` (v0.20), onboarding (v1.1), the configuration (v1.2), the
plugin (v1.3) and Stoa on the plugin (v1.4); `design-options` and `spec-from-concept` carry methods of the
plugin's skills in their own text. The second design handoff added the Pipeline and Spec panels to the static
page, and the page is checked against the handoff by the design checks in `tests/design/` (TESTING.md §The
design checks).

## 1. The skills, and how each can help Praxora

| # | Skill | What it does | How it can help Praxora |
|---|---|---|---|
| 1 | `engineering:architecture` | Writes an architecture decision record: context, decision, options with a table (complexity, cost, scalability, familiarity), trade-offs, consequences, follow-up actions. Also evaluates a proposed design. | Its options table is taken into `design-options` (v0.19) and into `spec-from-concept`'s architecture step (v0.20), written in their own text. Until v0.19, it is the analysis for an open question decided by hand: the `Origin` check of [TESTING-GUIDANCE.md](TESTING-GUIDANCE.md) G7 (before v0.5's issues), VISION's open question on how other users authenticate (v6), where the tracker is published (when v1 is written in full). The decision itself is a record of the decision log (v0.3), not an ADR file. |
| 2 | `engineering:system-design` | Designs a system in five steps: requirements, a high-level design, a deep dive (data model, API, caching, queues, error handling and retries), scale and reliability, trade-offs. | Little as a skill. Its order of work is taken into `spec-from-concept`'s first architecture round (v0.20); the questions that must not be skipped when a version is written in full (failure and recovery, state and restart, concurrency, limits) are `.claude/pipeline/guide.md` §Writing a version (§2.2, row 2). |
| 3 | `engineering:code-review` | Reviews a diff, a pull request or a file in four dimensions: security (injection, XSS, CSRF, path traversal, SSRF, insecure deserialization, secrets), performance (N+1, quadratic paths, unbounded loops, leaks), correctness (edge cases, races, error handling), maintainability. Ends with a verdict. | A short generic review of one file or one change outside a phase. For a phase, `review-and-fix-issues` is deeper (§2.1, row 8). Its generic dimensions name a few checks the guide's Review section lacks (§5, P2). |
| 4 | `engineering:debug` | Debugs in four steps: reproduce, isolate, diagnose, fix. | Its report (expected and actual behaviour, steps, root cause, fix, the test that prevents it) is what a bug block of the bug log already holds, for a failure in daily use of Stable (from `v0.7.0`) and for a run the pipeline itself broke. A failed fork, a red gate after a merge and a failed owner check still record no root cause (§5, P3). |
| 5 | `engineering:testing-strategy` | Outlines a test strategy by layer (unit, integration, end to end) and by component type (API, data pipeline, frontend, infrastructure); lists what to cover and what to skip. | Little beyond TESTING.md and `test-plan`, which are more specific. Its draft is taken into `spec-from-concept`'s third round (v0.20), for a new project's testing strategy. Two of its items are missing from TESTING.md: accessibility checks for the page, and idempotency tests for code that replays or appends records (§5, P2). |
| 6 | `engineering:tech-debt` | Lists technical debt in six categories (code, architecture, tests, dependencies, documentation, infrastructure) and orders it by `(impact + risk) × (6 − effort)`, each scored 1 to 5. | Little. Its sweep between versions is the whole-tree review at each version boundary, and the findings no step fixes go to the owner as decisions, not into a scored list (§2.2, row 4). |
| 7 | `engineering:documentation` | Structures a README, API documentation, a runbook, an architecture document or an onboarding guide. | Little. The procedures Praxora needs are written in DEPLOYMENT.md, in the project's style: the two copies, switching Stable, and §When something goes wrong (§2.2, row 5). |
| 8 | `engineering:deploy-checklist` | A checklist before, during and after a deploy, with rollback triggers decided in advance. | Little. The return to the previous Stable is in `release-version`'s report and DEPLOYMENT.md (§5, P4, done); for v6.1 and v7, the checks after a deploy and the rollback triggers are the guide's question **Deploy and undo** (§2.2, row 6). |
| 9 | `engineering:incident-response` | Triage with SEV1–SEV4, status updates, a postmortem with a timeline and five whys. | Little. Praxora has one owner until v6, and a bug's block in the bug log holds what its postmortem holds, for a failure in daily use and for a failed run (§2.2, row 7). |
| 10 | `engineering:standup` | Turns commits, pull requests and tickets into "yesterday, today, blockers". | Little: there is no team and no stand-up. |

## 2. Mapping onto the delivery skills

### 2.1 The steps the pipeline has

Each row is one of Praxora's delivery skills, the Anthropic skill that covers the same ground, and what the
Anthropic skill could add. Rows 1–10 are the skills in `.claude/skills/` today; rows 11–14 are the skills the
roadmap adds. The Claude Code built-ins `code-review` and `security-review` are Anthropic's too, though not
part of the plugin; they appear where they overlap.

| # | Praxora skill | Step | Overlapping Anthropic skill | What it could add or improve |
|---|---|---|---|---|
| 1 | `ship-phase` | Runs the whole pipeline for a phase, a version or a range: test plan, issues, upload, execution, the owner's trial, test audit, review, release | — | Nothing. The run monitor (v0.4) records a run and its dashboard shows it; from v0.17 the Run panel shows it in the page. |
| 2 | `test-plan` | Maps every DoD item and Tests line to a test or an owner check | `engineering:testing-strategy` | Accessibility as a page-layer item; idempotency as a unit-test item for `.praxora/decisions.jsonl` (v0.3), the tracker's reducer (v0.4) and the chat's replay (v0.6). The mapping itself is more precise than the plugin's plan format, and the page's look against the handoff is already a page-layer item: the design checks. |
| 3 | `generate-issues` | Splits a phase into issues with dependencies, reconciled with the code and the open bugs | `engineering:system-design` | For a phase that brings a new component (v0.6 the chat, v0.10 the terminals, v0.14 the documents), its deep-dive list asks how each issue handles errors and retries. The guide's Decompose section has no such question; §Writing a version asks it for each version's components, not for each issue. |
| 4 | `upload-issues` | Puts the issues on GitHub with labels and dependencies | — (the plugin's Linear, Asana and Jira connectors) | Nothing. The pipeline is GitHub only (decided 2026-12-04). |
| 5 | `execute-issues` | Runs the issues in waves of forks, merges, reruns the gates | `engineering:debug` | A structured record of a failure: a failed fork, a conflict, a red gate after a merge. Step 4 keeps the worktree and comments on the issue; it records no root cause. A run broken by a skill, the guide or the configuration is already a bug in the bug log. |
| 6 | `owner-trial` | The owner's checks on a Stoa trial branch | `engineering:debug` | The same failure record for a check the owner marks `failed`. Its row keeps the failure and names the `fix(<area>): … (owner trial, PRAX-###)` commit, without the cause. |
| 7 | `test-audit` | Checks the phase's tests against TESTING.md and the test plan | `engineering:testing-strategy`, `engineering:tech-debt` (its test-debt category) | Little. The audit's checks are stricter than both. |
| 8 | `review-and-fix-issues` | Reviews the phase, writes the ranked document, fixes the FIX NOW items | `engineering:code-review`; the built-ins `code-review` and `security-review` | The plugin's skill: checks the guide's Review section lacks (insecure deserialization, unbounded growth, quadratic paths, a maintainability pass). The built-in `code-review`: a second review that does not start from the guide's list (declined, §5.3). Neither writes the ranked document, fixes with regression tests or gates the release. |
| 9 | `harden-findings` | Fixes the HIGH and MEDIUM findings still open in the reviews | `engineering:tech-debt` | Nothing. What it does not fix (LOW findings, `DEFER → backlog` items) goes to the owner as decisions at the version boundary. |
| 10 | `release-version` | Bumps the version, writes the changelog with the bugs fixed, tags, pushes | `engineering:deploy-checklist`; `engineering:documentation` | Already in: the report prints the way back (the install command with the previous release) and the notes mark a `Format change:`. From v6.1 and v7, rollback triggers for the box and for the projects' deployments come from the guide's question **Deploy and undo**. |
| 11 | `decision` (v0.3) | Records a decision a skill asks the owner, in `.praxora/decisions.jsonl` | `engineering:architecture` | Little: the record's format is the decision log's. The analysis of options before a decision is `design-options`' (row 12). |
| 12 | `design-options` (v0.19) | Turns one design question into two or three options, a comparison and the owner's recorded choice; writes the chosen design into the specification | `engineering:architecture`; steps 2–4 of the `feature-dev` plugin (§4.1, row 6) | Already taken: the options table and the explore, questions, architects and comparison steps, applied to the specification, in the skill's own text ([design-options.md](../specification/features/design-options.md) §Source). |
| 13 | `spec-from-concept` (v0.20) | Turns a project's concept into the specification the pipeline builds from, its first phase the static page | `engineering:system-design`, `engineering:architecture`, `engineering:testing-strategy`; the Product Management plugin's `product-brainstorming` and `write-spec`; `skill-creator` | Already taken, in its own text, with no dependency on a plugin ([spec-from-concept.md](../specification/features/spec-from-concept.md) §Anthropic's skills it uses). |
| 14 | `onboard-project` (v1.1) | Assesses a project against what the pipeline needs and adapts it | — (the `claude-code-setup` plugin, §4.1, row 10) | A second view: `claude-code-setup` suggests hooks, skills and MCP servers for a repository, without knowing what the pipeline needs. |

### 2.2 The work the pipeline does not cover

| # | Work | Anthropic skill | When it matters for Praxora |
|---|---|---|---|
| 1 | Deciding an open question | `engineering:architecture` | Whenever VISION or ARCHITECTURE has an open question; the result is a record of the decision log (v0.3). From v0.19, `design-options` does this work inside the pipeline. |
| 2 | Writing a version in full | `engineering:system-design` | Not needed. The questions it asks are `.claude/pipeline/guide.md` §Writing a version, in the project's words, for every version (decided 2026-12-06); from v0.19, `design-options` writes an outlined phase in full, and from v0.20 `spec-from-concept` writes a new project's first version |
| 3 | A failure in daily use, outside a run | `engineering:debug` | Not needed. A failure in daily use is a bug in the release's bug log, `specification/implementation/vA.B-bugs.md` (from v0.7), with what was expected, what happened, the steps, the cause, the fix and its regression test; `generate-issues` makes each open bug an issue (decided 2026-12-06) |
| 4 | A debt sweep between versions | `engineering:tech-debt` | Not needed. At each version boundary, before the next version is written in full, `/review-and-fix-issues` with no argument reviews the whole tree, the outdated dependencies are checked, and every finding still open (LOW, `DEFER → backlog`) goes to the owner as an open record in the decision log: which phase takes it, or none (`.claude/pipeline/guide.md` §Writing a version; decided 2026-12-06) |
| 5 | Runbooks | `engineering:documentation` | Not needed. The owner's procedures are in `specification/DEPLOYMENT.md` §When something goes wrong: return Stable to the previous release, a run that stopped half way, a window that hangs, a bug in Stable that blocks the work (decided 2026-12-06) |
| 6 | A deploy and its rollback | `engineering:deploy-checklist` | Not needed. When v6.1 and v7 are written in full, they answer the question **Deploy and undo** of `.claude/pipeline/guide.md` §Writing a version (what is checked right after a deploy, which result undoes it, the command); DEPLOYMENT.md already has the undo for each (decided 2026-12-06) |
| 7 | An incident and its postmortem | `engineering:incident-response` | Not needed. A failure in daily use, and a `/ship-phase` run that fails because of a skill, the guide or the configuration, is a bug in the bug log, whose block holds what a postmortem holds: what happened, the cause, the fix and its test (ARCHITECTURE.md §Testing and CI). For v6, who is told of a failure is a question of `.claude/pipeline/guide.md` §Writing a version (decided 2026-12-06) |
| 8 | A status report | `engineering:standup` | Not needed. The run monitor (v0.4) and the Roadmap panel (v0.16) show the status |
| 9 | The page's look against the design | None in the plugin; the `frontend-design` plugin designs a look and does not check one (§4.1, row 18) | Covered by the design checks in the page layer (TESTING.md §The design checks, 2026-12-06): the tokens and Nocturne equal to the handoff's, no colour outside the tokens, only Inter and JetBrains Mono, every icon a Phosphor glyph, the sizes of the handoff's READMEs, and every screen's drift against its handoff screenshot within its baseline (`tests/design/drift.json`; the report is `uv run python -m tests.design.report`) |

## 3. The constraints on integrating them

- **The plugin is outside the repository.** It comes from the owner's claude.ai account, and Anthropic changes
  it without a commit here. A delivery skill that calls it would behave differently on another machine, for
  another account, or after an update nobody reviewed.
- **v1's success criterion** is that Praxora and Stoa ship phases from the same pipeline plugin "with no skill
  file edited for either project". The pipeline plugin (v1.3) must work for a project whose owner has never
  enabled Anthropic's plugin, so it cannot require it; where the plugin is installed, the pipeline may use it
  (P8). The features of v0.19 and v0.20 already follow this: they carry the methods they take in their own
  text.
- **The Anthropic skills are generic templates.** Praxora's skills are written for their step, and know the
  specification, the access table, the gates and the owner's role. None of the plugin's skills is deeper on
  the same step.
- **Decisions have one format.** From v0.3, a decision is a record in `.praxora/decisions.jsonl`, written by
  the `decision` skill, with `specification/DECISIONS.md` generated from it; before v0.3, a "decided
  YYYY-MM-DD" line. ADR files would be a second format.
- **The page's look has one source.** It is the design handoff in `specification/design/`, and the design
  checks fail on a page that departs from it. A second source of design would fail them.
- **Two skills for one request.** "Review this" or "write a test plan" now matches both a project skill and a
  plugin skill, and Claude may pick the plugin's.

## 4. Anthropic's other plugins for development

**The catalog.** `claude-plugins-official` is Anthropic's plugin catalog for Claude Code. It is already known
on the owner's Mac, as a copy in `~/.claude/plugins/marketplaces/claude-plugins-official`, read on
2026-12-05. It lists 316 plugins:
- 41 written by Anthropic, in its `plugins/` folder;
- 14 written by other vendors and kept in Anthropic's repository, in `external_plugins/`;
- the rest in the vendors' own repositories.

The claude.ai directory adds the `knowledge-work-plugins` set, to which `engineering` belongs. A plugin from
the catalog is installed with `/plugin install <name>@claude-plugins-official`. The descriptions below come
from the catalog and from the list of each plugin's files; the plugins' files were not read in full, except
the hooks of the two security plugins (§5.4, row 10). On 2026-12-06 six plugins were installed for this
project: `pyright-lsp`, `agent-sdk-dev`, `plugin-dev`, `security-guidance`, `claude-security` and
`claude-code-setup`; `github` was removed (§5.4).

**What a plugin does inside Praxora.** Praxora's chat session loads the project and user setting sources
(ARCHITECTURE §Chat). A plugin enabled for the user is therefore also active in every chat Praxora opens, on
every project, with its skills, agents and hooks. A plugin with hooks is safer installed for one project
than for the user. A plugin installed for the project is listed under `enabledPlugins` in the repository's
`.claude/settings.json`: it is active in every session on this repository and its worktrees (the forks of
`execute-issues` included), and in a Praxora chat on this repository, not on Stoa or another project.

### 4.1 The plugins

The verdicts:
- **Use:** worth installing now or in the phase named.
- **Later:** worth it in the phase or version named, not before.
- **With care:** useful, but its hooks or its changes need checking first (§5, P14).
- **No:** not for Praxora, with the reason.

**Review and code quality**

| # | Plugin | What it contains | For Praxora |
|---|---|---|---|
| 1 | `code-review` | `/code-review`: a pull-request review by several agents, with a confidence score per finding to drop false ones | **No.** The built-in `/code-review` covers the same, under the same command name. |
| 2 | `pr-review-toolkit` | `/review-pr` and six agents: `code-reviewer` (the project's guidelines and `CLAUDE.md`), `code-simplifier`, `comment-analyzer`, `pr-test-analyzer` (test coverage of a change), `silent-failure-hunter` (swallowed errors, bad fallbacks), `type-design-analyzer` | **No** (§5.3, row 12). Two of its agents were proposed as review inputs (P11): `silent-failure-hunter` for the code where a lost error hangs the chat, `pr-test-analyzer` before `test-audit`. The owner declined them on 2026-12-06, as a second review beside `review-and-fix-issues` (like P7); the other four overlap `review-and-fix-issues` and `/simplify`. |
| 3 | `code-simplifier` | One agent that simplifies recently changed code | **No.** The built-in `/simplify` does this, and the review's `cleanup (/simplify)` home already names it. |

**Security**

| # | Plugin | What it contains | For Praxora |
|---|---|---|---|
| 4 | `security-guidance` | Hooks only, on `SessionStart`, `UserPromptSubmit`, `PostToolUse` and `Stop`: pattern warnings when a file is edited, a model review of the diff when a turn stops, a commit reviewer; more than 25 classes (injection, XSS, SSRF, secrets in code) | **With care** (§5, P13). It checks code at the moment it is written, which suits a server that guards a token, paths and an agent. It runs on every edit and every stop, in every fork of `execute-issues`, so it adds time and tokens to each, and it shares `PostToolUse` with the run monitor's hooks (v0.4). **Installed for the project on 2026-12-06**, version 2.0.23. |
| 5 | `claude-security` | A scan by a team of agents: the attack surface, a threat model, each finding checked, patches checked by other agents; a GitHub Action for pull requests; triage of other scanners' results. Hooks on `PreToolUse`, `PostToolUse`, `PostToolUseFailure`, `PermissionRequest` and `UserPromptExpansion` | **Later, with care** (§5, P13). A threat model and a scan before `v0.7.0`, the first Stable, when the chat starts making real tool calls on Stoa (v0.7), and again before v6, when the server is shared. Its `PermissionRequest` hook must be checked first: Praxora's approvals go through the SDK's callback and nothing may answer them for the owner. **Installed for the project on 2026-12-06**, version 0.13.1; the hook was checked (§5.4, row 10). |

**Development workflows**

| # | Plugin | What it contains | For Praxora |
|---|---|---|---|
| 6 | `feature-dev` | `/feature-dev` and three agents: `code-explorer` (traces how a feature works), `code-architect` (a plan of files and data flow), `code-reviewer` | **No, as a cycle.** It is its own cycle (explore, design, build, review) beside `generate-issues` and `execute-issues`, without the issues, the gates or the owner's checks. Its steps 2–4 are taken into `design-options` (v0.19), applied to the specification instead of the code. |
| 7 | `code-modernization` | `/modernize` and 12 more commands, eight agents: assessment, business rules mined from old code, a plan, an upgrade or a rewrite with proof that behaviour is kept | **No.** Praxora is new code. |
| 8 | `ralph-loop` | A `Stop` hook that sends the same prompt again until the task is done | **No.** It runs outside the pipeline's gated steps. `Stop` fires after every response, which is why the run monitor does not use it: it would also fire while a run waits for the owner. |
| 9 | `commit-commands` | `/commit`, `/commit-push-pr`, `/clean_gone` | **No.** The pipeline commits in its own format, one commit per issue on `main`; the built-in `/ship` covers pull requests. |

**Claude Code setup**

| # | Plugin | What it contains | For Praxora |
|---|---|---|---|
| 10 | `claude-code-setup` | One skill that reads a repository and suggests hooks, skills, MCP servers and subagents | **Use, once** (§5, P16). Its list is a check of the pipeline from outside, and a second view beside `onboard-project` (v1.1); nothing is applied without the owner. **Installed for the project and run on 2026-12-06** (P16 has its list). |
| 11 | `claude-md-management` | An audit of `CLAUDE.md` and `/revise-claude-md`, which records what a session learned | **With care.** `CLAUDE.md` follows the project's own rules and is updated by `release-version`; for a new project, `onboard-project` (v1.1) writes it with `/init`. The audit is usable; the changes are made by hand. |
| 12 | `hookify` | Hooks from rules written in Markdown or found in a conversation; hooks on `PreToolUse`, `PostToolUse`, `Stop`, `UserPromptSubmit` | **With care.** It could enforce the pipeline's "never" rules: no `git reset --hard` beyond the one allowed case, no `git clean`, no printing `.env`. It shares events with the run monitor's hooks, and such rules belong in the v1 plugin itself (§5, P8, P14). |
| 13 | `plugin-dev` | Seven skills (plugin structure, hooks, commands, agents, skills, MCP, settings), agents `plugin-validator`, `skill-reviewer`, `agent-creator`, the command `/create-plugin` | **Later, v1.3** (§5, P12). `plugin-validator` on the packaged pipeline plugin, `skill-reviewer` on its skills, the hook skill for packaging the run monitor's hooks. **Installed for the project on 2026-12-06**, ahead of its use. |
| 14 | `skill-creator` | Creating and improving skills, and measuring them with evals and repeated runs | **Later, v0.19–v0.20 and v1.3** (§5, P12). Already available here as `anthropic-skills:skill-creator`. `spec-from-concept` names it for its skill file and evals (v0.20); its evals are a way to measure a skill change in v1.3 ([TESTING-GUIDANCE.md](TESTING-GUIDANCE.md) G11). |

**Building on Claude**

| # | Plugin | What it contains | For Praxora |
|---|---|---|---|
| 15 | `agent-sdk-dev` | Agents `agent-sdk-verifier-py` and `agent-sdk-verifier-ts`, which check an Agent SDK application's configuration against the SDK's documentation; `/new-sdk-app` | **Use, from v0.6** (§5, P10). `agent-sdk-verifier-py` on `app/server/chat.py` after each phase that changes it (v0.6, v0.7, v0.11–v0.13), as an input to the review. **Installed for the project on 2026-12-06.** |
| 16 | `mcp-server-dev` | Skills for building MCP servers (remote HTTP, MCPB, local) and MCP applications, with tool design patterns | **Later, v0.15.** The decision tracker gives the agent custom tools through the SDK (`request_decision`, `record_decision`); its tool design patterns apply there. |
| 17 | `mcp-tunnels` | A private MCP server reached through an Anthropic tunnel | **No.** From v6.1 the Mac reaches the box through an SSH tunnel. |

**The page**

| # | Plugin | What it contains | For Praxora |
|---|---|---|---|
| 18 | `frontend-design` | A skill for building interfaces that do not look generic | **No.** The page's look comes from the approved design handoff in `specification/design/` (two handoffs since 2026-12-06), and the design checks fail on a page that departs from it (§2.2, row 9). For a new project, `spec-from-concept` writes a brief for Claude Design (v0.20). |
| 19 | `playground` | Interactive single-file HTML pages with controls and a live preview | **No**, or by hand only: a quick way to try a layout question before it goes to Claude Design. |

**Language servers**

| # | Plugin | What it contains | For Praxora |
|---|---|---|---|
| 20 | `pyright-lsp` | Pyright as a language server for `.py` files: type errors, go to definition, find references | **Use, now** (§5, P10). It gives Claude type errors and navigation in `app/`, `tracking/` and `tests/`. It needs the `pyright-langserver` command on the path (the npm package `pyright`). It is not a gate: ruff stays the lint gate, and a type-check gate is a separate decision. **Installed for the project on 2026-12-06**, with `pyright` 1.1.414. |
| 21 | `typescript-lsp` | The TypeScript and JavaScript language server | **No.** The page is plain JavaScript in a few files, without a build. |
| 22 | Other language servers | `gopls`, `rust-analyzer`, `clangd`, `jdtls`, `kotlin`, `csharp`, `php`, `ruby`, `lua`, `swift` | **No.** Not Praxora's languages. |

**Reports and output styles**

| # | Plugin | What it contains | For Praxora |
|---|---|---|---|
| 23 | `session-report` | An HTML report of the sessions in `~/.claude/projects`: tokens, cache, subagents, skills, the most expensive prompts | **Use, by hand.** What a `/ship-phase` run costs, beside what the run monitor (v0.4) shows; useful for G11's measurements. |
| 24 | `receipts` | A report of what was shipped with Claude Code and each project's share of the usage | **No.** |
| 25 | `project-artifact` | A project status page published as a claude.ai artifact | **No.** The Roadmap panel (v0.16), the Run panel (v0.17) and the run monitor show the status. |
| 26 | `explanatory-output-style`, `learning-output-style` | Output styles that explain choices or ask the user to write parts of the code | **No.** |

**Other vendors' plugins in Anthropic's repository**

| # | Plugin | For Praxora |
|---|---|---|
| 27 | `github` | **Removed on 2026-12-06.** It held only an MCP server, which sent `Bearer ${GITHUB_PERSONAL_ACCESS_TOKEN}` with that variable unset, and so failed at every start with "Authorization header is badly formatted". The pipeline uses `gh`, which removing the plugin does not touch (§5, P15). |
| 28 | `playwright` (Microsoft) | **By hand only.** Claude drives the page in a browser, useful to reproduce a page bug while debugging. The gates stay `pytest-playwright`, which also runs the design checks; checks in the window stay the owner's. |
| 29 | `context7` | **No**, declined by the owner on 2026-12-06 (P16). It would give the current documentation of FastAPI, xterm.js and other libraries while writing code, and sends the queries to an outside service. |
| 30 | `serena` | **No.** Code navigation over a language server; `pyright-lsp` covers it. |
| 31 | `gitlab`, `linear`, `asana` | **No.** The pipeline is GitHub only. |
| 32 | `terraform`, `firebase`, `laravel-boost` | **No.** Not Praxora's stack. |
| 33 | `telegram`, `discord`, `imessage`, `fakechat` | **No.** Message channels for Claude Code (`telegram` is installed from the account). |

**The `knowledge-work-plugins` set (claude.ai)**

| # | Plugin | For Praxora |
|---|---|---|
| 34 | Engineering | §1–§3. |
| 35 | Design | **Later** (§5, P2). Its accessibility audit is a way to write the page's accessibility checks, beside the design checks, which test the look and not accessibility. |
| 36 | Product Management | **No, as a plugin.** Specifications and roadmaps follow Praxora's own format (VISION non-goals); its `roadmap-update` does not fit phases with Goal, Tasks, DoD and Tests. Two of its methods, the assumption testing of `product-brainstorming` and the completeness check of `write-spec`, are taken into `spec-from-concept`'s own text (v0.20). |
| 37 | Data, Plugin Management, the rest | **No.** |

## 5. Recommendations

Every change this file recommends, numbered P1–P16 (P7, a second review, and P11, two review agents of
`pr-review-toolkit`, were declined by the owner on 2026-12-06: §5.3); the ids of the first revision are kept, so a reference to
one elsewhere (for example [spec-from-concept.md](../specification/features/spec-from-concept.md) on P8)
still holds. §5.4 lists what is done, §5.5 the order.

### 5.1 The delivery skills: what to replace, what to integrate

**P1. Replace none of the delivery skills.** Each one does more on its step than the plugin's skill:
`review-and-fix-issues` against `engineering:code-review` is the clearest case (the project's checklist, the
ranked document, the fixes with tests, the gate before release). The same holds for the skills the roadmap
adds (v0.3, v0.19, v0.20, v1.1).

**P2. Move the useful checks into the project's own files, in the project's words.**
- `.claude/pipeline/guide.md` §Review, new questions:
  - Insecure deserialization: is every YAML file the server reads (`.praxora/documents.yaml`, v0.14) loaded
    with a safe loader? Is a JSON body, or a line of `.praxora/decisions.jsonl` (v0.3) or of a run's
    `events.jsonl` (v0.4), size-limited before it is parsed?
  - Unbounded growth: do the session messages the server keeps for a reconnecting page (v0.6), a terminal's
    scrollback (v0.10) or the file index (v0.8) grow without a limit in a long session?
  - Quadratic paths: the change set between two snapshots (v0.8), the fuzzy file search (v0.11), the roadmap
    parser on a large file (v0.16).
  - A maintainability pass: duplicated logic between modules, names that do not say what a thing is.
- TESTING.md, the Page layer: an accessibility check (every control reachable by keyboard and labelled), as a
  page test over every state beside the design checks, or as an owner check. The Design plugin's
  accessibility audit is a source for its items (§4.1, row 35).
- TESTING.md, the Unit layer: idempotency, the same input replayed twice gives the same state, for
  `.praxora/decisions.jsonl` (v0.3), the tracker's reducer (v0.4) and the chat's replay (v0.6).

Copy no text from the plugin; write the checks for Praxora. If text is ever copied, check the catalog's
license first.

**P3. A failure record in `execute-issues` and `owner-trial`.** When a fork fails, a gate goes red after a
merge or an owner check fails, the skill writes, in the execution report or in the Owner trial section:
expected and actual behaviour, the steps that reproduce it, the root cause, the fix, and the test that now
covers it. These are the fields of a bug block of the bug log (ARCHITECTURE.md §Testing and CI), so a failure
during a run and a failure in daily use are written the same way. A run broken by a skill, the guide or the
configuration is already a bug in the bug log and is not repeated here.

**P6. Use `architecture` by hand until v0.19.** Run it when an open question is decided before
`design-options` exists. Keep its analysis in the conversation, and record only the decision, as a record of
the decision log (v0.3). Add no `docs/adr/` folder. From v0.19, `design-options` does this work in the
pipeline with the same options table. The second half of P6, keeping `system-design`'s questions in the
guide, is done (§5.4).

**P8. Anthropic's plugin is optional: the pipeline uses it when it is installed and never needs it.** In v1.3
the delivery skills become a plugin that Stoa and other projects install. Anthropic's `engineering` plugin
stays outside it: the owner installs it by hand, for the project (on this Mac it already comes from the
claude.ai account). When it is installed, a project skill calls one of its skills at a point that the project's
`.claude/pipeline/config.yaml` names, for example:

```yaml
optional_skills:
  failure: engineering:debug   # execute-issues and owner-trial: the failure record (P3)
```

- The project skill keeps the step: it writes its own document, checks what the plugin's skill returns as it
  checks its own work, and decides. The plugin's skill is an input, never a step or a document of its own.
- A skill the session does not list is skipped without an error, so the pipeline works the same without the
  plugin, and v1's criterion holds (§3).
- Anthropic changes the plugin without a commit here, so the step writes the plugin's version (for example
  `engineering 1.2.0`) next to what it took from it.
- It is installed for the project, not for the user: a user's plugin loads in every chat Praxora opens, on
  every project, with its MCP servers (Slack, Linear, Datadog and others).
- The review is not one of these points: the owner declined a second review (P7, §5.3). P2's review questions
  are written into the guide either way.

**P9. The project's skills come first, for a request in plain words.** The plugin is not turned off for this
repository. A slash command (`/review-and-fix-issues v0.3`) and `ship-phase`, which calls its steps by name,
always run the project's skill; a request in plain words ("review this phase") is matched against the skills'
descriptions, which overlap with the plugin's. So the priority is written where Claude reads it in every
session:
- `CLAUDE.md`: for the delivery work (a phase's test plan, issues, execution, trial, test audit, review and
  release, a design question, the specification) Claude uses the project's skills; a skill of Anthropic's
  plugin only when a project skill calls it (P8), when the owner names it, or for work no project skill covers
  (a bug outside a run, an architecture question outside `design-options`).
- Each project skill's `description` names the requests it owns ("review the phase", "test plan for vA.B",
  "compare options for vA.B").

In v1.3 the descriptions travel with the pipeline plugin's skills, and the `CLAUDE.md` line is added when a
project is onboarded (v1.1).

### 5.2 Anthropic's other plugins

**P10. Install `pyright-lsp` and `agent-sdk-dev` for this project.** Install them for the project, not for the
user, so that they do not load in every Praxora chat. Run `agent-sdk-verifier-py` on the chat code after each
phase that changes it (v0.6, v0.7, v0.11–v0.13), and give its findings to `review-and-fix-issues` as an input.
Both were installed for the project on 2026-12-06 (§5.4, row 7); the verifier's runs are still to come.

**P12. `skill-creator` and `plugin-dev` for the new skills and for v1.** Use `skill-creator` when
`design-options` (v0.19) and `spec-from-concept` (v0.20) are written, for their skill files and their evals.
In v1.3, run `plugin-validator` on the packaged pipeline plugin and `skill-reviewer` on each of its skills,
and measure skill changes (G11) with `skill-creator`'s evals. `plugin-dev` was installed for the project on
2026-12-06, ahead of v1.3; `skill-creator` needs no install (§5.4, row 8).

**P13. Security, in two steps.**
- `claude-security` (a threat model and a scan) once before `v0.7.0`, the first Stable, and once before v6.
  Its findings go into a review document as `review-and-fix-issues` writes them.
- `security-guidance` on one phase of v0.5–v0.7, installed for the project; measure the time and the tokens
  it adds to each fork before keeping it.

Both were installed for the project on 2026-12-06, at the owner's word, earlier than proposed (§5.4, row 9).
`security-guidance` therefore runs from then on, not on one phase: its pattern warnings on every edit, a
model review of the diff at every stop and a review of every commit and push. Measure what it adds on the
first phase built after the install (v0.3) and keep it or turn it off then. `ENABLE_STOP_REVIEW=0` drops the
review at every stop and keeps the commit review; `SECURITY_GUIDANCE_DISABLE=1` turns the whole plugin off.
The scans of `claude-security` before `v0.7.0` and before v6 are still to come.

**P14. Check every plugin with hooks before it is enabled.** For `security-guidance`, `claude-security`,
`hookify` and anything else with hooks, check two things:
- that no hook answers a permission request in a Praxora chat (the rule: approval comes from the owner's
  answer or the mode the owner chose);
- that the run monitor's hooks (v0.4) still record every event.

The pipeline's "never" rules are better shipped as hooks of the v1 plugin itself than through `hookify`, which
the pipeline would then need.

The first check was made on 2026-12-06 for `security-guidance` and `claude-security` (§5.4, row 10). The
second waits for the run monitor's hooks (v0.4): its test plan checks that they record every event with both
plugins enabled.

**P15. Fix or remove the `github` plugin.** Its MCP server fails at every start, and the pipeline does not
use it. Removed on 2026-12-06 (§5.4, row 11).

**P16. Run `claude-code-setup` once.** Its suggestions for this repository are a check of the pipeline from
outside; each one goes to the owner, and nothing is applied without the owner. Run it again on a project
when `onboard-project` (v1.1) is written, to compare its list with the skill's assessment. (In the first
revision this was a verdict in §4.1 without an id.)

It was run on 2026-12-06 (`claude-code-setup` 1.0.1, its skill `claude-automation-recommender`, on the tree
of `v0.2.0` plus the design checks). It read Python 3.11 with uv and no runtime dependencies yet, the plain
JavaScript page, pytest with Playwright, ruff, GitHub through `gh`, no CI workflow, no `.mcp.json` and the ten
delivery skills. Its suggestions, filtered by Praxora's rules, and the owner's decision on each:

| # | Kind | Suggestion | Why for Praxora | Against it | Owner's decision |
|---|---|---|---|---|---|
| 1 | MCP server | `context7` (§4.1, row 29) | The current documentation of FastAPI, the Agent SDK, pywebview and Playwright when the server code starts (v0.5) | It sends the queries to an outside service | Declined, 2026-12-06 |
| 2 | Hook | `PreToolUse` on `Edit` and `Write`: refuse a path under `specification/history/` or `specification/design/design_handoff_praxora_*`, and `uv.lock` | Turns three rules of `CLAUDE.md` into a check: the history is frozen, the handoffs are the owner's, and the lock changes only by `uv lock` | It shares `PreToolUse` with the run monitor's hooks (v0.4); the pipeline's "never" rules may belong in the v1 plugin (P14) | Added, 2026-12-06 (§5.4, row 13) |
| 3 | Hook | `PostToolUse` on `Edit` and `Write` of a `.py` file: `uv run ruff check` on that file | A lint error shows at the edit, not at the gate; useful in the forks of `execute-issues` | The gate catches it anyway; it adds a second or so to each edit. Check only: not every file is ruff-formatted, so the hook must not format | Added, 2026-12-06 (§5.4, row 13) |

Nothing more in the other kinds:
- skills: the delivery skills already cover what its templates offer (release notes, a test generator, a pull
  request check);
- subagents: a code reviewer would be the second review the owner declined (P7), and the forks already carry
  the full context;
- plugins: the six above are installed; `pr-review-toolkit` was declined (P11, §5.3);
- the `github` MCP server, which it suggests for a GitHub repository: removed (P15), `gh` covers it.

### 5.3 Not recommended

| # | What | Why |
|---|---|---|
| 1 | Replacing `review-and-fix-issues` with `engineering:code-review` or `/code-review` | The project's checklist, the ranked document, the fixes and the release gate would be lost (P1). |
| 2 | ADR files beside the decision log | A second format for decisions (§3; P6). |
| 3 | The plugin's Linear, Jira or Slack connectors, and the `gitlab`, `linear` and `asana` plugins | The pipeline is GitHub only. |
| 4 | `engineering:standup` and `engineering:incident-response` | There is no team; the bug log holds what a postmortem holds (§2.2, rows 7 and 8). |
| 5 | `engineering:tech-debt`'s score | For a few findings it gives a precision the estimates do not have; the findings go to the owner as decisions (§5.4, P5). |
| 6 | `engineering:system-design` and `engineering:deploy-checklist` as skills | Their questions are the guide's §Writing a version (§5.4, P4 and P6). |
| 7 | `feature-dev` as a cycle | It runs beside the pipeline without its issues, gates or owner checks; its method is in `design-options` (§4.1, row 6). |
| 8 | `frontend-design` | The page has one source of design, which the design checks enforce (§3; §4.1, row 18). |
| 9 | The plugins `code-review`, `code-simplifier`, `code-modernization`, `ralph-loop`, `commit-commands`, `typescript-lsp` and the other language servers, `mcp-tunnels`, `receipts`, `project-artifact`, the output styles, `serena`, the stacks and the message channels | §4.1 gives each one's reason. |
| 10 | Product Management as a plugin | Its two useful methods are in `spec-from-concept`'s own text (§4.1, row 36). |
| 11 | P7, a second review: the built-in `/code-review` run inside `review-and-fix-issues` on the phase's diff | Not needed, decided by the owner on 2026-12-06. |
| 12 | P11, two agents of `pr-review-toolkit` as review inputs: `silent-failure-hunter` on the phase's diff from v0.5, `pr-test-analyzer` before `test-audit` | Not needed, decided by the owner on 2026-12-06: like P7, a second review beside `review-and-fix-issues` and `test-audit`. The plugin is not installed. |

### 5.4 Done

| # | Proposal | What was done | Where | When |
|---|---|---|---|---|
| 1 | P4 Rollback in `release-version` | From the installed release on (`release.installed.from`, `0.7.0`), the report prints, next to the install command for the new Stable, the same command with the previous tag, and the release notes mark a `Format change:` the previous release may not read; DEPLOYMENT.md §When something goes wrong, procedure 1, uses it. For v6.1 and v7, the checks after a deploy and the rollback triggers are the guide's question **Deploy and undo**; `engineering:deploy-checklist` is not used. | `release-version`, DEPLOYMENT.md, the guide | 2026-12-06 |
| 2 | P5 The backlog as decisions | At each version boundary, after a review of the whole tree, each finding no step fixes (LOW, `DEFER → backlog`) goes to the owner as an open record in the decision log: which phase takes it, or none. The `(impact + risk) × (6 − effort)` score is not used. | `.claude/pipeline/guide.md` §Writing a version | 2026-12-06; first used before v1 is written |
| 3 | P6, its second half: `system-design`'s questions in the guide | The questions asked when a version is written in full (failure and recovery, deploy and undo, state and restart, concurrency, limits, access, contracts, the owner's checks, decisions) | `.claude/pipeline/guide.md` §Writing a version | 2026-12-06 |
| 4 | P8, for the new features | `design-options` and `spec-from-concept` carry the methods they take from `engineering:architecture`, `engineering:system-design`, `engineering:testing-strategy`, `feature-dev`, Product Management and `skill-creator` in their own text and depend on no plugin | [design-options.md](../specification/features/design-options.md), [spec-from-concept.md](../specification/features/spec-from-concept.md) | 2026-12-06; built in v0.19 and v0.20 |
| 5 | P8 Anthropic's plugin optional | `optional_skills` in the configuration (`failure: engineering:debug`); `execute-issues` and `owner-trial` run the skill on a failure when the session lists it, check its cause and write it with the plugin's version; the contract and its test | `.claude/pipeline/config.yaml`, CONTRACTS.md, ARCHITECTURE.md, the two skills, `tests/contract/test_pipeline_config.py` | 2026-12-06 |
| 6 | P9, its first half | The rule that the project's skills come first, also for a request in plain words | `CLAUDE.md` §Delivery workflow | 2026-12-06 |
| 7 | P10 Installed | `pyright-lsp` 1.0.0 and `agent-sdk-dev` 1.0.1 installed for the project; `pyright` 1.1.414 installed with npm for the user gives `pyright-langserver` | `.claude/settings.json` `enabledPlugins`; `/opt/homebrew/bin/pyright-langserver` | 2026-12-06 |
| 8 | P12 Installed | `plugin-dev` 0.1.2 installed for the project; `skill-creator` is already available as `anthropic-skills:skill-creator` and was not installed | `.claude/settings.json` | 2026-12-06 |
| 9 | P13 Installed | `security-guidance` 2.0.23 and `claude-security` 0.13.1 installed for the project. `security-guidance`'s model reviews use the owner's Claude Code sign-in, the subscription, not an API key; on its first session it installs the Agent SDK with pip into `~/.claude/security/`. `claude-security`'s option `live_view` (a live map of a scan, drawn by the plugin's own code inside Claude Code) is not set; it is asked at the first scan, or set with `/plugin configure claude-security@claude-plugins-official` | `.claude/settings.json` | 2026-12-06 |
| 10 | P14, its first check, for the two security plugins | No hook takes an approval from the owner. `security-guidance` has no `PermissionRequest` hook; its hooks are `SessionStart`, `UserPromptSubmit`, `PostToolUse` (edits; `git commit` and `git push`, in the background) and `Stop` (in the background, and may wake the session with findings). `claude-security`'s `PermissionRequest` hook matches only `AskUserQuestion` and returns at once unless the question is one of the plugin's own two confirmations before a scan, which it refuses after 60 seconds unanswered; its `PreToolUse` guard refuses commands only to the plugin's own agents; after `git push` and `gh pr create` it may print a tip suggesting a scan (`CLAUDE_SECURITY_SCAN_TIP=off` stops it). The second check, the run monitor's hooks, waits for v0.4 | The plugins' `hooks/hooks.json` and `hooks/hooks.py` | 2026-12-06 |
| 11 | P15 Removed | The `github` plugin uninstalled for the user. It held only an MCP server whose header needed `GITHUB_PERSONAL_ACCESS_TOKEN`, which is not set; `gh` (logged in through the keyring) is untouched | `~/.claude/settings.json` | 2026-12-06 |
| 12 | P16 Run once | Its three suggestions are in P16, with the owner's decision on each | This file, P16 | 2026-12-06 |
| 13 | P16, its two hooks | `.claude/hooks/project_hooks.py`, standard library only, run with `python3 -I`. `protect` (`PreToolUse` on `Edit`, `Write`, `MultiEdit`, `NotebookEdit`) refuses `specification/history/`, `specification/design/design_handoff_*/` and `uv.lock`, ignoring case; it only refuses, never approves, and the shell is not checked. `lint` (`PostToolUse` on `Edit`, `Write`, `MultiEdit`) runs `ruff check` on an edited `.py` file with the project's ruff and hands the findings back; it never formats. Both find the project root from the file, so a fork's worktree is its own root. `context7` was declined | `.claude/settings.json`, `.claude/hooks/project_hooks.py`, `tests/test_project_hooks.py`, `CLAUDE.md` | 2026-12-06 |
| 14 | P2 The checks, in the project's words | The guide's §Review: a question on keyboard and names in the page group; a new group, Input, growth and size (`yaml.safe_load`, a size limit before parsing, growth in a long session, work that grows faster than its input); a Maintainability group at the end, usually deferred to cleanup. TESTING.md: **Replay** under the layers (the decision log, the run state and the chat's replay built twice from the same input come out the same) and **Keyboard and names** in §How the page is tested, from v0.5, with the order of focus left to the owner; the Page layer, the test audit's page rules and ARCHITECTURE.md §Testing and CI say the same. No text was copied from the plugin | `.claude/pipeline/guide.md`, TESTING.md, ARCHITECTURE.md | 2026-12-07 |
| 15 | P3 The failure record | A failed fork, a red gate after a merge and a failed owner check each get a record `F{n}` with the bug's fields: found, expected, actual, steps, cause, fix, test. `execute-issues` keeps it in the execution log, puts it in the issue's comment and in the report's new Failures section, and asks a failed fork for the first four fields; `owner-trial` writes it under the Owner trial section's Failures before the fix and names it in the row's note. The optional skill's cause (P8) goes into the record's Cause. TESTING.md's document structure shows a record; ARCHITECTURE.md's bug log says a failure inside a run is a record, not a bug, unless a skill, the guide or the configuration caused it | `execute-issues`, `owner-trial`, TESTING.md, ARCHITECTURE.md | 2026-12-07 |
| 16 | P9, its second half: the descriptions | Each of the ten skills' `description` ends with "Use it for requests such as …" and its requests in plain words; `review-and-fix-issues` and `test-plan` add "rather than a general code-review skill" and "rather than a general testing-strategy skill". `ship-phase`'s description was shortened to stay under 1024 characters. `upload-issues`' description did not parse as YAML (`vA.B:: labels`) and was rewritten. A contract test checks that each front matter parses, its name is its folder's, and its description is at most 1024 characters and names its requests | `.claude/skills/*/SKILL.md`, `tests/contract/test_pipeline_config.py`, CONTRACTS.md, ARCHITECTURE.md | 2026-12-07 |
| 17 | The open proposals placed in the roadmap | Each proposal tied to a later phase is written into that phase: P13's measure of `security-guidance` and the owner's choice (v0.3); P2's replay tests (v0.3, v0.4, v0.6) and keyboard and names (v0.5 on); P14's second half (v0.4: the monitor's hooks beside the project's own and the plugins'); P10's verifier before the review (v0.6, v0.7, v0.11–v0.13); P13's scan before the first Stable (v0.7) and before v6's phases are written; P12's `skill-creator` (v0.19, v0.20) and `plugin-validator`, `skill-reviewer` and evals (v1.3); P6's end (v0.19); P16's second run and P9's `CLAUDE.md` line (v1.1); P8's `optional_skills` kept outside the plugin (v1.3). A task the roadmap marks "Not an issue" is a step of the run, not an issue (the guide's §Decompose); the plugins' checks are inputs of the review (the guide's §Review) | ROADMAP.md, `.claude/pipeline/guide.md` | 2026-12-07 |

**How they were installed.** `claude plugin install <name>@claude-plugins-official --scope project`, run with
the Claude Code of the VS Code extension (2.1.337). The `claude` first on the path was then Homebrew's 2.1.29
(`/opt/homebrew/bin/claude`), which found none of the catalog's plugins; on 2026-12-07 the owner had it
removed (`brew uninstall --cask claude-code`), and the native install (`~/.local/bin/claude`) was updated to
2.1.337 with `claude update`, so a plugin command now works from the terminal. Automatic updates stay off in
`~/.claude.json` (`autoUpdates`), the owner's setting; `claude update` updates it by hand. The plugins load in
the next session, not in the one that installed them.

### 5.5 Order

| # | Proposal | Where | When | Status |
|---|---|---|---|---|
| 1 | P1 Replace none | — | Now | Holds |
| 2 | P2 The checks, in the project's words | `guide.md` §Review; TESTING.md, the Unit and Page layers | Before v0.3's test plan, the next phase; the accessibility check applies from v0.5, when the page is served | Done 2026-12-07 (§5.4, row 14) |
| 3 | P3 The failure record | `execute-issues`, `owner-trial` | Before v0.3's execution | Done 2026-12-07 (§5.4, row 15) |
| 4 | P4 Rollback | `release-version` | — | Done 2026-12-06 |
| 5 | P5 The backlog as decisions | `guide.md` §Writing a version | — | Done 2026-12-06 |
| 6 | P6 `architecture` by hand | The conversation; the decision log (v0.3) | When an open question is decided, until v0.19 | Open until v0.19, which ends it (ROADMAP v0.19); its guide half done 2026-12-06 |
| 7 | P8 Anthropic's plugin optional | `config.yaml` `optional_skills`; `execute-issues` and `owner-trial` | — ; kept in the v1 plugin (v1.3) | Done 2026-12-06 |
| 8 | P9 The project's skills first | `CLAUDE.md`; the `description` line of each project skill's `SKILL.md` | The descriptions: now; in a new project at its onboarding (v1.1) | `CLAUDE.md` done 2026-12-06; the descriptions done 2026-12-07 (§5.4, row 16); onboarding in ROADMAP v1.1 |
| 9 | P10 `pyright-lsp`, `agent-sdk-dev` | Installed for the project | Now; the verifier after v0.6, v0.7 and v0.11–v0.13 | Installed 2026-12-06; the verifier's runs in ROADMAP v0.6, v0.7, v0.11–v0.13 and the guide's §Review |
| 10 | P12 `skill-creator`, `plugin-dev` | The new skills; the v1 plugin | v0.19 and v0.20; v1.3 | `plugin-dev` installed 2026-12-06; their use in ROADMAP v0.19, v0.20 and v1.3 |
| 11 | P13 `claude-security`, `security-guidance` | A review document | Before `v0.7.0` and before v6; `security-guidance` measured on v0.3 | Installed 2026-12-06; the measure in ROADMAP v0.3, the scans in v0.7 and v6 |
| 12 | P14 The hooks check | Every plugin with hooks | Before any plugin with hooks is enabled; the run monitor's half in v0.4 | Done 2026-12-06 for the two security plugins; the run monitor's half in ROADMAP v0.4 |
| 13 | P15 The `github` plugin | The user's plugins | Now | Done 2026-12-06: removed |
| 14 | P16 `claude-code-setup` | A list for the owner | Now; again when v1.1 is written | Run 2026-12-06; its two hooks added, `context7` declined; the second run in ROADMAP v1.1 |
