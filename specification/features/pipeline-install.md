# Feature: installing the pipeline in a project

**Status:** proposed, 2026-12-06. Not approved and not in the roadmap: nothing is built from this document
until a roadmap phase names it (§Where this feature goes). The phase numbers are those after the
renumbering of 2026-12-06.

**Origin.** The owner, 2026-12-06: the skills must be deployed into the project being built, perhaps with a
button in Praxora.

**Related.** [spec-from-concept.md](spec-from-concept.md): the owner's run on Stoa in Praxora's chat needs the
skills in Stoa. [design-options.md](design-options.md): §Mechanism compares the options on its criteria.
[project-onboarding.md](project-onboarding.md): the `onboard-project` skill assesses a project and adapts it,
and runs this install as one of its steps.

## Goal

The owner installs Praxora's delivery pipeline in a project, and later updates it, with one action in
Praxora: the skills, the templates of the configuration and the guide, and the commands the skills call. From
v1.2 the same action installs the plugin instead of copies.

## Why

- **A Claude session loads skills from three places only:** the project's `.claude/skills/`, the user's
  `~/.claude/skills/` and the enabled plugins. Praxora's skills are in Praxora's repository, so a chat on
  another project does not load them. Stoa has no skills today; its `.claude/` holds only
  `settings.local.json`.
- **v0 needs the skills in Stoa.** v0.13's DoD lists Stoa's skills in the `/` list and runs one; v0's success
  criterion ships one Stoa phase from the application once v0.13 is released; and the owner generates Stoa's
  specification in Praxora's chat (spec-from-concept.md §Stoa).
- **The plugin arrives only in v1.2.** Until then a copy is needed, and a copy made by hand records neither
  the version a project runs nor the files the owner changed in it.
- **The skills call commands.** The `decision` skill runs the decision log's command (v0.3), and the run
  monitor (v0.4) registers hooks. Copying the skill files alone does not give a project what the skills call.

## What it is not

- **Not the plugin.** It is what projects use until v1.2, and v1.2 turns the same action into the plugin's
  installation (§From v1.2).
- **Not a git operation.** It writes files and never commits: the files show as changes in Commits, and the
  owner commits them, or the agent does through the chat (ACCESS.md: no route changes the git state of an
  existing repository).
- **Not a way to edit the skills.** A project changes its configuration and its guide. A change to a skill is
  made in Praxora, released, and reaches each project with an update.

## The use case

**Install or update the pipeline in a project** (the owner):
1. On the Projects screen, each project's row shows its pipeline status: not installed; installed, with the
   version; an update available, with both versions; files changed in the project; the configuration
   incomplete, with the number of values missing.
2. The owner presses Install or Update. The server builds the plan: the files to add, to replace and to keep.
   Nothing is written yet.
3. The page shows the plan. For a skill file the owner changed in the project, it offers three choices: keep
   the project's file, take the release's file, or show the diff.
4. The owner confirms. The server writes the files of the plan and nothing else, and the update notice
   reports the change set.
5. The status shows the version installed, and what the configuration and the guide still lack. The owner
   fills them by hand, through the chat, or with `spec-from-concept` for a new project, and commits.

**States:** loading; the plan; an error. When the project changed after the plan was built, the install is
refused and the plan is built again. A skill of the project's own with the same name as a pipeline skill is a
conflict: it is shown and never overwritten. `onboard-project` resolves such conflicts with the owner
(project-onboarding.md, Step 3.2).

## What is installed

| Part | Where in the project | Install | Update |
|---|---|---|---|
| The skills | `.claude/skills/<name>/` for each skill of the release | Added | A file unchanged since the install is replaced; a changed file waits for the owner's choice |
| The configuration | `.claude/pipeline/config.yaml`, from the release's template | Only when absent | Never written; the status lists the keys missing against the configuration's contract |
| The guide | `.claude/pipeline/guide.md`, from the template, with every section the skills read | Only when absent | Never written; the status lists the sections missing |
| The manifest | `.claude/pipeline/installed.json`: the source, the version, the commit, the date, and each installed file with its hash | Written | Written again |
| The commands the skills call | Not in the project: commands of the installed Praxora (the decision log's command, from v0.3), which the configuration's template names | — | Updated with Praxora |

The run monitor's hooks are not installed (§Open questions): until v1.2 only Praxora's own runs are monitored,
as the roadmap's v1 already says ("the plugin carries the tracker and the hooks").

**The source** is only the running Praxora's own files: Stable installs the skills of its release. Dev
installs the working tree's skills, marked `<version>-dev+<commit>` in the manifest, and only into a trial
worktree, so that unreleased skills never reach a project's main branch.

## Mechanism

The options, rated on the criteria of design-options.md §Criteria (Praxora's thresholds and order):

| Criterion | 1. A copy per project, with a manifest | 2. One copy for the user, in `~/.claude/skills/` | 3. The plugin, at project scope |
|---|---|---|---|
| Reversibility | High: files written into the owner's projects | High: files that every Claude session of the user reads | High: an entry in the project's `.claude/settings.json` |
| Contracts and access | High: new writes into the project, a new manifest format | High: a new write outside every project root, into the user's Claude configuration | High: a new write to the project's settings |
| Verification | Low: a temporary project in the tests; the `/` list is already v0.13's owner check | Medium: the effect on every project, Praxora's own included, is an owner check | Medium: the plugin system needs owner checks |
| Unknowns | Low | Medium: which skill wins when a user skill and a project skill share a name, as in Praxora's own repository | High before v1.2: the plugin does not exist |
| Later versions | Medium: v1.2 replaces the copies, and the manifest says which to remove | Medium: the same | Low |
| Size | Medium: one set of tasks | Medium | n/a: part of v1.2 |
| The owner's time | Low: with v0.13 | Low | High: v1.2 |
| **High cells** | **2** | **2** | **4** |

**Recommendation: option 1 until v1.2, then option 3 through the same button.** Options 1 and 2 tie on High
cells and on the first two criteria of the order; verification decides (Low against Medium). Option 2 would
also put the pipeline's skills in the `/` list of every project of the user, and no project's history would
record the version it was built with. Option 3 is the target, and v1.2 builds it.

## The server and the page

- **Routes**, each with its row in the access table:
  - `GET /api/projects/{id}/pipeline`: the status;
  - `POST /api/projects/{id}/pipeline/plan`: the plan, written nowhere;
  - `POST /api/projects/{id}/pipeline/install`: the plan's hash and the owner's choices; refused with
    `conflict` when the project changed after the plan.
- **What the install may write:** the release's skill folders under `.claude/skills/`, the configuration and
  the guide when absent, and the manifest. Every path is resolved against the project root (the path rule).
  No git operation.
- **The page:** the status and the action in the project's row on the Projects screen; the plan in a dialog,
  with file names rendered as text. The page holds no logic: the server builds the plan and writes.
- **The release carries its pipeline:** the skills and the templates are package data of the `praxora`
  package, so that `uv tool install` from a release tag installs them with Stable; the commands the skills
  call are scripts of the same package.

## From v1.2

The same button installs the plugin at project scope, writes the configuration and the guide when they are
absent, and removes the copied files that the manifest lists and that are unchanged. A changed copy is shown
to the owner, who keeps it or removes it.

## Rules

- Writes only the files of the plan the owner confirmed; never commits and never runs git.
- Never overwrites a file the owner changed without the owner's choice, and never touches a skill that is not
  the pipeline's.
- Never writes the configuration or the guide when they exist.
- Takes the files only from the running Praxora; Dev writes only into a trial worktree.

## Tasks (for the phase that builds it)

- The skills, the configuration's and the guide's templates, and the decision log's command as package data
  and scripts of the `praxora` package.
- The server's pipeline module: the status, the plan and the install, as pure logic over the project's files
  and the release's files, and the three routes.
- The manifest's format and the three routes in CONTRACTS.md and ARCHITECTURE §Contracts; the routes' rows in
  ACCESS.md and `access.toml`; the tests that pin them, in the same commit.
- The page: the status and the action on the Projects screen, and the plan dialog; the use case in UX.md.
- The configuration check: the keys missing against the configuration's contract, and the guide's missing
  sections.

## DoD

- (Manual, owner) On a Stoa trial branch, Install shows the plan, writes the skills, the templates and the
  manifest, and the chat's `/` list then shows the skills.
- (Manual, owner) After a skill file is changed by hand in the trial worktree, Update offers keep, take and
  diff, and keeps the project's file when the owner chooses keep.
- An install leaves the repository's HEAD, index and branches as they were.
- The lint and test gates are green.

## Tests

unit — the plan over plain data: a fresh project, an update, a changed file, a conflicting skill of the
project's own, the configuration present and absent, a stale plan refused; integration — an install into a
temporary git repository writes only the plan's files under the project root and leaves HEAD and the index
unchanged; contract — the routes' shapes, the manifest's format and the access table's rows; page — the
status's states and the plan dialog, with file names rendered as text and no outside request.

## Where this feature goes (the owner's decision)

The dependency check of design-options.md, applied: the feature needs the Projects screen and the access table
(v0.5), change detection (v0.8) and a Stable release that carries files (from `v0.7.0`), and it is needed by
v0.13's DoD and v0's success criterion.

| Option | Where | For | Against |
|---|---|---|---|
| A | A task of v0.13, "Chat: commands, files and images" | v0.13's DoD lists and runs Stoa's skills, which this feature puts there; everything it needs comes earlier; it is built before v0's success criterion | A project action inside a chat phase |
| B | A new phase at the end of v0, v0.18 | A goal of its own | After v0.13: the DoD and v0's success criterion would need a copy by hand first |
| C | Only the plugin, in v1.2 | No work in v0 | Every copy before v1 is made by hand, with no record of its version |

**Recommendation: A.**

## Open questions

- The run monitor's hooks: should a later version of this feature register them in the project's
  `.claude/settings.json`, or are they left to the plugin of v1.2?
- A command beside the button (`praxora pipeline install <path>`), for the Linux box of v6.1, and so that
  `onboard-project` can run the install itself?
- All the skills at once, or groups (delivery, testing, specification)?
- Should the button also remove the pipeline, or is removal the owner's step in the terminal?
