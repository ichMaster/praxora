"""How far the page has drifted from the design handoff: the share of pixels that differ from its screenshot.

A screen is rendered at the handoff's size less the window's title bar, which the handoff's screenshots carry
above the header, and compared with the screenshot below that bar. A pixel differs when one of its colour
channels differs by more than `threshold` (0–255); the drift is the percentage of differing pixels.

The comparison runs in the browser on a separate blank page, from the two PNGs' bytes: no image library, and
no request on the page under test. `tests/design/drift.json` holds each screen's baseline (TESTING.md §The
design checks).
"""

from __future__ import annotations

import base64
import json
from dataclasses import dataclass
from pathlib import Path

from playwright.sync_api import Page

from tests.design.screens import Screen

BASELINES = Path(__file__).with_name("drift.json")

WIDTH, HEIGHT = 1440, 900  # the handoff's screenshots
TITLE_BAR = 28  # the window's title bar at the top of every screenshot, above the header
VIEWPORT = {"width": WIDTH, "height": HEIGHT - TITLE_BAR}

COMPARE = """
async ({ shot, page, top, threshold, heatmap }) => {
  const load = (b64) => {
    const bin = atob(b64);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    return createImageBitmap(new Blob([bytes], { type: 'image/png' }));
  };
  const [a, b] = await Promise.all([load(shot), load(page)]);
  const w = b.width, h = b.height;
  const pixels = (img, sy) => {
    const c = new OffscreenCanvas(w, h);
    const x = c.getContext('2d');
    x.drawImage(img, 0, sy, w, h, 0, 0, w, h);
    return x.getImageData(0, 0, w, h);
  };
  const A = pixels(a, top).data;
  const P = pixels(b, 0);
  const B = P.data;
  let n = 0;
  for (let i = 0; i < A.length; i += 4) {
    const d = Math.max(Math.abs(A[i] - B[i]), Math.abs(A[i + 1] - B[i + 1]), Math.abs(A[i + 2] - B[i + 2]));
    if (d > threshold) {
      n++;
      if (heatmap) { B[i] = 255; B[i + 1] = 48; B[i + 2] = 96; }
    } else if (heatmap) {
      const g = (B[i] + B[i + 1] + B[i + 2]) / 3 * 0.3;
      B[i] = B[i + 1] = B[i + 2] = g;
    }
  }
  const out = { percent: (n / (w * h)) * 100, size: [a.width, a.height] };
  if (heatmap) {
    const c = new OffscreenCanvas(w, h);
    c.getContext('2d').putImageData(P, 0, 0);
    const buf = new Uint8Array(await (await c.convertToBlob({ type: 'image/png' })).arrayBuffer());
    let s = '';
    for (let i = 0; i < buf.length; i += 0x8000) {
      s += String.fromCharCode.apply(null, buf.subarray(i, i + 0x8000));
    }
    out.heatmap = btoa(s);
  }
  return out;
}
"""

SCROLL = """
(id) => {
  const card = [...document.querySelectorAll('.px-decisions-card')]
    .find((c) => c.querySelector('.px-decisions-id')?.textContent === id);
  if (!card) return false;
  const list = card.closest('.px-scroll');
  list.scrollTop += card.getBoundingClientRect().top - list.getBoundingClientRect().top - 24;
  return true;
}
"""

# The static page's own screen switcher (the States button, removed in v0.5) is not part of the design.
HIDE_SWITCHER = """
() => document.querySelectorAll('.px-mock, .px-mock-toggle').forEach((e) => { e.style.display = 'none'; })
"""


@dataclass
class Measured:
    percent: float
    page_png: bytes
    heatmap_png: bytes | None = None


def load_baselines() -> dict:
    return json.loads(BASELINES.read_text())


def render(page: Page, screen: Screen, theme: str, load) -> bytes:
    """The page's own pixels for one screen: `load(query)` opens the page (the `open_page` fixture)."""
    page.set_viewport_size(VIEWPORT)
    load(screen.url_query(theme))
    page.evaluate("document.fonts.ready.then(() => true)")
    page.evaluate(HIDE_SWITCHER)
    if screen.scroll:
        assert page.evaluate(SCROLL, screen.scroll), f"{screen.shot}: no Decisions card {screen.scroll}"
    return page.screenshot(animations="disabled", caret="hide")


def compare(blank: Page, shot_png: bytes, page_png: bytes, threshold: int, heatmap: bool = False) -> Measured:
    """Compare one screenshot with the page's pixels on `blank`, a page that loads nothing."""
    out = blank.evaluate(
        COMPARE,
        {
            "shot": base64.b64encode(shot_png).decode(),
            "page": base64.b64encode(page_png).decode(),
            "top": TITLE_BAR,
            "threshold": threshold,
            "heatmap": heatmap,
        },
    )
    assert out["size"] == [WIDTH, HEIGHT], (
        f"a handoff screenshot of {out['size']}, expected {[WIDTH, HEIGHT]}"
    )
    hm = base64.b64decode(out["heatmap"]) if heatmap else None
    return Measured(round(out["percent"], 2), page_png, hm)


def measure(
    page: Page, blank: Page, screen: Screen, theme: str, load, threshold: int, heatmap=False
) -> Measured:
    return compare(
        blank, screen.path(theme).read_bytes(), render(page, screen, theme, load), threshold, heatmap
    )
