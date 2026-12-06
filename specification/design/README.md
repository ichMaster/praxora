# Design — Praxora v0

The look of Praxora's page: the brief given to Claude Design, the handoff it produced, and how the page
adopts it. [UX.md](../UX.md) says what the page does; this folder says how it looks.

## Files

| Path | What it is |
|---|---|
| [brief.md](brief.md) | The brief for Claude Design, written from UX.md (PRAX-001). |
| [brief-update-v0_18.md](brief-update-v0_18.md) | The brief for the Pipeline and Spec panels (v0.18–v0.20), an update to the first design that leaves its screens as they are, written 2026-12-06; its handoff comes back in `design_handoff_praxora_v0_18/` and is adopted in v0.18. |
| [design_handoff_praxora_v0/](design_handoff_praxora_v0/) | The owner's handoff from Claude Design (PRAX-002). |
| `design_handoff_praxora_v0/README.md` | The handoff's own description of every screen, state and token. |
| `design_handoff_praxora_v0/screenshots/` | Every screen and state at 1440×900, dark and light, 71 each. |
| `design_handoff_praxora_v0/Praxora*.dc.html` | The mocks as clickable design components; open `Praxora.dc.html` over http. |
| `design_handoff_praxora_v0/praxora-tokens.css` | The design tokens, dark and light; the page uses them as `app/web/tokens.css`. |
| `design_handoff_praxora_v0/_ds/…/styles.css` | Nocturne, the base sheet of buttons, tags, inputs, tables and dialogs. |
| `design_handoff_praxora_v0/support.js`, `_ds/…/_ds_bundle.js` | The runtime that shows the mocks; not part of the product. |

## The source of truth

- **The look:** the handoff — its README, its screenshots and its tokens — is the source of truth for the
  page's look: colours, type, spacing, radii, icons and copy. The page recreates it by hand.
- **What the page does:** [UX.md](../UX.md). Where the handoff and UX.md disagree on what the page does,
  UX.md wins, except where the notes below accept the handoff's version into UX.md.

## Adoption notes

### Accepted into UX.md

- **Docked panels** (UC-34, built in v0.5). Any panel opens on the left, on the right or at the bottom of
  the main panel, from the rail's menu or by dragging its icon onto an edge; docks resize; a narrow dock
  shows the panel's compact layout. UX.md's "one panel shown at a time" became "one in the main area, up to
  three docked beside it". Decided by the owner on 2026-12-05.
- **Two themes**, dark and light, that follow the system's appearance; the handoff has no control for
  them, and the page adds a theme button (below).
- **The Open button of a Markdown Write card** opens the document in Documents (the handoff), not in Files
  (UX.md had Files); UC-22 changed.

### Where UX.md wins

- **Projects, folder missing:** the handoff hides Add from GitHub and asks the owner to create the folder.
  UX.md (UC-01) and ACCESS.md keep Add from GitHub, whose clone creates the folder; the page shows Add from
  GitHub and says so.
- **A decision asked during a run:** the handoff's Decisions queue shows a source line "asked during run …
  PRAX-014 held", and the Run panel links a held issue to its decision. Linking a decision to a run needs the
  decision events of v3; in v0 a decision is asked from the chat (UC-23). The static page keeps both as
  sample data; v0.15 and v0.17 build them only as far as UX.md describes.

### Sample data only

The project `stoa`, the folder `~/Projects` (Praxora's default is `~/praxora-projects`), the issues
`PRAX-010…014`, the roadmap's "v0 — The page" and "6 of 40" phases, and every name, time and number in the
mocks are illustrative. Each phase replaces its panel's sample data with what the server sends.

### What the page does not take

- **The mocks' runtime:** `support.js`, the `.dc.html` template format and `_ds_bundle.js` are a reference
  only; the page is plain HTML, CSS and JavaScript.
- **The CDN links:** the mocks load Phosphor from unpkg and Inter and JetBrains Mono from Google Fonts. The
  page vendors them in `app/web/vendor/`: Phosphor 2.1.1 as its icon font, regular and fill (woff2 only),
  in place of the SVG sprite the handoff suggests, so the page uses the mocks' icon classes as they are; Inter
  and JetBrains Mono, latin subset, from Fontsource. Nocturne's sheet is vendored without its Google Fonts
  import.
- **The mocks' state index** and their saving of it in `localStorage`: the static page has its own switcher
  (below), which v0.5 removes.

### Not in the handoff, built from its patterns

The owner added these to v0 after the handoff (v0.5, v0.12 and v0.13). The static page draws them from the
handoff's own patterns, so no second Claude Design round was needed; the owner checks them with the rest.

- **The theme button** (UC-35): an icon at the right of the header (half circle, sun or moon), opening a
  menu built like the dock menu: System, Light, Dark.
- **The model and effort selectors** (UC-30): two chips in the prompt box's footer beside the permission
  mode, each opening a menu built like the mode menu.
- **The context meter** (UC-31): a ring and "42% · 84k / 200k" in the footer; it opens the categories that
  fill the context. It turns warning at 80% and danger at 95%.
- **The `/` list** (UC-32): built like the `@` file list, with each command's description and source.
- **Attachments** (UC-33): the Attach button, chips above the prompt box (a thumbnail for an image, a file
  icon otherwise, a danger chip for a file over its limit), the drop target over the chat, and the chips
  under an owner message.

## The static page

`app/web/` (v0.1, PRAX-003) is the page recreated from the handoff: every v0 screen and state on sample data
written into the page, with no server and no request.

- **Open it:** `app/web/index.html` in a browser, straight from the file.
- **Switch screens and states:** the **States** button at the bottom right (or the `` ` `` key) lists every
  screen and state, the window switches (theme, connection, permission mode, update notice, HEAD) and the
  docked layouts. The rail, the header's chips, the dock menu and the in-page links work too.
- **Or from the address:**
  `index.html?screen=chat&view=permission&theme=light&conn=lost&mode=bypass&update=open&head=detached&layout=full`;
  `thememenu=1` opens the theme menu.
- **Layout:** `app.js` and `style.css` are the window (header, rail, docks, overlays) and the patterns every
  panel shares; `tokens.css` is the handoff's tokens; `panels/<panel>.js` and `.css` are one screen each,
  with its sample data; `vendor/` holds the fonts, the icons and Nocturne.
