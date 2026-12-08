"""The design drift report: every screen next to its handoff screenshot, with the differing pixels marked.

    uv run python -m tests.design.report               # every screen, both themes: an HTML report
    uv run python -m tests.design.report --only spec   # the screens whose key holds "spec"
    uv run python -m tests.design.report --theme dark
    uv run python -m tests.design.report --lower       # lower each baseline the page now beats
    uv run python -m tests.design.report --record      # add each new screen's baseline, drop old ones
    uv run python -m tests.design.report --only KEY --raise D-041   # raise, by the owner's decision

The page is served as the tests serve it, by a server of its own on `127.0.0.1` with a temporary home, and
each screen of the project list and the window is rendered in its server state (`tests/design/states.py`),
as the drift test renders it. The report is written to a new temporary folder (or `--out`), and its path
is printed. A baseline is never raised without `--raise` and the id of the owner's decision in the decision
log, which is kept in `drift.json` (TESTING.md §The design checks).
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

from tests.conftest import LiveServer, serve
from tests.design import states
from tests.design.drift import BASELINES, TITLE_BAR, VIEWPORT, load_baselines, measure
from tests.design.screens import SCREENS, THEMES, Screen
from tests.fakes.sdk import FakeSDK
from tests.page.conftest import InFlight, chrome_installed, visit

THRESHOLD = 40  # a channel difference above this counts; written into drift.json by --record
TOLERANCE = 0.5  # percentage points either side of a baseline; written into drift.json by --record


@contextmanager
def served() -> Iterator[LiveServer]:
    """The page served as the tests serve it (`live_server`, through `tests.conftest.serve`): a launch on
    `127.0.0.1` at a port the system chose, with a home and a projects folder of its own in a temporary
    folder, the test's controls in front of it, git kept off the network (`states.offline_git`), and the
    fake Agent SDK client for the chat's states, so no `claude` CLI starts; stopped at the end."""
    with tempfile.TemporaryDirectory(prefix="praxora-design-home-") as tmp:
        home = Path(tmp)
        with states.offline_git(home):
            server = serve(home, home / "projects", fake=FakeSDK())
            try:
                yield server
            finally:
                states.reset(server)
                server.stop()


def goto(page: Page, inflight: InFlight, server: LiveServer, screen: Screen, query: str) -> None:
    """Load the page with `query` in `screen`'s server state, as the drift test's `design_state` does."""

    def opener(q: str, *, settle: bool = True) -> None:
        visit(page, server.url, server.token, q, inflight if settle else None)

    states.load(server, page, screen.state, query, opener)


def write_baselines(data: dict) -> None:
    """drift.json with one line per screen, so a change to a baseline is one line of a diff."""
    lines = [
        "{",
        f'  "threshold": {data["threshold"]},',
        f'  "tolerance": {data["tolerance"]},',
        '  "screens": {',
    ]
    items = sorted(data["screens"].items())
    for i, (key, b) in enumerate(items):
        comma = "," if i < len(items) - 1 else ""
        lines.append(f'    "{key}": {{"recorded": {b["recorded"]}, "baseline": {b["baseline"]}}}{comma}')
    lines += ["  },", '  "raised": ' + json.dumps(data["raised"], indent=2).replace("\n", "\n  "), "}", ""]
    BASELINES.write_text("\n".join(lines))


def status(got: float, base: dict | None, tolerance: float) -> str:
    if base is None:
        return "new"
    if got > base["baseline"] + tolerance:
        return "above"
    if got < base["baseline"] - tolerance:
        return "below"
    return "ok"


def page_html(rows: list[dict]) -> str:
    def row_line(r):
        b = r["baseline"] if r["baseline"] is not None else "—"
        return (
            f'<tr class="{r["status"]}"><td><a href="#{r["id"]}">{html.escape(r["key"])}</a></td>'
            f"<td>{r['drift']:.2f}</td><td>{b}</td><td>{r['status']}</td></tr>"
        )

    def section(r):
        return f"""
<section id="{r["id"]}">
  <h2>{html.escape(r["key"])} <span class="{r["status"]}">{r["drift"]:.2f}% · baseline {r["baseline"]} ·
  {r["status"]}</span></h2>
  <p class="q">?{html.escape(r["query"])}</p>
  <div class="three">
    <figure><figcaption>Handoff</figcaption><a href="{r["shot"]}"><div class="crop">
      <img src="{r["shot"]}" style="margin-top:-{TITLE_BAR}px"></div></a></figure>
    <figure><figcaption>Page</figcaption><a href="{r["page"]}"><img src="{r["page"]}"></a></figure>
    <figure><figcaption>Differing pixels</figcaption>
      <a href="{r["diff"]}"><img src="{r["diff"]}"></a></figure>
  </div>
</section>"""

    worst = sorted(rows, key=lambda r: -r["drift"])
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Praxora — design drift</title>
<style>
body {{ font: 13px/1.5 system-ui, sans-serif; margin: 24px; background: Canvas; color: CanvasText; }}
table {{ border-collapse: collapse; margin-bottom: 32px; }} td {{ padding: 2px 12px 2px 0; }}
.above {{ color: #d33; font-weight: 600; }} .below {{ color: #c80; }} .new {{ color: #36c; }}
.q {{ font-family: ui-monospace, monospace; color: GrayText; margin: 0 0 8px; }}
.three {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; }}
figure {{ margin: 0; }} figcaption {{ color: GrayText; }} img {{ width: 100%; display: block; }}
.crop {{ overflow: hidden; aspect-ratio: {VIEWPORT["width"]} / {VIEWPORT["height"]}; }}
section {{ margin-bottom: 40px; }} h2 {{ font-size: 15px; }}
</style></head><body>
<h1>Design drift</h1>
<p>Each screen of the page against its handoff screenshot: the percentage of pixels that differ.
Highest first.</p>
<table><tr><th align=left>Screen</th><th>Drift %</th><th>Baseline</th><th>Status</th></tr>
{"".join(row_line(r) for r in worst)}</table>
{"".join(section(r) for r in worst)}
</body></html>"""


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m tests.design.report", description=__doc__.split("\n\n")[0])
    ap.add_argument("--only", default="", help="only the screens whose key holds this text")
    ap.add_argument("--theme", choices=THEMES)
    ap.add_argument("--out", type=Path, help="the report's folder (default: a new temporary folder)")
    ap.add_argument("--lower", action="store_true", help="lower each baseline the page now beats")
    ap.add_argument(
        "--record", action="store_true", help="add the new screens' baselines, drop unmapped ones"
    )
    ap.add_argument("--raise", dest="decision", metavar="D-###", help="raise the selected screens' baselines")
    args = ap.parse_args(argv)
    if args.decision and (not re.fullmatch(r"D-\d{3,}", args.decision) or not args.only):
        ap.error("--raise takes the decision's id (D-###) and needs --only")

    data = (
        load_baselines()
        if BASELINES.exists()
        else {"threshold": THRESHOLD, "tolerance": TOLERANCE, "screens": {}, "raised": {}}
    )
    out = args.out or Path(tempfile.mkdtemp(prefix="praxora-design-"))
    out.mkdir(parents=True, exist_ok=True)
    chosen: list[tuple[Screen, str]] = [
        (s, t)
        for s in SCREENS
        for t in THEMES
        if (not args.theme or t == args.theme) and args.only in s.key(t)
    ]
    rows = []
    with served() as server, sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome" if chrome_installed() else None)
        page = browser.new_page()
        inflight = InFlight(page)
        blank = browser.new_page()
        for i, (screen, theme) in enumerate(chosen):
            key = screen.key(theme)
            m = measure(
                page,
                blank,
                screen,
                theme,
                lambda q, s=screen: goto(page, inflight, server, s, q),
                data["threshold"],
                heatmap=True,
            )
            name = key.replace("/", "-")
            (out / f"{name}-page.png").write_bytes(m.page_png)
            (out / f"{name}-diff.png").write_bytes(m.heatmap_png)
            base = data["screens"].get(key)
            rows.append(
                {
                    "id": f"s{i}",
                    "key": key,
                    "query": screen.url_query(theme),
                    "drift": m.percent,
                    "baseline": base["baseline"] if base else None,
                    "status": status(m.percent, base, data["tolerance"]),
                    "shot": screen.path(theme).as_uri(),
                    "page": f"{name}-page.png",
                    "diff": f"{name}-diff.png",
                }
            )
            if base is None and args.record:
                data["screens"][key] = {"recorded": m.percent, "baseline": m.percent}
            elif base is not None and args.lower and m.percent < base["baseline"]:
                base["baseline"] = m.percent
            elif base is not None and args.decision:
                base["baseline"] = m.percent
                data["raised"].setdefault(key, []).append(
                    {"to": m.percent, "decision": args.decision, "date": date.today().isoformat()}
                )
        browser.close()
    if args.record:
        keys = {s.key(t) for s in SCREENS for t in THEMES}
        data["screens"] = {k: v for k, v in data["screens"].items() if k in keys}
        data["raised"] = {k: v for k, v in data["raised"].items() if k in keys}
    if args.record or args.lower or args.decision:
        write_baselines(data)

    (out / "index.html").write_text(page_html(rows))
    for r in sorted(rows, key=lambda r: r["key"]):
        print(f"{r['drift']:6.2f}  {str(r['baseline']):>6}  {r['status']:5}  {r['key']}")
    print(f"\n{len(rows)} screens; above their baseline: {sum(r['status'] == 'above' for r in rows)}")
    print(f"Report: {(out / 'index.html').as_uri()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
