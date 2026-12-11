"""The Chat tab on the server's socket (PRAX-023; v0.6-testing.md rows #39–#50).

Playwright drives the served page over `live_server`, whose chat runs on the fake Agent SDK client
(`fake_sdk`): each test names the script of `tests/fakes/scripts/` its session plays, and holds the reply at a
point when it acts while a turn runs. No test sleeps to wait for something: it waits for a condition with a
timeout (Playwright's `expect`, `fake_sdk.wait`). Two tests watch for a while that something does not happen
(no reconnect, no request), as the shell's tests do.
"""

from __future__ import annotations

import json
import re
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


def frames_sent(page: Page, kind: str, event: str = "framesent") -> list[dict]:
    """Record each frame of type `kind` the page sends on its chat sockets from now on (`framereceived`: each
    one it gets)."""
    sent: list[dict] = []

    def watch(ws: WebSocket) -> None:
        def frame(payload: str | bytes) -> None:
            message = json.loads(payload)
            if message.get("type") == kind:
                sent.append(message)

        ws.on(event, frame)

    page.on("websocket", watch)
    return sent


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
    """The chat, with a reply's highlighted code, tool cards and a waiting prompt, runs under the server's CSP
    with no violation, and asks for nothing outside the page's own files and the server."""
    req = urllib.request.Request(f"{live_server.url}/")
    with urllib.request.urlopen(req, timeout=5) as res:
        assert "connect-src 'self'" in res.headers["Content-Security-Policy"]
    page.add_init_script(CSP_WATCH)
    sockets: list[str] = []
    page.on("websocket", lambda ws: sockets.append(ws.url))
    requests: list[str] = []
    page.on("request", lambda r: requests.append(r.url))
    # The mocks' first turn (v0.7): a reply with highlighted code, tool cards with their results, and an Edit
    # whose diff and prompt wait for the owner.
    fake_sdk.script("design_ended")
    loaded = open_stoa(open_page, page, projects_dir)
    send(page, "How does the watcher work?")
    expect(waiting(page)).to_have_count(1)
    expect(page.locator(f"{CHAT} .px-md-codeblock .hljs-keyword").first).to_have_text("class")
    head(card(page, "toolu_read")).click()
    expect(card(page, "toolu_read").locator(".px-chat-result")).to_have_count(1)
    expect(waiting(page).locator(".px-chat-dl.is-add")).to_have_count(7)
    assert page.evaluate("() => window.__violations") == []
    waiting(page).locator(".px-chat-perm-allow").click()
    expect(chat(page)).to_have_attribute("data-view", "ended")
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


# ── UC-05 and UC-06: tool calls, subagents and permission prompts (v0.7, PRAX-026) ───────────────────


def card(page: Page, tool_use_id: str) -> Locator:
    """The last card of the call `tool_use_id` (a replayed script repeats its ids)."""
    return page.locator(f'{CHAT} .px-chat-tool[data-tool="{tool_use_id}"]').last


def agent_card(page: Page, tool_use_id: str) -> Locator:
    return page.locator(f'{CHAT} .px-chat-agent[data-tool="{tool_use_id}"]')


NOTE = "Note for Claude with the denial (optional)"  # the name of a prompt's note


def waiting(page: Page) -> Locator:
    return page.locator(f"{CHAT} .px-chat-tool.is-waiting")


def head(of: Locator) -> Locator:
    return of.locator(".px-chat-tool-head, .px-chat-agent-head").first


def test_a_tool_call_is_a_card_with_its_result_collapsed(open_page, page, projects_dir, fake_sdk):
    """UC-05 steps 1–3, over the mocks' conversation (`design_ended`): each call is a card with the tool's
    name and the short form of its input; its result is collapsed, opened by a click or the keyboard; the
    Edit and the Write show their change as a diff."""
    fake_sdk.script("design_ended")
    loaded = open_stoa(open_page, page, projects_dir)
    send(page, "Start from app/server/files.py.")
    expect(waiting(page)).to_have_count(1)
    read, grep, edit = card(page, "toolu_read"), card(page, "toolu_grep"), card(page, "toolu_edit")
    expect(read.locator(".px-chat-tool-name")).to_have_text("Read")
    expect(read.locator(".px-chat-tool-input")).to_have_text("app/server/files.py")
    expect(grep.locator(".px-chat-tool-input")).to_have_text("def list_tree|list_tree\\(")
    # A result is collapsed; a click opens it and closes it again; Enter and Space do the same.
    expect(read.locator(".px-chat-result")).to_have_count(0)
    expect(head(read)).to_have_attribute("aria-expanded", "false")
    head(read).click()
    first = load("design_ended")["turns"][0]
    result = next(step["tool_result"]["content"] for step in first if "tool_result" in step)
    expect(read.locator(".px-chat-result")).to_have_text(result)
    expect(head(read)).to_have_attribute("aria-expanded", "true")
    head(read).click()
    expect(read.locator(".px-chat-result")).to_have_count(0)
    head(grep).focus()
    page.keyboard.press("Enter")
    expect(grep.locator(".px-chat-result")).to_contain_text("app/server/routes.py:88:")
    page.keyboard.press("Space")
    expect(grep.locator(".px-chat-result")).to_have_count(0)
    # The Edit waits with its diff, its file lines left out; allowed, the diff stays on its card.
    expect(edit.locator(".px-chat-stat")).to_have_text("+7 −2")
    expect(edit.locator(".px-chat-dl.is-add")).to_have_count(7)
    expect(edit.locator(".px-chat-dl.is-del")).to_have_count(2)
    expect(edit.locator(".px-chat-dl.is-hunk")).to_have_text(["@@ -1,6 +1,11 @@"])
    edit.locator(".px-chat-perm-allow").click()
    expect(edit.locator(".px-chat-answer")).to_have_text("Allowed by you, once")
    expect(edit.locator(".px-chat-perm")).to_have_count(0)
    expect(edit.locator(".px-chat-dl.is-add")).to_have_count(7)
    expect(chat(page)).to_have_attribute("data-view", "ended")
    # The Write of the next turn, asked about by no prompt, keeps its diff behind its header until opened.
    send(page, "Run the server tests.")
    expect(waiting(page)).to_have_count(1)
    card(page, "toolu_tests").locator(".px-chat-perm-allow").click()
    expect(chat(page)).to_have_attribute("data-view", "ended")
    write = card(page, "toolu_report")
    expect(write.locator(".px-chat-tool-input")).to_have_text("specification/reports/v0.7-files-execution.md")
    expect(write.locator(".px-chat-stat")).to_have_text("+48 −0")
    expect(write.locator(".px-chat-diff")).to_have_count(0)
    head(write).focus()
    page.keyboard.press("Enter")
    expect(write.locator(".px-chat-dl.is-add")).to_have_count(48)
    expect(write.locator(".px-chat-dl.is-hunk")).to_have_text(["@@ -0,0 +1,48 @@"])
    # Every card of the main agent is in the conversation; a subagent's are in its Agent card.
    thread = page.locator(f"{CHAT} .px-chat-thread")
    expect(thread.locator(":scope > .px-chat-tool")).to_have_count(5)
    expect(thread.locator(":scope > .px-chat-agent")).to_have_count(2)
    assert not loaded.errors and not loaded.outside_requests


def test_a_subagents_cards_are_inside_its_agent_card(open_page, page, projects_dir, fake_sdk):
    """UC-05 step 4 (`subagents`): two Agent calls at once, each card holding its subagent's calls in the
    order they happen, open while they run or wait, closed once done."""
    fake_sdk.script("subagents")
    loaded = open_stoa(open_page, page, projects_dir)
    send(page, "Ask two helpers.")
    expect(waiting(page)).to_have_count(2)
    docs, tests = agent_card(page, "toolu_agent_docs"), agent_card(page, "toolu_agent_tests")
    thread = page.locator(f"{CHAT} .px-chat-thread")
    expect(thread.locator(":scope > .px-chat-agent")).to_have_count(2)
    expect(thread.locator(":scope > .px-chat-tool")).to_have_count(0)
    expect(docs.locator(".px-chat-agent-title")).to_have_text("Search the docs")
    expect(docs.locator(".px-chat-agent-kind")).to_have_text("general-purpose")
    expect(docs.locator(".px-chat-agent-calls")).to_have_text("2 calls")
    expect(docs.locator(".px-chat-tool-name")).to_have_text(["Grep", "Bash"])
    expect(docs.locator(".px-chat-tool-input")).to_have_text(["permission", "ls docs"])
    expect(tests.locator(".px-chat-agent-calls")).to_have_text("1 call")
    expect(tests.locator(".px-chat-tool-input")).to_have_text(["uv run pytest -q"])
    # Each waits for the owner, its prompt under its call's card inside the Agent card.
    for each in (docs, tests):
        expect(each).to_have_class(re.compile(r"\bis-waiting\b"))
        expect(each.locator(".px-chat-tool.is-waiting .px-chat-perm")).to_have_count(1)
    for each in (tests, docs):
        each.locator(".px-chat-perm-allow").click()
    expect(chat(page)).to_have_attribute("data-view", "ended")
    # Done, each card closes; opened, it shows its calls and the subagent's answer.
    for each, answer in ((docs, "The guide describes them."), (tests, "The tests pass.")):
        expect(each.locator(".px-chat-status-s")).to_have_text("done")
        expect(each.locator(".px-chat-agent-body")).to_have_count(0)
        head(each).click()
        expect(each.locator(".px-chat-agent-result")).to_have_text(answer)
    expect(docs.locator(".px-chat-tool-name")).to_have_text(["Grep", "Bash"])
    assert not loaded.errors and not loaded.outside_requests


@pytest.mark.parametrize("flow", ["a command", "an edit"])
def test_a_permission_prompt_offers_allow_each_rule_and_deny(open_page, page, projects_dir, fake_sdk, flow):
    """UC-06 steps 1–4 and the project-rule variation: the prompt under the call's card shows the tool, its
    input (a command, or an edit's diff), Allow, one button per suggested rule with where it is kept, and Deny
    with a note; each answer is sent as the owner gave it, closes the prompt and stays on the card."""
    answers = frames_sent(page, "permission_response")
    asked = frames_sent(page, "permission_request", "framereceived")
    if flow == "a command":
        fake_sdk.script("bash_rules")
    else:
        fake_sdk.script("edit_permission")
    loaded = open_stoa(open_page, page, projects_dir)
    send(page, "Go on.")
    expect(waiting(page)).to_have_count(1)
    prompt = waiting(page).locator(".px-chat-perm")
    note = prompt.get_by_role("textbox", name="Note for Claude with the denial (optional)")
    rules = prompt.locator(".px-chat-perm-rule")
    expect(prompt.get_by_role("button", name="Allow", exact=True)).to_be_visible()
    expect(prompt.get_by_role("button", name="Deny", exact=True)).to_be_visible()
    expect(note).to_be_visible()
    if flow == "a command":
        expect(prompt.locator(".px-chat-perm-ask")).to_have_text("Allow this command?")
        expect(prompt.locator(".px-chat-perm-detail")).to_have_text(re.compile(r"^runs in \S+/stoa$"))
        expect(prompt.locator(".px-chat-perm-cmd")).to_have_text("$ npm test")
        # The rule kept in the shared .claude/settings.json is not offered.
        expect(rules).to_have_text([
            "Allow with ruleBash(npm test:*)· this session",
            "Allow with ruleBash(npm test:*)· this project, in .claude/settings.local.json",
        ])
        rules.nth(0).click()
        expect(card(page, "toolu_test").locator(".px-chat-answer")).to_have_text(
            "Allowed by you · rule Bash(npm test:*) kept for this session"
        )
        expect(chat(page)).to_have_attribute("data-view", "ended")
        # The same call again (the script plays its turn again): kept for the project.
        send(page, "Again.")
        expect(waiting(page)).to_have_count(1)
        rules.nth(1).click()
        expect(card(page, "toolu_test").locator(".px-chat-answer")).to_have_text(
            "Allowed by you · rule Bash(npm test:*) kept for this project, in .claude/settings.local.json"
        )
        expect(chat(page)).to_have_attribute("data-view", "ended")
        # Once more, denied with a note.
        send(page, "Once more.")
        expect(waiting(page)).to_have_count(1)
        note.fill("Not now: the suite is slow.")
        prompt.get_by_role("button", name="Deny", exact=True).click()
        expect(card(page, "toolu_test").locator(".px-chat-answer")).to_have_text(
            "Denied by you · Not now: the suite is slow."
        )
        expect(chat(page)).to_have_attribute("data-view", "ended")
        expect(page.locator(f"{CHAT} .px-chat-answer")).to_have_count(3)
        # Each rule goes back as the server sent it, unchanged.
        assert [(a["decision"], a.get("rule"), a.get("note")) for a in answers] == [
            ("allow_rule", asked[0]["suggestions"][0]["rule"], None),
            ("allow_rule", asked[1]["suggestions"][1]["rule"], None),
            ("deny", None, "Not now: the suite is slow."),
        ]
        assert [a["request_id"] for a in answers] == [r["request_id"] for r in asked]
        results = [p["result"] for p in fake_sdk.permissions()]
        assert [type(r).__name__ for r in results] == ["PermissionResultAllow"] * 2 + ["PermissionResultDeny"]
        assert results[2].message == "Not now: the suite is slow."
    else:
        edit = card(page, "toolu_edit")
        expect(prompt.locator(".px-chat-perm-ask")).to_have_text("Allow this edit?")
        expect(prompt.locator(".px-chat-perm-detail")).to_have_text("README.md")
        expect(edit.locator(".px-chat-dl.is-del .px-chat-dl-text")).to_have_text(["# stoa"])
        expect(edit.locator(".px-chat-dl.is-add .px-chat-dl-text")).to_have_text(["# Stoa"])
        expect(rules).to_have_text(["Allow with rulemode acceptEdits· this session"])
        prompt.get_by_role("button", name="Allow", exact=True).click()
        expect(edit.locator(".px-chat-answer")).to_have_text("Allowed by you, once")
        expect(edit.locator(".px-chat-perm")).to_have_count(0)
        expect(edit.locator(".px-chat-dl.is-add .px-chat-dl-text")).to_have_text(["# Stoa"])
        # The Write's prompt shows its file as new; its rule sets the session's mode.
        write = card(page, "toolu_write")
        expect(write).to_have_class(re.compile(r"\bis-waiting\b"))
        expect(write.locator(".px-chat-dl.is-add .px-chat-dl-text")).to_have_text(["# Plan", "", "Step one."])
        write.locator(".px-chat-perm-rule").click()
        expect(write.locator(".px-chat-answer")).to_have_text(
            "Allowed by you · rule mode acceptEdits kept for this session"
        )
        expect(chat(page)).to_have_attribute("data-view", "ended")
        expect(page.locator(f"{CHAT} .px-chat-chip-mode")).to_have_text("Accept edits")
        expect(page.locator(".px-header .px-chip-mode")).to_have_text("Accept edits")
        assert [a["decision"] for a in answers] == ["allow", "allow_rule"]
    assert not loaded.errors and not loaded.outside_requests


def test_an_allowed_call_shows_its_result_and_a_denied_one_shows_denied(
    open_page, page, projects_dir, fake_sdk
):
    """UC-06 step 5 (`bash_rules`, its turn played twice): the allowed call runs and its card holds its
    result; the denied call shows as denied, its result the denial the agent read."""
    fake_sdk.script("bash_rules")
    loaded = open_stoa(open_page, page, projects_dir)
    send(page, "Run the tests.")
    expect(waiting(page)).to_have_count(1)
    calls = page.locator(f'{CHAT} .px-chat-tool[data-tool="toolu_test"]')
    allowed, refused = calls.nth(0), calls.nth(1)
    allowed.locator(".px-chat-perm-allow").click()
    expect(chat(page)).to_have_attribute("data-view", "ended")
    expect(allowed.locator(".px-chat-status-s i")).to_have_class(re.compile(r"\bph-check\b"))
    head(allowed).click()
    expect(allowed.locator(".px-chat-result")).to_have_text("3 passing")
    expect(allowed.locator(".px-chat-result")).not_to_have_class(re.compile(r"\bis-error\b"))
    send(page, "Run them again.")
    expect(waiting(page)).to_have_count(1)
    refused.locator(".px-chat-deny").click()
    expect(chat(page)).to_have_attribute("data-view", "ended")
    expect(refused.locator(".px-chat-status-s")).to_have_text("denied")
    expect(refused.locator(".px-chat-answer")).to_have_text("Denied by you")
    head(refused).click()
    denial = fake_sdk.permissions()[1]["result"].message
    expect(refused.locator(".px-chat-result")).to_have_text(denial)
    expect(refused.locator(".px-chat-result")).to_have_class(re.compile(r"\bis-error\b"))
    # Each call has its own card, the first still as it was.
    expect(calls).to_have_count(2)
    expect(allowed.locator(".px-chat-answer")).to_have_text("Allowed by you, once")
    assert not loaded.errors and not loaded.outside_requests


def test_several_prompts_are_answered_in_any_order(open_page, page, projects_dir, fake_sdk):
    """UC-06 variation (`subagents`): two prompts wait at once, each under its own card in its own Agent card;
    the second is answered first, and each call gets its own answer."""
    fake_sdk.script("subagents")
    answers = frames_sent(page, "permission_response")
    loaded = open_stoa(open_page, page, projects_dir)
    send(page, "Ask two helpers.")
    expect(waiting(page)).to_have_count(2)
    expect(page.locator(f"{CHAT} .px-chat-status-wait")).to_have_text("Waiting for you · 2 prompts")
    docs, tests = card(page, "toolu_docs_ls"), card(page, "toolu_tests_run")
    # The one asked last first, denied; then the first, allowed.
    tests.locator(".px-chat-deny").click()
    expect(tests.locator(".px-chat-answer")).to_have_text("Denied by you")
    expect(waiting(page)).to_have_count(1)
    expect(page.locator(f"{CHAT} .px-chat-status-wait")).to_have_text("Waiting for you · 1 prompt")
    expect(docs).to_have_class(re.compile(r"\bis-waiting\b"))
    docs.locator(".px-chat-perm-allow").click()
    expect(chat(page)).to_have_attribute("data-view", "ended")
    expect(page.locator(f"{CHAT} .px-chat-status-wait")).to_have_count(0)
    # The subagents are done, their cards closed; opened, each call holds its own answer.
    for agent in ("toolu_agent_docs", "toolu_agent_tests"):
        head(agent_card(page, agent)).click()
    expect(docs.locator(".px-chat-answer")).to_have_text("Allowed by you, once")
    expect(tests.locator(".px-chat-answer")).to_have_text("Denied by you")
    expect(tests.locator(".px-chat-status-s")).to_have_text("denied")
    asked = {p["tool_use_id"]: p["result"] for p in fake_sdk.permissions()}
    assert type(asked["toolu_tests_run"]).__name__ == "PermissionResultDeny"
    assert type(asked["toolu_docs_ls"]).__name__ == "PermissionResultAllow"
    assert [a["decision"] for a in answers] == ["deny", "allow"]
    assert answers[0]["request_id"] != answers[1]["request_id"]
    assert not loaded.errors and not loaded.outside_requests


def test_an_answered_prompt_never_hands_its_focus_to_another(open_page, page, projects_dir, fake_sdk):
    """Code review v0.7 #1 (`subagents`): two prompts wait; Enter on the first one's Allow answers it, and
    once it is resolved the focus is on that call's card header, not on the other prompt's Allow, so a second
    Enter answers nothing."""
    fake_sdk.script("subagents")
    answers = frames_sent(page, "permission_response")
    loaded = open_stoa(open_page, page, projects_dir)
    send(page, "Ask two helpers.")
    expect(waiting(page)).to_have_count(2)
    docs, tests = card(page, "toolu_docs_ls"), card(page, "toolu_tests_run")
    docs.locator(".px-chat-perm-allow").focus()
    page.keyboard.press("Enter")
    expect(docs.locator(".px-chat-answer")).to_have_text("Allowed by you, once")
    expect(waiting(page)).to_have_count(1)
    expect(head(docs)).to_be_focused()
    page.keyboard.press("Enter")  # opens or closes the card it is on; answers no prompt
    expect(tests).to_have_class(re.compile(r"\bis-waiting\b"))
    assert [a["decision"] for a in answers] == ["allow"]
    other = [p["result"] for p in fake_sdk.permissions() if p["tool_use_id"] == "toolu_tests_run"]
    assert other == [None]
    assert not loaded.errors and not loaded.outside_requests


def test_a_reload_shows_a_waiting_prompt_again(open_page, page, projects_dir, fake_sdk):
    """UC-06 variation (`bash_rules`): the page reloads while a prompt waits; the prompt is shown again under
    its card, the call still waits, and the answer given after the reload lets it run."""
    fake_sdk.script("bash_rules")
    loaded = open_stoa(open_page, page, projects_dir)
    send(page, "Run the tests.")
    expect(waiting(page)).to_have_count(1)
    page.reload()
    page.wait_for_selector(".px-window")
    expect(chat(page)).to_have_attribute("data-view", "running")
    expect(waiting(page)).to_have_count(1)
    call = card(page, "toolu_test")
    expect(call.locator(".px-chat-perm-cmd")).to_have_text("$ npm test")
    expect(call.locator(".px-chat-perm-rule")).to_have_count(2)
    assert [p["result"] for p in fake_sdk.permissions()] == [None]
    call.locator(".px-chat-perm-allow").click()
    expect(chat(page)).to_have_attribute("data-view", "ended")
    expect(call.locator(".px-chat-answer")).to_have_text("Allowed by you, once")
    assert type(fake_sdk.permissions()[0]["result"]).__name__ == "PermissionResultAllow"
    assert not loaded.errors and not loaded.outside_requests


# ── UC-07: the permission mode ───────────────────────────────────────────────────────────────────────


def mode_chip(page: Page) -> Locator:
    return page.locator(CHAT).get_by_role("button", name=re.compile(r"^Permission mode: "))


def mode_menu(page: Page) -> Locator:
    return page.locator(f"{CHAT} .px-chat-modemenu")


def bypass_dialog(page: Page) -> Locator:
    return page.get_by_role("dialog", name="Switch to Bypass permissions?")


def test_the_mode_selector_sets_the_mode_and_bypass_asks_first(open_page, page, projects_dir, fake_sdk):
    """UC-07 steps 1–3: the selector shows the four modes and the current one; a choice is sent as
    `set_mode`, and the session's mode applies; Bypass permissions is confirmed first, then the header shows
    it on every panel."""
    modes = frames_sent(page, "set_mode")
    loaded = open_stoa(open_page, page, projects_dir)
    expect(mode_chip(page)).to_have_text("Default")
    mode_chip(page).click()
    expect(mode_menu(page).locator(".px-chat-menu-name")).to_have_text(
        ["Default", "Accept edits", "Plan", "Bypass permissions"]
    )
    expect(mode_menu(page).locator(".is-current")).to_contain_text("Default")
    expect(mode_menu(page).locator(".is-current")).to_be_focused()
    mode_menu(page).get_by_role("button", name=re.compile("^Accept edits")).click()
    expect(mode_menu(page)).to_have_count(0)
    expect(mode_chip(page)).to_have_text("Accept edits")
    expect(page.locator(".px-header .px-chip-mode")).to_have_text("Accept edits")
    assert modes == [{"type": "set_mode", "mode": "acceptEdits", "confirmed": False}]
    # The session's next client works in that mode.
    send(page, "Hi.")
    expect(chat(page)).to_have_attribute("data-view", "ended")
    assert [o.permission_mode for o in fake_sdk.options] == ["acceptEdits"]
    # Bypass permissions asks first, over the open menu; nothing is sent until the owner confirms.
    mode_chip(page).click()
    mode_menu(page).get_by_role("button", name=re.compile("^Bypass permissions")).click()
    expect(bypass_dialog(page)).to_be_visible()
    expect(mode_menu(page)).to_be_visible()
    keep = bypass_dialog(page).get_by_role("button", name="Keep Accept edits")
    expect(keep).to_be_focused()
    assert len(modes) == 1
    bypass_dialog(page).get_by_role("button", name="Bypass permissions").click()
    expect(bypass_dialog(page)).to_have_count(0)
    expect(mode_menu(page)).to_have_count(0)
    expect(mode_chip(page)).to_have_text("Bypass permissions")
    assert modes[1] == {"type": "set_mode", "mode": "bypassPermissions", "confirmed": True}
    until(page, lambda: fake_sdk.modes() == ["bypassPermissions"])
    # The header shows it on every panel, and its chip opens the chat's menu.
    for panel in ("Files", "Commits", "Chat"):
        page.locator(".px-rail").get_by_role("button", name=panel, exact=True).click()
        expect(page.locator(".px-header .px-chip-bypass")).to_contain_text("Bypass permissions")
        expect(page.locator(".px-bypass-line")).to_have_count(1)
    page.locator(".px-rail").get_by_role("button", name="Files", exact=True).click()
    page.locator(".px-header .px-chip-bypass").click()
    expect(mode_menu(page)).to_be_visible()
    expect(mode_menu(page).locator(".is-current")).to_contain_text("Bypass permissions")
    # Back to Default, without a confirmation; Escape closes the menu.
    mode_menu(page).get_by_role("button", name=re.compile("^Default")).click()
    expect(mode_chip(page)).to_have_text("Default")
    expect(page.locator(".px-bypass-line")).to_have_count(0)
    assert modes[2] == {"type": "set_mode", "mode": "default", "confirmed": False}
    mode_chip(page).click()
    expect(mode_menu(page)).to_be_visible()
    page.keyboard.press("Escape")
    expect(mode_menu(page)).to_have_count(0)
    expect(mode_chip(page)).to_be_focused()
    assert len(modes) == 3
    assert not loaded.errors and not loaded.outside_requests


def test_cancelling_bypass_keeps_the_mode(open_page, page, projects_dir, fake_sdk):
    """UC-07 variation: Keep, or Escape, closes the confirmation, sends nothing, and the mode stays."""
    modes = frames_sent(page, "set_mode")
    loaded = open_stoa(open_page, page, projects_dir)
    mode_chip(page).click()
    mode_menu(page).get_by_role("button", name=re.compile("^Bypass permissions")).click()
    bypass_dialog(page).get_by_role("button", name="Keep Default").click()
    expect(bypass_dialog(page)).to_have_count(0)
    # The menu stays open on the mode as it was.
    expect(mode_menu(page).locator(".is-current")).to_contain_text("Default")
    mode_menu(page).get_by_role("button", name=re.compile("^Bypass permissions")).click()
    expect(bypass_dialog(page)).to_be_visible()
    page.keyboard.press("Escape")
    expect(bypass_dialog(page)).to_have_count(0)
    expect(mode_chip(page)).to_have_text("Default")
    expect(page.locator(".px-header .px-chip-mode")).to_have_text("Default")
    expect(page.locator(".px-bypass-line")).to_have_count(0)
    send(page, "Hi.")
    expect(chat(page)).to_have_attribute("data-view", "ended")
    assert modes == []
    assert [o.permission_mode for o in fake_sdk.options] == ["default"]
    assert not loaded.errors and not loaded.outside_requests


# ── hostile tool calls ───────────────────────────────────────────────────────────────────────────────

MADE_ATTRS = """
(sel) => [...document.querySelectorAll(sel + ' .px-chat-thread *')].map((e) => ({
  tag: e.tagName.toLowerCase(), attrs: [...e.attributes].map((a) => [a.name.toLowerCase(), a.value]) }))
"""


def test_hostile_tool_input_result_and_diff_are_shown_as_text(
    open_page, page, projects_dir, fake_sdk, live_server
):
    """A tool's name, input and result, an Edit's diff, a suggested rule and the owner's note with HTML
    (`hostile_tools`) are shown as text: no element is made from them, no dialog opens, no request leaves."""
    fake_sdk.script("hostile_tools")
    dialogs: list[str] = []
    page.on("dialog", lambda d: (dialogs.append(d.message), d.dismiss()))
    loaded = open_stoa(open_page, page, projects_dir)
    asked: list[str] = []
    page.on("request", lambda r: asked.append(r.url))
    send(page, "Look around.")
    expect(waiting(page)).to_have_count(1)
    bash, edit = card(page, "toolu_h_bash"), card(page, "toolu_h_edit")
    # A failed call: its input and its result as text.
    expect(bash.locator(".px-chat-tool-input")).to_have_text(hostile.AGENT)
    expect(bash.locator(".px-chat-status-s")).to_have_text("failed")
    head(bash).click()
    expect(bash.locator(".px-chat-result")).to_have_text(hostile.AGENT)
    expect(bash.locator(".px-chat-result")).to_have_class(re.compile(r"\bis-error\b"))
    # The Edit's diff and its rule.
    added = [line for line in hostile.CONTENT.split("\n") if line]
    expect(edit.locator(".px-chat-dl.is-add .px-chat-dl-text")).to_have_text(added)
    expect(edit.locator(".px-chat-perm-rulename")).to_have_text(f"Bash({hostile.AGENT})")
    edit.locator(".px-chat-perm-allow").click()
    # The MCP tool's prompt names it and shows its input; denied with a note.
    mcp = card(page, "toolu_h_mcp")
    expect(mcp).to_have_class(re.compile(r"\bis-waiting\b"))
    expect(mcp.locator(".px-chat-tool-name")).to_have_text(hostile.TOOL)
    expect(mcp.locator(".px-chat-perm-ask")).to_have_text(f"Allow this {hostile.TOOL} call?")
    expect(mcp.locator(".px-chat-perm-cmd")).to_have_text(json.dumps({"query": hostile.AGENT}, indent=2))
    mcp.get_by_role("textbox", name="Note for Claude with the denial (optional)").fill(hostile.NOTE)
    mcp.locator(".px-chat-deny").click()
    expect(chat(page)).to_have_attribute("data-view", "ended")
    expect(mcp.locator(".px-chat-answer")).to_have_text(f"Denied by you · {hostile.NOTE}")
    head(mcp).click()
    expect(mcp.locator(".px-chat-result")).to_have_text(hostile.NOTE)
    # No element was made from any of it: no link, image, script, frame or bold, no handler, no source, and
    # no attribute holds any of it.
    made = page.evaluate(MADE_ATTRS, CHAT)
    assert not {e["tag"] for e in made} & NEVER_MADE, made
    assert not [e for e in made if any(n.startswith("on") for n, _ in e["attrs"])], made
    assert not [e for e in made if {"src", "srcdoc", "href"} & {n for n, _ in e["attrs"]}], made
    assert not [e for e in made if any("<" in v or "alert" in v for _, v in e["attrs"])], made
    page.wait_for_timeout(300)
    assert dialogs == []
    paths = [urlparse(url) for url in asked]
    assert not [p for p in paths if p.hostname != "127.0.0.1"], asked
    assert not [p for p in paths if not p.path.startswith(("/api/", "/vendor/fonts/"))], asked
    assert not loaded.errors and not loaded.outside_requests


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


@pytest.mark.parametrize("flow", ["a turn", "the errors", "tools and modes"])
def test_every_chat_control_is_reachable_and_named(open_page, page, projects_dir, fake_sdk, flow):
    """Each state v0.6 and v0.7 build: a new session, a turn running and ended (`a turn`); an SDK failure and
    the API-key refusal in the conversation (`the errors`: a session's client stays until it fails, so the
    failures play on a session of their own); tool cards, two prompts waiting inside their Agent cards, the
    mode menu and the confirmation of Bypass permissions (`tools and modes`, D-045)."""
    page.add_init_script(MARK_LISTENERS)
    if flow == "the errors":
        fake_sdk.script("raises_mid_turn", "api_key")
    elif flow == "tools and modes":
        fake_sdk.script("subagents")
    loaded = open_stoa(open_page, page, projects_dir)

    def check(state: str) -> None:
        box, chip, button = prompt_box(page), mode_chip(page), send_button(page)
        expect(box).to_have_count(1)
        expect(button).to_have_count(1)
        assert tab_to(page, box), f"{state}: the prompt box is not reached with Tab"
        page.keyboard.press("Tab")
        assert chip.evaluate("(el) => el === document.activeElement"), f"{state}: the mode follows the box"
        page.keyboard.press("Tab")
        focused = button.evaluate("(el) => el === document.activeElement")
        assert focused, f"{state}: Send does not follow the mode"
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
    elif flow == "the errors":
        send(page, "First.")
        expect(page.locator(f"{CHAT} .px-chat-errbox")).to_have_count(1)
        expect(chat(page)).to_have_attribute("data-view", "ended")
        check("sdk failure")
        send(page, "Second.")
        expect(page.locator(f"{CHAT} .px-chat-errbox")).to_have_count(2)
        expect(chat(page)).to_have_attribute("data-view", "ended")
        check("refusal")
    else:
        send(page, "Ask two helpers.")
        expect(waiting(page)).to_have_count(2)
        check("prompts")
        # A card's header, each prompt's buttons and note are reached with Tab, and answer from the keyboard.
        grep = card(page, "toolu_docs_grep")
        assert tab_to(page, head(grep)), "a card's header is not reached with Tab"
        page.keyboard.press("Enter")
        expect(grep.locator(".px-chat-result")).to_have_text("README.md")
        for target in ("toolu_docs_ls", "toolu_tests_run"):
            allow = card(page, target).get_by_role("button", name="Allow", exact=True)
            assert tab_to(page, allow), f"{target}: Allow is not reached with Tab"
            note = card(page, target).get_by_role("textbox", name=NOTE)
            assert tab_to(page, note), f"{target}: the note is not reached with Tab"
        allow = card(page, "toolu_tests_run").get_by_role("button", name="Allow", exact=True)
        assert tab_to(page, allow)
        page.keyboard.press("Enter")
        expect(waiting(page)).to_have_count(1)
        allow = card(page, "toolu_docs_ls").get_by_role("button", name="Allow", exact=True)
        assert tab_to(page, allow)
        page.keyboard.press("Space")
        expect(chat(page)).to_have_attribute("data-view", "ended")
        check("tool cards")
        # The mode menu, opened and answered from the keyboard.
        assert tab_to(page, mode_chip(page))
        page.keyboard.press("Enter")
        expect(mode_menu(page)).to_be_visible()
        assert page.evaluate(UNREACHABLE, CHAT) == [], "the mode menu"
        for name in ("Default", "Accept edits", "Plan", "Bypass permissions"):
            assert tab_to(page, mode_menu(page).get_by_role("button", name=re.compile("^" + name))), name
        page.keyboard.press("Enter")
        expect(bypass_dialog(page)).to_be_visible()
        keep = bypass_dialog(page).get_by_role("button", name="Keep Default")
        expect(keep).to_be_focused()
        assert page.evaluate(UNREACHABLE, ".px-scrim") == [], "the confirmation"
        page.keyboard.press("Tab")
        expect(bypass_dialog(page).get_by_role("button", name="Bypass permissions")).to_be_focused()
        page.keyboard.press("Shift+Tab")
        page.keyboard.press("Enter")
        expect(bypass_dialog(page)).to_have_count(0)
        expect(mode_chip(page)).to_have_text("Default")
    assert not loaded.errors
