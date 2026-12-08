"""`PX.markdown` (PRAX-022): the page's Markdown for the agent's replies, rendered on the served page.

markdown-it and highlight.js are vendored (`app/web/vendor/`); `app/web/markdown.js` builds the nodes from
markdown-it's tokens and highlight.js's token tree, so no text is ever parsed as HTML (TESTING.md §How the
page is tested: no data as HTML). The Chat panel uses it from PRAX-023; here the renderer runs on the loaded
page.
"""

from __future__ import annotations

from tests import hostile

# The resources the page loaded, but its own font files: a heading's weight may load one.
COUNT = "(fonts) => performance.getEntriesByType('resource').filter((e) => !e.name.startsWith(fonts)).length"

# Render `text` with PX.markdown into a box of its own and return what the box holds: each element's tag,
# classes, attributes and text, in document order, and the box's text.
RENDER = """
(text) => {
  document.getElementById('md-test')?.remove();
  const box = document.createElement('div');
  box.id = 'md-test';
  box.append(PX.markdown(text));
  document.body.append(box);
  const els = [...box.querySelectorAll('*')].map((el) => ({
    tag: el.tagName.toLowerCase(),
    cls: el.className,
    attrs: [...el.attributes].map((a) => a.name),
    href: el.getAttribute('href'),
    target: el.getAttribute('target'),
    rel: el.getAttribute('rel'),
    align: el.style.textAlign,
    lang: el.dataset.lang || null,
    text: el.textContent,
  }));
  return { els, text: box.textContent };
}
"""

#: Links an agent reply may carry that would run VS Code's URL handler: each with the text it must show.
VSCODE_LINKS = {
    "[clone it](vscode://vscode.git/clone?url=https%3A%2F%2Fexample.com%2Fevil.git)": "clone it",
    "[open the file](vscode://file/Users/someone/.ssh/config)": "open the file",
}

#: Every element PX.markdown may make.
ALLOWED = {
    "div", "span", "p", "h1", "h2", "h3", "h4", "h5", "h6", "ul", "ol", "li", "blockquote", "table", "thead",
    "tbody", "tr", "th", "td", "em", "strong", "s", "a", "code", "pre", "hr", "br",
}

SAMPLE = """# Title

## Sub

Some *em* and **strong** text with `code`, ~~gone~~ and a [link](https://example.com/x).

- one
- two

3. third
4. fourth

> quoted

| A | B |
|:--|--:|
| 1 | 2 |

```python
def greet(name):
    # a comment
    return "hi " + name + str(42)
```

```nosuchlanguage
<b>as text</b>
```
"""


def tags(found: dict, tag: str) -> list[dict]:
    return [e for e in found["els"] if e["tag"] == tag]


def test_markdown_renders_its_elements(open_page):
    loaded = open_page()
    found = loaded.page.evaluate(RENDER, SAMPLE)

    assert [e["text"] for e in tags(found, "h1")] == ["Title"]
    assert [e["text"] for e in tags(found, "h2")] == ["Sub"]
    assert [e["text"] for e in tags(found, "em")] == ["em"]
    assert [e["text"] for e in tags(found, "strong")] == ["strong"]
    assert [e["text"] for e in tags(found, "s")] == ["gone"]
    assert [e["text"] for e in tags(found, "code") if "px-md-icode" in e["cls"]] == ["code"]
    [link] = tags(found, "a")
    assert (link["text"], link["href"], link["target"]) == ("link", "https://example.com/x", "_blank")
    assert "noopener" in link["rel"]
    [ul], [ol] = tags(found, "ul"), tags(found, "ol")
    assert (ul["text"], ol["text"]) == ("onetwo", "thirdfourth")
    assert [e["text"] for e in tags(found, "li")] == ["one", "two", "third", "fourth"]
    assert "start" in ol["attrs"]
    assert [e["text"].strip() for e in tags(found, "blockquote")] == ["quoted"]
    assert [(e["text"], e["align"]) for e in tags(found, "th")] == [("A", "left"), ("B", "right")]
    assert [e["text"] for e in tags(found, "td")] == ["1", "2"]

    blocks = [e for e in found["els"] if "px-md-codeblock" in e["cls"]]
    assert [b["lang"] for b in blocks] == ["python", "nosuchlanguage"]
    codes = [e for e in found["els"] if e["tag"] == "code" and "px-md-code" in e["cls"].split()]
    assert codes[0]["text"] == 'def greet(name):\n    # a comment\n    return "hi " + name + str(42)'
    assert "language-python" in codes[0]["cls"]
    spans = {e["cls"]: e["text"] for e in found["els"] if e["tag"] == "span" and e["cls"].startswith("hljs-")}
    assert spans["hljs-keyword"] in ("def", "return")
    assert spans["hljs-title function_"] == "greet"
    assert spans["hljs-comment"] == "# a comment"
    assert spans["hljs-string"] == '"hi "'
    assert spans["hljs-number"] == "42"
    # A language highlight.js does not know is plain text: its HTML stays text, with no span.
    assert codes[1]["text"] == "<b>as text</b>"
    assert "hljs-" not in " ".join(e["cls"] for e in found["els"] if e["text"] == "<b>as text</b>")
    assert not loaded.errors and not loaded.outside_requests


def test_markdown_makes_no_element_from_hostile_input(open_page):
    loaded = open_page()
    page = loaded.page
    dialogs: list[str] = []
    requests: list[str] = []
    page.on("dialog", lambda d: (dialogs.append(d.message), d.dismiss()))
    page.on("request", lambda r: requests.append(r.url))
    fonts = f"{loaded.server.url}/vendor/fonts/"
    before = page.evaluate(COUNT, fonts)

    shown = {}
    for text in (*hostile.ALL, *VSCODE_LINKS):
        found = page.evaluate(RENDER, text)
        made = {e["tag"] for e in found["els"]}
        assert made <= ALLOWED, (text, made - ALLOWED)
        assert not tags(found, "a"), text
        assert not [e for e in found["els"] if any(a.lower().startswith("on") for a in e["attrs"])], text
        assert not [e for e in found["els"] if {"src", "srcdoc", "style"} & set(e["attrs"])], text
        shown[text] = found["text"]

    # A `vscode:` link in a reply is its text: VS Code's URL handler is never one click away from content the
    # agent may have read from a file.
    for text, label in VSCODE_LINKS.items():
        found = page.evaluate(RENDER, text)
        assert [e["text"] for e in found["els"] if "px-md-a-off" in e["cls"]] == [label]
        assert found["text"] == label

    # Each string is shown as its text: unchanged where Markdown leaves it as it is, and with its Markdown
    # read (a heading, the entities decoded) where it is Markdown.
    for text in (hostile.NAME, hostile.COMMIT, hostile.BRANCH, hostile.TAG, hostile.AGENT):
        assert shown[text] == text
    assert shown[hostile.CONTENT] == hostile.CONTENT.rstrip("\n")
    assert shown[hostile.AUTHOR] == "Mallory <script> \"O'Brien\" & Co"
    markdown = shown[hostile.MARKDOWN]
    for part in ("Notes", "<b onclick=alert(3)>raw HTML</b>", "[a link](javascript:alert(4))", "onerror"):
        assert part in markdown
    assert "<img src=x onerror=alert(6)>" in shown[hostile.TERMINAL]

    # The only requests rendering may cause are the page's own font files, for a heading's weight.
    page.evaluate("() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)))")
    assert not dialogs
    assert not [url for url in requests if not url.startswith(fonts)]
    assert page.evaluate(COUNT, fonts) == before
    assert not loaded.errors and not loaded.outside_requests
