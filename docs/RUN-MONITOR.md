# The run monitor in a phase

How to watch a `/ship-phase` run on the dashboard and how to reconcile it afterwards, from v0.5 on. The run
monitor was built in v0.4 (ROADMAP §v0.4); its contracts are in CONTRACTS.md §The event log, and the
dashboard's look and the tracker's code are in `tracking/`. Until v0.17 brings the Run panel into Praxora's
page, the dashboard is the only place a run is shown.

## What writes what

| Part | Command or file | What it does |
|---|---|---|
| The run context | `uv run python -m tracking.tracker.run` | `/ship-phase` starts, resumes and ends the run with it. You only use it to close a run by hand (below). |
| The skills' events | `uv run python -m tracking.tracker.emit` | Each delivery skill appends its events to the active run. |
| The hooks | `tracking/hooks/on_tool_use.py`, `on_session_end.py` | Registered in `.claude/settings.json`. During an active run, each Bash, Write and Edit call of a Claude Code session in this repository becomes one `tool.used` event: `ok` from `PostToolUse`, `fail` from `PostToolUseFailure`, since Claude Code sends a call that failed (a red test run included) only to the second. |
| The dashboard | `tracking/dashboard/start.sh`, `tracking/dashboard/stop.sh`; or `uv run python -m tracking.dashboard` in a terminal of its own | Shows the runs on `http://127.0.0.1:8420`. It reads the runs folder and writes nothing. |
| Reconcile | `uv run python -m tracking.tracker.reconcile` | Compares the skills' events, the hooks' events and git, and writes `reconcile.md` into the run's folder. |
| The transcripts | `~/.claude/projects/` (or `$CLAUDE_CONFIG_DIR/projects/`) | Claude Code's own record of each session and subagent. The dashboard reads only each assistant message's model and token counts from the sessions the run's hook events name, for the tokens panel. |
| The runs folder | `tracking/runs/` of the main working tree | Holds one folder per run (`run-YYYYMMDD-HHMMSS/events.jsonl`, later `reconcile.md`), the file `current` that names the active run, and `emit-errors.log` when an event was refused. It is gitignored: nothing here is committed. |

Neither the events nor the dashboard ever stop a step: `emit` and `run` always exit 0, and each hook exits 0
on any input.

## Before the phase

1. Start the dashboard. Either way it listens on `127.0.0.1` only, may be started before or after the run, and
   may be stopped at any time: the run does not depend on it.
   1. **With the scripts**, in the background, from any folder:

      ```bash
      tracking/dashboard/start.sh                 # http://127.0.0.1:8420
      tracking/dashboard/start.sh --open          # the same, and open the page in the browser
      tracking/dashboard/start.sh --port 8421     # when 8420 is taken
      tracking/dashboard/stop.sh                  # stop it (stop.sh --port 8421 for another port)
      ```

      `start.sh` waits until the dashboard listens and prints its address, its PID and its log,
      `~/.praxora/logs/run-monitor-<port>.log`, in a folder only you can open. A dashboard already running on the
      port is left as it is. `stop.sh` stops only the dashboard: another process on the port is never stopped,
      and nothing is started on a port another process holds. Both find the process with `lsof`.
   2. **In a terminal of its own**, in the foreground, stopped with Ctrl-C:

      ```bash
      uv run python -m tracking.dashboard               # http://127.0.0.1:8420
      uv run python -m tracking.dashboard --port 8421   # when 8420 is taken
      ```

2. Open `http://127.0.0.1:8420` (or `http://localhost:8420`) in a browser. Any other host name, or a page of
   another site, gets `403 forbidden_origin`.
3. Run `/ship-phase vA.B` in Claude Code. At its start it runs `run pending`:
   1. no unfinished run: it starts a new one, and writes `run.start` and the estimate;
   2. an unfinished run (one still active, or the last one, closed when its session ended): it asks you to
      **resume** it or start a **new** one; a new run closes an open one as `run.aborted` and names it in its
      own `run.start`.

## During the phase

The page follows the active run live, over its socket; with no active run it shows the newest one.

1. **The header:** the elapsed time, which counts only the agent's working time, **Now** (the deepest running node, e.g.
   `v0 › v0.5 › execute-issues › wave 1 › PRAX-017`), **Estimated to finish** (a range, from the estimate
   `/ship-phase` writes at the start and the run's pace so far, with the reviews still to come), and the run's
   health: what waits for you, and any line of the log set aside or torn. The clock stops while the run waits
   for you (the owner's trial, a question) and between sessions: both are shown apart under it and not
   counted, so a run left overnight shows the hours it worked, not the hours it waited.
2. **The key figures** and the **Run tree:** the version, the phase, each step, each wave and issue with its
   fork, and their working durations (without the time waiting for you); the node that runs now is bold. A review step (the phase's review and the
   version's) shows a bar of its findings settled (fixed, deferred or held) out of those raised, and under it
   one row per finding: its severity, its title, its state, and its fix's gate runs, the red ones marked. A
   review the owner skipped shows as skipped, with the reason.
3. **The seven panels:** Burn-down, Velocity, Where the time went, Failure surface (what was sent back, failed,
   blocked or asked), Tests by phase, Review findings, Where the tokens went. Each has a **Table** button that
   shows its data as a table.
   1. **Where the time went** shows each step's working and waiting time, and below it each review's working
      time split into reviewing, each fix (with its gate runs, red and green) and the rest (the records and
      the document).
   2. **Tests by phase** counts each phase's gate runs, the fixes' runs among them, and the test commands the
      hooks saw, red and green: a fix that went red before it went green shows here.
   3. **Where the tokens went** shows the tokens of the run's sessions, each bar split by kind (output, input,
      cache write, cache read) and labelled with its cost at the API's list price: by step, then each review
      split like its time (reviewing, each fix, the rest), then each issue's fork. A message counts for the
      step running when it was written; a fork's message for its issue, whenever it was written; a message
      while no step ran shows as **outside a step**, and one of a session that neither started nor resumed
      the run (a second session in this repository) as **other sessions**.
   4. **The token calculator,** beside it, sets out each model's tokens of each kind, the price per million
      and their cost, and the total, also in the **Tokens** key figure. The runs use the subscription, so the
      cost is what the same tokens would cost on the API, not what was paid. The prices are in
      `tracking/tracker/usage.py`; a model without one shows `no price` and adds nothing to the cost.
4. **The estimate:** the issues' part comes from the pace of the issues done; each review still to come adds
   the mean time of the reviews already ended, else the estimate's own figure for a review, else an hour. Review
   time is never counted into the issues' pace.
5. **History** lists every run of the runs folder; the **Run** menu at the top shows an earlier run.

Things to know while a run is active:

1. **Every Claude Code session in this repository records into it**, a second one you open included: the hooks
   are the project's, and they write while `current` names a run. Calls made outside the run's work show in
   reconcile as test runs charged to no issue.
2. **Closing the session that runs `/ship-phase` stops the run, not the work.** Its `SessionEnd` hook writes
   `run.aborted` for a run the session wrote into and releases `current`, so the page shows it as failed and
   no other session records into it. The next `/ship-phase` still offers it: **resume** opens it again
   (`run.resumed`, with the time between the sessions shown apart), **new** starts a run that names it. Both
   runs stay in History.
3. **A replay waits for the real run.** The replay command refuses while a run is active or unfinished, since
   its own run would become the active one; it says how to close the run when you no longer want it.
4. **A refused event** (bad JSON, an unknown type, a scope the schema does not accept) is not written; its
   reason goes to `tracking/runs/emit-errors.log`. The step goes on.

## After the phase: reconcile

`/ship-phase` runs it itself (D-059): after each phase's release, for the run so far, and once more after the
run ends, for the whole run. Each phase's report and the run's summary give the report's path and its
**Result:** line. For any other moment, run it by hand, at any time during the run for a report so far or
afterwards for an earlier run:

```bash
uv run python -m tracking.tracker.reconcile                       # the active run, else the newest
uv run python -m tracking.tracker.reconcile run-20261208-091500   # an earlier run, by its id
```

It prints the report's path, `tracking/runs/<run-id>/reconcile.md`, and exits 0 whatever it finds: it is a
report, never a gate. Git is only read, in the main working tree (`--repo <path>` names another).

The report's table counts the lines read and set aside, the tool calls and test runs the hooks saw, the issues
whose skill reported its tests, and the commits and tags the skills claimed. Then a section for each kind of
disagreement:

| Section | What it usually means | What to do |
|---|---|---|
| The hooks recorded nothing in this run | The hooks were not registered, or the session started before `.claude/settings.json` registered them | Restart the session; check `.claude/settings.json` |
| Tests the hooks saw that no skill reported | An issue ran its tests, but its skill wrote no `issue.validate.end` | A gap in the skill's events: raise it in the phase's review |
| Tests a skill reported that the hooks did not see | A skill wrote `issue.validate.end`, but no test run was seen in that issue | The claim is not backed by a run: rerun the gates on the commit, and raise it in the review |
| Test runs charged to no issue | Tests ran outside any issue: the baseline gates, the owner's trial, the test audit, the review, the release, or another session | Expected in small numbers; many of them inside `execute-issues` point to a scope the hook could not find |
| Commits a skill claimed that git does not hold | A commit named in `issue.commit`, `issue.merged` or `finding.fixed` is not in git: dropped after a red gate, amended, or a wrong hash | Expected for an issue that was sent back; otherwise check `git log` and raise it in the review |
| Tags a skill claimed that git does not hold | `release.tagged` names a tag git does not have | Check `git tag` and whether the release was pushed |

A disagreement that points to a defect in a skill or the tracker goes into the phase's review
(`/review-and-fix-issues vA.B`) as a finding; if the phase is already released, into the bug log of the
release in use.

## Trying the dashboard without a phase

A golden run replayed into the runs folder plays like a live run, in about two to three minutes:

```bash
uv run python -m tracking.tracker.replay tests/tracking/golden/runs/waves/events.jsonl
uv run python -m tracking.tracker.replay <events.jsonl> --speed 60 --max-gap 2   # the defaults
```

The other golden runs are in `tests/tracking/golden/runs/`: `sequential`, `resumed`, `aborted`,
`quarantine` and `hostile`. A replayed run ends by itself and releases `current`. Reconcile over it reports the synthetic run's
commits and tag as missing from git, as it should.

## When something is wrong

| What you see | Why | What to do |
|---|---|---|
| The dashboard does not start: the address is in use, or `start.sh` says the port is held by another process | Another process holds 8420 | `--port N`, or find it with `lsof -nP -iTCP:8420 -sTCP:LISTEN` |
| `start.sh` says the log is a link or another user's file | Something other than `start.sh` put a file there | Look at it, remove it, and start again |
| `start.sh` says the dashboard did not start | It failed at its start | Read the end of its log, which `start.sh` prints, and the whole log at `~/.praxora/logs/run-monitor-<port>.log` |
| `stop.sh` says the dashboard still listens after 5 s | It did not stop on `SIGTERM` | `kill -9 <PID>`, with the PID `stop.sh` prints |
| The page shows `forbidden_origin` | It was opened under another host name or port | Open the address the command printed |
| The page shows an earlier run, not the one you expect | No run is active (`current` is missing), so it shows the newest | Expected between phases; the Run menu shows any run |
| `/ship-phase` asks to resume a run you no longer want | The run was left open, or its session ended | Choose **new**: it closes an open run as aborted and names the old run in its own start |
| A run stays open with no session behind it | The session stopped without its `SessionEnd` hook | Resume it with the next `/ship-phase`, or close it: `uv run python -m tracking.tracker.run finish --phases 0 --issues 0 --status fail` |
| The header names a line set aside: `ends version v0 while phase vA.B is open` | `version.end` was written before the phase's `phase.end` (which needs `data.tag`) | Nothing was lost: the version is still open. End the phase, then the version; if the run has already ended, resume it first (`uv run python -m tracking.tracker.run resume <run-id>`) and finish it again |
| The header names lines set aside: `names wave N, which is not open`, and the tree has no waves or issues | The `wave.start` or `issue.start` was refused (a `*.start` event has no status), so every later event of that wave is set aside | The emit command prints each refusal on stderr after `refused: `, and `tracking/runs/emit-errors.log` keeps it: send the start again corrected, before the next event of that wave |
| The runs folder has grown | Each run is a folder | Delete old run folders by hand, never the one `current` names |
| The tokens panel says no tokens were read | The run's hook events name no session (a run recorded before the hooks wrote one), or the transcripts are not under `~/.claude/projects/` (another machine, or `CLAUDE_CONFIG_DIR` set for Claude Code but not for the dashboard) | Start the dashboard with the same `CLAUDE_CONFIG_DIR` as Claude Code; a run recorded without sessions has no tokens to show |
