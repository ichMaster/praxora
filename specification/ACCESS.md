# Access — Praxora

What each route and socket of the server may write, and which git operations it may run (decided
2026-12-04, D-019). The server may run any git command, and routes may write, but only as this table allows.

- **One table, two files.** This document is the table for people. `app/server/access.toml` (from v0.5) is the
  same table for the server. A test checks that `access.toml` matches the server's real routes and the rows of
  this table whose phase is built; each phase adds its own rows to `access.toml`.
- **Enforced by the server.** At start the server loads `access.toml` and refuses to start if one of its
  `/api/*` routes or sockets is not in it; the static page is outside the table. A route writes only through
  the server's write function, which refuses a path the table does not list for that route.
- **Writes.** Paths are relative to the open project's root, in glob syntax, and pass the path rule
  (ARCHITECTURE.md §Contracts). `anything` means any path the owner's user can write, in the project or
  outside it; the server does not bound it. Three routes write outside a project. The clone route writes a
  new folder directly inside the projects folder (`projects_dir`, ARCHITECTURE.md §Components), written
  `{projects_dir}/*` in `access.toml`, and the projects folder itself when it is missing, written
  `{projects_dir}`. The attachments route (v0.13) writes one new folder per attached file in Praxora's own
  `~/.praxora/attachments/`, written `{attachments_dir}/*`. The settings route (v0.5) writes Praxora's own
  `~/.praxora/settings.json`, written `{settings_file}`.
- **Git.** `none`: no git command. `read`: commands that change nothing — HEAD, refs, the index and the
  working tree stay as they were. `clone`: `git clone` into a new folder of the projects folder, then read
  commands in it. `any`: every git command. No route changes the git state of an existing repository; only the
  chat and the terminals may.
- **The pipeline command** (v0.13). `praxora pipeline install` is not a route: it runs in a terminal, or
  through the chat. It writes what `POST /api/pipeline/install` may write, under the same rules, and runs git
  `read` only.
- **Changing the table** is a contract change (ARCHITECTURE.md §Contracts): this document,
  `access.toml` and the test change in the same commit. A new route or socket is added here before it is
  built.
- **What the routes take and return** is not here: each route's request and response, and each socket's
  messages, are in [CONTRACTS.md](CONTRACTS.md). This table says only what they may write and which git
  operations they may run.

## Table

| Route or socket | From | Writes | Git | Note |
|---|---|---|---|---|
| `GET /api/projects` | v0.5 | nothing | read | each subfolder of the projects folder that is a git repository or a linked worktree |
| `POST /api/projects/clone` | v0.5 | a new folder in the projects folder, and the projects folder itself if it is missing | clone | a GitHub URL only, passed to git after `--`; the owner's own git credentials |
| `POST /api/projects/open` | v0.5 | nothing | read | opens a project in this window, once (from v6.1 it replaces the open one after the owner confirms) |
| `GET /api/project` | v0.5 | nothing | read | name, root, current branch |
| `GET /api/settings` | v0.5 | nothing | none | the theme; also before a project is open |
| `PUT /api/settings` | v0.5 | `~/.praxora/settings.json` | none | never in the project |
| `GET /api/tree`, `GET /api/file` | v0.8 | nothing | read | the ignore rules |
| `WS /ws/events` | v0.8 | nothing | read | the file index and the git snapshot; from v0.17 also the runs folder; Praxora never fetches |
| `GET /api/git/log`, `GET /api/git/commit/{sha}`, `GET /api/git/status` | v0.9 | nothing | read | history, diffs, uncommitted changes |
| `GET /api/terminals`, `POST /api/terminals`, `DELETE /api/terminals/{id}` | v0.10 | nothing | none | list, start and kill shells; what a shell does is under `WS /ws/term/{id}` |
| `GET /api/sessions` | v0.11 | nothing | none | the sessions come from the SDK |
| `GET /api/files/search` | v0.11 | nothing | none | the file index in memory |
| `POST /api/attachments` | v0.13 | a new folder in `~/.praxora/attachments/` with the attached file | none | never in the project; the agent reads the file through its own tools |
| `GET /api/documents` | v0.14 | nothing | none | reads `.praxora/documents.yaml`; the ignore rules come from the file index, not from git |
| `GET /api/decisions` | v0.15 | nothing | none | |
| `POST /api/decisions`, `POST /api/decisions/{id}/answer` | v0.15 | `.praxora/decisions.jsonl` (append only), `specification/DECISIONS.md` (regenerated) | none | Praxora never commits them |
| `GET /api/roadmap` | v0.16 | nothing | read | the release tags |
| `GET /api/runs`, `GET /api/runs/{run_id}` | v0.17 | nothing | none | read the runs folder: `tracking/runs/`; from v0.19 the folder the open project's configuration names (`runs.dir`) |
| `GET /api/pipeline`, `POST /api/pipeline/plan` | v0.18 | nothing | read | the status and the plan; the current branch for Dev's trial rule |
| `POST /api/pipeline/install` | v0.18 | `.claude/skills/<a pipeline skill>/**`, `.claude/pipeline/installed.json`; `.claude/pipeline/config.yaml` and `.claude/pipeline/guide.md` only when absent | read | only the files of the confirmed plan; never a skill of the project's own; Praxora never commits them |
| `POST /api/decisions/groups/{group}/answer` | v0.20 | `.praxora/decisions.jsonl` (append only), `specification/DECISIONS.md` (regenerated) | none | a decision table answered at once |
| `WS /ws/chat` | v0.6 | anything | any | the agent's tools and its subagents', after the owner's approval or under the chosen permission mode, bypass permissions included; a rule the owner keeps for the project lands in `.claude/settings.local.json`, written by the CLI, and the session loads it from then on (the `local` source, v0.7); the `trust` message writes `~/.praxora/settings.json` (v0.6), and so does a rule the owner keeps for the project in a session that loads the project's own sources, which keeps the project trusted (v0.7); from v0.15 also the decision tools, which write the two decision files |
| `WS /ws/term/{id}` | v0.10 | anything | any | a real shell with the user's rights (from v6.1 in the environment's container on the Linux box) |

## `access.toml`

The same rows, one entry each:

```toml
[[entry]]
name   = "POST /api/projects/clone"
since  = "v0.5"
writes = ["{projects_dir}", "{projects_dir}/*"]   # the folder if missing, and a new folder in it
git    = "clone"                # none | read | clone | any

[[entry]]
name   = "POST /api/decisions"
since  = "v0.15"
writes = [".praxora/decisions.jsonl", "specification/DECISIONS.md"]
git    = "none"

[[entry]]
name   = "GET /api/file"
since  = "v0.8"
writes = []                     # nothing
git    = "read"

[[entry]]
name   = "WS /ws/chat"
since  = "v0.6"
writes = ["**"]                 # anything
git    = "any"
```
