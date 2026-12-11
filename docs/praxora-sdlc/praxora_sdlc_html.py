"""Build the interactive HTML version of PRAXORA-SDLC.md into the html/ folder beside it.

    uv run python docs/praxora-sdlc/praxora_sdlc_html.py

It renders the document's Markdown (the subset the document uses: headings, paragraphs, numbered lists with
their 1.1. points, tables, fenced code, images, links, bold, italic and code), turns each status mark (✅
built, 🟡 partly, ⏳ planned, ❌ not planned) into a badge the page can filter by, copies the diagrams and the
run monitor's screenshots into html/assets/, and writes html/index.html with the data the page's script
needs: the gates, the loops, the roles, the ten stations and the steps of a run, read from the document's
own tables, and the clickable areas of the overview, the flow, the factory, the process and the roadmap,
placed from the diagrams' layout in praxora_sdlc_svg.py. The page's behaviour is in html/app.js and its
look in html/app.css. It needs no server and no network: open html/index.html in a browser.

Draw the diagrams first (praxora_sdlc_svg.py), then build this page, so that it takes the new ones.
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
SOURCE = HERE / "PRAXORA-SDLC.md"
OUT = HERE / "html"
ASSETS = [
    "praxora-sdlc-overview.svg",
    "praxora-sdlc-flow.svg",
    "praxora-ui-design.svg",
    "praxora-git.svg",
    "praxora-software-factory.svg",
    "praxora-sdlc-process.svg",
    "praxora-sdlc-roadmap.svg",
    "praxora-monitor-run.png",
    "praxora-monitor-charts.png",
]
SELF_LINK = "](html/index.html)"
ROLE_ABBR = {"Product Owner": "PO", "Solution Architect": "SA", "Engineer": "ENG", "Quality Engineer": "QE"}
ROLE_NAME = {abbr: name for name, abbr in ROLE_ABBR.items()}

# The status marks of the document: the mark, its key, its word, and the sign the diagrams draw for it.
STATUS_MARKS = {
    "✅": ("done", "Built", "✓"),
    "🟡": ("part", "Partly", "◐"),
    "⏳": ("plan", "Planned", "→"),
    "❌": ("none", "Not planned", "✕"),
}
STATUS_RE = re.compile(r"(✅|🟡|⏳|❌)(?: (Built|Partly|Planned|Not planned|v\d+(?:\.\d+)?))?")

# Which table is which, by the start of its header row.
TABLE_KINDS = {
    ("#", "Gate", "Station"): "gates",
    ("#", "Loop", "From → to"): "loops",
    ("#", "Role", "What it approves"): "roles",
    ("#", "Level", "Station"): "stations",
    ("#", "Step", "Station"): "steps",
    ("#", "Skill", "Purpose"): "skills",
    ("#", "Document of the target"): "documents",
    ("#", "Item", "In Praxora"): "items",
    ("#", "Agent of the target"): "agents",
    ("#", "Version"): "versions",
    ("#", "Part of the flow"): "gaps",
    ("#", "Part", "Status"): "blocks",
}
ROW_ID = {
    "gates": "gate",
    "loops": "loop",
    "stations": "st",
    "steps": "step",
    "skills": "skill",
    "documents": "doc",
    "items": "item",
    "agents": "agent",
    "versions": "ver",
    "gaps": "gap",
    "blocks": "block",
}
# The explorer's bands: the four levels of the flow, each with its stations
LEVELS = [
    ("spec", "SPECIFICATION DESIGN"),
    ("plan", "PLANNING"),
    ("factory", "AI SOFTWARE FACTORY"),
    ("deploy", "DEPLOY & TEST"),
]
# The process diagram's boxes, by the number of their row in the document's table of steps
PROCESS_STEPS = {
    "0": 1,
    "4": 2,
    "5": 3,
    "6.1": 4,
    "6.2": 5,
    "6.4": 6,
    "7": 7,
    "8": 8,
    "8a": 9,
    "6.6": 10,
    "6.6e": 11,
    "9": 12,
    "10": 13,
    "report": 14,
    "next": 15,
    "cr-filed": 16,
}


def load_diagrams():
    """The diagrams' generator, for its layout constants and colours."""
    spec = importlib.util.spec_from_file_location("praxora_sdlc_svg", HERE / "praxora_sdlc_svg.py")
    if spec is None or spec.loader is None:
        raise SystemExit("praxora_sdlc_svg.py is missing beside this script")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def slug(text: str) -> str:
    """The anchor GitHub gives a heading."""
    return re.sub(r"[^\w\- ]", "", text.strip().lower()).replace(" ", "-")


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def status_key(text: str) -> str | None:
    """The status a cell starts with, if any."""
    m = STATUS_RE.match(text.strip())
    return STATUS_MARKS[m[1]][0] if m else None


def badge(mark: str, word: str | None) -> str:
    key, label, sign = STATUS_MARKS[mark]
    text = word or label
    title = f"Planned in {word}" if word and word.startswith("v") else label
    return (
        f'<span class="st st-{key}" data-status="{key}" title="{title}">'
        f'<i aria-hidden="true">{sign}</i>{esc(text)}</span>'
    )


# ---------------------------------------------------------------- inline Markdown

TERM_RE = re.compile(
    r"(?P<gate>(?<![\w-])G(?:10|[1-9])(?![\w-]))"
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
            return f"\x00{len(kept) - 1}\x01"

        out = esc(text)
        out = re.sub(r"`([^`]+)`", lambda m: keep(f"<code>{m[1]}</code>"), out)
        out = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: keep(self.link(m[1], m[2])), out)
        out = STATUS_RE.sub(lambda m: keep(badge(m[1], m[2])), out)
        # a decision's id never breaks at its hyphen
        out = re.sub(r"(?<![\w-])D-\d{3}(?!\d)", lambda m: keep(f'<span class="nb">{m[0]}</span>'), out)
        out = self.emphasis(out)
        if terms:
            out = TERM_RE.sub(self.term, out)
        while "\x00" in out:
            out = re.sub("\x00(\\d+)\x01", lambda m: kept[int(m[1])], out)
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


def row_id(kind: str | None, row: list[str]) -> str | None:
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
            "status": cell(r[4]),
            "statusKey": status_key(r[4]),
            "today": cell(r[5]),
            "planned": cell(r[6]) if r[6] not in ("—", "-") else "",
        }
        for r in gate_rows
    }
    _, loop_rows = tables["loops"]
    loops = {
        r[0]: {
            "title": f"{r[0]} · {r[1]}",
            "path": cell(r[2]),
            "status": cell(r[3]),
            "today": cell(r[4]),
        }
        for r in loop_rows
    }
    _, role_rows = tables["roles"]
    roles = {}
    for r in role_rows:
        if m := re.search(r"\((PO|SA|ENG|QE)\)", r[1]):
            roles[m[1]] = {
                "title": r[1],
                "approves": cell(r[2]),
                "where": cell(r[3]),
                "status": cell(r[4]),
                "today": cell(r[5]),
            }
    _, step_rows = tables["steps"]
    _, station_rows = tables["stations"]
    level_of = {name: key for key, name in LEVELS}
    stations = []
    for r in station_rows:
        n = r[0]
        name = re.sub(r"^\*\*\d+ (.*)\*\*$", r"\1", r[2])
        band = level_of[r[1]]
        steps = [
            {
                "n": s[0],
                "name": cell(s[1], terms=True),
                "status": cell(s[3]),
                "runs": cell(s[4], terms=True),
                "roles": cell(s[6], terms=True),
            }
            for s in step_rows
            if n in {m.split(".")[0] for m in re.findall(r"\d+(?:\.\d+)?", s[2])}
        ]
        stations.append(
            {
                "key": n,
                "label": n,
                "name": cell(name, terms=False),
                "band": band,
                "bandName": r[1],
                "status": cell(r[7]),
                "statusKey": status_key(r[7]),
                "writes": cell(r[3], terms=True),
                "skills": cell(r[4], terms=True),
                "roles": cell(r[5], terms=True),
                "gates": [
                    {
                        "id": g[0],
                        "title": f"{g[0]} · {g[1]}",
                        "status": cell(g[4]),
                        "today": cell(g[5]),
                    }
                    for g in gate_rows
                    if re.match(rf"{n}\b", g[2])
                ],
                "steps": steps,
            }
        )
    bands = [{"id": key, "name": name} for key, name in LEVELS]
    return {"gates": gates, "loops": loops, "roles": roles, "stations": stations, "bands": bands}


def hotspots(g) -> dict[str, list[dict]]:
    """The clickable areas of the overview, the flow, the factory, the process and the roadmap, in the
    diagrams' own units."""
    overview = [
        (x, y, w, h, f"#station-{first}", title.replace("&amp;", "&"))
        for x, y, w, h, first, title in g.OV_LEVEL_BOXES
    ]
    overview += [
        (*g.OV_ARTIFACTS_BOX, "#91-the-project-artifacts", "The project artifacts"),
        (*g.OV_BACKLOG_BOX, "#92-the-backlog", "The backlog"),
        (*g.OV_MONITOR_BOX, "#20-the-run-monitor", "The run monitor"),
        (*g.OV_DECISION_BOX, "#19-the-decision-log", "The decision log"),
        (*g.OV_CR_BOX, "#11-change-requests", "Change requests"),
        (*g.OV_LOOP_BOX, "#loop-L5", "Loop L5: back to the backlog"),
    ]
    flow = []
    for xs, cy, stations, lay in (
        (g.SPEC_X, g.SPEC_Y, g.SPEC, g.SPEC_LAY),
        (g.PLAN_X, g.PLAN_Y, g.PLAN, g.PLAN_LAY),
        (g.DEL_X, g.DEL_Y, g.DELIVER, g.DEL_LAY),
    ):
        for cx, st in zip(xs, stations, strict=True):
            top = cy - g.ST_R - 4
            label = f"Station {st['n']} · {st['title']}"
            flow.append((cx - 145, top, 290, cy + lay["bottom"] - top, f"#station-{st['n']}", label))
    x0, x1 = g.X0 + 24, g.BACKLOG_X1
    flow += [
        (x0, g.PLAN_TOP + 64, x1 - x0, g.PLAN_H - 84, "#92-the-backlog", "The backlog"),
        (g.LX0, g.FAC_TOP, g.LX1 - g.LX0, g.FAC_H, "#91-the-project-artifacts", "The project artifacts"),
        (g.BX0, g.FAC_TOP, g.BX1 - g.BX0, g.FAC_H, "#station-6", "Station 6 · the factory"),
        (g.LX0, g.CR_TOP, g.BX1 - g.LX0, g.CR_H, "#11-change-requests", "Change requests"),
        (g.LX0, g.CTRL_TOP, 750, g.CTRL_H, "#19-the-decision-log", "The decision log"),
        (
            g.LX0 + 770,
            g.CTRL_TOP,
            g.BX1 - g.LX0 - 770,
            g.CTRL_H,
            "#20-the-run-monitor",
            "The run monitor",
        ),
    ]
    card_w = (g.BX1 - g.LX0 - 40) // 3
    for k, (href, label) in enumerate(
        (
            ("#17-git", "Git"),
            ("#21-versions-releases-and-releasetxt", "The release and RELEASE.txt"),
            ("#18-logging", "Logging"),
        )
    ):
        flow.append((g.LX0 + k * (card_w + 20), g.CARDS_TOP, card_w, 300, href, label))
    factory = [
        (x, y, w, h, href, title)
        for (x, y, w, h, title), href in zip(
            g.FX_PANEL_BOXES,
            (
                "#91-the-project-artifacts",
                "#81-the-six-steps",
                "#83-parallel-work",
                "#84-one-task-step-by-step",
                "#85-the-storys-review",
            ),
            strict=True,
        )
    ]
    process = [
        (*g.P_STEP_BOXES[key], f"#step-{n}", f"Step {n} of the table of steps")
        for key, n in PROCESS_STEPS.items()
        if key in g.P_STEP_BOXES
    ]
    process += [
        (*g.P_STEP_BOXES["decision"], "#19-the-decision-log", "The decision log"),
        (*g.P_STEP_BOXES["monitor"], "#20-the-run-monitor", "The run monitor"),
    ]
    versions, gaps, _, _ = g.roadmap_layout()
    roadmap = [
        (g.RM_X0, y, g.RM_W, h, f"#ver-{i + 1}", f"{v[0]} · {v[1]}")
        for i, ((y, h, _), v) in enumerate(zip(versions, g.ROADMAP_VERSIONS, strict=True))
    ]
    roadmap += [
        (g.GAP_X0 + 10, y - 4, g.GAP_W - 20, h, f"#gap-{i + 1}", f"Not planned: {t[0]}")
        for i, ((y, h, _), t) in enumerate(zip(gaps, g.NOT_PLANNED, strict=True))
    ]
    roadmap.append((40, 104, g.RW - 80, 104, "#23-what-remains-to-be-done", "Built and in use"))

    def to_dicts(spots):
        return [
            {"x": x, "y": y, "w": w, "h": h, "href": href, "label": label}
            for x, y, w, h, href, label in spots
        ]

    return {
        "praxora-sdlc-overview.svg": to_dicts(overview),
        "praxora-sdlc-flow.svg": to_dicts(flow),
        "praxora-software-factory.svg": to_dicts(factory),
        "praxora-sdlc-process.svg": to_dicts(process),
        "praxora-sdlc-roadmap.svg": to_dicts(roadmap),
    }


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
        side = " r" if s["x"] + s["w"] / 2 > w / 2 else ""  # a label on the right half opens leftwards
        areas.append(
            f'<a class="hot{side}" href="{s["href"]}" style="{style}" aria-label="{esc(s["label"])}">'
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
<p class="hint">The ten stations, level by level. Pick one to see its status, the skills that run it, what
it writes, the roles that approve it, its gate, and the steps of a run there. A level of the overview or a
station of the flow opens it here too. The arrow keys move along the stations.</p>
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
                if open_section and anchor == "6-the-quality-gates":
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


def status_buttons() -> str:
    return "".join(
        f'<button type="button" class="st-btn st-{key}" data-status="{key}" aria-pressed="false" '
        f'title="Show every part {label.lower()}"><i aria-hidden="true">{sign}</i>{label}</button>'
        for key, label, sign in STATUS_MARKS.values()
    )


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
  <a class="brand" href="#top">Praxora SDLC</a>
  <div class="search">
    <input id="search" type="search" placeholder="Search the document  ( / )" autocomplete="off"
      aria-label="Search the document">
    <span id="search-count" class="search-count" aria-live="polite"></span>
    <button type="button" id="search-prev" class="icon-btn" aria-label="Previous match">↑</button>
    <button type="button" id="search-next" class="icon-btn" aria-label="Next match">↓</button>
  </div>
  <div class="roles statuses" role="group" aria-label="Show the parts with one status">
    <span class="roles-label">Status</span>
    {status_buttons}
  </div>
  <a class="deck-link" href="presentation.html" title="The document in six slides">▶
    <span>Presentation</span></a>
  <button type="button" id="theme" class="icon-btn" aria-label="Light or dark">◐</button>
</header>
<div id="status-panel" class="role-panel status-panel" hidden></div>
<div class="layout">
  <nav id="sidebar" class="sidebar" aria-label="Contents">
    <div class="toc-title">Contents</div>
    <div id="toc"></div>
    <div class="side-foot">Built from <a class="file" href="../PRAXORA-SDLC.md" target="_blank"
      rel="noopener">PRAXORA-SDLC.md</a>; the target is <a class="file" href="../../ai-sdlc/html/index.html"
      target="_blank" rel="noopener">AI SDLC</a></div>
  </nav>
  <main class="doc" id="top">
    <header class="hero">
      <div class="kicker">Four levels, ten stations: the AI SDLC target, mapped onto Praxora</div>
      <h1>{title}</h1>
      <div class="legend" aria-label="The statuses">{legend}</div>
      <a class="deck-cta" href="presentation.html">▶ The same in six slides: open the presentation</a>
      <div class="tips" id="tips">
        <b>How to use this page.</b>
        <span>Pick a status at the top to see every part built, partly built, planned or not planned.</span>
        <span>Click a level, a station, a step or a version on a diagram to open it.</span>
        <span>Point at <span class="term gate" data-term="G7" tabindex="0">G7</span>,
          <span class="term loop" data-term="L5" tabindex="0">L5</span> or
          <span class="term role" data-term="PO" data-role="PO" tabindex="0">PO</span> for what it is in the
          target and in Praxora; click to keep it open.</span>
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

LEGEND_TEXT = {
    "done": "works today",
    "part": "works in a narrower form",
    "plan": "a phase of the roadmap names it",
    "none": "no phase covers it",
}


def build(out: Path) -> Path:
    g = load_diagrams()
    lines = SOURCE.read_text(encoding="utf-8").splitlines()
    blocks = parse_blocks(lines)
    inline = Inline(section_numbers(blocks))
    tables = {}
    for block in blocks:
        if block[0] == "table" and (kind := table_kind(block[1])):
            tables[kind] = (block[1], block[2])
    missing = {"gates", "loops", "roles", "stations", "steps"} - tables.keys()
    if missing:
        raise SystemExit(f"PRAXORA-SDLC.md: no table of {', '.join(sorted(missing))}")
    title, body = render(blocks, inline, hotspots(g))
    data = json.dumps(page_data(tables, inline), ensure_ascii=False).replace("</", "<\\/")
    role_css = "".join(
        f"--{abbr.lower()}:{g.C[abbr.lower()]};--{abbr.lower()}-fill:{g.C[abbr.lower() + '_fill']};"
        for abbr in ROLE_NAME
    )
    role_css += "".join(
        f"--st-{key}:{ink};--st-{key}-fill:{fill};" for key, (_, ink, fill) in g.STATUS.items()
    )
    legend = "".join(
        f'<span class="legend-item">{badge(mark, None)}<span>{LEGEND_TEXT[key]}</span></span>'
        for mark, (key, _, _) in STATUS_MARKS.items()
    )
    page = PAGE.format(
        title=inline(title, terms=False),
        title_text=esc(title),
        role_css=role_css,
        status_buttons=status_buttons(),
        legend=legend,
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
