# Feature: installing the pipeline in a project

**Status:** approved, 2026-12-06: the owner chose a command in v0.13, then the same day a button in v0 too, in
a phase of its own (§Where this feature goes). ROADMAP §v0.13 builds the command, ROADMAP §v0.18 the Pipeline
panel with its Install button, and v1.3 turns both into the plugin's installation. The phase numbers are those
after the renumbering of 2026-12-06.

**Origin.** The owner, 2026-12-06: the skills must be deployed into the project being built, perhaps with a
button in Praxora.

**Related.** [spec-from-concept.md](spec-from-concept.md): the owner's run on Stoa in Praxora's chat needs the
skills in Stoa. [design-options.md](design-options.md): §Mechanism compares the options on its criteria.
[project-onboarding.md](project-onboarding.md): the `onboard-project` skill assesses a project and adapts it,
runs this install as one of its steps, and joins the Pipeline panel in v1.1.

## Goal

The owner installs Praxora's delivery pipeline in a project, and later updates it: the skills, the templates
of the configuration and the guide, and the commands the skills call. In v0.13 with one command of the
installed Praxora; from v0.18 also with one button of the Pipeline panel; from v1.3 both install the plugin
instead of copies.

## Why

- **A Claude session loads skills from three places only:** the project's `.claude/skills/`, the user's
  `~/.claude/skills/` and the enabled plugins. Praxora's skills are in Praxora's repository, so a chat on
  another project does not load them. Stoa has no skills today; its `.claude/` holds only
  `settings.local.json`.
- **v0 needs the skills in Stoa.** v0.13's DoD lists Stoa's skills in the `/` list and runs one; v0's success
  criterion ships one Stoa phase from the application once v0.13 is released; and the owner generates Stoa's
  specification in Praxora's chat (spec-from-concept.md §Stoa). No phase of v0 put the skills there before this
  feature, and v1.4 gives Stoa the plugin only after v0.
- **The plugin arrives only in v1.3.** Until then a copy is needed, and a copy made by hand records neither
  the version a project runs nor the files the owner changed in it.
- **The skills call commands.** The `decision` skill runs the decision log's command (v0.3), and the skills
  write their steps through the run monitor's emitter (v0.4). Copying the skill files alone does not give a
  project what the skills call.

## What it is not

- **Not the plugin.** It is what projects use until v1.3, and v1.3 turns the same command and button into the
  plugin's installation (§From v1.3).
- **Not a git operation.** It writes files and never commits: the files show as changes in Commits, and the
  owner commits them, or the agent does through the chat. It reads the repository's state and changes none of
  it.
- **Not a way to edit the skills.** A project changes its configuration and its guide. A change to a skill is
  made in Praxora, released, and reaches each project with an update.

## The use case

**Install or update the pipeline in a project.** In v0.13 the owner runs the command in a terminal, or the
agent runs it through the chat:
1. `praxora pipeline status <path>` prints the project's pipeline status: not installed; installed, with the
   version; an update available, with both versions; files changed in the project; the configuration
   incomplete, with the keys missing and the guide's sections missing.
2. `praxora pipeline install <path> --plan` prints the plan: the files to add, to replace and to keep. It
   writes nothing.
3. `praxora pipeline install <path>` prints the plan, then asks about each skill file the owner changed in
   the project: keep the project's file, take the release's file, or show the diff and ask again. Then it asks
   to confirm the plan. `--keep-changed` answers keep for every changed file and `--yes` confirms, so that the
   agent can run it through the chat with no prompt.
4. Once confirmed, the command writes the files of the plan and nothing else. If the project is open in
   Praxora, the update notice reports the change set.
5. The status shows the version installed, and what the configuration and the guide still lack. The owner
   fills them by hand, through the chat, or with `spec-from-concept` for a new project, and commits.

From v0.18 the Pipeline panel does the same for the open project, with Install or Update, the plan in a
dialog and Keep, Take or Diff for each changed file (UX.md UC-36).

**Errors:** the path is not a git repository; the project changed between the plan and the confirmation (the
install is refused, and the plan is built again); Dev's target is not on a trial branch (§The source). A skill
of the project's own with the same name as a pipeline skill is a conflict: it is reported and never
overwritten. `onboard-project` resolves such conflicts with the owner (project-onboarding.md, Step 3.2).

## What is installed

| # | Part | Where in the project | Install | Update |
|---|---|---|---|---|
| 1 | The skills | `.claude/skills/<name>/` for each skill of the release: the delivery skills, the testing skills, the `decision` skill and, from v0.19, the specification skills | Added | A file unchanged since the install is replaced; a changed file waits for the owner's choice |
| 2 | The configuration | `.claude/pipeline/config.yaml`, from the release's template | Only when absent | Never written; the status lists the keys missing against the configuration's contract |
| 3 | The guide | `.claude/pipeline/guide.md`, from the template, with every section the skills read | Only when absent | Never written; the status lists the sections missing |
| 4 | The manifest | `.claude/pipeline/installed.json`: the source, the version, the commit, the date, and each installed file with its hash (CONTRACTS.md) | Written | Written again |
| 5 | The commands the skills call | Not in the project: the decision log's command (v0.3) and the run monitor's emitter (v0.4) are commands of the installed `praxora` package, which the configuration's template names | — | Updated with Praxora |

The run monitor's hooks are not installed: until v1.3 only Praxora's own runs record every tool call, as the
roadmap's v1 already says ("the plugin carries the tracker and the hooks"). The skills' own events, written
through the emitter, are enough for the Spec panel's runs.

**The source** is only the running Praxora's own files. Stable installs the skills of its release. Dev
installs the working tree's skills, marked `<version>-dev+<commit>` in the manifest, and only onto a trial
branch, never the project's default branch. Any other target is refused, so that unreleased skills never reach
a project's main branch. Praxora's pipeline configuration names no trial branch (D-073), so which branches
count is open (D-076).

## Mechanism

The options, rated on the criteria of design-options.md §Criteria (Praxora's thresholds and order):

| # | Criterion | 1. A copy per project, with a manifest | 2. One copy for the user, in `~/.claude/skills/` | 3. The plugin, at project scope |
|---|---|---|---|---|
| 1 | Reversibility | High: files written into the owner's projects | High: files that every Claude session of the user reads | High: an entry in the project's `.claude/settings.json` |
| 2 | Contracts and access | High: new writes into the project, a new manifest format | High: a new write outside every project root, into the user's Claude configuration | High: a new write to the project's settings |
| 3 | Verification | Low: a temporary project in the tests; the `/` list is already v0.13's owner check | Medium: the effect on every project, Praxora's own included, is an owner check | Medium: the plugin system needs owner checks |
| 4 | Unknowns | Low | Medium: which skill wins when a user skill and a project skill share a name, as in Praxora's own repository | High before v1.3: the plugin does not exist |
| 5 | Later versions | Medium: v1.3 replaces the copies, and the manifest says which to remove | Medium: the same | Low |
| 6 | Size | Medium: one set of tasks | Medium | n/a: part of v1.3 |
| 7 | The owner's time | Low: with v0.13 | Low | High: v1.3 |
| 8 | **High cells** | **2** | **2** | **4** |

**Recommendation: option 1 until v1.3, then option 3 through the same command and button.** Options 1 and 2
tie on High cells and on the first two criteria of the order; verification decides (Low against Medium).
Option 2 would also put the pipeline's skills in the `/` list of every project of the user, and no project's
history would record the version it was built with. Option 3 is the target, and v1.3 builds it.

**The command, then the panel** (decided by the owner, 2026-12-06, D-030). v0.13 builds the command, with no route and
no page: it serves v0.13's DoD and v0's success criterion at about half the size of a button, and
`onboard-project` and the Linux box of v6.1 can run it. v0.18, a phase of its own, adds the Pipeline panel with
its Install button over the same logic.

## The command (v0.13)

- **`praxora pipeline status <path>`** and **`praxora pipeline install <path>`**, with `--plan`,
  `--keep-changed` and `--yes` (§The use case).
- **What it may write:** the release's skill folders under `.claude/skills/`, the configuration and the
  guide when they are absent, and the manifest. Every path is resolved against the project root (the path
  rule). Git: read only (the current branch, the status); no command that changes the repository.
- **ACCESS.md** lists routes and sockets. The command is neither, so ACCESS.md names it in its own line: it
  writes what the install route may write, under the same rules, with git `read`.
- **The release carries its pipeline:** the skills and the templates are package data of the `praxora`
  package, and the decision log (`tracking/decisions/`) and the run monitor's emitter (`tracking/tracker/`)
  are modules of the same package with their commands, so that `uv tool install` from a release tag installs
  them with Stable.

## The panel (v0.18)

- **Routes:** `GET /api/pipeline`, `POST /api/pipeline/plan` and `POST /api/pipeline/install`, over the
  command's logic, in the shapes of CONTRACTS.md §Pipeline; their rows in ACCESS.md. A plan the project has
  outgrown is `stale_plan`, and Dev's target on a branch that is not a trial branch is `not_trial`.
- **The page:** the Pipeline panel (UX.md UC-36), as the owner's handoff from
  [design/brief-update-v0_18.md](../design/brief-update-v0_18.md) shows it. File names render as text; the
  diff renders as in Commits. The page holds no logic: the server builds the plan and writes.

## From v1.3

The same command, and the Pipeline panel's Install, install the plugin at project scope, write the
configuration and the guide when they are absent, and remove the copied files that the manifest lists and
that are unchanged. A changed copy is shown to the owner, who keeps it or removes it.

## Rules

- Writes only the files of the plan the owner confirmed; never commits and never runs a git command that
  changes the repository.
- Never overwrites a file the owner changed without the owner's choice, and never touches a skill that is not
  the pipeline's.
- Never writes the configuration or the guide when they exist.
- Takes the files only from the running Praxora; Dev writes only onto a trial branch.

## Tasks, DoD and Tests

In the roadmap: ROADMAP §v0.13 for the command, the manifest and the package, and ROADMAP §v0.18 for the routes
and the Pipeline panel.

## Where this feature goes (the owner's decision)

The dependency check of design-options.md, applied: the feature needs a Stable release that carries files
(from `v0.7.0`) and a rule for the branches Dev may install onto (D-076); the update notice (v0.8) shows its
writes when the project is open. It is needed by v0.13's DoD and v0's success criterion.

| # | Option | Where | For | Against |
|---|---|---|---|---|
| 1 | A | A task of v0.13, "Chat: commands, files and images", with the button and the routes | v0.13's DoD lists and runs Stoa's skills, which this feature puts there; everything it needs comes earlier | About doubles v0.13: three routes, the page's dialog |
| 2 | A′ | A task of v0.13, as a command; the button later | The same as A, at about half the size; `onboard-project` and the box of v6.1 can run it | The install is not in the page at first |
| 3 | B | A new phase at the end of v0, v0.18 | A goal of its own | After v0.13: the DoD and v0's success criterion would need a copy by hand first |
| 4 | C | Only the plugin, in v1.3 | No work in v0 | Every copy before v1 is made by hand, with no record of its version |

**Decided by the owner, 2026-12-06 (D-030): A′, with the button in v0 too:** the command in v0.13, and the Pipeline
panel with its Install button in a phase of its own, v0.18.

## Open questions

- [x] The run monitor's hooks: should a later version of this feature register them in the project's
  `.claude/settings.json`, or are they left to the plugin? **Decided (2026-12-06, D-031): left to the plugin of
  v1.3.**
- [x] A command beside the button (`praxora pipeline install <path>`)? **Decided (2026-12-06, D-030): the command
  first (v0.13), then the Pipeline panel (v0.18)**, over the same logic.
- [x] All the skills at once, or groups (delivery, testing, specification)? **Decided (2026-12-06, D-032): all at
  once.**
- [x] Should the install also remove the pipeline, or is removal the owner's step in the terminal?
  **Decided (2026-12-06, D-033): the owner's step until v1.3**, whose install removes the copies.
- [ ] Onto which branches of a project may Dev install its unreleased skills, now that the pipeline
  configuration names no trial branch (D-073)? Any branch but the default branch (recommended), a branch
  whose name matches a pattern Praxora fixes itself, or any branch. **Open (D-076), due v0.13.**
