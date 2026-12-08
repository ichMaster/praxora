"""The page's shell from the server (v0.5): the token, the safe `h()`, the CSP, the repaint, the window's
controls and the connection states (UX.md §States; code review v0.1, findings 1-3)."""

from __future__ import annotations

import json
import re
import urllib.request

import pytest
from playwright.sync_api import Page, expect

from tests import hostile
from tests.page.conftest import WEB, InFlight, visit

# The elements that get a pointer or drag listener are marked as the page adds it, so the keyboard check
# finds every control the shell made, whatever its tag.
MARK_LISTENERS = """
(() => {
  const marked = (window.__pxListens = new WeakSet());
  const add = EventTarget.prototype.addEventListener;
  EventTarget.prototype.addEventListener = function (type, fn, opts) {
    const pointer = ['click', 'mousedown', 'contextmenu', 'dragstart'].includes(type);
    if (this instanceof Element && pointer) marked.add(this);
    return add.call(this, type, fn, opts);
  };
})();
"""

# Each shell element with a listener, outside the panels and outside the click-away layers, that the
# keyboard cannot reach or that has no name.
UNREACHABLE = """
() => [...document.querySelectorAll('#app *')]
  .filter((el) => window.__pxListens.has(el))
  .filter((el) => !el.closest('.px-panel-host') && !el.closest('.px-menu-catcher, .px-drop'))
  .map((el) => {
    const named = (el.getAttribute('aria-label') || '').trim() || el.getAttribute('aria-labelledby')
      || (el.textContent || '').trim();
    const reachable = el.tabIndex >= 0 && !el.disabled;
    return reachable && named ? null : el.className + (reachable ? ' (no name)' : ' (not reachable)');
  })
  .filter(Boolean)
"""


def get_settings(live) -> dict:
    req = urllib.request.Request(f"{live.url}/api/settings", headers=live.auth())
    with urllib.request.urlopen(req, timeout=5) as res:
        return json.loads(res.read())


def throws(page: Page, script: str) -> str | None:
    """The message of the error `script` throws in the page, or None."""
    return page.evaluate(f"() => {{ try {{ {script}; return null; }} catch (e) {{ return e.message; }} }}")


# ── the token ────────────────────────────────────────────────────────────────────────────────────────


def test_the_page_sends_the_token_from_the_fragment(open_page, page, live_server):
    sent: list[tuple[str, str | None]] = []
    page.on("request", lambda r: sent.append((r.url, r.headers.get("authorization"))))
    loaded = open_page("screen=chat&view=ended")
    assert not loaded.errors
    api = [(u, a) for u, a in sent if "/api/" in u]
    assert api and all(a == f"Bearer {live_server.token}" for _, a in api)
    assert not [u for u, _ in sent if live_server.token in u], "the token went into a URL"
    assert "#" not in page.url and live_server.token not in page.url
    assert page.evaluate("() => sessionStorage.getItem('praxora-token')") == live_server.token
    # A reload of the tab has no fragment: the page takes the token from the tab's storage.
    sent.clear()
    with page.expect_request(lambda r: "/api/settings" in r.url) as asked:
        page.reload()
    assert asked.value.headers.get("authorization") == f"Bearer {live_server.token}"
    assert not [u for u, _ in sent if live_server.token in u]


def test_a_page_with_another_launchs_token_shows_server_gone(page, live_server):
    """A server that does not know the tab's token answers 401: a new launch, so this tab's server is gone."""
    visit(page, live_server.url, "not-this-launchs-token", "screen=chat&view=ended", InFlight(page))
    expect(page.locator(".px-gone")).to_contain_text("Praxora is no longer running")
    expect(page.locator(".px-gone")).to_contain_text("started again")


# ── h() ──────────────────────────────────────────────────────────────────────────────────────────────


def test_h_refuses_a_string_handler(open_page, page):
    open_page("screen=chat&view=ended")
    strings = ["{ onClick: 'alert(1)' }", "{ onclick: 'alert(1)' }", "{ ONCLICK: 'x' }", "{ on: { a: 'x' } }"]
    for props in strings:
        assert "function" in (throws(page, f"PX.h('button', {props})") or ""), props
    assert throws(page, "PX.h('button', { onClick: () => 1, on: { keydown: () => 2 } })") is None
    inline = page.evaluate(
        "() => [...document.querySelectorAll('*')].flatMap((el) => [...el.attributes]"
        ".filter((a) => a.name.startsWith('on')).map((a) => el.tagName + ' ' + a.name))"
    )
    assert inline == []


def test_h_refuses_an_unsafe_url(open_page, page):
    open_page("screen=chat&view=ended")
    unsafe = [
        "javascript:alert(1)",
        "JavaScript:alert(1)",
        " java\tscript:alert(1)",
        "\x01javascript:alert(1)",
        "data:text/html,<script>alert(1)</script>",
        "vbscript:msgbox(1)",
        "blob:http://127.0.0.1/x",
        "file:///etc/passwd",
    ]
    for tag, attr in [("a", "href"), ("img", "src"), ("iframe", "src"), ("form", "action"), ("a", "HREF")]:
        for url in unsafe:
            message = throws(page, f"PX.h({tag!r}, {{ {attr}: {json.dumps(url)} }})")
            assert message and "refuses" in message, (tag, attr, url)
    safe = [
        "https://example.org/a",
        "http://127.0.0.1/x",
        "vscode://file/a.py",
        "mailto:a@b.org",
        "relative/path",
        "/api/x",
        "#section",
        "?q=1",
        "./a:b",
    ]
    for url in safe:
        assert throws(page, f"PX.h('a', {{ href: {json.dumps(url)} }})") is None, url


def test_h_never_sets_srcdoc(open_page, page):
    open_page("screen=chat&view=ended")
    for key in ["srcdoc", "srcDoc", "SRCDOC"]:
        assert "srcdoc" in (throws(page, f"PX.h('iframe', {{ {key}: '<script>alert(1)</script>' }})") or "")
    assert page.evaluate("() => document.querySelectorAll('[srcdoc]').length") == 0


# ── the CSP ──────────────────────────────────────────────────────────────────────────────────────────


def test_the_page_runs_under_the_csp(open_page, page, live_server):
    html = (WEB / "index.html").read_text()
    assert not re.search(r"<script(?![^>]*\bsrc=)[^>]*>", html), "an inline script in index.html"
    assert not re.search(r"\son[a-z]+\s*=", html), "an inline handler in index.html"
    page.add_init_script(
        "window.__violations = []; document.addEventListener('securitypolicyviolation',"
        " (e) => window.__violations.push(e.violatedDirective + ' ' + e.blockedURI));"
    )
    response = page.goto(f"{live_server.url}/?screen=chat&view=ended#{live_server.token}")
    assert "script-src 'self'" in response.headers["content-security-policy"]
    page.wait_for_selector(".px-window")
    for query in ["layout=full", "screen=projects", "thememenu=1&update=open", "layout=menu"]:
        loaded = open_page(query)
        assert not loaded.errors, (query, loaded.errors)
        assert page.evaluate("() => window.__violations") == [], query
    # An inline script put into the page does not run, and the browser reports it.
    page.evaluate(
        "() => { const s = document.createElement('script'); s.textContent = 'window.__ran = true;';"
        " document.body.append(s); }"
    )
    page.wait_for_function("() => window.__violations.length > 0")
    assert page.evaluate("() => window.__ran") is None
    assert any(v.startswith("script-src") for v in page.evaluate("() => window.__violations"))


# ── the repaint ──────────────────────────────────────────────────────────────────────────────────────


def test_typed_text_focus_and_scroll_survive_a_repaint(open_page, page):
    page.set_viewport_size({"width": 1440, "height": 900})
    open_page("layout=right-chat")
    box = page.locator(".px-dock-right .px-chat-textarea")
    box.click()
    box.fill("a line the owner is writing")
    page.evaluate("() => document.querySelector('.px-dock-right .px-chat-textarea').setSelectionRange(2, 6)")
    page.evaluate("() => { document.querySelector('.px-dock-right .px-chat-convo').scrollTop = -120; }")
    scrolled = page.evaluate("() => document.querySelector('.px-dock-right .px-chat-convo').scrollTop")
    assert scrolled != 0  # the conversation scrolls from the bottom: up is negative

    def kept() -> dict:
        return page.evaluate(
            """() => {
              const box = document.querySelector('.px-dock-right .px-chat-textarea');
              return { text: box.value, start: box.selectionStart, end: box.selectionEnd,
                       focused: document.activeElement === box,
                       scroll: document.querySelector('.px-dock-right .px-chat-convo').scrollTop };
            }"""
        )

    want = {"text": "a line the owner is writing", "start": 2, "end": 6, "focused": True, "scroll": scrolled}
    same_box = "() => window.__box === document.querySelector('.px-dock-right .px-chat-textarea')"
    page.evaluate("() => { window.__box = document.querySelector('.px-dock-right .px-chat-textarea'); }")
    # A shell change elsewhere: the files panel's view, in the main area. The dock is not touched.
    page.evaluate("() => PX.go('files', 'error')")
    assert kept() == want
    assert page.evaluate(same_box)
    # The dock's own part built again for the same panel and view: new elements, the same text, focus and
    # scroll.
    page.evaluate("() => PX.rerender('dock-right')")
    assert not page.evaluate(same_box)
    assert kept() == want
    # A resize of the window, and of the dock, lays it out again and builds nothing again; the scroll
    # position follows the layout as the browser keeps it.
    page.evaluate("() => { window.__box = document.querySelector('.px-dock-right .px-chat-textarea'); }")
    page.set_viewport_size({"width": 1300, "height": 860})
    page.evaluate("() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)))")
    page.evaluate("() => PX.setSize('right', 500)")
    assert page.evaluate(same_box)
    after = kept()
    assert {k: after[k] for k in ("text", "start", "end", "focused")} == {
        k: want[k] for k in ("text", "start", "end", "focused")
    }
    assert after["scroll"] != 0


def test_a_shell_change_repaints_only_its_part(open_page, page):
    page.set_viewport_size({"width": 1440, "height": 900})
    open_page("layout=full")
    names = ["header", "rail", "dock-left", "dock-right", "dock-bottom", "main"]

    def keep() -> None:
        page.evaluate("(ns) => { window.__was = ns.map((n) => PX.partNode(n)); }", names)

    def rebuilt() -> list[str]:
        return page.evaluate("(ns) => ns.filter((n, i) => PX.partNode(n) !== window.__was[i])", names)

    keep()

    page.locator(".px-header .px-theme-btn").click()
    assert rebuilt() == ["header"]
    page.keyboard.press("Escape")
    keep()
    page.evaluate("() => PX.go('files', 'error')")
    assert rebuilt() == ["dock-right"]
    keep()
    page.evaluate("() => PX.go('commits', 'error')")
    assert rebuilt() == ["dock-left"]
    keep()
    page.evaluate("() => PX.go('chat', 'ended')")
    assert sorted(rebuilt()) == ["main", "rail"]  # the rail's running dot goes with the turn
    keep()
    page.locator(".px-resize-bottom").focus()
    page.keyboard.press("ArrowUp")
    assert rebuilt() == []
    assert page.evaluate("() => PX.state.sizes.bottom") == 260


# ── the window's controls ────────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "query",
    [
        "screen=chat&view=ended",
        "layout=menu",
        "thememenu=1",
        "layout=full",
        "conn=lost",
        "update=open",
        "screen=projects",
    ],
)
def test_every_window_control_is_reachable_and_named(open_page, page, query):
    page.add_init_script(MARK_LISTENERS)
    open_page(query)
    assert page.evaluate("() => [...document.querySelectorAll('#app *')].some((e) => __pxListens.has(e))")
    assert page.evaluate(UNREACHABLE) == []


# ── the connection ───────────────────────────────────────────────────────────────────────────────────


def test_an_unreachable_server_shows_reconnecting(open_page, page, live_server):
    page.add_init_script("window.PX = { RETRY_MS: [200], GONE_AFTER_MS: 60000 };")
    open_page("screen=chat&view=ended")
    expect(page.locator(".px-banner")).to_have_count(0)
    live_server.stop()
    page.locator(".px-header .px-theme-btn").click()
    page.locator('.px-theme-menu [data-theme="light"]').click()
    banner = page.locator(".px-banner")
    expect(banner).to_contain_text("Connection to Praxora lost — reconnecting (attempt")
    expect(page.locator(".px-header .px-conn")).to_contain_text("Reconnecting")
    # The last state stays on screen, and the choice applied at once.
    expect(page.locator('.px-main .px-panel-host[data-panel="chat"]')).to_have_count(1)
    assert page.get_attribute("html", "data-theme") == "light"
    assert page.locator(".px-gone").count() == 0
    # The server answers again: the page recovers by itself and sends the choice it could not send.
    live_server.start()
    expect(banner).to_have_count(0, timeout=10000)
    expect(page.locator(".px-header .px-conn")).to_have_count(0)
    page.wait_for_function("() => !PX.conn.unsent")
    for _ in range(50):
        if get_settings(live_server) == {"theme": "light"}:
            break
        page.wait_for_timeout(100)
    assert get_settings(live_server) == {"theme": "light"}


def test_a_stopped_server_shows_server_gone(open_page, page, live_server):
    page.add_init_script("window.PX = { HEARTBEAT_MS: 200, RETRY_MS: [200], GONE_AFTER_MS: 1000 };")
    open_page("screen=chat&view=ended")
    live_server.stop()
    # Nothing is clicked: the page notices by itself, reconnects for a while, then gives up.
    expect(page.locator(".px-banner")).to_be_visible(timeout=5000)
    gone = page.locator(".px-gone")
    expect(gone).to_contain_text("Praxora is no longer running", timeout=5000)
    expect(gone).to_contain_text("stoa")
    expect(page.locator(".px-banner")).to_have_count(0)
    # It stays gone: the page stops asking.
    asked: list[str] = []
    page.on("request", lambda r: asked.append(r.url))
    page.wait_for_timeout(700)
    assert asked == []


# ── the project window (PRAX-020) ────────────────────────────────────────────────────────────────────


def test_a_hostile_project_name_and_branch_are_shown_as_text(open_page, page, live_server, hostile_repo):
    dialogs: list[str] = []
    page.on("dialog", lambda d: (dialogs.append(d.message), d.dismiss()))
    loaded = open_page()
    page.get_by_role("button", name=f"Open {hostile.NAME}").click()
    expect(page.locator(".px-header-name")).to_have_text(hostile.NAME)
    expect(page.locator(".px-header-branch")).to_have_text(hostile.BRANCH)
    # The chat's new session names the branch too, as text.
    expect(page.locator(".px-chat-empty-body")).to_contain_text(hostile.BRANCH)
    made = "() => document.querySelectorAll('#app img, #app svg, #app script, #app iframe').length"
    assert page.evaluate(made) == 0
    page.wait_for_timeout(200)
    assert dialogs == []
    assert not loaded.errors and not loaded.outside_requests


# The sample data each of the four panels shows outside its empty state, which the open project never shows.
SAMPLES = {
    "Chat": "File tree: notice outside changes",
    "Files": "chat.py",
    "Commits": "a41f0c2",
    "Terminal": "app/web",
}


def test_the_four_panels_open_empty(open_page, page, live_server, projects_dir):
    projects_dir(repos=("stoa",))
    root = str(live_server.projects_dir / "stoa")
    loaded = open_page()
    page.get_by_role("button", name="Open stoa").click()
    expect(page.locator(".px-header-name")).to_have_text("stoa")
    main = page.locator(".px-main .px-panel-host")
    rail = page.locator(".px-rail")
    for label, sample in SAMPLES.items():
        rail.get_by_role("button", name=label, exact=True).click()
        expect(main).to_have_attribute("data-panel", label.lower())
        expect(main).to_have_attribute("data-view", "empty")
        assert sample not in main.inner_text(), (label, sample)
    # They name the open project, never the sample one.
    rail.get_by_role("button", name="Chat", exact=True).click()
    expect(main).to_contain_text(f"working in {root} on main")
    rail.get_by_role("button", name="Terminal", exact=True).click()
    expect(main).to_contain_text(f"A new terminal starts your shell in {root}.")
    rail.get_by_role("button", name="Files", exact=True).click()
    expect(main).to_contain_text("The file tree of stoa")
    rail.get_by_role("button", name="Commits", exact=True).click()
    expect(main.locator(".px-commits-head")).to_contain_text("main")
    expect(main).to_contain_text("The commits of stoa are shown here in a later version")
    # The panels of later phases keep their sample data.
    rail.get_by_role("button", name="Documents", exact=True).click()
    expect(main).to_have_attribute("data-view", "doc")
    rail.get_by_role("button", name=re.compile("^Decisions")).click()  # its name holds its count
    expect(main).to_have_attribute("data-view", "queue")
    assert not loaded.errors and not loaded.outside_requests
