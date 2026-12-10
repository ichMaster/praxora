# The /ship-phase process with every check: the owner and the documents

This document shows one run of the delivery pipeline as a process: the steps Claude runs, the points where
the owner decides or acts, and the documents each step reads and writes. It takes the fullest scenario,
`/ship-phase-full-check`, which runs `/ship-phase` with the preset `all_checks_thorough` of
`.claude/pipeline/config.yaml`: every check on. The sources are the skills in `.claude/skills/`, the
configuration and its guide, as of D-084 (2026-12-09). When a skill, a preset or a step changes, this document
and its diagram change with it.

The per-phase documents (`vA.B-…md`) are in `specification/implementation/`.

## 1. The diagram

Three lanes: the owner (left), the run (centre), the documents and artifacts each step writes (right). What a
step reads is in its own box. The blue dashed frame is one phase; it repeats for each phase of the plan. The
teal frame at the bottom is the run monitor, which runs beside the whole run and reads its log (§7).

The diagram is drawn by [ship_phase_process_svg.py](ship_phase_process_svg.py) from the lists at its top. After
a change of a skill, a preset or a step, change those lists and this document together, and draw it again:
`uv run python docs/ship_phase_process_svg.py`.

![The /ship-phase-full-check process: the owner's lane, the run's steps and the documents each step writes](ship-phase-process.svg)

## 2. What the full check turns on

| # | Setting in `config.yaml` | Value in `all_checks_thorough` | A plain `/ship-phase` |
|---|---|---|---|
| 1 | `test_plan_before_issues` | on | on |
| 2 | `execute_issues`: forks, attempts | at most 3 forks at once, 2 attempts per issue | the same |
| 3 | `execute_issues.tests_in_each_fork` | `all`: each fork runs the whole suite | `all` |
| 4 | `execute_issues.gates_on_merged_result` | `after_each_issue` | `after_each_issue` |
| 5 | `test_audit_after_owner_trial` | on, the suite twice at once in two worktrees | off |
| 6 | `plugin_checks_before_phase_review` | both on: `agent-sdk-verifier-py`, `claude-security` | both off |
| 7 | `phase_code_review_and_fixes` | on, fixes HIGH and MEDIUM, every gate after each fix | on, each fix runs its own files' tests, every gate once after the last |
| 8 | `whole_version_code_review_and_fixes` | on, in the last phase of each version in the plan | off |
| 9 | `all_gates_before_release` | on | on |

The steps marked **full check only** in the diagram are rows 5, 6 and 8. The build, the owner's trial and the
release run in every scenario.

## 3. Where the owner acts

| # | When | What the owner does | What is recorded, and where | Does the run wait |
|---|---|---|---|---|
| 1 | Start | Types `/ship-phase-full-check` with a phase (`vA.B`), a version (`vA`) or a range (`vA.B-vA.D`). | The command, in the run log. | — |
| 2 | Step 0, preconditions | Logs `gh` in or creates the GitHub remote when either is missing; says what a selector meant when it does not resolve to a roadmap phase. | — | Yes: the run does not start. |
| 3 | Step 0, the plan | Confirms the ordered phases, the earlier phases added, the preset and the checks of each phase, and the pauses to expect. When an earlier run is unfinished, chooses to resume it or to start a new one. | A decision record (`/decision record`), committed alone. | Yes. |
| 4 | 0b, test-plan | Only when the phase already has a Test plan: replace it or keep it. | — | Only then. |
| 5 | 1, generate-issues, first | Answers each open decision due at the phase or before it (`/decision due vA.B`). | `/decision answer` in the decision log. | Yes: the phase does not start while one is open. |
| 6 | 1, generate-issues | Settles a task the roadmap leaves unclear; says which owner-run tasks are already done; overwrite or append when the issues file exists. | A decision record for each settled ambiguity. | Yes, for each question. |
| 7 | 3, execute-issues, before wave 1 | For each owner (`ops`) step another issue depends on: whether it is done, or at which point of the waves it will be. | A decision record per `ops` issue, committed alone. | Yes. |
| 8 | 3, execute-issues, during the waves | Answers a fork's `question`; after a failed issue, chooses to go on with the issues that do not depend on it, or to stop. | A decision record for each answer. | A question holds only its issue and its dependents; a failure holds the run. |
| 9 | 4, owner-trial | Starts Dev (`uv run praxora`) at the commit named, opens a project of their choice, runs each check of the numbered checklist, and answers each one `confirmed`, `failed` with what happened, or `waived` with the reason; says what they tried it with. For a phase that changes the page, looks at the design report's highest screens next to the handoff. | The Owner trial section of `vA.B-testing.md`; a waived check is also a decision record. | Yes, for every answer. |
| 10 | 4, a failed check | Restarts the build after Claude's fix and tries the check again. | A failure record `F{n}` with its cause, fix commit and test, in the Owner trial section. | Yes. |
| 11 | 5 and 5b, the reviews | Decides a HIGH or MEDIUM finding that cannot be fixed now, and a borderline call or an unclear scope the review asks about; decides when the baseline suite is red or flaky and the cause is not clear. | An open decision record for a held finding (due at its home phase); a decision record for a call. | Yes, for such a finding or call. |
| 12 | 6, release-version | Only when a manual check is not confirmed: waives it or stops. | A decision record; the waiver is named in `RELEASE.txt`. | Only then. |
| 13 | After each phase | Reads the phase's report in the chat: issues and their GitHub numbers, commits, checks, findings, the tag, the reconcile result. | — | No. |
| 14 | After a release | Installs the release as Stable when they choose: `uv tool install --force git+ssh://git@github.com/ichMaster/praxora@vA.B.0`. Claude prints the command and the way back to the previous release, and never runs it. | — | No: outside the run. |
| 15 | After a stop | At the next `/ship-phase`, chooses to resume the open run or to start a new one. | The new plan's decision record. | — |
| 16 | Daily use of Stable | Reports a failure, which becomes a bug in `vA.B-bugs.md` of the release in use; a function they miss becomes an open decision record. | The bug log; the decision log. The next phase's `generate-issues` turns each open bug into an issue. | — |

| 17 | Any time, optional | Starts the run monitor (`tracking/dashboard/start.sh --open`), watches the run at `http://127.0.0.1:8420`, opens an earlier run from the Run menu or History, and stops it with `tracking/dashboard/stop.sh`. | — | No: the run does not need the monitor. |

**Never asked under the run.** The plan confirmed in Step 0 covers the routine confirmations of the
sub-skills: `upload-issues` creates the issues, `execute-issues` shows its wave plan and `release-version` shows
its changelog without asking. Claude never records an owner check as passed on its own observation, and never
installs a release.

## 4. The steps and their documents

| # | Step (skill) | Reads | Writes | Commits |
|---|---|---|---|---|
| 1 | Step 0, the plan (`ship-phase`) | `config.yaml` (the preset), `ROADMAP.md` (the phases), the git tags (released phases), `run pending` (an unfinished run) | The plan's decision record in `.praxora/decisions.jsonl` and `specification/DECISIONS.md`; `tracking/runs/{run-id}/events.jsonl` (`run.start`, `run.estimate`) | `docs(decisions): D-###…`, alone |
| 2 | 0b, `test-plan vA.B` | `ROADMAP.md` §vA.B (Tasks, DoD, Tests), `ARCHITECTURE.md` §Contracts, `CONTRACTS.md`, `ACCESS.md`, `UX.md`, `TESTING.md`, `tests/` and its `conftest.py` files, earlier testing documents and code reviews (`DEFER → vA.B`) | `vA.B-testing.md` § Test plan: the rows, the new fixtures, the owner checks | `docs: vA.B test plan` |
| 3 | 1, `generate-issues vA.B` | `/decision due vA.B`; `ROADMAP.md` §vA.B and its version's Out of scope; `VISION.md` (non-goals); `ARCHITECTURE.md`, `CONTRACTS.md`, `ACCESS.md`, `UX.md`, `specification/design/`; `TESTING.md` and the Test plan; `CLAUDE.md`, `guide.md` (Decompose, Tests); the code in `app/`, `tracking/`, `tests/`, `pyproject.toml`; earlier execution reports and code reviews (Fixes applied, Architecture impact); the bug logs; the GitHub issue titles (the next `PRAX-###`) | `vA.B-issues.md`: the issues, the dependency tree, the waves; the issue id in each open bug's block; the event `phase.decomposed` | none (the file is committed by the upload) |
| 4 | 2, `upload-issues` | `vA.B-issues.md` | GitHub labels (`vA.B::phase`, `vA.B::size`, `vA.B::area`), the issues and their dependency comments; `vA.B-github-report.md` (`PRAX-###` → `#N`) | `docs: upload vA.B issues to GitHub` |
| 5 | 3, `execute-issues vA.B::phase` | `vA.B-issues.md`, `vA.B-github-report.md`, `ROADMAP.md` §vA.B, `ARCHITECTURE.md`, `CONTRACTS.md`, `ACCESS.md`, `UX.md`, the design handoff, `CLAUDE.md`, `guide.md` (Implement, Security, Tests) | The code and its tests; for a contract change, `ARCHITECTURE.md`, `CONTRACTS.md`, `ACCESS.md`, `access.toml` and the pinning test in the same commit; GitHub issues closed, or left open as `awaiting owner`; decision records of the owner's answers | `PRAX-###: <title>`, one per issue |
| 6 | 4, `owner-trial vA.B`, then the end of `execute-issues` | `vA.B-testing.md` (Owner checks), `ROADMAP.md` Manual (owner) DoD, `guide.md` § Owner trial | `vA.B-testing.md` § Owner trial: the build, what it was tried with, each answer, the failures `F{n}`, Left behind; decision records of waived checks; `vA.B-execution-report.md`; the remaining GitHub issues closed | `fix(<area>): … (owner trial, PRAX-###)` per failed check; `docs: vA.B owner trial`; `docs: vA.B execution report` |
| 7 | 4b, `test-audit vA.B` | `vA.B-testing.md` (plan and trial), `vA.B-issues.md`, the phase's commits and the files they touched, `TESTING.md`, `ARCHITECTURE.md` §Contracts, `CONTRACTS.md`, `ACCESS.md` | `vA.B-testing.md` § Audit: the checks and the ranked findings | `docs: vA.B test audit` |
| 8 | 5, the plugins' checks | The chat code (`agent-sdk-verifier-py`); the whole repository (`claude-security`) | Their findings, with the plugin's name and version, in `vA.B-code-review.md` | none of their own |
| 9 | 5, `review-and-fix-issues vA.B` | The phase's commits and the whole files they changed, `vA.B-testing.md` § Audit, the plugins' findings, `guide.md` (Review, Security, Implement, Tests), `ROADMAP.md`, `ARCHITECTURE.md` | `vA.B-code-review.md`: every finding ranked, then Fixes applied and Architecture impact; a fix with its regression test per HIGH and MEDIUM finding; open decision records of held findings | `docs: vA.B code review`; `fix(<area>): … (code review #N)` per fix; `docs: vA.B code review — fixes applied` |
| 10 | 5b, `review-and-fix-issues vA --at vA.B` (only in the last phase of version vA in the plan) | Every `vA.*-code-review.md` and `vA.*-version-code-review.md`, the code of every phase of vA built so far | `vA.B-version-code-review.md`; in the earlier review documents, a finding found gone gets the Status `✅ FIXED — <commit>`; the fixes with their tests | `docs: vA version review at vA.B`; `fix(<area>): … (version review #N)` per fix; `docs: vA version review at vA.B — fixes applied` |
| 11 | 6, every gate, then `release-version A.B.0` | `vA.B-execution-report.md` (no open, failed or awaiting issue), the bug logs, `git log` since the last tag, `CONTRACTS.md` (format changes) | `VERSION`, `pyproject.toml` and `uv.lock`, `RELEASE.txt`, `README.md` (only when it carries a version), `CLAUDE.md` (Latest release, the project status), `ROADMAP.md` (the phase's Status and its row), the bug logs (fixed bugs); the annotated tag `vA.B.0`, pushed | `Release vA.B.0` |
| 12 | The phase's report (`ship-phase`) | `events.jsonl`, the hooks' events, git | `tracking/runs/{run-id}/reconcile.md`: where the skills' events, the hooks' events and git disagree | none (the run folder is gitignored) |
| 13 | End of the run (`ship-phase`) | `events.jsonl`, git | `run.end` in `events.jsonl`; the whole run's `reconcile.md`; the overall summary in the chat | none |

Every step also appends its events to `tracking/runs/{run-id}/events.jsonl` through `runs.emit`; an event never
stops a step. Every phase ends pushed and clean before the next one starts.

## 5. The documents

| # | Document | Written by | Read by |
|---|---|---|---|
| 1 | `.claude/pipeline/config.yaml` | the owner (the settings and the presets) | every skill |
| 2 | `.claude/pipeline/guide.md` | the owner and the specification work | every skill, each its own sections |
| 3 | `CLAUDE.md` | `release-version` (Latest release, the project status) | `generate-issues`, `execute-issues`, the forks, the reviews |
| 4 | `specification/ROADMAP.md` | `release-version` (the phase's Status) | Step 0, `test-plan`, `generate-issues`, `execute-issues`, `owner-trial`, `test-audit`, the reviews |
| 5 | `specification/VISION.md` | — | `generate-issues` (the non-goals) |
| 6 | `specification/ARCHITECTURE.md`, `CONTRACTS.md`, `ACCESS.md`, `app/server/access.toml` | an issue or a review fix that changes a contract, with its pinning test | `test-plan`, `generate-issues`, `execute-issues`, `test-audit`, the reviews, `release-version` (`CONTRACTS.md`) |
| 7 | `specification/UX.md`, `specification/design/` | — | `test-plan`, `generate-issues`, `execute-issues` (for the page) |
| 8 | `specification/TESTING.md` | — | `test-plan`, `generate-issues`, `test-audit`, the review's fixes |
| 9 | `.praxora/decisions.jsonl`, `specification/DECISIONS.md` | only `/decision`: the plan, the owner's answers, waived checks, held findings | `generate-issues` (`due vA.B`), the owner |
| 10 | `vA.B-testing.md` | `test-plan` (Test plan), `owner-trial` (Owner trial), `test-audit` (Audit) | `generate-issues`, `owner-trial`, `test-audit`, `review-and-fix-issues` |
| 11 | `vA.B-issues.md` | `generate-issues` | `upload-issues`, `execute-issues`, `test-audit` |
| 12 | `vA.B-github-report.md` | `upload-issues` | `execute-issues` |
| 13 | `vA.B-execution-report.md` | `execute-issues`, after the owner's trial | `release-version`, the next phase's `generate-issues`, the version's review |
| 14 | `vA.B-code-review.md` | `review-and-fix-issues vA.B` | the version's review, the next `test-plan` (`DEFER → vA.B`), the next `generate-issues` (Fixes applied, Architecture impact) |
| 15 | `vA.B-version-code-review.md` | `review-and-fix-issues vA` | later version reviews, the next `generate-issues` |
| 16 | `vA.B-bugs.md` | the owner's failures in daily use; `generate-issues` adds the issue id; `release-version` marks a bug fixed | the next `generate-issues`, `release-version` |
| 17 | `VERSION`, `pyproject.toml`, `uv.lock`, `RELEASE.txt` | `release-version` | `release-version` (the current version) |
| 18 | `tracking/runs/{run-id}/events.jsonl` | every skill, through `runs.emit` and `runs.run`; the hooks, one `tool.used` event per Bash, Write and Edit call | the run monitor, `reconcile`, `run pending` |
| 18.1 | `tracking/runs/current` | `runs.run` (start, resume, finish) | the run monitor (the active run), `runs.emit` |
| 18.2 | `~/.claude/projects/` (Claude Code's transcripts) | Claude Code | the run monitor: each message's model and token counts, for the tokens panel |
| 19 | `tracking/runs/{run-id}/reconcile.md` | `reconcile`, after each release and at the end of the run | the owner; a disagreement that points to a defect becomes a finding of the next review |
| 20 | GitHub issues and labels | `upload-issues`; `execute-issues` comments on and closes them | `generate-issues` (the next id), `execute-issues` |
| 21 | git commits and the tag `vA.B.0` | the forks (one commit per issue), the owner-trial fixes, the review fixes, `release-version` | `test-audit`, the reviews, `release-version` (the changelog), the owner (Stable) |

## 6. When the run stops

A failed sub-skill or a red gate stops the run. The step ends as `fail` (after a `gate.blocked` for a red
gate), nothing is released, and the run log stays open. What completed and what remains is reported in the
chat. At the next `/ship-phase`, `run pending` names the open run, and the owner chooses to resume it or to
start a new one; the phases already released are skipped.

## 7. The run monitor

The run monitor is a local web page that shows the run as it goes (since v0.4; how to use it:
[RUN-MONITOR.md](RUN-MONITOR.md)). The owner starts it with `tracking/dashboard/start.sh --open`, before or
during the run, and stops it with `tracking/dashboard/stop.sh`. It listens on `127.0.0.1:8420` only, follows the
active run live over a socket, and with no active run shows the newest one. It reads three sources and writes
nothing; the run does not need it, and it never stops or slows the run.

| # | Source | What it gives the monitor |
|---|---|---|
| 1 | `tracking/runs/{run-id}/events.jsonl` | The events every step of §4 appends (`run.*`, `version.*`, `phase.*`, `step.*`, `wave.*`, `issue.*`, `finding.*`, `release.*`, `gate.blocked`), and the hooks' `tool.used` event for each Bash, Write and Edit call |
| 2 | `tracking/runs/current` | Which run is active |
| 3 | `~/.claude/projects/` | The model and token counts of each message of the run's sessions |

What the page shows; each chart also has a **Table** button with the same data:

| # | Part | What it shows | Where it comes from in the process |
|---|---|---|---|
| 1 | Header | The elapsed time, which counts only the working time: the clock stops while the run waits for the owner (the trial, a question) and between sessions, and both are shown apart and not counted; **Now**, the node running (e.g. `v0 › v0.7 › execute-issues › wave 1 › PRAX-024`); **Estimated to finish**, a range from the estimate of Step 0 and the pace so far, with the reviews still to come; the run's health: what waits for the owner, a log line set aside or torn. | `run.estimate` (Step 0), the open `step.*` and `issue.*` events, `step.held` (every pause of §3) |
| 2 | Key figures | Phases done of planned, issues done of known, issues sent back, tests passed and failed, time per issue, review findings open of raised, tokens. | the whole log; the transcripts |
| 3 | Run tree | Version › phase › step › wave › issue with its fork, each with its status and working duration (without the time waiting for the owner); the running node in bold; a review step with a bar of its findings settled out of those raised and one row per finding (severity, title, state, its fix's gate runs, the red ones marked); a skipped step with its reason. | every step of §4; `step.skipped` for a check that is off |
| 4 | Burn-down | The issues left and done over time; a band for the range while some phases are not yet split into issues. | `phase.decomposed` (generate-issues), `issue.end` (execute-issues) |
| 5 | Velocity | A bar per finished issue in the order it finished, and the mean; an issue that needed several attempts marked. | `issue.*` of execute-issues |
| 6 | Where the time went | Each step's working time and its time waiting for the owner; each review split into reviewing, each fix with its gate runs (red and green), and the rest. | `step.start`, `step.held`, `step.end`; `finding.*` of the reviews |
| 7 | Failure surface | What was sent back, failed, blocked or asked (a fork's question), each with where, when and why. | `issue.sent_back`, `issue.failed`, `issue.blocked`, `gate.blocked`, `issue.question` |
| 8 | Tests by phase | Each phase's gate runs, the fixes' runs among them, and the test commands the hooks saw, red and green. | `issue.validate.end`, `finding.validate.end`, the hooks' `tool.used` |
| 9 | Review findings | The findings of the phase's and the version's reviews (the test audit's and the plugins' findings among them), by severity and outcome: fixed, deferred, held. | `finding.raised`, `finding.classified`, `finding.fixed`, `finding.deferred` of review-and-fix-issues |
| 10 | Where the tokens went | The tokens of the run's sessions by step, by review (reviewing, each fix, the rest) and by each issue's fork, each bar split by kind (output, input, cache write, cache read); the token calculator prices them at the API's list price. The runs use the subscription, so this is what the same tokens would cost on the API, not what was paid. | the transcripts, matched to the steps by time and to the forks by session |
| 11 | History | Every run of the runs folder, and the **Run** menu to open an earlier run in parts 1–10. | the runs folder |

After each release and at the end of the run, `reconcile` writes `reconcile.md` into the run's folder: where
the skills' events, the hooks' events and git disagree. The phase's report in the chat gives its path and its
**Result:** line; it is a report, never a gate.
