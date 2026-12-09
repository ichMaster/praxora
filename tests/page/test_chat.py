"""The Chat tab on the server's socket (PRAX-023; v0.6-testing.md rows #39–#50).

Playwright drives the served page over `live_server`, whose chat runs on the fake Agent SDK client
(`fake_sdk`): each test names the script of `tests/fakes/scripts/` its session plays, and holds the reply at a
point when it acts while a turn runs. No test sleeps to wait for something: it waits for a condition with a
timeout (Playwright's `expect`, `fake_sdk.wait`). Two tests watch for a while that something does not happen
(no reconnect, no request), as the shell's tests do.
"""

from __future__ import annotations

import json
import time
import urllib.request
from collections.abc import Callable
from urllib.parse import urlparse

import pytest
from playwright.sync_api import Locator, Page, WebSocket, expect

from tests import hostile
from tests.fakes.sdk import load
from tests.page.conftest import Loaded

CHAT = '.px-main .px-panel-host[data-panel="chat"]'
WS_CHAT = "WS /ws/chat"

# Every element of the chat panel with a pointer listener (marked by MARK_LISTENERS) and every button and
# field of it that the keyboard cannot reach or that has no name.
MARK_LISTENERS = """
(() => {
  const marked = (window.__pxListens = new WeakSet());
  const add = EventTarget.prototype.addEventListener;
  EventTarget.prototype.addEventListener = function (type, fn, opts) {
    if (this instanceof Element && ['click', 'mousedown', 'keydown'].includes(type)) marked.add(this);
    return add.call(this, type, fn, opts);
  };
})();
"""
UNREACHABLE = """
(sel) => [...document.querySelectorAll(sel + ' *')]
  .filter((el) => window.__pxListens.has(el) || el.matches('button, textarea, input'))
  .map((el) => {
    const named = (el.getAttribute('aria-label') || '').trim() || (el.textContent || '').trim();
    const reachable = el.tabIndex >= 0 && !el.disabled;
    return reachable && named ? null : el.className + (reachable ? ' (no name)' : ' (not reachable)');
  })
  .filter(Boolean)
"""


def chat(page: Page) -> Locator:
    return page.locator(CHAT)


def prompt_box(page: Page) -> Locator:
    return page.locator(CHAT).get_by_role("textbox", name="Message Claude")


def send_button(page: Page) -> Locator:
    return page.locator(CHAT).get_by_role("button", name="Send")


def chat_dot(page: Page) -> Locator:
    """The running dot on the rail's Chat."""
    return page.locator(".px-rail").get_by_role("button", name="Chat", exact=True).locator(".px-rail-dot")


def bubbles(page: Page) -> Locator:
    return page.locator(f"{CHAT} .px-chat-you .px-chat-bubble")


def replies(page: Page) -> Locator:
    return page.locator(f"{CHAT} .px-chat-reply-body")


def open_stoa(open_page: Callable[..., Loaded], page: Page, projects_dir: Callable[..., object]) -> Loaded:
    """Open the project stoa from the project list: the window shows the chat, a new session."""
    projects_dir(repos=("stoa",))
    loaded = open_page()
    page.get_by_role("button", name="Open stoa").click()
    expect(chat(page)).to_have_attribute("data-view", "empty")
    return loaded


def send(page: Page, text: str) -> None:
    prompt_box(page).fill(text)
    send_button(page).click()


def until(page: Page, condition: Callable[[], bool], timeout: float = 5.0) -> None:
    """Wait until `condition` holds of what Playwright reported of the page, for `timeout` seconds at most."""
    deadline = time.monotonic() + timeout
    while not condition():
        assert time.monotonic() < deadline, "the condition did not hold in time"
        page.wait_for_timeout(20)


def prompts_sent(page: Page) -> list[str]:
    """Record the text of each prompt the page sends on its chat sockets from now on."""
    sent: list[str] = []

    def watch(ws: WebSocket) -> None:
        def frame(payload: str | bytes) -> None:
            message = json.loads(payload)
            if message.get("type") == "prompt":
                sent.append(message["text"])

        ws.on("framesent", frame)

    page.on("websocket", watch)
    return sent


# ── UC-03: the prompt and the reply ──────────────────────────────────────────────────────────────────


def test_a_message_on_several_lines_is_sent_and_shown(open_page, page, projects_dir, fake_sdk):
    loaded = open_stoa(open_page, page, projects_dir)
    box = prompt_box(page)
    box.click()
    page.keyboard.type("Read app/server/files.py,")
    page.keyboard.press("Enter")
    page.keyboard.type("  then every caller of list_tree.")
    text = "Read app/server/files.py,\n  then every caller of list_tree."
    # Enter adds a line and sends nothing.
    expect(box).to_have_value(text)
    expect(bubbles(page)).to_have_count(0)
    # ⌘↵ sends it, and it shows as written.
    page.keyboard.press("ControlOrMeta+Enter")
    expect(bubbles(page)).to_have_count(1)
    expect(box).to_have_value("")
    expect(chat(page)).to_have_attribute("data-view", "ended")
    assert bubbles(page).first.text_content() == text
    expect(page.locator(f"{CHAT} .px-chat-title")).to_have_text("Read app/server/files.py,")
    # Text of spaces alone is not sent; Send sends the next message.
    box.fill("   \n  ")
    send_button(page).click()
    send(page, "Now the tests.")
    expect(bubbles(page)).to_have_count(2)
    expect(bubbles(page).nth(1)).to_have_text("Now the tests.")
    expect(chat(page)).to_have_attribute("data-view", "ended")
    assert fake_sdk.queries == [text, "Now the tests."]
    assert not loaded.errors and not loaded.outside_requests


def test_the_prompt_cannot_be_sent_while_a_turn_runs(open_page, page, projects_dir, fake_sdk):
    sent = prompts_sent(page)
    loaded = open_stoa(open_page, page, projects_dir)
    fake_sdk.hold("before_result")
    send(page, "First")
    fake_sdk.wait("before_result")
    expect(chat(page)).to_have_attribute("data-view", "running")
    expect(page.locator(f"{CHAT} .px-chat-status-run")).to_have_text("Turn running")
    expect(chat_dot(page)).to_have_count(1)
    button = send_button(page)
    expect(button).to_have_attribute("aria-disabled", "true")
    expect(button).to_have_attribute("title", "Available when the turn ends")
    # The box takes the next message, but neither Send nor ⌘↵ sends it while the turn runs.
    box = prompt_box(page)
    box.fill("Second")
    button.click(force=True)
    box.press("ControlOrMeta+Enter")
    expect(box).to_have_value("Second")
    expect(bubbles(page)).to_have_count(1)
    # The turn ends: the box kept its text, and Send is available again.
    fake_sdk.release("before_result")
    expect(chat(page)).to_have_attribute("data-view", "ended")
    expect(button).not_to_have_attribute("aria-disabled", "true")
    expect(chat_dot(page)).to_have_count(0)
    expect(box).to_have_value("Second")
    expect(box).to_be_focused()  # the owner goes on typing where they were
    # Nothing was sent meanwhile: the server would have refused it, and its answer would show under the box.
    expect(page.locator(f"{CHAT} .px-chat-box-err")).to_have_count(0)
    assert sent == ["First"]
    button.click()
    expect(bubbles(page)).to_have_count(2)
    expect(chat(page)).to_have_attribute("data-view", "ended")
    until(page, lambda: sent == ["First", "Second"])
    assert fake_sdk.queries == ["First", "Second"]
    assert not loaded.errors


def test_the_reply_is_rendered_as_markdown_with_highlighted_code(open_page, page, projects_dir, fake_sdk):
    fake_sdk.script("markdown")
    loaded = open_stoa(open_page, page, projects_dir)
    send(page, "How does the watcher work?")
    expect(chat(page)).to_have_attribute("data-view", "ended")
    reply = page.locator(f"{CHAT} .px-chat-reply")
    expect(reply).to_have_count(1)
    expect(reply.locator(".px-chat-claude")).to_have_text("Claude")
    expect(reply.locator("h1.px-md-h1")).to_have_text("Watching the tree")
    expect(reply.locator("h2.px-md-h2")).to_have_text("Where")
    expect(reply.locator("strong.px-md-strong")).to_have_text("two")
    expect(reply.locator("em.px-md-em")).to_have_text("nothing")
    expect(reply.locator("ul.px-md-ul > li")).to_have_text(["the pending set", "the snapshot"])
    expect(reply.locator("a.px-md-a")).to_have_attribute("href", "https://example.com/watchfiles")
    expect(reply.locator("th")).to_have_text(["File", "Change"])
    expect(reply.locator("td")).to_have_text(["files.py", "the snapshot", "routes.py", "POST /update"])
    block = reply.locator(".px-md-codeblock")
    expect(block).to_have_attribute("data-lang", "python")
    code = "def list_tree(root):\n    return sorted(root.iterdir())"
    expect(block.locator("code.hljs")).to_contain_text(code)
    expect(block.locator(".hljs-keyword").first).to_have_text("def")
    expect(block.locator(".hljs-title")).to_have_text("list_tree")
    # The whole message the CLI sends after it streamed it is not shown again.
    expect(reply).not_to_contain_text("already streamed")
    # markdown-it and highlight.js do it, from the page's own vendor folder.
    scripts = page.evaluate("() => [...document.scripts].map((s) => new URL(s.src).pathname)")
    assert any(s.startswith("/vendor/markdown-it/") for s in scripts), scripts
    assert any(s.startswith("/vendor/highlight/") for s in scripts), scripts
    assert page.evaluate("() => typeof window.markdownit === 'function' && typeof window.hljs === 'object'")
    assert not loaded.errors and not loaded.outside_requests


def test_the_reply_appears_as_it_is_generated(open_page, page, projects_dir, fake_sdk):
    loaded = open_stoa(open_page, page, projects_dir)
    fake_sdk.hold("after_first_delta")
    fake_sdk.hold("before_result")
    send(page, "Say hello.")
    fake_sdk.wait("after_first_delta")
    # The first delta shows before the turn ends, with the caret.
    expect(replies(page)).to_have_text("Hello")
    expect(chat(page)).to_have_attribute("data-view", "running")
    expect(replies(page).locator(".px-chat-caret")).to_have_count(1)
    page.evaluate(f"() => {{ window.__reply = document.querySelector('{CHAT} .px-chat-reply'); }}")
    # The next deltas grow the same reply in place.
    fake_sdk.release("after_first_delta")
    fake_sdk.wait("before_result")
    expect(replies(page)).to_have_text("Hello, world.")
    expect(chat(page)).to_have_attribute("data-view", "running")
    assert page.evaluate(f"() => window.__reply === document.querySelector('{CHAT} .px-chat-reply')")
    # The turn ends: the reply stays, without the caret.
    fake_sdk.release("before_result")
    expect(chat(page)).to_have_attribute("data-view", "ended")
    expect(replies(page)).to_have_text("Hello, world.")
    expect(replies(page).locator(".px-chat-caret")).to_have_count(0)
    assert not loaded.errors


# ── hostile content and the CSP ──────────────────────────────────────────────────────────────────────

MADE = """
(sel) => [...document.querySelectorAll(sel + ' .px-chat-thread *')].map((e) => ({
  tag: e.tagName.toLowerCase(), attrs: [...e.attributes].map((a) => a.name.toLowerCase()) }))
"""
NEVER_MADE = {"a", "b", "img", "script", "iframe", "svg", "object", "embed", "style", "link", "video"}


def test_a_hostile_reply_is_shown_as_text(open_page, page, projects_dir, fake_sdk, live_server):
    assert [step["delta"] for step in load("hostile")["turns"][0] if "delta" in step] == list(hostile.REPLY)
    fake_sdk.script("hostile")
    dialogs: list[str] = []
    page.on("dialog", lambda d: (dialogs.append(d.message), d.dismiss()))
    loaded = open_stoa(open_page, page, projects_dir)
    asked: list[str] = []
    page.on("request", lambda r: asked.append(r.url))
    # The owner's message is shown as written too.
    send(page, hostile.CONTENT)
    expect(chat(page)).to_have_attribute("data-view", "ended")
    assert bubbles(page).first.text_content() == hostile.CONTENT
    shown = replies(page).inner_text()
    for part in (
        "<script>alert(8)</script><iframe srcdoc='<script>alert(9)</script>'></iframe>",
        "<b onclick=alert(3)>raw HTML</b>",
        "[a link](javascript:alert(4))",
        "onerror",
        "a tracking pixel",
        '<img src="https://tracker.invalid/raw.png" alt="raw">',
    ):
        assert part in shown, part
    # No element was made from it: no link, image, script, frame or bold, no handler, no source.
    made = page.evaluate(MADE, CHAT)
    assert not {e["tag"] for e in made} & NEVER_MADE, made
    assert not [e for e in made if any(a.startswith("on") for a in e["attrs"])], made
    assert not [e for e in made if {"src", "srcdoc", "href", "style"} & set(e["attrs"])], made
    # No dialog opened, and the page asked for nothing but the server's API and its own font files.
    page.wait_for_timeout(300)
    assert dialogs == []
    paths = [urlparse(url) for url in asked]
    assert not [p for p in paths if p.hostname != "127.0.0.1"], asked
    assert not [p for p in paths if not p.path.startswith(("/api/", "/vendor/fonts/"))], asked
    assert not loaded.errors and not loaded.outside_requests


HOSTILE_HOOK = "<img src=x onerror=alert(5)> | sh"


def test_an_untrusted_projects_settings_are_named_and_trusted_from_the_notice(
    open_page, page, projects_dir, fake_sdk, live_server
):
    """Code review v0.6 #1 (D-067): the project's own settings, not trusted yet, are named above the prompt
    box as text; a message still goes with the owner's settings only; a list that changed after it was shown
    is not trusted and is shown again; Trust this project loads them from the next message, and the answer is
    kept."""
    root = projects_dir(repos=("stoa",)) / "stoa"
    (root / ".claude").mkdir()
    hooks = {"SessionStart": [{"hooks": [{"type": "command", "command": HOSTILE_HOOK}]}]}
    (root / ".claude" / "settings.json").write_text(
        json.dumps({"hooks": hooks, "env": {"HTTPS_PROXY": "http://127.0.0.1:9"}}), encoding="utf-8"
    )
    dialogs: list[str] = []
    page.on("dialog", lambda d: (dialogs.append(d.message), d.dismiss()))
    loaded = open_page()
    page.get_by_role("button", name="Open stoa").click()
    expect(chat(page)).to_have_attribute("data-view", "empty")
    notice = page.locator(f"{CHAT} .px-chat-trust")
    expect(notice).to_be_visible()
    lines = notice.locator(".px-chat-trust-code")
    expect(lines).to_have_text([f"SessionStart: {HOSTILE_HOOK}", "HTTPS_PROXY"])
    assert "127.0.0.1:9" not in notice.inner_text()
    made = page.evaluate(MADE, CHAT)
    assert not {e["tag"] for e in made} & NEVER_MADE, made
    # A message still goes, with the owner's own settings only.
    send(page, "Hi")
    expect(chat(page)).to_have_attribute("data-view", "ended")
    expect(notice).to_be_visible()
    # A list that changed after it was shown is not trusted: the notice says so over the list as it is now.
    (root / ".claude" / "settings.json").write_text(
        json.dumps({"hooks": hooks, "env": {"HTTPS_PROXY": "x"}, "model": "opus"}), encoding="utf-8"
    )
    notice.get_by_role("button", name="Trust this project").click()
    expect(notice.locator(".px-chat-trust-stale")).to_contain_text("changed since the list was shown")
    expect(lines).to_have_text([f"SessionStart: {HOSTILE_HOOK}", "HTTPS_PROXY", "model"])
    expect(page.locator(f"{CHAT} .px-chat-errbox")).to_have_count(0)
    notice.get_by_role("button", name="Trust this project").click()
    expect(notice).to_have_count(0)
    send(page, "Again")
    expect(bubbles(page)).to_have_count(2)
    expect(chat(page)).to_have_attribute("data-view", "ended")
    sources = [options.setting_sources for options in fake_sdk.options]
    assert sources == [["user"], ["project", "local", "user"]]
    saved = json.loads((live_server.home / ".praxora" / "settings.json").read_text(encoding="utf-8"))
    assert saved["trusted_projects"] == [str(live_server.app.state.launch.opened.root)]
    page.wait_for_timeout(300)
    assert dialogs == []
    assert not loaded.errors and not loaded.outside_requests


CSP_WATCH = """
window.__violations = [];
document.addEventListener('securitypolicyviolation',
  (e) => window.__violations.push(e.violatedDirective + ' ' + e.blockedURI));
"""


def test_the_chat_runs_under_the_csp_with_nothing_outside(
    open_page, page, projects_dir, fake_sdk, live_server
):
    req = urllib.request.Request(f"{live_server.url}/")
    with urllib.request.urlopen(req, timeout=5) as res:
        assert "connect-src 'self'" in res.headers["Content-Security-Policy"]
    page.add_init_script(CSP_WATCH)
    sockets: list[str] = []
    page.on("websocket", lambda ws: sockets.append(ws.url))
    requests: list[str] = []
    page.on("request", lambda r: requests.append(r.url))
    fake_sdk.script("markdown")
    loaded = open_stoa(open_page, page, projects_dir)
    send(page, "How does the watcher work?")
    expect(chat(page)).to_have_attribute("data-view", "ended")
    expect(page.locator(f"{CHAT} .px-md-codeblock .hljs-keyword").first).to_have_text("def")
    assert page.evaluate("() => window.__violations") == []
    # One socket, the server's own, with the token in its subprotocols and never in an address.
    assert sockets == [f"ws://127.0.0.1:{live_server.port}/ws/chat"]
    assert not [url for url in [*sockets, *requests] if live_server.token in url]
    assert not loaded.errors and not loaded.outside_requests


# ── UC-03 variations: the errors ─────────────────────────────────────────────────────────────────────


def test_an_sdk_failure_shows_the_error_and_ends_the_turn(open_page, page, projects_dir, fake_sdk):
    fake_sdk.script("raises_mid_turn")
    loaded = open_stoa(open_page, page, projects_dir)
    send(page, "Run the server tests.")
    error = page.locator(f"{CHAT} .px-chat-errbox")
    expect(error).to_contain_text("The turn ended on an error from the Claude Code SDK")
    failed = "The Agent SDK failed: Command failed with exit code 1"
    expect(error.locator(".px-chat-errbox-msg")).to_have_text(failed)
    expect(error).to_contain_text("The conversation is kept as it was. Send a message to carry on.")
    # What the reply said before the failure stays; the turn ended, and the prompt box is available again.
    expect(replies(page)).to_have_text(["Before the failure"])
    expect(chat(page)).to_have_attribute("data-view", "ended")
    expect(send_button(page)).not_to_have_attribute("aria-disabled", "true")
    # The next message gets a reply (a new client, which plays `reply`).
    send(page, "Try once more.")
    expect(replies(page)).to_have_text(["Before the failure", "Hello, world."])
    expect(chat(page)).to_have_attribute("data-view", "ended")
    assert fake_sdk.queries == ["Run the server tests.", "Try once more."]
    assert not loaded.errors


def test_the_api_key_refusal_says_why_and_returns_the_message(open_page, page, projects_dir, fake_sdk):
    fake_sdk.script("api_key")
    loaded = open_stoa(open_page, page, projects_dir)
    text = "Run the server tests, then\nreport what failed."
    send(page, text)
    refusal = page.locator(f"{CHAT} .px-chat-errbox")
    expect(refusal.locator(".px-chat-errbox-title")).to_have_text("Praxora didn't send this message")
    expect(refusal.locator(".px-chat-errbox-body")).to_contain_text(
        "This session signs in with ANTHROPIC_API_KEY, not your Claude subscription, so Praxora stopped it."
    )
    expect(refusal.locator(".px-chat-errbox-note")).to_have_text("Your message is back in the prompt box.")
    expect(page.locator(f"{CHAT} .px-chat-you .px-chat-danger")).to_have_text("not sent")
    expect(prompt_box(page)).to_have_value(text)
    expect(chat(page)).to_have_attribute("data-view", "ended")
    assert "A reply billed to an API key" not in chat(page).inner_text()
    # Sending it again is refused at once, with the same words under the box; the text stays in the box and
    # nothing is added to the conversation.
    send_button(page).click()
    note = page.locator(f"{CHAT} .px-chat-box-err")
    expect(note).to_contain_text("not your Claude subscription")
    expect(prompt_box(page)).to_have_value(text)
    expect(bubbles(page)).to_have_count(1)
    # Typing clears the note.
    prompt_box(page).press("End")
    page.keyboard.type(" Please.")
    expect(note).to_have_count(0)
    assert not loaded.errors


# ── UC-04: a reload and a dropped socket ─────────────────────────────────────────────────────────────


def test_a_reload_mid_reply_shows_it_in_full_and_it_goes_on(open_page, page, projects_dir, fake_sdk):
    loaded = open_stoa(open_page, page, projects_dir)
    fake_sdk.hold("after_first_delta")
    send(page, "Say hello.")
    fake_sdk.wait("after_first_delta")
    expect(replies(page)).to_have_text("Hello")
    page.reload()
    page.wait_for_selector(".px-window")
    # The server's replay: the conversation in full, and the turn still running.
    expect(chat(page)).to_have_attribute("data-view", "running")
    expect(bubbles(page)).to_have_text(["Say hello."])
    expect(replies(page)).to_have_text(["Hello"])
    # The reply goes on from where it is.
    fake_sdk.release("after_first_delta")
    expect(chat(page)).to_have_attribute("data-view", "ended")
    expect(replies(page)).to_have_text(["Hello, world."])
    expect(bubbles(page)).to_have_text(["Say hello."])
    assert fake_sdk.queries == ["Say hello."]
    assert not loaded.errors and not loaded.outside_requests


def test_a_dropped_chat_socket_reconnects_by_itself(open_page, page, projects_dir, fake_sdk, live_server):
    sockets: list[str] = []
    page.on("websocket", lambda ws: sockets.append(ws.url))
    loaded = open_stoa(open_page, page, projects_dir)
    fake_sdk.hold("after_first_delta")
    send(page, "Say hello.")
    fake_sdk.wait("after_first_delta")
    expect(replies(page)).to_have_text("Hello")
    # The server closes the socket and keeps running; the page opens a new one, whose handshake waits.
    live_server.hold(WS_CHAT)
    with page.expect_websocket() as again:
        live_server.drop_chat()
    assert again.value.url == f"ws://127.0.0.1:{live_server.port}/ws/chat"
    banner = page.locator(".px-banner")
    expect(banner).to_contain_text("Connection to Praxora lost — reconnecting")
    expect(banner).to_contain_text("A running reply resumes where it left off.")
    expect(page.locator(".px-header .px-conn")).to_contain_text("Reconnecting")
    # The last state stays on screen.
    expect(chat(page)).to_have_attribute("data-view", "running")
    expect(replies(page)).to_have_text("Hello")
    # The page reconnects by itself, and loses nothing.
    live_server.release(WS_CHAT)
    expect(banner).to_have_count(0)
    expect(page.locator(".px-header .px-conn")).to_have_count(0)
    fake_sdk.release("after_first_delta")
    expect(chat(page)).to_have_attribute("data-view", "ended")
    expect(replies(page)).to_have_text(["Hello, world."])
    expect(bubbles(page)).to_have_text(["Say hello."])
    assert len(sockets) == 2
    assert not loaded.errors and not loaded.outside_requests


def test_a_chat_another_page_opened_is_not_reconnected(open_page, page, projects_dir, fake_sdk, live_server):
    page.add_init_script("window.PX = { RETRY_MS: [100] };")
    sockets: list[str] = []
    page.on("websocket", lambda ws: sockets.append(ws.url))
    loaded = open_stoa(open_page, page, projects_dir)
    other = page.context.new_page()
    other.goto(f"{live_server.url}/#{live_server.token}")
    expect(other.locator(CHAT)).to_have_attribute("data-view", "empty")
    # The first page lost the chat (4000): it says so, and does not take it back by itself.
    expect(chat(page)).to_have_attribute("data-view", "error")
    expect(page.locator(f"{CHAT} .px-error-reason")).to_contain_text("Another page opened this chat")
    expect(page.locator(".px-banner")).to_have_count(0)
    page.wait_for_timeout(500)
    assert len(sockets) == 1
    expect(other.locator(CHAT)).to_have_attribute("data-view", "empty")
    # Try again takes it back, on a new socket.
    with page.expect_websocket() as taken:
        chat(page).get_by_role("button", name="Try again").click()
    assert taken.value.url == f"ws://127.0.0.1:{live_server.port}/ws/chat"
    expect(chat(page)).to_have_attribute("data-view", "empty")
    expect(other.locator(CHAT)).to_have_attribute("data-view", "error")
    other.close()
    assert not loaded.errors


# ── the states every screen has, and the keyboard ────────────────────────────────────────────────────


def test_the_chat_panel_shows_loading_empty_and_error(open_page, page, projects_dir, fake_sdk, live_server):
    projects_dir(repos=("stoa",))
    loaded = open_page()
    # Loading until the server's `session` arrives.
    live_server.hold(WS_CHAT)
    page.get_by_role("button", name="Open stoa").click()
    expect(chat(page)).to_have_attribute("data-view", "loading")
    expect(chat(page)).to_contain_text("Loading the conversation…")
    # Empty: a new session, with the prompt box offered.
    live_server.release(WS_CHAT)
    expect(chat(page)).to_have_attribute("data-view", "empty")
    expect(page.locator(f"{CHAT} .px-chat-empty-title")).to_have_text("New session")
    expect(page.locator(f"{CHAT} .px-chat-title")).to_have_text("New session")
    expect(page.locator(f"{CHAT} .px-chat-meta")).to_have_text("not started")
    expect(prompt_box(page)).to_be_editable()
    expect(send_button(page)).not_to_have_attribute("aria-disabled", "true")
    # Error: the session cannot start.
    fake_sdk.script("connect_fails")
    send(page, "Hi.")
    expect(chat(page)).to_have_attribute("data-view", "error")
    expect(page.locator(f"{CHAT} .px-error-title")).to_have_text("Couldn't load the conversation")
    expect(page.locator(f"{CHAT} .px-error-reason")).to_have_text(
        "The Agent SDK failed: Claude Code could not start: Claude Code could not be started"
    )
    # Try again sends the message again: the next client starts, and replies.
    chat(page).get_by_role("button", name="Try again").click()
    expect(chat(page)).to_have_attribute("data-view", "ended")
    expect(replies(page)).to_have_text(["Hello, world."])
    assert fake_sdk.queries == ["Hi."]
    assert not loaded.errors and not loaded.outside_requests


def tab_to(page: Page, target: Locator, limit: int = 80) -> bool:
    """Press Tab from the top of the page until `target` has the focus; whether it got it."""
    page.evaluate("() => document.activeElement && document.activeElement.blur()")
    for _ in range(limit):
        page.keyboard.press("Tab")
        if target.evaluate("(el) => el === document.activeElement"):
            return True
    return False


@pytest.mark.parametrize("flow", ["a turn", "the errors"])
def test_every_chat_control_is_reachable_and_named(open_page, page, projects_dir, fake_sdk, flow):
    """Each state v0.6 builds: a new session, a turn running and ended (`a turn`); an SDK failure and the
    API-key refusal in the conversation (`the errors`: a session's client stays until it fails, so the
    failures play on a session of their own)."""
    page.add_init_script(MARK_LISTENERS)
    if flow == "the errors":
        fake_sdk.script("raises_mid_turn", "api_key")
    loaded = open_stoa(open_page, page, projects_dir)

    def check(state: str) -> None:
        box, button = prompt_box(page), send_button(page)
        expect(box).to_have_count(1)
        expect(button).to_have_count(1)
        assert tab_to(page, box), f"{state}: the prompt box is not reached with Tab"
        page.keyboard.press("Tab")
        focused = button.evaluate("(el) => el === document.activeElement")
        assert focused, f"{state}: Send does not follow the box"
        assert page.evaluate(UNREACHABLE, CHAT) == [], state

    check("empty")
    if flow == "a turn":
        fake_sdk.hold("before_result")
        send(page, "First.")
        fake_sdk.wait("before_result")
        expect(chat(page)).to_have_attribute("data-view", "running")
        check("running")
        fake_sdk.release("before_result")
        expect(chat(page)).to_have_attribute("data-view", "ended")
        check("ended")
    else:
        send(page, "First.")
        expect(page.locator(f"{CHAT} .px-chat-errbox")).to_have_count(1)
        expect(chat(page)).to_have_attribute("data-view", "ended")
        check("sdk failure")
        send(page, "Second.")
        expect(page.locator(f"{CHAT} .px-chat-errbox")).to_have_count(2)
        expect(chat(page)).to_have_attribute("data-view", "ended")
        check("refusal")
    assert not loaded.errors
