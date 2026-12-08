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
from tests.design.screens import DESIGN, FIRST, HANDOFFS, NOT_COMPARED, SCREENS, THEMES, shot_path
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
    # The other chat screens keep their sample query until the phase that builds what they show.
    for screen in screens:
        if screen.shot not in CHAT_SERVED:
            assert screen.state == "" and "view" in parse_qs(screen.query), screen.shot


def test_the_report_renders_the_served_page(design_state, page):
    """The report serves the page as the tests do and puts it in each state with the same code: the page
    shows the same text in each."""
    from tests.design import report

    def text() -> str:
        return " ".join(page.locator("#app").inner_text().split())

    screens = {name: next(s for s in SCREENS if s.state == name) for name in states.STATES}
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
