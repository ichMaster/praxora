# Handoff: Praxora v0 — the page

## Overview
Praxora is a desktop app for one developer working on one software project with the Claude Code agent. One window (pywebview, macOS; the same page also opens in a browser) holds: Chat with the agent, Files, Commits, Terminal, Documents, Decisions, Roadmap and Run. This package contains the mocks of every screen and state of the v0 page in **two themes (dark and light)**, the design tokens for both, the docked-panel layout (any panel can be opened left, right or below the main panel), and a 1440×900 screenshot of every screen and state in both themes (`screenshots/`).

`brief.md` (included) is the original brief; this README is the source of truth for the look.

## About the design files
The files in this bundle are **design references built in HTML** — prototypes that show the intended look and behaviour. They are **not production code to copy**. They are written as "Design Components" (`*.dc.html` + `support.js`, a small React-based runtime) so they can be clicked through.

The page must be **recreated by hand** as the brief requires: **one static page in plain HTML, CSS and JavaScript — no framework, no build step, no CDN.** Use the libraries the brief names for their areas: **xterm.js** (terminals), **highlight.js** (code), **markdown-it** (Markdown), **diff2html** (unified diffs). Map every colour/size below to CSS custom properties (see `praxora-tokens.css`) and style the libraries' output with them.

To view the mocks: open `Praxora.dc.html` in a browser (served over http, e.g. `python -m http.server`). The left column lists every screen and state; window-level switches (**theme**, size, connection, permission mode, update notice, HEAD) sit above it.

## Fidelity
**High-fidelity.** Colours, type, spacing, radii and copy are final. Recreate them exactly. Sample data (project `stoa`, issues `PRAX-010…014`, etc.) is illustrative.

---

## Themes (dark and light)
- Two themes with **the same token names**. Dark is the default (`:root`, also `[data-theme="dark"]`); light applies under `[data-theme="light"]` — set the attribute on `<html>`.
- Pick the theme from the system appearance: `prefers-color-scheme` (pywebview follows macOS Light/Dark; a browser follows its own setting). No theme control is needed in the page — the brief rules out a settings screen. If an explicit override is wanted later, add it to the native window menu and set `data-theme` from it.
- Components read only `--px-*`, `--hl-*`, `--ansi-*` and the Nocturne classes. Each theme block also re-declares the Nocturne base variables (`--color-*`, `--shadow-*`) so the Nocturne classes (buttons, tags, inputs, table, dialog) follow the theme; in light the 100–900 ramps are reversed, so "tinted fill + light text" becomes "light tint + dark text" automatically.
- Light-theme rules: no pure white or black (surface-raised #fdfdfe, text #1c1e2a); status colours are darker (L≈0.55) to hold 4.5:1 on light grounds; xterm.js and highlight.js get their own light palettes (below). Screenshots of every state exist for both themes.

## Global frame

- Design size **1440 × 900**, must hold at **1280 × 800**. The native title bar is not part of the page.
- Page body: `font: 400 13px/1.5 var(--px-font-ui)`; `color: var(--px-text)`; `background: var(--px-bg)`.
- Layout (project window), top to bottom:
  1. **Header** 40px (always visible).
  2. *(Bypass permissions only)* a **2px `--px-danger` line** across the window.
  3. *(Connection lost only)* a **30px reconnect banner**.
  4. **Body**: rail (68px) + panel area (flex:1).
- Projects screen (before a project is opened): header 40px (“Praxora / Projects”), no rail.

### Header (40px)
`background: --px-chrome; border-bottom: 1px solid --px-border-subtle; padding: 0 10px 0 16px; gap: 12px; display:flex; align-items:center`.
- **Project name** `stoa` — 14px/500.
- **Branch** — mono 12px `--px-text-muted`, Phosphor `git-branch` 14px, gap 5. Detached HEAD: `git-commit` icon + `detached at 4f2a9c1`.
- **Divider** 1×16px `--px-border`.
- **Permission mode chip** (Default / Accept edits / Plan): height 24, padding 0 8, radius 6, border 1px `--px-border`, transparent, 12px `--px-text-muted`, icon 14px (`shield-check` / `pencil-simple-line` / `compass`). Hover: text `--px-text`, bg `--px-hover`. Click → Chat mode menu.
- **Bypass permissions (strong):** height 26, padding 0 10, radius 6, border 1px `--px-danger`, bg `--px-danger-tint`, text `--px-danger` 12px/600, icon `warning-octagon` (fill) 15px, label “Bypass permissions” + “— nothing asks” (400, muted). Plus the 2px danger line under the header. Shown on every panel.
- Spacer (flex:1).
- **Update notice pill** (only when the project changed): height 26, padding 0 10, radius 13, border 1px `color-mix(accent 55%)`, bg `--px-accent-tint`, text `--px-accent-text` 12px; 6px accent dot · “Project changed” · muted “5 files · 2 commits” · `caret-down` 12px. Hover bg accent 22%. Calm, never warning/danger coloured.
- **Connection state** (only when lost): `wifi-slash` 14px + “Reconnecting”, 12px `--px-warning`.

### Reconnect banner (30px)
bg `--px-warning-tint`; padding 0 16; 12px; spinning `arrows-clockwise` in `--px-warning`; text: “Connection to Praxora lost — reconnecting (attempt 3).” (`--px-text`) + “You're seeing the last state it sent, at 14:06:12. A running reply resumes where it left off.” (muted). Everything below keeps showing the last state.

### Server gone (browser only)
Overlay over the whole page: bg `color-mix(--color-bg 82%, transparent)`; centred card 460px, padding 22/24, radius 14, bg `--px-surface`, `--shadow-lg`. `plugs` icon 26px muted; title “Praxora is no longer running” 17px/500; body 13px/1.6 muted: “This tab was opened from the Praxora window for stoa, which has since been closed, so nothing is left to answer it. Start Praxora and open the project to carry on; this tab can be closed.”

### Rail (68px; 52px icons-only variant)
bg `--px-chrome`, border-right 1px `--px-border-subtle`, padding 6px 0 8px, items gap 2.
- Item: height 50 (42 icons-only), margin 0 6, radius 8, column, icon 20px, label 10.5px nowrap.
- Inactive: `--px-text-muted`; hover bg `--px-hover`, text `--px-text`.
- Active (shown in main area): bg `--px-selected`, colour `--px-accent-text`, 2px accent bar on the rail's left edge (inset 12px top/bottom, radius 0 2 2 0).
- Entries in order: Chat `chat-circle-text`, Files `folder-simple`, Commits `git-commit`, Terminal `terminal-window`, Documents `book-open-text`, Decisions `signpost`, Roadmap `map-trifold`, Run `pulse`. Room is planned for 12: Spec `file-text`, Validation `seal-check`, Deploy `rocket-launch` (after a 1px separator, margin 6px 14px) and the project switcher `squares-four` pinned at the bottom (shown at 55% opacity as placeholders in the mock).
- Badges (top 4, right 7, 16px pill, 10px/600): **permission prompts waiting** on Chat — bg `--px-warning`, text `--px-chrome`; **open decisions** on Decisions — bg `--color-accent-700`, text `--color-accent-100`. **Live dot** (7px accent, pulsing 1.6s) on Chat while a turn runs and on Run while a run is active.
- **Docked indicator**: a 11×9 box glyph (1.25px border, radius 2, one side filled 38–40%) in `--px-accent-text`, at top 22px (18 icons-only), left `calc(50% + 13px)`. Item text turns `--px-text`.

### Panel-common patterns
- **Panel toolbar**: 40px, border-bottom 1px `--px-border-subtle`.
- **Side list column** (Files tree, Commits list, Documents nav, Run list): bg `color-mix(in srgb, --px-chrome 55%, --px-bg)`, border-right 1px subtle; header 40px with 11px uppercase `.08em` muted label; rows radius 6–7, padding 4–8px 8–10px, hover `--px-hover`, selected `--px-selected` + text `--px-accent-text`.
- **Freestanding rules fade** over 48px at each end: `linear-gradient(to right, transparent, var(--px-border-subtle) 48px, var(--px-border-subtle) calc(100% - 48px), transparent) no-repeat bottom / 100% 1px`.
- **Section label**: 11px, uppercase, letter-spacing .08em, `--px-text-muted`.
- **Empty state block**: padding 48px 40px, max-width 520–560; icon 28px muted; title 15px/500; body muted with `text-wrap: pretty`; optional primary action.
- **Panel loading**: “Loading {noun}…” 12.5px muted with spinning `circle-notch`, then 6 skeleton bars (11px high, radius 4, `--px-surface`, widths 62/88/74/41/80/55%), padding 22px 28px.
- **Panel error**: padding 40px 48px, max-width 580: `warning-circle` 24px danger; “Couldn't load {noun}” 16px/500; “The server answered:” muted; reason in mono 12px/1.6 block (padding 10/12, radius 6, `--px-surface`, pre-wrap); “Other panels keep working.”; “Try again” (btn-secondary). Nouns/reasons per panel: see `PraxoraPanelHost.dc.html`.
- Buttons, tags, inputs, segmented controls, radios, tables and dialogs use the **Nocturne** classes in `_ds/…/styles.css` (`.btn .btn-primary/.btn-secondary/.btn-ghost`, `.tag-*`, `.input`, `.seg/.seg-opt`, `.radio/.dot`, `.table`, `.dialog`). The primary button is an **accent outline, never a fill**. Focus: `:focus-visible { outline: 2px solid var(--color-accent); outline-offset: 2px }`. Disabled: opacity .45.

---

## Screens

### 1. Projects (UC-01, UC-02)
Content: padding 40px 56px, max-width 780, column gap 30.
- Title “Projects” 20px/500, −0.01em. Sub (muted): “Git repositories in ~/Projects. Opening one gives it this window; another project opens in a window of its own.”
- **Add from GitHub**: label 12px muted; row (max 620): `.input` mono 12.5px, min-height 34, placeholder `https://github.com/owner/repository` + **Clone** (btn-primary, height 34). Hint 12px faint: “Clones into ~/Projects/<repository> with your git credentials.”
  - *Cloning*: input disabled (opacity .7) keeps the URL; button disabled with spinner “Cloning”; 2px progress track (`--px-border-subtle`) with accent fill; mono 11.5px line “Cloning into 'ember'… Receiving objects: 64% (1203/1880), 3.21 MiB | 4.10 MiB/s”. A pending row “ember — cloning…” appears at the top of the list with Open disabled.
  - *Errors* (input keeps the URL, border `--px-danger`; below: `warning-circle` 15px danger + text): not GitHub — “That isn't a GitHub repository URL. Use https://github.com/owner/repository or git@github.com:owner/repository.git.”; folder exists — “~/Projects/stoa already exists. Move or rename that folder to clone this repository.”; git — “git couldn't clone the repository:” + git's stderr in a mono 11.5px block.
- **List**: label “REPOSITORIES 6”; rows grid `20px 1fr auto`, gap 12, padding 9px 10px, fading rule; `git-fork` icon 18 muted; name 14px/500; branch mono 12 muted with branch icon; **Open** btn-secondary 12.5px padding 4/14.
- *Empty*: `folder-dashed`, “No repositories in ~/Projects yet”, body names Add from GitHub.
- *Folder missing*: `folder-simple-dashed` in warning; “The projects folder doesn't exist”; the path in a mono chip; “Create it, then reload this page.” (Add from GitHub hidden.)

### 2. Chat (UC-03 … UC-11)
Column: toolbar 40 · conversation (flex:1) · prompt box. Optional right column 232px (todo).
- **Toolbar** (padding-left 32): session summary 13px/500 (ellipsis) + date 12px muted; right: status (“Turn running · 1:12” accent-text with spinner, or “Waiting for you · 2 prompts” / “Waiting for decision D-021” in warning), 1×16 divider, **Sessions** (`clock-counter-clockwise`) and **New** (`plus`) btn-secondary 12.5px. Both **disabled while a turn runs** (title “Available when the turn ends”).
- **Conversation**: scroll container anchored to the bottom (`flex-direction: column-reverse`), padding 8px 32px 20px; inner max-width 860, gap 10.
  - **Owner message**: label “You 13:41” 11.5px muted (margin-top 14); bubble align-self start, max 720, padding 9/12, radius 8, bg `--px-surface`, 13.5px/1.55, pre-wrap. Refused message carries “not sent” in danger.
  - **Agent reply**: label “Claude” in `--px-accent-text` + time; Markdown at 14px/1.6, max 760. Inline code: mono 12.5, padding 1/5, radius 4, bg surface. **File paths are links** (mono 12.5, dotted underline, opens the file in Files). Bullets: grid 16px/1fr with muted “•”. Streaming caret: 7×15 accent block blinking (1s steps).
  - **Code block**: radius 8, bg `--px-chrome`, border subtle; header bar (lang + “Copy”) 11px muted, border-bottom; body padding 8/12 mono 12.5/1.6 with highlight.js colours.
  - **Tool card** (`PraxoraToolCard.dc.html`): border 1px subtle (waiting: `oklch(.81 .11 78 / .55)`), radius 8, bg `color-mix(surface 55%, transparent)`. Header 32px, padding 0 10, gap 8: caret 10px faint · tool icon 15px muted (Read `file-text`, Grep `magnifying-glass`, Bash `terminal`, Edit `pencil-simple`, Write `file-plus`) · tool name 12.5/500 · short input mono 12 muted ellipsis · (Edit/Write: “+7 −2” mono 11.5 success/danger) · status 12px: done `check` success + duration/summary; running `circle-notch` spinning accent-text; waiting `hand-palm` warning “waiting for you”; interrupted `prohibit` warning; denied `prohibit` danger. Header click toggles the body.
    - **Result** (collapsed by default): margin 0 10 10, padding 8/10, radius 6, bg chrome, mono 12/1.6 muted, pre, max-height 220 scroll.
    - **Edit/Write diff** (shown open): unified, grid `38px 38px 16px 1fr` (old no. / new no. / sign / text), mono 12/1.6; hunk row bg `color-mix(accent 8%)` muted; added bg `--px-diff-added-bg` text `--px-diff-added-text` sign success “+”; removed `--px-diff-removed-*` sign “−”.
    - **Answer line** after a prompt: 12px muted, padding-left 46, `check-circle` success (“Allowed by you · rule Bash(uv run pytest:*) kept for this session”) or `prohibit` danger (“Denied by you”); ellipsis when narrow.
    - Write card of a Markdown document has **Open** (btn-secondary 12px, `book-open-text`) → Documents.
  - **Permission prompt** (inside the waiting card, under its input/diff): border-top `oklch(.81 .11 78 / .3)`, bg `--px-warning-tint`, padding 10 12 12, gap 9. Line: `hand-palm` warning + “Allow this command?” / “Allow this edit?” (500) + detail mono muted. Bash shows the command in a mono block (`$ ` faint prefix, bg `--px-bg`). Buttons row (wrap, gap 6): **Allow** (btn-primary on `--px-bg`), then one **“Allow with rule `Bash(uv run pytest:*)` · this session”** and **“… · this project, in .claude/settings.local.json”** per offered rule (btn-secondary; rule in mono 11.5 `--px-accent-text`, place in muted). Row 2: **Deny** (outlined danger, hover danger-tint) + `.input` “Note for Claude with the denial (optional)” max 460, min-height 28. Answering closes the prompt and leaves the answer line. Several prompts can wait at once; a subagent's prompt sits inside its Agent card.
  - **Agent card**: border subtle (waiting: warning 40%), radius 8, bg `color-mix(surface 25%)`. Header 34px: caret · `robot` 15px accent · “Agent” 500 · description (ellipsis) · subagent type mono 11 faint · “3 calls” muted · status. Body: padding 2 10 10 30, gap 6, a 1px `--px-border` thread line at left 15; nested tool cards in order; while running, a muted line with spinner (“Reading the issue…”). Done agents collapse.
  - **Decision line** (turn waits for a decision): radius 8, border accent 45%, bg accent-tint, padding 9/12; `signpost` 17 accent-text; “This turn waits for a decision · D-021” 12px accent-text over the question 13.5px; **Open in Decisions →** btn-primary.
  - **Stopped turn**: `stop-circle` 16 warning + “Turn stopped by you at 14:08:31.” + muted “The running calls were interrupted; nothing else was undone.” Running cards show *interrupted*.
  - **SDK error**: border danger 55%, bg danger-tint, radius 8, padding 10/12: `warning-circle` + “The turn ended on an error from the Claude Code SDK”; message in mono block on `--px-bg`; “The conversation is kept as it was. Send a message to carry on.”
  - **API-key refusal**: same box, `hand-palm`: “Praxora didn't send this message”; “The session would be billed to an API key instead of your Claude subscription: `ANTHROPIC_API_KEY` is set in the environment Praxora was started from.”; “Unset it and restart Praxora; your message is back in the prompt box.”
  - **Record decision** under an agent message: btn-ghost 12px `signpost` → Decisions record form prefilled.
  - **Token usage** at the end of each turn: mono 11px faint, e.g. “in 18.2k · out 4.9k · cache read 212k · 2m 31s”.
- **Todo column** (only while a turn runs; second priority, kept small): width 232, padding 18 20 0 8; label “TODO 2 of 5”; items 12px/1.45, grid 16px/1fr: done `check-circle` (fill) success + muted text; in progress spinner accent-text + `--px-text`; pending `circle` faint + muted; stopped `prohibit` warning.
- **Prompt box** (padding 0 32 16; max 860): radius 10, border 1px `--px-border` (focused/`@` open: accent), bg surface. Textarea min-height 58, padding 10/12, 13.5px/1.55, placeholder “Message Claude — / runs a command, @ points at a file”. While running the box is unavailable: “Claude is working. Stop interrupts the turn.” (faint). Footer (padding 5 8 7, gap 10): **mode selector** (26px, radius 6, border; Bypass variant danger-filled like the header chip) · hint “@ file · / command” 11.5 faint · spacer · idle: “⌘↵” faint + **Send** (btn-primary, `arrow-up`); running: **Stop** (outlined danger, `stop` fill).
- **`@` file list**: popover above the box (left 150, width ≤440), bg `--px-surface-raised`, radius 10, `--shadow-md`, padding 6. Header “Files matching chat” 11px. Rows (padding 5/8, radius 6, first row selected `--px-selected`): file-type icon 15 muted · mono 12 name with the match in `--px-accent-text` 500 underlined · directory faint (ellipsis). Footer “↑↓ move · ↵ insert · esc close” 11px faint. Best match first.
- **Mode menu**: popover above the selector, width 400, padding 6. Label “Permission mode”. Rows (grid 18/1fr/16, padding 7/8, radius 6): icon · name 13 + description 12 muted · check on current (`--px-selected` bg). Bypass row separated by a top border, name in danger, hover danger-tint. Descriptions: Default “Asks before each edit and each command.”; Accept edits “Edits apply without asking; commands still ask.”; Plan “Reads and plans; changes nothing.”; Bypass “Nothing asks. Confirmed first; the header shows it on every panel.”
- **Bypass confirmation** (`.dialog`, width 500, backdrop `color-mix(neutral-900 60%)`): `warning-octagon` (fill) 22 danger + “Switch to Bypass permissions?” 17px; body 13px/1.6 “The agent will edit files and run commands without asking you first — no permission prompts at all — until you choose another mode. While it is on, the header shows it on every panel.”; actions **Keep Default** (secondary) + **Bypass permissions** (outlined danger).
- **Session list**: popover under the toolbar (top 6, right 12, width ≤460): header “Sessions in stoa 7” + **New session** ghost. Rows grid `92px 1fr auto`: date 12 muted · summary (ellipsis) · **Resume** ghost; current row `--px-selected` with 6px accent dot + “current”.
- **New session (empty)**: padding 56/32, max 640: `chat-circle-text` 26 muted; “New session” 17/500; “Messages go to Claude Code, working in ~/Projects/stoa on main. Start a message with / to run a command; type @ to point at a file.”
- After a reload or reconnect, the conversation is shown in full, a running reply keeps streaming, waiting prompts are shown again (no visual difference beyond the reconnect banner).

### 3. Files (UC-12 … UC-14)
- Tree column 272px (see side list). Header “STOA” + mono “~/Projects/stoa” faint. Rows 25px, radius 5, padding-left `8 + depth×14`px; caret 10px (folders) · icon 15 (`folder-simple`/`folder-open`, `file-py`, `file-md`, `file-js`, `file-css`, `file-html`, `file-text`, `file-video`) · name 13px; dot-files muted. One folder opens at a time.
- Viewer toolbar (padding 0 10 0 20): path mono 12.5 (dir muted + name), meta 12 muted (“Python · 51 lines · 1.9 KB”), spacer, Markdown only: `.seg` Rendered | Source (12px); **Open in VS Code** btn-secondary `arrow-square-out`.
- Code: mono 12.5, line-height 20px, gutter 56px right-aligned faint (padding-right 18), highlight.js colours, padding 10px 0 24px.
- Markdown rendered: padding 28/40, max 760, 14px/1.65; h1 26/500 −0.015em; h2 19/500; h3 15–16/500; inline code as chat; tables use `.table` (13px); code blocks as chat.
- Binary / too large: `file-dashed` 30 muted; name mono 14; “48.2 MB · a binary file, so it is not shown here.”; **Open in VS Code** btn-primary.
- Deleted: `file-x`; “app/web/legacy-tree.js no longer exists”; “It was deleted outside Praxora and the deletion arrived with the last Update. Pick another file in the tree.”

### 4. The update notice (UC-15)
See Header → pill. Clicking opens the popover (top 72, right 10, width 500, radius 10, `--surface-raised`, `--shadow-md`):
- “The project changed” 14/500; “Since 14:02. Every view still shows the earlier state until you update.” 12 muted.
- **FILES · 5**: rows grid `18px 1fr auto`: status letter mono 11.5/500 (M `--px-warning`, A `--px-success`, D `--px-danger`) · path mono 12 (+ “open in Files” outlined accent marker on the open file, which is **listed first**) · origin tag: `.tag-accent` “the agent's” or `.tag-neutral` “made outside Praxora” (10.5px, padding 1/7).
- **GIT**: icon 14 muted + text + mono detail muted: Branch switched `main → trial/v0.7`; 2 new commits `a41f0c2 · 9be33d1`; Tag added `v0.6.2`; Uncommitted changes in 3 files; 2 ahead, 0 behind `origin/trial/v0.7`.
- Footer (border-top subtle): “Nothing in the window moves until then.” + **Later** (secondary) + **Update** (primary, `arrows-clockwise`). **Rule: nothing in any view changes until Update.**

### 5. Commits (UC-16, UC-17)
- List column 412px. Header “HISTORY trial/v0.7 · newest first”. Pinned **Working tree** row: dashed 1px `--px-border`, radius 7, `pencil-simple-line` warning, “Working tree” + “3 files changed, 1 new” 12 muted.
- Commit rows (padding 7/10, fading rule): subject 13px (ellipsis); meta 11.5 muted: hash mono `--px-accent-text` · author · date faint · ref chips (mono 10.5, line-height 17, padding 0 6, radius 4): HEAD branch `--px-selected`/accent-text with `git-branch`; other branch/tag `--color-neutral-800`/`--color-neutral-200` with `git-branch`/`tag`; remote transparent muted with `cloud`. Bottom: “Loading older commits…” with spinner (more loads on scroll).
- Detail (padding 20/28, max 1000, gap 16): subject 16/500; meta row 12 muted with icons (`git-commit` full hash mono, `user`, `clock`, `arrow-bend-left-up` parent, `git-branch`); body 13/1.6 muted max 720. Changed-files box (border subtle, radius 8): summary “4 files changed · +35 −9” then rows grid `16px 1fr auto` mono 12 (status letter coloured, path, +/−). Then one diff card per file: header 34px bg surface (caret, status, path mono 12.5, “new file” `.tag-neutral`, +/−), body as the chat diff with 44px number columns, line-height 1.65.
- Working tree: same detail layout titled “Working tree”, “Uncommitted changes, compared with HEAD a41f0c2”; new files included.
- Empty: list shows “No commit yet.”; detail: `git-commit` 28, “No commit yet”, “This repository has no commits. Commits are made through the chat or a terminal; the first one appears here after the next Update. Uncommitted files are under Working tree.” **No git action buttons anywhere.**

### 6. Terminal (UC-18, UC-19)
- Tab bar 40px (tabs aligned to bottom, padding 0 12, gap 2): tab height 33, radius 7 7 0 0, padding 0 8 0 12: icon 14 · name · mono 11 faint subtitle (cwd / “exited”) · close × (20px). Active tab: bg `--ansi-bg`, border subtle without bottom, 2px accent mark at top. Inactive: muted, hover `--px-hover`. **New terminal** btn-ghost `plus`.
- Terminal area: bg `--ansi-bg`, padding 12/18, mono 12.5/1.55; xterm.js theme from `--ansi-*` tokens (prompt user green, cwd blue, branch magenta).
- Exited: bar under the terminal (padding 9/16, border-top subtle, bg surface): `power` 16 muted · “The shell has exited” · mono “code 130 · 14:11:52” muted · **Close** (secondary) · **New terminal** (primary).
- Empty: `terminal-window` 28; “No terminal open”; “A new terminal starts your shell in ~/Projects/stoa.”; **New terminal**.

### 7. Documents (UC-20 … UC-22)
- Nav column 296px, padding 10/12: `.seg` **Groups | By roadmap phase**; search `.input` 30px with `magnifying-glass` (placeholder “Search titles”; active: accent border + clear `x-circle`). **RECENT** rows (`clock-counter-clockwise` faint · title · time faint). Groups: caret · name · count faint — Specification, Issues, Execution reports, Reviews, Release notes, Project guides; an open group lists its documents (`file-md`, indent 25px).
- Search results: “5 titles match review” then rows: title with match in accent-text/underlined + group name 11.5 faint.
- Document: toolbar path mono + “Issues · changed 14:02” + **Show in Files** (secondary); rendered Markdown (padding 26/40, max 760) as in Files.
- **By roadmap phase**: nav lists phases (7px status dot: success Completed / accent In progress / hollow faint Planned). Main: toolbar “v0.7 — Files” + `.tag-accent` “In progress” + “2 of 3 documents written”; three equal columns (gap 12, padding 14/16): Issues, Execution report, Review — each a bordered card (radius 8) with a 36px header (icon, title 500, file path mono 11 faint, ellipsis) and the rendered document. A document not written yet: **dashed** border, muted header, “Not written yet” + “The review is written after the phase's issues are executed. It will open here once that file exists.”
- Empty: “No documents in specification/ yet” + **Go to Chat**.

### 8. Decisions (UC-23 … UC-25)
- Toolbar tabs: **Open queue** (with accent count pill) · **History** · **Record**; active tab text `--px-text` + 2px accent underline; right: “Live” with pulsing 6px success dot.
- **Open queue** (padding 22/28, max 860, gap 16). Card: padding 16/18, radius 10, bg surface, `--shadow-sm`. Meta 12 muted: id mono accent-text · source (`chat-circle-text` “asked by the agent in Chat” or `pulse` “asked during run … · PRAX-014 held”) · time · linked doc (`file-md` + mono link). Question 16/500; context muted max 680. Rationale field (optional) on `--px-bg`. Options as full-width buttons (padding 9/12, radius 8, border `--px-border`, bg `--px-bg`; hover border accent + accent 8% tint): label 500 (+ `.tag-accent` “agent's suggestion”) + description 12.5 muted + “Choose” accent-text. **One click chooses**; the card collapses to a line: `check-circle` success · id · question · “→ choice” · “decided by you · sent to the agent”.
- **Record form** (max 720, gap 18): “Record a decision” 16/500 + source line. Fields: Question *, Options * (inputs + 34px remove buttons + “Add option” ghost), Chosen option * (radios), Rationale (textarea 76px), Links (mono inputs + “Add link”). **Validation**: the empty required field's block gets border danger 55% + danger-tint bg, and the message “Chosen option is empty — pick one of the options.” in danger 12.5 with `warning-circle`; next to the submit: “1 required field is empty: Chosen option.” Buttons: **Record decision** (primary) · Cancel.
- **History**: filters — document `select.input` (300px, 30px) + `.seg` All | Decided | Superseded + count. Entries grid `150px 1fr`, gap 20, padding 14/0/16, fading rule: left — id mono accent-text, status (`check-circle` success “Decided” / `arrow-bend-down-right` muted “Superseded by D-020”), “by you” / “by the agent”, date faint; right — question 14.5/500; options as chips (chosen: accent border 60%, accent-tint, accent-text, `check`; others subtle border muted); rationale muted; links mono 11.5 with icons. Superseded entries at 72% opacity.
- Empty queue: `signpost`, “No open questions”, “When the agent asks for a decision — in Chat or during a run — it appears here as it is asked.” + “See the history” / “Record a decision”.

### 9. Roadmap (UC-26, UC-27)
- Toolbar: “Roadmap” 500 + mono path muted; right: “Phases released **6 of 40**” + 160px bar of 40 segments (2px gaps, 6px high, radius 2: released success, in progress accent, rest `--px-border`).
- Version header: “v0 — The page” 17/500 + `.tag-accent` status + “6 of 9 phases released · 32 issues” muted; “Status line: …” 12.5 muted.
- `.table` (13px) columns: Phase 190 · Status 110 (7px dot + text) · Status line (muted 12.5) · Issues / Report / Review 62 centred (link = `file-text` 15 accent-text in a 24px hover target; missing = faint “—”) · Tag 80 (mono 11.5 link with `tag`) · Issues count 56 right, tabular nums.
- **Mismatch**: row bg `--px-warning-tint`, `warning` (fill) 14 in the phase cell, and a warning-coloured 12px note under the status line, e.g. “Says In progress, but the review and the release tag v0.5.0 exist.”
- Later versions (v1–v7) as collapsed rows: caret · name 500 · “Planned” · scope muted · “0 of N phases”.
- Empty: “No roadmap yet” — names `specification/ROADMAP.md`.

### 10. Run (UC-28, UC-29)
- Runs column 272px: header “RUNS” + mono `tracking/runs/`; rows grid `16px 1fr auto`: status icon · run id mono 12 + scope 12 muted · status + duration 11.5. **Active run**: filled 7px accent dot pulsing, label “active”. Newest first; updates live.
- Run header: path mono 14 `v0.7 › execute-issues › wave 2 › PRAX-012` (segments muted, last `--px-text`, separators faint) + status (spinner “running”); line 12.5: “ETA 14:40 – 15:25” (`--px-text`) · “in 25 – 70 min” · “started 09:12 · run 2026-12-05-0912” faint.
- **KPI row**: 4 columns between two fading rules (padding 12/0): label 11px uppercase muted · value 22/500 tabular + unit muted · note 12 faint. Phases “0 of 2 done”; Issues “2 of 9 done — 1 running · 1 held · 1 failed”; Sent back “2 issues” (warning); Tests “412 passed — 1 failed · 3 skipped”.
- **Run tree**: header row grid `1fr 96px 64px` (labels 11px uppercase). Rows min-height 30, padding 0 8, radius 6, indent 20px/level: caret · status icon 15 · name (version/phase 13/500; step/wave 13; issue/attempt mono 12.5) · detail 12 muted (e.g. “fork trial/v0.7-PRAX-012 · attempt 2 of 3”) · status text coloured · time right. Statuses: planned `circle` faint; running `circle-notch` spinning accent-text; held `pause-circle` warning (row bg warning-tint); done `check-circle` success; sent back `arrow-u-up-left` warning; failed `x-circle` danger. Held / sent back / failed rows show a reason line under the name (12.5px): coloured label (“Waits for you:”, “Sent back:”, “Failed:”) + text + optional link (“Open D-022 →” → Decisions).
- Malformed lines note: `info` 15 + “3 malformed log lines were set aside:” + mono path + “lines 118, 240, 241”.
- Empty: “No runs folder” — names `tracking/runs/`.

---

## Docked panels (side and bottom panels)
Any of the 8 panels can be opened **left, right or at the bottom** of the main panel; the main panel keeps working as before.
- **Geometry**: left and right docks run the full body height; the bottom dock sits under the main panel only. Defaults: left 300px, right 460px, bottom 250px. **Resizable** by dragging the 1px boundary (7px hit area; hover shows a 2px accent line; `col-resize` / `row-resize`). Limits: sides 260–720px, bottom 140–560px.
- **Dock header** 30px: bg `--px-chrome`, border-bottom subtle, padding 0 4 0 10: icon 14 muted · label 12/500 · spacer · three 24×22 position buttons with a box glyph (14×12, 1.5px border, radius 3, one side filled; current position highlighted `--px-selected` / accent-text) · 1×14 divider · `arrows-out-simple` (open in the main area) · `x` (close).
- **Opening**: right-click a rail item → menu (width 248, `--surface-raised`, radius 10, `--shadow-md`, next to the item): panel name; “Open in the main area” / “Open on the left” / “Open on the right” / “Open at the bottom” (glyph + label + check on the current place); “Close this panel” when docked; footer hint “Or drag the icon onto an edge of the window.” — **Drag a rail item** over the panel area → overlay (`color-mix(--px-chrome 88%)`) with four drop zones (left/right 22% wide, bottom 30% high, centre = main; radius 10, 1px dashed `--px-border` on `--px-bg`, glyph 26×21 + “Open Files on the right”); the zone under the pointer turns solid accent border, `color-mix(accent 16%, bg)` fill, accent-text.
- **Rules**: a panel is in one place at a time. Docking the panel that is in the main area moves the main area to the next free panel. Docking into an occupied side replaces it. Links (e.g. a path in Chat) open the target panel where it is — in its dock if docked. Each panel keeps what it shows wherever it moves.
- **Compact layout** in side docks (and in the main area when it is narrower than 760px): Chat hides the todo column and the date/status in its toolbar, padding 14px; Files shows the viewer only (VS Code button icon-only); Commits shows the list only; Documents shows the document only and stacks the phase columns; Run hides the runs list and uses a 2-column KPI grid; Terminal hides tab subtitles; Roadmap scrolls its table horizontally; Decisions history stacks to one column.

---

## Interactions & behaviour (summary)
- One panel in the main area at a time; switching panels keeps each one's state (scroll, open file, chosen commit, terminal tab).
- Live updates (conversation streaming, Decisions queue, Run) appear in place; **project file/git changes never apply until Update**.
- A message starting with `/` runs a command; `@` opens the file list.
- Turn running → prompt box unavailable, Stop shown, Sessions/New disabled.
- Animations: spinner `rotate 0.9s linear infinite`; live dot / pulse `opacity 1→.35, 1.6s ease-in-out`; streaming caret `blink 1s steps(1)`. No other motion.
- All states listed in the brief §States every screen has are mocked: Loading, Empty, Error, Connection lost, Server gone.

## State the page needs
`screen` (main panel), `docks {left,right,bottom}`, `dockSizes`, per-panel view state, `permissionMode`, `pendingUpdate` (files + git, open/closed), `connection` (`ok | reconnecting | gone`), chat (`turnRunning`, waiting prompts, todo, usage, sessions), decisions queue, runs (live). Everything comes from the server; the page shows what the server sends.

## Design tokens
All tokens live in **`praxora-tokens.css`** (`--px-*`, `--hl-*`, `--ansi-*`) on top of the Nocturne sheet **`_ds/…/styles.css`**. Values are given as **dark / light**.

Ground, surface, border, text
| Token | Dark | Light | Use |
|---|---|---|---|
| --px-bg | #161826 | #f8f8fb | content ground |
| --px-chrome | #10121c | #eef0f5 | header, rail, side lists (mixed 55% with bg), code blocks, diff bodies |
| --px-surface | #232532 | #e9ebf2 | cards, bubbles, inline code |
| --px-surface-raised | #2c2e3c | #fdfdfe | popovers, menus |
| --color-surface (Nocturne) | #232532 | #fdfdfe | inputs, dialogs |
| --px-hover | #e9e9ed @5% | #1c1e2a @5% | hover rows |
| --px-selected | #9184d9 @13% | #6a5dbb @12% | selected row / rail item |
| --px-border | #e9e9ed @14% | #1c1e2a @15% | inputs, outlines |
| --px-border-subtle | #e9e9ed @8% | #1c1e2a @9% | splits, cards, rows |
| --px-scrim | rgba(16,18,28,.62) | rgba(24,26,44,.32) | dialog backdrop |
| --px-text | #e9e9ed | #1c1e2a | body |
| --px-text-muted | #9397ab | #5c6072 | secondary |
| --px-text-faint | #75798c | #7b7f91 | meta only |

Accent and status
| Token | Dark | Light |
|---|---|---|
| --px-accent | #9184d9 | #6a5dbb |
| --px-accent-text | #d2cefd | #4f4396 |
| --px-accent-tint | accent @14% | accent @11% |
| --px-success | oklch(0.76 0.11 158) | oklch(0.55 0.11 158) |
| --px-warning | oklch(0.81 0.11 78) | oklch(0.58 0.12 68) |
| --px-danger | oklch(0.71 0.14 22) | oklch(0.55 0.17 25) |
| --px-success-tint | success / 0.13 | success / 0.11 |
| --px-warning-tint | warning / 0.12 | oklch(0.72 0.13 78 / 0.16) |
| --px-danger-tint | danger / 0.14 | danger / 0.09 |
| --px-warning-line | oklch(0.81 0.11 78 / 0.5) | oklch(0.62 0.12 72 / 0.55) |
| badge on --color-accent-700 | bg #5d5294, text #f5f4ff | bg #d2cefd, text #2b2741 |

Diff (diff2html)
| Token | Dark | Light |
|---|---|---|
| --px-diff-added-bg | oklch(0.76 0.11 158 / 0.11) | oklch(0.62 0.12 158 / 0.13) |
| --px-diff-added-text | oklch(0.87 0.08 158) | oklch(0.36 0.09 158) |
| --px-diff-removed-bg | oklch(0.71 0.14 22 / 0.12) | oklch(0.6 0.16 25 / 0.11) |
| --px-diff-removed-text | oklch(0.87 0.07 22) | oklch(0.42 0.14 25) |

Syntax (highlight.js) — dark / light: keyword #b5abfc / oklch(.5 .16 289) · string oklch(.83 .08 150) / oklch(.48 .11 150) · number oklch(.84 .08 70) / oklch(.53 .13 55) · function oklch(.83 .07 235) / oklch(.47 .12 250) · type oklch(.85 .06 195) / oklch(.49 .08 200) · comment #75798c / #8a8ea0 · punctuation #b2b6ca / #5c6072.

Terminal (xterm.js theme) — dark / light: background #0e101a / #f3f4f8 · red oklch(.71 .14 22) / oklch(.52 .17 25) · green oklch(.78 .12 150) / oklch(.5 .13 150) · yellow oklch(.83 .11 85) / oklch(.56 .12 75) · blue oklch(.74 .09 255) / oklch(.48 .13 255) · magenta #b5abfc / oklch(.5 .15 300) · cyan oklch(.80 .08 200) / oklch(.5 .09 210) · foreground = --px-text.

Elevation — dark: `--shadow-sm` 0 0 0 1px #3f424d · `--shadow-md` 0 0 0 1px #595d6c, 0 6px 18px rgba(0,0,0,.55) · `--shadow-lg` 0 0 0 1px #9397ab, 0 16px 40px rgba(0,0,0,.65). Light: sm 0 0 0 1px #dfe1ea · md 0 0 0 1px #d3d6e2, 0 8px 24px rgba(24,26,44,.12) · lg 0 0 0 1px #c6c9d8, 0 18px 44px rgba(24,26,44,.18).

Type (both themes) — Inter (UI) and JetBrains Mono (code, diffs, terminals, paths, hashes)
- 20/1.3/500 screen title · 16/500 panel title · 14/1.6 reading (chat, documents) · 13/1.5 interface body · 12 secondary · 11 uppercase .08em section labels · 10.5 rail labels
- Mono 12.5/1.6 code & terminal; 12 diffs & paths; 11.5 hashes & small chips
- Weights: 400, 500; 600 only in badges and the Bypass chip. Headings never above 500.

Spacing (Nocturne 0.7×): 2.8 / 5.6 / 8.4 / 11.2 / 16.8 / 22.4px. Page padding 28–32px; toolbars 40px; dock header 30px; rows 25–30px.
Radii: 4 (inline code, chips) · 6 (rows, menu items) · 8 (cards, buttons, inputs, code blocks) · 10 (popovers) · 14 (dialogs).

## Assets
- **Icons: Phosphor** (regular + a few fill), MIT. The mocks load the icon font from unpkg — **vendor them** (inline SVG sprite of the icons used) since the page has no CDN. Names used: chat-circle-text, folder-simple, folder-open, git-commit, git-branch, git-fork, terminal-window, terminal, book-open-text, signpost, map-trifold, pulse, file-text, seal-check, rocket-launch, squares-four, shield-check, pencil-simple, pencil-simple-line, compass, warning-octagon (fill), warning, warning-circle, wifi-slash, arrows-clockwise, caret-down/right/up, check, check-circle (fill), circle, circle-notch, x, x-circle, prohibit, hand-palm, stop (fill), stop-circle, robot, magnifying-glass, file-plus, file-py, file-md, file-js, file-css, file-html, file-video, file-dashed, file-x, folder-dashed, folder-simple-dashed, download-simple, clock, clock-counter-clockwise, user, plus, arrow-up, arrow-right, arrow-square-out, arrows-out-simple, arrow-bend-left-up, arrow-bend-down-right, arrow-u-up-left, arrows-down-up, tag, cloud, copy, info, plugs, power, pause-circle, list-checks, clipboard-text.
- **Fonts**: Inter and JetBrains Mono — vendor the woff2 files (the mocks load them from Google Fonts).
- No images.

## Screenshots
`screenshots/dark/` and `screenshots/light/` — 71 PNGs each, 1440×900, one per screen and state (window title bar included):
- `01-projects-*` (9) · `02-chat-*` (14) · `03-files-*` (7) · `04-commits-*` (5) · `05-terminal-*` (5) · `06-documents-*` (6) · `07-decisions-*` (6) · `08-roadmap-*` (4) · `09-run-*` (5) — each panel's own states plus Loading and Error
- `10-docked-*` (5) — Chat on the right, Terminal at the bottom, left + right + bottom, dock menu, dragging onto an edge
- `11-window-*` (4) — Bypass permissions header, update notice open, reconnecting, server gone
- `12-design-tokens`

## Files
- `Praxora.dc.html` — entry: window shell, header, rail, update notice, reconnect/server-gone, Bypass dialog, docks, drag & drop, state index.
- `PraxoraProjects.dc.html`, `PraxoraChat.dc.html` (+ `PraxoraToolCard.dc.html`), `PraxoraFiles.dc.html`, `PraxoraCommits.dc.html`, `PraxoraTerminal.dc.html`, `PraxoraDocuments.dc.html`, `PraxoraDecisions.dc.html`, `PraxoraRoadmap.dc.html`, `PraxoraRun.dc.html` — one per screen; each `renderVals()` holds the sample data and per-state logic.
- `PraxoraPanelHost.dc.html` — mounts a panel by id; generic Loading / Error per panel (nouns and server reasons).
- `PraxoraDock.dc.html` — a docked panel with its header.
- `PraxoraTokens.dc.html` — the token sheet as a page (each swatch shows dark, then light).
- `praxora-tokens.css` — **the tokens to reuse as is** (dark and light).
- `_ds/nocturne-…/styles.css` — Nocturne tokens and component classes (buttons, tags, inputs, seg, radio, table, dialog) — reuse as the base stylesheet.
- `support.js`, `_ds/…/_ds_bundle.js` — runtime for viewing the mocks only; not part of the product.
- `brief.md` — the original brief.
