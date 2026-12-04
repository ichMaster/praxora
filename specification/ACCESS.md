# Access — Praxora

What each route and socket of the server may write, and which git operations it may run (decided
2026-12-04). The server may run any git command, and routes may write, but only as this table allows.

- **One table, two files.** This document is the table for people. `app/server/access.toml` (from v0.4)
  is the same table for the server. A test checks that the two files and the server's real routes match.
- **Enforced by the server.** At start the server loads `access.toml` and refuses to start if one of its
  routes or sockets is not in it. A route writes only through the server's write function, which refuses
  a path the table does not list for that route.
- **Writes.** Paths are relative to the open project's root, in glob syntax, and pass the path rule
  (ARCHITECTURE.md §Contracts). `anything` means every path in the project. The clone route is the one
  route that writes outside a project: a new folder directly inside the projects folder (`projects_dir`,
  ARCHITECTURE.md §Components), written `{projects_dir}/*` in `access.toml`.
- **Git.** `none`: no git command. `read`: commands that change nothing — HEAD, refs, the index and the
  working tree stay as they were. `clone`: `git clone` into a new folder of the projects folder, and
  nothing else. `any`: every git command. No route changes the git state of an existing repository; only
  the chat and the terminals may.
- **Changing the table** is a contract change (ARCHITECTURE.md §Contracts): this document,
  `access.toml` and the test change in the same commit. A new route or socket is added here before it is
  built.
- **What the routes take and return** is not here: each route's request and response, and each socket's
  messages, are in [CONTRACTS.md](CONTRACTS.md). This table says only what they may write and which git
  operations they may run.

## Table

| Route or socket | From | Writes | Git | Note |
|---|---|---|---|---|
| `GET /api/projects` | v0.4 | nothing | read | each subfolder of the projects folder that is a git repository |
| `POST /api/projects/clone` | v0.4 | a new folder in the projects folder | clone | a GitHub URL only, passed to git after `--`; the owner's own git credentials |
| `POST /api/projects/open` | v0.4 | nothing | read | opens a project in this window, once (from v6.1 it replaces the open one after the owner confirms) |
| `GET /api/project` | v0.4 | nothing | read | name, root, current branch |
| `GET /api/tree`, `GET /api/file` | v0.7 | nothing | read | the ignore rules |
| `WS /ws/events` | v0.7 | nothing | read | the file index and the git snapshot; from v0.15 also the runs folder; Praxora never fetches |
| `GET /api/git/log`, `GET /api/git/commit/{sha}`, `GET /api/git/status` | v0.8 | nothing | read | history, diffs, uncommitted changes |
| `GET /api/terminals`, `POST /api/terminals`, `DELETE /api/terminals/{id}` | v0.9 | nothing | none | list, start and kill shells; what a shell does is under `WS /ws/term/{id}` |
| `GET /api/sessions` | v0.10 | nothing | none | the sessions come from the SDK |
| `GET /api/documents` | v0.12 | nothing | none | reads `.praxora/documents.yaml` |
| `GET /api/decisions` | v0.13 | nothing | none | |
| `POST /api/decisions`, `POST /api/decisions/{id}/answer` | v0.13 | `.praxora/decisions.jsonl` (append only), `specification/DECISIONS.md` (regenerated) | none | Praxora never commits them |
| `GET /api/roadmap` | v0.14 | nothing | read | the release tags |
| `GET /api/runs`, `GET /api/runs/{run_id}` | v0.15 | nothing | none | read the runs folder: `tracking/runs/`, from v1 the folder the plugin's configuration names |
| `WS /ws/chat` | v0.5 | anything | any | the agent's tools and its subagents', after the owner's approval or under the chosen permission mode, bypass permissions included; a rule the owner keeps for the project lands in `.claude/settings.local.json`, written by the CLI; from v0.13 also the decision tools, which write the two decision files |
| `WS /ws/term/{id}` | v0.9 | anything | any | a real shell with the user's rights (from v6.1 in the environment's container on the Linux box) |

## `access.toml`

The same rows, one entry each:

```toml
[[entry]]
name   = "POST /api/projects/clone"
since  = "v0.4"
writes = ["{projects_dir}/*"]   # a new folder in the projects folder
git    = "clone"                # none | read | clone | any

[[entry]]
name   = "POST /api/decisions"
since  = "v0.13"
writes = [".praxora/decisions.jsonl", "specification/DECISIONS.md"]
git    = "none"

[[entry]]
name   = "GET /api/file"
since  = "v0.7"
writes = []                     # nothing
git    = "read"

[[entry]]
name   = "WS /ws/chat"
since  = "v0.5"
writes = ["**"]                 # anything
git    = "any"
```
