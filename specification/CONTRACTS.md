# Contracts — Praxora

The data contracts: what each route takes and returns, every socket message, and every file format
Praxora reads or writes. Other documents cover the rest:

- **Which seams are contracts**, and the rule for changing them: [ARCHITECTURE.md](ARCHITECTURE.md)
  §Contracts.
- **What each route may write**, and which git operations it may run: [ACCESS.md](ACCESS.md).
- **What the page does with the data:** [UX.md](UX.md).

A change to a shape here updates this file, ARCHITECTURE.md when the list of contracts changes, and the test
that pins it, in the same commit. Each section is marked with the phase that delivers it
([ROADMAP.md](ROADMAP.md)). The shapes of v1–v8 are written here when their phases are written.

## Conventions

- **Encoding.** JSON in UTF-8, field names in `snake_case`.
- **Times.** ISO 8601 in UTC with millisecond precision and a `Z` (`2026-12-04T14:22:31.482Z`).
- **Paths.**
  - A project path is relative to the project root, separated by `/`, without a leading `/`; the root
    itself is `""`.
  - Every path parameter passes the path rule (ARCHITECTURE §Contracts) before anything reads it.
  - An absolute path appears only where a field says so (`root`, `projects_dir`).
- **The token.**
  - **HTTP:** every `/api/*` request carries `Authorization: Bearer <token>`.
  - **Sockets:** a socket offers the subprotocols `praxora` and `<token>`
    (`new WebSocket(url, ["praxora", token])`). The server checks the token before it accepts, and answers
    with the subprotocol `praxora`.
  - **Refused:** a request without the token, or with it in a query string, gets `401 unauthorized`.
- **The origin** (v0.5, D-049). Every `/api/*` request and every socket's handshake has the `Host`
  `127.0.0.1:<port>` or `localhost:<port>`, and, when the browser sends one, the `Origin`
  `http://127.0.0.1:<port>` or `http://localhost:<port>`; any other value gets `403 forbidden_origin`,
  before the token is checked. A client that sends no `Origin` is checked by its token alone. From v6.1 the
  allowed names come from the environment's configuration.
- **Errors.** An HTTP error has its status and the body `{"error": {"code": "<code>", "message": "<plain
  words>"}}`. A socket error is the message `{"type": "error", "code": "<code>", "message": "…"}`.

  | Code | HTTP | When |
  |---|---|---|
  | `unauthorized` | 401 | the token is missing or wrong |
  | `forbidden_origin` | 403 | a `Host` or `Origin` header that is not the server's own address (v0.5) |
  | `no_project` | 409 | any route or socket other than `GET /api/projects`, `POST /api/projects/clone`, `POST /api/projects/open` and the settings routes, before a project is open (`GET /api/project` included) |
  | `bad_request` | 400 | a missing or malformed field, a clone URL that is not GitHub's, a projects folder that cannot be made |
  | `outside_project` | 400 | a path parameter that leaves the project root |
  | `not_found` | 404 | the project, path, commit, terminal, session, decision or run does not exist |
  | `project_open` | 409 | opening a project while one is open, without the owner's confirmation |
  | `turn_running` | 409 | an action that needs the chat to be idle |
  | `too_large` | 413 | a JSON request body or a socket message over 1 MiB (v0.6); an attachment over its limit (v0.13) |
  | `exists` | 409 | a clone into a folder that exists |
  | `stale_plan` | 409 | a pipeline install whose plan no longer matches the project (v0.18) |
  | `stale_settings` | 409 | a chat `trust` whose list of the project's settings changed after the page showed it (v0.6) |
  | `git_failed` | 502 | git exited with an error; `message` carries its output |
  | `sdk_failed` | 502 | the Agent SDK failed |
  | `not_subscription` | 503 | `system/init` reported an `apiKeySource` other than `none`, or a settings file the session loads sets an `apiKeyHelper` or an `ANTHROPIC_*` or `CLAUDE_CODE_USE_*` variable in its `env`, or is not a JSON object the server can read (the prompt is refused before any CLI starts) |
  | `internal` | 500 | anything else |

- **The size limit** (v0.6; code review v0.5 #9). A JSON request body or a socket message over 1 MiB
  (1 048 576 bytes) is refused with `too_large` before it is parsed: a body is read no further than the limit,
  and a socket stays open. An attachment (v0.13) has its own limits.
- **Sockets.** One JSON object per text frame, each with a `type`. A receiver ignores the fields it does not
  know; a message without a required field is answered with `bad_request`. A socket without a valid token
  is refused at the handshake. A socket the server cannot serve (`no_project`, an unknown terminal) is
  accepted, gets one `error` with the code, and is closed with the WebSocket code 1008.

## HTTP routes

### `GET /api/projects` (v0.5)

```json
{
  "projects_dir": "/Users/owner/praxora-projects",
  "exists": true,
  "environment": null,
  "open": "stoa",
  "projects": [
    {"name": "stoa", "branch": "main"},
    {"name": "lumi", "branch": null}
  ]
}
```

- A project is a subfolder that is a git repository or a linked worktree of one (a `.git` folder or a
  `.git` file). A clone in progress (a hidden `.praxora-clone-*` folder) is not one.
- `exists` is `false` when the folder is missing; `projects` is then empty.
- `projects` is sorted by name.
- `branch` is `null` on a detached HEAD.
- `environment` is `"stable"` or `"dev"` from v6.1, `null` before.
- `open` is the open project's name, or `null`.

### `POST /api/projects/clone` (v0.5)

Request: `{"url": "https://github.com/owner/repo.git"}`. An SSH URL (`git@github.com:owner/repo.git`)
works too. The folder takes the repository's name. git clones into a hidden folder of the projects folder,
`.praxora-clone-<random>`, which the list never shows and `open` never opens; it takes the repository's name
only when the clone has succeeded.

Response `201`: `{"name": "repo", "branch": "main"}`.

Errors:
- `bad_request`: not a GitHub URL, or a URL that starts with `-`, or a body with no `url` string, or a
  projects folder that cannot be made (a file is there), with the path in the message;
- `exists`: the folder is already there, before the clone or once it has ended;
- a missing projects folder is created first, and is not an error;
- `git_failed`: the clone itself failed; the message holds git's own output, and the clone leaves no
  folder behind.

### `POST /api/projects/open` (v0.5; v6.1)

Request: `{"name": "stoa", "confirm": false}`.

- **v0:** a second open in the same window is `project_open`.
- **From v6.1:** opening another project while one is open needs `"confirm": true`. Without it the answer
  is `project_open`, and the page asks the owner. While a chat turn runs the answer is `turn_running`.
  The open project's chat session and terminals end.

Response: the `GET /api/project` object.

Errors:
- `bad_request`: a body with no `name` string, a name that is no folder name (empty, `.`, `..`, or one
  holding `/`, `\` or NUL), or a `confirm` that is not a boolean;
- `not_found`: no project of that name in the projects folder.

### `GET /api/project` (v0.5)

```json
{"name": "stoa", "root": "/Users/owner/praxora-projects/stoa", "branch": "main", "head": "3f2c1a9…", "environment": null}
```

`branch` is `null` on a detached HEAD, and `head` is `null` in a repository with no commit.

### Settings (v0.5)

`GET /api/settings` answers Praxora's settings; `PUT /api/settings` takes the same object, keeps it in
`~/.praxora/settings.json` (§Files) and answers it. Both work before a project is open.

```json
{"theme": "system"}
```

- **`theme`:** `system` (follow the system's appearance), `light` or `dark`; any other value is
  `bad_request`.

### `GET /api/tree?path=` (v0.8)

`path` is a folder; missing means the root. The folders come first, then the files, each group sorted by
name. `.git` and the entries git ignores (ARCHITECTURE §Files) are left out.

```json
{
  "path": "app",
  "entries": [
    {"name": "server", "path": "app/server", "kind": "dir"},
    {"name": "main.py", "path": "app/main.py", "kind": "file", "size": 1834}
  ]
}
```

`kind` is `dir`, `file` or `symlink`; a symlink that leaves the project is listed and never followed.

### `GET /api/file?path=` (v0.8)

```json
{
  "path": "specification/ROADMAP.md",
  "kind": "markdown",
  "language": "markdown",
  "size": 48213,
  "content": "# Roadmap — Praxora\n…",
  "editor_url": "vscode://file/Users/owner/praxora-projects/stoa/specification/ROADMAP.md:1"
}
```

- **`kind`:** one of the following.
  - `text`: highlighted as `language`, or plain when `language` is `null`;
  - `markdown`: rendered;
  - `binary` or `too_large`: `content` is `null` and the page shows the name, the size and the link. A
    file over 1 MiB is `too_large`.
- **`editor_url`:** on the Linux box (v6.1) it is `vscode://vscode-remote/ssh-remote+<box>/<path>:1`,
  with `<box>` the `host` of the server's own environment (§`~/.praxora/config.toml`;
  [DEPLOYMENT.md](DEPLOYMENT.md) §Open in VS Code on the box).

### `GET /api/git/log?skip=&limit=` (v0.9)

`skip` defaults to 0, `limit` to 50 and is at most 200. Newest first. A repository with no commit gives
`{"commits": [], "more": false}`.

```json
{
  "commits": [
    {
      "sha": "3f2c1a9…", "short": "3f2c1a9", "date": "2026-12-04T14:22:31.000Z",
      "author": "owner", "subject": "PRAX-012: The file tree",
      "parents": ["9b1e…"], "tags": ["v0.8.0"], "branches": ["main"]
    }
  ],
  "more": true
}
```

### `GET /api/git/commit/{sha}` (v0.9)

`sha` is 4 to 40 hexadecimal characters; anything else is `bad_request`.

```json
{
  "sha": "3f2c1a9…", "short": "3f2c1a9", "date": "…", "author": "owner",
  "subject": "…", "body": "…", "parents": ["9b1e…"],
  "files": [
    {"path": "app/server/files.py", "status": "modified", "binary": false},
    {"path": "app/web/tree.js", "status": "renamed", "old_path": "app/web/files.js", "binary": false}
  ],
  "diff": "diff --git a/app/server/files.py b/app/server/files.py\n…"
}
```

`status` is `added`, `modified`, `deleted` or `renamed`. `diff` is the unified diff, which the page shows
with diff2html as text, never as HTML.

### `GET /api/git/status` (v0.9)

```json
{
  "branch": "main", "head": "3f2c1a9…",
  "files": [{"path": "app/server/git.py", "status": "modified"}, {"path": "notes.md", "status": "untracked"}],
  "diff": "…"
}
```

`status` adds `untracked` to the commit statuses. `diff` covers the tracked files, staged and unstaged
together, against HEAD, and each untracked file as a new file; a binary file is named without its content.
`branch` is `null` on a detached HEAD; with no commit `head` is `null` and every file is new.

### Terminals (v0.10)

- `GET /api/terminals` →
  `{"terminals": [{"id": "t1", "title": "zsh", "cwd": "", "started": "…", "running": true}]}`.
- `POST /api/terminals` with `{"cols": 120, "rows": 32}` (optional) → `201` with one terminal object. The
  shell starts in the project root.
- `DELETE /api/terminals/{id}` → `204`; `not_found` for an unknown id.

### `GET /api/sessions` (v0.11)

```json
{"sessions": [{"id": "5b0e…", "title": "Wire the file tree", "updated": "…", "current": true}]}
```

From the SDK's `list_sessions`; `title` is the session's summary, or its first prompt.

### `GET /api/files/search?q=&limit=` (v0.11)

The `@` file search over the file index (ARCHITECTURE §Change detection). `limit` defaults to 20 and is at
most 100. Best match first; an empty `q` returns no files.

```json
{"files": [{"path": "app/server/files.py", "score": 0.92}]}
```

### `POST /api/attachments` (v0.13)

A file the owner attaches to a chat message, sent as `multipart/form-data` with one part, `file`. The server
keeps it as `~/.praxora/attachments/<id>/<name>`, where `<name>` is the file's base name, and answers `201`:

```json
{"id": "a7c3e91f", "name": "screenshot.png", "kind": "image", "media_type": "image/png", "size": 482113}
```

- **`kind`:** `image` for PNG, JPEG, GIF and WebP, `file` for anything else.
- **Limits:** an image over 5 MiB, or any file over 32 MiB, is `too_large`, and nothing is kept.
- **`id`:** random, 8 hex digits; the page passes it in `prompt.attachments`.

### `GET /api/documents?q=` (v0.14)

```json
{
  "groups": [
    {"name": "Specification", "documents": [{"path": "specification/ROADMAP.md", "title": "Roadmap — Stoa", "modified": "…"}]}
  ],
  "by_phase": [
    {"phase": "v0.5", "issues": "specification/implementation/v0.5-issues.md",
     "execution_report": null, "review": null}
  ],
  "recent": ["specification/ROADMAP.md"]
}
```

`title` is the document's first heading, or its file name. `q` keeps the documents whose title contains
it, case ignored; without it every document is listed.

### Decisions (v0.15)

- **`GET /api/decisions?status=&document=`:** `{"open": [<record>…], "history": [<record>…]}`, each record
  in its current state (§`.praxora/decisions.jsonl`).
- **`POST /api/decisions`:**
  - Request: `{"question": "…", "options": ["…", "…"], "chosen": null, "rationale": null, "links": [],
    "due": null, "supersedes": null}`; `due` and `supersedes` may be left out.
  - With `chosen` set, the record is decided by the owner at once; without it, it opens in the queue.
  - With `supersedes: "D-###"`, the old record must be decided: the server appends the new record, then
    a `superseded` line for the old one with `superseded_by`. An unknown id is `not_found`; an open or
    superseded one is `bad_request`.
  - Response `201`: the record.
- **`POST /api/decisions/{id}/answer`:**
  - Request: `{"chosen": "…", "rationale": "…"}`; `chosen` must be one of the options.
  - Response: the record. A decision that is not open is `bad_request`.
- **`POST /api/decisions/groups/{group}/answer`** (v0.20): a decision table answered at once.
  - Request: `{"accept": "recommended", "rows": {"D-031": {"chosen": "…", "rationale": "…"}}}`: every open
    record of the group not named in `rows` takes its recommended option; `rows` may be empty.
  - Every record of the group must be open, and every named one must belong to it; otherwise
    `bad_request`, and nothing is written. A record with no recommendation must be named in `rows`.
  - Response: `{"records": [<record>…]}`, in id order. `DECISIONS.md` is generated once, after the last line.

### `GET /api/roadmap` (v0.16)

```json
{
  "versions": [
    {
      "id": "v0", "title": "Prototype", "status_line": null,
      "phases": [
        {
          "id": "v0.5", "title": "Skeleton", "status": "completed",
          "status_line": "✅ completed — released `v0.5.0` on 2026-12-20.", "mismatch": null, "outlined": false,
          "artifacts": {
            "issues": "specification/implementation/v0.5-issues.md",
            "execution_report": "specification/implementation/v0.5-execution-report.md",
            "review": "specification/implementation/v0.5-code-review.md",
            "tag": {"name": "v0.5.0", "sha": "3f2c1a9…"}
          },
          "issue_count": 4
        }
      ]
    }
  ],
  "released": 1,
  "total": 35
}
```

- **`status`:** `completed` (its tag `vA.B.0` exists), `in_progress` (its issues file exists) or
  `planned`.
- **`mismatch`:** `null`, or a sentence naming the disagreement between the status and the ROADMAP Status
  line.
- **`status_line`:** the text after `**Status:**`, of the version or the phase, or `null` when it has none.
- **`tag`:** the release tag `vA.B.0` and its commit, or `null`; the page links the commit to Commits.
- **`outlined`:** `true` for a phase only outlined under v1–v8 (a `- vA.B — …` line); it is `planned`,
  with no Status line and no artifacts.
- **`total`** counts every phase, the outlined ones included; **`released`** the phases whose tag exists.

### Runs (v0.17)

The open project's pipeline runs, from its runs folder (§The event log): `tracking/runs/` in v0.17; from
v0.19 the folder the open project's configuration names (`runs.dir` in `.claude/pipeline/config.yaml`), and
`tracking/runs/` when it names none. Both routes read only. A specification skill's run (v0.19) has no
versions or phases: its tree is its steps.

**`GET /api/runs`:**

```json
{
  "folder": "tracking/runs",
  "exists": true,
  "current": "run-20261204-142231",
  "runs": [
    {
      "id": "run-20261204-142231", "command": "/ship-phase v0.8", "plan": ["v0.8"],
      "started": "2026-12-04T14:22:31.482Z", "ended": null, "status": "running", "reason": null
    }
  ]
}
```

- **`runs`:** newest first. `status` is `running` (no `run.end` or `run.aborted` yet), `ok` or `fail`
  (`run.end` with that status, or `run.aborted`). `reason` is `run.aborted`'s reason, or `null`.
- **`current`:** the id in the folder's `current` file, or `null`; a `current` that does not hold a run id
  (`run-YYYYMMDD-HHMMSS`) names no run, for every reader and writer.
- **A missing folder** gives `"exists": false` and an empty `runs`.

**`GET /api/runs/{run_id}`:**

```json
{
  "id": "run-20261204-142231", "command": "/ship-phase v0.8", "plan": ["v0.8"], "status": "running",
  "reason": null, "started": "2026-12-04T14:22:31.482Z", "ended": null, "seq": 418, "set_aside": 0,
  "header": {
    "running": ["v0", "v0.8", "execute-issues", "wave 2", "PRAX-012"],
    "eta": {"low_s": 1800, "high_s": 3600, "reviews_s": 3600}
  },
  "kpi": {
    "phases_done": 0, "phases_planned": 1, "issues_done": 3, "issues_planned": 7,
    "sent_back": 1, "tests_passed": 212, "tests_failed": 0, "red_runs": 1, "red_test_commands": 4,
    "tokens": 48211730, "tokens_cost_usd": 19.402311
  },
  "tree": [
    {
      "kind": "version", "id": "v0", "status": "running", "reason": null, "started": "…", "ended": null,
      "children": [
        {"kind": "phase", "id": "v0.8", "status": "running", "started": "…", "ended": null, "children": [
          {"kind": "step", "id": "execute-issues", "status": "running", "started": "…", "ended": null, "children": [
            {"kind": "wave", "id": "2", "status": "running", "started": "…", "ended": null, "children": [
              {"kind": "issue", "id": "PRAX-012", "status": "running", "started": "…", "ended": null,
               "issue": {"fork": "a3f9…", "attempts": 2, "sent_back": [{"reason": "conflict", "attempt": 1}], "sha": null},
               "children": []}
            ]}
          ]}
        ]}
      ]
    }
  ]
}
```

- **The state** is the tracker reducer's (`tracking/tracker/reduce.py`), the same the dashboard of v0.4 shows
  for the run; this route sends it unchanged.
- **Beyond the example**, the state gives:
  - each node its `elapsed_s`, its working time: less the gaps of a resumed run and the time its steps (itself,
    when it is a step) waited for the owner; an issue's `issue` also its `size`, `area`,
    `title` and `gh_number`, and its `fork` is that attempt's;
  - `header.held`: the node waiting now, `{path, reason}`, or `null`;
  - the run's `resumes`, `elapsed_s` (its working time, `panels.time.active_s`: the clock stops while a step
    waits for the owner and between sessions), `idle_s`, `git` and `baseline`; `torn`, a last line still without its
    newline; `quarantine`, each set-aside line's number and reason (the first 100);
  - `panels`, the data of the dashboard's charts:
    - `burndown`: a series of `{t_s, done, remaining_low, remaining_high, undecomposed}`, a point at each change
      of the work left;
    - `velocity`: each issue done with its duration, `mean_issue_s` and `issues_per_hour`;
    - `time`: where the time went: each step's working and waiting seconds, each phase's, and the run's
      `active_s`, `held_s` and `idle_s`; and `reviews`, each review step's time: `{phase, step, active_s,
      reviewing_s` (to the last finding it raised before its first fix)`, fixing_s, other_s` (the records and
      the document)`, findings, fixes: [{finding, severity, fix_s, runs, red_runs}], test_commands,
      red_test_commands}`, a fix's time running from the fix or the finding before it;
    - `failures`: `sent_back`, `red_gates`, `failed`, `blocked` and `questions`;
    - `tests`: by phase, `{phase, runs, red_runs, review_runs, review_red_runs, passed, failed, duration_s,
      ruff_errors, test_commands, red_test_commands}`: the gate runs (`issue.validate.end` and
      `finding.validate.end`), the red ones and those of review fixes apart, the last run's tests, and the test
      commands the hook saw (`tool.used` of the kind `tests`), the red ones apart;
    - `findings`: each review finding with its `step`, severity, disposition, outcome, `sha` or `home`, its
      gate runs (`runs`, `red_runs`, `last_run`) and its fix's time (`fix_s`);
    - `tokens`: where the tokens went, from the Claude Code transcripts of the sessions the run's `tool.used`
      events name (`tracking/tracker/tokens.py`; only each assistant message's `model` and `usage` are read,
      each message id once). A count is `{input, output, cache_read, cache_write, total, messages, cost_usd}`,
      `cost_usd` at the API's list price (`tracking/tracker/usage.py`; the runs use the subscription, so it is
      what the same tokens would cost on the API). It gives `sessions`, the sessions the hooks saw; `total`;
      `steps`, each `{step, …count}`; `issues`, each `{issue, phase, fork, …count}`, a fork's messages; `reviews`,
      each `{phase, step, total, reviewing, fixes: [{finding, severity, …count}], other}`, a message in a fix's
      span (from the fix or the finding before it to the fix) for that fix; `outside`, the run's messages while
      no step ran; `other_sessions`, those of a session that neither started nor resumed the run (the first
      `tool.used` after `run.start` or `run.resumed` names the session that did); `models`, each `{model,
      …count}`; and `calculator`, each `{model, fast, kind, tokens, price_per_mtok, cost_usd}`, a model's tokens
      of one kind (`input`, `output`, `cache_read`, `cache_write_5m`, `cache_write_1h`) times its price per
      million (`null` for a model without a price). A message outside the run's time is not counted. Without a
      transcript every count is 0. `kpi.tokens` and `kpi.tokens_cost_usd` are its total.
- **A node** is a version, phase, step, wave, issue or finding, or the run's `harden` sweep at the top level.
  Every node has `kind`, `id`, `status`, `reason`, `started`, `ended` and `children`; the other nodes of the
  example leave `reason` out for brevity.
- **A review in the tree.** A step that reviews the code (`review-and-fix-issues`, `review-version`), or whose
  events name findings, has `review`: `{findings, high, medium, low, fixed, deferred, held, open, runs,
  red_runs, test_commands, red_test_commands}`, its progress; its findings follow its other children, each a
  node of the kind `finding` with `finding`: `{severity, title, disposition, home, outcome, sha, runs,
  red_runs, last_run}`. A finding is `ok` once fixed (now or hardened), `skip` once deferred or classified to
  be (`reason` its home), `held` when held, `running` while its fix has gate runs, `fail` when its review
  ended with it open, else `pending`; its `elapsed_s` is its fix's time. A finding is under each review that
  names it: the one that raised it, and a later one that takes it up.
- **`status`** of a node: `pending`, `running`, `ok`, `fail`, `skip` or `held`. `reason` is the reason of
  a held step (`step.held`), a red gate (`gate.blocked`), a skipped phase, a blocked issue or a question,
  or `null`.
- **`header.running`:** the path to the deepest running node; empty when nothing runs.
- **`eta`:** `null` before `run.estimate`; then the issues left (counted where a phase is decomposed, the
  estimate's range where it is not) times the seconds per issue (the run's working seconds per issue done, its
  reviews' seconds apart, the estimate's before any is done), plus the reviews left (`reviews_s`), widened by
  half over the square root of the issues done plus one; `{0, 0, 0}` once the run has ended. The reviews left
  are each planned phase's review and, in the last phase of each version in the plan, the version's review,
  until it ends or is skipped, and none that the estimate gives `0` before it starts (the configuration turns
  it off for the phase): before it starts, the mean of the run's reviews of its kind that ended, else the
  estimate's `review_s` or `version_review_s`, else an hour; while it runs, its open fix-now findings
  times its own time per fix, or what is left of that prior before its first fix.
- **`seq`:** the number of lines read. **`set_aside`:** the lines set aside, which change nothing: they fail
  the schema, or do not fit the run (the scope names a node that is not open, the line ends a node that is
  not open, ends a version while a phase of it is open, follows the run's end or belongs to another run), or
  could not be applied. A version ends only after its phases: an ended version never opens again, so a
  phase still open under it could never end.
- **`issue.sha`:** the merged commit on the branch (`issue.merged`), or `null`.
- **`run_id`:** it must match `run-YYYYMMDD-HHMMSS` (`bad_request` otherwise) and name a folder in the runs
  folder (`not_found` otherwise).

### Pipeline (v0.18)

The open project's copy of the delivery pipeline (ARCHITECTURE §Delivery pipeline;
[features/pipeline-install.md](features/pipeline-install.md)). The same logic runs the command
`praxora pipeline` (v0.13).

**`GET /api/pipeline`:**

```json
{
  "release": {"version": "0.18.0", "source": "stable"},
  "installed": {"version": "0.17.0", "commit": "4e7edc5", "date": "2026-12-20T10:02:11.000Z"},
  "update": true,
  "changed": [".claude/skills/ship-phase/SKILL.md"],
  "conflicts": [],
  "config_missing": ["spec.deployment"],
  "guide_missing": ["Design"]
}
```

- **`release`:** the running Praxora's version; `source` is `stable`, or `dev` with the version
  `<version>-dev+<commit>`.
- **`installed`:** the manifest's version, commit and date, or `null` when the project has no manifest.
- **`update`:** the release differs from the installed version.
- **`changed`:** installed files whose hash no longer matches the manifest. **`conflicts`:** the project's
  own skills that have a pipeline skill's name.
- **`config_missing`, `guide_missing`:** the configuration's keys and the guide's sections the skills read
  and the project lacks; both empty when the files are complete, and every item when a file is absent.

**`POST /api/pipeline/plan`:** no request body. Writes nothing.

```json
{
  "plan_id": "9c1f…",
  "add": [".claude/skills/design-options/SKILL.md"],
  "replace": [".claude/skills/generate-issues/SKILL.md"],
  "changed": [".claude/skills/ship-phase/SKILL.md"],
  "keep": [".claude/pipeline/config.yaml"],
  "conflicts": []
}
```

- **`plan_id`:** a hash of the plan and of the state of every file it names.
- **`changed`:** the files that wait for the owner's choice: keep the project's file or take the release's.
- **`keep`:** the configuration and the guide when they exist, and every conflict; never written.

**`POST /api/pipeline/install`:**
- Request: `{"plan_id": "9c1f…", "choices": {".claude/skills/ship-phase/SKILL.md": "keep"}}`; every file of
  `changed` must have a choice, `keep` or `take` (`bad_request` otherwise).
- Writes the files of `add`, `replace` and each `take`, then the manifest. Runs no git command that changes
  the repository.
- `stale_plan` when the project's files no longer give the same `plan_id`. Any branch is a target, the default
  branch included (D-076).
- Response: `{"written": [paths…], "installed": {"version", "commit", "date"}}`.

## The chat socket `WS /ws/chat` (v0.6; v0.7; v0.11; v0.12; v0.13)

### From the page

| Type | Fields | From |
|---|---|---|
| `prompt` | `text`; `mentions`: project paths picked with `@` (v0.11); `attachments`: ids from `POST /api/attachments` (v0.13) | v0.6 |
| `trust` | `digest`: the `settings_digest` of the `session` whose `project_settings` the page showed: the owner trusts the open project's own settings as listed there | v0.6 |
| `permission_response` | `request_id`; `decision`: `allow`, `allow_rule` or `deny`; `rule`: one of the request's `suggestions[].rule`, unchanged, with `allow_rule`; `note`: with `deny`, optional | v0.7 |
| `set_mode` | `mode`: `default`, `acceptEdits`, `plan` or `bypassPermissions`; `confirmed`: `true`, required for `bypassPermissions`, which the page sends once the owner has confirmed it | v0.7 |
| `interrupt` | — | v0.11 |
| `resume` | `session_id`: a session from `GET /api/sessions`, or `null` for a new session | v0.11 |
| `set_model` | `model`: one of the `id`s of `session.models`, or `null` for the CLI's default | v0.12 |
| `set_effort` | `effort`: `low`, `medium`, `high`, `xhigh` or `max`, or `null` for the CLI's default | v0.12 |

A `prompt`, a `trust` or a `resume` while a turn runs is `turn_running`; a `trust` adds the project's root to
`trusted_projects` of `~/.praxora/settings.json` (§Files), and the server answers it with `session`, now
`trusted: true`; the next turn connects a client that loads the project's setting sources (`project` and,
from v0.7, `local`), resuming the session. A `trust` whose `digest` is missing or is not the project's `settings_digest` as it is now (its
settings changed after the list was shown) is `stale_settings`: nothing is trusted, and the server sends
`session` with the list as it is now. A `trust` for a project already trusted, or with nothing to trust, only
sends `session` again; a `digest` that is not a string or `null` is `bad_request`; a `resume` with an unknown `session_id` is
`not_found`. After a `resume` the server sends `session` with the new `session_id`, then the resumed session's
earlier messages, read with the SDK's `get_session_messages`; a `session` with a different `session_id` tells
the page to clear the conversation. A `permission_response` whose `request_id` is not pending (unknown, or
answered already), whose `decision` is none of the three, an `allow_rule` without a `rule` or with a `rule`
that is not one of the request's `suggestions[].rule`, or a `note` that is not text, is `bad_request`: nothing
is approved, and the request still waits. An `allow_rule` whose rule sets a mode (`setMode`) makes that mode
the session's, and one whose rule is kept in `localSettings`, in a session that loads the project's own
sources, adds the project's root to `trusted_projects`, so the file the CLI writes it to does not make the
project ask for trust again (v0.7). A `set_mode` whose `mode` is not one of the four, or a
`bypassPermissions` without `confirmed: true`, or a `confirmed` that is not `true` or `false`, is
`bad_request`, and the mode stays. A valid one is the session's mode from then on: the server sets it on the
connected client at once, so it applies from the next tool call, the running turn's included, passes it to
every client it connects later, and answers with `session`, which says it; when the client does not take it,
the mode stays and the page gets `sdk_failed`. A mode the CLI reports itself (`permissionMode` of
`system/init` or `system/status`), one of the four, is the session's too, and `session` says it: the CLI goes
back to the mode before Plan once the owner allows the agent's plan (ExitPlanMode), or into Plan
(EnterPlanMode). A `set_model` or a
`set_effort` applies from the next turn: the server calls the SDK's `set_model`, or reconnects the session
with `resume` and the new `effort`, after the running turn ends; an unknown model, effort or attachment id is
`bad_request`.

### From the server

| Type | Fields | From |
|---|---|---|
| `session` | `session_id`: `null` until the first `system/init`; `mode`: the session's permission mode, `default` until the owner chooses another (v0.7); `turn_running`; `trusted`: whether the session loads the project's own setting sources; `project_settings`: while `trusted` is `false`, what trusting would load (below), else `null`; `settings_digest`: while `trusted` is `false`, the SHA-256 hex digest of `project_settings` as JSON with sorted keys and no spaces, which the page sends back with `trust`, else `null`; `model`, `effort` and `models`: `[{"id", "label"}]` (v0.12) | v0.6 |
| `user_prompt` | `text`; `ts`; `attachments`: `[{"id", "name", "kind"}]` (v0.13) | v0.6 |
| `text_delta` | `message_id`; `text`; `parent_tool_use_id` | v0.6 |
| `tool_use` | `id`; `name`; `input`; `summary`: a short form of the input (below); `diff`: the change of an Edit or a Write as a unified diff (below), else `null`; `parent_tool_use_id` | v0.7 |
| `tool_result` | `tool_use_id`; `is_error`: a boolean; `content`: text, the result's text parts joined with a line break, any other part named by its type (`[image]`), never its bytes; `parent_tool_use_id` | v0.7 |
| `permission_request` | `request_id`: made by the server; `tool_use_id`: the call's, or `null` when the SDK gives none; `tool`; `input`; `diff`: a unified diff for Edit and Write, else `null`; `suggestions`: `[{"rule": <the SDK's PermissionUpdate as JSON, as the CLI sent it>, "label": "Bash(npm test:*)", "destination": "session" or "localSettings"}]`, a rule kept anywhere else not offered; `parent_tool_use_id`: the call's `tool_use`'s | v0.7 |
| `permission_resolved` | `request_id`; `tool_use_id`; `decision`: `allow`, `allow_rule`, `deny` or `cancelled`; `label`: the rule's label with `allow_rule`, else `null`; `note`: a deny's note, else `null`; `by`: `owner`, or `interrupt` or `closed` when the turn stopped or the window closed | v0.7 |
| `decision_request` | `decision_id`; `tool_use_id`; `question`; `options`; `recommended`: `{"option", "why"}` or `null`; the chat links it to the queue (v0.15). `detail`: Markdown shown with the question, or `null` (v0.19). `group` and `rows`: `[{"decision_id", "question", "options", "recommended"}]` for a decision table, `decision_id` and `question` then naming the table (v0.20) | v0.15 |
| `turn_end` | `session_id`; `usage`: `{"input_tokens", "output_tokens"}` (v0.11); `stopped`: `true` after `interrupt` | v0.6 |
| `error` | `code`; `message` | v0.6 |
| `context` | `total_tokens`; `max_tokens`; `percentage`; `model`; `categories`: `[{"name", "tokens"}]`, from the SDK's `get_context_usage` | v0.12 |
| `commands` | `commands`: `[{"name", "description", "argument_hint"}]`, from the SDK's server info | v0.13 |

- **When `session` is sent:** on connect, and whenever the session, the mode, the model, the effort, the
  turn state or the project's trust changes.
- **`project_settings`** (v0.6; code review v0.6 #1, D-067): what the project's `.claude/` and `.mcp.json`
  would add to the session, as lists of one-line strings, each at most 200 characters:
  `{"hooks": ["<event>: <command>"], "mcp_servers": ["<name>: <command or url>"], "allow": ["<rule>"],
  "env": ["<key>"], "plugins": ["<plugin>"], "commands": ["<key>: <command>"], "skills": ["<name> (<notes>)"],
  "agents": ["<name> (<notes>)"], "slash_commands": ["/<name> (<notes>)"], "files": [".claude/<path>"],
  "other": ["<key>"], "unreadable": ["<file>"]}`. `.claude/settings.json` and `.claude/settings.local.json` are
  read alike (the `project` and the `local` source; the second from v0.7, code review v0.6 #9), each named by
  its keys: `env` names keys, never a value; `commands` are the keys whose value the CLI runs (`apiKeyHelper`,
  `awsAuthRefresh`, `awsCredentialExport`, `otelHeadersHelper`, `statusLine`); a skill's, an agent's or a
  command's notes are every key of its frontmatter, read as YAML, but `name` and `description`
  (`<key>: <value>`, the scalars of a list joined with `, `, a mapping by its key alone, a merge key `<<` by the
  keys it brings in), `frontmatter cannot be read` (also for a line break other than `\n` and `\r\n`, or
  nesting deeper than the parser goes), `runs ! commands` and `read only its first 64 KiB`; `files` every
  other entry of `.claude/` but those two files, at most 200, then one line with how many more: a link as
  `.claude/<path> (a link to <target>)`, never followed (`.claude (a link to <target>)` when the folder itself
  is one), and an entry that is not a regular file or a folder as `.claude/<path> (not a regular file)`, never
  read; `other` the other keys; `unreadable` a file that is there but is not a JSON object, is not a regular
  file, is over 1 MiB or nests deeper than the parser goes. A project with nothing to name (only its
  `CLAUDE.md`) has nothing to trust: it is `trusted: true`, and its sources load at once.
- **When `context` is sent** (v0.12): on connect, after a resume and after each turn.
- **When `commands` is sent** (v0.13): on connect, and after a resume or a new session.
- **`parent_tool_use_id`:** `null` for the main agent; for a subagent, the id of the Agent call that
  started it.
- **The short form** (`summary`, v0.7): the command of Bash, the path of Read, Edit and Write (relative to the
  project root when it lies inside it), the pattern of Grep and Glob, the description of Agent; else the input
  as JSON (or as given, when it is text); `(no input)` for an empty one. Always one line, its whitespace
  collapsed, of at most 120 characters, the last one `…` when it was cut.
- **The diff** (`diff`, v0.7): for Edit, from its `old_string` to its `new_string` (`--- a/<path>`,
  `+++ b/<path>`); for an Edit with `replace_all: true`, from the file as it is in the project to the same file
  with every occurrence replaced, or, when the file cannot be read, does not hold `old_string` or would be
  over 1 MiB with every occurrence replaced, from its
  `old_string` to its `new_string` with the old side labelled `(every occurrence)`; for Write, from the file
  as it is in the project (`--- /dev/null` when there is none) to its `content`. The path rule holds: the
  file of an Edit or a Write whose path leaves the project root (through `..`, an
  absolute path or a link out) is never read, and its old side is empty, labelled `(outside the project, not
  read)`; so is a file that is not a regular file, is over 1 MiB or is not UTF-8 text, labelled with why.
- **The labels of the suggested rules** (v0.7): an allow rule is its tools with their content
  (`Bash(npm test:*)`, `Read`); a mode is `mode acceptEdits`; a directory rule is `add directories <paths>`;
  any other rule names its type and behavior first.
- **A request without an answer is never allowed** (v0.7): with no page connected, or after the chat socket
  closed, it waits; when its turn ends or the window closes first, it is denied and recorded as
  `permission_resolved` with `decision: cancelled` and `by: closed`.
- **The turn's todo list** (v0.11) is the `input` of the last `TodoWrite` `tool_use`, which the page shows
  as a list.

**On connect** the server sends:
1. `session`, then `commands` (v0.13) and `context` (v0.12);
2. the messages of the session so far, in order (`user_prompt`, `text_delta`, `tool_use`, `tool_result`,
   `permission_resolved`, `turn_end`, `error`);
3. every pending `permission_request`, and every waiting `decision_request` (v0.15).

A new connection replaces the old one, which the server closes with the close code `4000` (reason
`replaced`); the page that gets it does not reconnect, since another page has the chat. A socket that drops
leaves the turn running.

**Turns and errors** (v0.6):
- A `prompt` is echoed at once as `user_prompt`, then `session` says `turn_running: true`. The turn ends with
  `turn_end`, or with an `error` in its place (`sdk_failed`, `not_subscription`), and then `session` says
  `turn_running: false`.
- An `error` that ends a turn is one of the session's messages, sent again on connect. An `error` that
  answers one frame (`bad_request`, `too_large`, `turn_running`, or `not_subscription` for a prompt to a
  stopped session) goes only to the page that sent the frame, and is not kept.
- A frame that is not a JSON object, has a `type` the chat does not take, or is a `prompt` without a `text`
  string with something in it, is `bad_request`, and nothing reaches the SDK.

**Tool calls and permissions** (v0.7):
- `tool_use`, `tool_result` and `permission_resolved` are messages of the session, sent again on connect; a
  `permission_request` is not: while it waits it is sent after them on connect, and once answered it is not
  sent again.
- The tool-approval callback's result is only ever built from a `permission_response`: `allow` lets that call
  run; `allow_rule` lets it run and passes the chosen suggestion back to the SDK unchanged, as the result's
  permission update; `deny` refuses it with the `note`, or a fixed text without one, as the message the agent
  reads.

## The events socket `WS /ws/events` (v0.8)

From the server, `changes`. It is sent on connect, after each `update`, and whenever the change set
grows:

```json
{
  "type": "changes",
  "since": "2026-12-04T14:20:00.000Z",
  "files": [
    {"path": "app/server/files.py", "change": "modified", "by": "agent"},
    {"path": "notes.md", "change": "added", "by": "outside"}
  ],
  "git": {
    "branch": {"from": "main", "to": "feature/x"},
    "head": {"from": "9b1e…", "to": "3f2c…"},
    "tags": {"added": ["v0.8.0"], "removed": []},
    "uncommitted": true,
    "ahead_behind": {"ahead": 2, "behind": 0}
  }
}
```

- **`files`:**
  - `change` is `added`, `modified` or `deleted`;
  - `by` is `agent` when the change matches a tool call of the agent, `praxora` for a write of Praxora's
    own (the decision files, v0.15), and `outside` otherwise.
- **`git`:**
  - a field is `null` when it did not change since `since`;
  - `uncommitted` is `true` when the uncommitted changes differ from the baseline's.
- **An empty change set** has empty `files` and every `git` field `null`.

From the page, `{"type": "update"}`. The server moves the baseline to the current state and answers with
an empty `changes`.

From the server, `decision` (v0.15):

```json
{"type": "decision", "record": {…}}
```

- **`record`** is the decision record as just appended (§`.praxora/decisions.jsonl`): requested, decided
  or superseded.
- **Shown at once.** The Decisions panel adds or moves the decision without `update`; the two decision
  files still appear in `changes` with `by: "praxora"`.

From the server, `run` (v0.17):

```json
{"type": "run", "run_id": "run-20261204-142231", "state": {…}}
```

- **`state`** has the shape of `GET /api/runs/{run_id}`.
- **When.** On connect, for the active run; then whenever a run's log grows, at most once a second per run.
- **Shown at once.** It is not part of the change set and needs no `update`. A `run_id` the page has not
  seen is a new run, added to the top of the run list.

## The terminal socket `WS /ws/term/{id}` (v0.10)

| Direction | Type | Fields |
|---|---|---|
| From the page | `input` | `data`: the keystrokes as text |
| From the page | `resize` | `cols`, `rows` |
| From the server | `output` | `data`: the shell's output, decoded as UTF-8 with replacement |
| From the server | `exit` | `code`: the shell's exit code |

On connect the server first sends one `output` with the scrollback, the last 256 KiB of the shell's
output. A socket for an unknown id gets `error` with `not_found` and is closed (§Conventions).

## Files

### `~/.praxora/config.toml` (v0.5; v6.1)

Written by the owner; Praxora reads it and never writes it. `~` is expanded to the home of the user Praxora
runs as; in a container (v6.1) that home has the same path as the box user's. A missing file or key, a
file that does not parse and a value of the wrong type take the default; a relative `projects_dir` is
taken from the home.

From v6.1 the file exists on both sides: on the box, where the servers and `praxora-deploy` read it, and on
the Mac, where the applications read `port` and `host`. A server learns its own environment from
`PRAXORA_ENV` (`stable` or `dev`, not a secret), set in its compose file, and takes `host` from that
environment for its `vscode-remote` links.

```toml
projects_dir = "~/praxora-projects"     # v0.5; the default

[environments.stable]                   # v6.1
port = 8700                             # the default
host = "<ssh alias of the Linux box>"   # the Mac's application tunnels to it; the server puts it in links

[environments.dev]
port = 8701                             # the default
host = "<ssh alias of the Linux box>"
```

### `~/.praxora/settings.json` (v0.5; v0.6; v0.7)

Written by Praxora: `PUT /api/settings` writes the theme (the shape of §Settings), and the chat's `trust`
message (v0.6) adds a project, as does a rule the owner keeps in the project's `.claude/settings.local.json`
in a session that loads the project's own sources (v0.7); each keeps what the other wrote. A missing file, a missing key or a value
Praxora does not know takes the default: `system`, and no project trusted. The server replaces the file whole
(write to a temporary file, then rename).

```json
{"theme": "system", "trusted_projects": ["/Users/ada/Projects/stoa"]}
```

- **`trusted_projects`** (v0.6): the absolute roots of the projects whose own settings (`.claude/`,
  `.mcp.json`; the `project` and `local` sources) the owner trusts; written only when there is one. The
  settings routes never show it.

### The token file `~/.praxora/<env>/token` (v6.1)

One line: the token (`secrets.token_urlsafe(32)`). Mode 0600, owned by the owner. The server replaces it
at each start of its container; it is `/run/praxora/token` inside the container.

### `app/server/access.toml` (v0.5)

One `[[entry]]` per route and socket, with exactly `name` (`GET /api/settings`, `WS /ws/chat`), `since`
(`v0.5`), `writes` (a list of globs relative to the open project's root, or of the places of Praxora's own:
`{projects_dir}`, `{projects_dir}/*`, `{settings_file}`, `{attachments_dir}/*`; `**` is anything; `[]`
writes nothing) and `git` (`none`, `read`, `clone` or `any`). A malformed entry, or a route or socket with no
entry, stops the server at start. The rows and a sample are in [ACCESS.md](ACCESS.md) §`access.toml`.

### `.claude/pipeline/installed.json` (v0.13)

Written by `praxora pipeline install` (v0.13) and the install route (v0.18), again on each install; read by
the status. Never edited by hand.

```json
{
  "source": "stable",
  "version": "0.13.0",
  "commit": "4e7edc5",
  "date": "2026-12-20T10:02:11.000Z",
  "files": {".claude/skills/ship-phase/SKILL.md": "sha256:…", ".claude/pipeline/config.yaml": "sha256:…"}
}
```

- **`source`:** `stable`, or `dev` with `version` `<version>-dev+<commit>`.
- **`files`:** each file the install wrote, with the SHA-256 of its content as written. A file the owner
  changed later no longer matches; the configuration and the guide are listed only when the install wrote
  them.

### `.praxora/documents.yaml` (v0.14)

Written by the owner; Praxora only reads it.

```yaml
groups:
  Specification: ["specification/*.md", "specification/roadmap/*.md", "specification/features/*.md"]
  Issues: ["specification/implementation/*-issues.md", "specification/roadmap/implementation/*-issues.md"]
  Execution reports: ["specification/**/*-execution-report.md"]
  Reviews: ["specification/**/*code-review*.md"]
  Release notes: ["RELEASE.txt", "CHANGELOG.md"]
  Project guides: ["README.md", "CLAUDE.md", "docs/**/*.md"]
```

- **Patterns.** Globs relative to the root: `*` matches within one folder, `**` across folders. A file
  git ignores is never listed.
- **Defaults.** The values above are the defaults, covering both layouts in use (ARCHITECTURE
  §Documents). A group in the file replaces its default; a group not in it keeps its default.

### `.praxora/decisions.jsonl` (v0.3; the tools v0.15)

One line per change of a decision. Each line is the whole record as of that change, so a decision's current
state is its last line.

```json
{"id": "D-007", "event": "decided", "ts": "2026-12-04T00:00:00.000Z", "question": "Keep the server in Python?", "options": ["Python", "TypeScript"], "recommended": {"option": "Python", "why": "The Agent SDK is Python."}, "chosen": "Python", "decided_by": "owner", "rationale": "One language for the server and its tests.", "links": [{"kind": "document", "ref": "specification/ARCHITECTURE.md"}], "due": null, "group": null, "status": "decided", "supersedes": null, "superseded_by": null, "session_id": "5b0e…"}
```

- **`event` and `status`.**
  - `event` is `requested`, `decided` or `superseded`.
  - `status` is `open`, `decided` or `superseded`.
  - `decided_by` is `owner` or `agent`, and `null` while the record is open.
- **Ids.** `D-###`, sequential, never renumbered.
- **`links`.** Each `{"kind", "ref"}`: `document` with a path from the project root that stays inside it (no
  leading `/`, no drive, no `\`, no `..` segment), `phase` with `vA.B`, `issue` with the
  issue id (`PRAX-###` in this repository), `commit` with a short sha.
- **`recommended`.** The option the asker recommends, one of `options`, and `why`, the reason in one
  sentence (the criterion that decided it, for a comparison); or `null`.
- **`group`.** The id shared by the records asked together as one decision table (`G-###`, sequential), or
  `null`; the table is answered at once (v0.20).
- **`due`.** The phase `vA.B` before whose issues an open decision must be decided, or `null`.
  `generate-issues` does not start phase `vA.B` while a record is open with `due` at `vA.B` or before it.
- **`session_id`.** The Praxora chat session that wrote the record (v0.15), or `null` for a record a delivery
  skill wrote.
- **`ts`.** When the line was written, in UTC with milliseconds (`YYYY-MM-DDTHH:MM:SS.mmmZ`); a record moved
  from a "decided" line of the specification has the date of that line, at `00:00:00.000Z`.
- **Writing.**
  - Only `tracking/decisions/` writes the file: the `decision` skill's command (v0.3) and Praxora's server
    (v0.15).
  - Lines are only appended, one write each.
  - A line is at most 64 KiB: a longer record is refused, and a longer line in the file is skipped unparsed.
  - A line that does not parse, or breaks this contract, is reported and skipped; it is never rewritten.
  - A new id is the next above every id in the file, a skipped line's included.
  - `specification/DECISIONS.md` is generated again from the file after each line.
- **`specification/DECISIONS.md`.** Generated, never edited by hand; its first line says so and names the
  file it comes from. Two sections:
  - **Open:** a table `Id | Question | Options | Recommended | Due | Links`, by id;
  - **Decided:** a table `Id | Date | Question | Chosen | By | Rationale | Links`, newest first; a superseded
    record keeps its row, with `superseded by D-###` in its Chosen cell.
- **The command** (v0.3): `python -m tracking.decisions [--root DIR] [--log PATH] [--document PATH] <verb>`,
  run from this repository's root. `--root` is the project (the current folder by default); `--log` and
  `--document` are the two files, from the root (`.praxora/decisions.jsonl` and `specification/DECISIONS.md`
  by default). A link is given as `kind:ref`.
  - `open --question Q --option O… [--recommend O --why W] [--link kind:ref…] [--due vA.B] [--group G-###]`
    opens a record and prints its id.
  - `answer D-### --chosen O --rationale R [--by owner|agent] [--link kind:ref…]` decides an open record and
    prints its id; `--by` is `owner` by default.
  - `record --question Q --option O… --chosen O --rationale R [--by …] [--recommend O --why W] [--link …]
    [--date YYYY-MM-DD]` writes a decided record at once and prints its id; `--date` dates a record moved
    from the specification.
  - `supersede D-### --chosen O --rationale R [--question Q] [--option O…] [--by …] [--link …]
    [--date YYYY-MM-DD]` writes a new decided record with `supersedes`, then the old record's `superseded`
    line, and prints the new id. The question and the options are the old record's unless given.
  - `list [--status open|decided|superseded]` prints each decision's current state; `due vA.B` prints the
    open records due at `vA.B` or before it. Both print one line per record: `id`, `status`, `due` (`-` when
    none) and `question`, separated by tabs, in id order.
  - **Exit codes:** `0` done; `1` from `due`, when it found a record; `2` a change refused or the command
    used wrongly, with nothing written and the reason on stderr after `refused: `. A skipped line of the file
    is reported on stderr.
- **The agent's tools** (custom tools given through the SDK):
  - `request_decision` takes `{question, options, recommended?, links?}`, waits for the owner's answer and
    returns `{id, chosen, rationale}`. From v0.19 it also takes `detail?`, Markdown shown with the question
    and not kept in the log. From v0.20 it takes a table instead: `{title, rows: [{question, options,
    recommended}], links?}`, opens one record per row with one `group`, waits until every row is answered,
    and returns `{group, rows: [{id, chosen, rationale}]}`;
  - `record_decision` takes `{question, options, chosen, rationale, links?}` and returns `{id}`.

### The event log (v0.4; read by the server from v0.17)

Adopted from agent-arena-sandbox (`codegen/architecture.md` §2–3), in Praxora's terms.

**Where it lives.**
- One run is `tracking/runs/<run-id>/events.jsonl`.
- `tracking/runs/current` holds the active run's id; `run.end` releases it, so nothing more is written to an
  ended run.
- `tracking/runs/<run-id>/reconcile.md` is the run's reconcile report, written by
  `python -m tracking.tracker.reconcile <run-id>`: where the skills' events, the hooks' events and git
  disagree. It is a report, never a gate.
- `tracking/runs/emit-errors.log` notes, best effort, each event the emitter refused or could not write; the
  emit command also prints it on stderr after `refused: ` (§Pipeline configuration, `runs.emit`).
- The folder is gitignored.
- The folder is the **main working tree's**, found through git's common directory: a fork in a worktree
  writes to the main working tree's log through its absolute path.
- `PRAXORA_RUNS_DIR` overrides the folder; the tests set it to a temporary one, so no test writes the real
  one.
- The dashboard (v0.4) and, from v0.17, Praxora's server read it; neither writes it.

**The envelope.** One JSON object per line:

| Field | Required | Value |
|---|---|---|
| `v` | yes | the schema version, `1` |
| `ts` | yes | the time (§Conventions) |
| `run_id` | yes | `run-YYYYMMDD-HHMMSS` |
| `type` | yes | from the catalogue below |
| `scope` | yes | `{version?, phase?, step?, wave?, issue?}`; each key present names a real ancestor |
| `status` | — | `ok`, `fail`, `skip`, `held` or `running`; absent on `*.start` |
| `data` | — | the type's payload |
| `emitter` | yes | `skill:<name>` or `hook:<name>` |

**Writing.**
- Each event is one line of at most 4096 bytes, written with one append; a longer payload is truncated, never
  lost: its strings are shortened, then its lists cut to their first entries with the count of the rest in
  `data._dropped` by the list's path, and at last only the `data` keys its type requires are kept, shortened;
  `data._truncated` is `true` on a shortened event.
- Credential-shaped values are redacted before the write: a token by its shape, an `Authorization` value with
  its scheme, the value of an assignment or of an option (`--password x`) whose name contains a secret word, a
  quoted value whole; keys are scanned like values, and a value under a key that has a secret word as one of
  its parts (`token`, `access_token_value`, `apiKey`) is withheld, its key kept.
- A line is JSON as JSON defines it: `NaN` and `Infinity` are refused by the emitter and set aside by the
  readers as `not JSON`.
- Every reader (the reducer, the run context, `reconcile`, the replay, the hooks) sets aside a line over
  4096 bytes before it parses it (`longer than 4096 bytes`), and an unfinished line once it passes that
  size; any error of one line skips that line, never the rest of the log.
- The emitter never raises, and the hooks always exit 0.
- The order of the lines is the order of the events. The reader numbers them (`seq`); a writer never
  does.
- A line that fails the schema is quarantined by the reader, never repaired. The schema checks the kind of
  each `data` key the reader takes as a structure or a number: `plan`, `phases`, `issues`, `merged` and
  `sent_back` are lists; `baseline`, `git`, `pytest` and `ruff` objects; `phases_done`, `issues_done`,
  `attempt`, `attempts`, `files`, `files_changed` and `gh_number` counts; `gap_s` a number of seconds from 0 to
  ten years. A line the reader still cannot apply is set aside with the reason `could not be applied`, and
  the dashboard shows a run it cannot reduce as `fail`, never failing the other runs.
- A writer that follows a stopped session (`run.resume`, `run.new`, the `SessionEnd` hook) first ends a torn
  last line with its newline, so its own event is a line of its own and the torn one is set aside alone.
- **Who writes** (v0.4, PRAX-016): the delivery skills, each event with the configured emit command
  (§The pipeline configuration, `runs.emit`), each skill's events in its **Events** section; `ship-phase`
  starts, resumes and ends the run with the run context's command (`runs.run`), and asks the owner whether to
  resume an unfinished run or start a new one, never choosing for them; a fork of `execute-issues` writes its
  issue's implementation, validation and commit from its worktree into the orchestrator's log. An event never
  stops a step: both commands exit 0.

**The catalogue.** Every `*.start` has exactly one matching end, skip or abort in the same scope. A step, a
wave or an issue may be started again after its end (a step run again after a stop and a resume, its waves
numbered from 1 again, an issue run again with the same scope): the start opens it again, running, its end and
reason cleared, and an issue's attempts count each start; a phase or a version that has ended is never started
again, and such a start is set aside.

| Type | Status | `data` (required) |
|---|---|---|
| `run.start` | — | `command`, `plan` (ordered phase ids), `baseline` `{tests}`, `git` `{branch, head_sha, remote}`, `resumes?` |
| `run.resumed` | — | `gap_s` |
| `run.estimate` | — | `source`, `phases` `[{id, issues_low, issues_high, duration_s, review_s?, version_review_s?}]`, `total`; `duration_s` without the reviews, `review_s` the phase's review and its fixes, `version_review_s` the version's review, on the last phase of a version in the plan; `0` for a review the pipeline configuration's `ship_phase_steps` turns off for the phase |
| `run.end` | ok / fail | `phases_done`, `issues_done` |
| `run.aborted` | fail | `reason` |
| `version.start`, `version.end` | — / ok | — |
| `phase.start`, `phase.end` | — / ok | `tag` on the end |
| `phase.skipped` | skip | `reason` |
| `phase.decomposed` | ok | `issues` `[{id, size, wave}]` |
| `step.start`, `step.end` | — / ok, fail | — |
| `step.held` | held | `reason`; the step waits for the owner, and its next event resumes it |
| `step.skipped` | skip | `reason`; the owner skipped the step (a decision, which the reason names), or the pipeline configuration's `ship_phase_steps` turns it off for the phase (the key, which the reason names) |
| `gate.blocked` | fail | `gate`, `reason` |
| `issue.uploaded` | ok | `issue`, `gh_number`, `url` |
| `wave.start`, `wave.end` | — / ok | `issues` on the start; `merged`, `sent_back` on the end |
| `issue.start` | — | `size`, `area`, `fork` (the agent id, or `null` when sequential) |
| `issue.implement.end` | ok / fail | `files_changed` |
| `issue.validate.end` | ok / fail | `attempt`, `pytest` `{passed, failed, duration_s}`, `ruff` `{errors}` |
| `issue.commit` | ok | `sha`, `files` |
| `issue.merged` | ok | `sha` on the branch |
| `issue.sent_back` | fail | `reason` (`conflict` or `red_gate`), `attempt` |
| `issue.failed` | fail | `attempt`, `reason` |
| `issue.closed` | ok | `gh_number` |
| `issue.question` | held | `question`; the fork asked, and the issue runs again with the answer |
| `issue.blocked` | skip | `blocked_by`: the failed dependency |
| `issue.end` | ok / fail / skip / held | `attempts`; `held` is merged and awaiting the owner's checks |
| `finding.raised` | — | `finding`, `severity`, `title` |
| `finding.classified` | — | `finding`, `disposition` (`fix-now` or `defer`), `home?` |
| `finding.fixed`, `finding.deferred` | ok / skip | `finding`, then `sha` or `home` |
| `finding.validate.end` | ok / fail | `finding`, `attempt`, `pytest` `{passed, failed, duration_s}`, `ruff` `{errors}`: each run of the gates on a fix |
| `harden.start`, `harden.end`, `harden.skipped` | — / ok, fail / skip | `range` on the start; `fixed` and `held` on the end; `reason` on the skip |
| `harden.finding.fixed`, `harden.finding.held` | ok / held | `finding`, then `sha` or `reason` |
| `tool.used` | ok / fail | `tool`, `kind?` (`tests`, `lint`, `commit`, `push` or `other`); written by a hook with the call's shape (**The hooks**, below), its scope best-effort |
| `release.tagged`, `release.pushed` | ok | `tag`; `remote` on the push |

**The scope each level needs.**
- `run.*` and `tool.*`: no keys.
- `version.*`: `version`.
- `harden.*`: no keys; the sweep runs on its own, outside the steps of a phase, and its `range` names the
  reports it sweeps.
- `phase.*`, `finding.*` and `release.*`: `version` and `phase`. A `release.*` event is read whether or not
  its phase is open: a patch release (`harden-findings --release`) names a phase that has ended.
- `issue.closed` written in the owner's trial (`step` `owner-trial`) has no `wave`: no wave is open there.
  `issue.uploaded` and `issue.closed` are records of the GitHub issue: they are read whether or not their
  step or wave is still open, as long as it started.
- `step.*` and `gate.*`: `version`, `phase` and `step`. `step` is the name of the skill the step runs:
  `test-plan`, `generate-issues`, `upload-issues`, `execute-issues`, `owner-trial` (the owner's trial),
  `test-audit`, `review-and-fix-issues` (the review of the phase), `review-version` (`review-and-fix-issues`
  again, on the whole version as built so far) or `release-version`.
- **A finding's id** is `vA.B-N`, the phase and the row of its review document's ranked table; a finding of the
  version's review at phase vA.B is `vA.B-version-N`. A finding an earlier review left open and a later one
  takes up keeps its first id, so the `findings` panel follows it to its end.
- **The values:** `version` is `vA`, `phase` is `vA.B`, `wave` a number from 1, `issue` an issue id
  (`PRAX-012`). A line whose scope has another key or value fails the schema.
- **A specification skill's run** (`design-options`, `spec-from-concept` from v0.19; `onboard-project` from
  v1.1): `run.start` has the skill's command and, as `plan`, the names of its steps; its `step.*` events have
  `step` alone in their scope, the step's name (`vision`, `architecture`, …), and `step.held` while the
  owner answers; it has no `version.*`, `phase.*`, `wave.*` or `issue.*` events.
- `wave.*`: those three and `wave`.
- `issue.*`: those three and `issue`, plus `wave` when `execute-issues` runs in waves.

**The hooks.** `.claude/settings.json` registers two hooks beside the project's own `protect` and `lint`, each
the command `python3 -I "$CLAUDE_PROJECT_DIR/<script>"`, never a relative path, with a timeout of a few
seconds. A hook runs inside the session it watches: it prints nothing and exits 0 on any input, so it never
blocks a call, and with no active run it writes nothing. The `python3` the harness finds is 3.11 or newer, as
the tracker needs; with an older one a hook writes nothing, and `reconcile` says the hooks recorded nothing.
- `PostToolUse` and `PostToolUseFailure`, each with the matcher `Bash|Write|Edit`, run
  `tracking/hooks/on_tool_use.py`: one `tool.used` per call, `fail` when the call failed or exited non-zero,
  else `ok`. The harness sends a call that failed to `PostToolUseFailure` alone, so a red test run is recorded
  only through it.
  - Its `kind`: `tests` when a command of the line runs pytest as its program (directly, or through `uv run`,
    `python -m` or a wrapper such as `env` or `timeout`; `grep pytest …` and `uv add pytest` do not), `lint`
    the same for ruff, `commit` and `push` for git's; a line with a test run and a commit is `tests`, which
    `reconcile` checks against the skills (git holds the commit); `other` else.
  - Its data is the call's shape, never its text: `tool`; `kind`; for Bash, `program?` (the first command's
    program, its folder dropped) and `subcommand?` (of `git` and `gh`); for Write and Edit, `file?` (the
    file's name, its folder dropped); `exit_code?` and `duration_ms?` when the harness gives them; `session?`,
    the session's id. Never the command line, its arguments or a file's content: a command can carry a key.
  - Its scope: the open issue whose `fork` is the calling agent's id, else the only open issue, else the
    latest of the deepest open nodes above the issues; empty when nothing is open.
- `SessionEnd` runs `tracking/hooks/on_session_end.py`. It writes `run.aborted` (`fail`, its `reason` naming
  the session's end) for the active run only when the run is still open, a held step and a torn last line
  included, and the session wrote into it (a `tool.used` with its `session`); a run another session drives
  is left alone. It ends a torn last line first, and releases `current` after. The session stopped, not the
  work: the next `pending` still names that run, the newest of the runs folder, with `closed_by_session` (the
  abort's reason), and `resume` opens it again; `new` names it in `resumes` without a second `run.aborted`.

`Stop` is not registered: it fires after every response, so it would abort a run that waits for the
owner.

**The dashboard** (`tracking/dashboard/`; `uv run python -m tracking.dashboard [--port N]`). Its own server,
apart from Praxora's, on `127.0.0.1:8420` by default. It reads the runs folder and writes nothing, not even a
state snapshot or an index: each state is reduced again in memory from the logs.
- `GET /api/state[?run_id=…]`: a run's reduced state, as §Runs gives it; without `run_id` the active run,
  else the newest, else the empty state (every key, nothing in it). A `run_id` not of the form
  `run-YYYYMMDD-HHMMSS` is `400 bad_request`, one with no folder `404 not_found`.
- `GET /api/runs`: the listing of §Runs.
- `GET /api/history`: `runs`, a row per run, newest first: `id`, `command`, `status`, `reason`, `started`,
  `ended`, `elapsed_s`, `idle_s`, `phases_done`, `phases_planned`, `issues_done`, `issues_planned`,
  `sent_back`, `first_pass_rate`, `mean_issue_s`, `tests_passed`, `tests_failed`, `findings`, `findings_open`
  and `set_aside`; `phases`, each phase with, for each run that ran it, its `status`, `elapsed_s`, `issues`
  and `retries`; and `single_run`.
- `/ws[?run_id=…]`: the frame `{"kind": "snapshot", "state": …}` on connect, after each change of the log
  or of the active run, and every five seconds while the run runs, so its clocks move.
- **The origin**, as Praxora's (D-049): a `Host` other than `127.0.0.1:<port>` or `localhost:<port>`, or an
  `Origin` other than the dashboard's own page, gets `403 forbidden_origin`, and such a socket is closed
  before it opens.
- **The page** loads only its own three files, talks only to its own server, and puts run data into the DOM
  as text, never as HTML.

### The roadmap format (v0.16)

The tracker reads it, and Praxora's own [ROADMAP.md](ROADMAP.md) and its delivery skills use it:

- **Headings.** `## vA — {title}` for a version and `### vA.B — {title}` for a phase written in full.
  Under v1–v8, a phase only outlined is a `- vA.B — …` line.
- **Status.** `**Status:** …` is the first paragraph of a phase.
- **Other lines.** A version or a phase may hold lines the tracker does not read, such as a "Depends on"
  line; the tracker skips them.
- **Issues.** A phase's issues file `vA.B-issues.md` has the Issues Summary Table, with the columns `#`,
  `ID`, `Title`, `Size`, `Area`, `Phase` and `Dependencies`.
- **Release tags.** `vA.B.C`.
- **The implementation folder.** `specification/implementation/`, or `specification/roadmap/implementation/`
  in Lumi's layout.

### The pipeline configuration `.claude/pipeline/config.yaml` (v0.2)

Every project-specific value the delivery skills use. The skills name none of them; a skill that needs one
reads it here. YAML, written by the owner; paths are relative to the repository root, and `{name}` marks a
placeholder the skill fills in.

| Key | Value |
|---|---|
| `project.name` | The project's name, for prose. |
| `project.default_branch` | The branch phases are built, released and tagged on. |
| `project.guide` | The guide: the project's rules for the skills, one `##` section per topic (below). |
| `issues.prefix` | Issue ids are `{prefix}-###`, numbered once across the project. Capital letters and digits. |
| `issues.areas` | A map from each area label to what it covers; `ops` is the owner's steps. |
| `spec.vision`, `.architecture`, `.roadmap`, `.contracts`, `.access`, `.ux`, `.testing` | The specification's files. |
| `spec.design` | The approved design handoff. |
| `spec.implementation` | The folder of the per-phase documents the skills write. |
| `spec.frozen` | Folders never updated and never read as a source of truth. |
| `sources` | The real code `generate-issues` reconciles a phase against. |
| `shared_files` | Files many issues change; two issues that change one never run in the same wave. |
| `gates` | A map from each gate's name to its command; all must be green to commit. |
| `commands.test_one` | Runs some tests only: `{test}` is one or more test ids. |
| `commands.tests_report` | The test run that lists the skipped and expected-failure tests. |
| `ship_phase_steps` | The steps of `ship-phase` that can be turned off; building the issues, the owner's trial and the release always run. Each has `enabled`: `true`, it runs in every phase; `false`, in none (D-073); a step that is off for a phase is a `step.skipped` naming its key, and a plugin's check that is off is named in the phase's review document as not run. |
| `ship_phase_steps.test_plan_before_issues` | Step 0b, `test-plan`: each DoD item mapped to a test or an owner check before the issues. A phase without it has its issues' tests from the DoD. |
| `ship_phase_steps.test_audit_after_owner_trial` | Step 4b, `test-audit`: the phase's tests against the strategy and the plan. Its `run_suite_twice_in_parallel` (`true` or `false`) is its check 8, the whole suite twice at once in two worktrees. |
| `ship_phase_steps.plugin_checks_before_phase_review` | (D-077) The start of step 5: the plugins' checks whose findings are inputs of the phase's review, one entry per check, each with `enabled`: on, it runs before every phase's review; off, before none. The guide's §Review names each entry's check, and no phases. `agent_sdk_verifier_on_chat_code`: `agent-sdk-verifier-py` (the `agent-sdk-dev` plugin) over the chat code. `security_scan_of_whole_repository`: `claude-security`'s threat model and scan of the whole repository. |
| `ship_phase_steps.phase_code_review_and_fixes` | Step 5, `review-and-fix-issues vA.B`. Its `fix_severities` lists the severities it fixes, out of `HIGH` and `MEDIUM`, at least one; a LOW finding is never fixed (D-068). Its `tests_for_each_fix` (D-082): `all`, every gate after each fix, and each fix pushed then; `changed_files`, the lint gate and only the tests of the files the fix changed (`commands.test_one`) after each fix, then every gate once after the last, and the fixes pushed together once they are green. |
| `ship_phase_steps.whole_version_code_review_and_fixes` | Step 5b, `review-and-fix-issues vA`, in the last phase of the version in the plan; its `fix_severities` and `tests_for_each_fix` as above. |
| `ship_phase_steps.all_gates_before_release` | (D-084) Step 6, first, in the release's step: every command in `gates`, the lint and the whole test suite, on the commit to be released; a green run of every gate on that commit earlier in the run, with nothing committed since, counts; a red gate is a `gate.blocked`, and nothing is released. It is no step of its own: off, nothing runs for it and no `step.skipped` is written. |
| `execute_issues.max_parallel_forks` | Step 3, `execute-issues`: at most this many forks at once. |
| `execute_issues.max_attempts_per_issue` | The attempts an issue gets, at least 1: a conflict or a red gate after its merge sends it back until it has had this many, then it fails. |
| `execute_issues.tests_in_each_fork` | The tests a fork runs before its commit: `all` (the `gates.tests` command) or `changed_files` (the tests of the files it changed, through `commands.test_one`). An issue `execute-issues` runs itself always runs every gate. |
| `execute_issues.gates_on_merged_result` | When the gates run on the merged result: `after_each_issue` (after every merge) or `once_per_batch` (once after the batch's merges; on red, the batch is merged again one issue at a time). |
| `ship_phase_presets` | Optional (D-078). Named sets of settings for one run, `ship-phase <selectors> --preset <name>`: each preset is a map with `ship_phase_steps`, `execute_issues` or both, in their shapes, naming only the values it changes; each one replaces the same value for that run, and the rest keep the configuration's. A preset names no key the configuration lacks, and its values keep the configuration's rules (`fix_severities` without `LOW`). `ship-phase` passes `--preset` to every sub-skill that reads a setting; the run's `--command` records it. |
| `ship_phase_default_preset` | Optional (D-082). The preset a run of `ship-phase` takes when its command names none, a name of `ship_phase_presets`; empty or absent, a plain run takes `ship_phase_steps` and `execute_issues` as they are. |
| `ship_phase_preset_commands` | Optional (D-082). A map from a wrapper command to a preset of `ship_phase_presets`: each command is a skill of that name in `.claude/skills/` that runs `ship-phase` with the arguments as typed and `--preset` its preset, and every skill named `ship-phase-…` is one of them. |
| `release.version_file`, `.notes_file` | The version file and the release notes `release-version` writes. |
| `release.manifest`, `.lock` | The build file whose project version is bumped, and the command run after it. |
| `release.installed` | The owner's installed release, which every release becomes: its `name`, and the `install` command with `{version}`. |
| `runs.dir` | The run monitor's logs: the tracker's own folder, `tracking/runs`, of the main working tree (§The event log). |
| `runs.emit` | The command that appends one event to the active run, `python -m <module>` through uv or not: `<type> --emitter skill:<name> [--scope k=v,…] [--status S] [--data '<JSON object>']`. It always exits 0; with no active run it writes nothing and prints nothing. An event it does not write for any other reason (refused by the schema, `--data` not a JSON object, the command used wrongly, the log not writable) is noted in `emit-errors.log` and printed on stderr as one line after `refused: `, redacted, so the skill sees the reason and sends the event again corrected; an event written prints nothing. |
| `runs.reconcile` | The reconcile command, the same form: `[<run-id>] [--repo <path>]` writes the run's `reconcile.md` (the active run, else the newest) and prints its path; it reads git, writes nothing else and always exits 0. `ship-phase` runs it after each phase's release and, with the run's id, after `run finish` (decided 2026-12-07, D-059). |
| `runs.run` | The run context's command, the same form: `pending` (prints the unfinished run as JSON, or `null`: the active run while it is open, else the newest run when the `SessionEnd` hook closed it, with `closed_by_session`; it writes nothing), `start` and `new` (`--command`, `--plan` with the phases separated by commas, `--tests`; print the run's id), `resume <run-id>` (prints the gap in seconds; an id that names no run with a log is refused, noted, and nothing is printed or written), `finish --phases N --issues N [--status fail]`. It always exits 0. |
| `decisions.log`, `.document`, `.command` | The decision log, the document generated from it, and the command that alone writes them, run from the repository's root (§`.praxora/decisions.jsonl`); the `decision` skill runs the command. Its module is a package of the repository. |
| `optional_skills` | Optional, may be absent. A map from a step to a skill of a plugin outside the repository, `plugin:skill`, that the step may use when the session lists it; the step runs the same without it, and the skill's result is an input the step checks, never a step of its own. The steps: `failure` (`execute-issues` and `owner-trial`: the cause of a failed fork, a red gate after a merge, a failed owner check). |

**The guide's sections:** Implement, Writing a version, Decompose, Tests, Test audit, Security, Review,
Owner trial, Release, Decisions (v0.3: who decides, and which steps of the skills are records); from v0.19
also Design.

Every path in `sources` and `shared_files` exists: the commit that adds a source folder or a shared file adds
it here. Pinned by `tests/contract/test_pipeline_config.py`: the keys and their shapes, the paths, the guide's
sections, that no skill names a value the configuration holds or a concrete phase or release number, and that
each skill's front matter parses and its description, at most 1024 characters, names the requests the skill
owns ("Use it for requests such as …").
