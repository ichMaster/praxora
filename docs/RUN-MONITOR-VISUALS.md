# Run monitor: capabilities

A local web page that shows one run of a delivery pipeline (the active run, live, or any earlier one), so that
the owner sees where the run is, how fast it goes, what failed and what waits for them, without reading logs.
This document lists the capabilities to carry into another project. It names no project's paths or phases.

**The model it assumes.** A run carries out a plan: version → phase → step → wave → issue. Each node starts,
ends with a status (running, done, failed, held, aborted) and takes time. The pipeline appends events to one
log file per run, and the monitor only reads the logs and reduces them to the figures below.

## 1. Visuals

| # | Capability | The question it answers | What it shows | Interaction |
|---|---|---|---|---|
| 1 | Run selector | Which run is this? | The run's command, id and branch; whether the page is live | Follow the active run, or pick any run |
| 2 | Run header | Where is the run now, and when will it end? | Working time, with time between sessions shown apart and not counted; the path of the node running now, or what is held and why, or how the run ended; the time to finish as a range, from the pace so far and the work left; the log's health (resumes, unreadable lines, a line still being written) | Open the unreadable lines with their reasons |
| 3 | Key figures | How is the run doing as a whole? | Phases done of planned; issues done of known; issues sent back; tests passed and failed; time per issue and issues an hour; review findings open of raised | — |
| 4 | Run tree | What happened, node by node? | The hierarchy with each node's status and time; for an issue its title, size, area, worker, attempts and commit; the reason under a failed or held node; the node running now marked | — |
| 5 | Burn-down | Is the work left shrinking? | Issues left and issues done over time; a band for the range while some phases are not yet split into issues | Table |
| 6 | Velocity | How long does an issue take, and which were hard? | A bar per finished issue, in the order it finished, and the mean; issues that needed several attempts marked | Details on hover; table |
| 7 | Time breakdown | Where did the time go? | Per step: working time, and time waiting for the owner | Details on hover; table |
| 8 | Failure surface | What did not go through on the first try? | Counts by kind: sent back, a red gate, failed, blocked, a question for the owner; each case with where, when and why | Table of every case |
| 9 | Tests by phase | Does the quality hold? | Per phase, at the last validation: tests passed and failed, suite time, lint errors | Table |
| 10 | Review findings | What did review find, and what became of it? | Findings by severity, split by outcome: fixed now, fixed later, deferred, held, not classified | Table: each finding with its commit or where it went |
| 11 | History | Does the pipeline get better from run to run? | Every run: status, start, duration, issues done, first-pass rate, sent back, tests, findings open; the same phase across runs | Open any run in visuals 1–10 |

## 2. Behaviour

| # | Capability | Requirement |
|---|---|---|
| 1 | Live | Updates as the log grows, pushed over a socket; reconnects after a break; with no active run, shows the newest |
| 2 | Resumed runs | A run stopped and resumed stays one run; the gap between its sessions is shown apart |
| 3 | Tolerant reading | A malformed line is set aside and counted, never fatal; a line still being written waits until it is whole |
| 4 | Read only | Writes nothing, changes nothing, and never stops or slows the run; the run does not need the monitor |
| 5 | Local only | Listens on localhost only; refuses other host names and other sites' pages |
| 6 | Offline | No request leaves the monitor: no CDN, no outside fonts, no telemetry |
| 7 | Table view | Every chart has a table with the same data |
| 8 | Empty states | Each visual says what it lacks instead of showing a blank |
| 9 | Safe text | Text from the log is shown as text, never as HTML |
| 10 | Cross-check | A separate report compares what the pipeline claimed with what happened: tool calls recorded by hooks, commits and tags in git. It is a report, never a gate |

## 3. What the run log must carry

| # | Events | Fields | For visuals (§1) |
|---|---|---|---|
| 1 | Run: start, estimate, resumed, aborted, end | Command, branch, plan of phases, estimate, status, reason | 1, 2, 3, 11 |
| 2 | Phase: start, split into issues, skipped, end | Phase, number of issues, status | 2, 3, 4, 5 |
| 3 | Step and wave: start, held, end | Path, reason held, status | 2, 4, 7 |
| 4 | Issue: start, implemented, validated, committed, merged, sent back, failed, blocked, question, end | Id, title, size, area, worker, attempt, commit, gate, reason | 3, 4, 5, 6, 8 |
| 5 | Validation results | Tests passed and failed, suite time, lint errors | 3, 9 |
| 6 | Findings: raised, classified, fixed, deferred, held | Id, phase, severity, outcome, commit or destination | 3, 10 |
| 7 | Tool calls, from hooks (optional) | Tool, command, time, the issue in scope | §2 #10 |
