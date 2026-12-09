"""Every screenshot of the design handoffs, and the state of the page that shows the same screen.

The drift test (`tests/page/test_design_drift.py`) and the report (`python -m tests.design.report`) render
each screen here in both themes and compare it with its screenshot. A screenshot of a handoff is either mapped
here or listed in `NOT_COMPARED` with the reason; `test_every_screenshot_is_mapped` fails on one that is
neither, so a new handoff's screenshots are mapped when the handoff is adopted.

The first handoff's screens show the branch `main`, the second's `trial/v0.18` (the page's `head=v018`).

A screen of a panel the server drives names its server state (`state`, from `tests/design/states.py`): the
project list's screens take everything from the server, and the window's take the open project from it, with
the query only for the sample state of the panels not yet connected (the files, the mode, the update notice
and the connection). The chat's new session, Loading and Error come from the server too (v0.6); its other
screens keep their sample query until the phase that builds what they show (`CHAT_LATER` names it). The
screens of the chat's tool cards, prompts and permission mode (v0.7) have a server state each
(`CHAT_STATES`), which the chat's design test loads; they keep their sample query too, since each shows a
part a later phase builds, which the server's page leaves out.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

DESIGN = Path(__file__).resolve().parents[2] / "specification" / "design"
THEMES = ("dark", "light")

FIRST = "v0"
SECOND = "v0_18"
HANDOFFS = (FIRST, SECOND)


@dataclass(frozen=True)
class Screen:
    handoff: str  # FIRST or SECOND
    shot: str  # the screenshot's file name without ".png"
    query: str  # the page's query string for the same screen; the theme is added
    scroll: str = ""  # the id of a Decisions card scrolled to the top of the queue, as the screenshot shows
    state: str = ""  # the server's state (tests/design/states.py), or "" for none

    def key(self, theme: str) -> str:
        return f"{self.handoff}/{theme}/{self.shot}"

    def path(self, theme: str) -> Path:
        return shot_path(self.handoff, theme, self.shot)

    def url_query(self, theme: str) -> str:
        return f"{self.query}&theme={theme}" if self.query else f"theme={theme}"


def shot_path(handoff: str, theme: str, shot: str) -> Path:
    return DESIGN / f"design_handoff_praxora_{handoff}" / "screenshots" / theme / f"{shot}.png"


def _panel(handoff: str, panel: str, head: str, pairs: list[tuple[str, str]]) -> list[Screen]:
    return [Screen(handoff, shot, f"screen={panel}&view={view}{head}") for shot, view in pairs]


def _served(handoff: str, query: str, pairs: list[tuple[str, str]]) -> list[Screen]:
    return [Screen(handoff, shot, query, state=state) for shot, state in pairs]


_V018 = "&head=v018"

SCREENS: list[Screen] = [
    *_served(
        FIRST,
        "screen=projects",
        [
            ("01-projects-01-list", "list"),
            ("01-projects-02-cloning", "cloning"),
            ("01-projects-03-clone-error-url", "err-url"),
            ("01-projects-04-clone-error-exists", "err-exists"),
            ("01-projects-05-clone-error-git", "err-git"),
            ("01-projects-06-empty", "empty"),
            ("01-projects-07-folder-missing", "missing"),
            ("01-projects-08-loading", "loading"),
            ("01-projects-09-error", "error"),
        ],
    ),
    *_panel(
        FIRST,
        "chat",
        "",
        [
            ("02-chat-01-running", "running"),
            ("02-chat-02-permission-prompts", "permission"),
            ("02-chat-03-waiting-decision", "waiting"),
            ("02-chat-04-turn-ended", "ended"),
            ("02-chat-05-at-file-list", "mention"),
            ("02-chat-06-sessions", "sessions"),
            ("02-chat-07-mode-selector", "mode"),
            ("02-chat-08-bypass-confirm", "bypass"),
            ("02-chat-09-stopped", "stopped"),
            ("02-chat-10-sdk-error", "sdk-error"),
            ("02-chat-11-api-key-refusal", "refusal"),
        ],
    ),
    *_served(
        FIRST,
        "screen=chat",
        [
            ("02-chat-12-new-session", "chat-empty"),
            ("02-chat-13-loading", "chat-loading"),
            ("02-chat-14-error", "chat-error"),
        ],
    ),
    *_panel(
        FIRST,
        "files",
        "",
        [
            ("03-files-01-code", "code"),
            ("03-files-02-markdown-rendered", "markdown"),
            ("03-files-03-markdown-source", "source"),
            ("03-files-04-binary", "binary"),
            ("03-files-05-deleted", "deleted"),
            ("03-files-06-loading", "loading"),
            ("03-files-07-error", "error"),
        ],
    ),
    *_panel(
        FIRST,
        "commits",
        "",
        [
            ("04-commits-01-history-commit", "commit"),
            ("04-commits-02-working-tree", "worktree"),
            ("04-commits-03-empty", "empty"),
            ("04-commits-04-loading", "loading"),
            ("04-commits-05-error", "error"),
        ],
    ),
    *_panel(
        FIRST,
        "terminal",
        "",
        [
            ("05-terminal-01-terminals", "running"),
            ("05-terminal-02-exited", "exited"),
            ("05-terminal-03-empty", "empty"),
            ("05-terminal-04-loading", "loading"),
            ("05-terminal-05-error", "error"),
        ],
    ),
    *_panel(
        FIRST,
        "documents",
        "",
        [
            ("06-documents-01-groups-document", "doc"),
            ("06-documents-02-by-phase", "phase"),
            ("06-documents-03-search", "search"),
            ("06-documents-04-empty", "empty"),
            ("06-documents-05-loading", "loading"),
            ("06-documents-06-error", "error"),
        ],
    ),
    *_panel(
        FIRST,
        "decisions",
        "",
        [
            ("07-decisions-02-record-form", "form"),
            ("07-decisions-03-history", "history"),
            ("07-decisions-04-empty", "empty"),
            ("07-decisions-05-loading", "loading"),
            ("07-decisions-06-error", "error"),
        ],
    ),
    *_panel(
        FIRST,
        "roadmap",
        "",
        [
            ("08-roadmap-01-phases", "roadmap"),
            ("08-roadmap-02-empty", "empty"),
            ("08-roadmap-03-loading", "loading"),
            ("08-roadmap-04-error", "error"),
        ],
    ),
    *_panel(
        FIRST,
        "run",
        "",
        [
            ("09-run-01-active", "active"),
            ("09-run-02-finished", "done"),
            ("09-run-03-empty", "empty"),
            ("09-run-04-loading", "loading"),
            ("09-run-05-error", "error"),
        ],
    ),
    Screen(FIRST, "10-docked-01-chat-right", "layout=right-chat"),
    Screen(FIRST, "10-docked-02-terminal-bottom", "layout=bottom-term"),
    Screen(FIRST, "10-docked-03-left-right-bottom", "layout=full"),
    Screen(FIRST, "10-docked-04-dock-menu", "layout=menu"),
    Screen(FIRST, "10-docked-05-drag-to-edge", "layout=drag"),
    Screen(FIRST, "11-window-01-bypass-header", "screen=chat&view=running&mode=bypass", state="open"),
    Screen(FIRST, "11-window-02-update-notice-open", "screen=files&view=code&update=open", state="open"),
    Screen(FIRST, "11-window-03-reconnecting", "screen=chat&view=running&conn=lost", state="open"),
    Screen(FIRST, "11-window-04-server-gone", "screen=chat&view=running&conn=gone", state="open"),
    *_panel(
        SECOND,
        "pipeline",
        _V018,
        [
            ("01-pipeline-01-not-installed", "not-installed"),
            ("01-pipeline-02-installed", "installed"),
            ("01-pipeline-03-update-available", "update"),
            ("01-pipeline-04-not-on-trial-branch", "blocked"),
            ("01-pipeline-05-plan", "plan"),
            ("01-pipeline-06-plan-diff-open", "plan-diff"),
            ("01-pipeline-07-plan-outgrown", "outgrown"),
            ("01-pipeline-08-after-install", "done"),
            ("01-pipeline-09-onboarding-v1_1", "onboard"),
            ("01-pipeline-10-loading", "loading"),
            ("01-pipeline-11-error", "error"),
        ],
    ),
    *_panel(
        SECOND,
        "spec",
        _V018,
        [
            ("02-spec-01-start", "start"),
            ("02-spec-02-start-chat-busy", "start-busy"),
            ("02-spec-03-run-running", "running"),
            ("02-spec-04-held-open-points", "held-points"),
            ("02-spec-05-held-comparison", "held-comparison"),
            ("02-spec-06-held-decision-table", "held-table"),
            ("02-spec-07-ended-design-options", "ended-options"),
            ("02-spec-08-ended-spec-from-concept", "ended-concept"),
            ("02-spec-09-empty-no-run", "empty"),
            ("02-spec-10-empty-no-pipeline", "no-pipeline"),
            ("02-spec-11-loading", "loading"),
            ("02-spec-12-error", "error"),
        ],
    ),
    Screen(SECOND, "03-decisions-01-open-queue-recommended", "screen=decisions&view=queue" + _V018),
    Screen(SECOND, "03-decisions-02-open-queue-lower", "screen=decisions&view=queue" + _V018, scroll="D-035"),
    Screen(SECOND, "04-docked-01-pipeline-right", "layout=pipeline-right" + _V018),
    Screen(SECOND, "04-docked-02-pipeline-plan-right", "layout=pipeline-right-plan" + _V018),
    Screen(SECOND, "04-docked-03-spec-table-right", "layout=spec-right-table" + _V018),
    Screen(SECOND, "04-docked-04-spec-comparison-right", "layout=spec-right-comparison" + _V018),
    Screen(SECOND, "04-docked-05-spec-open-points-left", "layout=spec-left-points" + _V018),
    Screen(SECOND, "05-window-01-spec-reconnecting", "screen=spec&view=held-table&conn=lost" + _V018),
    Screen(SECOND, "05-window-02-pipeline-server-gone", "screen=pipeline&view=update&conn=gone" + _V018),
]

#: The chat's screens that keep their sample query, and the later phase that builds what each shows besides
#: what the page shows from the server.
CHAT_LATER: dict[str, str] = {
    "02-chat-01-running": "v0.11: the todo list, Stop, the turn's time and a running call's output",
    "02-chat-02-permission-prompts": "v0.11: the todo list and Stop",
    "02-chat-03-waiting-decision": "v0.15: the decision the turn waits for; v0.11: the todo list and Stop",
    "02-chat-04-turn-ended": "v0.11: each turn's usage; v0.15: Record decision",
    "02-chat-05-at-file-list": "v0.11: the @ file list",
    "02-chat-06-sessions": "v0.11: the session list",
    "02-chat-07-mode-selector": "v0.11: the turn's usage and the session's title",
    "02-chat-08-bypass-confirm": "v0.11: the turn's usage and the session's title",
    "02-chat-09-stopped": "v0.11: Stop and the stopped turn",
    "02-chat-10-sdk-error": "v0.11: the turn's usage and a call's time",
    "02-chat-11-api-key-refusal": "v0.11: the turn's usage and the session's title",
}

#: The server's state of each chat screen v0.7 builds (PRAX-026; tests/design/states.py): the mocks'
#: conversation played by the fake Agent SDK client and answered by the page. Measured against the
#: screenshots on 2026-12-10, the server's page differed by 4.21 (01), 5.37 (02), 5.99 (04), 5.35 (07) and
#: 3.47 (08) percent in the dark theme, above the sample's baselines, by what `CHAT_LATER` names; each screen
#: moves to its state when that phase is built.
CHAT_STATES: dict[str, str] = {
    "02-chat-01-running": "chat-running",
    "02-chat-02-permission-prompts": "chat-permission",
    "02-chat-04-turn-ended": "chat-ended",
    "02-chat-07-mode-selector": "chat-mode",
    "02-chat-08-bypass-confirm": "chat-bypass",
}

NOT_COMPARED: dict[str, str] = {
    f"{FIRST}/07-decisions-01-open-queue": (
        "superseded by the second handoff's 03-decisions-01-open-queue-recommended "
        "(the recommended tag and the decision table's rows)"
    ),
    f"{FIRST}/12-design-tokens": (
        "the token sheet, not a screen of the page; tokens.css is checked to equal it"
    ),
}
