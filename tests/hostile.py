"""The hostile strings the page tests render (specification/TESTING.md §How the page is tested).

One set of strings written to break the rule that data is never rendered as HTML. `hostile_repo` puts them
into a git repository where git and the file system accept them (`tests/conftest.py`); from v0.6 the fake SDK
sends them in agent replies and tool calls. A page test renders them and checks that no element was made from
them, no dialog opened and no request left the page and the server.

Each string is plain data: a test compares the text the page shows with it, character for character.
"""

from __future__ import annotations

#: A project, folder and file name: an image whose error handler runs script. No `/`, so a folder may bear it.
NAME = "<img src=x onerror=alert(1)>"

#: File content and a diff: a script element, and the end of a textarea it might sit in.
CONTENT = "<script>alert(1)</script>\n</textarea><img src=x onerror=alert(2)>\n"

#: Markdown with raw HTML, a `javascript:` link and an image with an `onerror` attribute (v0.8).
MARKDOWN = (
    "# Notes\n\n"
    "<b onclick=alert(3)>raw HTML</b>\n\n"
    "[a link](javascript:alert(4))\n\n"
    '![an image](x" onerror="alert(5))\n'
)

#: A commit message with HTML.
COMMIT = '<img src=x onerror=alert("commit")> & a <b>bold</b> subject'

#: An author's name. git drops `<` and `>` from a name, and quotes from its ends, so it carries an entity and
#: quotes inside: shown as text, `&lt;` stays four characters.
AUTHOR = "Mallory &lt;script&gt; \"O'Brien\" & Co"

#: A branch name git accepts: no space, so the tag's attributes are joined by `/`.
BRANCH = "<svg/onload=alert(1)>"

#: A tag name git accepts.
TAG = "<img/src=x/onerror=alert(1)>"

#: Terminal output that sets the window's title and writes a link (OSC 0 and OSC 8; v0.10).
TERMINAL = "\x1b]0;<img src=x onerror=alert(6)>\x07\x1b]8;;javascript:alert(7)\x07click\x1b]8;;\x07\n"

#: An agent reply, a tool input and a tool result with HTML (v0.6, v0.7).
AGENT = "<script>alert(8)</script><iframe srcdoc='<script>alert(9)</script>'></iframe>"

#: A tool's name with HTML: an MCP server's tool, named by whoever wrote the server (v0.7). The chat's
#: `hostile_tools` script calls it, runs a Bash command that is `AGENT`, whose result is `AGENT` too, and asks
#: for an Edit whose new text is `CONTENT`, with a rule whose content is `AGENT`.
TOOL = "mcp__notes__<img src=x onerror=alert(10)>"

#: A note the owner types with a denial: shown back as text on the card and in the denied call's result.
NOTE = "<b onmouseover=alert(11)>not now</b>"

#: An agent reply with images from outside the page: a Markdown image and an HTML one with a remote source,
#: each a request to another host if it became an element (v0.6).
REMOTE_IMAGE = (
    "![a tracking pixel](https://tracker.invalid/pixel.png)\n\n"
    '<img src="https://tracker.invalid/raw.png" alt="raw">\n'
)

#: The agent's hostile reply of the chat (`tests/fakes/scripts/hostile.json` streams it in these parts): HTML,
#: Markdown with raw HTML, a `javascript:` link, an image with an `onerror` attribute and remote images.
REPLY = (AGENT, "\n\n", MARKDOWN, "\n", REMOTE_IMAGE)

#: Every string, for a test that renders them all.
ALL = (NAME, CONTENT, MARKDOWN, COMMIT, AUTHOR, BRANCH, TAG, TERMINAL, AGENT, TOOL, NOTE, REMOTE_IMAGE)
