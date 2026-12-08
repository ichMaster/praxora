"""The page renders every screen and state without an error, and loads nothing but its server's own files.

The panels come from index.html's script tags and each panel's states from the page itself
(`PX.panels[id].states`), so a state added to a panel is tested without changing this file. From v0.5 the
server serves the page (`open_page`), and the query still picks the sample states of the panels not yet
connected.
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
]


def problems(loaded) -> list[str]:
    return loaded.errors + [f"request outside the server: {u}" for u in loaded.outside_requests]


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


@pytest.mark.browser_context_args(bypass_csp=True)
def test_the_request_check_catches_a_websocket(open_page, page):
    """The harness itself: a socket the page opens is reported like any request (code review v0.2 #2). The
    CSP would refuse the socket before it opens, so this test's browser does not apply it."""
    page.add_init_script("window.addEventListener('load', () => { new WebSocket('ws://127.0.0.1:9/'); });")
    with page.expect_websocket():
        loaded = open_page("screen=chat&view=running")
    assert "ws://127.0.0.1:9/" in loaded.outside_requests


def test_an_error_after_load_is_collected(open_page, page):
    """The harness itself: `open_page` returns once the page has settled, so an error thrown when a request
    of the page is answered after the load is collected too (code review v0.2 #5)."""
    page.add_init_script(
        "window.addEventListener('load', () => { fetch('/app.js', { cache: 'no-store' })"
        ".then((r) => r.text()).then(() => { throw new Error('late, after its answer'); }); });"
    )
    loaded = open_page("screen=chat&view=running")
    assert any("late, after its answer" in e for e in loaded.errors), loaded.errors


@pytest.mark.browser_context_args(bypass_csp=True)
def test_only_the_servers_own_requests_and_sockets_are_inside(open_page, page, live_server):
    """The page's own files, its requests to the server and a socket to the server are inside; a request or
    a socket to any other origin, another port of the same host included, is outside (v0.2 Architecture
    impact). The CSP would refuse the outside ones before they leave, so this test's browser does not apply
    it."""
    own_ws = f"ws://127.0.0.1:{live_server.port}/ws/none"
    sockets: list[str] = []
    page.on("websocket", lambda ws: sockets.append(ws.url))
    page.add_init_script(
        "window.addEventListener('load', () => {"
        f" new WebSocket({own_ws!r}); new WebSocket('ws://127.0.0.1:9/');"
        " fetch('http://localhost:9/elsewhere').catch(() => {}); });"
    )
    seen: list[str] = []
    page.on("request", lambda req: seen.append(req.url))
    loaded = open_page("screen=chat&view=running")
    for _ in range(50):
        if len(sockets) >= 2:
            break
        page.wait_for_timeout(100)
    assert sorted(loaded.outside_requests) == ["http://localhost:9/elsewhere", "ws://127.0.0.1:9/"]
    assert own_ws in sockets
    own = [u for u in seen if u.startswith(live_server.url)]
    assert any(u.endswith("/app.js") for u in own) and any(u.endswith("/api/settings") for u in own)
