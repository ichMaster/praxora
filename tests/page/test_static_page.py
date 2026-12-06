"""The static page of v0.1 renders every screen and state without an error, and loads nothing remote.

The panels come from index.html's script tags and each panel's states from the page itself
(`PX.panels[id].states`), so a state added to a panel is tested without changing this file.
"""

from __future__ import annotations

import re

import pytest

from tests.page.conftest import WEB

PANELS = re.findall(r'<script src="panels/(\w+)\.js">', (WEB / "index.html").read_text())

LAYOUTS = {
    "one": ["chat"],
    "right-chat": ["files", "chat"],
    "bottom-term": ["chat", "terminal"],
    "full": ["chat", "commits", "files", "terminal"],
    "menu": ["chat", "terminal"],
    "drag": ["chat"],
    "pipeline-right": ["chat", "pipeline"],
    "pipeline-right-plan": ["chat", "pipeline"],
    "spec-right-table": ["chat", "spec"],
    "spec-right-comparison": ["documents", "spec"],
    "spec-left-points": ["chat", "spec"],
}

WINDOW = [
    "theme=dark",
    "theme=light",
    "theme=system",
    "conn=lost",
    "conn=gone",
    "mode=accept",
    "mode=plan",
    "mode=bypass",
    "update=none",
    "update=open",
    "head=trial",
    "head=v018",
    "head=detached",
    "thememenu=1",
    "index=1",
]


def problems(loaded) -> list[str]:
    return loaded.errors + [f"request outside app/web/: {u}" for u in loaded.outside_requests]


def test_index_lists_every_panel():
    assert PANELS == [
        "projects",
        "chat",
        "files",
        "commits",
        "terminal",
        "documents",
        "decisions",
        "roadmap",
        "run",
        "pipeline",
        "spec",
    ]


@pytest.mark.parametrize("panel", PANELS)
def test_every_state_renders(open_page, panel):
    first = open_page(f"screen={panel}")
    states = first.page.evaluate("(id) => PX.panels[id].states.map((s) => s[0])", panel)
    assert states, f"{panel} declares no states"
    failures = {}
    for view in states:
        loaded = open_page(f"screen={panel}&view={view}")
        found = problems(loaded)
        host = loaded.page.locator(f'.px-panel-host[data-panel="{panel}"][data-view="{view}"]')
        if host.count() != 1:
            found.append(f"{host.count()} panel hosts for {panel}/{view}, expected 1")
        if found:
            failures[view] = found
    assert not failures, failures


@pytest.mark.parametrize("layout", LAYOUTS)
def test_docked_layouts_render(open_page, layout):
    loaded = open_page(f"layout={layout}")
    assert not problems(loaded)
    shown = loaded.page.eval_on_selector_all(".px-panel-host", "els => els.map((e) => e.dataset.panel)")
    assert sorted(shown) == sorted(LAYOUTS[layout])


@pytest.mark.parametrize("switch", WINDOW)
def test_window_switches_render(open_page, switch):
    loaded = open_page(f"screen=chat&view=running&{switch}")
    assert not problems(loaded)
    assert loaded.page.locator('.px-panel-host[data-panel="chat"]').count() == 1


@pytest.mark.parametrize("theme", ["dark", "light"])
def test_theme_sets_the_document_theme(open_page, theme):
    loaded = open_page(f"theme={theme}")
    assert loaded.page.get_attribute("html", "data-theme") == theme


def test_the_error_check_catches_a_thrown_error(open_page, page):
    """The harness itself: an error thrown in the page is reported, so a clean result means something."""
    page.add_init_script("window.addEventListener('load', () => { throw new Error('planted'); });")
    loaded = open_page("screen=chat&view=running")
    assert any("planted" in e for e in loaded.errors)


def test_the_request_check_catches_a_websocket(open_page, page):
    """The harness itself: a socket the page opens is reported like any request (code review v0.2 #2)."""
    page.add_init_script("window.addEventListener('load', () => { new WebSocket('ws://127.0.0.1:9/'); });")
    with page.expect_websocket():
        loaded = open_page("screen=chat&view=running")
    assert "ws://127.0.0.1:9/" in loaded.outside_requests
