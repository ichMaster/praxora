"""Draw the four diagrams of docs/ai-sdlc/AI-SDLC-FACTORY.md, into the same folder.

- ai-sdlc-overview.svg: the summary: the backlog and the three blocks an epic goes through (define, the AI
  Software Factory, deliver), with the agents, the documents, the people and the gates of each, the change
  requests, and the trace every step leaves.
- ai-sdlc-flow.svg: an epic's way at a glance: the backlog it starts from and returns to, the stations, each
  with the agent that drafts its document and the people who approve it at its quality gate (G1-G9), the AI
  Software Factory as one block, the change requests, the feedback loops (L1-L6), and cards for Jira, the
  release with its changelog, and the logging.
- ai-software-factory.svg: the factory inside: the documents it takes in, the orchestrator, the waves of
  stories on a time line, one story in detail (its tasks run by agents at the same time, the checks, the AI
  review and the Engineer's review, the documents each writes), and the review of the whole epic.
- ai-sdlc-process.svg: the process in detail, in five lanes: the people, the factory's steps with their
  agents, the documents and git, Jira, and the event log; one epic in a frame that repeats; the change
  requests and the run monitor below.

The content is the lists in this file; AI-SDLC-FACTORY.md describes the same approach in tables. Change both
together and draw again:

    uv run python docs/ai-sdlc/ai_sdlc_factory_svg.py [--out-dir DIR]

Text is wrapped by an estimate of the font's character width, so look at the drawings after a change of text:
open them in a browser, or render them with `rsvg-convert <file>.svg -o <file>.png`.
"""

import argparse
import copy
from html import escape
from pathlib import Path

DEFAULT_DIR = Path(__file__).parent
FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"

C = {
    "project": "#495057",
    "ink": "#0f172a",
    "text": "#1e293b",
    "muted": "#475569",
    "faint": "#94a3b8",
    "line": "#e2e8f0",
    "po": "#e8590c",
    "po_fill": "#fff4e6",
    "sa": "#7048e8",
    "sa_fill": "#f3f0ff",
    "eng": "#1c7ed6",
    "eng_fill": "#e7f5ff",
    "qe": "#d6336c",
    "qe_fill": "#fff0f6",
    "ai": "#3b5bdb",
    "ai_fill": "#edf2ff",
    "ai_light": "#748ffc",
    "ai_dark": "#1b2559",
    "ai_soft": "#c5d0ff",
    "ai_epic": "#3b2f8f",
    "gate": "#212529",
    "gate_icon": "#fcc419",
    "gate_icon_dark": "#e67700",
    "check": "#2f9e44",
    "check_fill": "#ebfbee",
    "red": "#e03131",
    "release": "#2f9e44",
    "rel_fill": "#e6f6ea",
    "operate": "#0c8599",
    "mon_fill": "#e0f6f4",
    "loop": "#1098ad",
    "loop_fill": "#e3fafc",
    "jira": "#0052cc",
    "jira_fill": "#e9f2ff",
    "code_bg": "#0f172a",
    "code_text": "#e2e8f0",
    "code_head": "#86efac",
    "code_key": "#93c5fd",
    "fail": "#c92a2a",
    "full": "#495057",
    "full_fill": "#f1f3f5",
    "doc_stroke": "#94a3b8",
    "git_fill": "#ebf8ef",
    "log_fill": "#f8fafc",
}

ROLES = {
    "PO": ("Product Owner", C["po"], C["po_fill"]),
    "SA": ("Solution Architect", C["sa"], C["sa_fill"]),
    "ENG": ("Engineer", C["eng"], C["eng_fill"]),
    "QE": ("Quality Engineer", C["qe"], C["qe_fill"]),
}


# ---------------------------------------------------------------- the canvas


def wrap(text, width_px, size, bold=False, mono=False):
    """Split text into lines that fit width_px, by an estimate of the font's character width."""
    factor = 0.61 if mono else (0.585 if bold else 0.535)
    max_chars = max(6, int(width_px / (size * factor)))
    lines = []
    for paragraph in text.split("\n"):
        line = ""
        for word in paragraph.split(" "):
            longer = f"{line} {word}" if line else word
            if len(longer) <= max_chars:
                line = longer
            else:
                if line:
                    lines.append(line)
                line = word
        lines.append(line)
    return lines


class Canvas:
    """A list of SVG elements, drawn in the order they are added."""

    def __init__(self):
        self.items = []

    def add(self, element):
        self.items.append(element)

    def text(
        self,
        x,
        y,
        lines,
        size,
        fill=C["text"],
        weight="normal",
        anchor="start",
        lh=None,
        style="normal",
        family=None,
    ):
        """Write lines from (x, y) down; return the height they take."""
        if isinstance(lines, str):
            lines = [lines]
        lh = lh or round(size * 1.32, 1)
        spans = "".join(
            f'<tspan x="{x}" dy="{0 if i == 0 else lh}">{escape(line)}</tspan>'
            for i, line in enumerate(lines)
        )
        fam = f' font-family="{family}"' if family else ""
        self.add(
            f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" '
            f'font-style="{style}" text-anchor="{anchor}"{fam}>{spans}</text>'
        )
        return len(lines) * lh

    def rect(self, x, y, w, h, fill, stroke="none", rx=8.0, dash=None, sw=1.5, shadow=False):
        dashes = f' stroke-dasharray="{dash}"' if dash else ""
        filt = ' filter="url(#shadow)"' if shadow else ""
        self.add(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="{sw}"{dashes}{filt}/>'
        )

    def circle(self, cx, cy, r, fill, stroke="none", sw=1.5, shadow=False):
        filt = ' filter="url(#shadow)"' if shadow else ""
        self.add(
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{filt}/>'
        )

    def path(self, d, stroke, marker=None, dash=None, sw=1.6, marker_start=None, fill="none"):
        end = f' marker-end="url(#{marker})"' if marker else ""
        start = f' marker-start="url(#{marker_start})"' if marker_start else ""
        dashes = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(
            f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" stroke-linecap="round" '
            f'stroke-linejoin="round"{dashes}{end}{start}/>'
        )

    def chip(self, x, y, label, color, fill, size=12.5, h=26, bold=True):
        """A rounded label; return its width."""
        w = chip_width(label, size)
        self.rect(x, y, w, h, fill, color, rx=h / 2, sw=1.4)
        self.text(
            x + w / 2,
            y + h / 2 + size * 0.36,
            label,
            size,
            color,
            "bold" if bold else "normal",
            anchor="middle",
        )
        return w

    def badge(self, cx, cy, number, color, r=14, size=14):
        self.circle(cx, cy, r, color, "#ffffff", sw=2)
        self.text(cx, cy + size * 0.36, str(number), size, "#ffffff", "bold", anchor="middle")


def chip_width(label, size=12.5):
    return int(len(label) * size * 0.58 + 22)


def text_width(label, size, bold=False):
    return len(label) * size * (0.585 if bold else 0.535)


def svg_document(width, height, title, items):
    colors = [
        ("m-slate", C["faint"]),
        ("m-ink", C["text"]),
        ("m-loop", C["loop"]),
        ("m-gray", "#868e96"),
        ("m-mon", C["operate"]),
        ("m-ai", C["ai"]),
        ("m-white", "#ffffff"),
    ]
    colors += [(f"m-{role}", color) for role, (_, color, _) in ROLES.items()]
    markers = "".join(
        f'<marker id="{mid}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" '
        f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{color}"/></marker>'
        for mid, color in colors
    )
    defs = (
        '<defs><filter id="shadow" x="-20%" y="-20%" width="140%" height="160%">'
        '<feDropShadow dx="0" dy="2" stdDeviation="3" flood-color="#0f172a" flood-opacity="0.13"/></filter>'
        '<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f8fafc"/>'
        '<stop offset="1" stop-color="#eef2ff"/></linearGradient>'
        f'<linearGradient id="fac" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{C["ai_dark"]}"/>'
        f'<stop offset="1" stop-color="{C["ai_epic"]}"/></linearGradient>'
        f"{markers}</defs>"
    )
    return (
        "\n".join(
            [
                f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
                f'viewBox="0 0 {width} {height}" font-family="{FONT}">',
                f"<title>{escape(title)}</title>",
                defs,
                *items,
                "</svg>",
            ]
        )
        + "\n"
    )


# ---------------------------------------------------------------- icons: line drawings in a 40 x 40 box

ICONS = {
    "spec": "M-8,-20 h14 l6,6 v22 M-14,-14 h14 l6,6 v24 h-20 z M-9,-2 h10 M-9,4 h10 M-9,10 h7",
    "map": "M-18,-12 l11,-5 l12,5 l11,-5 v28 l-11,5 l-12,-5 l-11,5 z M-7,-17 v28 M5,-12 v28",
    "checklist": "M-14,-18 h28 v36 h-28 z M-9,-9 l3,3 l5,-6 M2,-8 h7 M-9,1 l3,3 l5,-6 M2,2 h7 M-9,11 h18",
    "split": "M-6,-19 h12 v9 h-12 z M0,-10 v5 M-13,-5 h26 M-13,-5 v6 M0,-5 v6 M13,-5 v6 "
    "M-18,1 h10 v9 h-10 z M-5,1 h10 v9 h-10 z M8,1 h10 v9 h-10 z",
    "architecture": "M-19,-17 h14 v10 h-14 z M5,-17 h14 v10 h-14 z M-7,7 h14 v10 h-14 z "
    "M-12,-7 v7 h24 v-7 M0,0 v7",
    "robot": "M-14,-9 h28 a4,4 0 0 1 4,4 v15 a4,4 0 0 1 -4,4 h-28 a4,4 0 0 1 -4,-4 v-15 a4,4 0 0 1 4,-4 z "
    "M0,-9 v-6 M-5,6 h10 M-22,-2 v6 M22,-2 v6",
    "person": "M-13,19 a13,13 0 0 1 26,0",
    "accept": "M-18,19 a12,12 0 0 1 24,0 M7,-5 l5,5 l9,-10",
    "magnifier": "M15,15 l-8,-8 M-9,-3 l3.5,3.5 l6,-7",
    "tag": "M-2,-18 h15 a3,3 0 0 1 3,3 v15 l-18,18 l-16,-16 z",
    "pulse": "M-18,-14 h36 v24 h-36 z M-6,16 h12 M0,10 v6 M-13,-2 h6 l3,-6 l4,11 l3,-5 h7",
    "kanban": "M-19,-16 h38 v32 h-38 z M-6,-16 v32 M7,-16 v32",
    "log": "M-16,-16 h32 v32 h-32 z M-10,-7 l5,4 l-5,4 M0,2 h9 M-10,9 h18",
    "monitor": "M-18,-14 h36 v24 h-36 z M-6,16 h12 M0,10 v6 M-11,4 v-5 M-4,4 v-10 M3,4 v-7 M10,4 v-12",
    "reconcile": "M-15,-17 h13 v28 h-13 z M2,-11 h13 v28 h-13 z M-11,-9 h5 M-11,-3 h5 M6,-3 h5 M6,3 h5",
    "loop": "M11,-7 A13,13 0 1 0 13,4 M13,-14 v7 h-7",
    "git": "M-8,-10 v20 M8,-6 c0,8 -16,6 -16,12",
    "decision": "M-14,-18 h28 v36 h-28 z M-8,-8 h16 M-8,0 h16 M-8,8 h9",
    "shield": "M0,-16 L13,-11 V-1 C13,8 7,13 0,17 C-7,13 -13,8 -13,-1 V-11 Z M-6,0 L-1,5 L7,-4",
    "layers": "M0,-17 L18,-8 L0,1 L-18,-8 Z M-18,0 L0,9 L18,0 M-18,8 L0,17 L18,8",
    "doc": "M-11,-16 h14 l8,8 v24 h-22 z M3,-16 v8 h8 M-6,0 h12 M-6,7 h12",
    "rocket": "M0,-20 C8,-13 9,-2 6,9 H-6 C-9,-2 -8,-13 0,-20 Z M-6,1 L-13,11 L-6,10 M6,1 L13,11 L6,10 "
    "M-3,13 L0,19 L3,13",
}
ICON_EXTRA = {
    "robot": lambda c: (
        f'<circle cx="-6" cy="1" r="2.6" fill="{c}"/>'
        f'<circle cx="6" cy="1" r="2.6" fill="{c}"/>'
        f'<circle cx="0" cy="-17" r="2.6" fill="{c}"/>'
    ),
    "person": lambda c: f'<circle cx="0" cy="-7" r="8" fill="none" stroke="{c}"/>',
    "accept": lambda c: f'<circle cx="-6" cy="-6" r="7.5" fill="none" stroke="{c}"/>',
    "magnifier": lambda c: f'<circle cx="-3" cy="-3" r="12" fill="none" stroke="{c}"/>',
    "tag": lambda c: f'<circle cx="7" cy="-9" r="3" fill="{c}"/>',
    "rocket": lambda c: f'<circle cx="0" cy="-7" r="3.2" fill="none" stroke="{c}"/>',
    "kanban": lambda c: (
        f'<rect x="-16" y="-12" width="7" height="6" rx="1" fill="{c}"/>'
        f'<rect x="-16" y="-3" width="7" height="6" rx="1" fill="{c}"/>'
        f'<rect x="-3" y="-12" width="7" height="6" rx="1" fill="{c}"/>'
        f'<rect x="10" y="-12" width="7" height="6" rx="1" fill="{c}"/>'
        f'<rect x="10" y="-3" width="7" height="6" rx="1" fill="{c}"/>'
    ),
    "git": lambda c: (
        f'<circle cx="-8" cy="-13" r="4" fill="none" stroke="{c}"/>'
        f'<circle cx="-8" cy="13" r="4" fill="none" stroke="{c}"/>'
        f'<circle cx="8" cy="-10" r="4" fill="none" stroke="{c}"/>'
    ),
}


def icon(cv, name, cx, cy, color, scale=1.0, width=2.6):
    extra = ICON_EXTRA.get(name, lambda c: "")(color)
    cv.add(
        f'<g transform="translate({cx},{cy}) scale({scale})" fill="none" stroke="{color}" '
        f'stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round">'
        f'<path d="{ICONS[name]}"/>{extra}</g>'
    )


# ---------------------------------------------------------------- pills: a role, a gate, the AI


def pill_width(label, size=12, icon_space=25):
    return int(icon_space + len(label) * size * 0.58 + 10)


def role_text(role, short):
    return role if short else ROLES[role][0]


def avatar(cv, cx, cy, role, r=13):
    """A person: a circle in the role's colour with a white figure."""
    color = ROLES[role][1]
    cv.circle(cx, cy, r, color, "#ffffff", sw=2)
    icon(cv, "person", cx, cy - r * 0.08, "#ffffff", scale=r / 25, width=4.4)


def person_row(cv, cx, y, role, r=13, size=12.5):
    """An avatar and the role's name, centred on cx; y is the row's middle."""
    name, color, _ = ROLES[role]
    w = 2 * r + 7 + text_width(name, size, True)
    x = cx - w / 2
    avatar(cv, x + r, y, role, r)
    cv.text(x + 2 * r + 7, y + size * 0.36, name, size, color, "bold")


def role_pill_width(label, size=12, h=24):
    return int(h + 6 + len(label) * size * 0.58 + 8)


def role_pill(cv, x, y, role, short=False, size=12, h=24):
    _, color, fill = ROLES[role]
    label = role_text(role, short)
    w = role_pill_width(label, size, h)
    cv.rect(x, y, w, h, fill, color, rx=h / 2, sw=1.4)
    avatar(cv, x + h / 2, y + h / 2, role, r=h / 2 + 1)
    cv.text(x + h + 5, y + h / 2 + size * 0.36, label, size, color, "bold")
    return w


def doc_chip(cv, x, y, label, h=26, size=11.5, centre=True):
    """A document: its name beside a page; x is the centre unless centre is False. Return the width."""
    w = 34 + len(label) * size * 0.61
    if centre:
        x -= w / 2
    cv.rect(x, y, w, h, "#ffffff", C["doc_stroke"], rx=6, sw=1.3)
    icon(cv, "doc", x + 15, y + h / 2, C["muted"], scale=h / 60, width=3.6)
    cv.text(x + 28, y + h / 2 + size * 0.36, label, size, C["ink"], family=MONO)
    return w


def gate_pill(cv, x, y, label, size=12, h=24, light=False):
    w = pill_width(label, size)
    fill, ink, mark = (
        ("#ffffff", C["gate"], C["gate_icon_dark"]) if light else (C["gate"], "#ffffff", C["gate_icon"])
    )
    cv.rect(x, y, w, h, fill, C["gate"], rx=h / 2, sw=1.4)
    icon(cv, "shield", x + 13, y + h / 2 - 0.4, mark, scale=h / 70, width=4.6)
    cv.text(x + 24, y + h / 2 + size * 0.36, label, size, ink, "bold")
    return w


def ai_chip(cv, x, y, label, size=12, h=24):
    w = pill_width(label, size, icon_space=29)
    cv.rect(x, y, w, h, C["ai_dark"], C["ai_dark"], rx=h / 2, sw=1.4)
    icon(cv, "robot", x + 15, y + h / 2 + 0.5, "#ffffff", scale=h / 70, width=5)
    cv.text(x + 28, y + h / 2 + size * 0.36, label, size, "#ffffff", "bold")
    return w


def pill_row(cv, cx, y, pills, size=12, h=24, gap=6):
    """Draw role and gate pills centred on cx."""
    widths = [
        role_pill_width(role_text(v, False), size, h) if k == "role" else pill_width(v, size)
        for k, v in pills
    ]
    x = cx - (sum(widths) + gap * (len(widths) - 1)) / 2
    for (kind, value), w in zip(pills, widths, strict=True):
        if kind == "role":
            role_pill(cv, x, y, value, size=size, h=h)
        else:
            gate_pill(cv, x, y, value, size=size, h=h)
        x += w + gap


def rotated_chip(cv, cx, cy, label, color, fill, size=12.5, h=26):
    w = chip_width(label, size)
    cv.add(
        f'<g transform="rotate(-90 {cx} {cy})">'
        f'<rect x="{cx - w / 2}" y="{cy - h / 2}" width="{w}" height="{h}" rx="{h / 2}" fill="{fill}" '
        f'stroke="{color}" stroke-width="1.4"/>'
        f'<text x="{cx}" y="{cy + size * 0.36}" font-size="{size}" fill="{color}" font-weight="bold" '
        f'text-anchor="middle">{escape(label)}</text></g>'
    )


def pause_mark(cv, x, y, color):
    cv.add(
        f'<rect x="{x}" y="{y}" width="3.5" height="12" fill="{color}"/>'
        f'<rect x="{x + 6}" y="{y}" width="3.5" height="12" fill="{color}"/>'
    )


# ================================================================ 0. the overview

OV_W, OV_H = 1600, 816
OV_TOP, OV_BH = 206, 292
OV_X0, OV_X1 = 330, 1560  # the blocks, right of the project's inputs
OV_MIDS = (525, 955, 1375)  # the blocks' centres
MONITOR_VIEWS = [
    ["where the run is", "what waits for whom", "burn-down", "velocity", "time"],
    ["failures", "tests", "review findings", "tokens and cost", "history"],
]
TRACKER_TEXT = (
    "every gate G1–G9, question and answer, change-request triage, waiver and held finding is a record; "
    "the agents read the answers"
)


def ov_monitor(cv, top, h):
    """The factory monitor: it reads every block's events."""
    cv.rect(OV_X0, top, OV_X1 - OV_X0, h, "#ffffff", C["operate"], rx=14, sw=1.8, shadow=True)
    cy = top + h / 2
    cv.circle(OV_X0 + 34, cy, 21, "#ffffff", C["operate"], sw=2.4)
    icon(cv, "monitor", OV_X0 + 34, cy, C["operate"], scale=0.52, width=3.4)
    cv.text(OV_X0 + 66, cy - 6, "Factory monitor", 16, C["ink"], "bold")
    cv.text(OV_X0 + 66, cy + 15, "follows every run live from its event log; writes nothing", 12, C["muted"])
    for row, views in enumerate(MONITOR_VIEWS):
        x = 790
        for view in views:
            x += cv.chip(x, top + 9 + row * 27, view, C["operate"], C["mon_fill"], size=11, h=22) + 6
    for x in OV_MIDS:
        cv.path(f"M{x},{OV_TOP - 2} V{top + h + 4}", C["operate"], "m-mon", sw=2.2)
    cv.text(OV_MIDS[0] + 8, OV_TOP - 9, "events", 11.5, C["operate"], "bold")


def ov_tracker(cv, top, h):
    """The decision tracker: every user steers the process through it."""
    cv.rect(OV_X0, top, OV_X1 - OV_X0, h, "#f8f9fa", C["gate"], rx=14, sw=1.8, shadow=True)
    cy = top + h / 2
    cv.circle(OV_X0 + 34, cy, 21, C["gate"], "#ffffff", sw=2)
    icon(cv, "decision", OV_X0 + 34, cy, "#ffffff", scale=0.5, width=3.6)
    cv.text(OV_X0 + 66, cy - 6, "Decision tracker", 16, C["ink"], "bold")
    x = OV_X0 + 66 + text_width("Decision tracker", 16, True) + 14
    x += doc_chip(cv, x, cy - 24, "decisions.jsonl", h=22, size=10.5, centre=False) + 6
    doc_chip(cv, x, cy - 24, "DECISIONS.md", h=22, size=10.5, centre=False)
    cv.text(OV_X0 + 66, cy + 17, TRACKER_TEXT, 12, C["muted"])
    for k, role in enumerate(ROLES):
        avatar(cv, 1316 + k * 30, cy - 12, role, r=13)
    cv.text(1300, cy + 20, "all users steer the process here", 12.5, C["ink"], "bold")
    for x in OV_MIDS:
        cv.path(
            f"M{x},{OV_TOP + OV_BH + 4} V{top - 4}",
            C["gate"],
            "m-ink",
            dash="5 4",
            sw=2,
            marker_start="m-ink",
        )
    cv.text(OV_MIDS[0] + 10, OV_TOP + OV_BH + 21, "gates, answers", 11.5, C["gate"], "bold")


OV_BLOCKS = [
    {
        "x": OV_MIDS[0] - 195,
        "w": 390,
        "style": "light",
        "color": C["sa"],
        "icon": "spec",
        "kicker": "STATIONS 1–4",
        "title": "Specification Design",
        "steps": ["1 Plan  ·  2 Design", "3 Stories and tasks  ·  4 Test plan"],
        "agent": "Planning, Design, Story, Test-plan agents",
        "docs": ["epic.md", "design.md", "stories.md", "testing.md"],
        "people": ["PO", "SA", "QE"],
        "gates": "G1–G4",
    },
    {
        "x": OV_MIDS[1] - 195,
        "w": 390,
        "style": "dark",
        "color": C["ai_soft"],
        "icon": "robot",
        "kicker": "STATIONS 5–6",
        "title": "AI Software Factory",
        "steps": [
            "5 Build: stories in waves, tasks by agents at once,",
            "two reviews per story  ·  6 Review of the epic",
        ],
        "agent": "Orchestrator, task agents, reviewers",
        "docs": ["commit per story", "execution-report.md", "code-review.md"],
        "people": ["ENG", "SA", "QE"],
        "gates": "G5–G6",
    },
    {
        "x": OV_MIDS[2] - 185,
        "w": 370,
        "style": "light",
        "color": C["release"],
        "icon": "rocket",
        "kicker": "STATIONS 7–9",
        "title": "Deploy & Test",
        "steps": ["7 Acceptance  ·  8 Release", "9 Deploy & Test"],
        "agent": "Acceptance, Release, Deploy agents",
        "docs": ["testing.md", "CHANGELOG.md", "deploy-report.md"],
        "people": ["PO", "ENG", "QE"],
        "gates": "G7–G9",
    },
]


OV_PROJECT = [  # the project's inputs, top to bottom: icon, title, where, what, the people, colour
    ("map", "Roadmap", "ROADMAP.md", "in what order: the epics, their stories", ["PO", "SA"], C["project"]),
    ("architecture", "Architecture", "ARCHITECTURE.md", "how to build the system", ["SA"], C["project"]),
    ("kanban", "Backlog", "in Jira", "what: epics, stories, bugs, requests", ["PO"], C["jira"]),
]
OV_CARD_H, OV_CARD_GAP = 84, 20


def ov_project(cv, x, w):
    """The project's three inputs, stacked: the roadmap, the architecture, the backlog."""
    for i, (name, title, where, what, people, color) in enumerate(OV_PROJECT):
        y = OV_TOP + i * (OV_CARD_H + OV_CARD_GAP)
        cv.rect(x, y, w, OV_CARD_H, "#ffffff", rx=14, sw=0, shadow=True)
        cv.rect(x, y, 5, OV_CARD_H, color, rx=2.5, sw=0)
        cv.circle(x + 32, y + 42, 21, "#ffffff", color, sw=2.4)
        icon(cv, name, x + 32, y + 42, color, scale=0.52, width=3.4)
        cv.text(x + 62, y + 27, title, 15, C["ink"], "bold")
        if where.endswith(".md"):
            doc_chip(cv, x + 62, y + 36, where, h=22, size=10.5, centre=False)
        else:
            cv.text(x + 62, y + 52, where, 12, C["jira"], "bold")
        cv.text(x + 62, y + 74, what, 11.5, C["muted"])
        for k, role in enumerate(reversed(people)):
            avatar(cv, x + w - 20 - k * 25, y + 22, role, r=11)


def ov_block(cv, b):
    x, w, top, h = b["x"], b["w"], OV_TOP, OV_BH
    dark = b["style"] == "dark"
    ink, text, kc = ("#ffffff", "#dbe4ff", b["color"]) if dark else (C["ink"], C["text"], b["color"])
    if dark:
        cv.rect(x, top, w, h, "url(#fac)", rx=18, sw=0, shadow=True)
    else:
        cv.rect(x, top, w, h, "#ffffff", rx=18, sw=0, shadow=True)
        cv.rect(x, top, w, 6, b["color"], rx=3, sw=0)
    cv.text(x + 18, top + 30, b["kicker"], 11.5, kc, "bold")
    icon(cv, b["icon"], x + w - 34, top + 36, kc, scale=0.7, width=3)
    cv.text(x + 18, top + 58, b["title"], 19, ink, "bold")
    cv.add(
        f'<text x="{x + 18}" y="{top + 82}" font-size="13" fill="{text}" xml:space="preserve">'
        f'<tspan x="{x + 18}">{escape(b["steps"][0])}</tspan>'
        f'<tspan x="{x + 18}" dy="17">{escape(b["steps"][1])}</tspan></text>'
    )
    aw = ai_chip(cv, x + 18, top + 118, b["agent"], size=12, h=26)
    if dark:  # an outline, so the chip shows on the dark block
        cv.rect(x + 18, top + 118, aw, 26, "none", C["ai_soft"], rx=13, sw=1.4)
    dx, dy = x + 18, top + 156
    for doc in b["docs"]:
        dw = 34 + len(doc) * 11 * 0.61
        if dx + dw > x + w - 18:
            dx, dy = x + 18, dy + 30
        dx += doc_chip(cv, dx, dy, doc, h=24, size=11, centre=False) + 8
    py = top + h - 34
    px = x + 18 + 14
    for role in b["people"]:
        avatar(cv, px, py, role, r=14)
        px += 31
    px += gate_pill(cv, px - 8, py - 12, b["gates"], size=12, h=24) + 2
    cv.text(px, py + 4.5, "people approve", 12.5, ink, "bold")


def overview_svg():
    cv = Canvas()
    cv.rect(0, 0, OV_W, OV_H, "url(#bg)", rx=0, sw=0)
    cv.text(40, 50, "AI SDLC at a glance", 30, C["ink"], "bold")
    cv.text(
        40,
        80,
        "Each epic is taken from the roadmap in its order and built as the architecture says, through three "
        "blocks and back to the backlog. AI agents do the work; people steer and approve it in the decision "
        "tracker; the monitor shows every run.",
        14.5,
        C["muted"],
    )
    ov_monitor(cv, 108, 66)
    ov_project(cv, 40, 250)
    for b in OV_BLOCKS:
        ov_block(cv, b)
    tracker_top = OV_TOP + OV_BH + 30
    ov_tracker(cv, tracker_top, 74)
    mid = OV_TOP + OV_BH / 2
    for x1, x2 in ((720, 760), (1150, 1190)):
        cv.path(f"M{x1 + 3},{mid} H{x2 - 5}", C["text"], "m-ink", sw=3)
    # the roadmap gives the next epic; the architecture says how to build it
    step = OV_CARD_H + OV_CARD_GAP
    cv.path(f"M293,{OV_TOP + OV_CARD_H / 2} H325", C["text"], "m-ink", sw=3)
    cv.path(f"M293,{OV_TOP + step + OV_CARD_H / 2} H325", C["project"], "m-ink", sw=2, dash="6 4")
    # the PO plans the backlog's items into the roadmap
    by, ry = OV_TOP + 2 * step + OV_CARD_H / 2, OV_TOP + OV_CARD_H / 2
    cv.path(f"M38,{by} H24 V{ry} H37", C["po"], "m-PO", dash="6 4", sw=2)
    rotated_chip(cv, 24, (by + ry) / 2, "PO plans", C["po"], C["po_fill"], size=10.5, h=18)
    # what the delivery finds goes back to the backlog
    bot, ry = OV_TOP + OV_BH, tracker_top + 74 + 30
    cv.path(f"M{OV_X1 + 2},{mid} H1584 V{ry} H230 V{bot + 5}", C["loop"], "m-loop", dash="8 5", sw=2.4)
    label = "L5 · what the tests in the environment and the users find goes back to the backlog"
    cv.chip(900 - chip_width(label, 12.5) / 2, ry - 13, label, C["loop"], C["loop_fill"], size=12.5, h=26)
    # change requests come in at any time
    cy = ry + 34
    cv.rect(40, cy, 560, 56, C["po_fill"], C["po"], rx=12, sw=1.6)
    avatar(cv, 66, cy + 28, "PO", r=14)
    cv.text(90, cy + 23, "Change requests, at any time", 13.5, C["po"], "bold")
    cv.text(
        90,
        cy + 42,
        "a bug or a new story; the Impact agent analyses it, PO and SA triage it",
        12.5,
        C["text"],
    )
    cv.path(f"M120,{cy - 2} V{bot + 5}", C["po"], "m-PO", dash="6 4", sw=2)
    # the key
    x, ky = 650, cy + 16
    x += ai_chip(cv, x, ky, "AI agent") + 8
    cv.text(x, ky + 16.5, "does the work", 12.5, C["text"])
    x += text_width("does the work", 12.5) + 26
    avatar(cv, x + 12, ky + 12, "QE", r=13)
    cv.text(x + 32, ky + 16.5, "a person approves", 12.5, C["text"])
    x += 32 + text_width("a person approves", 12.5) + 26
    x += gate_pill(cv, x, ky, "G1", size=12) + 8
    cv.text(x, ky + 16.5, "a quality gate", 12.5, C["text"])
    x += text_width("a quality gate", 12.5) + 26
    x += doc_chip(cv, x, ky, "epic.md", h=24, size=11, centre=False) + 8
    cv.text(x, ky + 16.5, "a document", 12.5, C["text"])
    # every step leaves a trace
    ty = cy + 80
    cv.rect(40, ty, 1520, 44, "#ffffff", "#dee2e6", rx=12, sw=1)
    cv.text(58, ty + 27, "Every step leaves a trace:", 13, C["ink"], "bold")
    x = 58 + text_width("Every step leaves a trace:", 13, True) + 18
    x += doc_chip(cv, x, ty + 10, "a document in git", h=24, size=11, centre=False) + 14
    x += cv.chip(x, ty + 10, "a status in Jira", C["jira"], C["jira_fill"], size=11.5, h=24) + 14
    lw = len("an event in the run's log") * 11 * 0.61 + 18
    cv.rect(x, ty + 10, lw, 24, C["code_bg"], rx=6, sw=0)
    cv.text(x + 9, ty + 26.5, "an event in the run's log", 11, C["code_head"], family=MONO)
    x += lw + 14
    x += gate_pill(cv, x, ty + 10, "a decision record at each gate", size=11.5) + 14
    cv.text(
        x,
        ty + 27,
        "The monitor shows the run live; reconcile checks it against git and Jira.",
        12.5,
        C["muted"],
    )
    return svg_document(OV_W, OV_H, "AI SDLC at a glance", cv.items)


# ================================================================ 1. the flow

FL_W = 1600
ST_R = 40
BX0, BX1 = 240, 1560  # the bands, right of the backlog
BL_X0, BL_X1 = 40, 220  # the backlog
DEF_TOP, BAND_H = 150, 384
FAC_TOP, FAC_H = DEF_TOP + BAND_H + 52, 318
DEL_TOP = FAC_TOP + FAC_H + 52
CR_TOP, CR_H = DEL_TOP + BAND_H + 24, 252
CTRL_TOP, CTRL_H = CR_TOP + CR_H + 24, 268
CARDS_TOP = CTRL_TOP + CTRL_H + 24
FL_H = CARDS_TOP + 300 + 74
DEF_Y, DEL_Y = DEF_TOP + 92, DEL_TOP + 92
DEF_X = [405, 735, 1065, 1395]
DEL_X = [1320, 920, 520]

STATION_COLOR = {
    1: C["po"],
    2: C["sa"],
    3: C["sa"],
    4: C["qe"],
    5: C["ai_dark"],
    6: C["ai_epic"],
    7: C["po"],
    8: C["release"],
    9: C["operate"],
}

# A station: its agent drafts a document, a person approves it at the gate.
DEFINE = [
    {
        "n": 1,
        "icon": "spec",
        "title": "Plan",
        "agent": "Planning agent",
        "doc": "epic.md",
        "roles": ["PO"],
        "gate": "G1 · Scope",
    },
    {
        "n": 2,
        "icon": "architecture",
        "title": "Design",
        "agent": "Design agent",
        "doc": "design.md",
        "roles": ["SA"],
        "gate": "G2 · Design",
    },
    {
        "n": 3,
        "icon": "split",
        "title": "Stories and tasks",
        "agent": "Story agent",
        "doc": "stories.md · Jira",
        "roles": ["PO", "SA"],
        "gate": "G3 · Story map",
    },
    {
        "n": 4,
        "icon": "checklist",
        "title": "Test plan",
        "agent": "Test-plan agent",
        "doc": "testing.md § plan",
        "roles": ["QE"],
        "gate": "G4 · Test plan",
    },
]
DELIVER = [
    {
        "n": 7,
        "icon": "accept",
        "title": "Acceptance",
        "agent": "Acceptance agent",
        "doc": "testing.md § acceptance",
        "roles": ["PO", "QE"],
        "gate": "G7 · Accepted",
    },
    {
        "n": 8,
        "icon": "tag",
        "title": "Release",
        "agent": "Release agent",
        "doc": "CHANGELOG.md · v2.4.0",
        "roles": ["PO", "ENG"],
        "gate": "G8 · Release",
    },
    {
        "n": 9,
        "icon": "rocket",
        "title": "Deploy & Test",
        "agent": "Deploy agent",
        "doc": "deploy-report.md",
        "roles": ["ENG", "QE"],
        "gate": "G9 · Verified",
    },
]
BACKLOG_ITEMS = [
    ("Epics", "#7048e8"),
    ("Stories", "#2f9e44"),
    ("Bugs", "#e03131"),
    ("Change requests", "#e8590c"),
]

# The factory as one block: (icon or role, title, text, gate, the people beside the gate)
FAC_TILES = [
    ("split", "Waves", "stories with no open dependency start at the same time", None, []),
    (
        "robot",
        "Agents in parallel",
        "a story's tasks at once: code, tests, documents, each agent in its own sandbox",
        None,
        [],
    ),
    ("checklist", "Checks", "lint, types and tests on every story and after every merge", None, []),
    (
        "magnifier",
        "Review 1 · AI",
        "a fresh agent reviews the story: criteria, design, security, tests",
        None,
        [],
    ),
    ("ENG", "Review 2 · Engineer", "the pull request: approve or ask for changes", "G5 · Story", []),
    ("layers", "Epic review", "AI reviews the whole epic and audits its tests", "G6 · Epic", ["SA", "QE"]),
]
FAC_DOCS = [
    "commit KEY-123 per story",
    "pull request",
    "execution-report.md",
    "code-review.md",
    "testing.md § audit",
]

# Change requests: where one comes from, and its routes (type, where it belongs, what happens, stations)
CR_SOURCE = "a bug or a whole new story, from a stakeholder, a user, QE or operations"
CR_IMPACT = "the stories, design, contracts and tests it touches; its size; a bug or a new story"
CR_TRIAGE = "choose the route; the choice is a decision record in changes.md"
CR_ROUTES = [
    ("BUG", "in the epic being built", "a fix story in the factory's next wave", [5]),
    (
        "BUG",
        "in a released version",
        "a patch X.Y.Z: the fix story, its check, the release, the deploy",
        [5, 7, 8, 9],
    ),
    (
        "STORY",
        "inside the current epic",
        "G1 and G3 again, the test plan updated (G4), the next wave",
        [1, 3, 4, 5],
    ),
    ("STORY", "for a later epic", "to the backlog, planned with a next epic", ["Backlog"]),
]

JIRA_LINES = [
    ([3], "creates the stories and sub-tasks, with links and Fix Version"),
    ([5, 6], "move each story and sub-task as its agents work"),
    ([7, 9], "a failed check becomes a Bug linked to its story"),
    ([8], "releases the Fix Version, with the release notes"),
]
CHANGELOG = [
    ("head", "## 2.4.0 — 2026-12-10"),
    ("text", "Epic PAY-120 · Refunds"),
    ("key", "Added"),
    ("text", "- PAY-121 Refund API for card payments"),
    ("text", "- PAY-131 Partial refund limits (CR)"),
    ("key", "Fixed"),
    ("text", "- PAY-118 Double refund on retry (2.3.1)"),
]


def station(cv, cx, cy, st):
    """The station's circle, then its agent, the document it drafts, the people and their gate."""
    color = STATION_COLOR[st["n"]]
    cv.rect(cx - 140, cy + 78, 280, 204, "#f8fafc", "#e9ecef", rx=14, sw=1)
    cv.circle(cx, cy, ST_R, "#ffffff", color, sw=4, shadow=True)
    icon(cv, st["icon"], cx, cy, color, scale=0.9)
    cv.badge(cx + 30, cy - 30, st["n"], color)
    cv.text(cx, cy + 64, st["title"], 16, C["ink"], "bold", anchor="middle")
    w = pill_width(st["agent"], 12, icon_space=29)
    ai_chip(cv, cx - w / 2, cy + 90, st["agent"], h=26)
    cv.path(f"M{cx},{cy + 118} V{cy + 129}", C["faint"], "m-slate", sw=1.8)
    doc_chip(cv, cx, cy + 132, st["doc"])
    cv.path(f"M{cx},{cy + 160} V{cy + 171}", C["faint"], "m-slate", sw=1.8)
    rows = [cy + 206] if len(st["roles"]) == 1 else [cy + 190, cy + 222]
    for role, y in zip(st["roles"], rows, strict=True):
        person_row(cv, cx, y, role)
    pill_row(cv, cx, cy + 246, [("gate", st["gate"])])


def band(cv, top, label):
    cv.rect(BX0, top, BX1 - BX0, BAND_H, "#ffffff", rx=20, sw=0, shadow=True)
    cv.text(BX0 + 24, top + 30, label, 12, C["muted"], "bold")


def flow_svg():
    cv = Canvas()
    cv.rect(0, 0, FL_W, FL_H, "url(#bg)", rx=0, sw=0)
    cv.text(40, 52, "AI SDLC: an epic's way through the AI Software Factory", 30, C["ink"], "bold")
    cv.text(
        40,
        80,
        "At every station an AI agent drafts the result and a person approves it at a quality gate. "
        "Every failure feeds back, and every step leaves a trace.",
        15,
        C["muted"],
    )
    x = 40
    cv.text(x, 117, "Roles", 13, C["muted"], "bold")
    x += 50
    for role in ROLES:
        x += role_pill(cv, x, 100, role) + 8
    x += 12
    x += ai_chip(cv, x, 100, "AI agents") + 12
    cv.text(x, 117, "do the work; the people pass the quality gates G1–G9", 13, C["muted"])

    project_column(cv)

    # define the epic: stations 1-4, left to right
    band(cv, DEF_TOP, "SPECIFICATION DESIGN  ·  STATIONS 1–4  ·  AN AGENT DRAFTS, A PERSON APPROVES")
    cv.path(f"M{BL_X1 + 2},{DEF_Y} H{DEF_X[0] - ST_R - 8}", C["text"], "m-ink", sw=3)
    cv.text(
        (BL_X1 + DEF_X[0] - ST_R) / 2, DEF_Y - 10, "the next epic", 12, C["muted"], "bold", anchor="middle"
    )
    cv.text((BL_X1 + DEF_X[0] - ST_R) / 2, DEF_Y + 22, "in order", 12, C["muted"], "bold", anchor="middle")
    for a, b in zip(DEF_X, DEF_X[1:], strict=False):
        cv.path(f"M{a + ST_R + 6},{DEF_Y} H{b - ST_R - 8}", C["faint"], "m-slate", sw=3.5)
    for cx, st in zip(DEF_X, DEFINE, strict=True):
        station(cv, cx, DEF_Y, st)

    # into the factory, and out of it
    cv.path(f"M{DEF_X[3]},{DEF_TOP + BAND_H + 2} V{FAC_TOP - 4}", C["text"], "m-ink", sw=3)
    cv.text(
        DEF_X[3] - 12,
        DEF_TOP + BAND_H + 31,
        "approved: epic.md, design.md, stories.md, testing.md",
        12.5,
        C["muted"],
        "bold",
        anchor="end",
    )
    factory_block(cv, BX0, FAC_TOP, BX1 - BX0, FAC_H)
    cv.path(f"M{DEL_X[0]},{FAC_TOP + FAC_H + 2} V{DEL_Y - ST_R - 8}", C["text"], "m-ink", sw=3)
    cv.text(
        DEL_X[0] - 12,
        FAC_TOP + FAC_H + 31,
        "the epic's build, reviewed (G6)",
        12.5,
        C["muted"],
        "bold",
        anchor="end",
    )

    # deliver: stations 7-9, right to left, back into the backlog
    band(cv, DEL_TOP, "DEPLOY & TEST  ·  STATIONS 7–9  ·  AN AGENT PREPARES, A PERSON APPROVES")
    for a, b in zip(DEL_X, DEL_X[1:], strict=False):
        cv.path(f"M{a - ST_R - 6},{DEL_Y} H{b + ST_R + 8}", C["faint"], "m-slate", sw=3.5)
    for cx, st in zip(DEL_X, DELIVER, strict=True):
        station(cv, cx, DEL_Y, st)
    cv.path(f"M{DEL_X[2] - ST_R - 6},{DEL_Y} H{BL_X1 + 4}", C["loop"], "m-loop", dash="9 6", sw=3)
    cv.chip(BX0 + 8, DEL_Y - 44, "L5 · bugs and new needs", C["loop"], C["loop_fill"], size=12, h=24)

    # L4: a failed acceptance check goes back into the factory
    cv.path(
        f"M{DEL_X[0] + ST_R + 4},{DEL_Y} H1535 V{FAC_TOP + FAC_H + 5}",
        C["loop"],
        "m-loop",
        dash="8 5",
        sw=2.6,
    )
    cv.chip(1368, DEL_Y + 10, "L4 · failed check → fix", C["loop"], C["loop_fill"], size=12, h=24)

    change_band(cv, CR_TOP)
    tracker_card(cv, BL_X0, CTRL_TOP, 750, CTRL_H)
    monitor_card(cv, BL_X0 + 770, CTRL_TOP, BX1 - BL_X0 - 770, CTRL_H)

    # the cards
    w = (BX1 - BL_X0 - 40) // 3
    jira_card(cv, BL_X0, CARDS_TOP, w)
    release_card(cv, BL_X0 + w + 20, CARDS_TOP, w)
    logging_card(cv, BL_X0 + 2 * (w + 20), CARDS_TOP, w)

    flow_key(cv, CARDS_TOP + 338)
    return svg_document(FL_W, FL_H, "AI SDLC: an epic's way through the AI Software Factory", cv.items)


ROADMAP_EPICS = [
    ("PAY-120 Refunds", "S1 · S2 · S3 · S4"),
    ("PAY-140 Invoices", None),
    ("PAY-160 Payouts", None),
]
ARCH_TEXT = "how to build the system: the components, the contracts, the stack, the rules every agent follows"
ROADMAP_TEXT = "the order of the epics and of each epic's stories: the sequence the factory runs"


def project_card(cv, top, h, color, name, title, sub):
    """A card of the project column: its icon, title and document; return the column's x, width, centre."""
    x0, w = BL_X0, BL_X1 - BL_X0
    cx = x0 + w / 2
    cv.rect(x0, top, w, h, "#ffffff", rx=20, sw=0, shadow=True)
    cv.rect(x0, top, w, 6, color, rx=3, sw=0)
    cv.circle(cx, top + 52, 28, "#ffffff", color, sw=3.2, shadow=True)
    icon(cv, name, cx, top + 52, color, scale=0.72, width=3)
    cv.text(cx, top + 104, title, 17, C["ink"], "bold", anchor="middle")
    if sub.endswith(".md"):
        doc_chip(cv, cx, top + 116, sub, h=24, size=11)
    else:
        cv.text(cx, top + 124, sub, 12.5, C["muted"], anchor="middle")
    return x0, w, cx


def project_column(cv):
    """The project's inputs beside the bands: the roadmap, the architecture and the backlog."""
    # the roadmap: what comes next, at the level of the define band
    top, h = DEF_TOP, BAND_H
    x0, w, cx = project_card(cv, top, h, C["project"], "map", "Roadmap", "ROADMAP.md")
    cv.text(cx, top + 166, wrap(ROADMAP_TEXT, w - 28, 12), 12, C["text"], anchor="middle", lh=15)
    y = top + 232
    for i, (epic, stories) in enumerate(ROADMAP_EPICS):
        rh = 40 if stories else 27
        cv.rect(x0 + 14, y, w - 28, rh, "#ffffff", "#dee2e6", rx=8, sw=1.2)
        cv.badge(x0 + 30, y + 14, i + 1, C["project"], r=9, size=10.5)
        cv.text(x0 + 46, y + 18.5, epic, 12, C["ink"], "bold")
        if stories:
            cv.text(x0 + 46, y + 33, stories, 11, C["muted"])
        y += rh + 5
    avatar(cv, x0 + 30, top + h - 24, "PO", r=12)
    avatar(cv, x0 + 56, top + h - 24, "SA", r=12)
    cv.text(x0 + 76, top + h - 19.5, "keep its order", 12, C["muted"], "bold")

    # the architecture: how to build, at the level of the factory
    top, h = FAC_TOP, FAC_H
    x0, w, cx = project_card(cv, top, h, C["project"], "architecture", "Architecture", "ARCHITECTURE.md")
    cv.text(cx, top + 166, wrap(ARCH_TEXT, w - 28, 12), 12, C["text"], anchor="middle", lh=15)
    person_row(cv, cx, top + h - 26, "SA", size=12)
    cv.path(f"M{x0 + w + 2},{top + h / 2} H{BX0 - 3}", C["project"], "m-ink", sw=2.4)

    # the backlog: everything not yet planned, at the level of the deliver band
    top, h = DEL_TOP, BAND_H
    x0, w, cx = project_card(cv, top, h, C["jira"], "kanban", "Backlog", "in Jira")
    y = top + 142
    for label, color in BACKLOG_ITEMS:
        cv.rect(x0 + 16, y, w - 32, 28, "#ffffff", "#dee2e6", rx=8, sw=1.2)
        cv.rect(x0 + 16, y, 6, 28, color, rx=3, sw=0)
        cv.text(x0 + 32, y + 19, label, 12.5, color, "bold")
        y += 35
    person_row(cv, cx, y + 22, "PO")
    cv.text(
        cx,
        y + 54,
        ["orders it, and plans", "its items into the roadmap"],
        12,
        C["muted"],
        anchor="middle",
        lh=15,
    )

    # the PO plans the backlog's items into the roadmap
    by, ry = DEL_TOP + 70, DEF_TOP + 300
    cv.path(f"M{BL_X0 - 2},{by} H22 V{ry} H{BL_X0 - 3}", C["po"], "m-PO", dash="7 5", sw=2.2)
    rotated_chip(cv, 22, (by + ry) / 2, "the PO plans the next epics", C["po"], C["po_fill"], size=12, h=24)


def change_band(cv, top):
    x0 = BL_X0
    cv.rect(x0, top, BX1 - x0, CR_H, "#ffffff", rx=20, sw=0, shadow=True)
    cv.text(
        x0 + 24, top + 30, "CHANGE REQUESTS  ·  AT ANY TIME: A BUG OR A WHOLE STORY", 12, C["muted"], "bold"
    )
    pc, bw, bh = top + 142, 210, 124
    by = pc - bh / 2
    xs = [x0 + 24, x0 + 264, x0 + 504]
    # the request: from anyone
    x = xs[0]
    cv.rect(x, by, bw, bh, C["po_fill"], C["po"], rx=14, sw=1.6, shadow=True)
    for i, role in enumerate(("QE", "ENG", "PO")):
        avatar(cv, x + 22 + i * 15, by + 28, role, r=12)
    cv.text(x + 76, by + 33, "Change request", 14, C["ink"], "bold")
    cv.text(x + 14, by + 60, wrap(CR_SOURCE, bw - 28, 12), 12, C["text"], lh=15)
    # the impact, analysed by an agent
    x = xs[1]
    cv.rect(x, by, bw, bh, "url(#fac)", C["ai_dark"], rx=14, sw=0, shadow=True)
    icon(cv, "robot", x + 26, by + 29, "#ffffff", scale=0.55, width=3.6)
    cv.text(x + 48, by + 33, "Impact agent", 14, "#ffffff", "bold")
    cv.text(x + 14, by + 60, wrap(CR_IMPACT, bw - 28, 12), 12, "#dbe4ff", lh=15)
    # the triage, by two people
    x = xs[2]
    cv.rect(x, by, bw, bh, C["sa_fill"], C["sa"], rx=14, sw=1.6, shadow=True)
    avatar(cv, x + 22, by + 28, "PO", r=12)
    avatar(cv, x + 46, by + 28, "SA", r=12)
    cv.text(x + 68, by + 33, "Triage", 14, C["ink"], "bold")
    cv.text(x + 14, by + 60, wrap(CR_TRIAGE, bw - 28, 12), 12, C["text"], lh=15)
    for a, b in zip(xs, xs[1:], strict=False):
        cv.path(f"M{a + bw},{pc} H{b - 3}", C["text"], "m-ink", sw=2)
    # a change request is a backlog item
    cv.path(f"M{xs[0]},{by + 22} H{x0 + 12} V{top - 22}", C["po"], "m-PO", dash="6 4", sw=1.8)
    # the routes
    rx0, rh = x0 + 760, 40
    rw = BX1 - 24 - rx0
    for i, (kind, where, what, stations) in enumerate(CR_ROUTES):
        y = top + 50 + i * 48
        cv.path(f"M{xs[2] + bw},{pc} H{rx0 - 24} V{y + rh / 2} H{rx0 - 3}", C["sa"], "m-SA", sw=1.6)
        cv.rect(rx0, y, rw, rh, "#f8f9fa", "#dee2e6", rx=10, sw=1.2)
        color, fill = (C["red"], "#fff5f5") if kind == "BUG" else (C["check"], C["check_fill"])
        cv.chip(rx0 + 10, y + 9, kind, color, fill, size=11, h=22)
        cv.text(rx0 + 74, y + 17, where, 13, C["ink"], "bold")
        cv.text(rx0 + 74, y + 33, what, 12, C["muted"])
        bx = rx0 + rw - 18
        for s in reversed(stations):
            if s == "Backlog":
                w = chip_width(s, 11)
                cv.chip(bx + 10 - w, y + 9, s, C["jira"], C["jira_fill"], size=11, h=22)
                bx -= w + 6
            else:
                cv.badge(bx, y + rh / 2, s, STATION_COLOR[s], r=10, size=11)
                bx -= 24


def factory_block(cv, x0, y0, w, h):
    cv.rect(x0, y0, w, h, "url(#fac)", rx=22, sw=0, shadow=True)
    cv.circle(x0 + 48, y0 + 46, 26, "#ffffff")
    icon(cv, "robot", x0 + 48, y0 + 48, C["ai_dark"], scale=0.8, width=3)
    cv.text(x0 + 88, y0 + 42, "AI Software Factory", 24, "#ffffff", "bold")
    cv.text(
        x0 + 88,
        y0 + 64,
        "Agents build, check and review the epic's stories in parallel. The Engineer passes "
        "G5 on each story; the Architect and the QE pass G6 on the epic.",
        13,
        C["ai_soft"],
    )
    cv.text(
        x0 + w - 24, y0 + 42, "stations 5 and 6  ·  inside: diagram 2", 13, C["ai_soft"], "bold", anchor="end"
    )
    n = len(FAC_TILES)
    gap, ty, th = 20, y0 + 104, 128
    tw = (w - 48 - (n - 1) * gap) // n
    xs = [x0 + 24 + i * (tw + gap) for i in range(n)]
    for (lo, hi), label in (((0, 4), "5 · BUILD EACH STORY, IN PARALLEL"), ((5, 5), "6 · EPIC REVIEW")):
        a, b = xs[lo] + 4, xs[hi] + tw - 4
        cv.path(f"M{a},{ty - 6} V{ty - 12} H{b} V{ty - 6}", "#8c9eff", sw=1.4)
        cv.text((a + b) / 2, ty - 18, label, 11.5, C["ai_soft"], "bold", anchor="middle")
    for i, (x, (name, title, body, gate, people)) in enumerate(zip(xs, FAC_TILES, strict=True)):
        cv.add(
            f'<rect x="{x}" y="{ty}" width="{tw}" height="{th}" rx="14" fill="#ffffff" fill-opacity="0.09" '
            f'stroke="#ffffff" stroke-opacity="0.3" stroke-width="1.2"/>'
        )
        if name in ROLES:
            avatar(cv, x + 26, ty + 28, name, r=14)
        else:
            icon(cv, name, x + 26, ty + 28, "#ffffff", scale=0.6, width=3.4)
        cv.text(x + 48, ty + 33, title, 13, "#ffffff", "bold")
        cv.text(x + 14, ty + 58, wrap(body, tw - 28, 12), 12, "#dbe4ff", lh=15)
        if gate:
            gw = gate_pill(cv, x + 14, ty + th - 30, gate, size=11, h=22, light=True)
            for k, role in enumerate(people):
                avatar(cv, x + 14 + gw + 18 + k * 26, ty + th - 19, role, r=12)
        if i:
            gx = x - gap / 2
            cv.path(
                f"M{gx - 3},{ty + th / 2 - 7} L{gx + 4},{ty + th / 2} L{gx - 3},{ty + th / 2 + 7}",
                "#ffffff",
                sw=2.4,
            )
    cy = ty + th + 8
    mid = (xs[0] + xs[1] + tw) / 2
    label = "blocked → a person answers"
    cw = 56 + chip_width(label, 12) - 10
    cv.rect(mid - cw / 2, cy, cw, 24, C["po_fill"], C["po"], rx=12, sw=1.4)
    for k, role in enumerate(("ENG", "SA", "PO")):
        avatar(cv, mid - cw / 2 + 13 + k * 13, cy + 12, role, r=10)
    cv.text(mid - cw / 2 + 52, cy + 16.3, label, 12, C["po"], "bold")
    loops = [
        ((2, 2), "L1 · red check → fix"),
        ((3, 4), "L2 · review findings → rework"),
        ((5, 5), "L3 · finding → fix story"),
    ]
    for (lo, hi), label in loops:
        mid = (xs[lo] + xs[hi] + tw) / 2
        cv.chip(mid - chip_width(label, 12) / 2, cy, label, C["loop"], C["loop_fill"], size=12, h=24)
    dy = cy + 36
    cv.text(xs[0], dy + 16, "WRITES", 11, C["ai_soft"], "bold")
    dx = xs[0] + 62
    for label in FAC_DOCS:
        dx += doc_chip(cv, dx, dy, label, h=24, centre=False) + 10


def card_head(cv, x, y, w, name, color, title, sub):
    cv.rect(x, y, w, 300, "#ffffff", rx=18, sw=0, shadow=True)
    cv.rect(x, y, w, 6, color, rx=3, sw=0)
    cv.circle(x + 36, y + 42, 24, "#ffffff", color, sw=2.2)
    icon(cv, name, x + 36, y + 42, color, scale=0.72, width=3.2)
    cv.text(x + 70, y + 38, title, 17, C["ink"], "bold")
    cv.text(x + 70, y + 58, sub, 12.5, C["muted"])


def jira_card(cv, x, y, w):
    card_head(
        cv,
        x,
        y,
        w,
        "kanban",
        C["jira"],
        "Jira: work items and statuses",
        "Tasks and statuses in Jira, not in GitHub; code in git",
    )
    cx = x + 20
    for label, color in (
        ("Epic", "#7048e8"),
        ("Story", "#2f9e44"),
        ("Sub-task", C["ai"]),
        ("Bug", "#e03131"),
        ("Change Request", C["po"]),
        ("Fix Version", "#495057"),
    ):
        cx += cv.chip(cx, y + 78, label, color, "#ffffff", size=11.5) + 6
    row1 = [
        ("To Do", "#495057", "#f1f3f5"),
        ("In Progress", C["jira"], C["jira_fill"]),
        ("AI review", C["ai_dark"], C["ai_fill"]),
    ]
    row2 = [("Code review", C["eng"], C["eng_fill"]), ("Done", C["release"], "#ebfbee")]
    for ry, row, start in ((y + 116, row1, x + 20), (y + 150, row2, x + 40)):
        cx = start
        for i, (label, color, fill) in enumerate(row):
            if i or ry != y + 116:
                cv.path(f"M{cx - 2},{ry + 13} h14", C["faint"], "m-slate", sw=2)
                cx += 18
            cx += cv.chip(cx, ry, label, color, fill, size=12) + 4
    cv.chip(cx + 16, y + 150, "Blocked", C["red"], "#fff5f5", size=12)
    ly = y + 204
    for stations, line in JIRA_LINES:
        bx = x + 30
        for s in stations:
            cv.badge(bx, ly - 4, s, STATION_COLOR[s], r=10, size=11)
            bx += 24
        cv.text(bx - 6, ly, line, 12, C["text"])
        ly += 23


def release_card(cv, x, y, w):
    card_head(
        cv,
        x,
        y,
        w,
        "tag",
        C["release"],
        "Release: version and changelog",
        "Every epic ships as its own version, after G8 and G9",
    )
    cx = x + 20
    for label in ("epic → 2.4.0", "fix → 2.4.1", "milestone → 3.0.0"):
        cx += cv.chip(cx, y + 78, label, C["release"], "#ebfbee", size=12) + 8
    bx, by, bw = x + 20, y + 116, w - 40
    cv.rect(bx, by, bw, 132, C["code_bg"], rx=10, sw=0)
    ty = by + 22
    for kind, line in CHANGELOG:
        color = {"head": C["code_head"], "key": C["code_key"], "text": C["code_text"]}[kind]
        cv.text(bx + 14, ty, line, 12, color, "bold" if kind != "text" else "normal", family=MONO)
        ty += 16
    icon(cv, "git", x + 34, y + 274, C["release"], scale=0.5, width=3.4)
    cv.text(x + 50, y + 278, "git tag v2.4.0  ·  Jira version 2.4.0 released", 12.5, C["text"], "bold")


TRACKER_KINDS = [
    ("GATE", "a gate G1–G9 passed, and why"),
    ("QUESTION", "a blocked story's answer"),
    ("TRIAGE", "a change request's route"),
    ("WAIVER", "a waived check, a held finding"),
    ("RUN", "the run's plan; resume or new"),
]


def tracker_card(cv, x0, top, w, h):
    """The decision tracker: every user steers the process through it."""
    cv.rect(x0, top, w, h, "#ffffff", rx=20, sw=0, shadow=True)
    cv.rect(x0, top, w, 6, C["gate"], rx=3, sw=0)
    cv.text(
        x0 + 24, top + 32, "DECISION TRACKER  ·  ALL USERS STEER THE PROCESS HERE", 12, C["muted"], "bold"
    )
    bx, by, bw, bh = x0 + 212, top + 50, 210, 172
    for i, role in enumerate(ROLES):
        y = top + 76 + i * 40
        name, color, _ = ROLES[role]
        avatar(cv, x0 + 40, y, role, r=14)
        cv.text(x0 + 62, y + 4.5, name, 12.5, color, "bold")
        cv.path(
            f"M{x0 + 184},{y} H{bx - 4}", color, f"m-{role}", dash="5 4", sw=1.8, marker_start=f"m-{role}"
        )
    cv.rect(bx, by, bw, bh, C["gate"], rx=14, sw=0, shadow=True)
    icon(cv, "decision", bx + 28, by + 30, C["gate_icon"], scale=0.55, width=3.6)
    cv.text(bx + 52, by + 35, "Decision tracker", 15, "#ffffff", "bold")
    doc_chip(cv, bx + 16, by + 56, "decisions.jsonl", h=24, size=11, centre=False)
    doc_chip(cv, bx + 16, by + 88, "DECISIONS.md", h=24, size=11, centre=False)
    cv.text(bx + 16, by + 136, ["append-only; only its", "command writes it"], 11.5, "#dee2e6", lh=15)
    lx = bx + bw + 36
    cv.path(f"M{bx + bw + 2},{by + bh / 2} H{lx - 4}", C["text"], "m-ink", sw=2)
    for i, (kind, text) in enumerate(TRACKER_KINDS):
        y = top + 54 + i * 33
        cv.rect(lx, y, x0 + w - 24 - lx, 27, "#f8f9fa", "#dee2e6", rx=7, sw=1.1)
        cv.chip(lx + 6, y + 4, kind, C["gate"], "#ffffff", size=9.5, h=19)
        cv.text(lx + 84, y + 18, text, 12, C["text"])
    cv.text(
        x0 + 24,
        top + h - 18,
        "The run waits on an open decision; the agents read each answer and go on.",
        12.5,
        C["muted"],
    )


def monitor_card(cv, x0, top, w, h):
    """The factory monitor: a page that follows each run from its event log."""
    cv.rect(x0, top, w, h, "#ffffff", rx=20, sw=0, shadow=True)
    cv.rect(x0, top, w, 6, C["operate"], rx=3, sw=0)
    cv.text(
        x0 + 24, top + 32, "FACTORY MONITOR  ·  READS THE EVENT LOG, WRITES NOTHING", 12, C["muted"], "bold"
    )
    # what it reads
    for i, (doc, note) in enumerate((("events.jsonl", "every step's events"), ("transcripts", "the tokens"))):
        y = top + 66 + i * 70
        doc_chip(cv, x0 + 24, y, doc, h=24, size=11, centre=False)
        cv.text(x0 + 24, y + 42, note, 11.5, C["muted"])
        cv.path(f"M{x0 + 162},{y + 12} H{x0 + 196}", C["operate"], "m-mon", sw=2)
    # the page, in small
    px, py, pw, ph = x0 + 200, top + 48, w - 224, 178
    cv.rect(px, py, pw, ph, "#f8fafc", C["operate"], rx=10, sw=1.6)
    cv.text(px + 12, py + 20, "Now: v2 › v2.5 › wave 2 › PAY-144", 11.5, C["ink"], "bold")
    cv.text(px + pw - 12, py + 20, "4:29 working  ·  ~3 h to go", 11.5, C["operate"], "bold", anchor="end")
    tiles = [
        ("8 / 12", "stories"),
        ("2", "sent back"),
        ("1630", "tests"),
        ("1 / 4", "findings"),
        ("$40.75", "tokens"),
    ]
    tw = (pw - 24 - 4 * 6) / len(tiles)
    for i, (value, label) in enumerate(tiles):
        tx = px + 12 + i * (tw + 6)
        cv.rect(tx, py + 30, tw, 38, "#ffffff", "#dee2e6", rx=6, sw=1)
        cv.text(tx + 8, py + 49, value, 13, C["ink"], "bold")
        cv.text(tx + 8, py + 62, label, 10, C["muted"])
    cw, cy0, ch = (pw - 24 - 2 * 8) / 3, py + 78, 88
    charts = ("burn-down", "velocity", "review findings")
    for i, name in enumerate(charts):
        cx = px + 12 + i * (cw + 8)
        cv.rect(cx, cy0, cw, ch, "#ffffff", "#dee2e6", rx=6, sw=1)
        cv.text(cx + 8, cy0 + 15, name, 10.5, C["muted"], "bold")
        base = cy0 + ch - 10
        if i == 0:
            pts = [(0, 52), (14, 54), (30, 54), (44, 44), (60, 30), (76, 26), (100, 26), (118, 18)]
            line = " ".join(f"{cx + 10 + a * (cw - 20) / 118:.1f},{base - b * 0.9:.1f}" for a, b in pts)
            cv.add(f'<polyline points="{line}" fill="none" stroke="{C["eng"]}" stroke-width="2"/>')
            done = [(0, 0), (30, 0), (44, 10), (60, 26), (76, 30), (100, 30), (118, 36)]
            line = " ".join(f"{cx + 10 + a * (cw - 20) / 118:.1f},{base - b * 0.9:.1f}" for a, b in done)
            cv.add(f'<polyline points="{line}" fill="none" stroke="{C["check"]}" stroke-width="2"/>')
        elif i == 1:
            bars = [28, 29, 31, 34, 36, 30, 32, 26]
            bw = (cw - 20) / len(bars)
            for k, v in enumerate(bars):
                color = C["po"] if v > 33 else C["eng"]
                cv.rect(cx + 10 + k * bw + 1.5, base - v * 1.5, bw - 3, v * 1.5, color, rx=1.5, sw=0)
        else:
            for k, (label, v, color) in enumerate(
                (("HIGH", 1, C["check"]), ("MED", 2, C["check"]), ("LOW", 1, "#f59f00"))
            ):
                y = cy0 + 26 + k * 18
                cv.text(cx + 8, y + 10, label, 9.5, C["muted"], "bold")
                cv.rect(cx + 44, y, v * (cw - 60) / 2, 12, color, rx=2, sw=0)
    cv.text(
        x0 + 24,
        top + h - 18,
        "where the run is · what waits for whom · time · failures · tests · findings · tokens and cost · "
        "history",
        12.5,
        C["muted"],
    )


def logging_card(cv, x, y, w):
    card_head(
        cv,
        x,
        y,
        w,
        "log",
        C["operate"],
        "Logging: every step leaves a trace",
        "The run can be followed live and checked afterwards",
    )
    nodes = [
        ("log", "event log", ["every step and", "every tool call"]),
        ("monitor", "live monitor", ["progress, waits,", "failures, cost"]),
        ("reconcile", "reconcile", ["claims vs git", "and Jira"]),
    ]
    xs = [x + w / 6, x + w / 2, x + 5 * w / 6]
    for i, (cx, (name, title, sub)) in enumerate(zip(xs, nodes, strict=True)):
        cv.circle(cx, y + 112, 28, C["mon_fill"], C["operate"], sw=2)
        icon(cv, name, cx, y + 112, C["operate"], scale=0.7, width=3.2)
        if i:
            cv.path(f"M{xs[i - 1] + 34},{y + 112} H{cx - 36}", C["operate"], "m-mon", sw=2.2)
        cv.text(cx, y + 160, title, 13, C["ink"], "bold", anchor="middle")
        cv.text(cx, y + 177, sub, 11.5, C["muted"], anchor="middle", lh=14)
    icon(cv, "decision", x + 34, y + 226, C["operate"], scale=0.5, width=3.4)
    cv.text(
        x + 52, y + 231, "Decision log: every gate passed and every answer, with its reason", 12, C["text"]
    )
    cv.rect(x + 20, y + 250, w - 40, 32, C["loop_fill"], C["loop"], rx=16, sw=1.4)
    icon(cv, "loop", x + 40, y + 266, C["loop"], scale=0.5, width=3.6)
    cv.text(
        x + 56, y + 271, "L6 · factory loop: the metrics tune the rules and prompts", 12.5, C["loop"], "bold"
    )


def flow_key(cv, y):
    x = BL_X0
    cv.badge(x + 12, y, 1, C["ai_dark"], r=12, size=12)
    cv.text(x + 30, y + 4.5, "a station", 13, C["text"])
    x += 110
    x += ai_chip(cv, x, y - 12, "AI agent") + 8
    cv.text(x, y + 4.5, "drafts and builds", 13, C["text"])
    x += text_width("drafts and builds", 13) + 26
    x += doc_chip(cv, x, y - 12, "a document", h=24, centre=False) + 26
    avatar(cv, x + 13, y, "PO")
    cv.text(x + 32, y + 4.5, "a person, in the role's colour", 13, C["text"])
    x += 32 + text_width("a person, in the role's colour", 13) + 26
    x += gate_pill(cv, x, y - 12, "G", size=12) + 8
    label = "a quality gate: approved, or back to its step"
    cv.text(x, y + 4.5, label, 13, C["text"])
    x += text_width(label, 13) + 26
    x += cv.chip(x, y - 12, "L", C["loop"], C["loop_fill"], size=12, h=24) + 8
    cv.text(x, y + 4.5, "a feedback loop", 13, C["text"])


# ================================================================ 2. the factory inside

FW, FH = 1560, 1760
GANTT_H, STORY_H, EPIC_H = 418, 486, 270
FX0, FX1 = 40, 1520

FAC_INPUTS = [  # icon, title, note, gate, colour, document
    ("spec", "Epic", "goal, acceptance criteria, Definition of Done", "G1", C["ai"], "epic.md"),
    ("architecture", "Design", "components, contracts, the decisions taken", "G2", C["ai"], "design.md"),
    (
        "split",
        "Stories",
        "each story's tasks, the dependencies, the waves",
        "G3",
        C["ai"],
        "stories.md",
    ),
    (
        "checklist",
        "Test plan",
        "each criterion mapped to a test or a person's check",
        "G4",
        C["ai"],
        "testing.md § plan",
    ),
    (
        "architecture",
        "Architecture",
        "how to build the system: components, contracts, stack",
        None,
        C["ai"],
        "ARCHITECTURE.md",
    ),
    (
        "decision",
        "Factory rules",
        "coding guide, review checklist, checks; kept by SA and ENG",
        None,
        C["ai"],
        "factory-rules.md",
    ),
    (
        "spec",
        "Change requests",
        "a bug or a whole story, triaged by PO and SA",
        None,
        C["po"],
        "changes.md",
    ),
]
FAC_IN_H = 136

# The time line of one epic: (story, wave, [(stage, start, end)]); 120 units of time.
GANTT = [
    ("S1 · PAY-121", 1, [("t", 0, 14), ("c", 14, 18), ("ai", 18, 23), ("eng", 23, 30), ("m", 30, 32)]),
    (
        "S2 · PAY-122",
        1,
        [
            ("t", 0, 11),
            ("red", 11, 14),
            ("t", 14, 19),
            ("c", 19, 23),
            ("ai", 23, 28),
            ("eng", 28, 34),
            ("m", 34, 36),
        ],
    ),
    (
        "S3 · PAY-123",
        1,
        [
            ("t", 0, 16),
            ("c", 16, 20),
            ("ai", 20, 25),
            ("t", 25, 29),
            ("c", 29, 33),
            ("ai", 33, 37),
            ("eng", 37, 42),
            ("m", 42, 44),
        ],
    ),
    ("S4 · PAY-124", 2, [("t", 45, 59), ("c", 59, 63), ("ai", 63, 68), ("eng", 68, 74), ("m", 74, 76)]),
    ("S5 · PAY-125", 2, [("t", 45, 56), ("c", 56, 60), ("ai", 60, 65), ("eng", 65, 72), ("m", 72, 74)]),
    ("S6 · PAY-126", 3, [("t", 77, 88), ("c", 88, 92), ("ai", 92, 96), ("eng", 96, 100), ("m", 100, 102)]),
    ("CR · PAY-131", 3, [("t", 77, 84), ("c", 84, 87), ("ai", 87, 91), ("eng", 91, 96), ("m", 96, 98)]),
]
GANTT_EPIC = [("er", 103, 112), ("t", 112, 115), ("c", 115, 118), ("g6", 118, 120)]
GANTT_MARKS = [(44.5, "wave 1 merged"), (76.5, "wave 2 merged"), (102.5, "all merged")]
STAGE = {  # fill, stroke, label colour, label
    "t": (C["ai_fill"], C["ai_light"], None, None),
    "c": (C["check"], C["check"], "#ffffff", "checks"),
    "red": (C["red"], C["red"], "#ffffff", "red"),
    "ai": (C["ai_dark"], C["ai_dark"], "#ffffff", "AI"),
    "eng": (C["eng_fill"], C["eng"], C["eng"], "Eng"),
    "m": (C["gate"], C["gate"], None, None),
    "er": (C["ai_epic"], C["ai_epic"], "#ffffff", "epic review"),
    "g6": (C["gate"], C["gate"], C["gate_icon"], "G6"),
}
GANTT_KEY = [
    ("t", "tasks: 3 agents at once"),
    ("c", "checks"),
    ("red", "red check → fix (L1)"),
    ("ai", "Review 1 · AI"),
    ("eng", "Review 2 · Engineer (G5)"),
    ("m", "merge"),
    ("er", "epic review + test audit"),
    ("g6", "G6 approved"),
]
GX0, GX1, GUNITS = 250, 1494, 120

# One story in detail: the boxes of the pipeline after the tasks.
STORY_BOXES = [  # x, w, style, kicker, title, text, icon, gate
    (
        600,
        165,
        "ai",
        "INTEGRATE",
        "Story lead",
        "merges the tasks in the story's branch: one commit KEY-123",
        "git",
        None,
    ),
    (
        791,
        165,
        "check",
        "CHECKS",
        "Automatic",
        "lint, types, unit and integration tests, the plan's tests",
        "checklist",
        None,
    ),
    (
        982,
        165,
        "dark",
        "REVIEW 1",
        "AI reviewer",
        "a fresh agent: the criteria, the design, security, the tests",
        "magnifier",
        None,
    ),
    (
        1173,
        165,
        "eng",
        "REVIEW 2",
        "Engineer",
        "the pull request: approve, or ask for changes",
        ("ENG",),
        "G5 · Story",
    ),
    (
        1364,
        132,
        "merge",
        "MERGE",
        "Epic branch",
        "one story at a time; the checks again on the result",
        "git",
        None,
    ),
]
TASKS = [
    ("T1 · Code agent", "implements the change"),
    ("T2 · Test agent", "writes the story's planned tests"),
    ("T3 · Docs agent", "documents, contracts, migrations"),
]
STORY_JIRA = [
    (215, "Story: In Progress"),
    (455, "Sub-tasks: To Do → Done"),
    (1064, "Story: AI review"),
    (1255, "Story: Code review"),
    (1430, "Story: Done"),
]
STORY_DOCS = [
    (215, "stories.md · design.md"),
    (455, "code · tests · docs"),
    (682, "commit KEY-123"),
    (873, "test-report.xml"),
    (1064, "PR #N: findings"),
    (1255, "PR #N: approved"),
    (1430, "execution-report.md"),
]
EPIC_DOCS = [
    (215, "test-report.xml"),
    (490, "code-review.md  ·  testing.md § audit"),
    (795, "fix commit + regression test"),
    (1085, "decisions.jsonl: G6"),
    (1393, "testing.md § acceptance"),
]
STORY_LOG = [
    (215, "story.start"),
    (455, "task.* · tool.used"),
    (682, "story.commit"),
    (873, "check.*"),
    (1064, "review.finding"),
    (1255, "gate.passed G5"),
    (1430, "story.merged"),
]
BOX_STYLE = {  # fill, stroke, title, text, kicker
    "ai": (C["ai_fill"], C["ai"], C["ink"], C["text"], C["ai"]),
    "check": (C["check_fill"], C["check"], C["ink"], C["text"], C["check"]),
    "dark": ("url(#fac)", C["ai_dark"], "#ffffff", "#dbe4ff", C["ai_soft"]),
    "eng": (C["eng_fill"], C["eng"], C["ink"], C["text"], C["eng"]),
    "merge": ("#ffffff", C["gate"], C["ink"], C["text"], C["gate"]),
    "gate": ("#ffffff", C["gate"], C["ink"], C["text"], C["gate"]),
}


def fbox(cv, x, y, w, h, style, kicker, title, body, name=None, gate=None):
    fill, stroke, tcolor, bcolor, kcolor = BOX_STYLE[style]
    cv.rect(x, y, w, h, fill, stroke, rx=12, sw=1.6, shadow=True)
    cv.text(x + 12, y + 20, kicker, 10.5, kcolor, "bold")
    if isinstance(name, tuple):  # the people who pass this box
        for k, role in enumerate(reversed(name)):
            avatar(cv, x + w - 22 - k * 31, y + 22, role, r=14)
    elif name:
        icon(cv, name, x + w - 20, y + 20, kcolor, scale=0.45, width=3.8)
    cv.text(x + 12, y + 42, title, 14, tcolor, "bold")
    cv.text(x + 12, y + 62, wrap(body, w - 24, 12), 12, bcolor, lh=15)
    if gate:
        gate_pill(cv, x + 12, y + h - 32, gate, size=11, h=22)


def card(cv, top, h, n, title):
    cv.rect(FX0, top, FX1 - FX0, h, "#ffffff", rx=16, sw=0, shadow=True)
    cv.badge(66, top + 28, n, C["ai_dark"], r=13, size=13)
    cv.text(88, top + 33, title, 16, C["ink"], "bold")


def factory_svg():
    cv = Canvas()
    cv.rect(0, 0, FW, FH, "url(#bg)", rx=0, sw=0)
    cv.text(40, 50, "Inside the AI Software Factory", 30, C["ink"], "bold")
    cv.text(
        40,
        78,
        "Stations 5 and 6 of the flow, for one epic: the stories built in waves, each story's tasks "
        "run by agents at the same time, two reviews per story and one review of the whole epic.",
        14.5,
        C["muted"],
    )

    # what comes in: approved at stations 1-4
    cv.text(
        40,
        114,
        "IN: THE DOCUMENTS APPROVED AT STATIONS 1–4, THE ARCHITECTURE AND THE RULES, THE CHANGE REQUESTS",
        12,
        C["muted"],
        "bold",
    )
    n, ch = len(FAC_INPUTS), FAC_IN_H
    w, top = (FX1 - FX0 - (n - 1) * 16) // n, 124
    for i, (name, title, note, gate, color, doc) in enumerate(FAC_INPUTS):
        x = FX0 + i * (w + 16)
        cv.rect(
            x,
            top,
            w,
            ch,
            "#ffffff" if color == C["ai"] else C["po_fill"],
            color if color != C["ai"] else "none",
            rx=14,
            sw=1.4,
            shadow=True,
        )
        icon(cv, name, x + 28, top + 32, color, scale=0.6, width=3.4)
        cv.text(x + 54, top + 37, title, 14, C["ink"], "bold")
        if gate:
            gate_pill(cv, x + w - 12 - pill_width(gate, 11), top + 14, gate, size=11, h=22)
        cv.text(x + 16, top + 62, wrap(note, w - 32, 12), 12, C["muted"], lh=15)
        doc_chip(cv, x + 16, top + ch - 34, doc, h=24, size=11, centre=False)
        cv.path(f"M{x + w / 2},{top + ch + 2} V{top + ch + 20}", C["faint"], sw=2)
    cv.path(f"M{FX0 + w / 2},{top + ch + 20} H{FX0 + (n - 1) * (w + 16) + w / 2}", C["faint"], sw=2)
    cv.path(f"M{(FX0 + FX1) / 2},{top + ch + 20} V{top + ch + 38}", C["faint"], "m-slate", sw=2)

    # the orchestrator
    oy = top + ch + 42
    cv.rect(FX0, oy, FX1 - FX0, 72, "url(#fac)", rx=16, sw=0, shadow=True)
    cv.circle(80, oy + 36, 22, "#ffffff")
    icon(cv, "robot", 80, oy + 38, C["ai_dark"], scale=0.66, width=3.4)
    cv.text(114, oy + 30, "Orchestrator agent", 17, "#ffffff", "bold")
    cv.text(
        114,
        oy + 52,
        "orders the stories into waves by their dependencies  ·  gives each story a team of agents "
        "in its own git worktree  ·  takes a triaged change request into the next wave  ·  merges "
        "the stories one at a time  ·  moves Jira  ·  logs every event",
        12.5,
        C["ai_soft"],
    )
    cv.path(f"M{(FX0 + FX1) / 2},{oy + 74} V{oy + 108}", C["text"], "m-ink", sw=2.4)

    gantt(cv, oy + 112)
    story_top = oy + 112 + GANTT_H + 32
    epic_top = story_top + STORY_H + 30
    factory_key(cv, epic_top + EPIC_H + 34)
    story_detail(cv, story_top)
    epic_review(cv, epic_top)
    return svg_document(FW, FH, "Inside the AI Software Factory", cv.items)


def gx(t):
    return GX0 + t * (GX1 - GX0) / GUNITS


def segment(cv, kind, t1, t2, y, h=22):
    fill, stroke, tc, label = STAGE[kind]
    x1, x2 = gx(t1) + 1, gx(t2) - 1
    cv.rect(x1, y, x2 - x1, h, fill, stroke, rx=4, sw=1.2)
    if kind == "t":
        for i in range(3):
            cv.rect(x1 + 4, y + 4 + i * 5.5, max(3, x2 - x1 - 8), 3.2, C["ai_light"], rx=1.6, sw=0)
    elif label and x2 - x1 >= len(label) * 10.5 * 0.6 + 6:
        cv.text((x1 + x2) / 2, y + h / 2 + 3.8, label, 10.5, tc, "bold", anchor="middle")


def gantt(cv, top):
    card(cv, top, GANTT_H, 1, "Waves: the stories of a wave run at the same time")
    cv.text(
        88,
        top + 55,
        "Two levels of parallel work: up to N stories at once and, inside each story, up to M agents "
        "at once. Stories merge one at a time; a wave starts when the one before it is merged.",
        12.5,
        C["muted"],
    )
    x, ky = 88, top + 66
    for kind, label in GANTT_KEY:
        fill, stroke, _, _ = STAGE[kind]
        cv.rect(x, ky, 24, 14, fill, stroke, rx=3, sw=1.2)
        if kind == "t":
            for i in range(3):
                cv.rect(x + 3, ky + 2.5 + i * 3.6, 18, 2.2, C["ai_light"], rx=1, sw=0)
        cv.text(x + 30, ky + 11.5, label, 11.5, C["text"])
        x += 30 + text_width(label, 11.5) + 20
    lanes_top = top + 104
    y, groups, prev_wave = lanes_top, {}, None
    for label, wave, segments in GANTT:
        if prev_wave is not None and wave != prev_wave:
            y += 14
        groups.setdefault(wave, [y, y])[1] = y + 22
        cv.text(146, y + 15.5, label, 12, C["po"] if label.startswith("CR") else C["ink"], "bold")
        for kind, t1, t2 in segments:
            segment(cv, kind, t1, t2, y)
        y += 30
        prev_wave = wave
    for wave, (g1, g2) in groups.items():
        cv.rect(64, g1, 72, g2 - g1, C["ai_fill"], C["ai_light"], rx=8, sw=1.2)
        cv.text(100, (g1 + g2) / 2 + 4, f"WAVE {wave}", 11, C["ai"], "bold", anchor="middle")
    ey = y + 20
    cv.rect(64, ey, 72, 22, "#f3f0ff", C["ai_epic"], rx=8, sw=1.2)
    cv.text(100, ey + 15, "EPIC", 11, C["ai_epic"], "bold", anchor="middle")
    cv.text(146, ey + 15.5, "epic branch", 12, C["ink"], "bold")
    cv.path(f"M{gx(0)},{ey + 11} H{gx(102.5)}", C["check"], sw=3)
    for _, _, segments in GANTT:
        cv.circle(gx(segments[-1][2]), ey + 11, 5.5, "#ffffff", C["check"], sw=2.2)
    for kind, t1, t2 in GANTT_EPIC:
        segment(cv, kind, t1, t2, ey)
    for t, label in GANTT_MARKS:
        cv.add(
            f'<line x1="{gx(t)}" y1="{lanes_top - 4}" x2="{gx(t)}" y2="{ey + 26}" stroke="{C["faint"]}" '
            f'stroke-width="1.2" stroke-dasharray="4 4"/>'
        )
        cv.text(gx(t) + 4, lanes_top - 8, label, 10.5, C["muted"], "bold")
    cv.path(f"M{GX0},{ey + 44} H{GX1}", C["faint"], "m-slate", sw=1.6)
    cv.text(GX1 - 12, ey + 39, "time", 11, C["muted"], anchor="end")


def story_detail(cv, top):
    card(cv, top, STORY_H, 2, "One story, in detail: its tasks at the same time, then two reviews")
    pc = top + 202
    bh = 130
    by = pc - bh / 2
    # the person a blocked story asks
    ex, ey, ew = 840, top + 46, 600
    cv.rect(ex, ey, ew, 40, C["po_fill"], C["po"], rx=12, sw=1.6)
    cv.text(ex + 12, ey + 25, "A blocked story asks", 12.5, C["text"], "bold")
    px = ex + 12 + text_width("A blocked story asks", 12.5, True) + 10
    for role in ("ENG", "SA", "PO"):
        px += role_pill(cv, px, ey + 9, role, short=True, size=11, h=22) + 5
    cv.text(px + 6, ey + 25, "the answer is a decision record", 12.5, C["text"])
    cv.path(
        f"M{ex - 2},{ey + 20} H215 V{by - 4}", C["po"], f"m-{'PO'}", dash="6 4", sw=1.8, marker_start="m-PO"
    )
    cv.text(230, ey + 14, "question / answer", 11, C["po"], "bold")
    # the story lead
    fbox(
        cv,
        120,
        by,
        190,
        bh,
        "ai",
        "STORY LEAD",
        "Story lead agent",
        "reads the story, the design and its tests; splits it into tasks, one Jira sub-task each",
        "robot",
    )
    # the tasks, run by agents at the same time
    tx, tw, th = 340, 230, 60
    tys = [pc - 102 + i * (th + 12) for i in range(3)]
    cv.text(tx + tw / 2, tys[0] - 8, "TASKS, AT THE SAME TIME", 10.5, C["ai"], "bold", anchor="middle")
    for ty, (title, note) in zip(tys, TASKS, strict=True):
        cv.rect(tx, ty, tw, th, C["ai_fill"], C["ai_light"], rx=10, sw=1.4, shadow=True)
        icon(cv, "robot", tx + 24, ty + 31, C["ai"], scale=0.55, width=3.6)
        cv.text(tx + 48, ty + 26, title, 13, C["ink"], "bold")
        cv.text(tx + 48, ty + 44, note, 11.5, C["muted"])
        mid = ty + th / 2
        cv.path(f"M310,{pc} H325 V{mid} H{tx - 3}", C["ai"], "m-ai", sw=1.6)
        cv.path(f"M{tx + tw},{mid} H585 V{pc} H{STORY_BOXES[0][0] - 3}", C["ai"], "m-ai", sw=1.6)
    # integrate, checks, two reviews, merge
    for i, (x, w, style, kicker, title, body, name, gate) in enumerate(STORY_BOXES):
        fbox(cv, x, by, w, bh, style, kicker, title, body, name, gate)
        if i:
            px = STORY_BOXES[i - 1][0] + STORY_BOXES[i - 1][1]
            cv.path(f"M{px},{pc} H{x - 3}", C["text"], "m-ink", sw=1.8)
    # the loops back to the tasks
    bottom, tasks_bot = by + bh, tys[-1] + th
    c_mid, d_mid, e_mid = (STORY_BOXES[k][0] + STORY_BOXES[k][1] / 2 for k in (1, 2, 3))
    l1, l2 = bottom + 56, bottom + 88
    cv.path(f"M{c_mid},{bottom} V{l1} H470 V{tasks_bot + 4}", C["loop"], "m-loop", dash="7 4", sw=2)
    cv.path(f"M{d_mid},{bottom} V{l2}", C["loop"], dash="7 4", sw=2)
    cv.path(f"M{e_mid},{bottom} V{l2} H430 V{tasks_bot + 4}", C["loop"], "m-loop", dash="7 4", sw=2)
    for y, mid, label in (
        (l1, 672, "L1 · red check → the agents fix it, at most N tries"),
        (l2, 760, "L2 · review findings or changes asked → rework"),
    ):
        cv.chip(mid - chip_width(label, 12) / 2, y - 11, label, C["loop"], C["loop_fill"], size=12, h=22)
    # the documents, Jira and the log under the boxes
    dy, jy, ly = top + 382, top + 416, top + 448
    cv.text(64, dy + 16, "DOCS", 10.5, C["ink"], "bold")
    for cx, label in STORY_DOCS:
        doc_chip(cv, cx, dy, label, h=24, size=11)
    cv.text(64, jy + 15, "JIRA", 10.5, C["jira"], "bold")
    cv.text(64, ly + 14, "LOG", 10.5, C["muted"], "bold")
    for cx, label in STORY_JIRA:
        cv.chip(cx - chip_width(label, 11) / 2, jy, label, C["jira"], C["jira_fill"], size=11, h=22)
    for cx, label in STORY_LOG:
        w = len(label) * 10.5 * 0.61 + 16
        cv.rect(cx - w / 2, ly, w, 20, C["code_bg"], rx=5, sw=0)
        cv.text(cx, ly + 14, label, 10.5, C["code_head"], anchor="middle", family=MONO)


def epic_review(cv, top):
    card(cv, top, EPIC_H, 3, "The whole epic: one more review, then gate G6")
    pc = top + 134
    fbox(
        cv,
        120,
        pc - 55,
        190,
        110,
        "ai",
        "AFTER THE LAST WAVE",
        "Epic branch",
        "every story merged; the whole suite runs on the result",
        "git",
    )
    bx, bw, bh = 340, 300, 72
    for y, title, note in (
        (
            pc - 80,
            "Epic review · AI",
            "the epic as one: the design kept, the contracts, duplication, a security scan",
        ),
        (
            pc + 8,
            "Test audit · AI",
            "the tests against the plan: coverage, no skips, no network",
        ),
    ):
        cv.rect(bx, y, bw, bh, "url(#fac)", C["ai_dark"], rx=10, sw=1.4, shadow=True)
        icon(
            cv,
            "layers" if "review" in title else "checklist",
            bx + 24,
            y + 32,
            "#ffffff",
            scale=0.55,
            width=3.6,
        )
        cv.text(bx + 48, y + 26, title, 13, "#ffffff", "bold")
        cv.text(bx + 48, y + 45, wrap(note, bw - 60, 11.5), 11.5, "#dbe4ff", lh=14)
        mid = y + bh / 2
        cv.path(f"M310,{pc} H325 V{mid} H{bx - 3}", C["ai"], "m-ai", sw=1.6)
        cv.path(f"M{bx + bw},{mid} H655 V{pc} H667", C["ai"], "m-ai", sw=1.6)
    fbox(
        cv,
        670,
        pc - 55,
        250,
        110,
        "ai",
        "FIX",
        "Fix the findings",
        "high and medium: a fix story through the story pipeline (L3); low: a backlog task in Jira",
        "loop",
    )
    fbox(
        cv,
        950,
        pc - 55,
        270,
        110,
        "gate",
        "QUALITY GATE",
        "G6 · Epic approved",
        "the Architect: the code against the design; the Quality Engineer: the tests and the audit",
        ("SA", "QE"),
    )
    cv.path(f"M920,{pc} H947", C["text"], "m-ink", sw=1.8)
    cv.path(f"M1220,{pc} H1287", C["text"], "m-ink", sw=1.8)
    cv.rect(1290, pc - 50, 206, 100, "url(#fac)", C["ai_dark"], rx=12, sw=0, shadow=True)
    cv.text(1302, pc - 30, "TO STATION 7", 10.5, C["ai_soft"], "bold")
    cv.text(1302, pc - 8, "Acceptance", 14, "#ffffff", "bold")
    cv.text(
        1302,
        pc + 12,
        wrap("the epic's build at a commit, with the checklist for PO and QE", 182, 12),
        12,
        "#dbe4ff",
        lh=15,
    )
    # L3: each fix runs the story pipeline again
    cv.path(f"M880,{pc - 55} V{top - 4}", C["loop"], "m-loop", dash="7 4", sw=2)
    label = "L3 · each fix runs the story pipeline above"
    cv.chip(892, top - 25, label, C["loop"], C["loop_fill"], size=12, h=22)
    dy = top + 232
    cv.text(64, dy + 16, "DOCS", 10.5, C["ink"], "bold")
    for cx, label in EPIC_DOCS:
        doc_chip(cv, cx, dy, label, h=24, size=11)


def factory_key(cv, y):
    x = 40
    cv.text(x, y + 16, "Key", 13, C["ink"], "bold")
    x += 40
    for role in ROLES:
        x += role_pill(cv, x, y, role) + 8
    x += 8
    x += ai_chip(cv, x, y, "AI agent") + 14
    x += gate_pill(cv, x, y, "G5", size=12) + 8
    cv.text(x, y + 16.5, "a quality gate", 12.5, C["text"])
    x += text_width("a quality gate", 12.5) + 18
    x += cv.chip(x, y, "L1", C["loop"], C["loop_fill"], size=12, h=24) + 8
    cv.text(x, y + 16.5, "a feedback loop", 12.5, C["text"])
    x += text_width("a feedback loop", 12.5) + 18
    cv.text(x, y + 16.5, "CR", 12.5, C["po"], "bold")
    cv.text(x + 26, y + 16.5, "a change request", 12.5, C["text"])
    x += 26 + text_width("a change request", 12.5) + 18
    x += doc_chip(cv, x, y, "file.md", h=24, size=11, centre=False) + 8
    cv.text(x, y + 16.5, "a document", 12.5, C["text"])


# ================================================================ 3. the process

PW = 1560
LANES = [  # x, width, background, title, subtitle
    (20, 270, "#fff9f2", "PEOPLE", "the role, and the gate it passes"),
    (305, 440, "#f4f6fe", "AI FACTORY", "the steps of one run"),
    (760, 350, "#f6f7f9", "DOCUMENTS AND GIT", "what each step writes"),
    (1125, 240, "#eef4ff", "JIRA", "work items and statuses"),
    (1380, 160, "#f1f3f5", "EVENT LOG", "what each step appends"),
]
OWNER_X, OWNER_W = 34, 242
STEP_X, STEP_W = 345, 360
STEP_CX = STEP_X + STEP_W // 2
DOC_X, DOC_W = 790, 305
BUS_X = 750
JIRA_X, JIRA_W = 1137, 216
LOG_X, LOG_W = 1392, 136
LOOP_COL, SKIP_X = 325, 725
PAD, VGAP = 12, 34
DIA_W, DIA_H = 290, 70
LANES_TOP, TOP = 110, 186
LEGEND_H = 196

STEP_STYLE = {
    "step": (C["ai_fill"], C["ai"], None),
    "check": (C["full_fill"], C["full"], None),
    "release": (C["rel_fill"], C["release"], None),
    "note": ("#ffffff", C["ai"], "6 4"),
    "monitor": (C["mon_fill"], C["operate"], None),
    "decision": ("#f8f9fa", C["gate"], None),
}

# A row: the people's box (roles; gate; dir: to, from or both; wait: what waits), the factory's step (kind:
# step, check (only the full check runs it), release, note, monitor), the documents (kind: doc, git, log,
# code), the Jira boxes and the event-log lines. "diamond" adds a decision after the row.
P_PRE = [
    {
        "owner": {
            "roles": ["PO"],
            "text": "Orders the backlog; starts the run: one epic, several, or a whole milestone; "
            "chooses the preset.",
            "dir": "to",
        },
        "step": {
            "kind": "step",
            "title": "0 · Intake",
            "agent": "Orchestrator",
            "body": "Selects the epics, adds the earlier ones not yet released, orders them, skips the "
            "released ones; checks that the tree is clean, every gate green and Jira reachable.",
            "reads": "ROADMAP.md, the backlog, settings and preset, git tags, an unfinished run",
        },
        "docs": [],
        "jira": [{"title": "Backlog read", "note": "the Epics, Bugs and change requests, in the PO's order"}],
        "log": ["run.pending"],
    },
    {
        "owner": {
            "roles": ["PO"],
            "text": "Approves the run's plan: the epics, the checks each runs, the pauses "
            "to expect; resumes an unfinished run or starts a new one.",
            "wait": "The run waits",
            "dir": "both",
        },
        "step": {
            "kind": "step",
            "title": "Run plan recorded, run log opened",
            "agent": "Orchestrator",
            "body": "The approved plan is a decision record; the run's log starts with its estimate.",
            "reads": None,
        },
        "docs": [{"kind": "doc", "title": "decision log", "note": "the run's plan, as a record"}],
        "jira": [{"title": "Fix Version X.Y.0", "note": "created for each epic of the plan"}],
        "log": ["run.start", "run.estimate"],
    },
]

P_EPIC = [
    {
        "key": "plan",
        "owner": {
            "roles": ["PO"],
            "gate": "G1",
            "text": "Approves the epic's scope: the goal, the acceptance "
            "criteria, what is left out; answers the decisions due "
            "at it.",
            "wait": "The epic waits for G1",
            "dir": "both",
        },
        "step": {
            "kind": "step",
            "title": "1 · Plan the epic",
            "agent": "Planning agent",
            "body": "Drafts the roadmap's next epic, with the backlog's items: its goal, acceptance "
            "criteria and Definition of Done; lists the open decisions due at it and the bugs it takes in.",
            "reads": "ROADMAP.md, decision log, open Jira bugs, the last release's reports",
        },
        "docs": [
            {"kind": "doc", "title": "EPIC/epic.md", "note": "goal, criteria, Definition of Done"},
            {"kind": "doc", "title": "decision log", "note": "the gate and the answers"},
        ],
        "jira": [{"title": "Epic: Planned", "note": "the criteria copied into the Epic"}],
        "log": ["epic.start", "gate.passed G1"],
    },
    {
        "owner": {
            "roles": ["SA"],
            "gate": "G2",
            "text": "Approves the design: the components touched, the "
            "contract changes, the decisions it needs.",
            "wait": "The epic waits for G2",
            "dir": "both",
        },
        "step": {
            "kind": "step",
            "title": "2 · Design",
            "agent": "Design agent",
            "body": "Reconciles the epic with the real code; drafts the design: the components, the "
            "contract changes with the tests that pin them, the risks, the decisions to record.",
            "reads": "epic.md, ARCHITECTURE.md, contracts, the code, earlier reviews",
        },
        "docs": [
            {"kind": "doc", "title": "EPIC/design.md", "note": "components, contracts, risks"},
            {"kind": "doc", "title": "ARCHITECTURE.md, contracts", "note": "updated with the design"},
        ],
        "jira": [],
        "log": ["step.end", "gate.passed G2"],
    },
    {
        "owner": {
            "roles": ["PO", "SA"],
            "gate": "G3",
            "text": "Approve the story map: each story small, "
            "valuable and testable; the dependencies and the "
            "waves right.",
            "wait": "The epic waits for G3",
            "dir": "both",
        },
        "step": {
            "kind": "step",
            "title": "3 · Stories and tasks",
            "agent": "Story agent",
            "body": "Splits the epic into 2-5 stories and each story into tasks one agent can do; exact "
            "dependencies and parallel waves; each open bug becomes a story; syncs it all to Jira.",
            "reads": "epic.md, design.md, the roadmap's stories, the code, the open Jira bugs",
        },
        "docs": [
            {"kind": "doc", "title": "EPIC/stories.md", "note": "stories, tasks, dependencies, waves"},
            {"kind": "doc", "title": "EPIC/jira-report.md", "note": "each story and task → its Jira key"},
        ],
        "jira": [
            {"title": "Stories and Sub-tasks", "note": "created under the Epic, To Do, with 'blocks' links"}
        ],
        "log": ["epic.decomposed", "story.synced"],
    },
    {
        "owner": {
            "roles": ["QE"],
            "gate": "G4",
            "text": "Approves the test plan: every criterion covered, the "
            "right layer for each test, the checks a person makes.",
            "wait": "The epic waits for G4",
            "dir": "both",
        },
        "step": {
            "kind": "step",
            "title": "4 · Test plan",
            "agent": "Test-plan agent",
            "body": "Maps every acceptance criterion and Definition-of-Done item to an automated test "
            "(layer, file, name) or to a numbered check for a person.",
            "reads": "epic.md, design.md, stories.md, testing strategy, existing tests",
        },
        "docs": [{"kind": "doc", "title": "EPIC/testing.md § Test plan", "note": "tests, fixtures, checks"}],
        "jira": [{"title": "Epic: Ready", "note": None}],
        "log": ["step.end", "gate.passed G4"],
    },
    {
        "owner": {
            "roles": ["ENG"],
            "gate": "G5",
            "text": "Reviews each story's pull request after the AI review: "
            "approves or asks for changes. Answers a blocked story's "
            "question, or passes it to the SA or the PO.",
            "wait": "Each story waits for its review",
            "dir": "both",
        },
        "step": {
            "kind": "step",
            "title": "5 · Build the stories (diagram 2)",
            "agent": "Orchestrator",
            "body": "Waves of stories in parallel, each in its own worktree; each story's tasks run by "
            "agents at once; checks; Review 1 by an AI agent, Review 2 by the Engineer; merged one at a "
            "time, with the checks again.",
            "reads": "stories, tasks, design, test plan, ARCHITECTURE.md, the factory's rules",
        },
        "docs": [
            {"kind": "git", "title": "git: one commit per story", "note": "KEY-123: title"},
            {
                "kind": "doc",
                "title": "EPIC/execution-report.md",
                "note": "commits, checks, reviews, attempts",
            },
        ],
        "jira": [
            {
                "title": "Story: In Progress → AI review → Code review → Done",
                "note": "the Sub-tasks move as their agents work",
            },
            {"title": "Blocked", "note": "a question, or the tries used up"},
        ],
        "log": ["wave.*", "story.*", "task.*", "review.*", "tool.used"],
    },
    {
        "key": "review",
        "owner": {
            "roles": ["SA", "QE"],
            "gate": "G6",
            "text": "The SA approves the epic's code against the "
            "design; the QE the tests and the audit. A finding "
            "that cannot be fixed now is held as a decision.",
            "wait": "The epic waits for G6",
            "dir": "both",
        },
        "step": {
            "kind": "step",
            "title": "6 · Epic review and test audit",
            "agent": "Epic reviewer",
            "body": "Reviews the whole epic as one, with a security scan; audits the tests against the plan; "
            "fixes every high and medium finding with a regression test through a fix story; defers "
            "a low one.",
            "reads": "the epic's commits and files, design.md, testing.md, the review checklist",
        },
        "docs": [
            {"kind": "doc", "title": "EPIC/code-review.md", "note": "findings, fixes, architecture impact"},
            {"kind": "doc", "title": "EPIC/testing.md § Audit", "note": None},
            {"kind": "git", "title": "git: fix(area): … (epic review #N)", "note": None},
        ],
        "jira": [{"title": "Epic: In review", "note": "a deferred finding: a backlog Task"}],
        "log": ["finding.*", "gate.passed G6"],
        "diamond": {"text": "Last epic of its milestone in the plan?", "key": "milestone", "down": "yes"},
    },
    {
        "key": "milestone-review",
        "step": {
            "kind": "check",
            "title": "6b · Milestone review",
            "agent": "Epic reviewer",
            "body": "Reviews every epic of the milestone built so far as one whole, with the earlier "
            "reviews' open findings; fixes high and medium.",
            "reads": "every review of the milestone, the code of its epics",
        },
        "docs": [{"kind": "doc", "title": "MILESTONE-review.md", "note": None}],
        "jira": [],
        "log": ["finding.*"],
    },
    {
        "key": "acceptance",
        "owner": {
            "roles": ["PO", "QE"],
            "gate": "G7",
            "text": "Start the build at the named commit and run each "
            "check; answer confirmed, failed (what happened) or "
            "waived (why); try again after a fix.",
            "wait": "The run waits for every answer",
            "dir": "both",
            "strong": True,
        },
        "step": {
            "kind": "step",
            "title": "7 · Acceptance",
            "agent": "Acceptance agent",
            "body": "Hands over the numbered checklist with the commit to try; a failed check gets a failure "
            "record, a Jira Bug and a fix story through the factory, then the person tries again.",
            "reads": "the test plan's checks, the Definition of Done",
        },
        "docs": [
            {"kind": "doc", "title": "EPIC/testing.md § Acceptance", "note": "answers, failure records"},
            {"kind": "git", "title": "git: fix(area): … (acceptance)", "note": None},
        ],
        "jira": [{"title": "Epic: Accepted", "note": "a failed check: a Bug linked to its story"}],
        "log": ["step.held", "gate.passed G7"],
    },
    {
        "key": "release",
        "owner": {
            "roles": ["PO", "ENG"],
            "gate": "G8",
            "text": "The PO approves the release and its changelog, "
            "with any waiver; the Engineer approves the release "
            "commit and its checks.",
            "wait": "Waits for the approval",
            "dir": "both",
        },
        "step": {
            "kind": "release",
            "title": "8 · Release X.Y.0",
            "agent": "Release agent",
            "body": "Runs every gate on the release commit; bumps the version; writes the changelog entry "
            "from the commits and the Jira stories and bugs; commits, tags vX.Y.0 and pushes.",
            "reads": "execution report, git log since the last tag, the Fix Version's stories and bugs",
        },
        "docs": [
            {
                "kind": "code",
                "title": "CHANGELOG.md",
                "lines": [
                    "## 2.4.0 — 2026-12-10",
                    "Epic PAY-120 · Refunds",
                    "Added",
                    "- PAY-121 Refund API",
                    "Fixed",
                    "- PAY-118 Double refund",
                ],
            },
            {"kind": "git", "title": "git: Release 2.4.0, tag v2.4.0", "note": "VERSION bumped; pushed"},
        ],
        "jira": [
            {"title": "Fix Version released", "note": "with the release notes from the changelog"},
            {"title": "Fixed Bugs → Done", "note": None},
        ],
        "log": ["release.version", "release.tagged", "gate.passed G8"],
    },
    {
        "key": "deploy",
        "owner": {
            "roles": ["ENG", "QE"],
            "gate": "G9",
            "text": "The ENG approves the deployment and its health; "
            "the QE confirms the tests in the environment. A "
            "failure: a Bug, a rollback, a patch.",
            "wait": "The epic waits for G9",
            "dir": "both",
        },
        "step": {
            "kind": "step",
            "title": "9 · Deploy & Test",
            "agent": "Deploy agent",
            "body": "Deploys the tagged release to the target environment; runs the smoke, end-to-end and "
            "regression tests there; checks health and logs; rolls back on a red check.",
            "reads": "the tag vX.Y.0, the deployment configuration, the test plan's environment checks",
        },
        "docs": [
            {
                "kind": "doc",
                "title": "EPIC/deploy-report.md",
                "note": "environment, version, tests and results, rollback",
            },
        ],
        "jira": [{"title": "Epic: Verified", "note": "a failure: a Bug, Affects Version X.Y.0"}],
        "log": ["deploy.*", "test.*", "gate.passed G9"],
    },
    {
        "owner": {
            "roles": ["PO"],
            "text": "Reads the epic's report: stories, commits, gates, findings, version, reconcile.",
            "dir": "from",
        },
        "step": {
            "kind": "step",
            "title": "Report and reconcile",
            "agent": "Orchestrator",
            "body": "Compares what the steps claimed with git and Jira: commits, tags, statuses, gates. A "
            "report, never a gate.",
            "reads": "the event log, git, Jira",
        },
        "docs": [{"kind": "log", "title": "runs/RUN/reconcile.md", "note": None}],
        "jira": [{"title": "Statuses read", "note": "against the run's claims"}],
        "log": ["epic.end"],
        "diamond": {"text": "Another epic in the plan?", "key": "next", "down": "no"},
    },
]

P_POST = [
    {
        "owner": {
            "roles": ["PO"],
            "text": "Reads the run's summary: the epics released, the findings fixed and held, what is next.",
            "dir": "from",
        },
        "step": {
            "kind": "step",
            "title": "End of the run",
            "agent": "Orchestrator",
            "body": "Closes the run log; reconciles the whole run; the summary: epics released, gates "
            "passed, findings fixed and held, what is next.",
            "reads": "the event log, git, Jira",
        },
        "docs": [{"kind": "log", "title": "runs/RUN/events.jsonl", "note": "run.end; reconcile.md"}],
        "jira": [],
        "log": ["run.end"],
    },
    {
        "after": "dotted",
        "owner": {
            "roles": ["PO"],
            "text": "Orders the backlog again: the Bugs from G7 and G9, the change requests for later, the "
            "new needs.",
            "dir": "to",
        },
        "step": {
            "kind": "note",
            "title": "The next run",
            "body": "Its Plan takes in the backlog: each open Bug becomes a story with a regression test "
            "that follows the bug's steps (L5).",
            "reads": None,
        },
        "docs": [{"kind": "doc", "title": "decision log", "note": "the open decisions"}],
        "jira": [{"title": "Backlog", "note": "Bugs, change requests, new needs: the next epic's input"}],
        "log": [],
    },
]

P_CHANGE = [
    {
        "owner": {
            "roles": ["PO"],
            "text": "Files the request in Jira, or takes it in from a stakeholder, a user, "
            "the QE or operations: a bug, or a whole new story.",
            "dir": "to",
        },
        "step": {
            "kind": "step",
            "title": "CR · Impact analysis",
            "agent": "Impact agent",
            "body": "Reads the request against the code and the documents: the stories, design, contracts "
            "and tests it touches, its size, and whether it is a bug or a new story; proposes a route.",
            "reads": "the request, the epic in progress, design.md, stories.md, the code, the releases",
        },
        "docs": [
            {"kind": "doc", "title": "EPIC/changes.md", "note": "each request: its impact and its route"}
        ],
        "jira": [{"title": "Change Request", "note": "filed; the impact added as a comment"}],
        "log": ["change.filed", "change.analysed"],
    },
    {
        "owner": {
            "roles": ["PO", "SA"],
            "text": "Triage: choose the route. A story inside the epic passes G1 and "
            "G3 again, and the QE updates the test plan (G4).",
            "wait": "The request waits for triage",
            "dir": "both",
        },
        "step": {
            "kind": "step",
            "title": "CR · Route",
            "agent": "Orchestrator",
            "body": "A bug in the epic being built: a fix story in the next wave. A bug in a release: a "
            "patch X.Y.Z. A story inside the epic: the story map and the test plan updated, then the next "
            "wave. A story for later: the backlog.",
            "reads": None,
        },
        "docs": [
            {"kind": "doc", "title": "decision log", "note": "the route and its reason"},
            {"kind": "doc", "title": "EPIC/stories.md", "note": "the fix story or the new story"},
        ],
        "jira": [
            {"title": "→ Bug or Story", "note": "linked to the request; the Fix Version set by the route"}
        ],
        "log": ["change.triaged", "change.routed"],
    },
]

P_DECISION = {
    "owner": {
        "roles": ["PO", "SA", "ENG", "QE"],
        "text": "Every user steers the run here: passes a gate, answers a question, triages a change "
        "request, waives a check, holds a finding, resumes a run or starts a new one.",
        "dir": "both",
        "strong": True,
    },
    "step": {
        "kind": "decision",
        "title": "The decision tracker",
        "body": "Opens a decision for each gate, question and change request; records each answer with its "
        "reason and links. The run waits on an open decision and goes on when it is answered; the agents "
        "read the answers. Only its command writes the log.",
        "reads": None,
    },
    "docs": [
        {"kind": "doc", "title": "decisions.jsonl", "note": "append-only: question, answer, reason, links"},
        {"kind": "doc", "title": "DECISIONS.md", "note": "generated from the log, never edited"},
    ],
    "jira": [{"title": "Linked to its Epic or Story", "note": "each decision names its work item"}],
    "log": ["decision.opened", "decision.answered", "gate.passed G#"],
}
P_MONITOR = {
    "feeds": True,
    "owner": {
        "roles": ["PO", "SA", "ENG", "QE"],
        "text": "Anyone on the team watches the run live, and opens an earlier run from its history.",
        "dir": "both",
    },
    "step": {
        "kind": "monitor",
        "title": "The factory monitor",
        "body": "A local page that follows the active run live. It reads the event log and the agents' token "
        "counts, writes nothing, and never slows the run.",
        "reads": None,
    },
    "docs": [
        {"kind": "log", "title": "runs/RUN/events.jsonl", "note": "every step's events, every tool call"},
        {"kind": "log", "title": "agent session transcripts", "note": "tokens per step and per story"},
    ],
    "jira": [],
    "log": [],
}
MONITOR_SHOWS = [
    ("Now", "the node running: milestone › epic › station › wave › story › task; the estimate to finish."),
    (
        "Waiting for people",
        "each open gate G1–G9, each blocked story and each change request waiting for triage, with "
        "its role and how long it waits.",
    ),
    ("Time", "the working time, with the time waiting for people and between sessions shown apart."),
    ("Run tree", "every epic, station, wave, story and task with its status, agent, attempts and commit."),
    (
        "Burn-down and velocity",
        "stories left and done over time; time per story; first-pass rate of each review.",
    ),
    ("Failure surface", "what was sent back, failed, blocked or asked, with where and why."),
    ("Quality", "tests per epic, red and green; findings of both story reviews and of the epic review."),
    ("Cost", "the tokens of each station, story, task and review, priced at the list price."),
]


def p_measure(row):
    step = row["step"]
    tag = pill_width(step["agent"], 11, icon_space=29) + 10 if step.get("agent") else 0
    step["_title"] = wrap(step["title"], STEP_W - 2 * PAD - tag, 15, True)
    step["_body"] = wrap(step["body"], STEP_W - 2 * PAD, 12.5)
    step["_reads"] = wrap("Reads: " + step["reads"], STEP_W - 2 * PAD, 11.5) if step.get("reads") else []
    h = PAD + len(step["_title"]) * 19.5 + 4 + len(step["_body"]) * 16.5
    if step["_reads"]:
        h += 6 + len(step["_reads"]) * 15
    step["_h"] = int(h + PAD)
    owner = row.get("owner")
    if owner:
        owner["_lines"] = wrap(owner["text"], OWNER_W - 2 * PAD, 12.5)
        owner["_h"] = int(PAD + 28 + len(owner["_lines"]) * 16.5 + (22 if owner.get("wait") else 0) + PAD)
    for doc in row["docs"]:
        doc["_title"] = wrap(doc["title"], DOC_W - 2 * PAD - 14, 12, True)
        if doc["kind"] == "code":
            doc["_note"] = doc["lines"]
            doc["_h"] = int(16 + 16 + len(doc["lines"]) * 15 + 10)
        else:
            doc["_note"] = wrap(doc["note"], DOC_W - 2 * PAD - 14, 11.5) if doc.get("note") else []
            doc["_h"] = int(18 + len(doc["_title"]) * 16 + len(doc["_note"]) * 15)
    for box in row["jira"]:
        box["_title"] = wrap(box["title"], JIRA_W - 2 * PAD, 12, True)
        box["_note"] = wrap(box["note"], JIRA_W - 2 * PAD, 11.5) if box.get("note") else []
        box["_h"] = int(18 + len(box["_title"]) * 16 + len(box["_note"]) * 15)
    row["_log_h"] = int(16 + len(row["log"]) * 15) if row["log"] else 0


def p_step(cv, step, y):
    fill, stroke, dash = STEP_STYLE[step["kind"]]
    cv.rect(STEP_X, y, STEP_W, step["_h"], fill, stroke, rx=10, dash=dash, sw=1.8)
    if step.get("agent"):  # the agent that does the step
        w = pill_width(step["agent"], 11, icon_space=29)
        ai_chip(cv, STEP_X + STEP_W - PAD - w, y + 9, step["agent"], size=11, h=22)
    if step["kind"] == "check":  # a tag on the top border
        tx = STEP_X + PAD
        cv.rect(tx, y - 10, 106, 20, C["full"], C["full"], rx=10, sw=1)
        cv.text(tx + 53, y + 4, "full check only", 11, "#ffffff", "bold", anchor="middle")
    cy = y + PAD + 15
    cy += cv.text(STEP_X + PAD, cy, step["_title"], 15, C["ink"], "bold", lh=19.5) + 4
    cy += cv.text(STEP_X + PAD, cy, step["_body"], 12.5, C["text"], lh=16.5)
    if step["_reads"]:
        cv.text(STEP_X + PAD, cy + 6, step["_reads"], 11.5, C["muted"], style="italic", lh=15)


def p_owner(cv, owner, y):
    _, color, fill = ROLES[owner["roles"][0]]
    cv.rect(OWNER_X, y, OWNER_W, owner["_h"], fill, color, rx=16, sw=2.6 if owner.get("strong") else 1.8)
    px = OWNER_X + PAD
    for role in owner["roles"]:
        px += role_pill(cv, px, y + PAD, role, short=True, size=11, h=22) + 5
    if owner.get("gate"):
        gate_pill(
            cv, OWNER_X + OWNER_W - PAD - pill_width(owner["gate"], 11), y + PAD, owner["gate"], size=11, h=22
        )
    cy = y + PAD + 40
    cy += cv.text(OWNER_X + PAD, cy, owner["_lines"], 12.5, C["text"], lh=16.5)
    if owner.get("wait"):
        pause_mark(cv, OWNER_X + PAD, cy - 4, color)
        cv.text(OWNER_X + PAD + 14, cy + 6, owner["wait"], 11.5, color, "bold")


def p_doc(cv, doc, y):
    x, w, h = DOC_X, DOC_W, doc["_h"]
    if doc["kind"] == "code":
        cv.rect(x, y, w, h, C["code_bg"], rx=8, sw=0)
        cv.text(x + PAD, y + 20, doc["title"], 12, C["code_key"], "bold", family=MONO)
        ty = y + 38
        for line in doc["_note"]:
            color = (
                C["code_head"]
                if line.startswith("##")
                else (C["code_key"] if line in ("Added", "Fixed", "Changed") else C["code_text"])
            )
            cv.text(x + PAD, ty, line, 11.5, color, family=MONO)
            ty += 15
        return
    if doc["kind"] == "doc":
        fold = 14
        cv.add(
            f'<path d="M{x},{y} h{w - fold} l{fold},{fold} v{h - fold} h{-w} z" fill="#ffffff" '
            f'stroke="{C["doc_stroke"]}" stroke-width="1.4"/>'
        )
        cv.add(
            f'<path d="M{x + w - fold},{y} v{fold} h{fold}" fill="none" stroke="{C["doc_stroke"]}" '
            f'stroke-width="1.4"/>'
        )
    elif doc["kind"] == "git":
        cv.rect(x, y, w, h, C["git_fill"], C["release"], rx=h / 2 if h < 40 else 14, sw=1.4)
    else:
        cv.rect(x, y, w, h, C["log_fill"], C["faint"], rx=4, dash="5 4", sw=1.4)
    cy = y + 21
    cy += cv.text(x + PAD, cy, doc["_title"], 12, C["ink"], "bold", lh=16)
    if doc["_note"]:
        cv.text(x + PAD, cy, doc["_note"], 11.5, C["muted"], lh=15)


def p_jira(cv, box, y):
    cv.rect(JIRA_X, y, JIRA_W, box["_h"], C["jira_fill"], C["jira"], rx=8, sw=1.4)
    cy = y + 21
    cy += cv.text(JIRA_X + PAD, cy, box["_title"], 12, C["jira"], "bold", lh=16)
    if box["_note"]:
        cv.text(JIRA_X + PAD, cy, box["_note"], 11.5, C["muted"], lh=15)


def p_log(cv, lines, y):
    h = int(16 + len(lines) * 15)
    cv.rect(LOG_X, y, LOG_W, h, C["code_bg"], rx=8, sw=0)
    cv.text(LOG_X + 10, y + 20, lines, 11, C["code_head"], lh=15, family=MONO)
    return h


def p_row(cv, row, y):
    """Draw the row's boxes and their arrows from y down; return the row's height."""
    step = row["step"]
    p_step(cv, step, y)
    s_top, s_bot = y, y + step["_h"]
    row["_y"], row["_bot"] = y, s_bot
    heights = [step["_h"]]
    owner = row.get("owner")
    if owner:
        p_owner(cv, owner, y)
        heights.append(owner["_h"])
        row["_owner_bot"] = y + owner["_h"]
        ay = (y + min(row["_owner_bot"], s_bot)) / 2
        x1, x2 = OWNER_X + OWNER_W, STEP_X
        first = owner["roles"][0]
        color, marker = ROLES[first][1], f"m-{first}"
        d = owner["dir"]
        if d == "to":
            cv.path(f"M{x1},{ay} H{x2 - 2}", color, marker, dash="7 4", sw=2)
        elif d == "from":
            cv.path(f"M{x2},{ay} H{x1 + 2}", color, marker, dash="7 4", sw=2)
        else:
            cv.path(f"M{x1 + 3},{ay} H{x2 - 3}", color, marker, dash="7 4", sw=2, marker_start=marker)
    dy = y
    for doc in row["docs"]:
        doc["_y"] = dy
        p_doc(cv, doc, dy)
        mid = dy + doc["_h"] / 2
        sy = max(s_top + 14, min(s_bot - 14, mid))
        straight = abs(sy - mid) < 0.5
        if row.get("feeds"):
            route = f"H{STEP_X + STEP_W + 3}" if straight else f"H{BUS_X} V{sy} H{STEP_X + STEP_W + 3}"
            cv.path(f"M{DOC_X},{mid} {route}", C["operate"], "m-mon", sw=1.6)
        else:
            route = f"H{DOC_X - 3}" if straight else f"H{BUS_X} V{mid} H{DOC_X - 3}"
            cv.path(f"M{STEP_X + STEP_W},{sy} {route}", "#868e96", "m-gray", sw=1.4)
        dy += doc["_h"] + 8
    heights.append(dy - 8 - y)
    jy = y
    for box in row["jira"]:
        p_jira(cv, box, jy)
        jy += box["_h"] + 8
    heights.append(jy - 8 - y)
    if row["log"]:
        heights.append(p_log(cv, row["log"], y))
    return max(heights)


def p_diamond(cv, cx, cy, label):
    cv.add(
        f'<path d="M{cx},{cy - DIA_H / 2} L{cx + DIA_W / 2},{cy} L{cx},{cy + DIA_H / 2} '
        f'L{cx - DIA_W / 2},{cy} z" fill="#ffffff" stroke="{C["text"]}" stroke-width="1.6"/>'
    )
    lines = wrap(label, DIA_W - 70, 12.5, True)
    cv.text(cx, cy - (len(lines) - 1) * 8 + 4, lines, 12.5, C["text"], "bold", anchor="middle", lh=16)


def down(cv, x, y1, y2):
    cv.path(f"M{x},{y1} V{y2 - 3}", C["text"], "m-ink", sw=1.8)


def frame(cv, top, bottom, color, heading, sub):
    cv.rect(28, top, PW - 56, bottom - top, "none", color, rx=14, dash="10 6", sw=2)
    cv.rect(40, top + 10, 250, 44, color, rx=10, sw=0)
    cv.text(52, top + 28, heading, 11.5, "#ffffff", "bold")
    cv.text(52, top + 46, sub, 11.5, "#ffffff")


def process_svg():
    pre, epic, post, change, decision, monitor = copy.deepcopy(
        (P_PRE, P_EPIC, P_POST, P_CHANGE, P_DECISION, P_MONITOR)
    )
    for row in pre + epic + post + change + [decision, monitor]:
        p_measure(row)
    body = Canvas()

    y, prev = TOP, None
    for row in pre:
        if prev is not None:
            down(body, STEP_CX, prev, y)
        y += p_row(body, row, y) + VGAP
        prev = row["_bot"]

    epic_top = y - 6
    y += 60
    down(body, STEP_CX, prev, y)
    diamonds = {}
    for i, row in enumerate(epic):
        if i:
            down(body, STEP_CX, prev, y)
        y += p_row(body, row, y) + VGAP
        prev = row["_bot"]
        if row.get("diamond"):
            cy = y + DIA_H / 2 - 6
            down(body, STEP_CX, prev, cy - DIA_H / 2)
            p_diamond(body, STEP_CX, cy, row["diamond"]["text"])
            diamonds[row["diamond"]["key"]] = cy
            prev = cy + DIA_H / 2
            y = prev + VGAP + 8
            body.text(STEP_CX + 8, prev + 18, row["diamond"]["down"], 12, C["text"], "bold")
    epic_bot = diamonds["next"] + DIA_H / 2 + 40
    by_key = {row["key"]: row for row in epic if "key" in row}

    d = diamonds["milestone"]
    join = by_key["acceptance"]["_y"] - 16
    body.path(f"M{STEP_CX + DIA_W / 2},{d} H{SKIP_X} V{join} H{STEP_CX}", C["text"], None, sw=1.8)
    body.text(STEP_CX + DIA_W / 2 + 8, d - 8, "no", 12, C["text"], "bold")
    d = diamonds["next"]
    join = by_key["plan"]["_y"] - 16
    body.path(f"M{STEP_CX - DIA_W / 2},{d} H{LOOP_COL} V{join} H{STEP_CX}", C["ai"], None, sw=2, dash="8 4")
    body.text(LOOP_COL + 8, d - 8, "yes", 12, C["ai"], "bold")
    milestone = by_key["milestone-review"]
    mid = milestone["_y"] + milestone["step"]["_h"] / 2
    body.path(
        f"M{OWNER_X + OWNER_W},{by_key['review']['_owner_bot'] - 16} H{300} V{mid} H{STEP_X - 3}",
        C["sa"],
        "m-SA",
        dash="7 4",
        sw=2,
    )

    y = epic_bot + 30
    down(body, STEP_CX, diamonds["next"] + DIA_H / 2, y)
    prev = None
    for row in post:
        if prev is not None:
            if row.get("after") == "dotted":
                body.path(f"M{STEP_CX},{prev} V{y - 3}", "#868e96", "m-gray", dash="3 4", sw=1.6)
            else:
                down(body, STEP_CX, prev, y)
        y += p_row(body, row, y) + VGAP
        prev = row["_bot"]

    cr_top = y - VGAP + 30
    y, prev = cr_top + 70, None
    for row in change:
        if prev is not None:
            down(body, STEP_CX, prev, y)
        y += p_row(body, row, y) + VGAP
        prev = row["_bot"]
    cr_bot = y - VGAP + 24

    dec_top = cr_bot + 30
    y = dec_top + 70
    y += p_row(body, decision, y) + 20
    dec_bot = y
    mon_top = dec_bot + 30
    y = mon_top + 70
    y += p_row(body, monitor, y) + 26
    body.path(f"M{STEP_CX},{monitor['_bot']} V{y - 3}", C["operate"], "m-mon", sw=1.8)
    y += monitor_shows(body, y) + 20
    mon_bot = y
    bottom = mon_bot + 10

    # the log every step appends to is the log the monitor reads
    src = monitor["docs"][0]
    src_mid = src["_y"] + src["_h"] / 2
    edge = PW - 9
    body.path(
        f"M{LOG_X + LOG_W},{pre[1]['_y'] + 20} H{edge} V{src_mid} H{DOC_X + DOC_W + 3}",
        C["operate"],
        "m-mon",
        dash="6 4",
        sw=1.6,
    )

    height = int(bottom + 30 + LEGEND_H + 20)
    bg = Canvas()
    bg.rect(0, 0, PW, height, "#ffffff", rx=0, sw=0)
    bg.text(20, 44, "AI SDLC: the process in detail", 26, C["ink"], "bold")
    bg.text(
        20,
        72,
        "One epic is shown; the frame repeats for each epic of the plan. Work items and statuses are in "
        "Jira; code, documents and tags in git; every step appends to the event log.",
        13.5,
        C["muted"],
    )
    for x, w, fill, title, sub in LANES:
        bg.rect(x, LANES_TOP, w, bottom - LANES_TOP, fill, "#dee2e6", rx=12, sw=1)
        bg.text(x + w / 2, LANES_TOP + 26, title, 14, C["ink"], "bold", anchor="middle")
        bg.text(x + w / 2, LANES_TOP + 44, sub, 11.5, C["muted"], anchor="middle")
    bg.add(f'<line x1="20" y1="{LANES_TOP + 56}" x2="{PW - 20}" y2="{LANES_TOP + 56}" stroke="#dee2e6"/>')
    frame(
        bg, epic_top, epic_bot, C["ai"], "FOR EACH EPIC OF THE PLAN", "the next starts after this one ships"
    )
    frame(bg, cr_top, cr_bot, C["po"], "CHANGE REQUESTS", "at any time: a bug or a whole story")
    frame(bg, dec_top, dec_bot, C["gate"], "THE DECISION TRACKER", "every user steers the process here")
    frame(bg, mon_top, mon_bot, C["operate"], "THE FACTORY MONITOR", "reads the event log, writes nothing")

    legend = Canvas()
    p_legend(legend, bottom + 30)
    items = bg.items + body.items + legend.items
    return svg_document(PW, height, "AI SDLC: the process in detail", items)


def monitor_shows(cv, top):
    col_w = 690
    cols_x = (54, 54 + col_w + 40)
    items = []
    for i, (name, desc) in enumerate(MONITOR_SHOWS):
        lines = wrap(f"{i + 1}. {name}: {desc}", col_w - 10, 12.5)
        items.append((lines, len(lines) * 16.5 + 8))
    half = (len(items) + 1) // 2
    columns = (items[:half], items[half:])
    height = int(48 + max(sum(h for _, h in col) for col in columns) + 10)
    cv.rect(40, top, PW - 80, height, "#ffffff", C["operate"], rx=10, sw=1.8)
    cv.text(56, top + 28, "What the monitor shows", 15, C["operate"], "bold")
    for x, column in zip(cols_x, columns, strict=True):
        cy = top + 52
        for lines, h in column:
            end = lines[0].find(":") + 1
            cv.add(
                f'<text x="{x}" y="{cy}" font-size="12.5" fill="{C["text"]}"><tspan font-weight="bold">'
                f"{escape(lines[0][:end])}</tspan>{escape(lines[0][end:])}</text>"
            )
            if len(lines) > 1:
                cv.text(x, cy + 16.5, lines[1:], 12.5, C["text"], lh=16.5)
            cy += h
    return height


def p_legend(cv, top):
    cv.rect(20, top, PW - 40, LEGEND_H, "#ffffff", "#ced4da", rx=12, sw=1)
    cv.text(40, top + 30, "Legend", 15, C["ink"], "bold")
    boxes = [
        (C["po_fill"], C["po"], 12, "a role's action, in its colour;"),
        (C["ai_fill"], C["ai"], 6, "a step of the factory, with its agent"),
        (C["full_fill"], C["full"], 6, "a step only the full check runs"),
        (C["rel_fill"], C["release"], 6, "the release"),
        ("#ffffff", C["doc_stroke"], 2, "a document in the repository"),
        (C["git_fill"], C["release"], 12, "git: commits and tags"),
        (C["jira_fill"], C["jira"], 6, "Jira: work items and statuses"),
        (C["code_bg"], C["code_bg"], 6, "event log lines; the changelog"),
    ]
    for i, (fill, stroke, rx, label) in enumerate(boxes):
        x, y = 40 + (i % 4) * 375, top + 48 + (i // 4) * 38
        cv.rect(x, y, 44, 24, fill, stroke, rx=rx, sw=1.6)
        cv.add(
            f'<text x="{x + 54}" y="{y + 17}" font-size="12.5" fill="{C["text"]}" xml:space="preserve">'
            f"{escape(label)}</text>"
        )
        if i == 0:
            pause_mark(cv, x + 248, y + 6, C["po"])
            cv.text(x + 262, y + 17, "waits", 12.5, C["text"])
    x, y = 40, top + 124
    for role in ROLES:
        x += role_pill(cv, x, y, role, short=True, size=11, h=22) + 4
        label = ROLES[role][0]
        cv.text(x, y + 15.5, label, 12.5, C["text"])
        x += text_width(label, 12.5) + 22
    x += gate_pill(cv, x, y, "G1–G9", size=11, h=22) + 8
    cv.text(
        x, y + 15.5, "a quality gate: the role approves, or the work goes back to its step", 12.5, C["text"]
    )
    note = (
        "A failed step or a red gate stops the run: nothing is released, the run log stays open, and at the "
        "next run the person chooses to resume it or to start a new one."
    )
    cv.text(40, top + 178, note, 12.5, C["fail"], "bold")


# ================================================================ main


def main():
    parser = argparse.ArgumentParser(description="Draw the AI SDLC diagrams as SVG.")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=DEFAULT_DIR,
        help=f"where to write the four SVG files (default {DEFAULT_DIR})",
    )
    args = parser.parse_args()
    for name, build in (
        ("ai-sdlc-overview.svg", overview_svg),
        ("ai-sdlc-flow.svg", flow_svg),
        ("ai-software-factory.svg", factory_svg),
        ("ai-sdlc-process.svg", process_svg),
    ):
        path = args.out_dir / name
        path.write_text(build(), encoding="utf-8")
        print(path)


if __name__ == "__main__":
    main()
