"""Draw the five diagrams of docs/praxora-sdlc/PRAXORA-SDLC.md, into the same folder.

The diagrams are those of docs/ai-sdlc/AI-SDLC-FACTORY.md, the target, with Praxora's own skills, documents
and runs in them, and every part marked with its status in Praxora: built and in use, partly built, planned in
the roadmap (with its phase), or not planned. A part that is not built yet is drawn faded.

- praxora-sdlc-overview.svg: the summary: the project's inputs and the three blocks a phase goes through, with
  Praxora's skills, documents, people and gates in each, the run monitor, the decision log, the bug log in
  place of the change requests, and the trace every step leaves.
- praxora-sdlc-flow.svg: a phase's way at a glance: the stations, each with the skill that does it today, the
  document it writes, the role the target gives it and its quality gate, each with its status; the factory as
  one block; the change requests and their routes; the feedback loops (L1-L6); cards for GitHub, the release
  and the logging.
- praxora-software-factory.svg: the factory inside, as phase v0.6 really ran: the documents it takes in, the
  orchestrating session, the issues in waves of forks on the run's own time line, one issue in detail, and the
  owner's trial, the review and its fixes.
- praxora-sdlc-process.svg: the process in detail, in five lanes: the owner, the run's steps (the skills of
  /ship-phase), the documents and git, GitHub, and the event log; one phase in a frame that repeats; the
  stations Praxora does not run yet, faded, where the target puts them.
- praxora-sdlc-roadmap.svg: what remains: each roadmap version with what it brings to the SDLC, and what no
  version of the roadmap covers yet.

The content is the lists in this file; PRAXORA-SDLC.md describes the same in tables. Change both together and
draw again:

    uv run python docs/praxora-sdlc/praxora_sdlc_svg.py [--out-dir DIR]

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
    "OWN": ("Owner", "#343a40", "#f1f3f5"),  # Praxora's one user, who holds every role (D-004)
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
    return ("Owner" if role == "OWN" else role) if short else ROLES[role][0]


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
FADED = 0.42  # the opacity of a part that is not built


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


def faded(cv, status):
    """Open a faded group for a part that is not built; close it with unfade."""
    if status in ("plan", "none"):
        cv.add(f'<g opacity="{FADED}">')
        return True
    return False


def unfade(cv, opened):
    if opened:
        cv.add("</g>")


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

OV_W, OV_H = 1600, 880
OV_TOP, OV_BH = 214, 306
OV_X0, OV_X1 = 330, 1560  # the blocks, right of the project's inputs
OV_MIDS = (525, 955, 1375)  # the blocks' centres
MONITOR_VIEWS = [
    ["where the run is", "what waits for the owner", "burn-down", "velocity", "time"],
    ["failures", "tests", "review findings", "tokens and cost", "history"],
]
TRACKER_TEXT = (
    "every answer of the owner, waiver and held finding is a record, written through /decision; the skills "
    "read the answers. A quality gate is not a record yet."
)


def ov_monitor(cv, top, h):
    """The run monitor: it reads every block's events."""
    cv.rect(OV_X0, top, OV_X1 - OV_X0, h, "#ffffff", C["operate"], rx=14, sw=1.8, shadow=True)
    cy = top + h / 2
    cv.circle(OV_X0 + 34, cy, 21, "#ffffff", C["operate"], sw=2.4)
    icon(cv, "monitor", OV_X0 + 34, cy, C["operate"], scale=0.52, width=3.4)
    cv.text(OV_X0 + 66, cy - 6, "Run monitor", 16, C["ink"], "bold")
    cv.text(
        OV_X0 + 66, cy + 15, "tracking/dashboard: the /ship-phase run live from its events", 12, C["muted"]
    )
    for row, views in enumerate(MONITOR_VIEWS):
        x = 790
        for view in views:
            x += cv.chip(x, top + 15 + row * 27, view, C["operate"], C["mon_fill"], size=11, h=22) + 6
    tags_right(
        cv, OV_X1 - 18, top - 10, [("done", "built · v0.4 dashboard"), ("plan", "v0.17 in the window")]
    )
    for x in OV_MIDS:
        cv.path(f"M{x},{OV_TOP - 12} V{top + h + 4}", C["operate"], "m-mon", sw=2.2)
    cv.text(OV_MIDS[0] + 8, OV_TOP - 15, "events", 11.5, C["operate"], "bold")


def ov_tracker(cv, top, h):
    """The decision log: the owner steers the process through it."""
    cv.rect(OV_X0, top, OV_X1 - OV_X0, h, "#f8f9fa", C["gate"], rx=14, sw=1.8, shadow=True)
    cy = top + h / 2
    cv.circle(OV_X0 + 34, cy, 21, C["gate"], "#ffffff", sw=2)
    icon(cv, "decision", OV_X0 + 34, cy, "#ffffff", scale=0.5, width=3.6)
    cv.text(OV_X0 + 66, cy - 6, "Decision log", 16, C["ink"], "bold")
    x = OV_X0 + 66 + text_width("Decision log", 16, True) + 14
    x += doc_chip(cv, x, cy - 24, ".praxora/decisions.jsonl", h=22, size=10.5, centre=False) + 6
    doc_chip(cv, x, cy - 24, "DECISIONS.md", h=22, size=10.5, centre=False)
    cv.text(OV_X0 + 66, cy + 17, TRACKER_TEXT, 12, C["muted"])
    avatar(cv, 1415, cy - 12, "OWN", r=13)
    cv.text(1300, cy + 20, "the owner steers the process here", 12.5, C["ink"], "bold")
    tags_right(
        cv,
        OV_X1 - 18,
        top - 10,
        [("done", "built · v0.3 log"), ("plan", "v0.15 Decisions tab"), ("plan", "v4 gate records")],
    )
    for x in OV_MIDS:
        cv.path(
            f"M{x},{OV_TOP + OV_BH + 4} V{top - 12}",
            C["gate"],
            "m-ink",
            dash="5 4",
            sw=2,
            marker_start="m-ink",
        )
    cv.text(OV_MIDS[0] + 10, OV_TOP + OV_BH + 21, "questions, answers", 11.5, C["gate"], "bold")


OV_BLOCKS = [
    {
        "x": OV_MIDS[0] - 195,
        "w": 390,
        "style": "light",
        "color": C["sa"],
        "icon": "spec",
        "kicker": "STATIONS 1–4",
        "title": "Specification Design",
        "status": ("part", "partly · 2 of 4 built"),
        "steps": [
            ("part", "1 Plan"),
            ("plan", "2 Design · v0.19"),
            ("done", "3 Issues"),
            ("done", "4 Test plan"),
        ],
        "agent": "/test-plan, /generate-issues, /upload-issues",
        "docs": ["ROADMAP.md", "vA.B-testing.md", "vA.B-issues.md", "GitHub issues"],
        "gates": [("part", "G1 · decisions due"), ("none", "G2–G4 not planned")],
    },
    {
        "x": OV_MIDS[1] - 195,
        "w": 390,
        "style": "dark",
        "color": C["ai_soft"],
        "icon": "robot",
        "kicker": "STATIONS 5–6",
        "title": "AI Software Factory",
        "status": ("part", "partly · 1 of 2 built"),
        "steps": [("part", "5 Build: an issue per fork, in waves"), ("done", "6 Review of the phase")],
        "agent": "/execute-issues, /review-and-fix-issues",
        "docs": ["one commit per issue", "execution-report.md", "code-review.md"],
        "gates": [("none", "G5–G6 not planned")],
        "gate_note": "lint and tests are the gates",
    },
    {
        "x": OV_MIDS[2] - 185,
        "w": 370,
        "style": "light",
        "color": C["release"],
        "icon": "rocket",
        "kicker": "STATIONS 7–9",
        "title": "Deploy & Test",
        "status": ("part", "partly · 2 of 3 built"),
        "steps": [("done", "7 Owner's trial"), ("done", "8 Release"), ("plan", "9 Deploy & Test · v7")],
        "agent": "/owner-trial, /release-version",
        "docs": ["vA.B-testing.md", "RELEASE.txt", "tag vA.B.0"],
        "gates": [("done", "G7"), ("part", "G8"), ("plan", "G9 · v7")],
    },
]


OV_PROJECT = [  # the project's inputs, top to bottom: icon, title, where, what, status, colour
    ("map", "Roadmap", "ROADMAP.md", "the versions v0–v7, phase by phase", ("done", "built"), C["project"]),
    (
        "architecture",
        "Architecture",
        "ARCHITECTURE.md",
        "with CONTRACTS, ACCESS, UX",
        ("done", "built"),
        C["project"],
    ),
    (
        "kanban",
        "Backlog",
        "no Jira: GitHub (D-003)",
        "bug logs, open decisions, features/",
        ("part", "partly"),
        C["jira"],
    ),
]
OV_CARD_H, OV_CARD_GAP = 88, 21


def ov_project(cv, x, w):
    """The project's three inputs, stacked: the roadmap, the architecture, the backlog."""
    for i, (name, title, where, what, (st, label), color) in enumerate(OV_PROJECT):
        y = OV_TOP + i * (OV_CARD_H + OV_CARD_GAP)
        cv.rect(x, y, w, OV_CARD_H, "#ffffff", rx=14, sw=0, shadow=True)
        cv.rect(x, y, 5, OV_CARD_H, color, rx=2.5, sw=0)
        cv.circle(x + 32, y + 44, 21, "#ffffff", color, sw=2.4)
        icon(cv, name, x + 32, y + 44, color, scale=0.52, width=3.4)
        cv.text(x + 62, y + 29, title, 15, C["ink"], "bold")
        if where.endswith(".md"):
            doc_chip(cv, x + 62, y + 38, where, h=22, size=10.5, centre=False)
        else:
            cv.text(x + 62, y + 54, where, 12, C["jira"], "bold")
        cv.text(x + 62, y + 77, what, 11.5, C["muted"])
        status_tag(cv, x + w - 10, y - 10, st, right=True, text=label)


def ov_block(cv, b):
    x, w, top, h = b["x"], b["w"], OV_TOP, OV_BH
    dark = b["style"] == "dark"
    ink, kc = ("#ffffff", b["color"]) if dark else (C["ink"], b["color"])
    if dark:
        cv.rect(x, top, w, h, "url(#fac)", rx=18, sw=0, shadow=True)
    else:
        cv.rect(x, top, w, h, "#ffffff", rx=18, sw=0, shadow=True)
        cv.rect(x, top, w, 6, b["color"], rx=3, sw=0)
    st, label = b["status"]
    status_tag(cv, x + w - 16, top - 11, st, right=True, text=label, size=11.5, h=22)
    cv.text(x + 18, top + 32, b["kicker"], 11.5, kc, "bold")
    icon(cv, b["icon"], x + w - 34, top + 40, kc, scale=0.7, width=3)
    cv.text(x + 18, top + 60, b["title"], 19, ink, "bold")
    sx, sy = x + 18, top + 74
    for st, label in b["steps"]:
        tw = tag_width(st, label, 11)
        if sx + tw > x + w - 60:
            sx, sy = x + 18, sy + 26
        if dark:
            cv.rect(sx - 1.5, sy - 1.5, tw + 3, 23, "#ffffff", rx=11.5, sw=0)
        sx += status_tag(cv, sx, sy, st, text=label) + 6
    aw = ai_chip(cv, x + 18, top + 132, b["agent"], size=12, h=26)
    if dark:  # an outline, so the chip shows on the dark block
        cv.rect(x + 18, top + 132, aw, 26, "none", C["ai_soft"], rx=13, sw=1.4)
    dx, dy = x + 18, top + 170
    for doc in b["docs"]:
        dw = 34 + len(doc) * 11 * 0.61
        if dx + dw > x + w - 18:
            dx, dy = x + 18, dy + 30
        dx += doc_chip(cv, dx, dy, doc, h=24, size=11, centre=False) + 8
    py = top + h - 34
    avatar(cv, x + 32, py, "OWN", r=14)
    cv.text(x + 52, py + 4.5, "owner", 12.5, ink, "bold")
    gx = x + 52 + text_width("owner", 12.5, True) + 10
    for st, label in b["gates"]:
        if dark:
            cv.rect(gx - 1.5, py - 11.5, tag_width(st, label) + 3, 23, "#ffffff", rx=11.5, sw=0)
        gx += status_tag(cv, gx, py - 10, st, text=label) + 6
    if b.get("gate_note"):
        cv.text(gx + 2, py + 4.5, b["gate_note"], 12, "#dbe4ff" if dark else C["muted"])


def ov_key(cv, x, ky):
    x += ai_chip(cv, x, ky, "/skill") + 8
    cv.text(x, ky + 16.5, "a skill does the work", 12.5, C["text"])
    x += text_width("a skill does the work", 12.5) + 24
    avatar(cv, x + 12, ky + 12, "OWN", r=13)
    cv.text(x + 32, ky + 16.5, "the owner approves", 12.5, C["text"])
    x += 32 + text_width("the owner approves", 12.5) + 24
    x += gate_pill(cv, x, ky, "G1", size=12) + 8
    cv.text(x, ky + 16.5, "a quality gate", 12.5, C["text"])
    x += text_width("a quality gate", 12.5) + 24
    x += doc_chip(cv, x, ky, "vA.B-issues.md", h=24, size=11, centre=False) + 8
    cv.text(x, ky + 16.5, "a document", 12.5, C["text"])


def overview_svg():
    cv = Canvas()
    cv.rect(0, 0, OV_W, OV_H, "url(#bg)", rx=0, sw=0)
    cv.text(40, 50, "Praxora's SDLC at a glance: the target, and where Praxora stands", 30, C["ink"], "bold")
    cv.text(
        40,
        80,
        "The target of docs/ai-sdlc, each part marked as Praxora has it on 2026-12-10 (v0.6.0 released, v0.7 "
        "in its trial). The skills of /ship-phase do the work; the owner, who holds every role, steers it.",
        14.5,
        C["muted"],
    )
    ov_monitor(cv, 112, 76)
    ov_project(cv, 40, 250)
    for b in OV_BLOCKS:
        ov_block(cv, b)
    tracker_top = OV_TOP + OV_BH + 40
    ov_tracker(cv, tracker_top, 74)
    mid = OV_TOP + OV_BH / 2
    for x1, x2 in ((720, 760), (1150, 1190)):
        cv.path(f"M{x1 + 3},{mid} H{x2 - 5}", C["text"], "m-ink", sw=3)
    # the roadmap gives the next phase; the architecture says how to build it
    step = OV_CARD_H + OV_CARD_GAP
    cv.path(f"M293,{OV_TOP + OV_CARD_H / 2} H325", C["text"], "m-ink", sw=3)
    cv.path(f"M293,{OV_TOP + step + OV_CARD_H / 2} H325", C["project"], "m-ink", sw=2, dash="6 4")
    # the owner plans the backlog's items into the roadmap
    by, ry = OV_TOP + 2 * step + OV_CARD_H / 2, OV_TOP + OV_CARD_H / 2
    cv.path(f"M38,{by} H24 V{ry} H37", ROLES["OWN"][1], "m-OWN", dash="6 4", sw=2)
    rotated_chip(cv, 24, (by + ry) / 2, "owner plans", ROLES["OWN"][1], ROLES["OWN"][2], size=10.5, h=18)
    # what the owner finds in daily use goes back to the backlog
    bot, ry = OV_TOP + OV_BH, tracker_top + 74 + 34
    cv.path(f"M{OV_X1 + 2},{mid} H1584 V{ry} H230 V{bot + 5}", C["loop"], "m-loop", dash="8 5", sw=2.4)
    label = "L5 · what the owner finds in daily use goes to the bug log, then to an issue of the next phase"
    lw = chip_width(label, 12.5)
    lx = 900 - lw / 2
    cv.chip(lx, ry - 13, label, C["loop"], C["loop_fill"], size=12.5, h=26)
    status_tag(cv, lx + lw + 8, ry - 11, "part", text="partly: no tests in an environment")
    # change requests come in at any time
    cy = ry + 38
    cv.rect(40, cy, 560, 68, C["po_fill"], C["po"], rx=12, sw=1.6)
    avatar(cv, 66, cy + 34, "OWN", r=14)
    cv.text(90, cy + 22, "Change requests, at any time", 13.5, C["po"], "bold")
    cv.text(
        90,
        cy + 41,
        [
            "a bug: vA.B-bugs.md, then an issue of the next phase; a missing function:",
            "an open decision. Not built: the Impact agent, the triage and its routes.",
        ],
        12,
        C["text"],
        lh=16,
    )
    status_tag(cv, 590, cy - 10, "part", right=True, text="partly")
    cv.path(f"M120,{cy - 2} V{bot + 5}", C["po"], "m-PO", dash="6 4", sw=2)
    # the key: the marks, then the statuses
    ov_key(cv, 650, cy - 2)
    status_key(cv, 650, cy + 36, size=12.5)
    # every step leaves a trace
    ty = cy + 90
    cv.rect(40, ty, 1520, 44, "#ffffff", "#dee2e6", rx=12, sw=1)
    cv.text(58, ty + 27, "Every step leaves a trace:", 13, C["ink"], "bold")
    x = 58 + text_width("Every step leaves a trace:", 13, True) + 18
    x += doc_chip(cv, x, ty + 10, "a document in git", h=24, size=11, centre=False) + 14
    x += cv.chip(x, ty + 10, "an issue on GitHub", C["jira"], C["jira_fill"], size=11.5, h=24) + 14
    lw = len("an event in the run's log") * 11 * 0.61 + 18
    cv.rect(x, ty + 10, lw, 24, C["code_bg"], rx=6, sw=0)
    cv.text(x + 9, ty + 26.5, "an event in the run's log", 11, C["code_head"], family=MONO)
    x += lw + 14
    x += gate_pill(cv, x, ty + 10, "a decision record per answer", size=11.5) + 14
    cv.text(
        x,
        ty + 27,
        "The monitor shows the run live; reconcile checks it against git and the hooks' events.",
        12.5,
        C["muted"],
    )
    return svg_document(OV_W, OV_H, "Praxora's SDLC at a glance", cv.items)


# ================================================================ 1. the flow

FL_W = 1600
ST_R = 40
BX0, BX1 = 240, 1560  # the bands, right of the backlog
BL_X0, BL_X1 = 40, 220  # the backlog
DEF_TOP, BAND_H = 160, 420
FAC_TOP, FAC_H = DEF_TOP + BAND_H + 52, 372
DEL_TOP = FAC_TOP + FAC_H + 52
CR_TOP, CR_H = DEL_TOP + BAND_H + 24, 262
CTRL_TOP, CTRL_H = CR_TOP + CR_H + 24, 300
CARDS_TOP = CTRL_TOP + CTRL_H + 24
FL_H = CARDS_TOP + 300 + 112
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

# A station: the skill that does it in Praxora, the document it writes, the target's roles, which the owner
# holds, and its quality gate; each with its status.
DEFINE = [
    {
        "n": 1,
        "icon": "spec",
        "title": "Plan",
        "skill": "the owner, with Claude",
        "doc": "ROADMAP.md § vA.B",
        "roles": ["PO"],
        "status": ("part", "partly · written by hand"),
        "gate": "G1 · Scope",
        "gate_status": ("part", "decisions due"),
    },
    {
        "n": 2,
        "icon": "architecture",
        "title": "Design",
        "skill": "/design-options",
        "doc": "*-design.md",
        "roles": ["SA"],
        "status": ("plan", "v0.19 Design options"),
        "gate": "G2 · Design",
        "gate_status": ("plan", "v4.4"),
    },
    {
        "n": 3,
        "icon": "split",
        "title": "Issues (stories)",
        "skill": "/generate-issues · /upload-issues",
        "doc": "vA.B-issues.md · GitHub",
        "roles": ["PO", "SA"],
        "status": ("done", "built · no tasks inside"),
        "gate": "G3 · Story map",
        "gate_status": ("none", "not planned"),
    },
    {
        "n": 4,
        "icon": "checklist",
        "title": "Test plan",
        "skill": "/test-plan",
        "doc": "vA.B-testing.md § plan",
        "roles": ["QE"],
        "status": ("done", "built · runs before 3"),
        "gate": "G4 · Test plan",
        "gate_status": ("none", "not planned"),
    },
]
DELIVER = [
    {
        "n": 7,
        "icon": "accept",
        "title": "Owner's trial",
        "skill": "/owner-trial",
        "doc": "vA.B-testing.md § trial",
        "roles": ["PO", "QE"],
        "status": ("done", "built · before 6"),
        "gate": "G7 · Accepted",
        "gate_status": ("done", "built"),
    },
    {
        "n": 8,
        "icon": "tag",
        "title": "Release",
        "skill": "/release-version",
        "doc": "RELEASE.txt · v0.6.0",
        "roles": ["PO", "ENG"],
        "status": ("done", "built"),
        "gate": "G8 · Release",
        "gate_status": ("part", "partly · v4.3"),
    },
    {
        "n": 9,
        "icon": "rocket",
        "title": "Deploy & Test",
        "skill": "Deploy agent",
        "doc": "deploy report",
        "roles": ["ENG", "QE"],
        "status": ("plan", "v7 Deployment"),
        "gate": "G9 · Verified",
        "gate_status": ("plan", "v7.2"),
    },
]
BACKLOG_ITEMS = [
    ("Phase outlines", "#7048e8"),
    ("Bug logs", "#e03131"),
    ("Open decisions", "#212529"),
    ("features/", "#e8590c"),
]

# The factory as one block: (icon or role, title, text, gate or None, status)
FAC_TILES = [
    (
        "split",
        "Waves",
        "the issues with no open dependency run at the same time",
        None,
        ("done", "built"),
    ),
    (
        "robot",
        "A fork per issue",
        "a forked session for each issue, in its own git worktree; no agents per task",
        None,
        ("part", "partly"),
    ),
    (
        "checklist",
        "Gates",
        "ruff and pytest on each issue and after each merge; two attempts",
        None,
        ("done", "built"),
    ),
    (
        "magnifier",
        "Review 1 · AI",
        "a fresh reviewer for each issue: criteria, design, security, tests",
        None,
        ("plan", "v5.3"),
    ),
    (
        "ENG",
        "Review 2 · person",
        "a pull request for each issue; today each issue is merged to main",
        ("G5", "none", "not planned"),
        ("none", "not planned"),
    ),
    (
        "layers",
        "Phase review",
        "/review-and-fix-issues after the owner's trial; /test-audit on a full check",
        ("G6", "none", "not planned"),
        ("done", "built"),
    ),
]
FAC_DOCS = [
    "commit PRAX-### per issue",
    "vA.B-execution-report.md",
    "vA.B-code-review.md",
    "vA.B-testing.md § audit",
]

# Change requests: where one comes from, and its routes (type, where it belongs, what happens, stations,
# status)
CR_SOURCE = "a bug the owner finds in daily use, or a function that is missing"
CR_IMPACT = "the issues, design, contracts and tests it touches; its size; a bug or a new story"
CR_TRIAGE = "the owner chooses alone: the next phase, a named phase, or a patch"
CR_ROUTES = [
    (
        "BUG",
        "in the phase being built",
        "a failed check of the owner's trial, fixed in the trial as F1, F2 …",
        [5],
        "part",
    ),
    (
        "BUG",
        "in a released version",
        "vA.B-bugs.md: an issue of the next phase, or a patch A.B.C (D-050)",
        [5, 8],
        "part",
    ),
    (
        "STORY",
        "inside the current phase",
        "not built: G1 and G3 again, the test plan updated, the next wave",
        [1, 3, 4, 5],
        "none",
    ),
    (
        "STORY",
        "for a later phase",
        "an open decision or a features/ file, until a roadmap phase names it",
        ["Backlog"],
        "part",
    ),
]

GITHUB_LINES = [
    ([3], "/upload-issues creates them, with labels and dependency comments"),
    ([5], "/execute-issues closes each one once its commit is merged"),
    ([7], "a failed check of the trial is a failure record, not an issue"),
    ([8], "the release is a git tag and RELEASE.txt, not a GitHub release"),
]
CHANGELOG = [  # the head of RELEASE.txt's 0.6.0 entry, shortened
    ("head", "Version 0.6.0 (2026-12-08)"),
    ("text", "- Phase v0.6 Chat: text only (PRAX-021)"),
    ("text", "- Markdown and highlighted code (PRAX-022)"),
    ("text", "- The Chat tab connected (PRAX-023)"),
    ("key", "- Code review fixes (D-067, D-068)"),
    ("text", "- The owner's trial: checks 1-7 confirmed"),
    ("text", "- Format change: ~/.praxora/settings.json"),
]


def loop_chip(cv, x, y, label, status, size=12, h=24):
    """A feedback loop's chip with its status's mark at its right end; return its width."""
    w = chip_width(label, size) + 16
    opened = faded(cv, status)
    cv.rect(x, y, w, h, C["loop_fill"], C["loop"], rx=h / 2, sw=1.4)
    cv.text(x + (w - 16) / 2, y + h / 2 + size * 0.36, label, size, C["loop"], "bold", anchor="middle")
    unfade(cv, opened)
    status_mark(cv, x + w - 13, y + h / 2, status, STATUS[status][1], r=h * 0.3)
    return w


def station(cv, cx, cy, st):
    """The station's circle, its status, then its skill, the document it writes, the people and the gate."""
    color = STATION_COLOR[st["n"]]
    status, label = st["status"]
    opened = faded(cv, status)
    cv.rect(cx - 140, cy + 78, 280, 232, "#f8fafc", "#e9ecef", rx=14, sw=1)
    cv.circle(cx, cy, ST_R, "#ffffff", color, sw=4, shadow=True)
    icon(cv, st["icon"], cx, cy, color, scale=0.9)
    cv.badge(cx + 30, cy - 30, st["n"], color)
    cv.text(cx, cy + 64, st["title"], 16, C["ink"], "bold", anchor="middle")
    w = pill_width(st["skill"], 12, icon_space=29)
    ai_chip(cv, cx - w / 2, cy + 118, st["skill"], h=26)
    cv.path(f"M{cx},{cy + 146} V{cy + 155}", C["faint"], "m-slate", sw=1.8)
    doc_chip(cv, cx, cy + 158, st["doc"])
    cv.path(f"M{cx},{cy + 186} V{cy + 195}", C["faint"], "m-slate", sw=1.8)
    person_row(cv, cx, cy + 212, "OWN")
    lead = "holds the target's role:"
    total = text_width(lead, 11.5) + 6 + len(st["roles"]) * 22
    x = cx - total / 2
    cv.text(x, cy + 240, lead, 11.5, C["muted"])
    x += text_width(lead, 11.5) + 6
    for role in st["roles"]:
        avatar(cv, x + 9, cy + 236, role, r=9)
        x += 22
    gs, gl = st["gate_status"]
    gw = pill_width(st["gate"], 12)
    gx = cx - (gw + 6 + tag_width(gs, gl)) / 2
    gate_pill(cv, gx, cy + 264, st["gate"])
    unfade(cv, opened)
    status_tag(cv, gx + gw + 6, cy + 266, gs, text=gl)
    status_tag(cv, cx - tag_width(status, label) / 2, cy + 88, status, text=label)


def band(cv, top, label):
    cv.rect(BX0, top, BX1 - BX0, BAND_H, "#ffffff", rx=20, sw=0, shadow=True)
    cv.text(BX0 + 24, top + 30, label, 12, C["muted"], "bold")


def flow_svg():
    cv = Canvas()
    cv.rect(0, 0, FL_W, FL_H, "url(#bg)", rx=0, sw=0)
    cv.text(
        40, 52, "Praxora's SDLC: a phase's way through the factory, station by station", 30, C["ink"], "bold"
    )
    cv.text(
        40,
        80,
        "The target's stations, each with the skill of /ship-phase that does it in Praxora, the document it "
        "writes and its quality gate, and the status of each: built, partly built, planned or not planned.",
        15,
        C["muted"],
    )
    x = 40
    cv.text(x, 122, "Roles", 13, C["muted"], "bold")
    x += 50
    cv.add(f'<g opacity="{FADED}">')
    for role in TARGET_ROLES:
        x += role_pill(cv, x, 105, role) + 8
    cv.add("</g>")
    x += status_tag(cv, x, 107, "none", text="four roles: not planned (D-004)") + 16
    x += role_pill(cv, x, 105, "OWN") + 8
    x += ai_chip(cv, x, 105, "/ship-phase skills") + 10
    cv.text(x, 122, "do the stations; the owner holds every role", 13, C["muted"])

    project_column(cv)

    # define the phase: stations 1-4, left to right
    band(cv, DEF_TOP, "SPECIFICATION DESIGN  ·  STATIONS 1–4  ·  A SKILL DRAFTS, THE OWNER APPROVES")
    cv.path(f"M{BL_X1 + 2},{DEF_Y} H{DEF_X[0] - ST_R - 8}", C["text"], "m-ink", sw=3)
    cv.text(
        (BL_X1 + DEF_X[0] - ST_R) / 2, DEF_Y - 10, "the next phase", 12, C["muted"], "bold", anchor="middle"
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
        "ready: ROADMAP.md § vA.B, vA.B-testing.md, vA.B-issues.md, the issues on GitHub",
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
        "the phase's build, merged to main; the review (6) follows the trial (7)",
        12.5,
        C["muted"],
        "bold",
        anchor="end",
    )

    # deliver: stations 7-9, right to left, back into the backlog
    band(cv, DEL_TOP, "DEPLOY & TEST  ·  STATIONS 7–9  ·  A SKILL PREPARES, THE OWNER APPROVES")
    for a, b in zip(DEL_X, DEL_X[1:], strict=False):
        cv.path(f"M{a - ST_R - 6},{DEL_Y} H{b + ST_R + 8}", C["faint"], "m-slate", sw=3.5)
    for cx, st in zip(DEL_X, DELIVER, strict=True):
        station(cv, cx, DEL_Y, st)
    cv.path(f"M{DEL_X[2] - ST_R - 6},{DEL_Y} H{BL_X1 + 4}", C["loop"], "m-loop", dash="9 6", sw=3)
    loop_chip(cv, BX0 + 8, DEL_Y - 44, "L5 · bugs, new needs", "part")

    # L4: a failed check of the trial goes back into the factory
    cv.path(
        f"M{DEL_X[0] + ST_R + 4},{DEL_Y} H1535 V{FAC_TOP + FAC_H + 5}",
        C["loop"],
        "m-loop",
        dash="8 5",
        sw=2.6,
    )
    loop_chip(cv, 1356, DEL_Y + 10, "L4 · failed check → fix", "done")

    change_band(cv, CR_TOP)
    tracker_card(cv, BL_X0, CTRL_TOP, 750, CTRL_H)
    monitor_card(cv, BL_X0 + 770, CTRL_TOP, BX1 - BL_X0 - 770, CTRL_H)

    # the cards
    w = (BX1 - BL_X0 - 40) // 3
    github_card(cv, BL_X0, CARDS_TOP, w)
    release_card(cv, BL_X0 + w + 20, CARDS_TOP, w)
    logging_card(cv, BL_X0 + 2 * (w + 20), CARDS_TOP, w)

    flow_key(cv, CARDS_TOP + 340)
    status_key(cv, BL_X0, CARDS_TOP + 366)
    return svg_document(FL_W, FL_H, "Praxora's SDLC: a phase's way through the factory", cv.items)


ROADMAP_PHASES = [
    ("v0.6 Chat: text only", "PRAX-021 · 022 · 023", "released"),
    ("v0.7 Chat: tools", "PRAX-024 … 029", "in its trial"),
    ("v0.8 Files", None, None),
]
ARCH_TEXT = "the components, the contracts, the access table, and the pipeline's rules in .claude/pipeline/"
ROADMAP_TEXT = "the versions v0–v7 and their phases, in order; a phase is written in full before its version"


def project_card(cv, top, h, color, name, title, sub, status=("done", "built")):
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
    status_tag(cv, x0 + w - 10, top - 10, status[0], right=True, text=status[1])
    return x0, w, cx


def project_column(cv):
    """The project's inputs beside the bands: the roadmap, the architecture and the backlog."""
    # the roadmap: what comes next, at the level of the define band
    top, h = DEF_TOP, BAND_H
    x0, w, cx = project_card(cv, top, h, C["project"], "map", "Roadmap", "ROADMAP.md")
    cv.text(cx, top + 166, wrap(ROADMAP_TEXT, w - 28, 12), 12, C["text"], anchor="middle", lh=15)
    y = top + 246
    for phase, issues, state in ROADMAP_PHASES:
        rh = 52 if issues else 27
        cv.rect(x0 + 14, y, w - 28, rh, "#ffffff", "#dee2e6", rx=8, sw=1.2)
        cv.text(x0 + 24, y + 18.5, phase, 12, C["ink"], "bold")
        if issues:
            cv.text(x0 + 24, y + 33, issues, 11, C["muted"])
            cv.text(x0 + 24, y + 46, state, 11, C["release"] if state == "released" else C["po"], "bold")
        y += rh + 5
    avatar(cv, x0 + 30, top + h - 24, "OWN", r=12)
    cv.text(x0 + 50, top + h - 19.5, "keeps its order", 12, C["muted"], "bold")

    # the architecture: how to build, at the level of the factory
    top, h = FAC_TOP, FAC_H
    x0, w, cx = project_card(cv, top, h, C["project"], "architecture", "Architecture", "ARCHITECTURE.md")
    cv.text(cx, top + 166, wrap(ARCH_TEXT, w - 28, 12), 12, C["text"], anchor="middle", lh=15)
    person_row(cv, cx, top + h - 26, "OWN", size=12)
    cv.path(f"M{x0 + w + 2},{top + h / 2} H{BX0 - 3}", C["project"], "m-ink", sw=2.4)

    # the backlog: everything not yet planned, at the level of the deliver band
    top, h = DEL_TOP, BAND_H
    x0, w, cx = project_card(
        cv, top, h, C["jira"], "kanban", "Backlog", "no Jira (D-003)", ("part", "partly")
    )
    y = top + 142
    for label, color in BACKLOG_ITEMS:
        cv.rect(x0 + 16, y, w - 32, 28, "#ffffff", "#dee2e6", rx=8, sw=1.2)
        cv.rect(x0 + 16, y, 6, 28, color, rx=3, sw=0)
        cv.text(x0 + 32, y + 19, label, 12.5, color, "bold")
        y += 35
    person_row(cv, cx, y + 22, "OWN")
    cv.text(
        cx,
        y + 54,
        ["orders it, and plans", "its items into the roadmap"],
        12,
        C["muted"],
        anchor="middle",
        lh=15,
    )

    # the owner plans the backlog's items into the roadmap
    by, ry = DEL_TOP + 70, DEF_TOP + 300
    own, own_fill = ROLES["OWN"][1], ROLES["OWN"][2]
    cv.path(f"M{BL_X0 - 2},{by} H22 V{ry} H{BL_X0 - 3}", own, "m-OWN", dash="7 5", sw=2.2)
    rotated_chip(cv, 22, (by + ry) / 2, "the owner plans the next phases", own, own_fill, size=12, h=24)


def change_band(cv, top):
    x0 = BL_X0
    cv.rect(x0, top, BX1 - x0, CR_H, "#ffffff", rx=20, sw=0, shadow=True)
    cv.text(
        x0 + 24, top + 30, "CHANGE REQUESTS  ·  AT ANY TIME: A BUG OR A WHOLE STORY", 12, C["muted"], "bold"
    )
    pc, bw, bh = top + 146, 210, 124
    by = pc - bh / 2
    xs = [x0 + 24, x0 + 264, x0 + 504]
    # the request: from the owner
    x = xs[0]
    cv.rect(x, by, bw, bh, C["po_fill"], C["po"], rx=14, sw=1.6, shadow=True)
    avatar(cv, x + 22, by + 28, "OWN", r=12)
    cv.text(x + 44, by + 33, "Change request", 14, C["ink"], "bold")
    cv.text(x + 14, by + 60, wrap(CR_SOURCE, bw - 28, 12), 12, C["text"], lh=15)
    status_tag(cv, x + bw - 10, by - 10, "part", right=True, text="partly · the bug log")
    # the impact, analysed by an agent: not planned
    x = xs[1]
    cv.add(f'<g opacity="{FADED}">')
    cv.rect(x, by, bw, bh, "url(#fac)", C["ai_dark"], rx=14, sw=0, shadow=True)
    icon(cv, "robot", x + 26, by + 29, "#ffffff", scale=0.55, width=3.6)
    cv.text(x + 48, by + 33, "Impact agent", 14, "#ffffff", "bold")
    cv.text(x + 14, by + 60, wrap(CR_IMPACT, bw - 28, 12), 12, "#dbe4ff", lh=15)
    cv.add("</g>")
    status_tag(cv, x + bw - 10, by - 10, "none", right=True)
    # the triage: the owner alone, with no record of its own
    x = xs[2]
    cv.add(f'<g opacity="{FADED}">')
    cv.rect(x, by, bw, bh, C["sa_fill"], C["sa"], rx=14, sw=1.6, shadow=True)
    avatar(cv, x + 22, by + 28, "OWN", r=12)
    cv.text(x + 44, by + 33, "Triage", 14, C["ink"], "bold")
    cv.text(x + 14, by + 60, wrap(CR_TRIAGE, bw - 28, 12), 12, C["text"], lh=15)
    cv.add("</g>")
    status_tag(cv, x + bw - 10, by - 10, "none", right=True)
    for a, b in zip(xs, xs[1:], strict=False):
        cv.path(f"M{a + bw},{pc} H{b - 3}", C["text"], "m-ink", sw=2)
    # a change request is a backlog item
    cv.path(f"M{xs[0]},{by + 22} H{x0 + 12} V{top - 22}", C["po"], "m-PO", dash="6 4", sw=1.8)
    # the routes
    rx0, rh = x0 + 760, 40
    rw = BX1 - 24 - rx0
    for i, (kind, where, what, stations, status) in enumerate(CR_ROUTES):
        y = top + 50 + i * 50
        cv.path(f"M{xs[2] + bw},{pc} H{rx0 - 24} V{y + rh / 2} H{rx0 - 3}", C["sa"], "m-SA", sw=1.6)
        opened = faded(cv, status)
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
        unfade(cv, opened)
        status_tag(cv, bx - 2, y + 10, status, right=True)


def factory_block(cv, x0, y0, w, h):
    cv.rect(x0, y0, w, h, "url(#fac)", rx=22, sw=0, shadow=True)
    cv.circle(x0 + 48, y0 + 46, 26, "#ffffff")
    icon(cv, "robot", x0 + 48, y0 + 48, C["ai_dark"], scale=0.8, width=3)
    cv.text(x0 + 88, y0 + 42, "AI Software Factory: /execute-issues and the review", 24, "#ffffff", "bold")
    cv.text(
        x0 + 88,
        y0 + 66,
        [
            "Each issue runs in a forked session in its own git worktree, in waves; the issues are merged "
            "one at a time and the gates",
            "run again. No person passes G5 or G6: lint and the tests are the gates, and the review of the "
            "phase comes after the owner's trial.",
        ],
        13,
        C["ai_soft"],
        lh=17,
    )
    cv.text(
        x0 + w - 24, y0 + 42, "stations 5 and 6  ·  inside: diagram 2", 13, C["ai_soft"], "bold", anchor="end"
    )
    n = len(FAC_TILES)
    gap, ty, th = 20, y0 + 134, 150
    tw = (w - 48 - (n - 1) * gap) // n
    xs = [x0 + 24 + i * (tw + gap) for i in range(n)]
    for (lo, hi), label in (((0, 4), "5 · BUILD EACH ISSUE, IN PARALLEL"), ((5, 5), "6 · PHASE REVIEW")):
        a, b = xs[lo] + 4, xs[hi] + tw - 4
        cv.path(f"M{a},{ty - 18} V{ty - 24} H{b} V{ty - 18}", "#8c9eff", sw=1.4)
        cv.text((a + b) / 2, ty - 30, label, 11.5, C["ai_soft"], "bold", anchor="middle")
    for i, (x, (name, title, body, gate, (status, label))) in enumerate(zip(xs, FAC_TILES, strict=True)):
        opened = faded(cv, status)
        cv.add(
            f'<rect x="{x}" y="{ty}" width="{tw}" height="{th}" rx="14" fill="#ffffff" fill-opacity="0.09" '
            f'stroke="#ffffff" stroke-opacity="0.3" stroke-width="1.2"/>'
        )
        if name in ROLES:
            avatar(cv, x + 26, ty + 30, name, r=14)
        else:
            icon(cv, name, x + 26, ty + 30, "#ffffff", scale=0.6, width=3.4)
        cv.text(x + 48, ty + 35, title, 13, "#ffffff", "bold")
        cv.text(x + 14, ty + 60, wrap(body, tw - 28, 12), 12, "#dbe4ff", lh=15)
        gw = 0
        if gate:
            gw = gate_pill(cv, x + 14, ty + th - 32, gate[0], size=11, h=22, light=True)
        unfade(cv, opened)
        if gate:
            status_tag(cv, x + 14 + gw + 6, ty + th - 31, gate[1], text=gate[2])
        status_tag(cv, x + tw - 10, ty - 10, status, right=True, text=label)
        if i:
            gx = x - gap / 2
            cv.path(
                f"M{gx - 3},{ty + th / 2 - 7} L{gx + 4},{ty + th / 2} L{gx - 3},{ty + th / 2 + 7}",
                "#ffffff",
                sw=2.4,
            )
    cy = ty + th + 10
    mid = (xs[0] + xs[1] + tw) / 2
    label = "blocked → the owner answers"
    cw = 30 + chip_width(label, 12) - 4
    cv.rect(mid - cw / 2, cy, cw, 24, C["po_fill"], C["po"], rx=12, sw=1.4)
    avatar(cv, mid - cw / 2 + 13, cy + 12, "OWN", r=10)
    cv.text(mid - cw / 2 + 28, cy + 16.3, label, 12, C["po"], "bold")
    loops = [
        ((2, 2), "L1 · red check → fix", "done"),
        ((3, 4), "L2 · review findings → rework", "none"),
        ((5, 5), "L3 · finding → fix", "done"),
    ]
    for (lo, hi), label, status in loops:
        mid = (xs[lo] + xs[hi] + tw) / 2
        loop_chip(cv, mid - (chip_width(label, 12) + 16) / 2, cy, label, status)
    dy = cy + 38
    cv.text(xs[0], dy + 16, "WRITES", 11, C["ai_soft"], "bold")
    dx = xs[0] + 62
    for label in FAC_DOCS:
        dx += doc_chip(cv, dx, dy, label, h=24, centre=False) + 10


def card_head(cv, x, y, w, name, color, title, sub, status=None):
    cv.rect(x, y, w, 300, "#ffffff", rx=18, sw=0, shadow=True)
    cv.rect(x, y, w, 6, color, rx=3, sw=0)
    cv.circle(x + 36, y + 42, 24, "#ffffff", color, sw=2.2)
    icon(cv, name, x + 36, y + 42, color, scale=0.72, width=3.2)
    cv.text(x + 70, y + 38, title, 17, C["ink"], "bold")
    cv.text(x + 70, y + 58, sub, 12.5, C["muted"])
    if status:
        status_tag(cv, x + w - 14, y - 10, status[0], right=True, text=status[1])


def github_card(cv, x, y, w):
    card_head(
        cv,
        x,
        y,
        w,
        "kanban",
        C["jira"],
        "GitHub: issues and labels",
        "Issues on GitHub, not in Jira (D-003); code in git",
        ("done", "built · GitHub, not Jira"),
    )
    cx = x + 20
    for label, color in (
        ("vA.B::phase", "#2f9e44"),
        ("vA.B::size:L", "#e03131"),
        ("vA.B::area:web", C["jira"]),
        ("PRAX-###", "#495057"),
    ):
        cx += cv.chip(cx, y + 78, label, color, "#ffffff", size=11.5) + 6
    cx = x + 20
    for i, (label, color, fill) in enumerate(
        (("Open", "#495057", "#f1f3f5"), ("Closed", C["release"], "#ebfbee"))
    ):
        if i:
            cv.path(f"M{cx - 2},{y + 129} h14", C["faint"], "m-slate", sw=2)
            cx += 18
        cx += cv.chip(cx, y + 116, label, color, fill, size=12) + 4
    cv.add(f'<g opacity="{FADED}">')
    cx += 22
    for label, color, fill in (
        ("In Progress", C["jira"], C["jira_fill"]),
        ("AI review", C["ai_dark"], C["ai_fill"]),
        ("Code review", C["eng"], C["eng_fill"]),
    ):
        cx += cv.chip(cx, y + 116, label, color, fill, size=12) + 4
    cv.add("</g>")
    cv.text(x + 20, y + 168, "An issue's progress is in the run's events, not in its status.", 12, C["muted"])
    ly = y + 204
    for stations, line in GITHUB_LINES:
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
        "Release: version and release notes",
        "Every phase ships as its own version, after its trial",
        ("done", "built"),
    )
    cx = x + 20
    for label in ("phase v0.6 → 0.6.0", "fix → 0.6.1"):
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
    ("GATE", "a gate G1–G9 passed, and why", "plan", "v4.4"),
    ("QUESTION", "a fork's question, answered", "done", None),
    ("TRIAGE", "a change request's route", "none", None),
    ("WAIVER", "a waived check, a held finding", "done", None),
    ("RUN", "the run's plan; resume or new", "done", None),
    ("FEATURE", "a missing function: add it?", "done", None),
]


def tracker_card(cv, x0, top, w, h):
    """The decision log: the owner steers the process through it."""
    cv.rect(x0, top, w, h, "#ffffff", rx=20, sw=0, shadow=True)
    cv.rect(x0, top, w, 6, C["gate"], rx=3, sw=0)
    cv.text(x0 + 24, top + 32, "DECISION LOG  ·  THE OWNER STEERS THE PROCESS HERE", 12, C["muted"], "bold")
    tags_right(cv, x0 + w - 18, top - 10, [("done", "built · v0.3"), ("plan", "v0.15 Decisions tab")])
    bx, by, bw, bh = x0 + 192, top + 56, 200, 172
    y = top + 82
    avatar(cv, x0 + 40, y, "OWN", r=14)
    cv.text(x0 + 62, y + 4.5, "Owner", 12.5, ROLES["OWN"][1], "bold")
    cv.path(f"M{x0 + 120},{y} H{bx - 4}", ROLES["OWN"][1], "m-OWN", dash="5 4", sw=1.8, marker_start="m-OWN")
    cv.add(f'<g opacity="{FADED}">')
    for i, role in enumerate(TARGET_ROLES):
        ry = top + 122 + i * 28
        name, color, _ = ROLES[role]
        avatar(cv, x0 + 40, ry, role, r=11)
        cv.text(x0 + 58, ry + 4.5, name, 12, color, "bold")
    cv.add("</g>")
    status_tag(cv, x0 + 24, top + 122 + 4 * 28 - 6, "none", text="four roles (D-004)")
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
        opened = faded(cv, status)
        cv.rect(lx, y, x0 + w - 20 - lx, 28, "#f8f9fa", "#dee2e6", rx=7, sw=1.1)
        cv.chip(lx + 6, y + 4.5, kind, C["gate"], "#ffffff", size=9.5, h=19)
        cv.text(lx + 84, y + 18.5, text, 11.5, C["text"])
        unfade(cv, opened)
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


# The run monitor's page in small, with phase v0.6's run (run-20261208-174852): its figures, its burn-down
# (the issues left, by minute), the minutes from each issue's start to its end, and its review's findings.
MON_RUN = ("/ship-phase 0.6 › released v0.6.0", "3h 57m working")
MON_TILES = [
    ("3 / 3", "issues"),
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
    charts = ("burn-down: issues left", "minutes per issue", "review findings")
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
        "Phase v0.6's real run. Also: where the run is · what waits for the owner · failures · tests · "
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
    cv.text(x + 52, y + 231, "Decision log: every answer of the owner, with its reason", 12, C["text"])
    cv.rect(x + 20, y + 250, w - 40, 32, C["loop_fill"], C["loop"], rx=16, sw=1.4)
    icon(cv, "loop", x + 40, y + 266, C["loop"], scale=0.5, width=3.6)
    cv.text(x + 56, y + 271, "L6 · the owner tunes the pipeline's rules by hand", 12.5, C["loop"], "bold")
    status_mark(cv, x + w - 38, y + 266, "part", STATUS["part"][1], r=8)


def flow_key(cv, y):
    x = BL_X0
    cv.badge(x + 12, y, 1, C["ai_dark"], r=12, size=12)
    cv.text(x + 30, y + 4.5, "a station", 13, C["text"])
    x += 110
    x += ai_chip(cv, x, y - 12, "/skill") + 8
    cv.text(x, y + 4.5, "does the station", 13, C["text"])
    x += text_width("does the station", 13) + 26
    x += doc_chip(cv, x, y - 12, "a document", h=24, centre=False) + 26
    avatar(cv, x + 13, y, "OWN")
    avatar(cv, x + 40, y, "PO", r=10)
    cv.text(x + 58, y + 4.5, "the owner; a target role, in its colour", 13, C["text"])
    x += 58 + text_width("the owner; a target role, in its colour", 13) + 26
    x += gate_pill(cv, x, y - 12, "G", size=12) + 8
    label = "a quality gate: approved, or back to its step"
    cv.text(x, y + 4.5, label, 13, C["text"])
    x += text_width(label, 13) + 26
    x += cv.chip(x, y - 12, "L", C["loop"], C["loop_fill"], size=12, h=24) + 8
    cv.text(x, y + 4.5, "a feedback loop", 13, C["text"])


# ================================================================ 2. the factory inside

FW, FH = 1560, 1852
GANTT_H, STORY_H, EPIC_H = 392, 520, 300
FX0, FX1 = 40, 1520

FAC_INPUTS = [  # icon, title, note, gate and its status, colour, document, status
    (
        "spec",
        "Phase",
        "Goal, Tasks, DoD and Tests, written in full",
        ("G1", "part"),
        C["ai"],
        "ROADMAP.md § vA.B",
        ("part", "partly"),
    ),
    (
        "architecture",
        "Design",
        "the options, their comparison, the owner's choice",
        ("G2", "plan"),
        C["ai"],
        "*-design.md",
        ("plan", "v0.19"),
    ),
    (
        "split",
        "Issues",
        "each issue's files and tests, the dependencies, the waves",
        ("G3", "none"),
        C["ai"],
        "vA.B-issues.md",
        ("done", "built"),
    ),
    (
        "checklist",
        "Test plan",
        "each DoD item mapped to a test or an owner check",
        ("G4", "none"),
        C["ai"],
        "vA.B-testing.md",
        ("done", "built"),
    ),
    (
        "architecture",
        "Architecture",
        "the components, the contracts, the access table",
        None,
        C["ai"],
        "ARCHITECTURE.md",
        ("done", "built"),
    ),
    (
        "decision",
        "Factory rules",
        "config.yaml and guide.md: the gates, the forks, the review checklist",
        None,
        C["ai"],
        ".claude/pipeline/",
        ("done", "built"),
    ),
    (
        "spec",
        "Bugs",
        "the bugs of the release in use, each an issue of the next phase",
        None,
        C["po"],
        "vA.B-bugs.md",
        ("part", "partly"),
    ),
]
FAC_IN_H = 136

# Phase v0.6's run (run-20261208-174852), in minutes from its start. The skills of /ship-phase:
GANTT_STEPS = [
    ("s", 0.1, 4.3, ""),
    ("s", 4.4, 10.4, ""),
    ("s", 10.4, 11.3, ""),
    ("x", 11.3, 96.7, "/execute-issues: 3 issues in 2 waves"),
    ("trial", 96.7, 108.5, ""),
    ("audit", 108.5, 116.9, "audit"),
    ("er", 118.7, 171.4, "/review-and-fix-issues: 18 found"),
    ("er", 187.4, 189.0, ""),
    ("er", 196.2, 197.8, ""),
    ("rel", 229.6, 232.0, ""),
]
# The issues: (issue, size and area, wave, [(stage, start, end)], the times of its commits)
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
GANTT_FIXES = [130.5, 140.6, 146.2, 171.1, 188.0, 196.8]  # the review's fix commits on main
GANTT_MARKS = [(53.2, "wave 1 merged"), (96.7, "wave 2 merged"), (230.8, "v0.6.0 tagged")]
STAGE = {  # fill, stroke, label colour, label
    "s": (C["ai_fill"], C["ai"], C["ai"], None),
    "x": (C["ai_dark"], C["ai_dark"], "#ffffff", None),
    "trial": (C["po_fill"], C["po"], C["po"], None),
    "audit": (C["ai_epic"], C["ai_epic"], "#ffffff", None),
    "er": (C["ai_epic"], C["ai_epic"], "#ffffff", None),
    "rel": (C["release"], C["release"], "#ffffff", None),
    "f": (C["ai_fill"], C["ai_light"], None, None),
    "g": (C["check"], C["check"], "#ffffff", "gates"),
    "sec": (C["po_fill"], C["po"], C["po"], "amended"),
    "wait": ("#ffffff", C["faint"], None, None),
    "m": (C["gate"], C["gate"], "#ffffff", "merge"),
}
GANTT_KEY = [
    ("f", "a fork works on the issue"),
    ("g", "gates: ruff, pytest"),
    ("sec", "security review → amended"),
    ("wait", "waits for its merge"),
    ("m", "merged to main, gates again"),
    ("trial", "the owner's trial (held)"),
    ("er", "test audit, review, fixes"),
]
GX0, GX1, GUNITS = 250, 1494, 240

# One issue in detail: the boxes after the fork's work. x, w, style, kicker, title, text, icon, gate, status
STORY_BOXES = [
    (
        600,
        165,
        "ai",
        "COMMIT",
        "One commit",
        "the fork commits its issue in its worktree: PRAX-022 in the subject",
        "git",
        None,
        ("done", "built"),
    ),
    (
        791,
        165,
        "check",
        "GATES",
        "ruff and pytest",
        "in the worktree: 911 passed; a plugin's security review of the commit",
        "checklist",
        None,
        ("done", "built"),
    ),
    (
        982,
        165,
        "dark",
        "REVIEW 1",
        "AI reviewer",
        "a fresh agent for each issue: the criteria, the design, security, the tests",
        "magnifier",
        None,
        ("plan", "v5.3"),
    ),
    (
        1173,
        165,
        "eng",
        "REVIEW 2",
        "Engineer",
        "a pull request for each issue: approve, or ask for changes",
        ("ENG",),
        "G5 · Issue",
        ("none", "not planned"),
    ),
    (
        1364,
        132,
        "merge",
        "MERGE",
        "main",
        "one issue at a time; the gates again; the issue closed",
        "git",
        None,
        ("done", "built"),
    ),
]
TASKS = ["Code agent", "Test agent", "Docs agent"]
STORY_GITHUB = [(215, "issue #22: open"), (1430, "issue #22: closed")]
STORY_DOCS = [
    (215, "vA.B-issues.md · testing.md"),
    (455, "code · tests · docs"),
    (682, "commit 3a3f960"),
    (873, "pytest: 911 passed"),
    (1430, "execution-report.md"),
]
PHASE_DOCS = [
    (215, "vA.B-testing.md § trial"),
    (490, "vA.B-code-review.md · testing.md § audit"),
    (795, "fix commit + regression test"),
    (1393, "RELEASE.txt · tag v0.6.0"),
]
STORY_LOG = [
    (215, "issue.start"),
    (455, "issue.implement.end · tool.used"),
    (682, "issue.commit"),
    (873, "issue.validate.end"),
    (1430, "issue.merged"),
]
BOX_STYLE = {  # fill, stroke, title, text, kicker
    "ai": (C["ai_fill"], C["ai"], C["ink"], C["text"], C["ai"]),
    "check": (C["check_fill"], C["check"], C["ink"], C["text"], C["check"]),
    "dark": ("url(#fac)", C["ai_dark"], "#ffffff", "#dbe4ff", C["ai_soft"]),
    "eng": (C["eng_fill"], C["eng"], C["ink"], C["text"], C["eng"]),
    "own": (C["po_fill"], C["po"], C["ink"], C["text"], C["po"]),
    "merge": ("#ffffff", C["gate"], C["ink"], C["text"], C["gate"]),
    "gate": ("#ffffff", C["gate"], C["ink"], C["text"], C["gate"]),
}


def fbox(cv, x, y, w, h, style, kicker, title, body, name=None, gate=None, status=None):
    opened = faded(cv, status[0]) if status else False
    fill, stroke, tcolor, bcolor, kcolor = BOX_STYLE[style]
    cv.rect(x, y, w, h, fill, stroke, rx=12, sw=1.6, shadow=True)
    cv.text(x + 12, y + 22, kicker, 10.5, kcolor, "bold")
    if isinstance(name, tuple):  # the people who pass this box
        for k, role in enumerate(reversed(name)):
            avatar(cv, x + w - 22 - k * 31, y + 26, role, r=14)
    elif name:
        icon(cv, name, x + w - 20, y + 24, kcolor, scale=0.45, width=3.8)
    cv.text(x + 12, y + 44, title, 14, tcolor, "bold")
    cv.text(x + 12, y + 64, wrap(body, w - 24, 12), 12, bcolor, lh=15)
    if gate:
        gate_pill(cv, x + 12, y + h - 32, gate, size=11, h=22)
    unfade(cv, opened)
    if status:
        status_tag(cv, x + w - 8, y - 10, status[0], right=True, text=status[1])


def card(cv, top, h, n, title, status=None):
    cv.rect(FX0, top, FX1 - FX0, h, "#ffffff", rx=16, sw=0, shadow=True)
    cv.badge(66, top + 28, n, C["ai_dark"], r=13, size=13)
    cv.text(88, top + 33, title, 16, C["ink"], "bold")
    if status:
        status_tag(cv, FX1 - 16, top - 10, status[0], right=True, text=status[1], size=11.5, h=22)


def factory_svg():
    cv = Canvas()
    cv.rect(0, 0, FW, FH, "url(#bg)", rx=0, sw=0)
    cv.text(40, 50, "Inside Praxora's factory: phase v0.6 as it ran", 30, C["ink"], "bold")
    cv.text(
        40,
        78,
        "Stations 5 and 6 of the flow in Praxora: the issues in waves, one forked session for each, the "
        "gates and the merge, then the owner's trial and the review of the phase. The time line is the real "
        "run.",
        14.5,
        C["muted"],
    )

    # what comes in
    cv.text(
        40,
        118,
        "IN: THE PHASE, ITS ISSUES AND TEST PLAN, THE ARCHITECTURE AND THE PIPELINE'S RULES, THE BUG LOG",
        12,
        C["muted"],
        "bold",
    )
    n, ch = len(FAC_INPUTS), FAC_IN_H
    w, top = (FX1 - FX0 - (n - 1) * 16) // n, 134
    for i, (name, title, note, gate, color, doc, status) in enumerate(FAC_INPUTS):
        x = FX0 + i * (w + 16)
        opened = faded(cv, status[0])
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
        icon(cv, name, x + 28, top + 34, color, scale=0.6, width=3.4)
        cv.text(x + 54, top + 39, title, 14, C["ink"], "bold")
        cv.text(x + 16, top + 64, wrap(note, w - 32, 12), 12, C["muted"], lh=15)
        doc_chip(cv, x + 16, top + ch - 32, doc, h=24, size=11, centre=False)
        unfade(cv, opened)
        if gate:
            gopen = faded(cv, gate[1])
            gate_pill(cv, x + w - 12 - pill_width(gate[0], 11), top + 18, gate[0], size=11, h=22)
            unfade(cv, gopen)
        status_tag(cv, x + w - 10, top - 10, status[0], right=True, text=status[1])
        cv.path(f"M{x + w / 2},{top + ch + 2} V{top + ch + 20}", C["faint"], sw=2)
    cv.path(f"M{FX0 + w / 2},{top + ch + 20} H{FX0 + (n - 1) * (w + 16) + w / 2}", C["faint"], sw=2)
    cv.path(f"M{(FX0 + FX1) / 2},{top + ch + 20} V{top + ch + 38}", C["faint"], "m-slate", sw=2)

    # the orchestrating session
    oy = top + ch + 42
    cv.rect(FX0, oy, FX1 - FX0, 72, "url(#fac)", rx=16, sw=0, shadow=True)
    cv.circle(80, oy + 36, 22, "#ffffff")
    icon(cv, "robot", 80, oy + 38, C["ai_dark"], scale=0.66, width=3.4)
    cv.text(114, oy + 30, "The orchestrating session: /execute-issues", 17, "#ffffff", "bold")
    cv.text(
        114,
        oy + 52,
        "orders the issues into waves by the issues file's dependency table  ·  forks one session per issue, "
        "each in its own git worktree, at most three at once  ·  merges them one at a time and runs the "
        "gates again  ·  closes the issues on GitHub  ·  logs every event",
        12,
        C["ai_soft"],
    )
    status_tag(cv, FX1 - 16, oy - 10, "done", right=True, text="built", size=11.5, h=22)
    cv.path(f"M{(FX0 + FX1) / 2},{oy + 74} V{oy + 108}", C["text"], "m-ink", sw=2.4)

    gantt(cv, oy + 112)
    story_top = oy + 112 + GANTT_H + 32
    epic_top = story_top + STORY_H + 36
    factory_key(cv, epic_top + EPIC_H + 30)
    story_detail(cv, story_top)
    phase_review(cv, epic_top)
    return svg_document(FW, FH, "Inside Praxora's factory: phase v0.6 as it ran", cv.items)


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
    card(cv, top, GANTT_H, 1, "Waves: phase v0.6's issues on the run's own time line", ("done", "built"))
    cv.text(
        88,
        top + 55,
        "run-20261208-174852, in minutes from its start. Each issue runs in a fork of its own; the issues "
        "merge one at a time, and a wave starts when the one before it is merged. The time counts work only.",
        12.5,
        C["muted"],
    )
    x, ky = 88, top + 68
    for kind, label in GANTT_KEY:
        fill, stroke, _, _ = STAGE[kind]
        if kind == "wait":
            cv.path(f"M{x},{ky + 7} h24", C["faint"], dash="4 3", sw=1.6)
        else:
            cv.rect(x, ky, 24, 14, fill, stroke, rx=3, sw=1.2)
        if kind == "f":
            cv.rect(x + 3, ky + 5.4, 18, 3.2, C["ai_light"], rx=1, sw=0)
        cv.text(x + 30, ky + 11.5, label, 11.5, C["text"])
        x += 30 + text_width(label, 11.5) + 18
    lanes_top = top + 122
    # the skills of /ship-phase
    y = lanes_top
    lane_label(cv, y, 22, "STEPS", C["ai"], C["ai_fill"])
    cv.text(146, y + 15.5, "/ship-phase 0.6", 12, C["ink"], "bold")
    for kind, t1, t2, label in GANTT_STEPS:
        segment(cv, kind, t1, t2, y, label=label)
    pause_mark(cv, gx(100.5), y + 5, C["po"])
    cv.text(gx(0), y + 38, "test plan · issues · upload", 10.5, C["muted"], "bold")
    cv.text(gx(97), y + 38, "the owner's trial", 10.5, C["po"], "bold")
    cv.text(gx(186), y + 38, "two more rounds", 10.5, C["muted"], "bold")
    cv.text(gx(232.5), y + 15.5, "release", 10.5, C["release"], "bold")
    # the issues, grouped by wave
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
    # main: the merges, the review's fixes and the tag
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
    cv.text(gx(150), ey + 36, "the review's fix commits", 10.5, C["ai_epic"], "bold", anchor="middle")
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
    card(
        cv,
        top,
        STORY_H,
        2,
        "One issue, in detail: PRAX-022, its fork, its gates, its merge",
        ("part", "partly"),
    )
    pc = top + 214
    bh = 136
    by = pc - bh / 2
    # whom a blocked fork asks
    ex, ey, ew = 840, top + 52, 600
    cv.rect(ex, ey, ew, 40, C["po_fill"], C["po"], rx=12, sw=1.6)
    cv.text(ex + 12, ey + 25, "A fork with a question stops; it asks", 12.5, C["text"], "bold")
    px = ex + 12 + text_width("A fork with a question stops; it asks", 12.5, True) + 10
    px += role_pill(cv, px, ey + 9, "OWN", size=11, h=22) + 8
    cv.text(px, ey + 25, "the answer is a decision record", 12.5, C["text"])
    cv.path(f"M{ex - 2},{ey + 20} H215 V{by - 14}", C["po"], "m-PO", dash="6 4", sw=1.8, marker_start="m-PO")
    cv.text(230, ey + 14, "question / answer, through the orchestrator", 11, C["po"], "bold")
    # the fork
    fbox(
        cv,
        120,
        by,
        190,
        bh,
        "ai",
        "FORK",
        "Forked session",
        "the orchestrator's full context; reads the issue, its planned tests and the code",
        "robot",
        status=("done", "built"),
    )
    # the work: one fork, not an agent per task
    tx, tw = 340, 230
    fbox(
        cv,
        tx,
        pc - 98,
        tw,
        112,
        "ai",
        "IMPLEMENT",
        "The fork does it all",
        "the code, the planned tests and the documents, in its own git worktree",
        "split",
        status=("done", "built"),
    )
    cv.add(f'<g opacity="{FADED}">')
    cv.text(tx, pc + 34, "TASK AGENTS AT ONCE", 10.5, C["ai"], "bold")
    for i, name in enumerate(TASKS):
        x = tx + i * 74
        cv.rect(x, pc + 42, 70, 26, C["ai_fill"], C["ai_light"], rx=8, sw=1.2)
        cv.text(x + 35, pc + 59, name, 10.5, C["ink"], "bold", anchor="middle")
    cv.add("</g>")
    status_tag(cv, tx + tw, pc + 22, "none", right=True)
    cv.path(f"M310,{pc} H{tx - 3}", C["ai"], "m-ai", sw=1.6)
    cv.path(f"M{tx + tw},{pc - 42} H585 V{pc} H{STORY_BOXES[0][0] - 3}", C["ai"], "m-ai", sw=1.6)
    # commit, gates, two reviews, merge
    for i, (x, w, style, kicker, title, body, name, gate, status) in enumerate(STORY_BOXES):
        fbox(cv, x, by, w, bh, style, kicker, title, body, name, gate, status)
        if i:
            px = STORY_BOXES[i - 1][0] + STORY_BOXES[i - 1][1]
            cv.path(f"M{px},{pc} H{x - 3}", C["text"], "m-ink", sw=1.8)
    # the loops back to the work
    bottom, work_bot = by + bh, pc + 14
    c_mid, d_mid, e_mid = (STORY_BOXES[k][0] + STORY_BOXES[k][1] / 2 for k in (1, 2, 3))
    l1, l2 = bottom + 40, bottom + 72
    cv.path(f"M{c_mid},{bottom} V{l1} H564 V{work_bot + 4}", C["loop"], "m-loop", dash="7 4", sw=2)
    cv.add(f'<g opacity="{FADED}">')
    cv.path(f"M{d_mid},{bottom} V{l2}", C["loop"], dash="7 4", sw=2)
    cv.path(f"M{e_mid},{bottom} V{l2} H{tx + 10}", C["loop"], dash="7 4", sw=2)
    cv.add("</g>")
    label = "L1 · a red gate or the security review → the fork fixes it, at most two attempts"
    loop_chip(cv, 700 - chip_width(label, 12) / 2, l1 - 12, label, "done")
    label = "L2 · review findings or changes asked → rework"
    loop_chip(cv, 900 - chip_width(label, 12) / 2, l2 - 12, label, "none")
    # the documents, GitHub and the log under the boxes
    dy, jy, ly = top + 402, top + 438, top + 472
    cv.text(64, dy + 16, "DOCS", 10.5, C["ink"], "bold")
    for cx, label in STORY_DOCS:
        doc_chip(cv, cx, dy, label, h=24, size=11)
    cv.text(64, jy + 15, "GITHUB", 10.5, C["jira"], "bold")
    cv.text(64, ly + 14, "LOG", 10.5, C["muted"], "bold")
    for cx, label in STORY_GITHUB:
        cv.chip(cx - chip_width(label, 11) / 2, jy, label, C["jira"], C["jira_fill"], size=11, h=22)
    for cx, label in STORY_LOG:
        w = len(label) * 10.5 * 0.61 + 16
        cv.rect(cx - w / 2, ly, w, 20, C["code_bg"], rx=5, sw=0)
        cv.text(cx, ly + 14, label, 10.5, C["code_head"], anchor="middle", family=MONO)


def phase_review(cv, top):
    card(
        cv,
        top,
        EPIC_H,
        3,
        "The whole phase: the owner's trial first, then the review and its fixes",
        ("done", "built"),
    )
    pc = top + 140
    fbox(
        cv,
        120,
        pc - 58,
        190,
        116,
        "own",
        "STATION 7, FIRST",
        "Owner's trial",
        "the owner tries the merged build: checks 1–7 confirmed",
        ("OWN",),
        status=("done", "built"),
    )
    bx, bw, bh = 340, 300, 76
    for y, title, note, icon_name in (
        (
            pc - 84,
            "Test audit · AI",
            "the tests against the plan and the strategy: 8 min, on a full check",
            "checklist",
        ),
        (
            pc + 8,
            "Phase review · AI",
            "/review-and-fix-issues: 18 findings, 2 HIGH, 7 MEDIUM, 9 LOW",
            "layers",
        ),
    ):
        cv.rect(bx, y, bw, bh, "url(#fac)", C["ai_dark"], rx=10, sw=1.4, shadow=True)
        icon(cv, icon_name, bx + 24, y + 34, "#ffffff", scale=0.55, width=3.6)
        cv.text(bx + 48, y + 27, title, 13, "#ffffff", "bold")
        cv.text(bx + 48, y + 46, wrap(note, bw - 60, 11.5), 11.5, "#dbe4ff", lh=14)
        mid = y + bh / 2
        cv.path(f"M310,{pc} H325 V{mid} H{bx - 3}", C["ai"], "m-ai", sw=1.6)
        cv.path(f"M{bx + bw},{mid} H655 V{pc} H667", C["ai"], "m-ai", sw=1.6)
    fbox(
        cv,
        670,
        pc - 58,
        250,
        116,
        "ai",
        "FIX",
        "Fix the findings",
        "HIGH and MEDIUM: a fix commit with a regression test each (10); LOW: deferred to its phase (8)",
        "loop",
        status=("done", "built"),
    )
    fbox(
        cv,
        950,
        pc - 58,
        270,
        116,
        "gate",
        "QUALITY GATE",
        "G6 · Phase approved",
        "the Architect: the code against the design; the Quality Engineer: the tests and the audit",
        ("SA", "QE"),
        status=("none", "not planned"),
    )
    cv.path(f"M920,{pc} H947", C["text"], "m-ink", sw=1.8)
    cv.path(f"M1220,{pc} H1287", C["text"], "m-ink", sw=1.8)
    cv.rect(1290, pc - 52, 206, 104, "url(#fac)", C["ai_dark"], rx=12, sw=0, shadow=True)
    cv.text(1302, pc - 30, "TO STATION 8", 10.5, C["ai_soft"], "bold")
    cv.text(1302, pc - 8, "Release", 14, "#ffffff", "bold")
    cv.text(
        1302,
        pc + 12,
        wrap("/release-version: RELEASE.txt, the tag v0.6.0, pushed", 182, 12),
        12,
        "#dbe4ff",
        lh=15,
    )
    # L3: each fix is a commit with its own test
    cv.path(f"M760,{pc - 58} V{top - 4}", C["loop"], "m-loop", dash="7 4", sw=2)
    loop_chip(cv, 772, top - 25, "L3 · each fix: a commit with its regression test, on main", "done", h=22)
    dy = top + 252
    cv.text(64, dy + 16, "DOCS", 10.5, C["ink"], "bold")
    for cx, label in PHASE_DOCS:
        doc_chip(cv, cx, dy, label, h=24, size=11)


def factory_key(cv, y):
    x = 40
    cv.text(x, y + 16, "Key", 13, C["ink"], "bold")
    x += 40
    x += role_pill(cv, x, y, "OWN") + 8
    cv.add(f'<g opacity="{FADED}">')
    for role in ("SA", "QE"):
        x += role_pill(cv, x, y, role) + 8
    cv.add("</g>")
    x += 8
    x += ai_chip(cv, x, y, "AI session") + 14
    x += gate_pill(cv, x, y, "G5", size=12) + 8
    cv.text(x, y + 16.5, "a quality gate", 12.5, C["text"])
    x += text_width("a quality gate", 12.5) + 18
    x += cv.chip(x, y, "L1", C["loop"], C["loop_fill"], size=12, h=24) + 8
    cv.text(x, y + 16.5, "a feedback loop", 12.5, C["text"])
    x += text_width("a feedback loop", 12.5) + 18
    x += doc_chip(cv, x, y, "file.md", h=24, size=11, centre=False) + 8
    cv.text(x, y + 16.5, "a document", 12.5, C["text"])
    status_key(cv, 80, y + 36)


# ================================================================ 3. the process

PW = 1560
LANES = [  # x, width, background, title, subtitle
    (20, 270, "#fff9f2", "OWNER", "the target's role held, and its gate"),
    (305, 440, "#f4f6fe", "THE RUN", "the steps of /ship-phase"),
    (760, 350, "#f6f7f9", "DOCUMENTS AND GIT", "what each step writes"),
    (1125, 240, "#eef4ff", "GITHUB", "issues and labels"),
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
PAD, VGAP = 12, 36
DIA_W, DIA_H = 290, 70
LANES_TOP, TOP = 110, 186
LEGEND_H = 236

STEP_STYLE = {
    "step": (C["ai_fill"], C["ai"], None),
    "check": (C["full_fill"], C["full"], None),
    "release": (C["rel_fill"], C["release"], None),
    "note": ("#ffffff", C["ai"], "6 4"),
    "monitor": (C["mon_fill"], C["operate"], None),
    "decision": ("#f8f9fa", C["gate"], None),
}

# A row: its status in Praxora; the owner's box (roles; as: the target's roles the owner holds; gate and its
# status; dir: to, from or both; wait: what waits), the run's step (kind: step, check (only the full check
# runs it), release, note, monitor), the documents (kind: doc, git, log, code), the GitHub boxes and the
# event-log lines. "diamond" adds a decision after the row.
P_PRE = [
    {
        "status": ("done", "built"),
        "owner": {
            "roles": ["OWN"],
            "text": "Types /ship-phase with a phase, a version or a range, and a preset; logs gh in when "
            "it is missing.",
            "dir": "to",
        },
        "step": {
            "kind": "step",
            "title": "0 · Intake",
            "agent": "/ship-phase",
            "body": "Adds the earlier phases not yet released, sorts the plan into roadmap order, skips the "
            "released ones; checks that the tree is clean and gh logged in; looks for an unfinished run.",
            "reads": "config.yaml (the preset), ROADMAP.md, the git tags, tracking/runs/",
        },
        "docs": [],
        "github": [{"title": "The remote", "note": "gh logged in, the repository reachable"}],
        "log": [],
    },
    {
        "status": ("done", "built"),
        "owner": {
            "roles": ["OWN"],
            "text": "Confirms the ordered phases, the preset and the checks of each phase, and the pauses "
            "to expect; resumes an unfinished run or starts a new one.",
            "wait": "The run waits",
            "dir": "both",
        },
        "step": {
            "kind": "step",
            "title": "Run plan recorded, run log opened",
            "agent": "/ship-phase",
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
        "key": "plan",
        "status": ("part", "partly · by hand"),
        "owner": {
            "roles": ["OWN"],
            "as": ["PO"],
            "gate": ("G1", "part"),
            "text": "Writes the phase in full with Claude before its version starts; answers the decisions "
            "due at it.",
            "wait": "The phase waits for them",
            "dir": "both",
        },
        "step": {
            "kind": "step",
            "title": "1 · Plan the phase",
            "agent": "the chat",
            "body": "Not a step of the run: the phase's Goal, Tasks, DoD and Tests are written before the "
            "version starts. generate-issues holds the phase while a decision due at it is open.",
            "reads": "ROADMAP.md, the decision log, the bug logs",
        },
        "docs": [
            {"kind": "doc", "title": "ROADMAP.md § vA.B", "note": "Goal, Tasks, DoD, Tests"},
            {"kind": "doc", "title": "decision log", "note": "the answers due at the phase"},
        ],
        "github": [],
        "log": ["phase.start"],
    },
    {
        "status": ("plan", "v0.19"),
        "owner": {
            "roles": ["OWN"],
            "as": ["SA"],
            "gate": ("G2", "plan"),
            "text": "Chooses one of the options the skill compares; the choice is a decision record.",
            "wait": "The skill waits for the choice",
            "dir": "both",
        },
        "step": {
            "kind": "step",
            "title": "2 · Design",
            "agent": "/design-options",
            "body": "Fresh read-only architects design two or three options; the session rates them on seven "
            "criteria and recommends one; the owner chooses.",
            "reads": "the question, ARCHITECTURE.md, the code",
        },
        "docs": [{"kind": "doc", "title": "*-design.md", "note": "the options, the comparison, the choice"}],
        "github": [],
        "log": ["step.held", "step.end"],
    },
    {
        "status": ("done", "built · first"),
        "owner": {
            "roles": ["OWN"],
            "as": ["QE"],
            "gate": ("G4", "none"),
            "text": "Only when the phase already has a test plan: replaces it or keeps it.",
            "dir": "both",
        },
        "step": {
            "kind": "step",
            "title": "4 · Test plan, before the issues",
            "agent": "/test-plan",
            "body": "Maps every DoD item and every Tests line of the phase to an automated test (layer, "
            "file, name, fixtures) or to a numbered owner check.",
            "reads": "ROADMAP.md § vA.B, CONTRACTS.md, ACCESS.md, UX.md, TESTING.md, tests/",
        },
        "docs": [
            {"kind": "doc", "title": "vA.B-testing.md § Test plan", "note": "tests, fixtures, owner checks"},
            {"kind": "git", "title": "git: docs: vA.B test plan", "note": None},
        ],
        "github": [],
        "log": ["step.start", "step.end"],
    },
    {
        "status": ("done", "built"),
        "owner": {
            "roles": ["OWN"],
            "as": ["PO", "SA"],
            "gate": ("G3", "none"),
            "text": "Answers each decision due at the phase; settles a task the roadmap leaves unclear; says "
            "which owner tasks are done.",
            "wait": "The phase waits for each answer",
            "dir": "both",
        },
        "step": {
            "kind": "step",
            "title": "3 · Issues, then upload",
            "agent": "/generate-issues",
            "body": "Splits the phase into issues grounded in the real code, with a dependency table and "
            "waves; each open bug becomes an issue; /upload-issues creates them on GitHub.",
            "reads": "ROADMAP.md § vA.B, VISION.md, the specification, the test plan, the code, the bug logs",
        },
        "docs": [
            {"kind": "doc", "title": "vA.B-issues.md", "note": "issues, dependencies, waves"},
            {"kind": "doc", "title": "vA.B-github-report.md", "note": "each PRAX-### → its #N"},
        ],
        "github": [
            {"title": "Issues and labels", "note": "vA.B::phase, ::size, ::area; dependency comments"}
        ],
        "log": ["phase.decomposed", "issue.uploaded"],
    },
    {
        "status": ("part", "partly"),
        "owner": {
            "roles": ["OWN"],
            "as": ["ENG"],
            "gate": ("G5", "none"),
            "text": "Says whether each owner (ops) step is done; answers a fork's question; after a failed "
            "issue, goes on or stops.",
            "wait": "A question holds its issue",
            "dir": "both",
        },
        "step": {
            "kind": "step",
            "title": "5 · Build the issues (diagram 2)",
            "agent": "/execute-issues",
            "body": "Waves of issues, each in a forked session in its own worktree, at most three at once; "
            "ruff and pytest in each fork, two attempts; merged one at a time with the gates again. No "
            "review per issue, no pull request.",
            "reads": "the issues, the GitHub report, the specification, CLAUDE.md, guide.md",
        },
        "docs": [
            {"kind": "git", "title": "git: one commit per issue", "note": "PRAX-###: title"},
            {"kind": "doc", "title": "vA.B-execution-report.md", "note": "written after the owner's trial"},
        ],
        "github": [
            {"title": "Issue closed", "note": "once its commit is merged"},
            {"title": "awaiting owner", "note": "an ops issue, left open"},
        ],
        "log": ["wave.*", "issue.*", "tool.used"],
    },
    {
        "key": "acceptance",
        "status": ("done", "built · before 6"),
        "owner": {
            "roles": ["OWN"],
            "as": ["PO", "QE"],
            "gate": ("G7", "done"),
            "text": "Starts Dev at the commit named and runs each check; answers confirmed, failed (what "
            "happened) or waived (why); tries again after a fix.",
            "wait": "The run waits for every answer",
            "dir": "both",
            "strong": True,
        },
        "step": {
            "kind": "step",
            "title": "7 · Owner's trial",
            "agent": "/owner-trial",
            "body": "Hands over the numbered checklist with the commit to try; a failed check gets a failure "
            "record F{n}, a fix with its test, and another try.",
            "reads": "the owner checks of the test plan, the DoD's Manual (owner) items",
        },
        "docs": [
            {"kind": "doc", "title": "vA.B-testing.md § Owner trial", "note": "answers, failures F{n}"},
            {"kind": "git", "title": "git: fix(area): … (owner trial)", "note": None},
        ],
        "github": [{"title": "The other issues closed", "note": None}],
        "log": ["step.held", "step.end"],
    },
    {
        "status": ("done", "built"),
        "step": {
            "kind": "check",
            "title": "6a · Test audit",
            "agent": "/test-audit",
            "body": "Checks the tests against the strategy and the plan: every DoD item covered, every "
            "contract pinned, no network, no skip.",
            "reads": "the testing document, the phase's commits, TESTING.md",
        },
        "docs": [{"kind": "doc", "title": "vA.B-testing.md § Audit", "note": "the ranked findings"}],
        "github": [],
        "log": ["step.start", "step.end"],
    },
    {
        "key": "review",
        "status": ("done", "built"),
        "owner": {
            "roles": ["OWN"],
            "as": ["SA", "QE"],
            "gate": ("G6", "none"),
            "text": "Decides a HIGH or MEDIUM finding that cannot be fixed now, and a borderline call; the "
            "held finding is an open decision.",
            "wait": "Only for such a finding",
            "dir": "both",
        },
        "step": {
            "kind": "step",
            "title": "6 · Phase review and fixes",
            "agent": "/review-and-fix-issues",
            "body": "Reviews the whole files the phase changed against the specification; fixes each HIGH "
            "and MEDIUM finding with a regression test; ranks a LOW one and defers it (D-068).",
            "reads": "the phase's commits and files, the audit, guide.md (Review, Security)",
        },
        "docs": [
            {"kind": "doc", "title": "vA.B-code-review.md", "note": "findings, fixes, architecture impact"},
            {"kind": "git", "title": "git: fix(area): … (code review #N)", "note": None},
        ],
        "github": [],
        "log": ["finding.*"],
        "diamond": {"text": "Last phase of its version in the plan?", "key": "milestone", "down": "yes"},
    },
    {
        "key": "milestone-review",
        "status": ("done", "built"),
        "step": {
            "kind": "check",
            "title": "6b · Version review",
            "agent": "/review-and-fix-issues",
            "body": "Reviews every phase of the version built so far as one whole, with the earlier "
            "reviews' open findings; fixes HIGH and MEDIUM.",
            "reads": "every review of the version, the code of its phases",
        },
        "docs": [{"kind": "doc", "title": "vA.B-version-code-review.md", "note": None}],
        "github": [],
        "log": ["finding.*"],
    },
    {
        "key": "release",
        "status": ("done", "built"),
        "owner": {
            "roles": ["OWN"],
            "as": ["PO", "ENG"],
            "gate": ("G8", "part"),
            "text": "Only when a manual check is not confirmed: waives it or stops. Installs the release as "
            "Stable when they choose.",
            "dir": "both",
        },
        "step": {
            "kind": "release",
            "title": "8 · Release A.B.0",
            "agent": "/release-version",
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
                    "- The owner's trial: 1-7",
                ],
            },
            {"kind": "git", "title": "git: Release v0.6.0, tag v0.6.0", "note": "pushed; Stable: the owner"},
        ],
        "github": [{"title": "No GitHub release", "note": "the tag is the release"}],
        "log": ["release.tagged", "release.pushed"],
    },
    {
        "key": "deploy",
        "status": ("plan", "v7"),
        "owner": {
            "roles": ["OWN"],
            "as": ["ENG", "QE"],
            "gate": ("G9", "plan"),
            "text": "Confirms a deployment to production; a red check: a rollback.",
            "dir": "both",
        },
        "step": {
            "kind": "step",
            "title": "9 · Deploy & Test",
            "agent": "Deploy agent",
            "body": "Deploys green main to dev, and a release to production with the owner's confirmation; "
            "rolls back on a red check (v7.1, v7.2). Tests in the environment: not planned.",
            "reads": "the tag, the environments",
        },
        "docs": [{"kind": "doc", "title": "deploy report", "note": "environment, version, result"}],
        "github": [],
        "log": ["deploy.*"],
    },
    {
        "status": ("done", "built"),
        "owner": {
            "roles": ["OWN"],
            "text": "Reads the phase's report in the chat: issues, commits, checks, findings, the tag, the "
            "reconcile result.",
            "dir": "from",
        },
        "step": {
            "kind": "step",
            "title": "Report and reconcile",
            "agent": "/ship-phase",
            "body": "Compares what the skills' events claim with the hooks' tool.used events and git: "
            "commits, tags, issues. A report, never a gate.",
            "reads": "the event log, the hooks' events, git",
        },
        "docs": [{"kind": "log", "title": "tracking/runs/RUN/reconcile.md", "note": None}],
        "github": [],
        "log": ["phase.end"],
        "diamond": {"text": "Another phase in the plan?", "key": "next", "down": "no"},
    },
]

P_POST = [
    {
        "status": ("done", "built"),
        "owner": {
            "roles": ["OWN"],
            "text": "Reads the run's summary: the phases released, the findings fixed and held, what is "
            "next.",
            "dir": "from",
        },
        "step": {
            "kind": "step",
            "title": "End of the run",
            "agent": "/ship-phase",
            "body": "Closes the run log; reconciles the whole run; the summary in the chat.",
            "reads": "the event log, git",
        },
        "docs": [{"kind": "log", "title": "tracking/runs/RUN/events.jsonl", "note": "run.end; reconcile.md"}],
        "github": [],
        "log": ["run.end"],
    },
    {
        "after": "dotted",
        "status": ("part", "partly"),
        "owner": {
            "roles": ["OWN"],
            "text": "Uses the release as Stable; a failure becomes a bug in the bug log, a missing function "
            "an open decision.",
            "dir": "to",
        },
        "step": {
            "kind": "note",
            "title": "The next phase",
            "body": "Its generate-issues takes in the bug log: each open bug becomes an issue with a "
            "regression test (L5). No tests in an environment yet.",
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
        "status": ("part", "partly · the bug log"),
        "owner": {
            "roles": ["OWN"],
            "text": "Reports a failure met in daily use, or a function they miss.",
            "dir": "to",
        },
        "step": {
            "kind": "step",
            "title": "CR · Filed",
            "agent": "the chat",
            "body": "A failure becomes a bug in vA.B-bugs.md of the release in use; a missing function "
            "becomes an open decision record.",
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
        "status": ("none", "not planned"),
        "step": {
            "kind": "step",
            "title": "CR · Impact analysis",
            "agent": "Impact agent",
            "body": "Reads the request against the code and the documents: the issues, design, contracts and "
            "tests it touches, its size; proposes a route.",
            "reads": "the request, the phase in progress, the code, the releases",
        },
        "docs": [{"kind": "doc", "title": "changes.md", "note": "each request: its impact and its route"}],
        "github": [],
        "log": ["change.analysed"],
    },
    {
        "status": ("part", "partly"),
        "owner": {
            "roles": ["OWN"],
            "as": ["PO", "SA"],
            "text": "Chooses: the next phase, a named phase, or a patch A.B.C between phases (D-050).",
            "dir": "both",
        },
        "step": {
            "kind": "step",
            "title": "CR · Route",
            "agent": "/generate-issues",
            "body": "Each open bug becomes an issue of the next phase, unless the owner carries it to a "
            "named phase. A new story inside the phase being built: not planned.",
            "reads": None,
        },
        "docs": [
            {"kind": "doc", "title": "vA.B-issues.md", "note": "the bug's issue, marked in the bug log"}
        ],
        "github": [{"title": "Issue", "note": "with the next phase's labels"}],
        "log": ["phase.decomposed"],
    },
]

P_DECISION = {
    "status": ("done", "built · v0.3"),
    "owner": {
        "roles": ["OWN"],
        "text": "The owner steers the run here: confirms the plan, answers a question, waives a check, holds "
        "a finding, resumes a run or starts a new one.",
        "dir": "both",
        "strong": True,
    },
    "step": {
        "kind": "decision",
        "title": "The decision log",
        "body": "Only /decision writes it, through its command; the skills record the owner's answers; a "
        "phase waits while a record due at it is open. Gate records: v4.4; the Decisions tab: v0.15.",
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
    "github": [{"title": "Linked to its issue", "note": "a record names its phase, issue or commit"}],
    "log": [],
}
P_MONITOR = {
    "feeds": True,
    "status": ("done", "built · v0.4"),
    "owner": {
        "roles": ["OWN"],
        "text": "The owner watches the run live, and opens an earlier run from the Run menu or History.",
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
        {"kind": "log", "title": "~/.claude/projects/ transcripts", "note": "tokens per step and per issue"},
    ],
    "github": [],
    "log": [],
}
MONITOR_SHOWS = [
    ("Now", "the node running: version › phase › step › wave › issue; the estimate to finish."),
    (
        "Waiting for the owner",
        "each held step, each question and each owner check, with how long it has waited.",
    ),
    ("Time", "the working time, with the time held for the owner and between sessions shown apart."),
    (
        "Run tree",
        "every phase, step, wave and issue with its status, fork, attempts and commit; each review with its "
        "findings.",
    ),
    ("Burn-down and velocity", "issues left and done over time; time per issue; the first-pass rate."),
    ("Failure surface", "what was sent back, failed, blocked or asked, with where and why."),
    ("Quality", "tests per phase, red and green; the review's findings and their progress."),
    ("Cost", "the tokens of each step, issue and review, priced at the API's list price."),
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
    for box in row["github"]:
        box["_title"] = wrap(box["title"], JIRA_W - 2 * PAD, 12, True)
        box["_note"] = wrap(box["note"], JIRA_W - 2 * PAD, 11.5) if box.get("note") else []
        box["_h"] = int(18 + len(box["_title"]) * 16 + len(box["_note"]) * 15)
    row["_log_h"] = int(16 + len(row["log"]) * 15) if row["log"] else 0


def p_step(cv, step, y):
    fill, stroke, dash = STEP_STYLE[step["kind"]]
    cv.rect(STEP_X, y, STEP_W, step["_h"], fill, stroke, rx=10, dash=dash, sw=1.8)
    if step.get("agent"):  # the agent that does the step
        w = pill_width(step["agent"], 11, icon_space=29)
        ai_chip(cv, STEP_X + STEP_W - PAD - w, y + 12, step["agent"], size=11, h=22)
    if step["kind"] == "check":  # a tag on the top border
        tx = STEP_X + PAD
        cv.rect(tx, y - 10, 106, 20, C["full"], C["full"], rx=10, sw=1)
        cv.text(tx + 53, y + 4, "full check only", 11, "#ffffff", "bold", anchor="middle")
    cy = y + PAD + 15
    cy += cv.text(STEP_X + PAD, cy, step["_title"], 15, C["ink"], "bold", lh=19.5) + 4
    cy += cv.text(STEP_X + PAD, cy, step["_body"], 12.5, C["text"], lh=16.5)
    if step["_reads"]:
        cv.text(STEP_X + PAD, cy + 6, step["_reads"], 11.5, C["muted"], style="italic", lh=15)


def owner_role(owner):
    """The role whose colour the owner's box takes: the first target role held, else the owner's."""
    return (owner.get("as") or owner["roles"])[0]


def p_owner(cv, owner, y):
    _, color, fill = ROLES[owner_role(owner)]
    cv.rect(OWNER_X, y, OWNER_W, owner["_h"], fill, color, rx=16, sw=2.6 if owner.get("strong") else 1.8)
    px = OWNER_X + PAD
    for role in owner["roles"]:
        px += role_pill(cv, px, y + PAD, role, short=True, size=11, h=22) + 5
    if owner.get("as"):  # the target's roles the owner holds at this step
        cv.text(px + 1, y + PAD + 15.5, "as", 11.5, C["muted"], "bold")
        px += 20
        for role in owner["as"]:
            avatar(cv, px + 10, y + PAD + 11, role, r=10)
            px += 23
    if owner.get("gate"):
        label, gst = owner["gate"]
        gx = OWNER_X + OWNER_W - PAD - pill_width(label, 11)
        opened = faded(cv, gst)
        gate_pill(cv, gx, y + PAD, label, size=11, h=22)
        unfade(cv, opened)
        status_mark(cv, gx - 11, y + PAD + 11, gst, STATUS[gst][1], r=7)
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
    """Draw the row's boxes and their arrows from y down, faded when Praxora has not built it, with its
    status on the step's top border; return the row's height."""
    status = row.get("status")
    opened = faded(cv, status[0]) if status else False
    h = p_row_boxes(cv, row, y)
    unfade(cv, opened)
    if status:
        status_tag(cv, STEP_X + STEP_W - 10, y - 10, status[0], right=True, text=status[1])
    return h


def p_row_boxes(cv, row, y):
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
        first = owner_role(owner)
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
    for box in row["github"]:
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
    join = by_key["release"]["_y"] - 16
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
    bg.text(20, 44, "Praxora's SDLC: the process in detail", 26, C["ink"], "bold")
    bg.text(
        20,
        72,
        "One phase of /ship-phase is shown; the frame repeats for each phase of the plan. The target's steps "
        "Praxora does not run yet are faded where the target puts them. Issues are on GitHub; code, "
        "documents and tags in git; every step appends to the event log.",
        13,
        C["muted"],
    )
    for x, w, fill, title, sub in LANES:
        bg.rect(x, LANES_TOP, w, bottom - LANES_TOP, fill, "#dee2e6", rx=12, sw=1)
        bg.text(x + w / 2, LANES_TOP + 26, title, 14, C["ink"], "bold", anchor="middle")
        bg.text(x + w / 2, LANES_TOP + 44, sub, 11.5, C["muted"], anchor="middle")
    bg.add(f'<line x1="20" y1="{LANES_TOP + 56}" x2="{PW - 20}" y2="{LANES_TOP + 56}" stroke="#dee2e6"/>')
    frame(
        bg, epic_top, epic_bot, C["ai"], "FOR EACH PHASE OF THE PLAN", "the next starts after this one ships"
    )
    frame(bg, cr_top, cr_bot, C["po"], "CHANGE REQUESTS", "at any time: a bug or a whole story")
    frame(bg, dec_top, dec_bot, C["gate"], "THE DECISION LOG", "the owner steers the process here")
    frame(bg, mon_top, mon_bot, C["operate"], "THE RUN MONITOR", "reads the event log, writes nothing")

    legend = Canvas()
    p_legend(legend, bottom + 30)
    items = bg.items + body.items + legend.items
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
    boxes = [
        (C["po_fill"], C["po"], 12, "the owner's action, in the colour"),
        (C["ai_fill"], C["ai"], 6, "a step of the run, with its skill"),
        (C["full_fill"], C["full"], 6, "a step only the full check runs"),
        (C["rel_fill"], C["release"], 6, "the release"),
        ("#ffffff", C["doc_stroke"], 2, "a document in the repository"),
        (C["git_fill"], C["release"], 12, "git: commits and tags"),
        (C["jira_fill"], C["jira"], 6, "GitHub: issues and labels"),
        (C["code_bg"], C["code_bg"], 6, "event log lines; the release notes"),
    ]
    for i, (fill, stroke, rx, label) in enumerate(boxes):
        x, y = 40 + (i % 4) * 375, top + 48 + (i // 4) * 38
        cv.rect(x, y, 44, 24, fill, stroke, rx=rx, sw=1.6)
        cv.add(
            f'<text x="{x + 54}" y="{y + 17}" font-size="12.5" fill="{C["text"]}" xml:space="preserve">'
            f"{escape(label)}</text>"
        )
        if i == 0:
            cv.text(x + 54, y + 33, "of the target role held;", 12.5, C["text"])
            pause_mark(cv, x + 210, y + 23, C["po"])
            cv.text(x + 224, y + 33, "waits", 12.5, C["text"])
    x, y = 40, top + 132
    x += role_pill(cv, x, y, "OWN", short=True, size=11, h=22) + 6
    label = "the owner, who holds every role; the target's:"
    cv.text(x, y + 15.5, label, 12.5, C["text"])
    x += text_width(label, 12.5) + 12
    for role in TARGET_ROLES:
        x += role_pill(cv, x, y, role, short=True, size=11, h=22) + 4
        label = ROLES[role][0]
        cv.text(x, y + 15.5, label, 12.5, C["text"])
        x += text_width(label, 12.5) + 18
    x += gate_pill(cv, x, y, "G1–G9", size=11, h=22) + 8
    cv.text(x, y + 15.5, "a quality gate; its mark: its status", 12.5, C["text"])
    status_key(cv, 40, top + 166)
    note = (
        "A failed step or a red gate stops the run: nothing is released, the run log stays open, and at the "
        "next /ship-phase the owner chooses to resume it or to start a new one."
    )
    cv.text(40, top + 218, note, 12.5, C["fail"], "bold")


# ================================================================ 4. what remains

RW = 1600
RM_X0, RM_W = 40, 1010  # the roadmap's versions
GAP_X0, GAP_W = 1074, 486  # what no version covers
BUILT_NOW = [
    "/ship-phase and its three presets",
    "3 Issues on GitHub",
    "4 Test plan",
    "5 Build: waves of forks",
    "6 Phase review and fixes",
    "7 Owner's trial · G7",
    "8 Release",
    "decision log · v0.3",
    "run monitor · v0.4",
    "event log and reconcile",
    "bug log",
]
# A version of the roadmap: its id, its name, its phases, what it brings to the SDLC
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
            "issues and releases",
            "Run panel",
            "install the pipeline",
        ],
    ),
    (
        "v0.19",
        "Design options",
        "one design question becomes two or three options, a comparison, a recommendation and the owner's "
        "recorded choice, from the Spec panel",
        ["station 2 Design", "G2 as the owner's recorded choice"],
    ),
    (
        "v0.20",
        "Spec from concept",
        "a concept, in any language, becomes the specification the pipeline builds from: six steps, from the "
        "vision to the design brief",
        ["the inputs of a new product"],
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
        ["stations 1–4 as a flow in the window"],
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
        ["GATE records", "G8 as a release gate", "G1 and G2 as approvals"],
    ),
    (
        "v5",
        "Farm",
        "worktrees and the session manager (v5.1); the scheduler and the merge queue (v5.2); agent identity, "
        "the independent reviewer and blocking per issue (v5.3)",
        ["Review 1 for each issue", "a merge queue"],
    ),
    (
        "v6",
        "Server",
        "the Linux box and the containers (v6.1); several projects in one server (v6.2); other machines and "
        "users (v6.3); isolation per user (v6.4)",
        ["several users, each with every right (D-004)"],
    ),
    (
        "v7",
        "Deployment",
        "the deploy agent, the environments, green main to dev (v7.1); production with the owner's "
        "confirmation, rollback and the Deploy panel (v7.2)",
        ["station 9 Deploy", "G9 as the owner's confirmation"],
    ),
]
# What no version of the roadmap covers: the part of the target, and why or what it waits for
NOT_PLANNED = [
    (
        "Four roles, each with its gates",
        "D-004: every user can do everything; to reopen with several users (v6)",
    ),
    ("G3–G6 as approvals with records", "no version names them; v4.4 covers the specification's approvals"),
    ("Task agents inside an issue", "one fork writes an issue's code, tests and documents"),
    ("Review 2 by a person", "no pull request per issue and no phase branch: issues merge to main"),
    ("The review before the owner's trial", "Praxora runs the trial first, then the phase review"),
    ("The Impact agent and the triage", "a bug goes to the bug log, a missing function to the decision log"),
    ("A new story inside the phase being built", "a phase is fixed once its issues are generated"),
    ("Jira", "D-003: GitHub only"),
    ("Tests in an environment, the deploy report", "v7 names the deploy and the rollback, not these tests"),
    ("L6 from the monitor's figures", "the rules change by the owner's decisions (D-073, D-082)"),
]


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
    for _title, note in NOT_PLANNED:
        lines = wrap(note, GAP_W - 70, 12)
        h = 30 + len(lines) * 15 + 12
        gaps.append((y, h, lines))
        y += h
    right_h = y - RM_TOP
    return versions, gaps, right_h, int(RM_TOP + 40 + max(left_h, right_h) + 90)


def roadmap_svg():
    cv = Canvas()
    versions, gaps, right_h, height = roadmap_layout()
    top = RM_TOP
    rows = [(v[0], v[1], lines, v[3], h) for v, (_, h, lines) in zip(ROADMAP_VERSIONS, versions, strict=True)]
    gap_rows = [(t, lines) for (t, _), (_, _, lines) in zip(NOT_PLANNED, gaps, strict=True)]

    cv.rect(0, 0, RW, height, "url(#bg)", rx=0, sw=0)
    cv.text(
        40, 50, "What remains: the roadmap's versions, and what no version covers yet", 30, C["ink"], "bold"
    )
    cv.text(
        40,
        80,
        "What Praxora's SDLC has today; then each version of ROADMAP.md with what it brings to the SDLC; on "
        "the right, the parts of the target no version covers, each with the decision or the fact behind it.",
        14.5,
        C["muted"],
    )
    # what is built
    cv.rect(40, 104, RW - 80, 104, "#ffffff", rx=16, sw=0, shadow=True)
    cv.rect(40, 104, 6, 104, C["release"], rx=3, sw=0)
    cv.text(
        64,
        132,
        "BUILT AND IN USE · 2026-12-10 · v0.6.0 RELEASED, v0.7 IN ITS TRIAL",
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
    # what no version covers
    cv.text(GAP_X0, top - 14, "NOT IN THE ROADMAP · A DECISION OR A NEW PHASE", 12, STATUS["none"][1], "bold")
    cv.rect(GAP_X0, top, GAP_W, right_h, "#ffffff", rx=14, sw=0, shadow=True)
    cv.rect(GAP_X0, top, 6, right_h, STATUS["none"][1], rx=3, sw=0)
    cv.text(
        GAP_X0 + 22,
        top + 30,
        wrap(
            "The target's parts Praxora has no phase for; each needs the owner's decision first.",
            GAP_W - 44,
            12.5,
        ),
        12.5,
        C["muted"],
        lh=16,
    )
    y = top + 70
    for i, (title, note) in enumerate(gap_rows):
        status_mark(cv, GAP_X0 + 34, y + 9, "none", STATUS["none"][1], r=8)
        cv.text(GAP_X0 + 52, y + 14, f"{i + 1}. {title}", 13, C["ink"], "bold")
        cv.text(GAP_X0 + 52, y + 32, note, 12, C["muted"], lh=15)
        y += 30 + len(note) * 15 + 12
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
