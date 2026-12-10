"""Build the interactive HTML version of AI-SDLC-FACTORY.md into the html/ folder beside it.

    uv run python docs/ai-sdlc/ai_sdlc_html.py

It renders the document's Markdown (the subset the document uses: headings, paragraphs, numbered lists with
their 1.1. points, tables, fenced code, images, links, bold, italic and code), copies the diagrams and the
monitor's screenshots into html/assets/, and writes html/index.html with the data the page's script needs:
the gates, the loops, the roles and the stations, read from the document's own tables, and the clickable
areas of the overview and the flow, placed from the diagrams' layout in ai_sdlc_factory_svg.py. The page's
behaviour is in html/app.js and its look in html/app.css. It needs no server and no network: open
html/index.html in a browser.

Draw the diagrams first (ai_sdlc_factory_svg.py), then build this page, so that it takes the new ones.
"""

from __future__ import annotations

import argparse
import html
import importlib.util
import json
import re
import shutil
import struct
from pathlib import Path

HERE = Path(__file__).parent
SOURCE = HERE / "AI-SDLC-FACTORY.md"
OUT = HERE / "html"
ASSETS = [
    "ai-sdlc-overview.svg",
    "ai-sdlc-flow.svg",
    "ai-software-factory.svg",
    "ai-sdlc-process.svg",
    "monitor-example-run.png",
    "monitor-example-charts.png",
]
SELF_LINK = "](html/index.html)"
ROLE_ABBR = {"Product Owner": "PO", "Solution Architect": "SA", "Engineer": "ENG", "Quality Engineer": "QE"}
ROLE_NAME = {abbr: name for name, abbr in ROLE_ABBR.items()}

# Which table is which, by the start of its header row.
TABLE_KINDS = {
    ("#", "Gate", "Station"): "gates",
    ("#", "Loop"): "loops",
    ("#", "Role", "What they own"): "roles",
    ("#", "Step", "What the AI does"): "steps",
    ("#", "Station", "Product Owner"): "matrix",
    ("#", "Document", "What it holds"): "documents",
    ("#", "Level", "What it is"): "items",
}
ROW_ID = {"gates": "gate", "loops": "loop", "documents": "doc", "items": "item", "matrix": "who"}
BANDS = [
    ("project", "The project", ["0"]),
    ("design", "Specification Design", ["1", "2", "3", "4"]),
    ("factory", "AI Software Factory", ["5", "6", "6b"]),
    ("deploy", "Deploy & Test", ["7", "8", "9"]),
    ("after", "After the epic", ["report-and-reconcile", "after-the-run"]),
    ("change", "At any time", ["CR"]),
]


def load_diagrams():
    """The diagrams' generator, for its layout constants and colours."""
    spec = importlib.util.spec_from_file_location("ai_sdlc_factory_svg", HERE / "ai_sdlc_factory_svg.py")
    if spec is None or spec.loader is None:
        raise SystemExit("ai_sdlc_factory_svg.py is missing beside this script")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def slug(text: str) -> str:
    """The anchor GitHub gives a heading."""
    return re.sub(r"[^\w\- ]", "", text.strip().lower()).replace(" ", "-")


def esc(text: str) -> str:
    return html.escape(text, quote=True)


# ---------------------------------------------------------------- inline Markdown

TERM_RE = re.compile(
    r"(?P<gate>(?<![\w-])G[1-9](?![\w-]))"
    r"|(?P<loop>(?<![\w-])L[1-6](?![\w-]))"
    r"|(?P<abbr>(?<![\w-])(?:PO|SA|ENG|QE)(?![\w-]))"
    r"|(?P<name>(?<![\w-])(?:Product Owner|Solution Architect|Quality Engineer|Engineer)(?!\w))"
    r"|§(?P<sec>\d+(?:\.\d+)?)"
)


class Inline:
    """Renders a line of the document's Markdown; `sections` maps a section number to its anchor."""

    def __init__(self, sections: dict[str, str]) -> None:
        self.sections = sections

    def __call__(self, text: str, terms: bool = True) -> str:
        kept: list[str] = []

        def keep(fragment: str) -> str:
            kept.append(fragment)
            return f"{len(kept) - 1}"

        out = esc(text)
        out = re.sub(r"`([^`]+)`", lambda m: keep(f"<code>{m[1]}</code>"), out)
        out = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: keep(self.link(m[1], m[2])), out)
        out = self.emphasis(out)
        if terms:
            out = TERM_RE.sub(self.term, out)
        while "" in out:
            out = re.sub("(\\d+)", lambda m: kept[int(m[1])], out)
        return out

    @staticmethod
    def emphasis(text: str) -> str:
        text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
        return re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", text)

    def link(self, label: str, href: str) -> str:
        label = self.emphasis(label)
        if href.startswith("#"):
            return f'<a href="{href}">{label}</a>'
        if href.startswith(("http://", "https://")):
            return f'<a href="{href}" target="_blank" rel="noopener">{label}</a>'
        # a file of the repository, beside the document: one folder up from html/
        return f'<a class="file" href="../{href}" target="_blank" rel="noopener">{label}</a>'

    def term(self, m: re.Match) -> str:
        if m["gate"] or m["loop"]:
            kind = "gate" if m["gate"] else "loop"
            return f'<span class="term {kind}" data-term="{m[0]}" tabindex="0">{m[0]}</span>'
        if m["abbr"]:
            a = m["abbr"]
            return f'<span class="term role" data-term="{a}" data-role="{a}" tabindex="0">{a}</span>'
        if m["name"]:
            return f'<span class="rname" data-role="{ROLE_ABBR[m["name"]]}">{m["name"]}</span>'
        anchor = self.sections.get(m["sec"])
        return f'<a class="secref" href="#{anchor}">{m[0]}</a>' if anchor else m[0]


# ---------------------------------------------------------------- blocks


def parse_blocks(lines: list[str]) -> list[tuple]:
    """The document's blocks: ("h", level, text), ("p", text), ("ol", items), ("ul", items),
    ("table", header, rows), ("code", lang, lines), ("img", alt, src)."""
    blocks: list[tuple] = []
    starts = re.compile(r"(#{1,6} |```|\||!\[|\d+\. |- )")
    i, n = 0, len(lines)
    while i < n:
        line = lines[i]
        if not line.strip():
            i += 1
        elif line.startswith("```"):
            lang, body = line[3:].strip(), []
            i += 1
            while i < n and not lines[i].startswith("```"):
                body.append(lines[i])
                i += 1
            blocks.append(("code", lang, body))
            i += 1
        elif m := re.match(r"(#{1,6}) (.*)", line):
            blocks.append(("h", len(m[1]), m[2].strip()))
            i += 1
        elif m := re.fullmatch(r"!\[(.*)\]\((.*)\)", line.strip()):
            blocks.append(("img", m[1], m[2]))
            i += 1
        elif line.startswith("|"):
            rows = []
            while i < n and lines[i].startswith("|"):
                rows.append([cell.strip() for cell in lines[i].strip().strip("|").split("|")])
                i += 1
            blocks.append(("table", rows[0], [r for r in rows[1:] if not set("".join(r)) <= set("-: ")]))
        elif re.match(r"(\d+\. |- )", line):
            ordered = line[0].isdigit()
            items: list[dict] = []
            while i < n and lines[i].strip():
                row = lines[i]
                if m := re.match(r"(\d+)\. (.*)", row) if ordered else re.match(r"- ()(.*)", row):
                    items.append({"n": m[1], "text": [m[2]], "subs": []})
                elif m := re.match(r"\s+(\d+\.\d+)\. (.*)", row):
                    items[-1]["subs"].append({"n": m[1], "text": [m[2]]})
                else:
                    target = items[-1]["subs"][-1] if items[-1]["subs"] else items[-1]
                    target["text"].append(row.strip())
                i += 1
            blocks.append(("ol" if ordered else "ul", items))
        else:
            text = [line.strip()]
            i += 1
            while i < n and lines[i].strip() and not starts.match(lines[i]):
                text.append(lines[i].strip())
                i += 1
            blocks.append(("p", " ".join(text)))
    return blocks


def section_numbers(blocks: list[tuple]) -> dict[str, str]:
    numbers = {}
    for block in blocks:
        if block[0] == "h" and (m := re.match(r"(\d+(?:\.\d+)?)\.? ", block[2])):
            numbers[m[1]] = slug(block[2])
    return numbers


def table_kind(header: list[str]) -> str | None:
    for start, kind in TABLE_KINDS.items():
        if tuple(header[: len(start)]) == start:
            return kind
    return None


def step_key(row: list[str]) -> str:
    """A row of the step table: its number, or for a row without one the slug of its step's name."""
    return row[0] if row[0] not in ("—", "-") else slug(row[1].split(" (")[0])


def row_id(kind: str | None, row: list[str]) -> str | None:
    if kind == "steps":
        return "step-" + step_key(row)
    if kind == "roles":
        m = re.search(r"\((PO|SA|ENG|QE)\)", row[1])
        return "role-" + (m[1] if m else "ai")
    if kind in ROW_ID:
        return f"{ROW_ID[kind]}-{row[0]}"
    return None


# ---------------------------------------------------------------- the page's data


def page_data(tables: dict[str, tuple], inline: Inline) -> dict:
    """The gates, loops, roles and stations, from the document's tables, rendered for the page's script."""

    def cell(text: str, terms: bool = False) -> str:
        return inline(text, terms=terms)

    _, gate_rows = tables["gates"]
    gates = {
        r[0]: {
            "title": f"{r[0]} · {r[1]}",
            "station": cell(r[2]),
            "who": cell(r[3]),
            "check": cell(r[4]),
            "ai": cell(r[5]),
            "fail": cell(r[6]),
        }
        for r in gate_rows
    }
    _, loop_rows = tables["loops"]
    loops = {
        r[0]: {"title": f"{r[0]} · {r[1]}", "start": cell(r[2]), "what": cell(r[3]), "limit": cell(r[4])}
        for r in loop_rows
    }
    _, role_rows = tables["roles"]
    roles = {}
    for r in role_rows:
        if m := re.search(r"\((PO|SA|ENG|QE)\)", r[1]):
            roles[m[1]] = {
                "title": r[1],
                "owns": cell(r[2]),
                "gates": cell(r[3]),
                "questions": cell(r[4]),
                "also": cell(r[5]),
            }
    _, step_rows = tables["steps"]
    matrix_header, matrix_rows = tables["matrix"]
    matrix = {r[0]: r for r in matrix_rows}
    band_of = {key: (band, name) for band, name, keys in BANDS for key in keys}
    stations = []
    for r in step_rows:
        key = step_key(r)
        name, agent = (m[1], m[2]) if (m := re.match(r"(.*?) \((.*)\)$", r[1])) else (r[1], "")
        band, band_name = band_of.get(key, ("after", "After the epic"))
        who = None
        if key in matrix:
            row = matrix[key]
            who = {}
            for col, value in zip(matrix_header[2:], row[2:], strict=True):
                abbr = ROLE_ABBR.get(col, "AI")
                state = "none" if value in ("—", "-") else ("approves" if "**" in value else "helps")
                who[abbr] = {"text": cell(value, terms=True), "state": state}
        stations.append(
            {
                "key": key,
                "label": key if len(key) <= 2 else "",
                "name": name,
                "agent": cell(agent, terms=True),
                "band": band,
                "bandName": band_name,
                # the gates a station passes; the rows after the epic only name them
                "gates": sorted(set(re.findall(r"G[1-9]", r[5]))) if re.fullmatch(r"\d+b?|CR", key) else [],
                "ai": cell(r[2], terms=True),
                "reads": cell(r[3], terms=True),
                "writes": cell(r[4], terms=True),
                "role": cell(r[5], terms=True),
                "jira": cell(r[6], terms=True),
                "who": who,
            }
        )
    order = [key for _, _, keys in BANDS for key in keys]
    stations.sort(key=lambda s: order.index(s["key"]) if s["key"] in order else len(order))
    bands = [{"id": band, "name": name} for band, name, _ in BANDS]
    return {"gates": gates, "loops": loops, "roles": roles, "stations": stations, "bands": bands}


def hotspots(g) -> dict[str, list[dict]]:
    """The clickable areas of the overview and of the flow, in the diagrams' own units."""
    step = g.OV_CARD_H + g.OV_CARD_GAP
    tracker_top = g.OV_TOP + g.OV_BH + 30
    loop_y = tracker_top + 74 + 30
    cr_y = loop_y + 34
    overview = [
        (40, g.OV_TOP, 250, g.OV_CARD_H, "#doc-1", "Roadmap: ROADMAP.md, the order of the epics"),
        (40, g.OV_TOP + step, 250, g.OV_CARD_H, "#doc-2", "Architecture: ARCHITECTURE.md, how to build"),
        (40, g.OV_TOP + 2 * step, 250, g.OV_CARD_H, "#item-2", "Backlog in Jira: what to do"),
        (g.OV_X0, 108, g.OV_X1 - g.OV_X0, 66, "#15-the-factory-monitor", "The factory monitor"),
        (g.OV_X0, tracker_top, g.OV_X1 - g.OV_X0, 74, "#14-the-decision-tracker", "The decision tracker"),
        (40, cr_y, 560, 56, "#6-change-requests", "Change requests"),
        (40, cr_y + 80, 1520, 44, "#13-logging", "The trace: logging and reconcile"),
        (520, loop_y - 13, 760, 26, "#loop-L5", "Loop L5: back to the backlog"),
    ]
    for b, first in zip(g.OV_BLOCKS, ("1", "5", "7"), strict=True):
        overview.append((b["x"], g.OV_TOP, b["w"], g.OV_BH, f"#station-{first}", b["title"]))
    width = g.BL_X1 - g.BL_X0
    flow = [
        (g.BL_X0, g.DEF_TOP, width, g.BAND_H, "#doc-1", "Roadmap: ROADMAP.md"),
        (g.BL_X0, g.FAC_TOP, width, g.FAC_H, "#doc-2", "Architecture: ARCHITECTURE.md"),
        (g.BL_X0, g.DEL_TOP, width, g.BAND_H, "#item-2", "Backlog in Jira"),
        (
            g.BX0,
            g.FAC_TOP,
            g.BX1 - g.BX0,
            g.FAC_H,
            "#5-inside-the-ai-software-factory",
            "The AI Software Factory",
        ),
        (g.BL_X0, g.CR_TOP, g.BX1 - g.BL_X0, g.CR_H, "#6-change-requests", "Change requests"),
        (g.BL_X0, g.CTRL_TOP, 750, g.CTRL_H, "#14-the-decision-tracker", "The decision tracker"),
        (
            g.BL_X0 + 770,
            g.CTRL_TOP,
            g.BX1 - g.BL_X0 - 770,
            g.CTRL_H,
            "#15-the-factory-monitor",
            "The factory monitor",
        ),
    ]
    card_w = (g.BX1 - g.BL_X0 - 40) // 3
    for k, (href, label) in enumerate(
        (
            ("#7-work-items-in-jira", "Work items in Jira"),
            ("#16-versions-releases-and-the-changelog", "Release and changelog"),
            ("#13-logging", "Logging"),
        )
    ):
        flow.append((g.BL_X0 + k * (card_w + 20), g.CARDS_TOP, card_w, 300, href, label))
    for xs, y, stations in ((g.DEF_X, g.DEF_TOP, g.DEFINE), (g.DEL_X, g.DEL_TOP, g.DELIVER)):
        for cx, st in zip(xs, stations, strict=True):
            label = f"Station {st['n']} · {st['title']}"
            flow.append((cx - 150, y + 36, 300, g.BAND_H - 52, f"#station-{st['n']}", label))
    to_dicts = lambda spots: [  # noqa: E731
        {"x": x, "y": y, "w": w, "h": h, "href": href, "label": label} for x, y, w, h, href, label in spots
    ]
    return {"ai-sdlc-overview.svg": to_dicts(overview), "ai-sdlc-flow.svg": to_dicts(flow)}


# ---------------------------------------------------------------- the page


def image_size(path: Path) -> tuple[float, float]:
    if path.suffix == ".png":
        with path.open("rb") as f:
            head = f.read(24)
        return struct.unpack(">II", head[16:24])
    m = re.search(
        r'<svg[^>]*?width="([\d.]+)"[^>]*?height="([\d.]+)"', path.read_text(encoding="utf-8")[:600]
    )
    if m is None:
        raise SystemExit(f"{path.name}: no width and height on its <svg>")
    return float(m[1]), float(m[2])


def figure(alt: str, src: str, spots: dict[str, list[dict]], inline: Inline) -> str:
    w, h = image_size(HERE / src)
    if src.endswith(".png"):  # the screenshots are taken at 1.5 pixels a point
        w, h = w / 1.5, h / 1.5
    areas = []
    for s in spots.get(src, []):
        style = (
            f"left:{100 * s['x'] / w:.3f}%;top:{100 * s['y'] / h:.3f}%;"
            f"width:{100 * s['w'] / w:.3f}%;height:{100 * s['h'] / h:.3f}%"
        )
        areas.append(
            f'<a class="hot" href="{s["href"]}" style="{style}" aria-label="{esc(s["label"])}">'
            f"<span>{esc(s['label'])}</span></a>"
        )
    hot = f'<div class="hotspots">{"".join(areas)}</div>' if areas else ""
    tools = '<button type="button" class="fig-btn" data-act="zoom">Open full size</button>'
    if areas:
        tools += (
            '<button type="button" class="fig-btn" data-act="hot" aria-pressed="false">'
            "Show what is clickable</button>"
        )
    return (
        f'<figure class="fig" id="fig-{slug(Path(src).stem)}" data-w="{w:g}" data-h="{h:g}">'
        f'<div class="fig-frame"><img src="assets/{src}" alt="{esc(alt)}" width="{w:g}" height="{h:g}" '
        f'loading="lazy" decoding="async">{hot}</div>'
        f'<figcaption><span class="fig-cap">{inline(alt, terms=False)}</span>'
        f'<span class="fig-tools">{tools}</span></figcaption></figure>'
    )


def render_list(kind: str, items: list[dict], inline: Inline) -> str:
    out = [f'<{kind} class="doc-list">']
    for item in items:
        num = f'<span class="n">{item["n"]}.</span>' if kind == "ol" else '<span class="n">•</span>'
        body = inline(" ".join(item["text"]))
        subs = ""
        if item["subs"]:
            subs = '<ol class="doc-sub">' + "".join(
                f'<li><span class="n">{s["n"]}.</span><div>{inline(" ".join(s["text"]))}</div></li>'
                for s in item["subs"]
            )
            subs += "</ol>"
        out.append(f"<li>{num}<div>{body}{subs}</div></li>")
    out.append(f"</{kind}>")
    return "".join(out)


def render_table(header: list[str], rows: list[list[str]], inline: Inline) -> str:
    kind = table_kind(header)
    attr = f' data-kind="{kind}"' if kind else ""
    head = "".join(f"<th>{inline(h)}</th>" for h in header)
    body = []
    for row in rows:
        rid = row_id(kind, row)
        rattr = f' id="{rid}"' if rid else ""
        cells = "".join(f"<td>{inline(c)}</td>" for c in row)
        body.append(f"<tr{rattr}>{cells}</tr>")
    return (
        f'<div class="table-wrap"><table{attr}><thead><tr>{head}</tr></thead>'
        f"<tbody>{''.join(body)}</tbody></table></div>"
    )


EXPLORER = """
<h3 id="explore-the-stations"><span class="htext">Explore the stations</span><a class="hlink" \
href="#explore-the-stations" aria-label="Link to this section">#</a></h3>
<p class="hint">Pick a station to see what its agent does, what it reads and writes, who approves it at which
gate, and what moves in Jira. A block of the overview or a station of the diagram above opens it here too.
The arrow keys move along the stations.</p>
<div id="explorer" class="explorer" aria-label="The stations"></div>
"""


def render(blocks: list[tuple], inline: Inline, spots: dict[str, list[dict]]) -> tuple[str, str]:
    """The document's title, and its body as HTML: one <section> for each level-2 heading."""
    title, parts, open_section = "", [], False
    for block in blocks:
        kind = block[0]
        if kind == "h":
            level, text = block[1], block[2]
            if level == 1:
                title = text
                continue
            anchor = slug(text)
            if level == 2:
                if open_section and anchor == "2-the-approach":
                    parts.append(EXPLORER)
                if open_section:
                    parts.append("</section>")
                parts.append(f'<section class="doc-section" data-sec="{anchor}">')
                open_section = True
            parts.append(
                f'<h{level} id="{anchor}"><span class="htext">{inline(text, terms=False)}</span>'
                f'<a class="hlink" href="#{anchor}" aria-label="Link to this section">#</a></h{level}>'
            )
        elif kind == "p":
            if SELF_LINK in block[1]:  # the document's pointer to this page
                continue
            parts.append(f"<p>{inline(block[1])}</p>")
        elif kind in ("ol", "ul"):
            parts.append(render_list(kind, block[1], inline))
        elif kind == "table":
            parts.append(render_table(block[1], block[2], inline))
        elif kind == "code":
            lang = f' data-lang="{esc(block[1])}"' if block[1] else ""
            code = esc("\n".join(block[2]))
            parts.append(
                f'<div class="code"><button type="button" class="copy">Copy</button>'
                f"<pre{lang}><code>{code}</code></pre></div>"
            )
        elif kind == "img":
            parts.append(figure(block[1], block[2], spots, inline))
    if open_section:
        parts.append("</section>")
    return title, "\n".join(parts)


PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title_text}</title>
<link rel="stylesheet" href="app.css">
<style>:root{{{role_css}}}</style>
</head>
<body>
<div id="progress" aria-hidden="true"></div>
<header class="topbar">
  <button type="button" id="nav-toggle" class="icon-btn" aria-label="Show or hide the contents"
    aria-expanded="false">☰</button>
  <a class="brand" href="#top">AI SDLC</a>
  <div class="search">
    <input id="search" type="search" placeholder="Search the document  ( / )" autocomplete="off"
      aria-label="Search the document">
    <span id="search-count" class="search-count" aria-live="polite"></span>
    <button type="button" id="search-prev" class="icon-btn" aria-label="Previous match">↑</button>
    <button type="button" id="search-next" class="icon-btn" aria-label="Next match">↓</button>
  </div>
  <div class="roles" role="group" aria-label="Show one role's part">
    <span class="roles-label">Role</span>
    <button type="button" class="role-btn" data-role="PO" aria-pressed="false">PO</button>
    <button type="button" class="role-btn" data-role="SA" aria-pressed="false">SA</button>
    <button type="button" class="role-btn" data-role="ENG" aria-pressed="false">ENG</button>
    <button type="button" class="role-btn" data-role="QE" aria-pressed="false">QE</button>
  </div>
  <a class="deck-link" href="presentation.html" title="The document in five slides">▶
    <span>Presentation</span></a>
  <button type="button" id="theme" class="icon-btn" aria-label="Light or dark">◐</button>
</header>
<div id="role-panel" class="role-panel" hidden></div>
<div class="layout">
  <nav id="sidebar" class="sidebar" aria-label="Contents">
    <div class="toc-title">Contents</div>
    <div id="toc"></div>
    <div class="side-foot">Built from <a class="file" href="../AI-SDLC-FACTORY.md" target="_blank"
      rel="noopener">AI-SDLC-FACTORY.md</a></div>
  </nav>
  <main class="doc" id="top">
    <header class="hero">
      <div class="kicker">Spec-driven code generation</div>
      <h1>{title}</h1>
      <a class="deck-cta" href="presentation.html">▶ The same in five slides: open the presentation</a>
      <div class="tips" id="tips">
        <b>How to use this page.</b>
        <span>Click a block or a station on a diagram to open it.</span>
        <span>Point at <span class="term gate" data-term="G1" tabindex="0">G1</span>,
          <span class="term loop" data-term="L5" tabindex="0">L5</span> or
          <span class="term role" data-term="PO" data-role="PO" tabindex="0">PO</span> for what it means;
          click to keep it open.</span>
        <span>Pick a role at the top to see its part everywhere.</span>
        <span>Press <kbd>/</kbd> to search; click a diagram to zoom it.</span>
        <button type="button" class="tips-close" aria-label="Hide the tips">×</button>
      </div>
    </header>
{body}
  </main>
</div>
<button type="button" id="to-top" class="to-top" aria-label="Back to the top" hidden>↑</button>
<div id="viewer" class="viewer" hidden role="dialog" aria-modal="true" aria-label="Diagram">
  <div class="viewer-bar">
    <span id="viewer-cap" class="viewer-cap"></span>
    <span class="viewer-tools">
      <button type="button" class="icon-btn" data-v="prev" aria-label="Previous diagram">←</button>
      <button type="button" class="icon-btn" data-v="next" aria-label="Next diagram">→</button>
      <button type="button" class="icon-btn" data-v="out" aria-label="Zoom out">−</button>
      <span id="viewer-zoom" class="viewer-zoom">100%</span>
      <button type="button" class="icon-btn" data-v="in" aria-label="Zoom in">+</button>
      <button type="button" class="text-btn" data-v="fit">Fit</button>
      <button type="button" class="text-btn" data-v="one">1:1</button>
      <a id="viewer-open" class="text-btn" target="_blank" rel="noopener">Open the file</a>
      <button type="button" class="icon-btn" data-v="close" aria-label="Close">×</button>
    </span>
  </div>
  <div id="viewer-stage" class="viewer-stage"><img id="viewer-img" alt=""></div>
  <div class="viewer-help">Scroll or pinch to zoom, drag to move, double-click to zoom in; ← → for the
    other diagrams; Esc closes.</div>
</div>
<script id="doc-data" type="application/json">{data}</script>
<script src="app.js"></script>
</body>
</html>
"""


def build(out: Path) -> Path:
    g = load_diagrams()
    lines = SOURCE.read_text(encoding="utf-8").splitlines()
    blocks = parse_blocks(lines)
    inline = Inline(section_numbers(blocks))
    tables = {}
    for block in blocks:
        if block[0] == "table" and (kind := table_kind(block[1])):
            tables[kind] = (block[1], block[2])
    title, body = render(blocks, inline, hotspots(g))
    data = json.dumps(page_data(tables, inline), ensure_ascii=False).replace("</", "<\\/")
    role_css = "".join(
        f"--{abbr.lower()}:{g.C[abbr.lower()]};--{abbr.lower()}-fill:{g.C[abbr.lower() + '_fill']};"
        for abbr in ROLE_NAME
    )
    page = PAGE.format(
        title=inline(title, terms=False),
        title_text=esc(title),
        role_css=role_css,
        body=body,
        data=data,
    )
    (out / "assets").mkdir(parents=True, exist_ok=True)
    for name in ASSETS:
        shutil.copyfile(HERE / name, out / "assets" / name)
    index = out / "index.html"
    index.write_text(page, encoding="utf-8")
    return index


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("--out-dir", type=Path, default=OUT, help=f"where to write the page (default {OUT})")
    args = parser.parse_args()
    print(build(args.out_dir))


if __name__ == "__main__":
    main()
