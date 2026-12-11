"""Draw the seven diagrams of docs/praxora-sdlc/PRAXORA-SDLC.md, into the same folder.

Praxora's SDLC in four levels and ten stations: SPECIFICATION DESIGN (1 Vision, 2 Architecture, 3 Use cases &
UI design), PLANNING (4 Roadmap, 5 Test plan, the backlog), the AI SOFTWARE FACTORY (6, /ship-phase vA.B) and
DEPLOY & TEST (7 Deploy & Test, 8 Acceptance, 9 Release, 10 Production deploy). Every part is marked with its
status in Praxora: built and in use, partly built, planned in the roadmap (with its phase), or not planned.
The four roles (PO, SA, ENG, QE) are drawn in their colours; one person holds all four today (D-004).
Nothing is faded: a part not built yet has a dashed outline, and a planned skill names the version that
brings it.

- praxora-sdlc-overview.svg: the summary: the four levels side by side, each with its stations, skills,
  documents, roles and gates; the run monitor, the decision log, the loop back to the backlog, the change
  requests and the trace every step leaves.
- praxora-sdlc-flow.svg: the flow from the concept to production, level by level: every station with its
  skills, documents, roles and gate; the factory's six steps; the feedback loops (L1-L6); the change requests,
  the decision log, the run monitor, and cards for git, the release and the logging.
- praxora-ui-design.svg: how the page's look is made and kept, the second part of station 3.
- praxora-git.svg: how one story moves through the repository: story v0.6 as it ran.
- praxora-software-factory.svg: the factory inside, as story v0.6 really ran: what it takes in, the tasks in
  waves of forks on the run's own time line, one task through the six steps, and the whole story around it:
  Deploy & Test, the acceptance, the story review & fixes, the release and the production deploy.
- praxora-sdlc-process.svg: the process in detail, in five lanes: the roles, the run's steps (the skills of
  /ship-phase), the documents and git, GitHub, and the event log; one story in a frame that repeats, each step
  with its level and station.
- praxora-sdlc-roadmap.svg: what remains: each roadmap version with what it brings to the SDLC, and what no
  version of the roadmap covers yet.

The content is the lists in this file; PRAXORA-SDLC.md describes the same in tables. Change both together and
draw again:

    uv run python docs/praxora-sdlc/praxora_sdlc_svg.py [--out-dir DIR] [--only NAME]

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
TARGET_ROLES = ("PO", "SA", "ENG", "QE")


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


def pill_width(label, size=12.0, icon_space=25):
    return int(icon_space + len(label) * size * 0.58 + 10)


def role_text(role, short):
    return role if short else ROLES[role][0]


def avatar(cv, cx, cy, role, r=13.0):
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


def gate_pill(cv, x, y, label, size=12.0, h=24, light=False):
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


# ---------------------------------------------------------------- the status of a part, in Praxora

# A status: (its word, its colour, its fill). A planned part shows the roadmap phase that brings it instead of
# a word; any part may carry a short note after its word.
STATUS = {
    "done": ("built", "#2b8a3e", "#ebfbee"),
    "part": ("partly", "#d9480f", "#fff4e6"),
    "plan": ("planned", "#1971c2", "#e7f5ff"),
    "none": ("not planned", "#495057", "#f1f3f5"),
}


def status_label(status, note=None):
    word = STATUS[status][0]
    if status == "plan" and note:
        return note
    return f"{word} · {note}" if note else word


def status_width(status, note=None, size=11.0):
    return int(24 + len(status_label(status, note)) * size * 0.545 + 8)


def status_mark(cv, cx, cy, status, color, r=6.5):
    """The status's mark in a circle: a tick, a half disc, an arrow, a cross."""
    cv.circle(cx, cy, r, "#ffffff", color, sw=1.6)
    if status == "done":
        cv.path(f"M{cx - 3},{cy} l2.2,2.4 l4,-4.6", color, sw=1.9)
    elif status == "part":
        ri = r - 1.4
        cv.add(f'<path d="M{cx},{cy - ri} A{ri},{ri} 0 0 1 {cx},{cy + ri} z" fill="{color}"/>')
    elif status == "plan":
        cv.path(f"M{cx - 3},{cy} h5.5 M{cx + 0.5},{cy - 3} l3,3 l-3,3", color, sw=1.7)
    else:
        cv.path(f"M{cx - 2.6},{cy - 2.6} l5.2,5.2 M{cx + 2.6},{cy - 2.6} l-5.2,5.2", color, sw=1.7)


def status_tag(cv, x, y, status, note=None, size=11.0, h=20, right=False, text=None):
    """A pill with the status's mark and word (or roadmap phase), or with text in its place; x is its right
    end when right is True. Return its width."""
    _, color, fill = STATUS[status]
    label = text or status_label(status, note)
    w = int(24 + len(label) * size * 0.545 + 8)
    if right:
        x -= w
    cv.rect(x, y, w, h, fill, color, rx=h / 2, sw=1.3)
    status_mark(cv, x + 12, y + h / 2, status, color, r=h * 0.31)
    cv.text(x + 22, y + h / 2 + size * 0.36, label, size, color, "bold")
    return w


def tag_width(status, text, size=11.0):
    return int(24 + len(text or status_label(status)) * size * 0.545 + 8)


def tags_right(cv, x1, y, tags, size=11, h=20, gap=6):
    """Status tags (status, text) ending at x1, in their order; return the x where the first starts."""
    x = x1 - sum(tag_width(st, t, size) for st, t in tags) - gap * (len(tags) - 1)
    start = x
    for st, t in tags:
        x += status_tag(cv, x, y, st, size=size, h=h, text=t) + gap
    return start


def status_key(cv, x, y, size=12.5, words=None):
    """The four statuses in a row from x; return the x after the last."""
    words = words or {
        "done": "built and in use",
        "part": "partly built",
        "plan": "planned: the roadmap phase",
        "none": "not in the roadmap",
    }
    for status, note in (("done", None), ("part", None), ("plan", "v0.19"), ("none", None)):
        x += status_tag(cv, x, y, status, note, size=11, h=22) + 7
        cv.text(x, y + 15.5, words[status], size, C["text"])
        x += text_width(words[status], size) + 22
    return x


# ================================================================ 0. the overview

OV_W = 1600
OV_MON_TOP, OV_MON_H = 108, 58
OV_TOP, OV_BH = 202, 352  # the four levels' blocks
OV_BW, OV_GAP = 352, 37
OV_XS = [40 + i * (OV_BW + OV_GAP) for i in range(4)]
OV_LANE_Y = OV_TOP + OV_BH + 44  # under the levels: L5 and the change requests go back to the backlog
OV_DEC_TOP, OV_DEC_H = OV_LANE_Y + 46, 58
OV_KEY_Y = OV_DEC_TOP + OV_DEC_H + 26
OV_H = OV_KEY_Y + 24 + 30
OV_CARD_H = 92  # the project artifacts and the backlog, at the foot of levels 1 and 2
OV_CARD_TOP = OV_TOP + OV_BH - 18 - OV_CARD_H
OV_L5_DROP = OV_XS[3] + 120  # where L5 leaves DEPLOY & TEST
OV_L5_ENTRY = OV_XS[1] + 250  # where L5 enters the backlog
OV_CR_ENTRY = OV_XS[1] + 100  # where the change requests enter it
OV_L5_LABEL = "L5 · what 7 and 8 find → the backlog"
OV_L5_W = chip_width(OV_L5_LABEL, 12)
OV_L5_X = (OV_L5_DROP + OV_L5_ENTRY) / 2 - OV_L5_W / 2

# The four levels, left to right: their stations (each with its gate), and the roles that approve them
OV_LEVELS = [
    {
        "n": 1,
        "title": "SPECIFICATION DESIGN",
        "color": C["sa"],
        "roles": ["PO", "SA", "QE"],
        "stations": [(1, "Vision"), (2, "Architecture"), (3, "Use cases & UI design")],
    },
    {
        "n": 2,
        "title": "PLANNING",
        "color": "#f08c00",
        "roles": ["PO", "QE"],
        "stations": [(4, "Roadmap"), (5, "Test plan")],
    },
    {
        "n": 3,
        "title": "AI SOFTWARE FACTORY",
        "dark": True,
        "roles": ["ENG"],
        "stations": [(6, "/ship-phase vA.B")],
    },
    {
        "n": 4,
        "title": "DEPLOY & TEST",
        "color": C["release"],
        "roles": ["PO", "ENG", "QE"],
        "stations": [(7, "Deploy & Test"), (8, "Acceptance"), (9, "Release"), (10, "Production deploy")],
    },
]
OV_LEVEL_BOXES = [
    (x, OV_TOP, OV_BW, OV_BH, first, lv["title"])
    for x, first, lv in zip(OV_XS, (1, 4, 6, 7), OV_LEVELS, strict=True)
]
OV_MONITOR_BOX = (40, OV_MON_TOP, 1520, OV_MON_H)
OV_ARTIFACTS_BOX = (OV_XS[0] + 18, OV_CARD_TOP, OV_BW - 36, OV_CARD_H)
OV_BACKLOG_BOX = (OV_XS[1] + 18, OV_CARD_TOP, OV_BW - 36, OV_CARD_H)
OV_LOOP_BOX = (OV_L5_X, OV_LANE_Y - 13, OV_L5_W, 26)
OV_CR_BOX = (40, OV_LANE_Y - 22, OV_BW, 44)
OV_DECISION_BOX = (40, OV_DEC_TOP, 1520, OV_DEC_H)

OV_ROW_TOP, OV_ROW_STEP = 104, 42  # the first station's centre, from its level's top, and the next one's


def ov_bar(cv, top, h, name, line, icon_name, color, fill):
    """A bar across the four levels: its icon, its name and one line."""
    cv.rect(40, top, 1520, h, fill, color, rx=14, sw=1.8, shadow=True)
    cy = top + h / 2
    cv.circle(72, cy, 18, "#ffffff", color, sw=2.4)
    icon(cv, icon_name, 72, cy, color, scale=0.45, width=3.4)
    cv.text(100, cy + 5.5, name, 16, C["ink"], "bold")
    cv.text(100 + text_width(name, 16, True) + 16, cy + 5, line, 13, C["muted"])


def ov_card(cv, box, icon_name, color, title, lines):
    """The project artifacts or the backlog, at the foot of its level."""
    x, y, w, h = box
    cv.rect(x, y, w, h, "#f8f9fa", color, rx=12, sw=1.4)
    cv.circle(x + 24, y + 24, 14, "#ffffff", color, sw=2)
    icon(cv, icon_name, x + 24, y + 24, color, scale=0.36, width=3.4)
    cv.text(x + 46, y + 29, title, 14, C["ink"], "bold")
    cv.text(x + 16, y + 58, lines, 12, C["text"], lh=16)


def ov_station(cv, x, cy, w, n, name, dark):
    """A station: its number, its name and, at the right, its gate."""
    if dark:
        cv.circle(x + 34, cy, 15, "#ffffff", "#ffffff", sw=2)
        cv.text(x + 34, cy + 5, str(n), 14, C["ai_dark"], "bold", anchor="middle")
    else:
        cv.badge(x + 34, cy, n, STATION_COLOR[n], r=15, size=14)
    cv.text(x + 60, cy + 5.5, name, 15, "#ffffff" if dark else C["ink"], "bold")
    if n == 10:
        cv.text(x + 60, cy + 22, "the last step: no arrow leaves it", 12, C["muted"])
    gate = f"G{n}"
    gate_pill(cv, x + w - 18 - pill_width(gate, 12), cy - 12, gate, light=dark)


def ov_steps(cv, x, y, w):
    """The factory's six steps; a step not built yet has a dashed outline."""
    cv.text(x, y, "ITS SIX STEPS", 11, C["ai_soft"], "bold")
    for i, (_, title, _, _, status, _) in enumerate(FAC_TILES):
        ry = y + 12 + i * 28
        if status in NOT_YET:
            cv.rect(x - 4, ry, w + 8, 24, "none", "#ffffff", rx=8, sw=1.2, dash="5 4")
        cv.text(x + 6, ry + 16.5, f"6.{i + 1}", 12, C["ai_soft"], "bold")
        cv.text(x + 36, ry + 16.5, title, 13, "#ffffff", "bold")


def ov_block(cv, x, lv):
    """A level: its name, the roles that approve its work, its stations with their gates."""
    top, w, h = OV_TOP, OV_BW, OV_BH
    dark = lv.get("dark", False)
    if dark:
        cv.rect(x, top, w, h, "url(#fac)", rx=18, sw=0, shadow=True)
        cv.chip(x + 18, top + 16, f"LEVEL {lv['n']}", "#ffffff", C["ai_dark"], size=11, h=22)
    else:
        cv.rect(x, top, w, h, "#ffffff", rx=18, sw=0, shadow=True)
        cv.rect(x, top, w, 6, lv["color"], rx=3, sw=0)
        cv.chip(x + 18, top + 16, f"LEVEL {lv['n']}", C["ink"], "#ffffff", size=11, h=22)
    ink = "#ffffff" if dark else C["ink"]
    cv.text(x + 18 + chip_width(f"LEVEL {lv['n']}", 11) + 10, top + 33, lv["title"], 17, ink, "bold")
    cv.text(x + 18, top + 63, "approved by", 12.5, C["ai_soft"] if dark else C["muted"], "bold")
    rx = x + 18 + text_width("approved by", 12.5, True) + 8
    for role in lv["roles"]:
        rx += role_pill(cv, rx, top + 46, role, short=True) + 5
    cv.path(f"M{x + 18},{top + 80} H{x + w - 18}", "#5c6bc0" if dark else C["line"], sw=1.2)
    for i, (n, name) in enumerate(lv["stations"]):
        ov_station(cv, x, top + OV_ROW_TOP + i * OV_ROW_STEP, w, n, name, dark)
    if lv["n"] == 1:
        ov_card(
            cv,
            OV_ARTIFACTS_BOX,
            "doc",
            C["sa"],
            "Project artifacts",
            ["The vision, architecture, contracts, use cases", "and design, in git: /ship-phase reads them."],
        )
    elif lv["n"] == 2:
        ov_card(
            cv,
            OV_BACKLOG_BOX,
            "kanban",
            C["jira"],
            "Backlog",
            ["Bugs, new features, new stories and deferred", "findings: what waits for a story."],
        )
    elif lv["n"] == 3:
        ov_steps(cv, x + 22, top + OV_ROW_TOP + 40, w - 44)


def ov_key(cv, x, y):
    """The marks of the overview, in one row."""
    for mark, words in (
        ("gate", "a quality gate: a role approves the station's work"),
        ("roles", "the four roles; one person holds them today (D-004)"),
        ("dash", "not built yet"),
        ("loop", "a feedback loop"),
    ):
        if mark == "gate":
            x += gate_pill(cv, x, y, "G1") + 8
        elif mark == "roles":
            for role in TARGET_ROLES:
                x += role_pill(cv, x, y, role, short=True) + 4
            x += 4
        elif mark == "dash":
            cv.rect(x, y + 1, 34, 22, "#f8f9fa", "#adb5bd", rx=6, sw=1.3, dash="5 4")
            x += 42
        else:
            x += cv.chip(x, y, "L5", C["loop"], C["loop_fill"], size=12, h=24) + 8
        cv.text(x, y + 16.5, words, 13, C["text"])
        x += text_width(words, 13) + 30


def overview_svg():
    cv = Canvas()
    cv.rect(0, 0, OV_W, OV_H, "url(#bg)", rx=0, sw=0)
    cv.text(40, 50, "Praxora's SDLC at a glance: four levels, ten stations", 30, C["ink"], "bold")
    cv.text(
        40,
        80,
        "From a product's concept to a story in production: AI agents do the work at every station, and the "
        "four roles approve it at the gates G1–G10.",
        14.5,
        C["muted"],
    )
    ov_bar(
        cv,
        OV_MON_TOP,
        OV_MON_H,
        "Run monitor",
        "shows the /ship-phase run live, from the events every level writes",
        "monitor",
        C["operate"],
        "#ffffff",
    )
    for x, lv in zip(OV_XS, OV_LEVELS, strict=True):
        ov_block(cv, x, lv)
    for x in OV_XS[:-1]:  # the flow: from each level to the next
        cv.path(f"M{x + OV_BW + 4},{OV_TOP + 27} H{x + OV_BW + OV_GAP - 6}", C["text"], "m-ink", sw=3)
    # L5: what the deploy and the acceptance find goes back to the backlog
    ly, into = OV_LANE_Y, OV_CARD_TOP + OV_CARD_H + 4
    lane = f"M{OV_L5_DROP},{OV_TOP + OV_BH + 2} V{ly} H{OV_L5_ENTRY} V{into}"
    cv.path(lane, C["loop"], "m-loop", dash="8 5", sw=2.4)
    cv.chip(OV_L5_X, ly - 13, OV_L5_LABEL, C["loop"], C["loop_fill"], size=12, h=26)
    # change requests come in at any time, and go to the backlog too
    x, y, w, h = OV_CR_BOX
    cv.rect(x, y, w, h, C["po_fill"], C["po"], rx=12, sw=1.6)
    avatar(cv, x + 24, ly, "PO", r=11)
    avatar(cv, x + 48, ly, "SA", r=11)
    cv.text(x + 68, ly + 5, "Change requests, at any time", 14, C["po"], "bold")
    cv.path(f"M{x + w},{ly} H{OV_CR_ENTRY} V{into}", C["po"], "m-PO", dash="6 4", sw=2.2)
    ov_bar(
        cv,
        OV_DEC_TOP,
        OV_DEC_H,
        "Decision log",
        "every answer of a role is a record, written through /decision; the skills read the answers",
        "decision",
        C["gate"],
        "#f8f9fa",
    )
    ax = 1560 - 22 - text_width("the four roles", 13, True) - 4 * 24
    for k, role in enumerate(TARGET_ROLES):
        avatar(cv, ax + k * 24, OV_DEC_TOP + OV_DEC_H / 2, role, r=11)
    cv.text(ax + 4 * 24 - 2, OV_DEC_TOP + OV_DEC_H / 2 + 5, "the four roles", 13, C["ink"], "bold")
    ov_key(cv, 40, OV_KEY_Y)
    return svg_document(OV_W, OV_H, "Praxora's SDLC at a glance: four levels, ten stations", cv.items)


# ================================================================ 1. the flow, in four levels

ICONS["bulb"] = "M-7,12 h14 M-5,18 h10 M-7,12 v-5 a12,12 0 1 1 14,0 v5"
ICONS["screen"] = "M-19,-15 h38 v30 h-38 z M-19,-8 h38 M-13,-2 h11 v11 h-11 z M3,-2 h10 M3,4 h10 M3,9 h6"
ICONS["brush"] = "M12,-18 l6,6 l-16,16 l-6,-6 z M-4,2 c-6,0 -10,4 -10,10 c0,3 -3,5 -6,6 c8,2 16,0 18,-8"


def doc_w(label, size=11.0):
    return 34 + len(label) * size * 0.61


def doc_rows(docs, width=270, size=11.0, gap=6):
    """Split document chips into rows that fit width."""
    rows, row, used = [], [], 0.0
    for doc in docs:
        w = doc_w(doc, size)
        if row and used + gap + w > width:
            rows.append(row)
            row, used = [], 0.0
        used += (gap if row else 0) + w
        row.append(doc)
    if row:
        rows.append(row)
    return rows


def docs_centred(cv, cx, y, docs, size=11.0, width=270, step=30):
    """Document chips centred on cx, in rows; return the y after the last row."""
    for row in doc_rows(docs, width, size):
        x = cx - (sum(doc_w(d, size) for d in row) + 6 * (len(row) - 1)) / 2
        for d in row:
            x += doc_chip(cv, x, y, d, h=24, size=size, centre=False) + 6
        y += step
    return y


def roles_row(cv, cx, cy, roles, r=9.0, size=11.0, gap=10):
    """The roles' avatars and names in a row, centred on cx; cy is the row's middle."""
    widths = [2 * r + 5 + text_width(ROLES[role][0], size, True) for role in roles]
    x = cx - (sum(widths) + gap * (len(widths) - 1)) / 2
    for role, w in zip(roles, widths, strict=True):
        avatar(cv, x + r, cy, role, r)
        cv.text(x + 2 * r + 5, cy + size * 0.36, ROLES[role][0], size, ROLES[role][1], "bold")
        x += w + gap


def tags_centred(cv, cx, y, tags):
    total = sum(tag_width(s, t) for s, t in tags) + 6 * (len(tags) - 1)
    x = cx - total / 2
    for s, t in tags:
        x += status_tag(cv, x, y, s, text=t) + 6


def loop_chip(cv, x, y, label, status, size=12, h=24):
    """A feedback loop's chip with its status's mark at its right end, never faded; return its width."""
    w = chip_width(label, size) + 16
    cv.rect(x, y, w, h, C["loop_fill"], C["loop"], rx=h / 2, sw=1.4)
    cv.text(x + (w - 16) / 2, y + h / 2 + size * 0.36, label, size, C["loop"], "bold", anchor="middle")
    status_mark(cv, x + w - 13, y + h / 2, status, STATUS[status][1], r=h * 0.3)
    return w


CHANGELOG = [  # the head of RELEASE.txt's 0.6.0 entry, shortened
    ("head", "Version 0.6.0 (2026-12-08)"),
    ("text", "- Phase v0.6 Chat: text only (PRAX-021)"),
    ("text", "- Markdown and highlighted code (PRAX-022)"),
    ("text", "- The Chat tab connected (PRAX-023)"),
    ("key", "- Code review fixes (D-067, D-068)"),
    ("text", "- The trial: checks 1-7 confirmed"),
    ("text", "- Format change: ~/.praxora/settings.json"),
]


def card_head(cv, x, y, w, name, color, title, sub, status=None):
    cv.rect(x, y, w, 300, "#ffffff", rx=18, sw=0, shadow=True)
    cv.rect(x, y, w, 6, color, rx=3, sw=0)
    cv.circle(x + 36, y + 42, 24, "#ffffff", color, sw=2.2)
    icon(cv, name, x + 36, y + 42, color, scale=0.72, width=3.2)
    cv.text(x + 70, y + 38, title, 17, C["ink"], "bold")
    cv.text(x + 70, y + 58, sub, 12.5, C["muted"])
    if status:
        status_tag(cv, x + w - 14, y - 10, status[0], right=True, text=status[1])


def release_card(cv, x, y, w):
    card_head(
        cv,
        x,
        y,
        w,
        "tag",
        C["release"],
        "Release: version and release notes",
        "Every story ships as its own version",
        ("done", "built"),
    )
    cx = x + 20
    for label in ("story v0.6 → 0.6.0", "fix → 0.6.1"):
        cx += cv.chip(cx, y + 78, label, C["release"], "#ebfbee", size=12) + 8
    bx, by, bw = x + 20, y + 116, w - 40
    cv.rect(bx, by, bw, 132, C["code_bg"], rx=10, sw=0)
    ty = by + 22
    for kind, line in CHANGELOG:
        color = {"head": C["code_head"], "key": C["code_key"], "text": C["code_text"]}[kind]
        cv.text(bx + 14, ty, line, 12, color, "bold" if kind == "head" else "normal", family=MONO)
        ty += 16
    icon(cv, "git", x + 34, y + 274, C["release"], scale=0.5, width=3.4)
    cv.text(x + 50, y + 278, "git tag v0.6.0  ·  Stable: uv tool install …@v0.6.0", 12.5, C["text"], "bold")


TRACKER_KINDS = [  # the kind, what it records, its status and its roadmap phase
    ("GATE", "a gate passed, and why", "plan", "v4.4 · v8.3"),
    ("QUESTION", "a fork's question, answered", "done", None),
    ("TRIAGE", "a change request's route", "plan", "v8.2"),
    ("WAIVER", "a waived check, a held finding", "done", None),
    ("RUN", "the run's plan; resume or new", "done", None),
    ("FEATURE", "a missing function: add it?", "done", None),
]


# The run monitor's page in small, with story v0.6's run (run-20261208-174852): its figures, its burn-down
# (the tasks left, by minute), the minutes from each task's start to its end, and its review's findings.
MON_RUN = ("/ship-phase 0.6 › released v0.6.0", "3h 57m working")
MON_TILES = [
    ("3 / 3", "tasks"),
    ("0", "sent back"),
    ("964", "tests"),
    ("8 / 18", "findings open"),
    ("$76.13", "at API prices"),
]
MON_BURN = [(0, 3), (53.2, 3), (53.2, 1), (96.7, 1), (96.7, 0), (237, 0)]
MON_ISSUES = [("022", 37.5), ("021", 37.5), ("023", 43.1)]  # from start to end, as they ended
MON_FINDINGS = [("HIGH", 2, 0), ("MED", 7, 0), ("LOW", 1, 8)]  # fixed, deferred


def monitor_card(cv, x0, top, w, h):
    """The run monitor: a page that follows each run from its event log."""
    cv.rect(x0, top, w, h, "#ffffff", rx=20, sw=0, shadow=True)
    cv.rect(x0, top, w, 6, C["operate"], rx=3, sw=0)
    cv.text(x0 + 24, top + 32, "RUN MONITOR  ·  READS THE EVENT LOG, WRITES NOTHING", 12, C["muted"], "bold")
    tags_right(cv, x0 + w - 18, top - 10, [("done", "built · v0.4"), ("plan", "v0.17 Run panel")])
    # what it reads
    for i, (doc, note) in enumerate(
        (("events.jsonl", "tracking/runs/<run>/"), ("transcripts", "the tokens"))
    ):
        y = top + 70 + i * 70
        doc_chip(cv, x0 + 24, y, doc, h=24, size=11, centre=False)
        cv.text(x0 + 24, y + 42, note, 11.5, C["muted"])
        cv.path(f"M{x0 + 162},{y + 12} H{x0 + 196}", C["operate"], "m-mon", sw=2)
    # the page, in small
    px, py, pw, ph = x0 + 200, top + 52, w - 224, 190
    cv.rect(px, py, pw, ph, "#f8fafc", C["operate"], rx=10, sw=1.6)
    cv.text(px + 12, py + 20, MON_RUN[0], 11.5, C["ink"], "bold")
    cv.text(px + pw - 12, py + 20, MON_RUN[1], 11.5, C["operate"], "bold", anchor="end")
    tw = (pw - 24 - 4 * 6) / len(MON_TILES)
    for i, (value, label) in enumerate(MON_TILES):
        tx = px + 12 + i * (tw + 6)
        cv.rect(tx, py + 30, tw, 38, "#ffffff", "#dee2e6", rx=6, sw=1)
        cv.text(tx + 8, py + 49, value, 13, C["ink"], "bold")
        cv.text(tx + 8, py + 62, label, 10, C["muted"])
    cw, cy0, ch = (pw - 24 - 2 * 8) / 3, py + 78, 100
    charts = ("burn-down: tasks left", "minutes per task", "review findings")
    for i, name in enumerate(charts):
        cx = px + 12 + i * (cw + 8)
        cv.rect(cx, cy0, cw, ch, "#ffffff", "#dee2e6", rx=6, sw=1)
        cv.text(cx + 8, cy0 + 15, name, 10.5, C["muted"], "bold")
        base = cy0 + ch - 12
        if i == 0:
            line = " ".join(f"{cx + 10 + t * (cw - 20) / 237:.1f},{base - n * 20:.1f}" for t, n in MON_BURN)
            cv.add(f'<polyline points="{line}" fill="none" stroke="{C["eng"]}" stroke-width="2"/>')
            cv.path(f"M{cx + 10},{base - 60} L{cx + cw - 10},{base}", C["faint"], dash="3 3", sw=1.2)
        elif i == 1:
            bw = (cw - 20) / len(MON_ISSUES)
            for k, (key, v) in enumerate(MON_ISSUES):
                bx = cx + 10 + k * bw
                cv.rect(bx + 6, base - v * 1.4, bw - 12, v * 1.4, C["eng"], rx=1.5, sw=0)
                cv.text(bx + bw / 2, base - v * 1.4 - 4, f"{v:.0f}", 9.5, C["ink"], "bold", anchor="middle")
                cv.text(bx + bw / 2, base + 10, key, 9, C["muted"], anchor="middle")
        else:
            for k, (label, fixed, held) in enumerate(MON_FINDINGS):
                y = cy0 + 28 + k * 20
                unit = (cw - 64) / 9
                cv.text(cx + 8, y + 10, label, 9.5, C["muted"], "bold")
                cv.rect(cx + 44, y, fixed * unit, 12, C["check"], rx=2, sw=0)
                if held:
                    cv.rect(cx + 44 + fixed * unit, y, held * unit, 12, "#f59f00", rx=2, sw=0)
    cv.text(
        x0 + 24,
        top + h - 18,
        "Story v0.6's real run. Also: where the run is · what waits for a person · failures · tests · "
        "tokens · history",
        12,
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
        ("done", "built · v0.4"),
    )
    nodes = [
        ("log", "event log", ["tracking/runs/", "<run>/events.jsonl"]),
        ("monitor", "live monitor", ["progress, waits,", "failures, cost"]),
        ("reconcile", "reconcile", ["the skills' events vs", "the hooks' and git"]),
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
    cv.text(x + 52, y + 231, "Decision log: every answer, with its reason", 12, C["text"])
    cv.rect(x + 20, y + 250, w - 40, 32, C["loop_fill"], C["loop"], rx=16, sw=1.4)
    icon(cv, "loop", x + 40, y + 266, C["loop"], scale=0.5, width=3.6)
    cv.text(x + 56, y + 271, "L6 · the rules change by the roles' decisions", 12.5, C["loop"], "bold")
    status_tag(cv, x + w - 30, y + 256, "part", right=True, text="partly · v8.7")


FL_W = 1600
X0, X1 = 40, 1560  # the levels' bands
LX0, LX1 = 40, 240  # the left column, beside the factory
BX0, BX1 = 260, 1560  # the factory
ST_R = 40
LEVEL_Y = 110  # a station's centre, from its band's top
TRUNK_X = 22  # the feedback loops' way up to the backlog, left of every band

ICONS["code"] = "M-9,-11 L-19,0 L-9,11 M9,-11 L19,0 L9,11 M4,-15 L-4,15"

STATION_COLOR = {
    1: C["po"],
    2: C["sa"],
    3: "#ae3ec9",
    4: "#f08c00",
    5: C["qe"],
    6: C["ai_dark"],
    7: C["operate"],
    8: C["po"],
    9: C["release"],
    10: "#364fc7",
}
NOT_YET = ("plan", "none")

# Each station: the skills that run it (built, or planned with the version that brings them), the documents
# it writes, the roles that approve its work, and its gate, with their statuses.
SPEC = [  # level 1, SPECIFICATION DESIGN: stations 1-3 write the project artifacts
    {
        "n": 1,
        "icon": "bulb",
        "title": "Vision",
        "status": ("done", "documents built"),
        "skills": [("/spec-from-concept", "plan", "from v0.20")],
        "docs": ["VISION.md"],
        "roles": ["PO"],
        "gate": "G1 · Vision",
        "gate_status": ("part", "partly · v4.4"),
    },
    {
        "n": 2,
        "icon": "architecture",
        "title": "Architecture",
        "status": ("done", "documents built"),
        "skills": [("/spec-from-concept", "plan", "from v0.20"), ("/design-options", "plan", "from v0.19")],
        "docs": ["ARCHITECTURE.md", "CONTRACTS.md", "ACCESS.md", "DEPLOYMENT.md", "TESTING.md", "CLAUDE.md"],
        "roles": ["SA", "QE"],
        "gate": "G2 · Architecture",
        "gate_status": ("part", "partly · v4.4"),
    },
    {
        "n": 3,
        "icon": "screen",
        "title": "Use cases & UI design",
        "status": ("done", "documents built"),
        "skills": [("/spec-from-concept", "plan", "from v0.20"), ("Claude Design", "done", None)],
        "docs": ["UX.md", "design/ BRIEF", "design/ HANDOFF"],
        "roles": ["PO"],
        "gate": "G3 · Use cases",
        "gate_status": ("part", "partly · v4.4"),
    },
]
PLAN = [  # level 2, PLANNING: the roadmap and each story's test plan, beside the backlog
    {
        "n": 4,
        "icon": "map",
        "title": "Roadmap",
        "status": ("done", "documents built"),
        "skills": [("/design-options", "plan", "from v0.19"), ("/spec-from-concept", "plan", "from v0.20")],
        "docs": ["ROADMAP.md"],
        "roles": ["PO", "QE"],
        "gate": "G4 · Roadmap",
        "gate_status": ("part", "partly · v4.4"),
    },
    {
        "n": 5,
        "icon": "checklist",
        "title": "Test plan",
        "status": ("done", "built · for each story"),
        "skills": [("/test-plan", "done", None)],
        "docs": ["vA.B-testing.md § plan"],
        "roles": ["QE"],
        "gate": "G5 · Test plan",
        "gate_status": ("plan", "v8.3"),
    },
]
DELIVER = [  # level 4, DEPLOY & TEST, drawn from right to left: 7, 8, 9, 10; production is the last step
    {
        "n": 7,
        "icon": "monitor",
        "title": "Deploy & Test",
        "status": ("part", "partly · Dev by hand"),
        "skills": [("Deploy agent", "plan", "from v7.1")],
        "docs": ["deploy report"],
        "roles": ["ENG", "QE"],
        "gate": "G7 · Verified",
        "gate_status": ("plan", "v8.3"),
    },
    {
        "n": 8,
        "icon": "accept",
        "title": "Acceptance",
        "status": ("done", "built"),
        "skills": [("/owner-trial", "done", None), ("/test-audit", "done", None)],
        "docs": ["vA.B-testing.md § trial", "vA.B-testing.md § audit"],
        "roles": ["QE"],
        "gate": "G8 · Accepted",
        "gate_status": ("part", "partly · v8.3"),
    },
    {
        "n": 9,
        "icon": "tag",
        "title": "Release",
        "status": ("done", "built"),
        "skills": [("/release-version", "done", None)],
        "docs": ["RELEASE.txt", "tag vA.B.0"],
        "roles": ["PO", "ENG"],
        "gate": "G9 · Release",
        "gate_status": ("part", "partly · v4.3"),
    },
    {
        "n": 10,
        "icon": "rocket",
        "title": "Production deploy",
        "status": ("part", "partly · Stable by hand"),
        "skills": [("Deploy agent", "plan", "from v7.2")],
        "docs": ["deploy report"],
        "roles": ["PO", "ENG"],
        "gate": "G10 · Production",
        "gate_status": ("plan", "v7.2"),
    },
]

# The project artifacts: what stations 1-4 write, in specification/ and at the root; "all" for the log
ARTIFACTS = [
    ("VISION.md", 1),
    ("ARCHITECTURE.md", 2),
    ("CONTRACTS.md", 2),
    ("ACCESS.md", 2),
    ("DEPLOYMENT.md", 2),
    ("TESTING.md", 2),
    ("CLAUDE.md", 2),
    ("UX.md", 3),
    ("design/ HANDOFF", 3),
    ("ROADMAP.md", 4),
    ("DECISIONS.md", "all"),
]
BACKLOG = [  # what waits for a story: its kind, where it is kept, its colour
    ("Bugs", "vA.B-bugs.md", C["red"]),
    ("New features", "features/ · a decision", C["po"]),
    ("New stories", "open decisions", C["sa"]),
    ("Deferred findings", "the reviews' LOW ones", "#495057"),
]
# The factory, station 6: (icon or role, title, text, gate or None, status, its text)
FAC_TILES = [
    (
        "split",
        "Tasks and waves",
        "/generate-issues, /upload-issues: the story's tasks as GitHub issues, in waves",
        None,
        "done",
        "built",
    ),
    (
        "code",
        "Code and autotest generation",
        "/execute-issues: a fork for each task, in its own git worktree, writes the code and the autotests "
        "the test plan gives the task; one commit",
        None,
        "done",
        "built",
    ),
    (
        "git",
        "Validation, autotests, fixes",
        "in the fork: ruff validates the code, pytest runs the autotests, each failure is fixed (L1); then "
        "picked onto main, the gates again, push",
        None,
        "done",
        "built",
    ),
    (
        "magnifier",
        "Automated review & fixes",
        "a fresh AI reviewer for each task: its criteria, design, security, tests; each finding is fixed "
        "in the task's fork (L2)",
        None,
        "plan",
        "v5.3",
    ),
    (
        "ENG",
        "Manual Validation",
        "an engineer validates each task by its validation plan, the test plan's manual checks; today "
        "they run at 8",
        ("G6", "plan", "v8.3"),
        "part",
        "partly · at 8",
    ),
    (
        "layers",
        "Story review & fixes",
        "/review-and-fix-issues vA.B: HIGH and MEDIUM fixed, each with a regression test; today after "
        "the acceptance (8), before it from v8.1",
        None,
        "done",
        "built",
    ),
]
FAC_DOCS = [
    "vA.B-issues.md",
    "commit PRAX-### per task",
    "vA.B-execution-report.md",
    "vA.B-code-review.md",
]
CR_SOURCE = "a bug found in daily use, or a function that is missing"
CR_IMPACT = "the tasks, design, contracts and tests it touches; its size; a bug, a task or a story"
CR_TRIAGE = "the PO and the SA choose its route; today one person, a record from v8.2"
CR_ROUTES = [
    (
        "BUG",
        "in the story being built",
        "a failed check of the acceptance, fixed at once as F1, F2 …",
        [8, 6],
        "part",
    ),
    (
        "BUG",
        "in a released version",
        "vA.B-bugs.md: a task of the next story, or a patch A.B.C (D-050)",
        [6, 9],
        "part",
    ),
    (
        "TASK",
        "inside the story being built",
        "/generate-issues --append: a new task joins the next wave",
        [6],
        "plan",
        "v8.1",
    ),
    (
        "STORY",
        "a new story or feature",
        "an open decision or a features/ file, until ROADMAP.md names its phase",
        ["Backlog", 4],
        "part",
    ),
]
GIT_LINES = [
    ("a task", "its worktree, one commit, picked onto main; gates; push; closed"),
    ("a step", "its document, one commit on main; DECISIONS.md only by /decision"),
    ("a release", "a commit, the annotated tag vA.B.0, pushed; Stable installs it"),
]


def station_layout(stations):
    """The y of each part of a band's station cards, from the station's centre."""
    skills = 118
    y = skills + max(len(st["skills"]) for st in stations) * 30 + 4
    docs = y
    y += max(len(doc_rows(st["docs"])) for st in stations) * 30 + 2
    roles = y + 12
    y += 28
    return {"skills": skills, "docs": docs, "roles": roles, "gate": y, "bottom": y + 38}


SPEC_LAY = station_layout(SPEC)
PLAN_LAY = station_layout(PLAN)
DEL_LAY = station_layout(DELIVER)
SPEC_TOP = 204
SPEC_H = LEVEL_Y + SPEC_LAY["bottom"] + 24
PLAN_TOP = SPEC_TOP + SPEC_H + 64
PLAN_H = LEVEL_Y + PLAN_LAY["bottom"] + 24
FAC_TOP = PLAN_TOP + PLAN_H + 64
FAC_H = 450
DEL_TOP = FAC_TOP + FAC_H + 64
DEL_H = LEVEL_Y + DEL_LAY["bottom"] + 78
CR_TOP, CR_H = DEL_TOP + DEL_H + 24, 262
CTRL_TOP, CTRL_H = CR_TOP + CR_H + 24, 300
CARDS_TOP = CTRL_TOP + CTRL_H + 24
FL_H = CARDS_TOP + 300 + 116
SPEC_Y, PLAN_Y, DEL_Y = SPEC_TOP + LEVEL_Y, PLAN_TOP + LEVEL_Y, DEL_TOP + LEVEL_Y
CONCEPT_X1 = 264  # the concept card, inside level 1
SPEC_X = [CONCEPT_X1 + (X1 - 20 - CONCEPT_X1) * (i + 0.5) / 3 for i in range(3)]
BACKLOG_X1 = 324  # the backlog card, inside level 2
PLAN_X = [780, 1250]
DEL_X = [1395, 1065, 735, 405]


def skill_chip(cv, x, y, label, status, h=26, size=12):
    """A skill that runs a station: dark when built; a dashed outline when it is planned. Return its width."""
    if status == "done":
        return ai_chip(cv, x, y, label, size=size, h=h)
    w = pill_width(label, size, icon_space=29)
    cv.rect(x, y, w, h, "#ffffff", C["ai_dark"], rx=h / 2, sw=1.4, dash="5 3")
    icon(cv, "robot", x + 15, y + h / 2 + 0.5, C["ai_dark"], scale=h / 70, width=5)
    cv.text(x + 28, y + h / 2 + size * 0.36, label, size, C["ai_dark"], "bold")
    return w


def skills_centred(cv, cx, y, skills):
    """One row for each skill: its chip and, when it is planned, the version that brings it."""
    for label, status, note in skills:
        w = pill_width(label, 12, icon_space=29)
        total = w + (6 + tag_width("plan", note) if note else 0)
        x = cx - total / 2
        skill_chip(cv, x, y, label, status)
        if note:
            status_tag(cv, x + w + 6, y + 3, "plan", text=note)
        y += 30


def station(cv, cx, cy, st, lay):
    """A station: its circle, status, the skills that run it, its documents, its roles and its gate."""
    color = STATION_COLOR[st["n"]]
    if st["status"][0] in NOT_YET:  # not built yet: a dashed outline in the station's colour
        cv.rect(cx - 145, cy + 78, 290, lay["bottom"] - 78, "#f8fafc", color, rx=14, sw=1.4, dash="6 4")
    else:
        cv.rect(cx - 145, cy + 78, 290, lay["bottom"] - 78, "#f8fafc", "#e9ecef", rx=14, sw=1)
    cv.circle(cx, cy, ST_R, "#ffffff", color, sw=4, shadow=True)
    icon(cv, st["icon"], cx, cy, color, scale=0.9)
    cv.badge(cx + 30, cy - 30, st["n"], color)
    cv.text(cx, cy + 64, st["title"], 16, C["ink"], "bold", anchor="middle")
    status, label = st["status"]
    status_tag(cv, cx - tag_width(status, label) / 2, cy + 88, status, text=label)
    skills_centred(cv, cx, cy + lay["skills"], st["skills"])
    docs_centred(cv, cx, cy + lay["docs"], st["docs"])
    roles_row(cv, cx, cy + lay["roles"], st["roles"])
    gs, gl = st["gate_status"]
    gw = pill_width(st["gate"], 12)
    gx = cx - (gw + 6 + tag_width(gs, gl)) / 2
    gate_pill(cv, gx, cy + lay["gate"], st["gate"])
    status_tag(cv, gx + gw + 6, cy + lay["gate"] + 2, gs, text=gl)


def level_band(cv, top, h, n, title, sub, note=None):
    """A level of the flow: its name in capitals, what it holds, and a note on the right."""
    cv.rect(X0, top, X1 - X0, h, "#ffffff", rx=20, sw=0, shadow=True)
    cv.chip(X0 + 20, top + 16, f"LEVEL {n}", C["ink"], "#ffffff", size=11, h=22)
    cv.text(X0 + 98, top + 35, title, 21, C["ink"], "bold")
    cv.text(X0 + 116 + text_width(title, 21, True) * 1.12, top + 34, sub, 12.5, C["muted"], "bold")
    if note:
        cv.text(X1 - 24, top + 34, note, 12.5, C["ai"], "bold", anchor="end")


def arrows_between(cv, xs, y, right=True):
    for a, b in zip(xs, xs[1:], strict=False):
        if right:
            cv.path(f"M{a + ST_R + 6},{y} H{b - ST_R - 8}", C["faint"], "m-slate", sw=3.5)
        else:
            cv.path(f"M{a - ST_R - 6},{y} H{b + ST_R + 8}", C["faint"], "m-slate", sw=3.5)


def concept_card(cv):
    """The concept: a new product's idea, which station 1 takes in."""
    x0, top, w = X0 + 24, SPEC_TOP + 64, CONCEPT_X1 - X0 - 44
    h = SPEC_H - 64 - 20
    cx = x0 + w / 2
    cv.rect(x0, top, w, h, "#f8f9fa", "#dee2e6", rx=16, sw=1.2)
    cv.circle(cx, top + 40, 24, "#ffffff", C["project"], sw=3, shadow=True)
    icon(cv, "bulb", cx, top + 40, C["project"], scale=0.66, width=3)
    cv.text(cx, top + 88, "Concept", 17, C["ink"], "bold", anchor="middle")
    cv.text(cx, top + 107, "a new product's idea", 12, C["muted"], anchor="middle")
    cv.text(
        cx,
        top + 136,
        wrap("whom the product serves and what it does, in any language", w - 24, 12),
        12,
        C["text"],
        anchor="middle",
        lh=15,
    )
    cv.text(cx, top + 196, "Praxora's own:", 11, C["muted"], anchor="middle")
    cv.text(cx, top + 211, "specification/history/", 11, C["muted"], anchor="middle", family=MONO)
    cv.path(f"M{x0 + 16},{top + 232} H{x0 + w - 16}", C["line"], sw=1.4)
    cv.text(
        cx,
        top + 256,
        wrap(
            "a backlog item that changes a project artifact goes back to its station",
            w - 24,
            12,
        ),
        12,
        C["text"],
        anchor="middle",
        lh=15,
    )
    person_row(cv, cx, top + h - 24, "PO", size=12)
    cv.path(f"M{x0 + w + 2},{SPEC_Y} H{SPEC_X[0] - ST_R - 8}", C["text"], "m-ink", sw=3)


def backlog_card(cv):
    """The backlog, in level 2: what waits for a story; the acceptance and the deploy feed it (L5)."""
    x0, top, w = X0 + 24, PLAN_TOP + 64, BACKLOG_X1 - X0 - 24
    h = PLAN_H - 64 - 20
    cv.rect(x0, top, w, h, "#ffffff", C["jira"], rx=16, sw=1.6)
    cv.circle(x0 + 34, top + 34, 20, "#ffffff", C["jira"], sw=2.6)
    icon(cv, "kanban", x0 + 34, top + 34, C["jira"], scale=0.52, width=3.2)
    cv.text(x0 + 64, top + 32, "Backlog", 17, C["ink"], "bold")
    cv.text(x0 + 64, top + 50, "no Jira (D-003)", 12, C["muted"])
    status_tag(cv, x0 + w - 10, top - 10, "part", right=True, text="partly")
    y = top + 70
    for label, where, color in BACKLOG:
        cv.rect(x0 + 14, y, w - 28, 42, "#ffffff", "#dee2e6", rx=8, sw=1.2)
        cv.rect(x0 + 14, y, 6, 42, color, rx=3, sw=0)
        cv.text(x0 + 30, y + 18, label, 12.5, color, "bold")
        cv.text(x0 + 30, y + 34, where, 11, C["muted"], family=MONO if "/" in where or "." in where else None)
        y += 48
    person_row(cv, x0 + w / 2, y + 16, "PO", size=12)
    # the PO orders it into the next stories: into the roadmap
    ax = PLAN_X[0] - ST_R - 8
    cv.path(f"M{x0 + w + 2},{PLAN_Y} H{ax}", C["po"], "m-PO", sw=3)
    cv.text((x0 + w + ax) / 2, PLAN_Y - 12, "the PO orders it", 12.5, C["po"], "bold", anchor="middle")
    cv.text((x0 + w + ax) / 2, PLAN_Y + 22, "into the next stories", 12.5, C["po"], "bold", anchor="middle")
    return top + 60


def artifacts_card(cv):
    """The project artifacts, which stations 1-4 write and the factory reads."""
    top, h = FAC_TOP, FAC_H
    x0, w = LX0, LX1 - LX0
    cx = x0 + w / 2
    cv.rect(x0, top, w, h, "#ffffff", rx=20, sw=0, shadow=True)
    cv.rect(x0, top, w, 6, C["gate"], rx=3, sw=0)
    cv.circle(cx, top + 40, 22, "#ffffff", C["gate"], sw=3, shadow=True)
    icon(cv, "spec", cx, top + 40, C["gate"], scale=0.6, width=3.2)
    cv.text(cx, top + 84, "Project artifacts", 16, C["ink"], "bold", anchor="middle")
    cv.text(cx, top + 101, "written at stations 1–4", 11.5, C["muted"], anchor="middle")
    status_tag(cv, x0 + w - 10, top - 10, "done", right=True, text="built")
    y = top + 114
    for label, n in ARTIFACTS:
        doc_chip(cv, x0 + 10, y, label, h=22, size=10.5, centre=False)
        if n == "all":
            cv.chip(x0 + w - 50, y + 1, "1–10", C["gate"], "#ffffff", size=10, h=20)
        else:
            cv.badge(x0 + w - 22, y + 11, n, STATION_COLOR[n], r=10, size=11)
        y += 27
    cv.text(cx, top + h - 16, "/ship-phase reads them  →", 12, C["muted"], "bold", anchor="middle")
    cv.path(f"M{x0 + w + 2},{top + h / 2} H{BX0 - 3}", C["gate"], "m-ink", sw=2.4)


def factory_block(cv, x0, y0, w, h):
    cv.rect(x0, y0, w, h, "url(#fac)", rx=22, sw=0, shadow=True)
    cv.circle(x0 + 46, y0 + 48, 26, "#ffffff")
    icon(cv, "robot", x0 + 46, y0 + 50, C["ai_dark"], scale=0.8, width=3)
    cv.badge(x0 + 70, y0 + 26, 6, C["ai_epic"])
    cv.chip(x0 + 94, y0 + 16, "LEVEL 3", "#ffffff", C["ai_dark"], size=11, h=22)
    cv.text(x0 + 172, y0 + 35, "AI SOFTWARE FACTORY", 21, "#ffffff", "bold")
    cv.text(
        x0 + 190 + text_width("AI SOFTWARE FACTORY", 21, True) * 1.12,
        y0 + 34,
        "station 6  ·  /ship-phase vA.B builds one story at a time",
        12.5,
        C["ai_soft"],
        "bold",
    )
    cv.text(
        x0 + 94,
        y0 + 64,
        [
            "A story is a phase of ROADMAP.md, with its test plan. /ship-phase splits it into tasks, the "
            "GitHub issues, and builds them in waves:",
            "a fork of the session for each task, in its own git worktree, writes the code and its "
            "autotests; the tasks are picked onto main one at a time and the gates run again.",
        ],
        13,
        C["ai_soft"],
        lh=17,
    )
    n = len(FAC_TILES)
    gap, ty, th = 16, y0 + 150, 170
    tw = (w - 48 - (n - 1) * gap) // n
    xs = [x0 + 24 + i * (tw + gap) for i in range(n)]
    for (lo, hi), label in (
        ((0, 4), "EACH TASK, IN PARALLEL"),
        ((5, 5), "THE WHOLE STORY"),
    ):
        a, b = xs[lo] + 4, xs[hi] + tw - 4
        cv.path(f"M{a},{ty - 18} V{ty - 24} H{b} V{ty - 18}", "#8c9eff", sw=1.4)
        cv.text((a + b) / 2, ty - 30, label, 11.5, C["ai_soft"], "bold", anchor="middle")
    for i, (x, (name, title, body, gate, status, label)) in enumerate(zip(xs, FAC_TILES, strict=True)):
        dash = ' stroke-dasharray="6 5"' if status in NOT_YET else ""
        cv.add(
            f'<rect x="{x}" y="{ty}" width="{tw}" height="{th}" rx="14" fill="#ffffff" fill-opacity="0.09" '
            f'stroke="#ffffff" stroke-opacity="0.45" stroke-width="1.3"{dash}/>'
        )
        if name in ROLES:
            avatar(cv, x + 24, ty + 30, name, r=13)
        else:
            icon(cv, name, x + 24, ty + 30, "#ffffff", scale=0.56, width=3.4)
        title_lines = wrap(title, tw - 56, 13, True)
        cv.text(x + 44, ty + 35, title_lines, 13, "#ffffff", "bold", lh=16)
        by = ty + 60 + 16 * (len(title_lines) - 1)
        cv.text(x + 12, by, wrap(body, tw - 22, 12), 12, "#dbe4ff", lh=15)
        if gate:
            gw = gate_pill(cv, x + 12, ty + th - 32, gate[0], size=11, h=22, light=True)
            status_tag(cv, x + 12 + gw + 6, ty + th - 31, gate[1], text=gate[2])
        status_tag(cv, x + tw - 10, ty - 10, status, right=True, text=label)
        if i:
            gx = x - gap / 2
            cv.path(
                f"M{gx - 3},{ty + th / 2 - 7} L{gx + 4},{ty + th / 2} L{gx - 3},{ty + th / 2 + 7}",
                "#ffffff",
                sw=2.4,
            )
    cy = ty + th + 12
    mid = xs[1] + tw / 2
    label = "blocked → a role answers"
    cw = 30 + chip_width(label, 12) - 4
    cv.rect(mid - cw / 2, cy, cw, 24, C["po_fill"], C["po"], rx=12, sw=1.4)
    avatar(cv, mid - cw / 2 + 13, cy + 12, "PO", r=10)
    cv.text(mid - cw / 2 + 28, cy + 16.3, label, 12, C["po"], "bold")
    for (lo, hi), label, status in (
        ((2, 2), "L1 · red check → fix", "done"),
        ((3, 4), "L2 · findings → rework", "plan"),
        ((5, 5), "L3 · finding → fix", "done"),
    ):
        mid = (xs[lo] + xs[hi] + tw) / 2
        loop_chip(cv, mid - (chip_width(label, 12) + 16) / 2, cy, label, status)
    dy = cy + 40
    cv.text(xs[0], dy + 16, "WRITES", 11, C["ai_soft"], "bold")
    dx = xs[0] + 62
    for label in FAC_DOCS:
        dx += doc_chip(cv, dx, dy, label, h=24, centre=False) + 10


def change_band(cv, top):
    x0 = LX0
    cv.rect(x0, top, BX1 - x0, CR_H, "#ffffff", rx=20, sw=0, shadow=True)
    cv.text(
        x0 + 24, top + 30, "CHANGE REQUESTS  ·  AT ANY TIME: A BUG, A TASK OR A STORY", 12, C["muted"], "bold"
    )
    pc, bw, bh = top + 146, 210, 124
    by = pc - bh / 2
    xs = [x0 + 24, x0 + 264, x0 + 504]
    boxes = [
        (C["po_fill"], C["po"], ["PO"], "Change request", CR_SOURCE, ("part", "partly · the bug log")),
        ("url(#fac)", C["ai_dark"], [], "Impact agent", CR_IMPACT, ("plan", "v8.2")),
        (C["sa_fill"], C["sa"], ["PO", "SA"], "Triage", CR_TRIAGE, ("plan", "v8.2")),
    ]
    for x, (fill, stroke, roles, title, text, (status, label)) in zip(xs, boxes, strict=True):
        dash = "6 5" if status in NOT_YET else None
        cv.rect(x, by, bw, bh, fill, stroke, rx=14, sw=1.6, shadow=True, dash=dash)
        dark = fill.startswith("url")
        if roles:
            for k, role in enumerate(roles):
                avatar(cv, x + 22 + k * 20, by + 28, role, r=11)
            tx = x + 30 + 20 * len(roles)
        else:
            icon(cv, "robot", x + 26, by + 29, "#ffffff", scale=0.55, width=3.6)
            tx = x + 48
        cv.text(tx, by + 33, title, 14, "#ffffff" if dark else C["ink"], "bold")
        cv.text(x + 14, by + 60, wrap(text, bw - 28, 12), 12, "#dbe4ff" if dark else C["text"], lh=15)
        status_tag(cv, x + bw - 10, by - 10, status, right=True, text=label)
    for a, b in zip(xs, xs[1:], strict=False):
        cv.path(f"M{a + bw},{pc} H{b - 3}", C["text"], "m-ink", sw=2)
    rx0, rh = x0 + 760, 40
    rw = BX1 - 24 - rx0
    for i, (kind, where, what, stations, status, *note) in enumerate(CR_ROUTES):
        y = top + 50 + i * 50
        cv.path(f"M{xs[2] + bw},{pc} H{rx0 - 24} V{y + rh / 2} H{rx0 - 3}", C["sa"], "m-SA", sw=1.6)
        dash = "6 5" if status in NOT_YET else None
        cv.rect(rx0, y, rw, rh, "#f8f9fa", "#adb5bd" if dash else "#dee2e6", rx=10, sw=1.2, dash=dash)
        color, fill = {
            "BUG": (C["red"], "#fff5f5"),
            "TASK": (C["ai"], C["ai_fill"]),
            "STORY": (C["check"], C["check_fill"]),
        }[kind]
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
        status_tag(cv, bx - 2, y + 10, status, note[0] if note else None, right=True)


def tracker_card(cv, x0, top, w, h):
    """The decision log: every role steers the process through it."""
    cv.rect(x0, top, w, h, "#ffffff", rx=20, sw=0, shadow=True)
    cv.rect(x0, top, w, 6, C["gate"], rx=3, sw=0)
    cv.text(x0 + 24, top + 32, "DECISION LOG  ·  THE ROLES STEER THE PROCESS HERE", 12, C["muted"], "bold")
    tags_right(cv, x0 + w - 18, top - 10, [("done", "built · v0.3"), ("plan", "v0.15 Decisions tab")])
    bx, by, bw, bh = x0 + 192, top + 56, 200, 172
    for i, role in enumerate(TARGET_ROLES):
        ry = top + 78 + i * 32
        name, color, _ = ROLES[role]
        avatar(cv, x0 + 40, ry, role, r=12)
        cv.text(x0 + 58, ry + 4.5, name, 12, color, "bold")
        cv.path(
            f"M{x0 + 172},{ry} H{bx - 4}", color, f"m-{role}", dash="5 4", sw=1.6, marker_start=f"m-{role}"
        )
    cv.text(x0 + 24, top + 218, ["one person holds", "all four today (D-004)"], 12, C["muted"], lh=15)
    cv.rect(bx, by, bw, bh, C["gate"], rx=14, sw=0, shadow=True)
    icon(cv, "decision", bx + 28, by + 30, C["gate_icon"], scale=0.55, width=3.6)
    cv.text(bx + 52, by + 35, "Decision log", 15, "#ffffff", "bold")
    doc_chip(cv, bx + 6, by + 56, ".praxora/decisions.jsonl", h=24, size=10.5, centre=False)
    doc_chip(cv, bx + 6, by + 88, "DECISIONS.md", h=24, size=10.5, centre=False)
    cv.text(bx + 16, by + 136, ["append-only; only /decision", "writes it"], 11.5, "#dee2e6", lh=15)
    lx = bx + bw + 24
    cv.path(f"M{bx + bw + 2},{by + bh / 2} H{lx - 4}", C["text"], "m-ink", sw=2)
    for i, (kind, text, status, phase) in enumerate(TRACKER_KINDS):
        y = top + 50 + i * 34
        _, color, _ = STATUS[status]
        dash = "5 4" if status in NOT_YET else None
        cv.rect(
            lx, y, x0 + w - 20 - lx, 28, "#f8f9fa", "#adb5bd" if dash else "#dee2e6", rx=7, sw=1.1, dash=dash
        )
        cv.chip(lx + 6, y + 4.5, kind, C["gate"], "#ffffff", size=9.5, h=19)
        cv.text(lx + 84, y + 18.5, text, 11.5, C["text"])
        status_mark(cv, x0 + w - 36, y + 14, status, color, r=7)
        if phase:
            cv.text(x0 + w - 48, y + 18.5, phase, 11, color, "bold", anchor="end")
    cv.text(
        x0 + 24,
        top + h - 18,
        "The run waits on an open decision; the skills read each answer and go on.",
        12.5,
        C["muted"],
    )


def git_card(cv, x, y, w):
    """Git and GitHub: one branch, a worktree for each task, a tag for each story."""
    cv.rect(x, y, w, 300, "#ffffff", rx=18, sw=0, shadow=True)
    color = "#495057"
    cv.rect(x, y, w, 6, color, rx=3, sw=0)
    cv.circle(x + 36, y + 42, 24, "#ffffff", color, sw=2.2)
    icon(cv, "git", x + 36, y + 42, color, scale=0.72, width=3.2)
    cv.text(x + 70, y + 38, "Git and GitHub: one branch, a worktree per task", 16, C["ink"], "bold")
    cv.text(x + 70, y + 58, "The code and every document in git; the tasks on GitHub (D-003)", 12, C["muted"])
    status_tag(cv, x + w - 14, y - 10, "done", right=True, text="built · the git diagram")
    # main, with a story's commits; two tasks come from their worktrees
    my = y + 106
    x1, x2 = x + 24, x + w - 60
    cv.path(f"M{x1},{my} H{x2}", C["text"], "m-ink", sw=2.4)
    cv.text(x1, my - 14, "main", 11.5, C["ink"], "bold")
    dots = [
        (0.1, "plan", "#495057"),
        (0.2, "tasks", "#495057"),
        (0.42, "021", C["ai"]),
        (0.52, "022", C["ai"]),
        (0.66, "trial", "#495057"),
        (0.8, "fixes", C["red"]),
        (0.95, "v0.6.0", C["release"]),
    ]
    for f, label, col in dots:
        dx = x1 + 40 + f * (x2 - x1 - 60)
        cv.circle(dx, my, 6 if label not in ("021", "022") else 7, col, "#ffffff", sw=2)
        cv.text(dx, my - 13, label, 10.5, col, "bold", anchor="middle")
    base = x1 + 40 + 0.2 * (x2 - x1 - 60)
    for f, depth in ((0.42, 26), (0.52, 44)):
        dx = x1 + 40 + f * (x2 - x1 - 60)
        cv.path(
            f"M{base},{my + 6} C{base},{my + depth} {base + 20},{my + depth} {base + 40},{my + depth} "
            f"H{dx - 30} C{dx - 8},{my + depth} {dx},{my + depth - 10} {dx},{my + 10}",
            C["ai"],
            "m-ai",
            dash="5 4",
            sw=1.6,
        )
    tx = x1 + 40 + 0.95 * (x2 - x1 - 60)
    cv.chip(tx + 12, my - 11, "tag", C["release"], C["check_fill"], size=10, h=20)
    cv.text(base + 46, my + 64, "worktrees: one fork each, picked onto main", 10.5, C["ai"], "bold")
    cx = x + 20
    for label, col in (
        ("vA.B::phase", "#2f9e44"),
        ("vA.B::size:L", "#e03131"),
        ("vA.B::area:web", C["jira"]),
        ("PRAX-###", "#495057"),
    ):
        cx += cv.chip(cx, y + 184, label, col, "#ffffff", size=10.5, h=22) + 6
    ly = y + 228
    for head, line in GIT_LINES:
        cv.text(x + 22, ly, head, 12, C["ink"], "bold")
        cv.text(x + 88, ly, line, 12, C["text"])
        ly += 22


def flow_key(cv, y):
    x = LX0
    cv.badge(x + 12, y, 1, C["ai_dark"], r=12, size=12)
    cv.text(x + 30, y + 4.5, "a station", 13, C["text"])
    x += 110
    x += ai_chip(cv, x, y - 12, "/skill") + 8
    cv.text(x, y + 4.5, "runs the station", 13, C["text"])
    x += text_width("runs the station", 13) + 24
    x += doc_chip(cv, x, y - 12, "A DOCUMENT", h=24, centre=False) + 24
    for k, role in enumerate(TARGET_ROLES):
        avatar(cv, x + 12 + k * 22, y, role, r=10)
    x += 4 * 22 + 8
    label = "a role, in its colour"
    cv.text(x, y + 4.5, label, 13, C["text"])
    x += text_width(label, 13) + 24
    x += gate_pill(cv, x, y - 12, "G", size=12) + 8
    label = "a quality gate: approved, or back"
    cv.text(x, y + 4.5, label, 13, C["text"])
    x += text_width(label, 13) + 24
    x += cv.chip(x, y - 12, "L", C["loop"], C["loop_fill"], size=12, h=24) + 8
    cv.text(x, y + 4.5, "a feedback loop", 13, C["text"])
    x += text_width("a feedback loop", 13) + 24
    cv.rect(x, y - 11, 34, 22, "#f8f9fa", "#adb5bd", rx=6, sw=1.3, dash="5 4")
    cv.text(x + 42, y + 4.5, "dashed: not built yet", 13, C["text"])


def flow_svg():
    cv = Canvas()
    cv.rect(0, 0, FL_W, FL_H, "url(#bg)", rx=0, sw=0)
    cv.text(40, 52, "Praxora's SDLC: from the concept to a story that ships", 30, C["ink"], "bold")
    cv.text(
        40,
        80,
        [
            "Four levels: SPECIFICATION DESIGN writes the project artifacts; PLANNING orders the backlog "
            "into stories and plans their tests;",
            "the FACTORY, /ship-phase, builds one story at a time; DEPLOY & TEST deploys it to a test "
            "environment, accepts it, releases it and deploys it to production.",
        ],
        14.5,
        C["muted"],
    )
    x = 40
    cv.text(x, 142, "Roles", 13, C["muted"], "bold")
    x += 50
    for role in TARGET_ROLES:
        x += role_pill(cv, x, 125, role) + 8
    cv.text(x + 4, 142, "four roles; today one person holds all four (D-004)", 13, C["text"], "bold")
    x += 4 + text_width("four roles; today one person holds all four (D-004)", 13, True) + 22
    x += ai_chip(cv, x, 125, "skills and forks") + 10
    cv.text(x, 142, "do the AI's work at every station", 13, C["muted"])
    x = 40
    cv.text(x, 178, "Work items", 13, C["muted"], "bold")
    x += 86
    for label, color, fill in (
        ("EPIC = a version, v0 … v7", "#5f3dc4", "#f3f0ff"),
        ("STORY = a phase, vA.B", C["ai"], C["ai_fill"]),
        ("TASK = an issue, PRAX-###, on GitHub", "#0b7285", "#e3fafc"),
    ):
        x += cv.chip(x, 161, label, color, fill, size=12, h=24) + 8
    cv.text(x + 4, 178, "/ship-phase vA.B builds one story: its tasks, in waves", 13, C["muted"])

    # level 1: stations 1-3 write the project artifacts
    level_band(
        cv,
        SPEC_TOP,
        SPEC_H,
        1,
        "SPECIFICATION DESIGN",
        "stations 1–3  ·  the project artifacts  ·  a skill drafts, a role approves",
    )
    concept_card(cv)
    arrows_between(cv, SPEC_X, SPEC_Y)
    for cx, st in zip(SPEC_X, SPEC, strict=True):
        station(cv, cx, SPEC_Y, st, SPEC_LAY)
    ax = PLAN_X[0]
    cv.path(f"M{ax},{SPEC_TOP + SPEC_H + 2} V{PLAN_TOP - 4}", C["text"], "m-ink", sw=3)
    cv.text(
        ax + 14,
        SPEC_TOP + SPEC_H + 37,
        "the roadmap is built on the project artifacts",
        12.5,
        C["muted"],
        "bold",
    )

    # level 2: the roadmap and each story's test plan, beside the backlog
    level_band(
        cv,
        PLAN_TOP,
        PLAN_H,
        2,
        "PLANNING",
        "stations 4–5 and the backlog  ·  the stories, in order, and their tests",
        "/ship-phase vA.B runs station 5 as its first step",
    )
    backlog_y = backlog_card(cv)
    arrows_between(cv, PLAN_X, PLAN_Y)
    cv.text(
        (PLAN_X[0] + PLAN_X[1]) / 2,
        PLAN_Y - 12,
        "a story, written in full",
        12,
        C["muted"],
        "bold",
        anchor="middle",
    )
    for cx, st in zip(PLAN_X, PLAN, strict=True):
        station(cv, cx, PLAN_Y, st, PLAN_LAY)
    ax = PLAN_X[1]
    cv.path(f"M{ax},{PLAN_TOP + PLAN_H + 2} V{FAC_TOP - 4}", C["text"], "m-ink", sw=3)
    cv.text(
        ax - 14,
        PLAN_TOP + PLAN_H + 37,
        "the next story, with its test plan",
        12.5,
        C["muted"],
        "bold",
        anchor="end",
    )

    # level 3: the factory, station 6, beside the project artifacts it reads
    artifacts_card(cv)
    factory_block(cv, BX0, FAC_TOP, BX1 - BX0, FAC_H)
    cv.path(f"M{DEL_X[0]},{FAC_TOP + FAC_H + 2} V{DEL_Y - ST_R - 8}", C["text"], "m-ink", sw=3)
    cv.text(
        DEL_X[0] - 14,
        FAC_TOP + FAC_H + 37,
        "the story's build, on main",
        12.5,
        C["muted"],
        "bold",
        anchor="end",
    )

    # level 4: 7 deploy & test, 8 acceptance, 9 release, 10 production deploy, the last step
    level_band(
        cv,
        DEL_TOP,
        DEL_H,
        4,
        "DEPLOY & TEST",
        "stations 7–10  ·  a skill prepares, a role approves",
        "/ship-phase vA.B runs 8 and 9 too; the deploy agent of v7 runs 7 and 10",
    )
    arrows_between(cv, DEL_X, DEL_Y, right=False)
    for cx, st in zip(DEL_X, DELIVER, strict=True):
        station(cv, cx, DEL_Y, st, DEL_LAY)
    ex, label = X0 + 20, "the last step: in production"
    pw = 46 + text_width(label, 12.5, True)
    cv.rect(ex, DEL_Y - 16, pw, 32, C["rel_fill"], C["release"], rx=16, sw=1.4)
    icon(cv, "accept", ex + 20, DEL_Y + 1, C["release"], scale=0.42, width=4)
    cv.text(ex + 38, DEL_Y + 5, label, 12.5, C["release"], "bold")
    cv.path(f"M{DEL_X[3] - ST_R - 6},{DEL_Y} H{ex + pw + 4}", C["faint"], "m-slate", sw=3.5)
    # L4: a failed check of the acceptance is fixed at once, back in the factory
    lx = DEL_X[1]
    cv.path(f"M{lx},{DEL_Y - ST_R - 4} V{FAC_TOP + FAC_H + 5}", C["loop"], "m-loop", dash="8 5", sw=2.6)
    label = "L4 · failed check → fix at once"
    loop_chip(cv, lx - 12 - (chip_width(label, 12) + 16), FAC_TOP + FAC_H + 20, label, "done")
    # L5: what the deploy and the acceptance find goes to the backlog: bugs, new features, new stories
    ly = DEL_Y + DEL_LAY["bottom"] + 30
    for sx in DEL_X[:2]:
        cv.path(f"M{sx},{DEL_Y + DEL_LAY['bottom']} V{ly}", C["loop"], dash="9 6", sw=3)
    cv.path(
        f"M{DEL_X[0]},{ly} H{TRUNK_X} V{backlog_y} H{X0 + 22}",
        C["loop"],
        "m-loop",
        dash="9 6",
        sw=3,
    )
    label = "L5 · bugs, new features, new stories → the backlog"
    loop_chip(cv, DEL_X[1] - 40 - (chip_width(label, 12) + 16), ly - 12, label, "part")

    change_band(cv, CR_TOP)
    tracker_card(cv, LX0, CTRL_TOP, 750, CTRL_H)
    monitor_card(cv, LX0 + 770, CTRL_TOP, BX1 - LX0 - 770, CTRL_H)

    w = (BX1 - LX0 - 40) // 3
    git_card(cv, LX0, CARDS_TOP, w)
    release_card(cv, LX0 + w + 20, CARDS_TOP, w)
    logging_card(cv, LX0 + 2 * (w + 20), CARDS_TOP, w)

    flow_key(cv, CARDS_TOP + 344)
    status_key(cv, LX0, CARDS_TOP + 370)
    return svg_document(FL_W, FL_H, "Praxora's SDLC: from the concept to a story that ships", cv.items)


# ================================================================ 1a. UI design: the second part of station 3

UI_W, UI_H = 1600, 800
UI_STEPS = [  # icon, title, text, documents, role, gate, status
    (
        "screen",
        "Use cases",
        "UX.md: every screen, what a person can do on it, and its states",
        ["UX.md"],
        "PO",
        None,
    ),
    (
        "doc",
        "The brief",
        "written from UX.md for Claude Design: the screens, the states, the look wanted (PRAX-001)",
        ["design/brief.md"],
        "PO",
        None,
    ),
    (
        "brush",
        "The mocks",
        "made in Claude Design, screen by screen, in the dark and the light theme (PRAX-002)",
        ["Claude Design"],
        "PO",
        None,
    ),
    (
        "layers",
        "The handoff",
        "its README, 71 screenshots per theme, the tokens, the Nocturne sheet, the clickable mocks; "
        "no skill may edit it",
        ["design_handoff_*/"],
        "PO",
        "G3 · the look",
    ),
    (
        "split",
        "Adoption",
        "the adoption notes; tokens.css byte for byte; the static page app/web/ on sample data (PRAX-003)",
        ["design/README.md", "app/web/"],
        "ENG",
        None,
    ),
    (
        "checklist",
        "The design checks",
        "in every uv run pytest: tokens, sheet, colours, fonts, icons, sizes, and 202 screens' drift (D-028)",
        ["drift.json"],
        "QE",
        None,
    ),
]
UI_NOTES = [
    (
        "A later change of the look",
        "brief-update-v0_18.md, then the second handoff, design_handoff_praxora_v0_18: the Pipeline and Spec "
        "panels. It adds screens and changes none of the first handoff's (2026-12-06).",
        "PO",
    ),
    (
        "The drift report",
        "uv run python -m tests.design.report: each screen beside its screenshot, for a person to look at; "
        "--lower when the page beats a baseline; a baseline is raised only by a decision (--raise D-###).",
        "QE",
    ),
    (
        "Where UX.md and the handoff disagree",
        "UX.md says what the page does and wins, unless an adoption note accepts the handoff's version into "
        "UX.md (D-023: the docked panels).",
        "PO",
    ),
]


def ui_design_svg():
    cv = Canvas()
    cv.rect(0, 0, UI_W, UI_H, "url(#bg)", rx=0, sw=0)
    cv.text(40, 52, "UI design: how the page's look is made and kept", 30, C["ink"], "bold")
    cv.text(
        40,
        80,
        "The second part of station 3. UX.md says what the page does; the design says how it looks. Built in "
        "v0.1 and v0.2, by hand with Claude and Claude Design; spec-from-concept makes the brief in v0.20.",
        15,
        C["muted"],
    )
    n = len(UI_STEPS)
    gap, top, h = 34, 140, 330
    bw = (UI_W - 80 - (n - 1) * gap) / n
    color = STATION_COLOR[3]
    for i, (name, title, text, docs, role, gate) in enumerate(UI_STEPS):
        x = 40 + i * (bw + gap)
        cv.rect(x, top, bw, h, "#ffffff", rx=18, sw=0, shadow=True)
        cv.rect(x, top, bw, 6, color, rx=3, sw=0)
        cv.circle(x + 34, top + 42, 22, "#ffffff", color, sw=2.4)
        icon(cv, name, x + 34, top + 42, color, scale=0.6, width=3.2)
        cv.badge(x + 52, top + 24, i + 1, color, r=11, size=11)
        cv.text(x + 66, top + 48, title, 15, C["ink"], "bold")
        status_tag(cv, x + bw - 12, top - 10, "done", right=True, text="built")
        cv.text(x + 16, top + 90, wrap(text, bw - 32, 12.5), 12.5, C["text"], lh=17)
        y = top + 200
        for d in docs:
            doc_chip(cv, x + 16, y, d, h=24, size=11, centre=False)
            y += 30
        roles_row(cv, x + bw / 2, top + h - 58, [role])
        if gate:
            gw = pill_width(gate, 12)
            gate_pill(cv, x + bw / 2 - gw / 2, top + h - 36, gate)
        if i:
            ax = x - gap
            cv.path(f"M{ax + 4},{top + h / 2} H{x - 6}", C["text"], "m-ink", sw=2.4)
    # the loop: a later brief starts again from step 2
    lx1 = 40 + 1 * (bw + gap) + bw / 2
    lx2 = 40 + 5 * (bw + gap) + bw / 2
    ly = top + h + 30
    cv.path(f"M{lx2},{top + h + 2} V{ly} H{lx1} V{top + h + 6}", C["loop"], "m-loop", dash="8 5", sw=2.4)
    label = "a change of the look: a new brief, a new handoff, the checks again"
    loop_chip(cv, (lx1 + lx2) / 2 - (chip_width(label, 12) + 16) / 2, ly - 12, label, "done")
    # the notes
    ny, nh = top + h + 76, 150
    nw = (UI_W - 80 - 2 * 24) / 3
    for i, (title, text, role) in enumerate(UI_NOTES):
        x = 40 + i * (nw + 24)
        cv.rect(x, ny, nw, nh, "#ffffff", rx=16, sw=0, shadow=True)
        avatar(cv, x + 28, ny + 30, role, r=12)
        cv.text(x + 48, ny + 35, title, 14.5, C["ink"], "bold")
        cv.text(x + 20, ny + 62, wrap(text, nw - 40, 12.5), 12.5, C["text"], lh=17)
    # what the old diagram's grey "Design" station was
    by = ny + nh + 24
    cv.rect(40, by, UI_W - 80, 64, "#f3f0ff", C["sa"], rx=14, sw=1.4)
    icon(cv, "architecture", 72, by + 32, C["sa"], scale=0.55, width=3.4)
    cv.text(
        100,
        by + 27,
        "Not the grey “Design” station of the earlier diagram: that was the target's solution design, "
        "an epic checked against ARCHITECTURE.md.",
        13.5,
        C["ink"],
        "bold",
    )
    cv.text(
        100,
        by + 47,
        "It is station 2, Architecture, now; /design-options (v0.19) will change it one design question at a "
        "time, with options and a recorded choice.",
        13,
        C["text"],
    )
    return svg_document(UI_W, UI_H, "UI design: how the page's look is made and kept", cv.items)


# ================================================================ 1b. Git: one story through the repository

GW, GH = 1600, 1290
MAIN_Y = 440
COMMIT_COLORS = {
    "doc": "#495057",
    "task": C["ai"],
    "fix": C["red"],
    "decision": C["gate"],
    "other": "#adb5bd",
    "release": C["release"],
}
GIT_COMMITS = [  # x on main, the short sha, its subject (shortened), its kind: phase v0.6 as it ran
    (300, "ced8759", "docs: v0.6 test plan", "doc"),
    (360, "188e176", "docs: upload v0.6 issues", "doc"),
    (650, "fbc5e69", "PRAX-021: the chat session", "task"),
    (700, "b51b690", "PRAX-022: Markdown, code", "task"),
    (900, "9a9e99e", "PRAX-023: the Chat tab", "task"),
    (960, "0ae6a45", "docs: v0.6 owner trial", "doc"),
    (1000, "631e13b", "docs: execution report", "doc"),
    (1040, "798185d", "docs: v0.6 test audit", "doc"),
    (1080, "3cd1632", "docs: v0.6 code review", "doc"),
    (1112, "fcdbad7", "fix(server) · review #2", "fix"),
    (1140, "bda4b7e", "fix(server) · review #3", "fix"),
    (1168, "014ff23", "fix(server) · review #2", "fix"),
    (1196, "e0841b9", "fix(server) · review #4", "fix"),
    (1224, "9e61ef0", "fix(chat) · review #1", "fix"),
    (1254, "556c01d", "docs: fixes applied", "doc"),
    (1284, "b4fdc15", "docs(decisions): D-069", "decision"),
    (1314, "b9598d4", "fix(chat) · #13–#15", "fix"),
    (1342, "9838c0a", "docs: #13–#15 fixed", "doc"),
    (1370, "bc79547", "fix(chat) · #16–#18", "fix"),
    (1398, "7b79c84", "docs: #16–#18 fixed", "doc"),
    (1426, "e225ba3", "feat(tracking) · other work", "other"),
    (1454, "78fae26", "feat(tracking) · other work", "other"),
    (1488, "92d32ab", "Release v0.6.0", "release"),
]
GIT_STEPS = [  # from x, to x, the skill that wrote them
    (300, 300, "/test-plan"),
    (360, 360, "/upload-issues"),
    (650, 900, "/execute-issues · 2 waves"),
    (960, 960, "/owner-trial"),
    (1000, 1000, "/execute-issues"),
    (1040, 1040, "/test-audit"),
    (1080, 1398, "/review-and-fix-issues, with /decision"),
    (1426, 1454, "other work"),
    (1488, 1488, "/release-version"),
]
STEP_LABEL_AT = {  # a step label placed off its bracket's centre, clear of the fork lines
    "/upload-issues": (352, "end"),
    "/execute-issues · 2 waves": (712, "start"),
}
GIT_FORKS = [  # the task, the main commit it starts from, its fork commits, the main commit it becomes, depth
    ("PRAX-021", 360, [(560, "15d89a6")], 650, 560),
    ("PRAX-022", 360, [(450, "32a5438 · attempt 1"), (590, "3a3f960 · attempt 2")], 700, 620),
    ("PRAX-023", 700, [(830, "fbd6b5e")], 900, 560),
]
GIT_PUSHES = [  # x, row, what the push carries
    (330, 0, "push · #21 #22 #23 opened, labelled"),
    (700, 0, "push · wave 1 · #22 closed"),
    (900, 1, "push · wave 2 · #21 #23 wait: Refs #N"),
    (1000, 0, "push · trial · #21 #23 closed"),
    (1240, 1, "push · the review's fixes, together"),
    (1556, 0, "push main, then the tag v0.6.0 alone"),
]
GIT_WRITERS = [  # the skill, the commit it makes, when it pushes
    ("/test-plan", "docs: vA.B test plan", "at once"),
    ("/upload-issues", "docs: upload vA.B issues to GitHub", "at once; the issues are on GitHub"),
    ("a fork", "PRAX-###: title · Closes #N, or Refs #N", "never: a fork does not push"),
    ("/execute-issues", "the fork's commit, cherry-picked onto main", "after each wave, the gates green"),
    ("/owner-trial", "docs: vA.B owner trial · a fix: its own commit", "at once"),
    ("/test-audit", "docs: vA.B test audit", "at once"),
    (
        "/review-and-fix-issues",
        "docs: vA.B code review · fix(area): … (code review #N)",
        "the fixes together",
    ),
    ("/decision", "docs(decisions): D-### …, or in its step's commit", "at once"),
    ("/release-version", "Release vA.B.0 · the annotated tag vA.B.0", "main, then that tag alone"),
]
GIT_RULES = [
    "One branch, main: no story branch and no pull request.",
    "A fork works only in its worktree; it never pushes and never runs gh.",
    "One commit per task, cherry-picked: a linear history with no merge commit. A conflict sends the task "
    "back to the next wave.",
    "Never a commit on a red gate: the gates run in the fork and on main after each pick.",
    "A push after each wave, each step's document and the review's fixes; a release pushes its tag alone.",
    "The hooks refuse an edit of uv.lock, DECISIONS.md, decisions.jsonl, specification/history/ and the "
    "design handoffs.",
    "Not in git: tracking/runs/, the run monitor's logs; reconcile.md checks the events against git.",
    "Stable is a tag a person installs; Dev runs from the working copy.",
    "Praxora's server never changes the git state of an existing repository (ACCESS.md).",
]


def rotated_text(cv, x, y, text, size, fill, angle=-60, weight="normal", family=None):
    fam = f' font-family="{family}"' if family else ""
    cv.add(
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}"{fam} '
        f'transform="rotate({angle} {x} {y})">{escape(text)}</text>'
    )


def lane(cv, top, h, title, sub, fill):
    cv.rect(40, top, GW - 80, h, fill, rx=14, sw=0)
    cv.text(56, top + 28, title, 14, C["ink"], "bold")
    cv.text(56, top + 46, wrap(sub, 170, 11.5), 11.5, C["muted"], lh=15)


def git_svg():
    cv = Canvas()
    cv.rect(0, 0, GW, GH, "url(#bg)", rx=0, sw=0)
    cv.text(40, 52, "Git: how one story moves through the repository", 30, C["ink"], "bold")
    cv.text(
        40,
        80,
        "Story v0.6 as it ran on 2026-12-08: one branch, main. Each task is built in a worktree of its own "
        "and picked onto main as one commit; each step's document is a commit;",
        15,
        C["muted"],
    )
    cv.text(
        40,
        100,
        "the release is a commit and an annotated tag. GitHub holds the remote, the tasks and the tag; a "
        "person installs the tag as Stable.",
        15,
        C["muted"],
    )
    # GitHub
    lane(cv, 130, 120, "GitHub · origin", "the remote, the tasks as issues, the tags", C["jira_fill"])
    for x, row, label in GIT_PUSHES:
        w = chip_width(label, 11.5)
        bx = min(x - w / 2, GW - 44 - w)
        by = 150 + row * 44
        cv.chip(bx, by, label, C["jira"], "#ffffff", size=11.5, h=24)
        cv.path(f"M{x},{262} V{by + 28}", C["jira"], "m-ai", dash="3 3", sw=1.4)
    # main
    lane(cv, 262, 236, "main", "the one branch: every commit of the story, in order", "#ffffff")
    cv.path(f"M270,{MAIN_Y} H1478", C["text"], sw=3)
    for x, sha, subject, kind in GIT_COMMITS:
        col = COMMIT_COLORS[kind]
        r = 8 if kind in ("task", "release") else 6
        cv.circle(x, MAIN_Y, r, col, "#ffffff", sw=2)
        rotated_text(cv, x + 3, MAIN_Y - 14, sha, 10.5, col, weight="bold", family=MONO)
        rotated_text(cv, x + 3 + 26, MAIN_Y - 14 - 45, subject, 10.5, C["text"])
    cv.chip(1500, MAIN_Y - 11, "v0.6.0", C["release"], C["check_fill"], size=10.5, h=22)
    for k, (a, b, label) in enumerate(GIT_STEPS):
        y = MAIN_Y + 18
        cv.path(f"M{a - 8},{y - 5} V{y} H{b + 8} V{y - 5}", "#868e96", sw=1.3)
        ty = y + (17 if k % 2 == 0 else 33)
        if label in STEP_LABEL_AT:
            lx, anchor = STEP_LABEL_AT[label]
            cv.text(lx, ty, label, 11, C["muted"], "bold", anchor=anchor)
        elif b >= 1480:
            cv.text(b + 8, ty, label, 11, C["muted"], "bold", anchor="end")
        else:
            cv.text((a + b) / 2, ty, label, 11, C["muted"], "bold", anchor="middle")
    # the worktrees
    lane(
        cv,
        510,
        150,
        "Worktrees",
        "a fork's own branch, made from main's commit; removed after the pick",
        "#f1f5ff",
    )
    for task, base, commits, target, depth in GIT_FORKS:
        first = commits[0][0]
        last = commits[-1][0]
        cv.path(
            f"M{base},{MAIN_Y + 8} C{base},{depth - 30} {base + 10},{depth} {base + 40},{depth} H{first - 8}",
            C["ai"],
            sw=2,
        )
        for (x, label), nxt in zip(commits, commits[1:] + [None], strict=True):
            cv.circle(x, depth, 6, C["ai"], "#ffffff", sw=2)
            cv.text(
                x, depth + 20, label.split(" · "), 10.5, C["ai"], "bold", anchor="middle", family=MONO, lh=14
            )
            if nxt:
                cv.path(f"M{x + 7},{depth} H{nxt[0] - 8}", C["ai"], sw=2)
        cv.path(
            f"M{last + 7},{depth} H{target - 40} C{target - 12},{depth} {target},{depth - 30} "
            f"{target},{MAIN_Y + 12}",
            C["ai"],
            "m-ai",
            dash="6 4",
            sw=2,
        )
        cv.text(first, depth - 12, task, 11, C["ink"], "bold", anchor="middle")
    cv.text(380, 530, "wave 1 · two forks at once, from 188e176", 11.5, C["ai"], "bold")
    cv.text(735, 530, "wave 2 · from b51b690", 11.5, C["ai"], "bold")
    cv.text(975, 560, "the dashed lines: cherry-pick onto main;", 11.5, C["muted"])
    cv.text(975, 576, "the gates run again after each pick", 11.5, C["muted"])
    # the copies a person runs
    lane(cv, 672, 96, "The copies a person runs", "Dev from the working copy; Stable from a tag", "#f4fbf6")
    cv.path(f"M914,{MAIN_Y + 10} V{690}", C["release"], "m-ai", dash="4 3", sw=1.6)
    cv.rect(700, 692, 400, 60, "#ffffff", C["release"], rx=12, sw=1.4)
    cv.text(716, 716, "Dev · uv run praxora in this working copy", 12.5, C["ink"], "bold")
    cv.text(716, 736, "the acceptance tried 9a9e99e, the build after the last wave", 12, C["text"])
    cv.path(f"M1528,{MAIN_Y + 12} V{690}", C["release"], "m-ai", dash="4 3", sw=1.6)
    cv.rect(1150, 692, 406, 60, "#ffffff", C["release"], rx=12, sw=1.4)
    cv.text(1166, 716, "Stable · uv tool install --force …/praxora@v0.6.0", 12.5, C["ink"], "bold")
    cv.text(1166, 736, "from the tag, installed by a person when they choose", 12, C["text"])
    # who writes to git
    top = 792
    cv.rect(40, top, 960, GH - top - 30, "#ffffff", rx=18, sw=0, shadow=True)
    cv.text(64, top + 34, "Who writes to git, step by step", 17, C["ink"], "bold")
    for col, x in (("Skill", 64), ("Its commit", 290), ("Pushed", 760)):
        cv.text(x, top + 66, col.upper(), 11, C["muted"], "bold")
    y = top + 84
    for skill, commit, push in GIT_WRITERS:
        cv.path(f"M64,{y - 6} H976", C["line"], sw=1)
        if skill.startswith("/"):
            ai_chip(cv, 64, y, skill, size=11.5, h=24)
        else:
            avatar(cv, 76, y + 12, "ENG", r=11)
            cv.text(94, y + 16.5, "a fork (a task)", 12, C["eng"], "bold")
        cv.text(290, y + 16.5, commit, 11.5, C["ink"], family=MONO)
        cv.text(760, y + 16.5, push, 12, C["text"])
        y += 42
    # the rules
    x0, w = 1024, GW - 40 - 1024
    cv.rect(x0, top, w, GH - top - 30, "#ffffff", rx=18, sw=0, shadow=True)
    cv.text(x0 + 24, top + 34, "The rules", 17, C["ink"], "bold")
    y = top + 64
    for i, rule in enumerate(GIT_RULES, 1):
        lines = wrap(rule, w - 74, 12.5)
        cv.badge(x0 + 36, y - 4, i, "#495057", r=10, size=10.5)
        y += cv.text(x0 + 54, y, lines, 12.5, C["text"], lh=16) + 8
    return svg_document(GW, GH, "Git: how one story moves through the repository", cv.items)


# ================================================================ 2. the factory inside

FW = 1560
FX0, FX1 = 40, 1520
FAC_IN_TOP, FAC_IN_H = 156, 150  # the inputs row
FAC_SESSION_TOP = FAC_IN_TOP + FAC_IN_H + 42  # the orchestrating session's bar
FAC_SESSION_H = 120
GANTT_H, STORY_H, EPIC_H = 412, 540, 436
GANTT_TOP = FAC_SESSION_TOP + FAC_SESSION_H + 40
STORY_TOP = GANTT_TOP + GANTT_H + 32
EPIC_TOP = STORY_TOP + STORY_H + 32
FAC_KEY_Y = EPIC_TOP + EPIC_H + 30
FH = FAC_KEY_Y + 116
# The clickable areas of the diagram, for the HTML page: x, y, width, height, what it is
FX_PANEL_BOXES = [
    (
        FX0,
        FAC_IN_TOP,
        FX1 - FX0,
        FAC_IN_H,
        "The inputs: the story, its test plan, the project artifacts, the factory rules, the bugs",
    ),
    (
        FX0,
        FAC_SESSION_TOP,
        FX1 - FX0,
        FAC_SESSION_H,
        "The orchestrating session: /ship-phase vA.B, station 6",
    ),
    (FX0, GANTT_TOP, FX1 - FX0, GANTT_H, "1 · Waves: story v0.6's tasks on the run's own time line"),
    (FX0, STORY_TOP, FX1 - FX0, STORY_H, "2 · One task in detail: PRAX-022, from its fork to main"),
    (FX0, EPIC_TOP, FX1 - FX0, EPIC_H, "3 · The whole story: deploy, acceptance, story review, release"),
]

FAC_INPUTS = [  # icon, title, note, its station, its gate (label, status, text), colour, document, status
    (
        "map",
        "The story",
        "a phase of ROADMAP.md: its Goal, Tasks, DoD and Tests, written in full",
        4,
        ("G4", "part", "partly · v4.4"),
        STATION_COLOR[4],
        "ROADMAP.md § vA.B",
        ("done", "built"),
    ),
    (
        "checklist",
        "The test plan",
        "each DoD item mapped to an autotest or to a manual check",
        5,
        ("G5", "plan", "v8.3"),
        STATION_COLOR[5],
        "vA.B-testing.md § Test plan",
        ("done", "built"),
    ),
    (
        "spec",
        "Project artifacts",
        "ARCHITECTURE.md, CONTRACTS.md, ACCESS.md, UX.md, TESTING.md and the rest",
        "1–3",
        None,
        C["gate"],
        "specification/",
        ("done", "built"),
    ),
    (
        "decision",
        "Factory rules",
        "config.yaml and guide.md: the gates, the forks, the review checklist",
        None,
        None,
        C["ai"],
        ".claude/pipeline/",
        ("done", "built"),
    ),
    (
        "kanban",
        "The backlog's bugs",
        "the bugs of the release in use: each open bug becomes a task of the next story",
        None,
        None,
        C["jira"],
        "vA.B-bugs.md",
        ("part", "partly"),
    ),
]

# Story v0.6's run (run-20261208-174852), in minutes from its start. The skills of /ship-phase:
GANTT_STEPS = [
    ("s", 0.1, 4.3, ""),
    ("s", 4.4, 10.4, ""),
    ("s", 10.4, 11.3, ""),
    ("x", 11.3, 96.7, "/execute-issues: 3 tasks in 2 waves"),
    ("trial", 96.7, 108.5, ""),
    ("audit", 108.5, 116.9, "audit"),
    ("er", 118.7, 171.4, "6 · /review-and-fix-issues: 18 found"),
    ("er", 187.4, 189.0, ""),
    ("er", 196.2, 197.8, ""),
    ("rel", 229.6, 232.0, ""),
]
# The tasks: (task, size and area, wave, [(stage, start, end)], the times of its commits)
GANTT = [
    ("PRAX-021", "L · server", 1, [("f", 15.7, 38.7), ("g", 38.7, 43.7), ("m", 43.8, 48.8)], [43.8]),
    (
        "PRAX-022",
        "M · web",
        1,
        [("f", 15.7, 22.4), ("g", 22.4, 26.2), ("sec", 26.3, 31.4), ("wait", 31.5, 48.8), ("m", 48.8, 53.1)],
        [26.3, 31.5],
    ),
    ("PRAX-023", "L · web", 2, [("f", 53.6, 86.8), ("g", 86.8, 91.1), ("m", 91.3, 96.7)], [91.3]),
]
GANTT_MERGES = [48.8, 53.1, 96.7]
GANTT_FIXES = [130.5, 140.6, 146.2, 171.1, 188.0, 196.8]  # the story review's fix commits on main
GANTT_MARKS = [(53.2, "wave 1 on main"), (96.7, "wave 2 on main"), (230.8, "v0.6.0 tagged")]
STAGE = {  # fill, stroke, label colour, label
    "s": (C["ai_fill"], C["ai"], C["ai"], None),
    "x": (C["ai_dark"], C["ai_dark"], "#ffffff", None),
    "trial": (C["po_fill"], STATION_COLOR[8], STATION_COLOR[8], None),
    "audit": (C["ai_epic"], C["ai_epic"], "#ffffff", None),
    "er": (C["ai_epic"], C["ai_epic"], "#ffffff", None),
    "rel": (C["release"], C["release"], "#ffffff", None),
    "f": (C["ai_fill"], C["ai_light"], None, None),
    "g": (C["check"], C["check"], "#ffffff", "gates"),
    "sec": ("#fff5f5", C["red"], C["red"], "amended"),
    "wait": ("#ffffff", C["faint"], None, None),
    "m": (C["gate"], C["gate"], "#ffffff", "pick"),
}
GANTT_KEY = [
    ("f", "a fork works on the task"),
    ("g", "gates: ruff, pytest"),
    ("sec", "security review → amended"),
    ("wait", "waits for its pick"),
    ("m", "picked onto main, gates again"),
    ("trial", "8 · the acceptance's manual checks, held for a person"),
    ("er", "8 · test audit; 6 · story review, fixes"),
]
GX0, GX1, GUNITS = 250, 1494, 240

# One task in detail, the factory's steps for it: style, kicker, title, text, icon or roles, gate, status
TASK_BOXES = [
    (
        "ai",
        "FORK",
        "Forked session",
        "the session's full context, in its own git worktree from main: the task, its planned tests, "
        "the code",
        "robot",
        None,
        ("done", "built"),
    ),
    (
        "ai",
        "STEP 2",
        "Code and autotest generation",
        "the code, the autotests the test plan gives the task, its documents; one commit: PRAX-022",
        "code",
        None,
        ("done", "built"),
    ),
    (
        "check",
        "STEP 3",
        "Validation, autotests, fixes",
        "ruff and pytest in the worktree, 911 passed; a plugin's security review; each failure fixed",
        "checklist",
        None,
        ("done", "built"),
    ),
    (
        "plan",
        "STEP 4",
        "Automated review & fixes",
        "a fresh AI reviewer: the criteria, the design, security, the tests; each finding fixed in the fork",
        "magnifier",
        None,
        ("plan", "v5.3"),
    ),
    (
        "eng",
        "STEP 5",
        "Manual Validation",
        "an engineer checks the task by its validation plan, the test plan's manual checks; today at 8",
        ("ENG",),
        ("G6", "plan", "v8.3"),
        ("part", "partly · at 8"),
    ),
    (
        "merge",
        "ONTO MAIN",
        "Picked onto main",
        "cherry-picked one task at a time; the gates run again; issue #22 closed",
        "git",
        None,
        ("done", "built"),
    ),
]
TASK_BW, TASK_GAP = 212, 32
TASK_X = [64 + i * (TASK_BW + TASK_GAP) for i in range(len(TASK_BOXES))]
TASK_MID = [x + TASK_BW / 2 for x in TASK_X]
SUB_AGENTS = ["code agent", "test agent", "docs agent"]
TASK_GITHUB = [(0, "issue #22: open"), (5, "issue #22: closed")]
TASK_DOCS = [
    (0, "vA.B-issues.md · testing.md"),
    (1, "code · autotests · docs"),
    (2, "commit 3a3f960 · 911 passed"),
    (4, "testing.md § Owner trial"),
    (5, "execution-report.md"),
]
TASK_LOG = [
    (0, "issue.start"),
    (1, "issue.implement.end · issue.commit"),
    (2, "issue.validate.end"),
    (5, "issue.merged"),
]

# The whole story, in the order of a run today: 7, 8, the story review of 6, 9, 10
STORY_STATIONS = [
    {
        "n": 7,
        "kicker": "STATION 7",
        "title": "Deploy & Test",
        "text": "Dev from the working copy, by hand: uv run praxora at 9a9e99e, the build after the last "
        "wave",
        "roles": ("ENG", "QE"),
        "skills": [("Deploy agent", "plan", "from v7.1")],
        "gate": ("G7", "plan", "v8.3"),
        "status": ("part", "partly · by hand"),
    },
    {
        "n": 8,
        "kicker": "STATION 8",
        "title": "Acceptance",
        "text": "the manual checks of every task, 1–7 confirmed; the tests audited, 8 min; the QE reads the "
        "testing report against TESTING.md",
        "roles": ("QE",),
        "skills": [("/owner-trial", "done", None), ("/test-audit", "done", None)],
        "gate": ("G8", "part", "partly · v8.3"),
        "status": ("done", "built"),
    },
    {
        "n": 6,
        "kicker": "STATION 6 · STEP 6",
        "title": "Story review & fixes",
        "text": "18 findings: 2 HIGH and 7 MEDIUM fixed, each a commit with its regression test; "
        "9 LOW ranked, 8 of them deferred",
        "roles": ("SA",),
        "skills": [("/review-and-fix-issues", "done", None)],
        "gate": None,
        "status": ("done", "built"),
    },
    {
        "n": 9,
        "kicker": "STATION 9",
        "title": "Release",
        "text": "every gate on the release commit; RELEASE.txt, the tag v0.6.0, pushed",
        "roles": ("PO", "ENG"),
        "skills": [("/release-version", "done", None)],
        "gate": ("G9", "part", "partly · v4.3"),
        "status": ("done", "built"),
    },
    {
        "n": 10,
        "kicker": "STATION 10 · THE LAST STEP",
        "title": "Production deploy",
        "text": "Stable installed by hand from the tag: uv tool install --force …@v0.6.0",
        "roles": ("PO", "ENG"),
        "skills": [("Deploy agent", "plan", "from v7.2")],
        "gate": ("G10", "plan", "v7.2"),
        "status": ("part", "partly · by hand"),
    },
]
STORY_BW, STORY_GAP = 264, 28
STORY_X = [64 + i * (STORY_BW + STORY_GAP) for i in range(len(STORY_STATIONS))]
STORY_MID = [x + STORY_BW / 2 for x in STORY_X]
STORY_DOCS = [
    (1, "testing.md § Owner trial · § Audit"),
    (2, "vA.B-code-review.md · fix commits"),
    (3, "RELEASE.txt · tag v0.6.0"),
]

BOX_STYLE = {  # fill, stroke, title, text, kicker
    "ai": (C["ai_fill"], C["ai"], C["ink"], C["text"], C["ai"]),
    "check": (C["check_fill"], C["check"], C["ink"], C["text"], C["check"]),
    "plan": ("#ffffff", C["ai_dark"], C["ink"], C["text"], C["ai_dark"]),
    "eng": (C["eng_fill"], C["eng"], C["ink"], C["text"], C["eng"]),
    "merge": ("#ffffff", C["gate"], C["ink"], C["text"], C["gate"]),
}


def fx_box(cv, x, y, w, h, style, kicker, title, body, name=None, gate=None, status=None):
    """A step's box: its kicker, title and text, an icon or the roles that act, its gate; dashed when it is
    not built yet."""
    fill, stroke, tcolor, bcolor, kcolor = BOX_STYLE[style]
    dashed = bool(status) and status[0] in NOT_YET
    cv.rect(x, y, w, h, fill, stroke, rx=12, sw=1.6, shadow=not dashed, dash="6 4" if dashed else None)
    cv.text(x + 12, y + 22, kicker, 10.5, kcolor, "bold")
    if isinstance(name, tuple):  # the roles that act here
        for k, role in enumerate(reversed(name)):
            avatar(cv, x + w - 22 - k * 31, y + 26, role, r=14)
        right = 14 + 31 * len(name)
    else:
        icon(cv, name, x + w - 20, y + 24, kcolor, scale=0.45, width=3.8)
        right = 36
    lines = wrap(title, w - 12 - right, 14, True)
    cv.text(x + 12, y + 44, lines, 14, tcolor, "bold", lh=17)
    cv.text(x + 12, y + 64 + 17 * (len(lines) - 1), wrap(body, w - 24, 12), 12, bcolor, lh=15)
    if gate:
        gw = gate_pill(cv, x + 12, y + h - 32, gate[0], size=11, h=22)
        status_tag(cv, x + 12 + gw + 6, y + h - 31, gate[1], text=gate[2])
    if status:
        status_tag(cv, x + w - 8, y - 10, status[0], right=True, text=status[1])


def fx_station(cv, x, y, w, h, st):
    """A station around the factory: its number, title and text, the roles that act, the skills that run it
    (built, or planned with their version) and its gate."""
    color = STATION_COLOR[st["n"]]
    dashed = st["status"][0] in NOT_YET
    cv.rect(x, y, w, h, "#ffffff", color, rx=12, sw=1.6, shadow=not dashed, dash="6 4" if dashed else None)
    cv.rect(x + 1, y + 1, w - 2, 6, color, rx=3, sw=0)
    cv.text(x + 12, y + 26, st["kicker"], 10.5, color, "bold")
    roles = st["roles"]
    for k, role in enumerate(reversed(roles)):
        avatar(cv, x + w - 22 - k * 31, y + 30, role, r=14)
    lines = wrap(st["title"], w - 26 - 31 * len(roles), 14, True)
    cv.text(x + 12, y + 48, lines, 14, C["ink"], "bold", lh=17)
    cv.text(x + 12, y + 70 + 17 * (len(lines) - 1), wrap(st["text"], w - 24, 12), 12, C["text"], lh=15)
    sx = x + 12
    for label, status, note in st["skills"]:
        sx += skill_chip(cv, sx, y + h - 68, label, status, h=24, size=11) + 6
        if note:
            sx += status_tag(cv, sx, y + h - 66, "plan", text=note) + 6
    if st["gate"]:
        label, gst, gtext = st["gate"]
        gw = gate_pill(cv, x + 12, y + h - 34, label, size=11, h=22)
        status_tag(cv, x + 12 + gw + 6, y + h - 33, gst, text=gtext)
    status_tag(cv, x + w - 8, y - 10, st["status"][0], right=True, text=st["status"][1])


def card(cv, top, h, n, title, status=None):
    cv.rect(FX0, top, FX1 - FX0, h, "#ffffff", rx=16, sw=0, shadow=True)
    cv.badge(66, top + 28, n, C["ai_dark"], r=13, size=13)
    cv.text(88, top + 33, title, 16, C["ink"], "bold")
    if status:
        status_tag(cv, FX1 - 16, top - 10, status[0], right=True, text=status[1], size=11.5, h=22)


def fx_inputs(cv):
    """What the factory takes in, each card with the station that writes it and that station's gate."""
    n, top, ch = len(FAC_INPUTS), FAC_IN_TOP, FAC_IN_H
    w = (FX1 - FX0 - (n - 1) * 16) // n
    for i, (name, title, note, at, gate, color, doc, status) in enumerate(FAC_INPUTS):
        x = FX0 + i * (w + 16)
        cv.rect(x, top, w, ch, "#ffffff", rx=14, sw=0, shadow=True)
        cv.rect(x, top, w, 6, color, rx=3, sw=0)
        icon(cv, name, x + 28, top + 36, color, scale=0.6, width=3.4)
        cv.text(x + 54, top + 41, title, 14, C["ink"], "bold")
        if isinstance(at, int):
            cv.badge(x + w - 26, top + 36, at, STATION_COLOR[at], r=12, size=12)
        elif at:
            cw = chip_width(at, 11)
            cv.chip(x + w - 14 - cw, top + 25, at, C["gate"], "#ffffff", size=11, h=22)
        cv.text(x + 16, top + 66, wrap(note, w - 32, 12), 12, C["muted"], lh=15)
        if gate:
            gw = gate_pill(cv, x + 16, top + ch - 64, gate[0], size=11, h=22)
            status_tag(cv, x + 16 + gw + 6, top + ch - 63, gate[1], text=gate[2])
        doc_chip(cv, x + 16, top + ch - 34, doc, h=24, size=11, centre=False)
        status_tag(cv, x + w - 10, top - 10, status[0], right=True, text=status[1])
        cv.path(f"M{x + w / 2},{top + ch + 2} V{top + ch + 20}", C["faint"], sw=2)
    cv.path(f"M{FX0 + w / 2},{top + ch + 20} H{FX0 + (n - 1) * (w + 16) + w / 2}", C["faint"], sw=2)
    cv.path(f"M{(FX0 + FX1) / 2},{top + ch + 20} V{top + ch + 38}", C["faint"], "m-slate", sw=2)


def fx_session(cv, oy):
    """The orchestrating session, station 6, with the factory's six steps."""
    cv.rect(FX0, oy, FX1 - FX0, FAC_SESSION_H, "url(#fac)", rx=16, sw=0, shadow=True)
    cv.circle(80, oy + 38, 22, "#ffffff")
    icon(cv, "robot", 80, oy + 40, C["ai_dark"], scale=0.66, width=3.4)
    cv.badge(100, oy + 18, 6, C["ai_epic"], r=11, size=11)
    title = "The orchestrating session: /ship-phase vA.B runs /execute-issues"
    cv.text(120, oy + 32, title, 17, "#ffffff", "bold")
    cv.text(
        120,
        oy + 54,
        wrap(
            "orders the tasks into waves by the issues file's dependency table  ·  forks one session per "
            "task, each in its own git worktree, at most three at once  ·  picks them onto main one at a "
            "time and runs the gates again  ·  closes the GitHub issues  ·  logs every event",
            FX1 - 40 - 120,
            12,
        ),
        12,
        C["ai_soft"],
        lh=16,
    )
    x, y, h = 120, oy + FAC_SESSION_H - 36, 24
    for i, tile in enumerate(FAC_TILES):
        title, status = tile[1], tile[4]
        label = f"{i + 1} · {title}"
        w = text_width(label, 11.5, True) + 36
        dash = ' stroke-dasharray="5 4"' if status in NOT_YET else ""
        cv.add(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h / 2}" fill="#ffffff" fill-opacity="0.1" '
            f'stroke="#ffffff" stroke-opacity="0.55" stroke-width="1.2"{dash}/>'
        )
        cv.text(x + 12, y + h / 2 + 4.2, label, 11.5, "#ffffff", "bold")
        status_mark(cv, x + w - 13, y + h / 2, status, STATUS[status][1], r=7)
        x += w
        if i < len(FAC_TILES) - 1:
            cv.path(f"M{x + 6},{y + h / 2 - 5} l5,5 l-5,5", C["ai_soft"], sw=1.8)
            x += 18
    status_tag(cv, FX1 - 16, oy - 10, "done", right=True, text="built", size=11.5, h=22)
    cv.path(f"M{(FX0 + FX1) / 2},{oy + FAC_SESSION_H + 2} V{GANTT_TOP - 4}", C["text"], "m-ink", sw=2.4)


def factory_svg():
    cv = Canvas()
    cv.rect(0, 0, FW, FH, "url(#bg)", rx=0, sw=0)
    cv.text(40, 50, "Inside Praxora's factory: story v0.6 as it ran", 30, C["ink"], "bold")
    cv.text(
        40,
        78,
        [
            "Station 6, /ship-phase vA.B: the tasks in waves, a fork for each, the gates and the pick onto "
            "main; around it, 7 Deploy & Test, 8 Acceptance, 9 Release",
            "and 10 Production deploy. The time line is the real run; the four roles are in their colours, "
            "and one person holds all four today (D-004).",
        ],
        14.5,
        C["muted"],
        lh=19,
    )
    cv.text(
        40,
        FAC_IN_TOP - 22,
        "IN: THE STORY AND ITS TEST PLAN, THE PROJECT ARTIFACTS, THE FACTORY RULES, THE BACKLOG'S BUGS",
        12,
        C["muted"],
        "bold",
    )
    fx_inputs(cv)
    fx_session(cv, FAC_SESSION_TOP)
    gantt(cv, GANTT_TOP)
    story_detail(cv, STORY_TOP)
    story_around(cv, EPIC_TOP)
    factory_key(cv, FAC_KEY_Y)
    return svg_document(FW, FH, "Inside Praxora's factory: story v0.6 as it ran", cv.items)


def gx(t):
    return GX0 + t * (GX1 - GX0) / GUNITS


def segment(cv, kind, t1, t2, y, h=22, label=None):
    fill, stroke, tc, default = STAGE[kind]
    label = label or default
    x1, x2 = gx(t1) + 0.6, gx(t2) - 0.6
    if kind == "wait":
        cv.path(f"M{x1},{y + h / 2} H{x2}", C["faint"], dash="4 3", sw=1.6)
        return
    cv.rect(x1, y, x2 - x1, h, fill, stroke, rx=4, sw=1.2)
    if kind == "f":
        cv.rect(x1 + 4, y + h / 2 - 1.8, max(3, x2 - x1 - 8), 3.6, C["ai_light"], rx=1.8, sw=0)
    elif label and x2 - x1 >= len(label) * 10.5 * 0.6 + 6:
        cv.text((x1 + x2) / 2, y + h / 2 + 3.8, label, 10.5, tc, "bold", anchor="middle")


def lane_label(cv, y, h, label, color, fill):
    cv.rect(64, y, 72, h, fill, color, rx=8, sw=1.2)
    cv.text(100, y + h / 2 + 4, label, 11, color, "bold", anchor="middle")


def gantt(cv, top):
    card(cv, top, GANTT_H, 1, "Waves: story v0.6's tasks on the run's own time line", ("done", "built"))
    cv.text(
        88,
        top + 55,
        "run-20261208-174852, in minutes from its start. Each task runs in a fork of its own; the tasks are "
        "picked onto main one at a time, and a wave starts when the one before it is on main. Working time "
        "only.",
        12.5,
        C["muted"],
    )
    x, ky = 88, top + 70
    for kind, label in GANTT_KEY:
        width = 30 + text_width(label, 11.5) + 18
        if x + width > FX1 - 20:  # the key wraps onto a second row
            x, ky = 88, ky + 22
        fill, stroke, _, _ = STAGE[kind]
        if kind == "wait":
            cv.path(f"M{x},{ky + 7} h24", C["faint"], dash="4 3", sw=1.6)
        else:
            cv.rect(x, ky, 24, 14, fill, stroke, rx=3, sw=1.2)
        if kind == "f":
            cv.rect(x + 3, ky + 5.4, 18, 3.2, C["ai_light"], rx=1, sw=0)
        cv.text(x + 30, ky + 11.5, label, 11.5, C["text"])
        x += width
    lanes_top = ky + 54
    # the skills of /ship-phase
    y = lanes_top
    lane_label(cv, y, 22, "STEPS", C["ai"], C["ai_fill"])
    cv.text(146, y + 15.5, "/ship-phase 0.6", 12, C["ink"], "bold")
    for kind, t1, t2, label in GANTT_STEPS:
        segment(cv, kind, t1, t2, y, label=label)
    pause_mark(cv, gx(100.5), y + 5, STATION_COLOR[8])
    cv.text(gx(0), y + 38, "5 test plan · 6 tasks, upload", 10.5, C["muted"], "bold")
    cv.text(gx(97), y + 38, "8 acceptance: held for a person", 10.5, STATION_COLOR[8], "bold")
    cv.text(gx(186), y + 38, "6 · two more rounds", 10.5, C["muted"], "bold")
    cv.text(gx(232.5), y + 15.5, "9 release", 10.5, C["release"], "bold")
    # the tasks, grouped by wave
    y += 54
    groups, prev_wave = {}, None
    for label, sub, wave, segments, commits in GANTT:
        if prev_wave is not None and wave != prev_wave:
            y += 14
        groups.setdefault(wave, [y, y])[1] = y + 22
        cv.text(146, y + 11, label, 12, C["ink"], "bold")
        cv.text(146, y + 24, sub, 10.5, C["muted"])
        for kind, t1, t2 in segments:
            segment(cv, kind, t1, t2, y)
        for t in commits:
            cv.circle(gx(t), y + 11, 4, "#ffffff", C["gate"], sw=1.8)
        y += 32
        prev_wave = wave
    for wave, (g1, g2) in groups.items():
        lane_label(cv, g1, g2 - g1, f"WAVE {wave}", C["ai"], C["ai_fill"])
    # main: the picks, the story review's fixes and the tag
    ey = y + 16
    lane_label(cv, ey, 22, "MAIN", C["check"], C["check_fill"])
    cv.text(146, ey + 15.5, "main branch", 12, C["ink"], "bold")
    cv.path(f"M{gx(11.3)},{ey + 11} H{gx(230.8)}", C["check"], sw=3)
    for t in GANTT_MERGES:
        cv.circle(gx(t), ey + 11, 5.5, "#ffffff", C["check"], sw=2.2)
    for t in GANTT_FIXES:
        cv.circle(gx(t), ey + 11, 5, C["ai_epic"], "#ffffff", sw=1.5)
    tx = gx(230.8)
    cv.add(
        f'<path d="M{tx},{ey + 2} l9,9 l-9,9 l-9,-9 z" fill="{C["release"]}" stroke="#ffffff" '
        'stroke-width="1.5"/>'
    )
    cv.text(gx(150), ey + 36, "the story review's fix commits", 10.5, C["ai_epic"], "bold", anchor="middle")
    for t, label in GANTT_MARKS:
        cv.add(
            f'<line x1="{gx(t)}" y1="{lanes_top - 4}" x2="{gx(t)}" y2="{ey + 26}" stroke="{C["faint"]}" '
            f'stroke-width="1.2" stroke-dasharray="4 4"/>'
        )
        anchor = "end" if t > 200 else "start"
        cv.text(gx(t) + (-4 if t > 200 else 4), lanes_top - 8, label, 10.5, C["muted"], "bold", anchor=anchor)
    ay = ey + 50
    cv.path(f"M{GX0},{ay} H{GX1}", C["faint"], "m-slate", sw=1.6)
    for t in range(0, 241, 30):
        cv.path(f"M{gx(t)},{ay - 4} V{ay + 4}", C["faint"], sw=1.4)
        cv.text(gx(t), ay + 17, f"{t}" if t else "0 min", 10.5, C["muted"], anchor="middle")


def story_detail(cv, top):
    card(cv, top, STORY_H, 2, "One task, in detail: PRAX-022, from its fork to main", ("part", "partly"))
    bh = 150
    by = top + 124
    pc = by + bh / 2
    # whom a blocked fork asks
    t1, t2 = "A fork with a question stops; the", "answers; the answer is a decision record"
    pw = role_pill_width(ROLES["ENG"][0], 11, 22)
    w1 = text_width(t1, 12.5, True) * 0.94  # the estimate runs a little wide for bold text
    ew = 24 + w1 + 8 + pw + 8 + text_width(t2, 12.5) + 12
    ex, ey = FX1 - 24 - ew, top + 52
    cv.rect(ex, ey, ew, 40, C["eng_fill"], C["eng"], rx=12, sw=1.6)
    cv.text(ex + 12, ey + 25, t1, 12.5, C["text"], "bold")
    px = ex + 12 + w1 + 8
    px += role_pill(cv, px, ey + 9, "ENG", size=11, h=22) + 8
    cv.text(px, ey + 25, t2, 12.5, C["text"])
    cv.path(
        f"M{ex - 2},{ey + 20} H{TASK_MID[0]} V{by - 14}",
        C["eng"],
        "m-ENG",
        dash="6 4",
        sw=1.8,
        marker_start="m-ENG",
    )
    cv.text(TASK_MID[0] + 14, ey + 14, "question / answer, through the orchestrator", 11, C["eng"], "bold")
    # the steps for one task, from its fork to main
    for i, (x, box) in enumerate(zip(TASK_X, TASK_BOXES, strict=True)):
        fx_box(cv, x, by, TASK_BW, bh, *box)
        if i:
            cv.path(f"M{TASK_X[i - 1] + TASK_BW},{pc} H{x - 3}", C["text"], "m-ink", sw=1.8)
    # the loops back into the fork's work (step 2)
    bottom = by + bh
    l1, l2 = bottom + 36, bottom + 70
    up1, up2 = TASK_MID[1] + 50, TASK_MID[1] - 40  # where L1 and L2 come back into the work
    loop = {"stroke": C["loop"], "dash": "7 4", "sw": 2}
    cv.path(f"M{TASK_MID[2]},{bottom} V{l1} H{up1} V{bottom + 5}", marker="m-loop", **loop)
    label = "L1 · a red check → fixed in the fork, at most two attempts"
    loop_chip(cv, up2 + 18, l1 - 12, label, "done")
    cv.path(f"M{TASK_MID[3]},{bottom} V{l2}", **loop)
    cv.path(f"M{TASK_MID[4]},{bottom} V{l2} H{up2} V{bottom + 5}", marker="m-loop", **loop)
    label = "L2 · a finding or a failed manual check → rework in the fork"
    loop_chip(cv, (TASK_MID[3] + TASK_MID[4]) / 2 - (chip_width(label, 12) + 16) / 2, l2 - 12, label, "plan")
    # the target's task agents inside a task, as its sub-tasks: v8.4; today one fork does a task's whole work
    sy, sx = bottom + 98, TASK_X[1]
    head = "THE TARGET'S SUB-AGENTS INSIDE A TASK"
    widths = [text_width(name, 10.5, True) + 16 for name in SUB_AGENTS]
    sw = 12 + text_width(head, 10.5, True) + 10 + sum(w + 6 for w in widths) + tag_width("plan", "v8.4") + 14
    cv.rect(sx, sy, sw, 32, "#f8f9fa", "#adb5bd", rx=10, sw=1.2, dash="5 4")
    cv.text(sx + 12, sy + 20.5, head, 10.5, C["muted"], "bold")
    ax = sx + 12 + text_width(head, 10.5, True) + 10
    for name, cw in zip(SUB_AGENTS, widths, strict=True):
        cv.rect(ax, sy + 6, cw, 20, "#ffffff", "#adb5bd", rx=7, sw=1.1, dash="4 3")
        cv.text(ax + cw / 2, sy + 20, name, 10.5, C["muted"], "bold", anchor="middle")
        ax += cw + 6
    status_tag(cv, sx + sw - 8, sy + 6, "plan", "v8.4", right=True)
    cv.text(sx + sw + 14, sy + 20.5, "today one fork does a task's whole work", 12, C["muted"])
    # the documents, GitHub and the log under the steps
    dy, jy, ly = sy + 50, sy + 86, sy + 120
    cv.text(64, dy + 16, "DOCS", 10.5, C["ink"], "bold")
    for k, label in TASK_DOCS:
        doc_chip(cv, TASK_MID[k], dy, label, h=24, size=11)
    cv.text(64, jy + 15, "GITHUB", 10.5, C["jira"], "bold")
    cv.text(64, ly + 14, "LOG", 10.5, C["muted"], "bold")
    for k, label in TASK_GITHUB:
        cx = TASK_MID[k]
        cv.chip(cx - chip_width(label, 11) / 2, jy, label, C["jira"], C["jira_fill"], size=11, h=22)
    for k, label in TASK_LOG:
        cx = TASK_MID[k]
        w = len(label) * 10.5 * 0.61 + 16
        cv.rect(cx - w / 2, ly, w, 20, C["code_bg"], rx=5, sw=0)
        cv.text(cx, ly + 14, label, 10.5, C["code_head"], anchor="middle", family=MONO)


def story_around(cv, top):
    card(cv, top, EPIC_H, 3, "The whole story: deploy, acceptance, story review, release", ("part", "partly"))
    cv.text(
        88,
        top + 55,
        "In the order of a run today: the acceptance comes before the story review, so that the build is "
        "tried as soon as its last wave is on main. From v8.1 the story review comes first.",
        12.5,
        C["muted"],
    )
    by, bh = top + 124, 210
    pc = by + bh / 2
    for i, (x, st) in enumerate(zip(STORY_X, STORY_STATIONS, strict=True)):
        fx_station(cv, x, by, STORY_BW, bh, st)
        if i:
            cv.path(f"M{STORY_X[i - 1] + STORY_BW},{pc} H{x - 3}", C["text"], "m-ink", sw=1.8)
    # L4 at the acceptance and L3 at the story review: each loop goes back into its station
    loops = ((1, "L4 · failed check → fix at once", "done"), (2, "L3 · finding → fix", "done"))
    for k, label, status in loops:
        mid = STORY_MID[k]
        ly = top + 84
        cv.path(f"M{mid + 50},{by} V{ly + 12} H{mid - 50} V{by - 4}", C["loop"], "m-loop", dash="7 4", sw=2)
        loop_chip(cv, mid - (chip_width(label, 12) + 16) / 2, ly, label, status)
    # L5: what the deploy and the acceptance find goes to the backlog
    bottom = by + bh
    l5 = bottom + 30
    label = "L5 · bugs, new features, new stories → the backlog"
    lw = chip_width(label, 12) + 16
    cv.path(f"M{STORY_MID[0]},{bottom} V{l5}", C["loop"], dash="7 4", sw=2)
    cv.path(f"M{STORY_MID[1]},{bottom} V{l5} H{64 + lw}", C["loop"], dash="7 4", sw=2)
    loop_chip(cv, 64, l5 - 12, label, "part")
    dy = l5 + 30
    cv.text(64, dy + 16, "DOCS", 10.5, C["ink"], "bold")
    for k, label in STORY_DOCS:
        doc_chip(cv, STORY_MID[k], dy, label, h=24, size=11)


def factory_key(cv, y):
    x = 40
    cv.text(x, y + 16, "Key", 13, C["ink"], "bold")
    x += 40
    for role in TARGET_ROLES:
        x += role_pill(cv, x, y, role) + 6
    label = "the four roles; one person holds all four today (D-004)"
    cv.text(x + 6, y + 16.5, label, 12.5, C["text"])
    x += 6 + text_width(label, 12.5) + 22
    x += ai_chip(cv, x, y, "/skill") + 8
    cv.text(x, y + 16.5, "a skill, an AI session", 12.5, C["text"])
    y2 = y + 36
    x = 80
    x += gate_pill(cv, x, y2, "G6", size=12) + 8
    cv.text(x, y2 + 16.5, "a quality gate", 12.5, C["text"])
    x += text_width("a quality gate", 12.5) + 22
    x += cv.chip(x, y2, "L1", C["loop"], C["loop_fill"], size=12, h=24) + 8
    cv.text(x, y2 + 16.5, "a feedback loop", 12.5, C["text"])
    x += text_width("a feedback loop", 12.5) + 22
    x += doc_chip(cv, x, y2, "file.md", h=24, size=11, centre=False) + 8
    cv.text(x, y2 + 16.5, "a document", 12.5, C["text"])
    x += text_width("a document", 12.5) + 22
    cv.rect(x, y2 + 1, 34, 22, "#f8f9fa", "#adb5bd", rx=6, sw=1.3, dash="5 4")
    cv.text(x + 42, y2 + 16.5, "dashed: not built yet", 12.5, C["text"])
    x += 42 + text_width("dashed: not built yet", 12.5) + 22
    cv.rect(x, y2 + 1, 34, 22, "#ffffff", STATION_COLOR[8], rx=6, sw=1.6)
    cv.rect(x + 1, y2 + 2, 32, 4, STATION_COLOR[8], rx=2, sw=0)
    cv.text(x + 42, y2 + 16.5, "a station, in its colour", 12.5, C["text"])
    status_key(cv, 80, y + 72)


# ================================================================ 3. the process

PW = 1560
LANES = [  # x, width, background, title, subtitle
    (20, 290, "#fff9f2", "ROLES", "the role that acts, and its gate"),
    (325, 440, "#f4f6fe", "THE RUN", "the steps of /ship-phase"),
    (780, 330, "#f6f7f9", "DOCUMENTS AND GIT", "what each step writes"),
    (1125, 240, "#eef4ff", "GITHUB", "the tasks, as issues and labels"),
    (1380, 160, "#f1f3f5", "EVENT LOG", "what each step appends"),
]
ROLE_X, ROLE_W = 34, 262  # a role's box
STEP_X, STEP_W = 365, 380
STEP_CX = STEP_X + STEP_W // 2
DOC_X, DOC_W = 800, 290
BUS_X = 772
JIRA_X, JIRA_W = 1137, 216
LOG_X, LOG_W = 1392, 136
LOOP_COL, SKIP_X, SIDE_X = 345, 755, 316
PAD, VGAP = 12, 36
DIA_W, DIA_H = 290, 70
LANES_TOP, TOP = 110, 186
LEGEND_H = 300

STEP_STYLE = {
    "step": (C["ai_fill"], C["ai"], None),
    "check": (C["full_fill"], C["full"], None),
    "release": (C["rel_fill"], C["release"], None),
    "note": ("#ffffff", C["ai"], None),
    "monitor": (C["mon_fill"], C["operate"], None),
    "decision": ("#f8f9fa", C["gate"], None),
}
P_LEVELS = {  # the level of a station's step: its chip and colour, as in the flow
    "plan": ("LEVEL 2 · PLANNING", STATION_COLOR[4]),
    "factory": ("LEVEL 3 · FACTORY", C["ai_dark"]),
    "deploy": ("LEVEL 4 · DEPLOY & TEST", C["operate"]),
}

# A row: its id, its status in Praxora, its level, the roles' box (roles: the roles that act; color: the role
# whose colour the box takes, else the first; gates: (label, status, text); dir: to, from or both; wait: what
# waits), the run's step (kind: step, check (only the full check runs it), release, note, monitor, decision;
# skills: (name, status, the version that brings it)), the documents (kind: doc, git, log (a file outside
# git), code; pending: not built yet), the GitHub boxes and the event-log lines (log_pending: not built yet).
# "diamond" adds a decision after the row. A row not built yet is drawn with a dashed outline, never faded.
P_PRE = [
    {
        "id": "0",
        "status": ("done", "built"),
        "roles": {
            "roles": ["PO"],
            "text": "Types /ship-phase with a story, an epic or a range, and a preset; logs gh in when it is "
            "missing.",
            "dir": "to",
        },
        "step": {
            "kind": "step",
            "title": "0 · Intake",
            "skills": [("/ship-phase", "done", None)],
            "body": "Adds the earlier stories not yet released, sorts the plan into roadmap order, skips the "
            "released ones; checks that the tree is clean and gh logged in; looks for an unfinished run.",
            "reads": "config.yaml (the preset), ROADMAP.md, the git tags, tracking/runs/",
        },
        "docs": [],
        "github": [{"title": "The remote", "note": "gh logged in, the repository reachable"}],
        "log": [],
    },
    {
        "id": "0-plan",
        "status": ("done", "built"),
        "roles": {
            "roles": ["PO"],
            "text": "Confirms the ordered stories, the preset and the checks of each story, and the pauses "
            "to expect; resumes an unfinished run or starts a new one.",
            "wait": "The run waits",
            "dir": "both",
        },
        "step": {
            "kind": "step",
            "title": "Run plan recorded, run log opened",
            "skills": [("/ship-phase", "done", None), ("/decision", "done", None)],
            "body": "The confirmed plan is a decision record, committed alone; the run's log starts with "
            "its estimate from the roadmap.",
            "reads": None,
        },
        "docs": [{"kind": "doc", "title": "decision log", "note": "the run's plan, as a record"}],
        "github": [],
        "log": ["run.start", "run.estimate"],
    },
]

P_EPIC = [
    {
        "id": "4",
        "key": "plan",
        "level": "plan",
        "status": ("part", "partly · by hand"),
        "roles": {
            "roles": ["PO", "QE"],
            "gates": [("G4 · Roadmap", "part", "partly · v4.4")],
            "text": "The PO writes the story's Goal, Tasks and DoD, the QE its Tests lines, before its epic "
            "starts; the decisions due at it are answered first.",
            "wait": "The story waits for them",
            "dir": "both",
        },
        "step": {
            "kind": "step",
            "title": "4 · The story, written in full",
            "skills": [
                ("/design-options", "plan", "from v0.19"),
                ("/spec-from-concept", "plan", "from v0.20"),
            ],
            "body": "Not a step of the run: the story is written in ROADMAP.md before its epic starts. "
            "/generate-issues holds the story while a decision due at it is open.",
            "reads": "ROADMAP.md, the decision log, the bug logs",
        },
        "docs": [
            {"kind": "doc", "title": "ROADMAP.md § vA.B", "note": "Goal, Tasks, DoD, Tests"},
            {"kind": "doc", "title": "decision log", "note": "the answers due at the story"},
        ],
        "github": [],
        "log": ["phase.start"],
    },
    {
        "id": "5",
        "level": "plan",
        "status": ("done", "built · the first step"),
        "roles": {
            "roles": ["QE"],
            "gates": [("G5 · Test plan", "plan", "v8.3")],
            "text": "Only when the story already has a test plan: replaces it or keeps it.",
            "dir": "both",
        },
        "step": {
            "kind": "step",
            "title": "5 · Test plan",
            "skills": [("/test-plan", "done", None)],
            "body": "Maps every DoD item and every Tests line of the story to an autotest (layer, file, "
            "name, fixtures) or to a numbered manual check: each task's validation plan.",
            "reads": "ROADMAP.md § vA.B, CONTRACTS.md, ACCESS.md, UX.md, TESTING.md, tests/",
        },
        "docs": [
            {
                "kind": "doc",
                "title": "vA.B-testing.md § Test plan",
                "note": "autotests, fixtures, manual checks",
            },
            {"kind": "git", "title": "git: docs: vA.B test plan", "note": None},
        ],
        "github": [],
        "log": ["step.start", "step.end"],
    },
    {
        "id": "6.1",
        "level": "factory",
        "status": ("done", "built"),
        "roles": {
            "roles": ["PO", "SA"],
            "text": "The PO answers each decision due at the story and settles a task the story leaves "
            "unclear; the SA answers a design question.",
            "wait": "The story waits for each answer",
            "dir": "both",
        },
        "step": {
            "kind": "step",
            "title": "6.1 · Tasks, then upload",
            "skills": [("/generate-issues", "done", None), ("/upload-issues", "done", None)],
            "body": "Splits the story into tasks grounded in the real code, with a dependency table and "
            "waves; each open bug becomes a task; /upload-issues makes each task a GitHub issue.",
            "reads": "ROADMAP.md § vA.B, VISION.md, the specification, the test plan, the code, the bug logs",
        },
        "docs": [
            {"kind": "doc", "title": "vA.B-issues.md", "note": "tasks, dependencies, waves"},
            {"kind": "doc", "title": "vA.B-github-report.md", "note": "each PRAX-### → its issue #N"},
        ],
        "github": [
            {"title": "Issues and labels", "note": "vA.B::phase, ::size, ::area; dependency comments"}
        ],
        "log": ["phase.decomposed", "issue.uploaded"],
    },
    {
        "id": "6.2",
        "level": "factory",
        "status": ("done", "built"),
        "roles": {
            "roles": ["ENG"],
            "text": "Answers a fork's question; after a failed task, goes on with the tasks that do not "
            "depend on it, or stops.",
            "wait": "A question holds its task",
            "dir": "both",
        },
        "step": {
            "kind": "step",
            "title": "6.2 · Code and autotests, validation and fixes",
            "skills": [("/execute-issues", "done", None)],
            "body": "Waves of tasks, at most three at once: a fork per task, in its own worktree, writes the "
            "code and its autotests; ruff and pytest in the fork, each failure fixed, two attempts (L1); "
            "picked onto main one at a time, the gates again.",
            "reads": "the tasks, the GitHub report, the specification, CLAUDE.md, guide.md",
        },
        "docs": [
            {"kind": "git", "title": "git: one commit per task", "note": "PRAX-###: title"},
            {"kind": "doc", "title": "vA.B-execution-report.md", "note": "written after the acceptance"},
        ],
        "github": [
            {"title": "Issue closed", "note": "once its task's commit is on main"},
            {"title": "Refs #N, left open", "note": "while a manual check of the task waits"},
        ],
        "log": ["wave.*", "issue.*", "tool.used"],
    },
    {
        "id": "6.4",
        "level": "factory",
        "status": ("plan", "v5.3"),
        "step": {
            "kind": "step",
            "title": "6.4 · Automated review & fixes",
            "skills": [("Independent reviewer", "plan", "from v5.3")],
            "body": "A fresh AI reviewer for each task checks its acceptance criteria, design, security and "
            "tests; each finding is fixed in the task's fork, and the validation runs again (L2).",
            "reads": "the task, its commit, the specification",
        },
        "docs": [],
        "github": [],
        "log": [],
    },
    {
        "id": "7",
        "level": "deploy",
        "status": ("part", "partly · Dev by hand"),
        "roles": {
            "roles": ["ENG", "QE"],
            "gates": [("G7 · Verified", "plan", "v8.3")],
            "text": "The ENG starts Dev from the working copy at the commit the acceptance names: uv run "
            "praxora. Tests in an environment from v8.6.",
            "dir": "both",
        },
        "step": {
            "kind": "step",
            "title": "7 · Deploy & Test",
            "skills": [("Deploy agent", "plan", "from v7.1")],
            "body": "Today by hand: Dev runs this repository's build. From v7.1 the deploy agent puts a "
            "green main into the dev environment; from v8.6 the tests in the environment and the deploy "
            "report.",
            "reads": "the commit named; from v7.1, the environments",
        },
        "docs": [
            {
                "kind": "doc",
                "title": "deploy report",
                "note": "v8.6: environment, version, tests, result",
                "pending": True,
            }
        ],
        "github": [],
        "log": ["deploy.*"],
        "log_pending": True,
    },
    {
        "id": "8",
        "key": "acceptance",
        "level": "deploy",
        "status": ("done", "built"),
        "roles": {
            "roles": ["ENG", "QE"],
            "color": "QE",
            "gates": [("G6 · Validated", "plan", "v8.3"), ("G8 · Accepted", "part", "partly · v8.3")],
            "text": "The ENG runs each manual check, the Manual Validation of every task, and answers "
            "confirmed, failed or waived; the QE reads the testing report against TESTING.md and accepts "
            "the story.",
            "wait": "The run waits for every answer",
            "dir": "both",
            "strong": True,
        },
        "step": {
            "kind": "step",
            "title": "8 · Acceptance",
            "skills": [("/owner-trial", "done", None)],
            "body": "Hands over the numbered checklist with the commit to try; a failed check gets a failure "
            "record F{n}, a fix with its test, and another try (L4). Today the Manual Validation of every "
            "task runs here, for the whole story.",
            "reads": "the manual checks of the test plan, the DoD's Manual (owner) items",
        },
        "docs": [
            {"kind": "doc", "title": "vA.B-testing.md § Owner trial", "note": "answers, failures F{n}"},
            {"kind": "git", "title": "git: fix(area): … (owner trial)", "note": None},
        ],
        "github": [{"title": "The other issues closed", "note": None}],
        "log": ["step.held", "step.end"],
    },
    {
        "id": "8a",
        "level": "deploy",
        "status": ("done", "built"),
        "step": {
            "kind": "check",
            "title": "8 · Test audit",
            "skills": [("/test-audit", "done", None)],
            "body": "Checks the tests against the strategy and the plan: every DoD item covered, every "
            "contract pinned, no network, no skip; a part of the testing report the QE reads.",
            "reads": "the testing document, the story's commits, TESTING.md",
        },
        "docs": [{"kind": "doc", "title": "vA.B-testing.md § Audit", "note": "the ranked findings"}],
        "github": [],
        "log": ["step.start", "step.end"],
    },
    {
        "id": "6.6",
        "key": "review",
        "level": "factory",
        "status": ("done", "built"),
        "roles": {
            "roles": ["SA"],
            "text": "Decides a HIGH or MEDIUM finding that cannot be fixed now, and a borderline call; the "
            "held finding is an open decision.",
            "wait": "Only for such a finding",
            "dir": "both",
        },
        "step": {
            "kind": "step",
            "title": "6.6 · Story review & fixes",
            "skills": [("/review-and-fix-issues", "done", None)],
            "body": "/review-and-fix-issues vA.B reviews the whole files the story changed against the "
            "specification; fixes each HIGH and MEDIUM finding with a regression test (L3); ranks a LOW one "
            "and defers it (D-068). Today after the acceptance; before it from v8.1.",
            "reads": "the story's commits and files, the audit, guide.md (Review, Security)",
        },
        "docs": [
            {"kind": "doc", "title": "vA.B-code-review.md", "note": "findings, fixes, architecture impact"},
            {"kind": "git", "title": "git: fix(area): … (code review #N)", "note": None},
        ],
        "github": [],
        "log": ["finding.*"],
        "diamond": {"text": "Last story of its epic in the plan?", "key": "epic", "down": "yes"},
    },
    {
        "id": "6.6e",
        "key": "epic-review",
        "level": "factory",
        "status": ("done", "built"),
        "step": {
            "kind": "check",
            "title": "6.6 · Epic review",
            "skills": [("/review-and-fix-issues", "done", None)],
            "body": "/review-and-fix-issues vA reviews every story of the epic built so far as one whole, "
            "with the earlier reviews' open findings; fixes HIGH and MEDIUM.",
            "reads": "every review of the epic, the code of its stories",
        },
        "docs": [{"kind": "doc", "title": "vA.B-version-code-review.md", "note": None}],
        "github": [],
        "log": ["finding.*"],
    },
    {
        "id": "9",
        "key": "release",
        "level": "deploy",
        "status": ("done", "built"),
        "roles": {
            "roles": ["PO", "ENG"],
            "gates": [("G9 · Release", "part", "partly · v4.3")],
            "text": "Only when a manual check is not confirmed: the PO waives it, named in RELEASE.txt, or "
            "stops the release.",
            "dir": "both",
        },
        "step": {
            "kind": "release",
            "title": "9 · Release A.B.0",
            "skills": [("/release-version", "done", None)],
            "body": "Runs every gate on the release commit; bumps the version; writes the RELEASE.txt entry; "
            "updates CLAUDE.md and the roadmap's Status; commits, tags vA.B.0 and pushes.",
            "reads": "the execution report, the bug logs, git log since the last tag, CONTRACTS.md",
        },
        "docs": [
            {
                "kind": "code",
                "title": "RELEASE.txt",
                "lines": [
                    "Version 0.6.0 (2026-12-08)",
                    "- Phase v0.6 Chat: text only",
                    "- The Chat tab connected",
                    "- Code review fixes (D-067)",
                    "- The trial: checks 1-7",
                ],
            },
            {"kind": "git", "title": "git: Release v0.6.0, tag v0.6.0", "note": "pushed"},
        ],
        "github": [{"title": "No GitHub release", "note": "the tag is the release"}],
        "log": ["release.tagged", "release.pushed"],
    },
    {
        "id": "10",
        "key": "deploy",
        "level": "deploy",
        "status": ("part", "partly · Stable by hand"),
        "roles": {
            "roles": ["PO", "ENG"],
            "color": "ENG",
            "gates": [("G10 · Production", "plan", "v7.2")],
            "text": "The PO chooses when; the ENG installs the tag as Stable: uv tool install --force "
            "…@vA.B.0. The last step.",
            "dir": "both",
        },
        "step": {
            "kind": "step",
            "title": "10 · Production deploy",
            "skills": [("Deploy agent", "plan", "from v7.2")],
            "body": "Today by hand, after the run: Stable is the tag, installed with uv tool. From v7.2 the "
            "deploy agent puts a release into production with a person's confirmation, and rolls back on a "
            "red check.",
            "reads": "the tag; from v7.2, the environments",
        },
        "docs": [
            {
                "kind": "doc",
                "title": "deploy report",
                "note": "v8.6: environment, version, tests, result",
                "pending": True,
            }
        ],
        "github": [],
        "log": ["deploy.*"],
        "log_pending": True,
    },
    {
        "id": "report",
        "status": ("done", "built"),
        "roles": {
            "roles": ["PO"],
            "text": "Reads the story's report in the chat: tasks, commits, checks, findings, the tag, the "
            "reconcile result.",
            "dir": "from",
        },
        "step": {
            "kind": "step",
            "title": "Report and reconcile",
            "skills": [("/ship-phase", "done", None)],
            "body": "Compares what the skills' events claim with the hooks' tool.used events and git: "
            "commits, tags, issues. A report, never a gate.",
            "reads": "the event log, the hooks' events, git",
        },
        "docs": [{"kind": "log", "title": "tracking/runs/RUN/reconcile.md", "note": None}],
        "github": [],
        "log": ["phase.end"],
        "diamond": {"text": "Another story in the plan?", "key": "next", "down": "no"},
    },
]

P_POST = [
    {
        "id": "end",
        "status": ("done", "built"),
        "roles": {
            "roles": ["PO"],
            "text": "Reads the run's summary: the stories released, the findings fixed and held, what is "
            "next.",
            "dir": "from",
        },
        "step": {
            "kind": "step",
            "title": "End of the run",
            "skills": [("/ship-phase", "done", None)],
            "body": "Closes the run log; reconciles the whole run; the summary in the chat.",
            "reads": "the event log, git",
        },
        "docs": [{"kind": "log", "title": "tracking/runs/RUN/events.jsonl", "note": "run.end; reconcile.md"}],
        "github": [],
        "log": ["run.end"],
    },
    {
        "id": "next",
        "after": "dotted",
        "status": ("part", "partly"),
        "roles": {
            "roles": ["PO"],
            "text": "Uses the release as Stable; a failure becomes a bug in the bug log, a missing function "
            "an open decision: the backlog (L5).",
            "dir": "to",
        },
        "step": {
            "kind": "note",
            "title": "The next story",
            "skills": [("/generate-issues", "done", None)],
            "body": "Its /generate-issues takes in the bug log: each open bug becomes a task with a "
            "regression test (L5). Tests in an environment from v8.6.",
            "reads": None,
        },
        "docs": [
            {"kind": "doc", "title": "vA.B-bugs.md", "note": "the bugs of the release in use"},
            {"kind": "doc", "title": "decision log", "note": "the open decisions"},
        ],
        "github": [],
        "log": [],
    },
]

P_CHANGE = [
    {
        "id": "cr-filed",
        "status": ("part", "partly · the bug log"),
        "roles": {
            "roles": ["PO"],
            "text": "Reports a failure met in daily use, or a function that is missing.",
            "dir": "to",
        },
        "step": {
            "kind": "step",
            "title": "CR · Filed",
            "skills": [("/decision", "done", None)],
            "body": "A failure becomes a bug in vA.B-bugs.md of the release in use, with its steps; a "
            "missing function becomes an open decision record.",
            "reads": None,
        },
        "docs": [
            {"kind": "doc", "title": "vA.B-bugs.md", "note": "steps, expected, seen"},
            {"kind": "doc", "title": "decision log", "note": "an open record"},
        ],
        "github": [],
        "log": [],
    },
    {
        "id": "cr-impact",
        "status": ("plan", "v8.2"),
        "step": {
            "kind": "step",
            "title": "CR · Impact analysis",
            "skills": [("Impact agent", "plan", "from v8.2")],
            "body": "Reads the request against the code and the documents: the tasks, design, contracts and "
            "tests it touches, its size; proposes a route.",
            "reads": "the request, the story in progress, the code, the releases",
        },
        "docs": [
            {
                "kind": "doc",
                "title": "changes.md",
                "note": "each request: its impact and its route",
                "pending": True,
            }
        ],
        "github": [],
        "log": ["change.analysed"],
        "log_pending": True,
    },
    {
        "id": "cr-route",
        "status": ("part", "partly"),
        "roles": {
            "roles": ["PO", "SA"],
            "text": "Choose: the next story, a named story, or a patch A.B.C between stories (D-050).",
            "dir": "both",
        },
        "step": {
            "kind": "step",
            "title": "CR · Route",
            "skills": [("/generate-issues", "done", None)],
            "body": "Each open bug becomes a task of the next story, unless the PO carries it to a named "
            "story. A new task inside the story being built: from v8.1, /generate-issues --append.",
            "reads": None,
        },
        "docs": [{"kind": "doc", "title": "vA.B-issues.md", "note": "the bug's task, marked in the bug log"}],
        "github": [{"title": "Issue", "note": "with the next story's labels"}],
        "log": ["phase.decomposed"],
    },
]

P_DECISION = {
    "id": "decision",
    "status": ("done", "built · v0.3"),
    "roles": {
        "roles": ["PO", "SA", "ENG", "QE"],
        "color": "PO",
        "text": "The roles steer the run here: confirm a plan, answer a question, waive a check, hold a "
        "finding, resume a run or start a new one.",
        "dir": "both",
        "strong": True,
    },
    "step": {
        "kind": "decision",
        "title": "The decision log",
        "skills": [("/decision", "done", None)],
        "body": "Only /decision writes it, through its command; the skills record each answer; a story waits "
        "while a record due at it is open. Gate records: v4.4; the Decisions tab: v0.15.",
        "reads": None,
    },
    "docs": [
        {"kind": "doc", "title": ".praxora/decisions.jsonl", "note": "append-only: question, chosen, reason"},
        {
            "kind": "doc",
            "title": "specification/DECISIONS.md",
            "note": "generated from the log, never edited",
        },
    ],
    "github": [{"title": "Linked to its issue", "note": "a record names its story, task or commit"}],
    "log": [],
}
P_MONITOR = {
    "id": "monitor",
    "feeds": True,
    "status": ("done", "built · v0.4"),
    "roles": {
        "roles": ["PO", "SA", "ENG", "QE"],
        "color": "ENG",
        "text": "A person in any role watches the run live, and opens an earlier run from the Run menu or "
        "History.",
        "dir": "both",
    },
    "step": {
        "kind": "monitor",
        "title": "The run monitor",
        "body": "tracking/dashboard on 127.0.0.1:8420 follows the active run live; it reads the event log "
        "and the sessions' token counts and writes nothing. In the window: the Run panel, v0.17.",
        "reads": None,
    },
    "docs": [
        {
            "kind": "log",
            "title": "tracking/runs/RUN/events.jsonl",
            "note": "every step's events, every tool call",
        },
        {"kind": "log", "title": "~/.claude/projects/ transcripts", "note": "tokens per step and per task"},
    ],
    "github": [],
    "log": [],
}
MONITOR_SHOWS = [
    ("Now", "the node running: epic › story › step › wave › task; the estimate to finish."),
    (
        "Waiting for a person",
        "each held step, each question and each manual check, with how long it has waited.",
    ),
    ("Time", "the working time, with the time held for a person and between sessions shown apart."),
    (
        "Run tree",
        "every story, step, wave and task with its status, fork, attempts and commit; each review with its "
        "findings.",
    ),
    ("Burn-down and velocity", "tasks left and done over time; time per task; the first-pass rate."),
    ("Failure surface", "what was sent back, failed, blocked or asked, with where and why."),
    ("Quality", "tests per story, red and green; the review's findings and their progress."),
    ("Cost", "the tokens of each step, task and review, priced at the API's list price."),
]


def p_pending(row):
    """Whether a row is not built yet: it is drawn with a dashed outline."""
    status = row.get("status")
    return bool(status) and status[0] in NOT_YET


FULL_CHECK = ("full check only", "check", None)  # a chip of the skills row: only the full check runs it


def p_skill_width(skill):
    label, status, note = skill
    if status == "check":
        return chip_width(label, 11)
    w = pill_width(label, 11, icon_space=29)
    return w + (6 + tag_width("plan", note, 10.5) if note else 0)


def p_skill_rows(skills):
    """The skills of a step in rows that fit the step's box."""
    rows, row, used = [], [], 0.0
    for skill in skills:
        w = p_skill_width(skill)
        if row and used + 8 + w > STEP_W - 2 * PAD:
            rows.append(row)
            row, used = [], 0.0
        used += (8 if row else 0) + w
        row.append(skill)
    if row:
        rows.append(row)
    return rows


def p_roles_offsets(box):
    """The y of the roles box's wait line and gate rows from its top, and its height."""
    after = PAD + 40 + len(box["_lines"]) * 16.5
    end = after - 12 + (22 if box.get("wait") else 0)
    gates = []
    gy = end + 8
    for _ in box.get("gates", []):
        gates.append(gy)
        gy += 28
    if gates:
        end = gy - 6
    return after, gates, int(end + PAD)


def p_measure(row):
    step = row["step"]
    step["_title"] = wrap(step["title"], STEP_W - 2 * PAD, 15, True)
    skills = list(step.get("skills", []))
    if step["kind"] == "check":
        skills.append(FULL_CHECK)
    step["_skills"] = p_skill_rows(skills)
    step["_body"] = wrap(step["body"], STEP_W - 2 * PAD, 12.5)
    reads_w = STEP_W - 2 * PAD - 16  # italic runs wider than the estimate
    step["_reads"] = wrap("Reads: " + step["reads"], reads_w, 11.5) if step.get("reads") else []
    h = PAD + len(step["_title"]) * 19.5 + 4 + len(step["_body"]) * 16.5
    if step["_skills"]:
        h += 4 + len(step["_skills"]) * 28
    if step["_reads"]:
        h += 6 + len(step["_reads"]) * 15
    step["_h"] = int(h + PAD)
    box = row.get("roles")
    if box:
        box["_lines"] = wrap(box["text"], ROLE_W - 2 * PAD, 12.5)
        box["_h"] = p_roles_offsets(box)[2]
    for doc in row["docs"]:
        doc["_title"] = wrap(doc["title"], DOC_W - 2 * PAD - 14, 12, True)
        if doc["kind"] == "code":
            doc["_note"] = doc["lines"]
            doc["_h"] = int(16 + 16 + len(doc["lines"]) * 15 + 10)
        else:
            doc["_note"] = wrap(doc["note"], DOC_W - 2 * PAD - 14, 11.5) if doc.get("note") else []
            doc["_h"] = int(18 + len(doc["_title"]) * 16 + len(doc["_note"]) * 15)
    for box in row["github"]:
        box["_title"] = wrap(box["title"], JIRA_W - 2 * PAD, 12, True)
        box["_note"] = wrap(box["note"], JIRA_W - 2 * PAD, 11.5) if box.get("note") else []
        box["_h"] = int(18 + len(box["_title"]) * 16 + len(box["_note"]) * 15)
    row["_log_h"] = int(16 + len(row["log"]) * 15) if row["log"] else 0


def p_step(cv, row, y):
    step = row["step"]
    fill, stroke, dash = STEP_STYLE[step["kind"]]
    if p_pending(row):  # not built yet: a dashed outline, the text in full colour
        fill, dash = "#ffffff", "7 5"
    cv.rect(STEP_X, y, STEP_W, step["_h"], fill, stroke, rx=10, dash=dash, sw=1.8)
    if row.get("level"):  # the level of the station's step, on the top border
        label, color = P_LEVELS[row["level"]]
        cv.chip(STEP_X + PAD, y - 10, label, "#ffffff", color, size=10, h=20)
    cy = y + PAD + 15
    cy += cv.text(STEP_X + PAD, cy, step["_title"], 15, C["ink"], "bold", lh=19.5)
    if step["_skills"]:
        sy = cy - 8
        for skills in step["_skills"]:
            sx = STEP_X + PAD
            for label, status, note in skills:
                if status == "check":
                    sx += cv.chip(sx, sy, label, "#ffffff", C["full"], size=11, h=22) + 8
                    continue
                w = skill_chip(cv, sx, sy, label, status, h=22, size=11)
                if note:
                    w += 6 + status_tag(cv, sx + w + 6, sy + 1, status, size=10.5, text=note)
                sx += w + 8
            sy += 28
        cy += 4 + len(step["_skills"]) * 28
    cy += 4
    cy += cv.text(STEP_X + PAD, cy, step["_body"], 12.5, C["text"], lh=16.5)
    if step["_reads"]:
        cv.text(STEP_X + PAD, cy + 6, step["_reads"], 11.5, C["muted"], style="italic", lh=15)


def p_color_role(box):
    """The role whose colour the box and its arrow take."""
    return box.get("color") or box["roles"][0]


def p_roles(cv, box, y):
    _, color, fill = ROLES[p_color_role(box)]
    cv.rect(ROLE_X, y, ROLE_W, box["_h"], fill, color, rx=16, sw=2.6 if box.get("strong") else 1.8)
    px = ROLE_X + PAD
    for role in box["roles"]:
        px += role_pill(cv, px, y + PAD, role, short=True, size=11, h=22) + 5
    after, gates, _ = p_roles_offsets(box)
    cv.text(ROLE_X + PAD, y + PAD + 40, box["_lines"], 12.5, C["text"], lh=16.5)
    if box.get("wait"):
        cy = y + after
        pause_mark(cv, ROLE_X + PAD, cy - 4, color)
        cv.text(ROLE_X + PAD + 14, cy + 6, box["wait"], 11.5, color, "bold")
    for gy, (label, status, text) in zip(gates, box.get("gates", []), strict=True):
        gw = gate_pill(cv, ROLE_X + PAD, y + gy, label, size=11, h=22)
        status_tag(cv, ROLE_X + PAD + gw + 6, y + gy + 1, status, size=10.5, text=text)


def p_doc(cv, doc, y):
    x, w, h = DOC_X, DOC_W, doc["_h"]
    if doc["kind"] == "code":
        cv.rect(x, y, w, h, C["code_bg"], rx=8, sw=0)
        cv.text(x + PAD, y + 20, doc["title"], 12, C["code_key"], "bold", family=MONO)
        ty = y + 38
        for line in doc["_note"]:
            cv.text(x + PAD, ty, line, 11.5, C["code_text"], family=MONO)
            ty += 15
        return
    if doc["kind"] == "doc":
        fold = 14
        dash = ' stroke-dasharray="6 4"' if doc.get("pending") else ""
        cv.add(
            f'<path d="M{x},{y} h{w - fold} l{fold},{fold} v{h - fold} h{-w} z" fill="#ffffff" '
            f'stroke="{C["doc_stroke"]}" stroke-width="1.4"{dash}/>'
        )
        cv.add(
            f'<path d="M{x + w - fold},{y} v{fold} h{fold}" fill="none" stroke="{C["doc_stroke"]}" '
            f'stroke-width="1.4"/>'
        )
    elif doc["kind"] == "git":
        cv.rect(x, y, w, h, C["git_fill"], C["release"], rx=h / 2 if h < 40 else 14, sw=1.4)
    else:  # a file outside git: tracking/runs/, the transcripts
        cv.rect(x, y, w, h, "#eef1f4", C["faint"], rx=4, sw=1.4)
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


def p_log(cv, lines, y, pending=False):
    h = int(16 + len(lines) * 15)
    if pending:  # not built yet: the lines a future step will append
        cv.rect(LOG_X, y, LOG_W, h, "#ffffff", C["code_bg"], rx=8, sw=1.4, dash="6 4")
        cv.text(LOG_X + 10, y + 20, lines, 11, C["code_bg"], lh=15, family=MONO)
    else:
        cv.rect(LOG_X, y, LOG_W, h, C["code_bg"], rx=8, sw=0)
        cv.text(LOG_X + 10, y + 20, lines, 11, C["code_head"], lh=15, family=MONO)
    return h


def p_row(cv, row, y):
    """Draw the row's boxes and their arrows from y down, with its status on the step's top border; a row
    not built yet is dashed, never faded. Return the row's height."""
    h = p_row_boxes(cv, row, y)
    status = row.get("status")
    if status:
        status_tag(cv, STEP_X + STEP_W - 10, y - 10, status[0], right=True, text=status[1])
    return h


def p_row_boxes(cv, row, y):
    step = row["step"]
    p_step(cv, row, y)
    s_top, s_bot = y, y + step["_h"]
    row["_y"], row["_bot"] = y, s_bot
    heights = [step["_h"]]
    box = row.get("roles")
    if box:
        p_roles(cv, box, y)
        heights.append(box["_h"])
        row["_roles_bot"] = y + box["_h"]
        ay = (y + min(row["_roles_bot"], s_bot)) / 2
        x1, x2 = ROLE_X + ROLE_W, STEP_X
        first = p_color_role(box)
        color, marker = ROLES[first][1], f"m-{first}"
        d = box["dir"]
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
            dash = "6 4" if doc.get("pending") else None
            cv.path(f"M{STEP_X + STEP_W},{sy} {route}", "#868e96", "m-gray", dash=dash, sw=1.4)
        dy += doc["_h"] + 8
    heights.append(dy - 8 - y)
    jy = y
    for gh in row["github"]:
        p_jira(cv, gh, jy)
        jy += gh["_h"] + 8
    heights.append(jy - 8 - y)
    if row["log"]:
        heights.append(p_log(cv, row["log"], y, row.get("log_pending", False)))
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
    cv.rect(40, top + 10, 270, 44, color, rx=10, sw=0)
    cv.text(52, top + 28, heading, 11.5, "#ffffff", "bold")
    cv.text(52, top + 46, sub, 11.5, "#ffffff")


def p_build():
    """Lay out and draw the process; return its items, its height, the run lane's boxes by step id, and the
    frames' tops and bottoms."""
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

    d = diamonds["epic"]
    join = by_key["release"]["_y"] - 16
    body.path(f"M{STEP_CX + DIA_W / 2},{d} H{SKIP_X} V{join} H{STEP_CX}", C["text"], None, sw=1.8)
    body.text(STEP_CX + DIA_W / 2 + 8, d - 8, "no", 12, C["text"], "bold")
    d = diamonds["next"]
    join = by_key["plan"]["_y"] - 16
    body.path(f"M{STEP_CX - DIA_W / 2},{d} H{LOOP_COL} V{join} H{STEP_CX}", C["ai"], None, sw=2, dash="8 4")
    body.text(LOOP_COL + 8, d - 8, "yes", 12, C["ai"], "bold")
    # the SA decides a held finding of the epic's review too
    epic_review = by_key["epic-review"]
    mid = epic_review["_y"] + epic_review["step"]["_h"] / 2
    body.path(
        f"M{ROLE_X + ROLE_W},{by_key['review']['_roles_bot'] - 16} H{SIDE_X} V{mid} H{STEP_X - 3}",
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
    bg.text(20, 44, "Praxora's SDLC: the process in detail", 26, C["ink"], "bold")
    bg.text(
        20,
        70,
        [
            "One story of /ship-phase is shown, in a frame that repeats for each story of the plan. The "
            "tasks are GitHub issues; code, documents and tags are in git;",
            "every step appends to the event log. The steps not built yet are dashed where they belong; each "
            "station's step carries its level.",
        ],
        13,
        C["muted"],
        lh=17,
    )
    for x, w, fill, title, sub in LANES:
        bg.rect(x, LANES_TOP, w, bottom - LANES_TOP, fill, "#dee2e6", rx=12, sw=1)
        bg.text(x + w / 2, LANES_TOP + 26, title, 14, C["ink"], "bold", anchor="middle")
        bg.text(x + w / 2, LANES_TOP + 44, sub, 11.5, C["muted"], anchor="middle")
    bg.add(f'<line x1="20" y1="{LANES_TOP + 56}" x2="{PW - 20}" y2="{LANES_TOP + 56}" stroke="#dee2e6"/>')
    frame(
        bg, epic_top, epic_bot, C["ai"], "FOR EACH STORY OF THE PLAN", "the next starts after this one ships"
    )
    frame(bg, cr_top, cr_bot, C["po"], "CHANGE REQUESTS", "at any time: a bug, a task or a story")
    frame(bg, dec_top, dec_bot, C["gate"], "THE DECISION LOG", "the roles steer the process here")
    frame(bg, mon_top, mon_bot, C["operate"], "THE RUN MONITOR", "reads the event log, writes nothing")

    legend = Canvas()
    p_legend(legend, bottom + 30)
    boxes = {
        row["id"]: (STEP_X, row["_y"], STEP_W, row["step"]["_h"])
        for row in pre + epic + post + change + [decision, monitor]
    }
    frames = {
        "story": (epic_top, epic_bot),
        "change": (cr_top, cr_bot),
        "decision": (dec_top, dec_bot),
        "monitor": (mon_top, mon_bot),
        "legend": (bottom + 30, bottom + 30 + LEGEND_H),
    }
    return bg.items + body.items + legend.items, height, boxes, frames


def process_svg():
    items, height, _, _ = p_build()
    return svg_document(PW, height, "Praxora's SDLC: the process in detail", items)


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
    boxes = [  # fill, stroke, corner, dash, label
        (C["eng_fill"], C["eng"], 12, None, "a role's action, in its colour;"),
        (C["ai_fill"], C["ai"], 6, None, "a step of the run, with its skills"),
        (C["full_fill"], C["full"], 6, None, "a step only the full check runs"),
        (C["rel_fill"], C["release"], 6, None, "the release"),
        ("#ffffff", C["ai"], 6, "7 5", "dashed: not built yet"),
        ("#ffffff", C["doc_stroke"], 2, None, "a document in the repository"),
        ("#eef1f4", C["faint"], 2, None, "a file outside git"),
        (C["git_fill"], C["release"], 12, None, "git: commits and tags"),
        (C["jira_fill"], C["jira"], 6, None, "GitHub: the tasks, as issues"),
        (C["code_bg"], C["code_bg"], 6, None, "event log lines; release notes"),
    ]
    for i, (fill, stroke, rx, dash, label) in enumerate(boxes):
        x, y = 40 + (i % 5) * 300, top + 48 + (i // 5) * 40
        cv.rect(x, y, 44, 24, fill, stroke, rx=rx, sw=1.6, dash=dash)
        cv.add(
            f'<text x="{x + 54}" y="{y + 17}" font-size="12.5" fill="{C["text"]}" xml:space="preserve">'
            f"{escape(label)}</text>"
        )
        if i == 0:
            pause_mark(cv, x + 54, y + 23, C["eng"])
            cv.text(x + 68, y + 33, "it waits for the role", 12.5, C["text"])
    x, y = 40, top + 140
    for role in TARGET_ROLES:
        x += role_pill(cv, x, y, role, short=True, size=11, h=22) + 6
        label = ROLES[role][0]
        cv.text(x, y + 15.5, label, 12.5, C["text"])
        x += text_width(label, 12.5) + 20
    cv.text(x, y + 15.5, "one person holds all four roles today (D-004)", 12.5, C["text"], "bold")
    x, y = 40, top + 178
    x += ai_chip(cv, x, y, "/skill", size=11, h=22) + 8
    cv.text(x, y + 15.5, "a skill, built", 12.5, C["text"])
    x += text_width("a skill, built", 12.5) + 22
    w = skill_chip(cv, x, y, "/skill", "plan", h=22, size=11)
    x += w + 6
    x += status_tag(cv, x, y + 1, "plan", size=10.5, text="from vA.B") + 8
    cv.text(x, y + 15.5, "a planned skill and the version that brings it", 12.5, C["text"])
    x += text_width("a planned skill and the version that brings it", 12.5) + 22
    x += gate_pill(cv, x, y, "G1–G10", size=11, h=22) + 8
    cv.text(x, y + 15.5, "a quality gate, with its status", 12.5, C["text"])
    x += text_width("a quality gate, with its status", 12.5) + 22
    x += cv.chip(x, y + 1, "LEVEL 3 · FACTORY", "#ffffff", C["ai_dark"], size=10, h=20) + 8
    cv.text(x, y + 15.5, "the level of a station's step", 12.5, C["text"])
    status_key(cv, 40, top + 214)
    note = (
        "A failed step or a red gate stops the run: nothing is released, the run log stays open, and at the "
        "next /ship-phase a person chooses to resume it or to start a new one."
    )
    cv.text(40, top + 272, note, 12.5, C["fail"], "bold")


# The run lane's boxes by step id, (x, y, width, height), and the frames' (top, bottom), for the HTML page.
_, P_HEIGHT, P_STEP_BOXES, P_FRAMES = p_build()


# ================================================================ 4. what remains

RW = 1600
RM_X0, RM_W = 40, 1010  # the roadmap's versions
GAP_X0, GAP_W = 1074, 486  # v8: the parts of the target it builds, each with its phase
BUILT_NOW = [
    "1–4 the project artifacts",
    "5 Test plan",
    "6 /ship-phase: tasks, code and autotests, validation, story review",
    "8 Acceptance · G8",
    "9 Release",
    "13 skills and three presets",
    "decision log · v0.3",
    "run monitor · v0.4",
    "event log and reconcile",
    "bug log",
]
# A version of the roadmap: its id, its name, its stories, what it brings to the SDLC
ROADMAP_VERSIONS = [
    (
        "v0.7–v0.13",
        "The window replaces VS Code",
        "the chat with tools and permissions (v0.7, in its trial), files (v0.8), commits (v0.9), the "
        "terminal (v0.10), the chat's comfort, model and effort (v0.11, v0.12), commands, files and images "
        "(v0.13)",
        ["the work done in Praxora's own window", "the pipeline put into a project (v0.13)"],
    ),
    (
        "v0.14–v0.18",
        "The SDLC in the window",
        "Documents (v0.14), the decision tracker, simplified (v0.15), the execution tracker (v0.16), the Run "
        "panel (v0.17), the Pipeline panel (v0.18)",
        [
            "documents in two clicks",
            "Decisions tab",
            "tasks and releases",
            "Run panel",
            "install the pipeline",
        ],
    ),
    (
        "v0.19",
        "Design options",
        "one design question becomes two or three options, a comparison, a recommendation and the role's "
        "recorded choice, from the Spec panel",
        ["/design-options at stations 2 and 4", "G2 as a recorded choice"],
    ),
    (
        "v0.20",
        "Spec from concept",
        "a concept, in any language, becomes the specification the pipeline builds from: six steps, from the "
        "vision to the design brief",
        ["/spec-from-concept at stations 1–4"],
    ),
    (
        "v1",
        "Pipeline plugin",
        "onboarding of a project (v1.1), its configuration (v1.2), the skills as one plugin (v1.3), Stoa "
        "shipped on the plugin (v1.4)",
        ["another product built by the same pipeline"],
    ),
    (
        "v2",
        "Specification flow, visualized",
        "the flow model from the project's configuration (v2.1); the Spec panel: each step's documents and "
        "their history (v2.2)",
        ["levels 1 and 2 as a flow in the window"],
    ),
    (
        "v3",
        "Tracking",
        "the Run panel in full: the charts, the history, the reconcile report (v3.1); live trackers (v3.2); "
        "the decision.* and criterion.* events (v3.3)",
        ["the monitor in the window, in full", "decision events"],
    ),
    (
        "v4",
        "Decisions and validation",
        "decision events and the queue (v4.1); criteria with evidence (v4.2); the release gate and waivers "
        "(v4.3); approvals, the approval gate and change proposals (v4.4)",
        ["gate records", "G9 as a release gate", "G1–G4 as approvals"],
    ),
    (
        "v5",
        "Farm",
        "worktrees and the session manager (v5.1); the scheduler and the merge queue (v5.2); agent identity, "
        "the independent reviewer and blocking per task (v5.3)",
        ["6.4 automated review & fixes", "a merge queue"],
    ),
    (
        "v6",
        "Server",
        "the Linux box and the containers (v6.1); several projects in one server (v6.2); other machines and "
        "users (v6.3); isolation per user (v6.4)",
        ["several people, each with every right (D-004)"],
    ),
    (
        "v7",
        "Deployment",
        "the deploy agent, the environments, green main to dev (v7.1); production with a person's "
        "confirmation, rollback and the Deploy panel (v7.2)",
        ["the deploy agent at 7 and 10", "G10 as a person's confirmation"],
    ),
    (
        "v8",
        "SDLC improvements",
        "the story review before the acceptance, a new task in the story being built (v8.1); change "
        "requests: the impact skill and the triage (v8.2); G5–G8 as records and the Manual Validation "
        "before the pick (v8.3); task agents (v8.4); several people in the roles (v8.5); tests in an "
        "environment (v8.6); L6 from the figures (v8.7)",
        ["the review before 8", "the triage as a record", "G5–G8 as records", "6.5 before the pick",
         "task agents", "the four roles, several people", "the deploy report", "L6 from the figures"],
    ),
]
# The parts of the AI SDLC target that v8 builds (D-087), in the order of PRAXORA-SDLC.md §23.2: the part of
# the flow, and its phase first, then what Praxora does today
V8_PARTS = [
    (
        "The story review before the acceptance",
        "v8.1 · today Praxora runs 7 and 8 first, then the story review",
    ),
    ("A new task inside the story being built", "v8.1 · today a story is fixed once its tasks are generated"),
    (
        "The impact agent and the triage",
        "v8.2 · today a bug goes to the bug log, a missing function to the decision log",
    ),
    ("G5–G8 as gate records", "v8.3 · today v4.4 covers G1–G4; G8 is partly a record"),
    (
        "The Manual Validation of each task before its pick",
        "v8.3 · today the manual checks run at 8, for the whole story, in /owner-trial",
    ),
    ("Task agents inside a task", "v8.4 · today one fork writes a task's code, autotests and documents"),
    ("Several people in the four roles", "v8.5 · D-088 open; today one person holds all four (D-004)"),
    (
        "Tests in an environment, the deploy report",
        "v8.6 · v7 brings the deploy and the rollback, v8.6 these tests",
    ),
    ("L6 from the monitor's figures", "v8.7 · today the rules change by the roles' decisions (D-073, D-082)"),
]
V8_NOT_IN_ROADMAP = "Not in the roadmap: Jira (D-003: GitHub only)"


RM_TOP = 244


def roadmap_layout():
    """The roadmap diagram's rows: each version's (y, height, wrapped phases) on the left, each part not
    planned's (y, height, wrapped note) on the right, the right box's height and the diagram's height. The
    interactive page places its clickable areas from it."""
    versions, y = [], RM_TOP
    for _vid, _name, phases, brings in ROADMAP_VERSIONS:
        lines = wrap(phases, RM_W - 230, 12.5)
        chip_rows, x = 1, 0
        for b in brings:
            w = tag_width("plan", b) + 6
            if x + w > RM_W - 230:
                chip_rows, x = chip_rows + 1, 0
            x += w
        h = 22 + len(lines) * 16.5 + chip_rows * 28 + 8
        versions.append((y, h, lines))
        y += h + 12
    left_h = y - 12 - RM_TOP
    gaps, y = [], RM_TOP + 70
    for _title, note in V8_PARTS:
        lines = wrap(note, GAP_W - 70, 12)
        h = 30 + len(lines) * 15 + 12
        gaps.append((y, h, lines))
        y += h
    right_h = y + 40 - RM_TOP  # and the line of what stays out
    return versions, gaps, right_h, int(RM_TOP + 40 + max(left_h, right_h) + 90)


def roadmap_svg():
    cv = Canvas()
    versions, gaps, right_h, height = roadmap_layout()
    top = RM_TOP
    rows = [(v[0], v[1], lines, v[3], h) for v, (_, h, lines) in zip(ROADMAP_VERSIONS, versions, strict=True)]
    gap_rows = [(t, lines) for (t, _), (_, _, lines) in zip(V8_PARTS, gaps, strict=True)]

    cv.rect(0, 0, RW, height, "url(#bg)", rx=0, sw=0)
    cv.text(
        40, 50, "What remains: the roadmap's versions, and what v8 builds", 30, C["ink"], "bold"
    )
    cv.text(
        40,
        80,
        "What Praxora's SDLC has today; then each version of ROADMAP.md with what it brings to the SDLC; on "
        "the right, the parts of the target that v8 builds, each with its phase and what is done today.",
        14.5,
        C["muted"],
    )
    # what is built
    cv.rect(40, 104, RW - 80, 104, "#ffffff", rx=16, sw=0, shadow=True)
    cv.rect(40, 104, 6, 104, C["release"], rx=3, sw=0)
    cv.text(
        64,
        132,
        "BUILT AND IN USE · 2026-12-11 · v0.6.0 RELEASED, v0.7 IN ITS TRIAL",
        12,
        C["release"],
        "bold",
    )
    x, y = 64, 146
    for label in BUILT_NOW:
        w = tag_width("done", label)
        if x + w > RW - 64:
            x, y = 64, y + 28
        x += status_tag(cv, x, y, "done", text=label) + 8
    # the roadmap's versions
    cv.text(RM_X0, top - 14, "IN THE ROADMAP · PLANNED, IN ORDER", 12, C["eng"], "bold")
    y = top
    for vid, name, lines, brings, h in rows:
        cv.rect(RM_X0, y, RM_W, h, "#ffffff", rx=14, sw=0, shadow=True)
        cv.rect(RM_X0, y, 6, h, STATUS["plan"][1], rx=3, sw=0)
        cv.text(RM_X0 + 22, y + 28, vid, 17, C["ink"], "bold")
        cv.text(RM_X0 + 22, y + 48, wrap(name, 170, 12.5, True), 12.5, C["muted"], "bold", lh=16)
        tx = RM_X0 + 210
        cy = y + 22
        cy += cv.text(tx, cy, lines, 12.5, C["text"], lh=16.5)
        bx, by = tx, cy + 2
        for b in brings:
            w = tag_width("plan", b)
            if bx + w > RM_X0 + RM_W - 16:
                bx, by = tx, by + 28
            bx += status_tag(cv, bx, by, "plan", text=b) + 6
        y += h + 12
    # the parts of the target v8 builds
    plan = STATUS["plan"][1]
    cv.text(GAP_X0, top - 14, "v8 · SDLC IMPROVEMENTS: EACH PART AND ITS PHASE", 12, plan, "bold")
    cv.rect(GAP_X0, top, GAP_W, right_h, "#ffffff", rx=14, sw=0, shadow=True)
    cv.rect(GAP_X0, top, 6, right_h, plan, rx=3, sw=0)
    cv.text(
        GAP_X0 + 22,
        top + 30,
        wrap(
            "The parts of the AI SDLC target that no earlier version builds, in one version (D-087).",
            GAP_W - 44,
            12.5,
        ),
        12.5,
        C["muted"],
        lh=16,
    )
    y = top + 70
    for i, (title, note) in enumerate(gap_rows):
        status_mark(cv, GAP_X0 + 34, y + 9, "plan", plan, r=8)
        cv.text(GAP_X0 + 52, y + 14, f"{i + 1}. {title}", 13, C["ink"], "bold")
        cv.text(GAP_X0 + 52, y + 32, note, 12, C["muted"], lh=15)
        y += 30 + len(note) * 15 + 12
    status_mark(cv, GAP_X0 + 34, y + 9, "none", STATUS["none"][1], r=8)
    cv.text(GAP_X0 + 52, y + 14, V8_NOT_IN_ROADMAP, 13, C["muted"], "bold")
    status_key(cv, 40, height - 54)
    items = cv.items
    return svg_document(RW, height, "What remains in Praxora's SDLC", items)


# ================================================================ main


def main():
    parser = argparse.ArgumentParser(description="Draw the AI SDLC diagrams as SVG.")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=DEFAULT_DIR,
        help=f"where to write the SVG files (default {DEFAULT_DIR})",
    )
    parser.add_argument("--only", help="draw only the diagrams whose file name contains this text")
    args = parser.parse_args()
    for name, build in (
        ("praxora-sdlc-overview.svg", overview_svg),
        ("praxora-sdlc-flow.svg", flow_svg),
        ("praxora-ui-design.svg", ui_design_svg),
        ("praxora-git.svg", git_svg),
        ("praxora-software-factory.svg", factory_svg),
        ("praxora-sdlc-process.svg", process_svg),
        ("praxora-sdlc-roadmap.svg", roadmap_svg),
    ):
        if args.only and args.only not in name:
            continue
        path = args.out_dir / name
        path.write_text(build(), encoding="utf-8")
        print(path)


if __name__ == "__main__":
    main()
