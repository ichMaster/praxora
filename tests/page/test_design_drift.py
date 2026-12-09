"""How far the page has drifted from the design handoff's screenshots (TESTING.md §The design checks).

Every screen of `tests/design/screens.py` is rendered in both themes and compared with its screenshot; its
drift (the percentage of pixels that differ) must stay within `tolerance` of its baseline in
`tests/design/drift.json`.
Above it, the page moved away from the design: fix the page, or have the owner decide to raise the baseline.
Below it, the page came closer: lower the baseline, so it cannot drift back. Both go through the report:
`uv run python -m tests.design.report`.

The project list's screens and the window's are rendered from the server in their handoff states
(`design_state`, `tests/design/states.py`), as the report renders them.
"""

from __future__ import annotations

import json
import re
import urllib.request
from urllib.parse import parse_qs, urlparse

import pytest
from playwright.sync_api import expect

from tests.design import states
from tests.design.drift import load_baselines, measure
from tests.design.screens import (
    CHAT_LATER,
    CHAT_STATES,
    DESIGN,
    FIRST,
    HANDOFFS,
    NOT_COMPARED,
    SCREENS,
    THEMES,
    shot_path,
)
from tests.page.conftest import InFlight

BASELINES = load_baselines()
DECISION = re.compile(r"^D-\d{3,}$")


# ── the map and the baselines, without a browser ─────────────────────────────────────────────────────


def test_every_screenshot_is_mapped():
    mapped = {(s.handoff, s.shot) for s in SCREENS}
    assert len(mapped) == len(SCREENS), "a screenshot is mapped twice"
    for handoff in HANDOFFS:
        for theme in THEMES:
            folder = shot_path(handoff, theme, "x").parent
            shots = {p.stem for p in folder.glob("*.png")}
            assert shots, folder
            listed = {s for h, s in mapped if h == handoff} | {
                k.split("/", 1)[1] for k in NOT_COMPARED if k.startswith(handoff + "/")
            }
            assert shots == listed, (
                f"{folder.relative_to(DESIGN)}: unmapped {shots - listed}, missing {listed - shots}"
            )


def test_every_compared_screen_has_a_baseline_and_no_other():
    keys = {s.key(t) for s in SCREENS for t in THEMES}
    assert set(BASELINES["screens"]) == keys


def test_a_baseline_is_raised_only_by_a_recorded_decision():
    for key, b in BASELINES["screens"].items():
        raises = BASELINES["raised"].get(key, [])
        for r in raises:
            assert DECISION.match(r["decision"]), f"{key}: {r}"
        ceiling = max([b["recorded"], *(r["to"] for r in raises)])
        assert b["baseline"] <= ceiling, f"{key}: baseline {b['baseline']} above {ceiling} without a decision"


# ── the drift, in the browser ────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("theme", THEMES)
@pytest.mark.parametrize("handoff", HANDOFFS)
def test_the_page_stays_within_its_drift_baseline(design_state, page, handoff, theme):
    blank = page.context.new_page()
    tolerance = BASELINES["tolerance"]
    failures = []
    for screen in (s for s in SCREENS if s.handoff == handoff):
        loaded = []
        got = measure(
            page,
            blank,
            screen,
            theme,
            lambda q, seen=loaded, state=screen.state: seen.append(design_state.load(state, q)),
            BASELINES["threshold"],
        )
        state = states.STATES.get(screen.state)
        loaded_problems = [
            p
            for x in loaded
            for p in x.errors + x.outside_requests
            if not (state and state.expected(p))
        ]
        got = got.percent
        base = BASELINES["screens"][screen.key(theme)]["baseline"]
        if loaded_problems:
            failures.append(f"{screen.key(theme)}: {loaded_problems}")
        if got > base + tolerance:
            failures.append(f"{screen.key(theme)}: drift {got}% is above its baseline {base}% (+{tolerance})")
        elif got < base - tolerance:
            failures.append(
                f"{screen.key(theme)}: drift {got}% is below its baseline {base}%: lower the baseline"
            )
    assert not failures, "\n".join(
        [
            *failures,
            "See them with `uv run python -m tests.design.report`; it also lowers a baseline (--lower).",
        ]
    )


# ── the screens the server drives (PRAX-020) ─────────────────────────────────────────────────────────


def get(live, path: str) -> dict:
    req = urllib.request.Request(live.url + path, headers=live.auth())
    with urllib.request.urlopen(req, timeout=5) as res:
        return json.loads(res.read())


def test_the_projects_screens_take_their_state_from_the_server(design_state, page):
    screens = [s for s in SCREENS if s.handoff == FIRST and s.shot.startswith("01-projects-")]
    assert len(screens) == 9
    for screen in screens:
        assert screen.state in states.STATES, screen.shot
        assert "view" not in parse_qs(screen.query), f"{screen.shot}: a sample state from the query"
    asked: list[tuple[str, str]] = []
    page.on("request", lambda r: asked.append((r.method, urlparse(r.url).path)))
    for screen in screens:
        asked.clear()
        design_state.load(screen.state, screen.url_query("dark"))
        assert page.evaluate("() => PX.sampled('projects')") is False, screen.shot
        assert ("GET", "/api/projects") in asked, screen.shot
        host = page.locator('.px-panel-host[data-panel="projects"]')
        assert host.get_attribute("data-view") == screen.state, screen.shot
    # The list is the server's: the mocks' repositories as git reports them, in the server's order, in the
    # mocks' projects folder.
    design_state.load("list", "screen=projects")
    names = page.locator(".px-projects-name").all_inner_texts()
    assert names == sorted(name for name, _ in states.PROJECTS)
    branches = [b.strip() for b in page.locator(".px-projects-branch").all_inner_texts()]
    assert branches == [b or "detached HEAD" for _, b in sorted(states.PROJECTS)]
    expect(page.locator(".px-projects-head")).to_contain_text("Git repositories in ~/Projects.")


def test_the_window_screens_take_the_project_from_the_server(design_state, page, live_server):
    screens = [s for s in SCREENS if s.handoff == FIRST and s.shot.startswith("11-window-")]
    assert len(screens) == 4
    for screen in screens:
        assert screen.state == "open", screen.shot
        design_state.load(screen.state, screen.url_query("dark"))
        served = get(live_server, "/api/project")
        assert served["name"] == "stoa" and served["branch"] == "main"
        shown = page.evaluate("() => PX.state.project")
        assert shown == {k: served[k] for k in ("name", "root", "branch", "head")}, screen.shot
        expect(page.locator(".px-header-name")).to_have_text(served["name"])
        expect(page.locator(".px-header-branch")).to_have_text(served["branch"])
        # The panel not yet connected keeps the sample state the query names.
        query = parse_qs(screen.query)
        panel, view = query["screen"][0], query["view"][0]
        assert panel in ("chat", "files"), screen.shot
        assert page.evaluate("(id) => PX.sampled(id)", panel) is True
        main = page.locator(".px-main .px-panel-host")
        assert (main.get_attribute("data-panel"), main.get_attribute("data-view")) == (panel, view)


# ── the chat's screens the server drives (PRAX-023) ──────────────────────────────────────────────────

#: The chat's handoff screens v0.6 builds, and the view each shows.
CHAT_SERVED = {
    "02-chat-12-new-session": "empty",
    "02-chat-13-loading": "loading",
    "02-chat-14-error": "error",
}


def test_the_chat_screens_take_their_state_from_the_server(design_state, page, live_server):
    screens = [s for s in SCREENS if s.handoff == FIRST and s.shot.startswith("02-chat-")]
    assert len(screens) == 14
    served = {s.shot: s for s in screens if s.state}
    assert set(served) == set(CHAT_SERVED)
    sockets: list[str] = []
    page.on("websocket", lambda ws: sockets.append(ws.url))
    for shot, screen in served.items():
        assert screen.state.startswith("chat-"), shot
        assert "view" not in parse_qs(screen.query), f"{shot}: a sample state from the query"
        sockets.clear()
        design_state.load(screen.state, screen.url_query("dark"))
        assert page.evaluate("() => PX.sampled('chat')") is False, shot
        host = page.locator('.px-main .px-panel-host[data-panel="chat"]')
        assert host.get_attribute("data-view") == CHAT_SERVED[shot], shot
        assert sockets == [f"ws://127.0.0.1:{live_server.port}/ws/chat"], shot
        # The open project is the server's: the mocks' stoa on main.
        expect(page.locator(".px-header-name")).to_have_text("stoa")
        expect(page.locator(".px-header-branch")).to_have_text("main")
    # A new session works in the project the server has open, in the mocks' projects folder.
    design_state.load("chat-empty", "screen=chat")
    expect(page.locator(".px-chat-empty-body")).to_contain_text("working in ~/Projects/stoa on main")
    # The Error screen's reason is the server's: the session could not start (the fake's `no_cli`).
    design_state.load("chat-error", "screen=chat")
    expect(page.locator(".px-error-reason")).to_have_text(
        "The Agent SDK failed: Claude Code could not start: the claude executable was not found on PATH."
    )
    # The other chat screens keep their sample query until the phase that builds what they show, which the map
    # names.
    for screen in screens:
        if screen.shot not in CHAT_SERVED:
            assert screen.state == "" and "view" in parse_qs(screen.query), screen.shot
            assert re.match(r"^v\d+\.\d+: ", CHAT_LATER.get(screen.shot, "")), screen.shot
    assert set(CHAT_LATER) == {s.shot for s in screens} - set(CHAT_SERVED)
    # The screens v0.7 builds (PRAX-026) each have their state from the server: the mocks' conversation, its
    # tool cards, prompts and permission mode, played by the fake client and answered by the page.
    assert set(CHAT_STATES) == {
        "02-chat-01-running", "02-chat-02-permission-prompts", "02-chat-04-turn-ended",
        "02-chat-07-mode-selector", "02-chat-08-bypass-confirm",
    }
    assert set(CHAT_STATES.values()) <= set(states.STATES)
    host = page.locator('.px-main .px-panel-host[data-panel="chat"]')
    cards = host.locator(".px-chat-tool-head")
    agents = host.locator(".px-chat-agent")
    for shot, name in CHAT_STATES.items():
        sockets.clear()
        loaded = design_state.load(name, "screen=chat&theme=dark")
        assert page.evaluate("() => PX.sampled('chat')") is False, shot
        assert sockets == [f"ws://127.0.0.1:{live_server.port}/ws/chat"], shot
        assert not loaded.errors and not loaded.outside_requests, shot
        expect(host.locator(".px-chat-you .px-chat-bubble").first).to_have_text(states.FIRST_ASK)
        # The first turn: Read, Grep and the Edit the page allowed, whose diff stays open.
        expect(cards.nth(0)).to_contain_text("Readapp/server/files.py")
        expect(cards.nth(1)).to_contain_text("Grepdef list_tree|list_tree\\(")
        edit = host.locator(".px-chat-tool").nth(2)
        expect(edit.locator(".px-chat-answer")).to_have_text("Allowed by you, once")
        expect(edit.locator(".px-chat-stat")).to_have_text("+7 −2")
        expect(edit.locator(".px-chat-dl.is-add")).to_have_count(7)
    # Running: the Bash call allowed with the rule kept for this session, runs; each subagent's calls are in
    # its Agent card, the last of the first still running, with its line.
    design_state.load("chat-running", "screen=chat")
    expect(host).to_have_attribute("data-view", "running")
    bash = host.locator('.px-chat-tool[data-tool="toolu_tests"]')
    expect(bash.locator(".px-chat-answer")).to_have_text(
        "Allowed by you · rule Bash(uv run pytest:*) kept for this session"
    )
    expect(bash.locator(".px-spin")).to_have_count(1)
    expect(agents.locator(".px-chat-agent-calls")).to_have_text(["3 calls", "2 calls"])
    expect(agents.nth(0).locator(".px-chat-agent-say")).to_contain_text("Reading the issue to compare")
    expect(host.locator(".px-chat-status-run")).to_have_text("Turn running")
    # Permission prompts: the Bash call's and the second subagent's Edit, which keeps its card open.
    design_state.load("chat-permission", "screen=chat")
    expect(host.locator(".px-chat-status-wait")).to_have_text("Waiting for you · 2 prompts")
    expect(host.locator(".px-chat-tool.is-waiting .px-chat-perm-ask")).to_have_text(
        ["Allow this command?", "Allow this edit?"]
    )
    expect(agents.nth(1).locator(".px-chat-tool.is-waiting")).to_have_count(1)
    expect(agents.nth(0).locator(".px-chat-agent-head")).to_have_attribute("aria-expanded", "false")
    # Turn ended: both subagents done, their cards closed; the Write and the closing reply.
    design_state.load("chat-ended", "screen=chat")
    for i in range(2):
        expect(agents.nth(i).locator(".px-chat-agent-head")).to_have_attribute("aria-expanded", "false")
    expect(host.locator(".px-chat-tool-head").last).to_contain_text("Writespecification/reports/v0.7-files-execution.md")
    expect(host.locator(".px-chat-reply-body").last).to_contain_text("that is worth recording.")
    # The mode menu over the first turn, and the confirmation of Bypass permissions over it.
    design_state.load("chat-mode", "screen=chat")
    expect(host.locator(".px-chat-modemenu .px-chat-menu-name")).to_have_text(
        ["Default", "Accept edits", "Plan", "Bypass permissions"]
    )
    expect(host.locator(".px-chat-modemenu .is-current")).to_contain_text("Default")
    design_state.load("chat-bypass", "screen=chat")
    expect(page.get_by_role("dialog", name="Switch to Bypass permissions?")).to_be_visible()
    expect(host.locator(".px-chat-modemenu")).to_be_visible()


def test_the_report_renders_the_served_page(design_state, page):
    """The report serves the page as the tests do and puts it in each state with the same code: the page
    shows the same text in each."""
    from tests.design import report

    def text() -> str:
        return " ".join(page.locator("#app").inner_text().split())

    # Each state a screen is compared in; the chat's v0.7 states wait for their screens (CHAT_STATES).
    mapped = {name for name in states.STATES if name not in CHAT_STATES.values()}
    screens = {name: next(s for s in SCREENS if s.state == name) for name in mapped}
    by_test = {}
    for name, screen in screens.items():
        design_state.load(name, screen.url_query("dark"))
        by_test[name] = text()
    with report.served() as server:
        assert server.projects_dir.parent == server.home
        inflight = InFlight(page)
        for name, screen in screens.items():
            report.goto(page, inflight, server, screen, screen.url_query("dark"))
            assert text() == by_test[name], name


def test_the_drift_check_catches_a_taller_header(open_page, page):
    """The check itself: a header 4px taller than the handoff's moves a screen above its baseline."""
    screen = next(s for s in SCREENS if s.shot == "03-files-01-code")
    base = BASELINES["screens"][screen.key("dark")]["baseline"]
    page.add_init_script(
        "document.addEventListener('DOMContentLoaded', () => document.head.append(Object.assign("
        "document.createElement('style'), { textContent: '.px-header { height: 44px; }' })));"
    )
    got = measure(page, page.context.new_page(), screen, "dark", open_page, BASELINES["threshold"]).percent
    assert got > base + BASELINES["tolerance"]
