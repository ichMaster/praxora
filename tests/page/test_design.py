"""The page keeps to the design handoff (TESTING.md §The design checks): its tokens, its base sheet, its
fonts, its icons and its sizes. Any deviation fails; the drift against the screenshots is
`test_design_drift.py`.
"""

from __future__ import annotations

import re

import pytest

from tests.design.checks import (
    FONTS,
    NOCTURNE_IMPORT,
    NOCTURNE_NOTE,
    TOKENS,
    WEB,
    colour_literals,
    handoff_dirs,
    nocturne_sheets,
    page_sources,
    rendered_problems,
)
from tests.design.drift import VIEWPORT
from tests.design.screens import FIRST, SECOND

PANELS = re.findall(r'<script src="panels/(\w+)\.js">', (WEB / "index.html").read_text())

# ── the files ────────────────────────────────────────────────────────────────────────────────────────


def test_the_tokens_are_the_handoffs():
    assert len(handoff_dirs()) >= 2
    for handoff in handoff_dirs():
        assert (WEB / "tokens.css").read_bytes() == (handoff / TOKENS).read_bytes(), handoff.name


def test_nocturne_is_the_handoffs_without_its_font_import():
    sheets = nocturne_sheets()
    assert len(sheets) >= 2
    vendored = (WEB / "vendor" / "nocturne" / "styles.css").read_text().splitlines()
    for sheet in sheets:
        lines = sheet.read_text().splitlines()
        assert NOCTURNE_IMPORT in lines, f"{sheet}: the import the page removes is not there"
        assert vendored == [NOCTURNE_NOTE] + [line for line in lines if line != NOCTURNE_IMPORT], sheet


def test_no_colour_is_written_outside_the_tokens():
    sources = page_sources()
    assert any(f.name == "style.css" for f in sources) and any(f.parent.name == "panels" for f in sources)
    found = {f.relative_to(WEB).as_posix(): colour_literals(f.read_text()) for f in sources}
    assert not {k: v for k, v in found.items() if v}


@pytest.mark.parametrize(
    "text",
    ["color: #fff;", "background: rgba(0, 0, 0, .4)", "border: 1px solid white", "style: 'color:red'"],
)
def test_the_colour_check_catches_a_literal(text):
    """The check itself: each kind of literal is caught, so a clean result means something."""
    assert colour_literals(text)


@pytest.mark.parametrize(
    "text",
    [
        "color: var(--px-text);",
        "white-space: nowrap;",
        "color-mix(in srgb, var(--px-accent) 8%, transparent)",
        "h('a', { href: '#' + id })",
        "'{g}text{/} → a green segment'",
    ],
)
def test_the_colour_check_allows_tokens_and_words(text):
    assert not colour_literals(text)


#: Code in two languages, rendered with PX.markdown, and the token each highlight.js class takes its colour
#: from (style.css). A class not listed takes its listed prefix's (`hljs-title class_ inherited__`), or else
#: the colour around it.
CODE = (
    '```python\n@app.get("/x")\ndef greet(name: str) -> int:\n    # a comment\n'
    "    return len(name) + 42\n```\n\n"
    '```javascript\nconst f = (a) => { return a ? "y" : null; };\nclass Box extends Map {}\n```\n\n'
    "```sql\nSELECT a + 1 FROM t WHERE b = 'x';\n```\n\n"
    '```json\n{"a": [1, true, null]}\n```\n'
)
HL_TOKENS = {
    "hljs-keyword": "--hl-keyword",
    "hljs-meta": "--hl-keyword",
    "hljs-string": "--hl-string",
    "hljs-number": "--hl-number",
    "hljs-literal": "--hl-number",
    "hljs-comment": "--hl-comment",
    "hljs-title function_": "--hl-function",
    "hljs-built_in": "--hl-type",
    "hljs-title class_": "--hl-type",
    "hljs-attr": "--hl-type",
    "hljs-punctuation": "--hl-punct",
    "hljs-operator": "--hl-punct",
}

# For each theme: each highlighted span's class, its colour, and the colour of each token and of the code.
HL_COLOURS = """
({ code, tokens, theme }) => {
  document.documentElement.setAttribute('data-theme', theme);
  document.getElementById('hl-test')?.remove();
  const box = document.createElement('div');
  box.id = 'hl-test';
  box.append(PX.markdown(code));
  document.body.append(box);
  const probe = (value) => {
    const s = document.createElement('span');
    s.style.color = value;
    box.append(s);
    const c = getComputedStyle(s).color;
    s.remove();
    return c;
  };
  const want = Object.fromEntries(tokens.map((t) => [t, probe(`var(${t})`)]));
  const colour = (el) => getComputedStyle(el).color;
  const spans = [...box.querySelectorAll('.px-md-code span')]
    .map((s) => [s.className, colour(s), colour(s.parentElement)]);
  return { want, spans };
}
"""


def hl_token(cls: str) -> str | None:
    """The token a highlight.js class takes its colour from: its own, or its longest listed prefix's."""
    keys = [k for k in HL_TOKENS if cls == k or cls.startswith(k + " ")]
    return HL_TOKENS[max(keys, key=len)] if keys else None


def test_highlighted_code_takes_its_colours_from_the_tokens(open_page):
    """Plan row #53: highlight.js's spans are coloured by the --hl-* tokens in both themes; no highlight.js
    theme sheet is vendored or loaded, and markdown.js writes no colour (the check above covers style.css)."""
    vendored = WEB / "vendor" / "highlight"
    assert (vendored / "highlight.min.js").is_file() and not list(vendored.rglob("*.css"))
    links = re.findall(r'<link [^>]*href="([^"]+)"', (WEB / "index.html").read_text())
    assert not [href for href in links if "highlight" in href]
    assert not colour_literals((WEB / "markdown.js").read_text())

    loaded = open_page()
    sheets = loaded.page.evaluate("() => [...document.styleSheets].map((s) => s.href || '')")
    assert not [s for s in sheets if "highlight" in s]
    tokens = sorted(set(HL_TOKENS.values()))
    seen = set()
    for theme in ("dark", "light"):
        got = loaded.page.evaluate(HL_COLOURS, {"code": CODE, "tokens": tokens, "theme": theme})
        assert len(set(got["want"].values())) == len(tokens), f"{theme}: two --hl-* tokens share a colour"
        for cls, colour, around in got["spans"]:
            token = hl_token(cls)
            expected = got["want"][token] if token else around
            source = token or "the code around it"
            assert colour == expected, f"{theme}: .{cls} is {colour}, {source} is {expected}"
            seen.add(cls)
    # The sample makes every class the mapping names, so each mapping was checked in both themes.
    assert set(HL_TOKENS) <= seen, set(HL_TOKENS) - seen
    assert not loaded.errors and not loaded.outside_requests


def test_the_page_declares_only_the_handoffs_fonts():
    faces = re.findall(r'font-family:\s*"([^"]+)"', (WEB / "vendor" / "fonts" / "fonts.css").read_text())
    assert set(faces) == set(FONTS)
    tokens = (WEB / "tokens.css").read_text()
    assert '--px-font-ui: "Inter"' in tokens and '--px-font-mono: "JetBrains Mono"' in tokens
    for f in page_sources():
        for family in re.findall(r"font-family:\s*([^;'\"}]+)", f.read_text()):
            assert family.strip().startswith(("var(--px-font", "inherit")), f"{f.name}: font-family {family}"


# ── the rendered page ────────────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("panel", PANELS)
def test_every_state_uses_the_handoffs_fonts_and_icons(open_page, panel):
    first = open_page(f"screen={panel}")
    states = first.page.evaluate("(id) => PX.panels[id].states.map((s) => s[0])", panel)
    failures = {}
    for view in states:
        found = rendered_problems(open_page(f"screen={panel}&view={view}").page)
        if found:
            failures[view] = found
    assert not failures, failures


@pytest.mark.parametrize(
    "query", ["layout=menu", "layout=full", "thememenu=1", "screen=projects", "conn=gone"]
)
def test_the_window_uses_the_handoffs_fonts_and_icons(open_page, query):
    assert not rendered_problems(open_page(query).page)


def test_the_icon_check_catches_a_missing_glyph(open_page, page):
    """The check itself: an icon name Phosphor does not have is reported."""
    loaded = open_page("screen=chat&view=running")
    page.evaluate(
        "() => { const i = document.createElement('i'); i.className = 'ph ph-no-such-icon'; "
        "document.body.append(i); }"
    )
    assert any("ph-no-such-icon" in p for p in rendered_problems(loaded.page))


def test_the_font_check_catches_another_font(open_page, page):
    loaded = open_page("screen=chat&view=running")
    page.evaluate(
        "() => { const s = document.createElement('span'); s.textContent = 'x'; "
        "s.style.fontFamily = 'Georgia'; document.body.append(s); }"
    )
    assert any('"Georgia"' in p for p in rendered_problems(loaded.page))


# ── the sizes ────────────────────────────────────────────────────────────────────────────────────────

# Each size as the handoff's README gives it: (handoff, README line, query, selector, dimension, px). The
# README line is checked to hold the number, so a row cannot cite a line that does not say it.
SIZES = [
    (FIRST, 31, "screen=chat&view=running", ".px-header", "height", 40),
    (FIRST, 33, "conn=lost", ".px-banner", "height", 30),
    (FIRST, 34, "screen=chat&view=running", ".px-rail", "width", 68),
    (FIRST, 52, "conn=gone", ".px-gone-card", "width", 460),
    (FIRST, 56, "screen=chat&view=running", ".px-rail-item", "height", 50),
    (FIRST, 64, "screen=chat&view=running", ".px-toolbar", "height", 40),
    (FIRST, 65, "screen=run&view=active", ".px-side-head", "height", 40),
    (FIRST, 107, "screen=chat&view=running", ".px-chat-todo", "width", 232),
    (FIRST, 111, "screen=chat&view=bypass", ".dialog", "width", 500),
    (FIRST, 117, "screen=files&view=code", ".px-files-tree", "width", 272),
    (FIRST, 132, "screen=commits&view=commit", ".px-commits-list", "width", 412),
    (FIRST, 139, "screen=terminal&view=running", ".px-terminal-bar", "height", 40),
    (FIRST, 145, "screen=documents&view=doc", ".px-documents-nav", "width", 296),
    (FIRST, 167, "screen=run&view=active", ".px-run-list", "width", 272),
    (FIRST, 178, "layout=full", ".px-dock-left", "width", 300),
    (FIRST, 178, "layout=full", ".px-dock-right", "width", 460),
    (FIRST, 178, "layout=full", ".px-dock-bottom", "height", 250),
    (SECOND, 40, "screen=pipeline&view=update", ".px-pipeline-tile", "width", 38),
    (SECOND, 46, "screen=pipeline&view=plan", ".px-pipeline-dialog", "width", 780),
    (SECOND, 55, "screen=spec&view=held-table", ".px-spec-side", "width", 272),
]


def readme_line(handoff: str, line: int) -> str:
    readme = next(d for d in handoff_dirs() if d.name == f"design_handoff_praxora_{handoff}") / "README.md"
    return readme.read_text().splitlines()[line - 1]


@pytest.mark.parametrize(("handoff", "line", "query", "selector", "dimension", "px"), SIZES)
def test_a_size_is_the_handoffs(open_page, page, handoff, line, query, selector, dimension, px):
    assert re.search(rf"(?<!\d){px}(?!\d)", readme_line(handoff, line)), (
        f"README {handoff}:{line} has no {px}"
    )
    page.set_viewport_size(VIEWPORT)
    loaded = open_page(query)
    sizes = loaded.page.eval_on_selector_all(
        selector, f"els => els.map((e) => e.getBoundingClientRect().{dimension})"
    )
    assert sizes, f"no {selector} in {query}"
    assert set(sizes) == {px}, (
        f"{selector} {dimension}: {sizes}, the handoff says {px} (README {handoff}:{line})"
    )


@pytest.mark.parametrize(("handoff", "line"), [(FIRST, 182), (SECOND, 32)])
def test_the_main_area_is_compact_below_760px(open_page, page, handoff, line):
    assert "760px" in readme_line(handoff, line)
    rail = 68
    for width, compact in [(rail + 759, True), (rail + 760, False)]:
        page.set_viewport_size({"width": width, "height": VIEWPORT["height"]})
        loaded = open_page("screen=files&view=code")
        cls = loaded.page.get_attribute(".px-main .px-panel-host", "class")
        assert ("px-compact" in cls.split()) is compact, f"main area {width - rail}px: {cls}"


def test_side_docks_are_compact_and_the_bottom_dock_is_not(open_page):
    """The first handoff's README line 182: the compact layout in side docks."""
    assert "side docks" in readme_line(FIRST, 182)
    loaded = open_page("layout=full")
    for side, compact in [("left", True), ("right", True), ("bottom", False)]:
        cls = loaded.page.get_attribute(f".px-dock-{side} .px-panel-host", "class")
        assert ("px-compact" in cls.split()) is compact, f"{side} dock: {cls}"
