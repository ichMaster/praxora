# Feature: the `onboard-project` skill

**Status:** proposed, 2026-12-06; placed by the owner the same day in a phase of its own, v1.1 "Onboarding",
whose outline line in the roadmap links this document, with its part of the Pipeline panel (§Where this
feature goes). It is written in full with v1's phases, before v1 starts. The phase numbers are those after the
renumbering of 2026-12-06.

**Origin.** The owner, 2026-12-06: a project that starts working with Praxora needs an assessment and an
adaptation: `/init` for Claude, the skills, the folders and the files.

**Related.**
- [pipeline-install.md](pipeline-install.md): copies the pipeline's files into a project with
  `praxora pipeline install` (v0.13); this skill runs that command as one of its steps.
- [spec-from-concept.md](spec-from-concept.md): writes the specification of a project that has only a
  concept; this skill runs it on that path.
- [design-options.md](design-options.md): the decision tables, the criteria and the dependency check.

## Goal

A skill that assesses a project against what the delivery pipeline needs, recommends the adaptation, and
carries it out once the owner chooses: CLAUDE.md, the project's own copies of pipeline skills, the pipeline's
installation, the configuration and the guide, the folders, and the specification by the path that fits the
project's state. At the end, the project's first unreleased phase can go to `ship-phase`.

## Why

- **The pipeline needs a project in a given shape:** a GitHub remote and a logged-in `gh`; a CLAUDE.md; a
  roadmap whose phases have Goal, Tasks, DoD and Tests; the configuration and the guide; the gate commands;
  the implementation folder. Projects come in different states.
- **The owner's projects already show three states:**
  - Stoa: a concept only;
  - matrix-agora: VISION, ARCHITECTURE and ROADMAP, and its own copies of the pipeline's skills, seven of
    them with the names of Praxora's (`execute-issues`, `generate-issues`, `harden-findings`,
    `release-version`, `review-and-fix-issues`, `ship-phase`, `upload-issues`);
  - lumi: MISSION.md instead of VISION.md, a `roadmap/` folder beside ROADMAP.md, and its own copies of the
    same seven skills.
- **Praxora's own adaptation was done by hand.** Commit `e6cc889` moved every project value out of the skills
  into the configuration and the guide. Each project that has its own copies needs the same move before
  Praxora's skills replace them.
- **v1 counts on it.** v1.1's `--assess` gives v1.2 a second project's needs for the configuration, and v1's
  success criterion runs Praxora and Stoa from the plugin "with no skill file edited for either project".

## What it is not

- **Not `pipeline-install`.** That copies files and decides nothing; this skill decides what the project needs
  and does the part that needs an agent.
- **Not `spec-from-concept`.** It runs that skill when the project has only a concept.
- **Not a specification from code.** A project with code and no specification needs a specification of what
  the code does now; that is a separate feature, not written yet. This skill stops on that path and says so.

## Usage

```
/onboard-project              # assess the current project, then adapt it step by step
/onboard-project --assess     # the assessment only; writes nothing
```

From the Pipeline panel (v1.1), **Onboard** and **Assess only** send the same commands to the chat; the panel
shows the readiness table, the run's steps as they happen, each with its diff and commit, and the decision
tables (UX.md §Later versions, Onboarding). Each step writes its start, its wait for the owner and its end to
the run monitor's log (CONTRACTS.md §The event log, a specification skill's run).

## The steps

**Step 1. Assess.** Reads only.
- **Input:** the repository: git and its remotes, `gh auth status`, CLAUDE.md and README, the specification
  folder, the code and its build files, `.claude/` (skills, settings, hooks), `.claude/pipeline/`.
- **Does:** fills the readiness table. Each item is present, partial or missing, with its evidence (a path, a
  command's output):
  - git, a GitHub remote, `gh` logged in;
  - CLAUDE.md, and whether it has the pipeline's sections;
  - the specification: a concept, a vision or a mission, an architecture, a roadmap, whether the roadmap's
    phases are in the pipeline's format, and whether the first phase not yet released answers the questions
    of the guide's **Writing a version** section;
  - the code: its language and stack, its lint and test commands, and whether they pass;
  - `.claude/`: skills with the pipeline's names (conflicts), the project's other skills, the settings and
    hooks;
  - the pipeline: the configuration and its missing keys (the decision log's among them), the guide and its
    missing sections (**Writing a version** among them), the manifest of `pipeline-install`, the decision log
    and its generated list;
  - the trial: where the owner tries a build (the configuration's `trial`);
  - the folders: implementation and features. The bug log needs nothing now: its first file comes with the
    first release in use.

  From the table it determines the project's path (§Paths).
- **Output:** the readiness table and the path, shown in the chat. With `--assess` the run ends here.

**Step 2. Plan.**
- **Input:** the readiness table and the path.
- **Does:** one decision table, with a recommendation in every row: each adaptation step (do it, skip it, or
  leave it to the owner), and each choice that has alternatives: the specification's paths, the issue
  prefix, the gate commands, and what happens to each conflicting skill. The owner answers
  once (§Records).
- **Output:** the plan the owner approved.

**Step 3. Adapt.** The plan's steps in this order; each ends with its diff, the owner's approval and one
commit.
1. **CLAUDE.md.** When the project has none, `/init` writes it from the code (§/init). Then the pipeline's
   sections are added from the template: the specification documents, the project's status, the commands and
   the gates, the rules that are easy to break, the delivery workflow. An existing CLAUDE.md is never
   rewritten: the missing sections are added, as a diff.
2. **The project's own pipeline skills.** For each skill with a pipeline skill's name: compare it with
   Praxora's; move its project values into the configuration and its project rules into the guide, as
   Praxora's `e6cc889` did; then the owner chooses to replace it with Praxora's, or to keep it, in which case
   `pipeline-install` leaves it alone. Skills with other names (matrix-agora's `join` or `spawn`, lumi's
   `generate-faces`) are not touched.
3. **The pipeline's files.** `praxora pipeline install` (pipeline-install.md), run by the skill with the
   owner's choices from Step 2: `--keep-changed` for the skills the owner keeps, and `--yes` once the plan is
   shown.
4. **The configuration and the guide.** The values from the assessment and the plan: the gates, the
   sources, the specification's paths (VISION or MISSION), the implementation folder, the issue prefix, the
   release files, the trial.
5. **The folders and files:** the implementation folder, the features folder, the `.gitignore` entries (the
   run monitor's folder).
6. **The specification,** by the path (§Paths).
- **Output:** the commits; `onboarding-design.md` in the implementation folder, with the readiness table, the
  plan, the owner's choices and, for each conflicting skill, what moved into the configuration and the guide.

**Step 4. Verify.**
- **Input:** the adapted project.
- **Does:** fills the readiness table again; runs the gates; checks that every path in the configuration
  exists and every key has a value, that the guide has every section the skills read, and that the first
  unreleased phase is written in full and answers the questions of the guide's **Writing a version**
  section.
- **Output:** the table with every item present, or the items left and why; the report, with the next command:
  `ship-phase` on the first unreleased phase.

## Paths

| # | The project's state | Example | What Step 3.6 does |
|---|---|---|---|
| 1 | A concept only | Stoa | Runs `spec-from-concept`, which also writes the configuration's specification values, the guide's sections and CLAUDE.md's specification part |
| 2 | A specification in the pipeline's format, with its own copies of the skills | matrix-agora | Writes the existing paths into the configuration; checks that the roadmap's phases not yet started are in the phase format |
| 3 | A specification in another layout | lumi | The same, and the roadmap's phases that are not started are brought to the phase format with `design-options vA.B`, one phase at a time |
| 4 | Code and no specification | — | Stops: a specification from code is a separate feature |
| 5 | An empty repository | — | The owner writes a short concept first; then the first path |

## Shared with the other features

- **One set of templates:** the configuration, the guide and CLAUDE.md's pipeline sections, shipped by
  `pipeline-install`.
- **Who writes what:** this skill writes the general values (GitHub, the gates, the sources, the release files,
  the trial) and CLAUDE.md; `spec-from-concept` writes the specification and its values; `pipeline-install`
  copies the files and writes nothing it does not own.
- **One method:** the decision tables, the criteria and the decision rule of `design-options`.

## /init

`/init` is Claude Code's command that writes CLAUDE.md from the code. In Claude Code the agent is offered it as
a skill (`init`), so the agent can run it itself. Whether a Praxora chat offers it too is not known yet (its
`/` list arrives in v0.13). If it does not, the skill writes CLAUDE.md from the template, or asks the owner to
run `/init` first.

## Records

| # | When | Where the answers and the choices are recorded |
|---|---|---|
| 1 | Always | `onboarding-design.md` in the implementation folder: the readiness tables, the plan, and what moved out of each conflicting skill |
| 2 | In every run | Each answer, and each table row the owner accepts, as a record of the decision log through the `decision` skill; the document names the ids (`D-###`) |
| 3 | From v0.15, in a Praxora chat | The same records, raised through `request_decision` with the recommended option, so that they reach the Decisions panel; the plan of Step 2 as one decision table (v0.20), answered at once in the Pipeline panel |

## Rules

- Step 1 writes nothing.
- Never rewrites an existing CLAUDE.md; adds the missing sections as a diff.
- Never replaces or deletes a project's own skill without the owner's choice, and never touches a skill whose
  name is not a pipeline skill's.
- Never writes into the project's code.
- Ends every adaptation step with the owner's approval of its diff and one commit.
- Writes in English.

## Tasks (for the phase that builds it, v1.1)

- `.claude/skills/onboard-project/SKILL.md`, in the structure of the other skills, with the readiness items and
  the paths.
- The templates shared with `pipeline-install` and `spec-from-concept`, with CLAUDE.md's pipeline sections
  added.
- The comparison of a project's own pipeline skill with Praxora's, and the list of what moves into the
  configuration and the guide.
- The Pipeline panel's part: **Onboard** and **Assess only**, which send the skill's command to the chat; the
  readiness table; the run's steps from the run monitor's log, each with its diff and commit; the plan of
  Step 2 as a decision table (UX.md UC-39). Its use case in UX.md.
- ARCHITECTURE §Delivery pipeline and CLAUDE.md §Delivery workflow: the skill and when it runs.

## DoD

- (Manual, owner) **Assess only** in the Pipeline panel, on matrix-agora, gives the readiness table with its
  evidence, finds the seven conflicting skills, and writes nothing.
- (Manual, owner) The run's steps show in the Pipeline panel as they happen, and the plan is answered as one
  table.
- (Manual, owner) A full run on a trial worktree of an existing project leaves CLAUDE.md with the pipeline's
  sections, the configuration with no missing key, the guide with every section, the pipeline installed, and
  the first unreleased phase ready for `test-plan`; the project's skills with other names are unchanged.
- The lint and test gates are green.

## Tests

contract — `tests/contract/test_pipeline_config.py`: the skill reads the configuration and names no project
value; the templates name no Praxora value; page — the Pipeline panel's onboarding states (no run, a running
step, a held step with its table, an ended run); lint green. No automated test runs the skill: a run needs a
real Claude session, so its behaviour is the owner's check.

## Where this feature goes (the owner's decision)

The dependency check of design-options.md, applied: the skill needs the decision log (v0.3), `pipeline-install`
(v0.13 and the Pipeline panel of v0.18), and `design-options` (v0.19) and `spec-from-concept` (v0.20), all
decided 2026-12-06 (D-024, D-030, D-034, D-040). It is needed
by v1.2, which checks the configuration against a second project's needs, and by v1's success criterion.

| # | Option | Where | For | Against |
|---|---|---|---|---|
| 1 | A | In v1, before "Configuration", in v1's outline (the third placement of design-options.md) | The first phase that meets a second project's needs; everything it needs comes earlier | Waits for v1's phases to be written in full |
| 2 | B | A phase of v0 after `spec-from-concept` | The three skills are built in v0 | In v0 only Stoa needs onboarding, and `spec-from-concept` with the Pipeline panel covers it |

**Decided by the owner, 2026-12-06 (D-038): A, a phase of its own, v1.1 "Onboarding",** with its part of the Pipeline
panel; "Configuration" follows as v1.2. This skill is how a second project gets its configuration, and its
assessment of matrix-agora is what v1.2 checks the configuration against. ROADMAP §v1's outline line of v1.1
links this document.

## Open questions

- [ ] matrix-agora and lumi also have pipeline skills that Praxora lacks (`execute-issues-file`,
  `reconcile-issues`, `ship-solution`). Should the onboarding bring them into Praxora's set, or leave them as
  the project's own? To decide when v1.1 is written in full. Open: D-052, due v1.1.
- [ ] A specification from code, for a project with code and no specification: write that feature now, or
  when a project needs it? Open: D-053.
- [ ] Can a skill run `/init` inside a Praxora chat? It can be answered once v0.13 shows the `/` list. Open: D-054, due v1.1.
- [ ] A full run on an existing project happens on a trial worktree. Which project, and which branch? To
  decide when v1.1 is written in full. Open: D-055, due v1.1.
- [x] Which trial project does a project other than Praxora use for the owner's trial: a separate project,
  as Stoa is for Praxora, or a trial branch of the project itself? **Decided (2026-12-08, D-075): neither: the
  pipeline's skills run from the root of the project being built, and the owner tries that project's own
  build; the configuration names no trial project.**
