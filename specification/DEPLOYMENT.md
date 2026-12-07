# Deployment — Praxora

How Praxora itself runs:

- the two copies, Stable and Dev, on the Mac in v0;
- the move to a Linux box in v6.1, where the server runs in a Docker container and the window becomes an
  application on the Mac;
- the deployment of the projects Praxora manages, in the last section (v7).

Decided 2026-12-04 (D-007):

- **Two copies, Stable and Dev.** Stable is the last release tag; Dev is the working tree.
- **v0 stays one process on the Mac.** The server in a container and the window as a separate application
  are too much for the prototype, so they arrive with v6.1.
- **v6.1 moves development to a Linux box**, as Lumi's did:
  - the server runs in a Docker container per copy, with the terminals and the agent inside it;
  - the projects folder stays on the box's disk and is mounted into the containers;
  - the Mac keeps the applications and VS Code.

## The model

```
v0 – v5: the Mac, one process per copy

  praxora          Stable: the last release tag, installed with uv tool install
  uv run praxora   Dev: the working tree of this repository
                   each: the server on 127.0.0.1:<free port> and the pywebview window at /#<token>
  ~/praxora-projects/      the projects, seen by both
  ~/.praxora/config.toml   read by both

v6.1 on: the Linux box

  Mac: Praxora, Praxora Dev ── SSH tunnel ──► box 127.0.0.1:8700 / 8701 ──► containers praxora-stable / praxora-dev
       VS Code (Remote-SSH) ────────────────► box: the repositories and the projects folder
```

## v0–v5: on the Mac

### The two copies

| | Stable | Dev |
|---|---|---|
| What it runs | the last release tag | the working tree of this repository |
| How it starts | `uv tool install git+ssh://git@github.com/ichMaster/praxora@vA.B.C`, then `praxora` | `uv run praxora` |
| Used for | daily work on the projects, Stoa's main branch among them (from `v0.7.0`) | the owner's trial of the next build |
| Switched by | the owner: the same `uv tool install` with `--force` and the new tag | every change to the working tree |

Each launch is one process:

- the server on `127.0.0.1` on a free port, and the pywebview window on it at `/#<token>`;
- closing the window stops the server, the agent session and the terminals;
- the launch token lives in the process's memory only, and on the clipboard when the owner uses Copy
  browser link.

Both copies read `~/.praxora/config.toml` and see the same projects folder, so the trial worktree sits
inside the projects folder beside Stoa. Each launch has its own token and its own chat session.

### Open in VS Code

The server gives each file its link, `vscode://file/<path>:<line>`. The page shows it as a link, and the
window or the browser hands it to VS Code; the server starts no program on the host. From v6.1 the link
opens a VS Code Remote-SSH window on the box instead.

### The owner's trial

Every trial, from v0.5 on:

1. `owner-trial` creates a trial branch of Stoa in a separate worktree inside the projects folder;
2. Dev opens that worktree;
3. the owner runs the phase's Manual (owner) checks;
4. `owner-trial` removes the worktree and deletes the trial branch; it is never merged.

Before `v0.7.0` there is no Stable, and Stoa's main branch is worked on in VS Code; from `v0.7.0` on, only
from Stable.

### After a release

`/release-version` tags `vA.B.C`; from `v0.7.0` on it prints the owner's step:

```bash
uv tool install --force git+ssh://git@github.com/ichMaster/praxora@vA.B.C
```

Switching Stable is always the owner's decision. From the second Stable on, `/release-version` also prints the
same command with the previous release's tag, for procedure 1 below.

### When something goes wrong

The owner's procedures, each a numbered list of steps (decided 2026-12-06, D-027).

1. **Return Stable to the previous release** (from `v0.7.0`).
   1. Read the notes of the release being left in `RELEASE.txt`. A `Format change:` line names a file whose
      format changed (`~/.praxora/settings.json`, `.praxora/decisions.jsonl`, `.praxora/documents.yaml`);
      the previous release may not read that file as the newer one wrote it.
   2. `uv tool install --force git+ssh://git@github.com/ichMaster/praxora@v<previous>`.
   3. `uv tool list` shows `praxora` at the previous version; start it and open a project.
   4. Write the reason as a bug in the bug log of the release being left (ARCHITECTURE.md §Testing and CI).
2. **A `/ship-phase` run stopped half way.**
   1. Run the same `/ship-phase` command again. It skips the released phases, and each step resumes:
      `generate-issues` asks before it overwrites, `upload-issues` skips the issues that exist,
      `execute-issues` skips the closed ones. From v0.4 the run monitor asks whether to resume the
      unfinished run or start a new one.
   2. A trial that did not end: `/owner-trial vA.B --reuse` goes on with it, `/owner-trial vA.B --cleanup`
      removes its worktree and branch.
   3. A fork that failed keeps its worktree, and the execution report names its path. After reading it,
      `git worktree remove <path>` and `git branch -D <branch>` remove it.
   4. If the run stopped or did damage because of a skill, the guide or the configuration, not because of
      the phase's code, write it as a bug found in the pipeline (ARCHITECTURE.md §Testing and CI).
3. **The window hangs or does not close** (from v0.5).
   1. `pgrep -fl praxora` gives the process; `pgrep -lP <pid>` lists what it started (the `claude` process of
      the chat, the terminals' shells). Note them first: once the parent stops, they no longer show as its
      children. The owner's own Claude Code sessions are not among them, and are left alone.
   2. `kill <pid>`; if it is still there after a few seconds, `kill -9 <pid>`. Then the same for each child
      noted in step 1 that is still running.
   3. `lsof -nP -iTCP -sTCP:LISTEN` shows no port left by it.
   4. Write it as a bug in the bug log of the release in use.
4. **A bug in Stable blocks the work** (from `v0.7.0`).
   1. Write it in the bug log of the release in use, with the steps that reproduce it.
   2. If the previous release does not have the bug, return to it (procedure 1).
   3. The fix reaches Stable as the open question of VISION.md on fixes to Stable decides; until it is
      decided, the fix comes with the next phase's release.

## The run monitor (v0.4)

The run monitor watches the delivery pipeline, not the application.

- **v0.4:** it runs on the host beside the repository: `tracking/dashboard/` on `127.0.0.1:8420`. Its event
  logs are in `tracking/runs/`, gitignored.
- **v0.17:** Praxora's own page shows the open project's runs in its Run panel, live; the dashboard keeps
  the charts until v3.1.
- **v0.19:** a specification skill's run is a run too; the Spec panel shows it, from the runs folder of the
  open project's configuration. In a project other than Praxora the skills write through the emitter that
  the pipeline's install brings (v0.13); the hooks come only with the plugin (v1.3).
- **v6.1:** the monitor runs on the box. The Run panel shows its runs; the dashboard is reached with its
  own tunnel, `ssh -N -L 8420:127.0.0.1:8420 <box>`.

## v6.1: the Linux box, the containers and the applications

The target the phase v6.1 is written from (ROADMAP §v6). Its remaining details (the macOS packager, how the
containers authenticate to GitHub) are settled when the phase is written in full.

### What moves

**On the box:**
- this repository, with its builds;
- the projects folder, with Stoa and its trial worktrees, on the box's own disk;
- Docker, with `praxora-stable` and `praxora-dev`;
- the Claude and `gh` logins, in the containers' home volumes;
- the run monitor.

**On the Mac:**
- the two applications, Praxora and Praxora Dev;
- VS Code, which edits on the box through Remote-SSH.

**The move**, once:

1. every project's work is committed and pushed;
2. the repositories are cloned on the box;
3. the logins are made in the box's containers;
4. Stable on the box is built from the current tag;
5. the Mac's copies stay installed as the way back until the box has carried a week of work.

**Ports.** The box already runs Lumi and matrix-agora; ports 8700, 8701 and 8420 are checked free before the
first start.

### The two environments

| | Stable | Dev |
|---|---|---|
| Image | `praxora:vA.B.C`, built from a clean checkout of the tag | `praxora:dev`, built from the working tree |
| Application on the Mac | Praxora | Praxora Dev |
| Compose project | `praxora-stable` | `praxora-dev` |
| Port (the box's `127.0.0.1`) | 8700 | 8701 |
| State folder on the box | `~/.praxora/stable/` | `~/.praxora/dev/` |
| Home volume (the logins) | `praxora-stable-home` | `praxora-dev-home` |
| Switched by | the owner: `praxora-deploy stable vA.B.C` | `praxora-deploy dev`, before a trial |

```toml
# ~/.praxora/config.toml, on the box and on the Mac (CONTRACTS.md)
projects_dir = "~/praxora-projects"

[environments.stable]
port = 8700
host = "<ssh alias of the box>"     # the Mac's application tunnels to it; the server puts it in links

[environments.dev]
port = 8701
host = "<ssh alias of the box>"
```

### The server container

**The image** (`deploy/Dockerfile`) holds:
- Python 3.11+, uv, git, gh, Node;
- the Claude Code CLI;
- the Praxora server.

It holds no secret: `.dockerignore` excludes `.git`, `.env*` and `tracking/runs/`. A project that needs more
tools extends the image.

**The process:**
- **User.** The container runs as the box user's uid and gid, so every file the agent or a terminal
  creates belongs to the owner, and with `HOME` at the box user's home path, so `~` is the same folder
  inside and outside.
- **Environment.** `PRAXORA_ENV` (`stable` or `dev`) in the compose file names the environment; the server
  takes its port and `host` from it. It is not a secret; the token is never in the environment.
- **Address.** The server listens on `0.0.0.0` inside the container, because Docker forwards a published
  port only to that address, and the compose file publishes it on the box's `127.0.0.1` only.
- **Lifetime.** The container restarts unless it was stopped, and it keeps running when the window closes:
  a chat turn and the terminals go on, and the application reconnects to them.
- **Projects.** Because the server outlives the window, an environment holds one open project, and opening
  another replaces it after the owner confirms. From v6.2 one server holds several projects at once.

**The mounts:**

| On the box | In the container | Mode | Why |
|---|---|---|---|
| the projects folder (`projects_dir`) | the same absolute path | read-write | the same path keeps git worktree records, the SDK's session history and the links valid on both sides |
| `~/.praxora/config.toml` | the same file in the container's home | read-only | the projects folder and the environments |
| `~/.praxora/<env>/` | `/run/praxora/` | read-write | the token file |
| `~/.gitconfig` | the container's home | read-only | the commit identity |
| the git credentials for clones and pushes | chosen in v6.1 | read-only | an SSH agent socket or a key of the box user |
| `~/.claude/settings.json`, `CLAUDE.md`, `skills/`, `agents/`, `commands/` | the container's `~/.claude/` | read-only | the owner's user setting source for the Agent SDK |
| volume `praxora-<env>-home` | the container's home | read-write | the Claude and `gh` logins, the CLI's own state |

**Never in the container:**
- the Docker socket, which would give the container the box;
- the owner's whole home folder;
- an API key: the CLI's environment is cleared of `ANTHROPIC_*` and `CLAUDE_CODE_USE_*`, as before.

The mount is native on Linux, so the file watcher sees every change; the periodic rescan stays.

### The logins

Once per environment, in its container (`docker exec -it praxora-<env> …`):

1. **Claude:** `claude`, then `/login` with the owner's subscription. The session still stops unless
   `system/init` reports `apiKeySource == "none"`.
2. **GitHub:** `gh auth login`, for the delivery skills that the chat runs.

The logins are kept in the environment's home volume. They survive a rebuild of the image and are never in
the image, a log or a commit.

### The applications on the Mac

`app/main.py` becomes the client application, packaged for macOS as **Praxora** and **Praxora Dev**, with
separate bundle ids so both run at once. On start it:

1. reads its environment's box and port from `~/.praxora/config.toml`;
2. opens an SSH tunnel to the port (`ssh -N -L <port>:127.0.0.1:<port> <box>`);
3. starts the environment's compose project on the box if it is not running;
4. waits until `GET /` answers (the static page needs no token);
5. reads the token over the same SSH connection;
6. opens the window at `http://127.0.0.1:<port>/#<token>`.

It hands a `vscode://` link from the page to the operating system. Closing the window leaves the container
running. The application holds no project logic; the page is the same page an ordinary browser opens.

### The launch token

- **Where it is written.** The server generates the token at each start of its container and writes it to
  `/run/praxora/token`, which is `~/.praxora/<env>/token` on the box, with mode 0600 and the owner as its
  owner.
- **Where it never is:** an environment variable, an argument, a compose file, an image or a log.
- **How it travels.** The application reads it over SSH, so it never crosses the network unencrypted, and
  puts it in the URL fragment, as before (ARCHITECTURE §Contracts).
- **After a restart** the container has a new token: the page says the token was refused, and the owner
  opens the window again from the application.

### Open in VS Code on the box

The link is `vscode://vscode-remote/ssh-remote+<box>/<path>:<line>`. It opens a Remote-SSH window on the
box; the path is valid because the projects folder has the same path in the container and on the box.

### Builds and switching

`praxora-deploy` is a command run on the box, from this repository, never inside a container; the
containers have no Docker socket.

- **`praxora-deploy dev`** builds `praxora:dev` from the working tree and recreates the Dev container.
- **`praxora-deploy stable vA.B.C`**:
  1. refuses anything but an existing release tag;
  2. builds `praxora:vA.B.C` from a clean checkout of the tag, in a temporary worktree;
  3. recreates the Stable container.

  The previous image stays, so a rollback is the same command with the previous tag.
- **`praxora-deploy status`** shows which image each environment runs; **`stop <env>`** stops one.

Recreating a container ends its chat turn and its terminals. The images are built on the box and pushed to
no registry. A build needs the network, so it is never an acceptance gate. From v6.1 `/release-version`
prints `praxora-deploy stable vA.B.C` as the owner's step.

## Projects' deployment (v7)

How the projects Praxora manages reach their own environments. Code reaches an environment only through a
gate, never by editing the environment in place.

1. **Green main goes to dev by itself.** The deploy agent ships only a commit whose CI checks are green.
2. **A release tag goes to production after the owner confirms.** The confirmation is a decision record.
3. **Rollback is a redeploy of the previous tag.**

The deploy agent comes from Lumi: a small service on the host, run on a timer. Its actions enter the event
log as `deploy.*` events, and the Deploy panel shows which tag runs where.

## Security

- **v0.** The server binds to `127.0.0.1` only, and the launch token guards every `/api/*` route and
  every socket. The token lives in the process's memory and reaches the page only in the URL fragment.
- **v6.1:**
  - **The address.** The server is published on the box's `127.0.0.1` only and reached from the Mac
    through an SSH tunnel, so no port opens on the network.
  - **The token.** It is kept in a 0600 file and read over SSH. This matters more than in Lumi, which
    publishes on the LAN: Praxora's token opens shells and an agent.
  - **What the container can touch.** It runs as the owner and sees only its mounts. Even in bypass
    permissions mode, the agent cannot write outside them.
  - **No Docker socket, and no secret in the image.**
