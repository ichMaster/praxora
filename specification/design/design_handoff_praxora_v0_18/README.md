# Handoff: Praxora v0.18 — the Pipeline and Spec panels (an update)

## Overview
An update to the first handoff (`../design_handoff_praxora_v0/`), which stays the source of the look and is unchanged. This one adds, and only adds:
- two rail entries, **Pipeline** and **Spec**, after Run;
- the **Pipeline** panel (UC-36) and the **Spec** panel (UC-37 … UC-39), every state, in the main area and docked compact, dark and light;
- one change in **Decisions → Open queue** (UC-23): the recommended option is marked with its reason, and a question that is a row of a decision table says so and links to the table in Spec.

No other screen was restyled, rearranged or redrawn. `brief-update-v0_18.md` (included) is the brief.

## About the design files
The `.dc.html` files are **design references built in HTML**: prototypes showing the intended look and behaviour, not production code. Recreate the page **by hand in plain HTML, CSS and JavaScript — no framework, no build step, no CDN** — with markdown-it for rendered Markdown (no embedded HTML) and diff2html (unified) for diffs, as in the first handoff.

To view: serve the folder over http and open `Praxora.dc.html`. The new states are in the left index under **Pipeline**, **Spec**, **Decisions → Open queue** and **Docked panels** (the last five entries). The HEAD switch gained `trial/v0.18` for the sample data.

## Fidelity
**High-fidelity.** Colours, type, spacing and copy are final; sample data follows the brief (`stoa` on `trial/v0.18`, release 0.18.0, project at 0.17.0).

## Tokens
**No new tokens.** Everything uses the first handoff's `--px-*`, `--hl-*`, `--ansi-*` and the Nocturne classes; no existing token changed. `praxora-tokens.css` here is the same file as in the first handoff (dark + light). Mapping of the new meanings onto existing tokens:
- Step and run statuses — reuse the Run panel: planned `circle` `--px-text-faint`; running `circle-notch` (spinning) `--px-accent-text`; held `pause-circle` `--px-warning` (row bg `--px-warning-tint`); done `check-circle` `--px-success`; failed `x-circle` `--px-danger`; **stopped** (new status, existing tokens) `stop-circle` `--px-warning`, as Chat's stopped turn.
- Readiness: present `check-circle` `--px-success` · partial `circle-half` `--px-warning` · missing `x-circle` `--px-danger`.
- Level (Low / Medium / High): `.tag.tag-neutral` with a 3-dot meter (5px dots, `currentColor`; off dots `currentColor` at 28%). Levels are magnitudes, not good/bad, so they carry no status colour.
- Recommended: `.tag.tag-accent` "recommended" + `seal-check` icon in `--px-accent-text`; the recommended row of a comparison sits on `--px-selected`. Unverified fact: `seal-question` + "unverified", 11px `--px-warning`. Changed row: `.tag.tag-outline` "changed". No recommendation: row bg `--px-warning-tint`, reason in `--px-warning`.

## Rail
After Run: **Pipeline** (`ph-package`) and **Spec** (`ph-file-text`, the icon the first handoff reserved). The Spec placeholder leaves the future group; Validation and Deploy stay as placeholders. Badges reuse existing patterns: Spec shows the **warning count** (`1`) while a step is held, and the **live dot** while a run is running; Pipeline shows the live dot during onboarding. The Decisions count now reflects the queue (7, five of them rows of the decision table).

## Behaviour shared by both panels
- A button that starts a skill (Start design options, Start spec from concept, Run step, Onboard, Assess only, Send to the chat) **sends the skill's command to the chat**; the chat shows the run as a turn and the panel shows its steps.
- **While a chat turn runs, those buttons are disabled** (Nocturne disabled = 45% opacity) with the line "Available when the chat turn ends." A held step is part of a running turn, so they stay disabled while a run is held.
- Compact layout below 760px (side docks, or a narrow main area), as in the first handoff.
- Loading / Error / Reconnecting / Server gone are the first handoff's patterns (Error reasons for the new panels are in `PraxoraPanelHost.dc.html`).

## Shared component: the step list (`PraxoraSteps.dc.html`)
Used by a Spec run and by Pipeline onboarding. Header row 11px uppercase muted: STEP · STATUS · STARTED · TIME · COMMIT. Row grid `minmax(0,1fr) 72px 64px 56px 92px 92px`, gap 12, min-height 32, padding 0 8, radius 6, hover `--px-hover`: number 11px faint · status icon 15 · name 13 (500 when running/held) · detail 12 muted (ellipsis) · status text 12.5 in the status colour · start · duration (tabular) · commit link (mono 11.5, `git-commit`, opens Commits) · **Run step** (btn-ghost 12px, `play`; only on a done step of `spec-from-concept`). A held step gets a reason line under it (padding-left 52): "Waits for you:" in `--px-warning` + text. **Compact**: grid `1fr auto 48px auto` (no Started/Commit columns); the commit link moves under the name.

## Pipeline (UC-36) — `PraxoraPipeline.dc.html`
Toolbar 40: "Pipeline" 500 + mono muted "the delivery pipeline in .claude/skills/" · right: version mono (`0.17.0 → 0.18.0`, `0.18.0`, `not installed`). Content padding 24/28, max-width 880, gap 24.
- **Status block**: 38px icon tile (radius 8) + title 16/500 + line 13 muted (versions in mono 12 `--px-text`).
  - Not installed — `package` on `--px-surface`, muted; **Install 0.18.0** (btn-primary, `download-simple`).
  - Installed — `check-circle` on `--px-success-tint`; "Up to date with the newest release. Installed today at 14:44."
  - Update available — `package` on `--px-accent-tint` / `--px-accent-text`; "Installed 0.17.0 · newest release 0.18.0"; **Update to 0.18.0** (btn-primary, `arrow-circle-up`). Beside the button, 12px muted: "Shows the plan first. Nothing is written until you confirm, and nothing is committed."
  - Not on a trial branch (development copy) — Update disabled + a `--px-warning-tint` box (radius 8, padding 9/12, `lock-simple`): "Update is unavailable: this Praxora is the development copy, which installs the pipeline only on a trial branch, and stoa is on main. Switch to a trial branch from a terminal or through the chat."
- **Under it, when they apply** (section label + fading-rule rows): CHANGED IN THE PROJECT SINCE THE INSTALL — `M` (`--px-warning`) + path mono + "changed by you on Dec 3 · you choose Keep or Take in the plan". MISSING FROM THE PROJECT — grid `120px 1fr`: Configuration · key `spec.deployment`; Guide · section `Design`.
- **The plan** — a dialog scoped to the panel (backdrop `--px-scrim` over the panel; `.dialog`, width min(780px,100%), max-height 100%, padding 0). Header: "Update to 0.18.0 — the plan" 17/500 + "From 0.17.0. Nothing is written until you confirm, and nothing is committed." Scrolling body, groups (11px uppercase label with icon and count; rows mono 12.5 with fading rules):
  - ADD (`plus-circle` success) · REPLACE (`arrows-clockwise` accent-text) · CHANGED BY YOU — CHOOSE (`user` warning) · KEEP (`check` muted, with a 12px muted reason) · CONFLICT (`warning` danger: "stoa's own skill has the name of a pipeline skill: listed, never written").
  - A changed file: `.seg` **Keep | Take** + **Diff** (btn-ghost, `git-diff`, caret). Diff opens the first handoff's Commits diff inline: 32px header on `--px-surface` ("− the project's file · + the release's file, 0.18.0", +/− counts), body on `--px-chrome`, mono 12/1.65, columns `40px 40px 18px 1fr`, `--px-diff-*`.
  - Footer (border-top subtle): note + **Cancel** (secondary) + **Confirm** (primary). Confirm is disabled until every changed file has Keep or Take; the note then reads "1 file waits for Keep or Take." in `--px-warning`, else "Nothing is committed: the changes stay in the working tree."
  - **Plan outgrown**: a `--px-warning-tint` note at the top of the body (`arrows-clockwise`): "Confirm was refused: the project changed after this plan was made. `.claude/skills/review-phase/SKILL.md` was edited at 14:41. This is the plan as it is now; check it and confirm again." The plan is redrawn as it is now; rows new to it carry `.tag-outline` "new in this plan".
- **After the install**: "Installed 0.18.0" + "Updated from 0.17.0 today at 14:44: 6 files written, 1 kept as yours, 1 conflict not written." + "Nothing is committed. The changes wait in the working tree; commit them through the chat or a terminal." + **Review the uncommitted changes →** (btn-secondary, `git-diff`; opens Commits → Working tree) + WHAT THE UPDATE DID list (A/M/! + path + note). No git buttons.
- **Onboarding — marked v1.1** (`.tag-outline` "v1.1"): "Assesses stoa against what the pipeline expects and adapts it, one step and one commit at a time. Assess only checks and changes nothing." **Onboard** (primary, `play`) + **Assess only** (secondary, `magnifying-glass`). READINESS `.table`: Item · State · Evidence (mono 12 muted, pre-wrap: a path or a command's output). RUN `onboard · 2026-12-06-1502` + the step list.

## Spec (UC-37 … UC-39) — `PraxoraSpec.dc.html`
**Wide**: side column 272px (side-list style) + run area (padding 22/28, max 1120). Side column: header "SPEC" + mono `specification/`; two start buttons (btn-secondary, full width, left-aligned: `scales` **Design options**, `list-numbers` **Spec from concept**, caret) + the busy/no-pipeline note; RUNS + count; run rows as the Run panel's list (status icon, skill mono 12, target 12 muted, status + time 11.5). Running run: pulsing 7px accent dot "running"; held: `pause-circle` "held". **Compact**: no side column; a 40px toolbar "Spec" + run path (mono, ellipsis) + the two start actions as icon buttons.

- **Start**: "Start a run" + "The command goes to the chat, which shows the run as a turn; its steps show here." Two cards (Decisions queue card style: padding 16/18, radius 10, `--px-surface`, `--shadow-sm`, max 760):
  - **Design options** — Target `.seg`: **Outline phase** (`.radio` list of phases still one outline line: `v1.1` Features in the spec …) · **Feature** (Name + "The idea, in a sentence") · **Open decision** (`.radio` list of open records `D-021 — …`). **Start design options** (primary, `play`) + the command preview mono 12 faint (`/design-options v1.1`).
  - **Spec from concept** — "Concept files, from the project's files": filter input + toggle rows (`check-square` fill in `--px-accent` on `--px-selected` / `square` faint). **Start spec from concept** (disabled with no file) + preview `/spec-from-concept stoa-concept.md`.
- **A run**: path mono 14 (`spec-from-concept › stoa-concept.md`) + status; "started 14:20 · run 2026-12-06-1420" + **Show the turn in Chat** link; then the step list.
- **Held — open points**: label "STEP 2 WAITS FOR YOU" (11px uppercase warning), "Open points" 16/500, intro. Numbered list (grid `22px 1fr`, fading rules): question 14px; answer `.input` + **Your call** (btn-secondary, `robot`; on: accent border/tint/text, `check-circle` fill, and the field becomes a dashed "Left to the agent" box). **Answer** (primary) is disabled while a point has neither an answer nor Your call; note in warning: "1 point has no answer: answer it or choose Your call."
- **Held — the comparison** (design-options): recommendation box (`--px-accent-tint`, radius 8): `seal-check` + "**Recommended: B — the clean design.** Decided by Contracts and access: …" and a muted line "What the others do better: A …; C …". Then `.table` (12px, table-layout fixed, min-width 1010, horizontal scroll if needed): one row per option, one column per criterion — Reversibility, Contracts and access, Verification, Unknowns, Later versions, Size, The owner's time. The deciding criterion's header is `--px-accent-text` with `seal-check`. Cell: level tag → fact (12/1.45, inline code mono 11) → "unverified" when it applies → evidence mono 10.5 muted. Recommended row on `--px-selected` with "recommended" tag and a **primary** Choose; others secondary. Optional Rationale input below. After Choose: "Chosen: … — sent to the skill with your rationale." **Compact**: one card per option (recommended: accent border 45% + `--px-selected`), criteria as rows `104px 1fr`.
- **Held — a decision table** (UC-39): "Five decisions for the architecture" + "Each row starts on its recommended option. Change any row, then Answer; the rows are in Decisions too." `.table` columns Decision (236: id mono accent-text + question 500) · Options · Recommendation (30%: option + "—" + reason, muted). Options are chips (radius 6, padding 3/10, 12.5px): chosen = accent border 60% + `--px-accent-tint` + `--px-accent-text` + `check`; the recommended option carries `seal-check`. A row changed from its recommendation shows `.tag-outline` "changed" and an optional rationale input. A row with no recommendation (D-035) sits on `--px-warning-tint` with its reason in warning. **Accept all** (secondary) is disabled while a row has no recommendation; **Answer** (primary) is disabled until every row has a choice; note: "Accept all is unavailable: D-035 has no recommendation. Choose one of its options to Answer." **Compact**: one card per row.
- **Ended — design options**: `check-circle` fill + "Chosen: B — the clean design" + "recommended" + "by you at 14:09"; rows (grid `18px 120px 1fr auto`): Design document `specification/designs/v1.1-features.md` **Open in Documents** · Commit `7c2e1a9` **Open in Commits**.
- **Ended — spec from concept**: "The specification is written · six steps, finished at 15:48"; the four documents (Open in Documents) and the commit (Open in Commits); a NEXT card: `/ship-phase v0.1` + "the first phase on the roadmap, v0.1 — Shell" + **Send to the chat** (primary, `paper-plane-tilt`).
- **Empty — no run yet**: `list-numbers` 28, "No spec runs yet", names both buttons; actions Design options / Spec from concept. **Empty — pipeline not installed**: `package` 28, "The pipeline isn't installed in stoa", names the Pipeline panel; **Open Pipeline**. Start buttons disabled with "Needs the pipeline, from the Pipeline panel."

## Decisions (UC-23): the change
In each open-queue option, the recommended option carries `.tag-accent` **recommended** (replacing the old "agent's suggestion" tag) and, under its description, one line in 12px `--px-accent-text` with `seal-check`: its reason. A question with no recommendation shows `seal-question` + the reason in `--px-warning` under the context. A question that is a row of a decision table shows, under the meta line, `table` icon + "Row 2 of 5 of a decision table · spec-from-concept › Architecture" + **Open the table in Spec →** (link). Nothing else in Decisions changed.

## Screenshots
`screenshots/dark/` and `screenshots/light/`, 32 each, 1440×900:
- `01-pipeline-01…11` — not installed, installed, update available, not on a trial branch, plan, plan with Diff open, plan outgrown, after the install, onboarding (v1.1), loading, error
- `02-spec-01…12` — start, start with a chat turn running, run running, held: open points, held: comparison, held: decision table, ended: design options, ended: spec from concept, empty: no run, empty: pipeline not installed, loading, error
- `03-decisions-01…02` — open queue with recommendations and table rows; the same scrolled to D-035 (no recommendation) and D-021
- `04-docked-01…05` — compact: Pipeline right, the plan docked right, Spec right (table), Spec right (comparison, over Documents), Spec left (open points)
- `05-window-01…02` — Spec while reconnecting; Pipeline with the server gone

## Files
New: `PraxoraPipeline.dc.html`, `PraxoraSpec.dc.html`, `PraxoraSteps.dc.html` (the shared step list).
Changed: `Praxora.dc.html` (rail entries, index, HEAD option, docked layouts, chat-busy wiring), `PraxoraDecisions.dc.html` (the queue change), `PraxoraPanelHost.dc.html` and `PraxoraDock.dc.html` (mount the two panels, pass chat-busy).
Unchanged, included so the prototype runs: every other `Praxora*.dc.html`, `praxora-tokens.css`, `_ds/…` (Nocturne), `support.js` (mock runtime only — not part of the product).
