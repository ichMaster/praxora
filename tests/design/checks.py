"""The design checks that read the page's files or its rendered DOM (TESTING.md §The design checks)."""

from __future__ import annotations

import re
from pathlib import Path

from tests.design.screens import DESIGN

WEB = Path(__file__).resolve().parents[2] / "app" / "web"

FONTS = ("Inter", "JetBrains Mono")

TOKENS = "praxora-tokens.css"
NOCTURNE_IMPORT = (
    "@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');"
)
NOCTURNE_NOTE = (
    "/* Nocturne (Claude Design system), from the v0 handoff; "
    "the Google Fonts import is removed: the fonts are vendored. */"
)


def handoff_dirs() -> list[Path]:
    return sorted(DESIGN.glob("design_handoff_praxora_*"))


def nocturne_sheets() -> list[Path]:
    return sorted(DESIGN.glob("design_handoff_praxora_*/_ds/nocturne-*/styles.css"))


def page_sources() -> list[Path]:
    """The page's own CSS and JavaScript: everything but the tokens and the vendored libraries."""
    files = [*WEB.glob("*.css"), *WEB.glob("*.js"), *WEB.glob("panels/*.css"), *WEB.glob("panels/*.js")]
    return sorted(f for f in files if f.name != "tokens.css")


# A colour written as a value instead of a token: hex, a colour function with literal numbers, or a named
# colour set on a colour property. `color-mix()` over tokens and `transparent`/`currentColor` are allowed.
COLOUR_LITERALS = [
    re.compile(r"#[0-9a-fA-F]{3,8}\b(?![-\w])"),
    re.compile(r"\b(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch)\(\s*[\d.]"),
    re.compile(
        r"(?:color|background(?:-color)?|border(?:-[a-z]+)*|outline(?:-color)?|fill|stroke|box-shadow|"
        r"text-shadow|text-decoration-color|caret-color|accent-color)\s*:\s*[^;'\"}]*?"
        r"(?<![-\w])(?:white|black|red|green|blue|gray|grey|orange|yellow|purple|pink|silver|navy|teal|"
        r"maroon|olive|lime|aqua|fuchsia|cyan|magenta|gold|brown|violet|indigo)(?![-\w])"
    ),
]


def colour_literals(text: str) -> list[str]:
    found = []
    for lineno, line in enumerate(text.splitlines(), 1):
        for rx in COLOUR_LITERALS:
            found += [f"line {lineno}: {m.group(0)}" for m in rx.finditer(line)]
    return found


# In the browser: each element with text, or a text field, is set in one of the handoff's fonts; each icon
# has a glyph in the vendored Phosphor; every font file loaded.
RENDERED = r"""
async (fonts) => {
  await document.fonts.ready;
  const bad = new Set();
  const name = (el) => el.tagName.toLowerCase()
    + (el.classList.length ? '.' + [...el.classList].join('.') : '');
  const FIELDS = ['text', 'search', 'url', 'email', 'number', 'password', ''];
  for (const el of document.body.querySelectorAll('*')) {
    const field = el.tagName === 'TEXTAREA' || el.tagName === 'SELECT'
      || (el.tagName === 'INPUT' && FIELDS.includes(el.getAttribute('type') || ''));
    const text = [...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim());
    if (field || text) {
      const first = getComputedStyle(el).fontFamily.split(',')[0].trim().replace(/^["']|["']$/g, '');
      if (!fonts.includes(first)) bad.add(`font "${first}" on ${name(el)}`);
    }
    if (el.classList.contains('ph') || el.classList.contains('ph-fill')) {
      const c = getComputedStyle(el, '::before').content;
      if (!c || c === 'none' || c === 'normal' || c === '""') bad.add(`no Phosphor glyph for ${name(el)}`);
    }
  }
  for (const f of document.fonts) {
    if (f.status === 'error') bad.add(`font file not loaded: ${f.family} ${f.weight}`);
  }
  return [...bad];
}
"""


def rendered_problems(page) -> list[str]:
    return page.evaluate(RENDERED, list(FONTS))
