# Praxora — brief for Claude Design: the Pipeline and Spec panels (an update)

**This is an update to the design already made in this session, not a new design.** Keep every existing
screen, state, token, component and piece of copy exactly as it is. Add only what this brief lists:
- two entries in the rail, Pipeline and Spec, after Run;
- the Pipeline panel and the Spec panel, with their states;
- one change in the Decisions panel's open queue (§Decisions (UC-23): one change).

Do not restyle, rearrange or redraw any other screen. Where a new screen needs a pattern, reuse the existing
one. If something here seems to need a change to an existing screen beyond these three, ask before changing
it.

This brief is written from [UX.md](../UX.md) (UC-36 … UC-39, and UC-23), which describes what each screen
does. The design made in this session, exported as the first handoff
([design_handoff_praxora_v0/](design_handoff_praxora_v0/)), stays the source of the look: its tokens, its
type, its rail, its docking and its Nocturne components are the base of both panels. The handoff that comes
back from this brief is adopted in v0.18 ([README.md](README.md)).

## What the two panels are for

Praxora is a desktop application for one developer, the owner, working on one software project with the
Claude Code agent (the first brief, [brief.md](brief.md), §What Praxora is). The project is built by a
delivery pipeline: a set of Claude Code skills that turn a roadmap phase into issues, code, a review and a
release.

- **Pipeline** puts that pipeline into the open project: which version the project has, what an install
  would change, and the owner's choice for each file the owner changed by hand. From v1.1 it also assesses a
  project and adapts it to the pipeline (onboarding).
- **Spec** runs the specification skills and shows their runs. `design-options` turns one design question
  into two or three options, a comparison and the owner's choice. `spec-from-concept` turns a project's
  concept into its specification in six steps. Both ask the owner to choose from recommendations, often a
  whole table of them at once.

## Frame and layout

- The same frame as the first handoff: 1440×900, holding at 1280×800, dark and light themes from the same
  tokens.
- Two more entries in the rail: **Pipeline** and **Spec**, after Run. The first brief left room for them.
- Each panel opens in the main area or docked beside it (UC-34). A dock or main area narrower than 760 px
  shows the panel's compact layout: show both panels compact too.
- A button that starts a skill sends the skill's command to the chat: the chat shows the run as a turn, and
  the panel shows its steps. While a chat turn runs, the start buttons are unavailable.

## Screens and what the owner does on them

### Pipeline (UC-36)

- **The status**, one of: not installed; installed, with its version; an update available, with the
  installed and the new version. Under it, when they apply: the files changed in the project since the
  install; the configuration's keys and the guide's sections the project lacks; in the development copy, a
  project not on a trial branch, with Install unavailable and the reason.
- **Install** or **Update**.
- **The plan**, in a dialog: the files to add, to replace and to keep, as lists of paths. Each file the owner
  changed has three choices: **Keep** (the project's file), **Take** (the release's file) and **Diff**, which
  shows the two files as a unified diff, as Commits shows a diff. A skill of the project's own with a
  pipeline skill's name is a conflict: listed, never written. **Confirm** and **Cancel**.
- **After the install:** the version now installed, and a link to the uncommitted changes. Nothing is
  committed: commits are made through the chat or a terminal.
- **The plan outgrown:** Confirm is refused because the project changed; the dialog shows the plan again as
  it is now, with a note.
- **Room for v1.1, onboarding:** **Onboard**, with **Assess only** beside it; the readiness table (an item, its
  state — present, partial or missing — and its evidence, a path or a command's output); and the run's log
  of steps, the same component as the Spec panel's run. Show it as one more mock, marked v1.1.

### Spec (UC-37, UC-38, UC-39)

- **Start:**
  - **Design options**, with a small form for its target: a phase that is still an outline line (a list), a
    feature (a name and a sentence of idea), or an open decision (a list of open records, `D-012 — …`).
  - **Spec from concept**, with the concept files chosen from the project's files.
- **The runs:** the project's runs of these skills, newest first, the running one marked.
- **A run:** its steps as a list, each with its status — planned, running, held (waits for the owner),
  done, failed, stopped — its start time and duration, and for a finished step its commit, a link. A step of
  `spec-from-concept` that is done has **Run step**.
- **A held step** shows what the skill asks:
  - **Open points:** a numbered list of questions, each with an answer field, and **Your call** for a
    question the owner leaves to the agent.
  - **The comparison** (design-options): a row per option (two or three), a column per criterion —
    Reversibility, Contracts and access, Verification, Unknowns, Later versions, Size, The owner's time. Each
    cell holds its level (Low, Medium or High, as a tag), its fact in one line and its evidence (a path, a
    contract, a phase); a fact that could not be checked is marked unverified. The recommended row is marked,
    with the criterion that decided it and what each other option does better. **Choose** on each row, and an
    optional rationale.
  - **A decision table** (UC-39): a row per decision (`D-031` …), each with its question, its options, and
    the recommended option chosen in advance and marked, with its reason. **Accept all**, unavailable while
    a row has no recommendation; another option chosen in a row marks that row as changed, with an optional
    rationale; **Answer**.
- **An ended run:** the design document (opens in Documents) and the commit (opens in Commits); after
  `spec-from-concept`, the next command, `ship-phase` on the first phase.
- **Empty:** no run yet, naming the two buttons; the pipeline not installed, naming the Pipeline panel.

### Decisions (UC-23): one change

- In the open queue, the recommended option of a question is marked, with its reason in one line.
- A question that is a row of a decision table says so, and links to its table in the Spec panel.

## States every screen has

As in the first brief: loading; empty (what is missing and the action that fills it); error (the server's
reason in plain words, the rest of the window working); connection lost (reconnecting, the last state kept);
server gone.

## Constraints

- **The page is built by hand from the handoff:** plain HTML, CSS and JavaScript, no framework, no build step,
  no CDN.
- **Reuse before adding:** the first handoff's tokens, the Nocturne buttons, tags, inputs, tables and dialogs,
  the diff of Commits and the step list's statuses of the Run panel. Name any new token.
- **Content is text:** the comparison, the questions and the documents are rendered Markdown (markdown-it)
  without embedded HTML; diffs use diff2html, unified.
- **No git buttons:** Install writes files and commits nothing.

## Sample data

- Project `stoa` on the branch `trial/v0.18`; the release 0.18.0, the project at 0.17.0; a changed file
  `.claude/skills/ship-phase/SKILL.md`; the configuration lacking `spec.deployment`, the guide lacking
  `Design`.
- A `design-options` run on `v1.1`: three options, "A — the smallest change", "B — the clean design",
  "C — the balance"; B recommended, decided by Contracts and access; cells such as "Medium — a new key
  `spec.features` — CONTRACTS.md §The pipeline configuration".
- A `spec-from-concept` run on `stoa-concept.md`, held at Architecture, with a decision table: `D-031` the
  language and its version (recommended: Python 3.12, uv), `D-032` the framework (FastAPI), `D-033` the
  network and the port (127.0.0.1, a free port), `D-034` logins and tokens (a launch token), `D-035` the
  storage engine (SQLite, no recommendation yet).

## What to bring back

- Only the new and changed screens: the mocks of both panels in each state above, dark and light, in the
  main area and docked compact; the Pipeline panel's v1.1 section; the Decisions queue with a
  recommendation. The existing screens are not redrawn and not exported again.
- Any new tokens, named, as additions to the existing ones; no existing token changes its value.
- The exported prototype (HTML and CSS) if there is one, and an image of each new or changed screen and
  state.
- In a new folder beside the first handoff, `design_handoff_praxora_v0_18/`; the first handoff stays as it
  is.
