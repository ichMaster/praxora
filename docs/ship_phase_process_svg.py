"""Draw docs/ship-phase-process.svg: one run of /ship-phase-full-check as a process.

Three lanes: what the owner does, the steps the run takes, and the documents and artifacts each step writes
(what a step reads is in the step's own box); below them, the run monitor beside the whole run. The content is
the lists below, taken from the skills in .claude/skills/ and from .claude/pipeline/config.yaml;
docs/SHIP-PHASE-PROCESS.md describes the same process in tables. When a skill, a preset or a step changes,
change both and draw the file again:

    uv run python docs/ship_phase_process_svg.py [--out PATH]

Text is wrapped by an estimate of the font's character width, so look at the drawing after a change of text:
open the SVG in a browser, or render it with `rsvg-convert docs/ship-phase-process.svg -o <file>.png`.
"""

import argparse
import copy
from html import escape
from pathlib import Path

DEFAULT_OUT = Path(__file__).with_name("ship-phase-process.svg")

W = 1520
FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
TITLE = "/ship-phase-full-check: the process, the owner and the documents"
SUBTITLE = (
    "Preset all_checks_thorough: every check on. Paths of the per-phase documents are in "
    "specification/implementation/. One phase vA.B is shown; the frame repeats for each phase of the plan."
)

C = {
    "ink": "#212529", "muted": "#495057", "faint": "#868e96",
    "owner_bg": "#fff9f2", "owner_fill": "#fff0dc", "owner_stroke": "#e8590c", "owner_text": "#b23c00",
    "run_bg": "#f4f8fe", "step_fill": "#e3eefc", "step_stroke": "#1c64c8",
    "check_fill": "#eee8ff", "check_stroke": "#6741d9",
    "rel_fill": "#e3f5e8", "rel_stroke": "#2f9e44",
    "doc_bg": "#f6f6f7", "doc_fill": "#ffffff", "doc_stroke": "#868e96",
    "git_fill": "#e9f7ef", "git_stroke": "#2b8a3e",
    "log_fill": "#f8f9fa", "log_stroke": "#adb5bd",
    "mon_fill": "#e0f6f4", "mon_stroke": "#0c8599", "mon_text": "#0b7285",
    "fail": "#c92a2a",
}

# The geometry, in pixels.
OWNER_X, OWNER_W = 40, 360
LANE_RUN_X, LANE_RUN_W = 440, 560
STEP_X, STEP_W = 490, 460
STEP_CX = STEP_X + STEP_W // 2
DOC_X, DOC_W = 1050, 430
BUS_X = 1000  # the vertical segment the arrows to the documents share
LOOP_X = 465  # the loop back to the next phase
SKIP_X = 975  # the "no" branch round the version's review
PAD = 12
VGAP = 34
DIA_W, DIA_H = 290, 70
TOP = 170  # the first row, below the title and the lane headers
LANES_TOP = 96
LEGEND_H = 186

# ---------------------------------------------------------------- the content
#
# A row: the owner's box ("dir": the arrow's direction, to the step, from it or both; "wait": the line that
# says the run waits), the step's box ("kind": step, check (only the full check runs it), release, note,
# monitor), and the documents the step writes ("kind": doc, git, log). "diamond" adds a decision after the
# row.

PRE = [
    {
        "owner": {"text": "Types the command: /ship-phase-full-check vA.B (a phase), vA (a version) "
                          "or vA.B-vA.D (a range).", "wait": None, "dir": "to"},
        "step": {"kind": "step", "title": "Step 0 · The plan (ship-phase)",
                 "body": "Expands the selectors, adds every earlier phase not yet released, sorts the plan "
                         "in roadmap order, skips the released phases (tag vA.B.0 exists). Checks that gh is "
                         "logged in, the tree is clean and the gates are green.",
                 "reads": "config.yaml (preset all_checks_thorough), ROADMAP.md, the git tags, "
                          "run pending (an unfinished run)"},
        "docs": [],
    },
    {
        "owner": {"text": "Confirms the plan: the phases, the preset and the checks each phase runs, the "
                          "pauses to expect. If a run is unfinished: resume it, or start a new one.",
                  "wait": "The run waits for the answer", "dir": "both"},
        "step": {"kind": "step", "title": "Records the plan, starts the run log",
                 "body": "/decision record of the confirmed plan, committed alone; run start (or resume) "
                         "gives the run's id; the run's estimate is the first event.",
                 "reads": None},
        "docs": [
            {"kind": "doc", "title": ".praxora/decisions.jsonl + specification/DECISIONS.md",
             "note": "the plan as a decision record (only /decision writes them)"},
            {"kind": "log", "title": "tracking/runs/{run-id}/events.jsonl",
             "note": "every step below appends its events; gitignored; the dashboard reads it"},
        ],
    },
]

PHASE = [
    {
        "key": "test-plan",
        "owner": None,
        "step": {"kind": "step", "title": "0b · test-plan vA.B",
                 "body": "Maps every DoD item and Tests line of the phase to an automated test (layer, "
                         "file, name, fixtures) or to a numbered owner check.",
                 "reads": "ROADMAP.md §vA.B, ARCHITECTURE.md §Contracts, CONTRACTS.md, ACCESS.md, UX.md, "
                          "TESTING.md, tests/ and conftest.py, earlier testing and review documents"},
        "docs": [{"kind": "doc", "title": "vA.B-testing.md § Test plan",
                  "note": "the rows, the new fixtures, the owner checks"}],
    },
    {
        "owner": {"text": "Answers each open decision due at vA.B; settles a task the roadmap leaves "
                          "unclear; says which owner tasks are already done.",
                  "wait": "The phase waits while a decision is open", "dir": "both"},
        "step": {"kind": "step", "title": "1 · generate-issues vA.B",
                 "body": "Reconciles the phase with the real code and the earlier fixes; splits it into "
                         "2-5 issues with exact dependencies and waves; each open bug becomes an issue.",
                 "reads": "/decision due vA.B, ROADMAP.md, VISION.md, the specification, the Test plan, "
                          "CLAUDE.md, guide.md, app/ tracking/ tests/, earlier execution reports and code "
                          "reviews, vA.B-bugs.md"},
        "docs": [{"kind": "doc", "title": "vA.B-issues.md",
                  "note": "issues PRAX-###, dependency tree, waves"},
                 {"kind": "doc", "title": "vA.B-bugs.md", "note": "each open bug gets its issue id"}],
    },
    {
        "owner": None,
        "step": {"kind": "step", "title": "2 · upload-issues",
                 "body": "Creates the labels and the issues one by one, with their dependency comments.",
                 "reads": "vA.B-issues.md"},
        "docs": [{"kind": "git", "title": "GitHub issues",
                  "note": "labels vA.B::phase, vA.B::size, vA.B::area"},
                 {"kind": "doc", "title": "vA.B-github-report.md", "note": "PRAX-### → GitHub #N"}],
    },
    {
        "owner": {"text": "Before wave 1: agrees when each owner (ops) step is done. During the waves: "
                          "answers a fork's question; after a failed issue, chooses to go on or to stop.",
                  "wait": "Waits at the start; a question holds only its issue", "dir": "both"},
        "step": {"kind": "step", "title": "3 · execute-issues vA.B::phase",
                 "body": "Waves of up to 3 forks, each in its own git worktree running the whole suite; "
                         "merges one commit per issue and runs every gate after each merge; pushes; closes "
                         "the issues that have no owner check.",
                 "reads": "vA.B-issues.md, vA.B-github-report.md, the specification, CLAUDE.md, guide.md "
                          "(Implement, Security, Tests)"},
        "docs": [{"kind": "git", "title": "git: one commit per issue (PRAX-###: …)",
                  "note": "code and tests; a contract change also updates ARCHITECTURE.md, CONTRACTS.md, "
                          "ACCESS.md, access.toml"},
                 {"kind": "git", "title": "GitHub: issues closed", "note": "or left open as awaiting owner"},
                 {"kind": "doc", "title": "decisions.jsonl", "note": "the owner's answers at this step"}],
    },
    {
        "owner": {"text": "Starts Dev (uv run praxora) at the named commit, opens a project of their "
                          "choice and runs each check. Answers each one: confirmed, failed (what happened) "
                          "or waived (why). After a fix, restarts the build and tries the check again.",
                  "wait": "The run waits for every answer", "dir": "both", "strong": True},
        "step": {"kind": "step", "title": "4 · owner-trial vA.B",
                 "body": "Hands over the numbered checklist with the commit to try; records the processes "
                         "and ports before and after; a failed check gets a failure record F{n} and a fix "
                         "commit. Then closes the issues and writes the execution report.",
                 "reads": "vA.B-testing.md (Owner checks), ROADMAP.md Manual (owner) DoD, "
                          "guide.md § Owner trial"},
        "docs": [{"kind": "doc", "title": "vA.B-testing.md § Owner trial",
                  "note": "each answer, failures F{n}, Left behind"},
                 {"kind": "doc", "title": "vA.B-execution-report.md",
                  "note": "issues, commits, gates, checks"},
                 {"kind": "git", "title": "git: fix(<area>): … (owner trial, PRAX-###)", "note": None},
                 {"kind": "doc", "title": "decisions.jsonl", "note": "each waived check"}],
    },
    {
        "owner": None,
        "step": {"kind": "check", "title": "4b · test-audit vA.B",
                 "body": "Checks the tests against the strategy and the plan: coverage, contracts pinned, "
                         "no network, no skips, isolation; runs the whole suite twice at once in two "
                         "worktrees.",
                 "reads": "vA.B-testing.md, vA.B-issues.md, the phase's commits, TESTING.md, CONTRACTS.md"},
        "docs": [{"kind": "doc", "title": "vA.B-testing.md § Audit",
                  "note": "the checks and ranked findings"}],
    },
    {
        "owner": None,
        "step": {"kind": "check", "title": "5a · the plugins' checks",
                 "body": "agent-sdk-verifier-py over the chat code; claude-security: the threat model and "
                         "the scan of the whole repository.",
                 "reads": "the code"},
        "docs": [{"kind": "doc", "title": "→ vA.B-code-review.md",
                  "note": "their findings, with the plugin's name and version"}],
    },
    {
        "key": "review",
        "owner": {"text": "In either review: decides a HIGH or MEDIUM finding that cannot be fixed now "
                          "(an open decision record), and a borderline call the review asks.",
                  "wait": "Waits only for such a finding", "dir": "both"},
        "step": {"kind": "step", "title": "5 · review-and-fix-issues vA.B",
                 "body": "Reviews the phase's code with the audit's and the plugins' findings; fixes every "
                         "HIGH and MEDIUM finding with a regression test, every gate after each fix; a LOW "
                         "finding is only recorded.",
                 "reads": "the phase's commits and files, vA.B-testing.md § Audit, guide.md § Review and "
                          "§ Security, ROADMAP.md, ARCHITECTURE.md"},
        "docs": [{"kind": "doc", "title": "vA.B-code-review.md",
                  "note": "findings, Fixes applied, Architecture impact"},
                 {"kind": "git", "title": "git: fix(<area>): … (code review #N)", "note": None}],
        "diamond": {"text": "Last phase of version vA in the plan?", "key": "version", "down": "yes"},
    },
    {
        "key": "version-review",
        "owner": None,
        "step": {"kind": "check", "title": "5b · review-and-fix-issues vA --at vA.B",
                 "body": "Reviews every phase of vA built so far as one whole, with the earlier reviews' "
                         "open findings; fixes HIGH and MEDIUM.",
                 "reads": "every vA.*-code-review.md and vA.*-version-code-review.md, the code of every "
                          "phase of vA"},
        "docs": [{"kind": "doc", "title": "vA.B-version-code-review.md", "note": None},
                 {"kind": "doc", "title": "earlier review documents",
                  "note": "a finding found gone: its Status becomes FIXED with the commit"},
                 {"kind": "git", "title": "git: fix(<area>): … (version review #N)", "note": None}],
    },
    {
        "key": "release",
        "owner": {"text": "Only when a manual check is not confirmed: waives it (a decision record, named in "
                          "the release notes) or stops the run.",
                  "wait": "Waits only in that case", "dir": "to"},
        "step": {"kind": "release", "title": "6 · every gate, then release-version A.B.0",
                 "body": "Runs the lint and the whole suite on the commit to be released; bumps the "
                         "version; commits, tags vA.B.0 and pushes.",
                 "reads": "vA.B-execution-report.md, vA.B-bugs.md, git log since the last tag, CONTRACTS.md"},
        "docs": [{"kind": "doc", "title": "VERSION, pyproject.toml, uv.lock, RELEASE.txt",
                  "note": "CLAUDE.md (Latest release), ROADMAP.md (Status), vA.B-bugs.md (fixed)"},
                 {"kind": "git", "title": "git: Release vA.B.0, annotated tag vA.B.0", "note": "pushed"}],
    },
    {
        "owner": {"text": "Reads the phase's report: issues → GitHub numbers, commits, the checks confirmed "
                          "or waived, the findings, the tag, the reconcile result.",
                  "wait": None, "dir": "from"},
        "step": {"kind": "step", "title": "Report the phase to chat",
                 "body": "Runs reconcile on the run so far: where the skills' events, the hooks' events "
                         "and git disagree. A report, never a gate.",
                 "reads": "events.jsonl, git"},
        "docs": [{"kind": "log", "title": "tracking/runs/{run-id}/reconcile.md", "note": "gitignored"}],
        "diamond": {"text": "Another phase in the plan?", "key": "next", "down": "no"},
    },
]

POST = [
    {
        "owner": {"text": "Installs the release as Stable when they choose: uv tool install --force "
                          "git+ssh://…/praxora@vA.B.0. Claude prints the command and the way back, and never "
                          "runs it.",
                  "wait": None, "dir": "from"},
        "step": {"kind": "step", "title": "End of the run",
                 "body": "run finish writes run.end; reconcile of the whole run; the overall summary: "
                         "the phases shipped, the findings fixed and held, what is next.",
                 "reads": "events.jsonl, git"},
        "docs": [{"kind": "log", "title": "events.jsonl: run.end; reconcile.md", "note": None}],
    },
    {
        "after": "dotted",
        "owner": {"text": "Works with Stable. A failure in daily use is a bug in vA.B-bugs.md of the release "
                          "in use; a function they miss is an open decision record.",
                  "wait": None, "dir": "to"},
        "step": {"kind": "note", "title": "The next /ship-phase",
                 "body": "Its generate-issues turns each open bug into an issue with a regression test; "
                         "an open decision due at a phase holds that phase until the owner answers it.",
                 "reads": None},
        "docs": [{"kind": "doc", "title": "vA.B-bugs.md, decisions.jsonl", "note": "inputs of the next run"}],
    },
]

MONITOR = {
    "feeds": True,
    "owner": {"text": "Optional, before or during the run: starts the dashboard "
                      "(tracking/dashboard/start.sh --open) and watches the run at http://127.0.0.1:8420; "
                      "picks an earlier run from the Run menu or History; stops it with stop.sh.",
              "wait": None, "dir": "both"},
    "step": {"kind": "monitor", "title": "The run monitor: tracking/dashboard, 127.0.0.1:8420",
             "body": "Follows the active run live over a socket; with no active run it shows the newest. It "
                     "listens on localhost only, reads the runs folder and the transcripts, writes nothing, "
                     "and never stops or slows the run; the run does not need it.",
             "reads": None},
    "docs": [
        {"kind": "log", "title": "tracking/runs/{run-id}/events.jsonl",
         "note": "the events of every step above (runs.emit, runs.run), and the hooks' tool.used event "
                 "for each Bash, Write and Edit call"},
        {"kind": "log", "title": "tracking/runs/current", "note": "names the active run"},
        {"kind": "log", "title": "~/.claude/projects/ (Claude Code's transcripts)",
         "note": "each message's model and token counts, for the tokens panel"},
    ],
}

MONITOR_SHOWS = [
    ("Header", "the working time: the clock stops while the run waits for the owner and between sessions, "
               "both shown apart; Now, the node running (v0 › v0.7 › execute-issues › wave 1 › PRAX-024); "
               "Estimated to finish, a range; the run's health: what waits for the owner, a log line set "
               "aside or torn."),
    ("Key figures", "phases done of planned, issues done of known, issues sent back, tests passed and "
                    "failed, time per issue, review findings open of raised, tokens."),
    ("Run tree", "version › phase › step › wave › issue with its fork, each with its status and working "
                 "time; the running node bold; a review with its findings settled of raised, one row per "
                 "finding; a skipped step with its reason."),
    ("Burn-down", "the issues left and done over time; a band while phases are not yet split into issues."),
    ("Velocity", "a bar per finished issue in the order it finished, and the mean; an issue with several "
                 "attempts marked."),
    ("Where the time went", "each step's working time and its time waiting for the owner; each review "
                            "split into reviewing, each fix with its gate runs, and the rest."),
    ("Failure surface", "what was sent back, failed, blocked or asked, each with where, when and why."),
    ("Tests by phase", "each phase's gate runs, the fixes' runs among them, the test commands the hooks saw, "
                       "red and green."),
    ("Review findings", "the findings by severity and outcome: fixed, deferred, held."),
    ("Where the tokens went", "by step, by review (reviewing, each fix, the rest) and by each issue's fork; "
                              "the token calculator prices them at the API's list price (the run uses the "
                              "subscription)."),
    ("History", "every run of the runs folder, and the Run menu to open an earlier one."),
]

LEGEND_BOXES = [
    ("owner", "the owner's action;"),
    ("step", "a step of the run"),
    ("check", "a step only the full check runs"),
    ("release", "the release"),
    ("doc", "a document in the repository"),
    ("git", "git commits, tags, GitHub issues"),
    ("log", "the run log (gitignored)"),
    ("monitor", "the run monitor"),
]
LEGEND_ARROWS = [
    (C["ink"], None, "a-dark", "the order of the steps"),
    (C["owner_stroke"], "7 4", "a-owner", "the owner and the step exchange"),
    (C["faint"], None, "a-gray", "the step writes the document"),
    (C["step_stroke"], "8 4", None, "back to the next phase"),
]
FAILURE_NOTE = (
    "A failed step or a red gate stops the run: the step ends as fail, nothing is released, the run log "
    "stays open, and at the next /ship-phase the owner chooses to resume it or to start a new run."
)

STEP_STYLE = {
    "step": (C["step_fill"], C["step_stroke"], None),
    "check": (C["check_fill"], C["check_stroke"], None),
    "release": (C["rel_fill"], C["rel_stroke"], None),
    "note": ("#ffffff", C["step_stroke"], "6 4"),
    "monitor": (C["mon_fill"], C["mon_stroke"], None),
}


# ---------------------------------------------------------------- the canvas


def wrap(text, width_px, size, bold=False):
    """Split text into lines that fit width_px, by an estimate of the font's character width."""
    max_chars = max(8, int(width_px / (size * (0.585 if bold else 0.535))))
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

    def text(self, x, y, lines, size, fill=C["ink"], weight="normal", style="normal", anchor="start",
             lh=None):
        """Write lines from (x, y) down; return the height they take."""
        lh = lh or round(size * 1.32, 1)
        spans = "".join(
            f'<tspan x="{x}" dy="{0 if i == 0 else lh}">{escape(line)}</tspan>'
            for i, line in enumerate(lines)
        )
        self.add(f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" '
                 f'font-style="{style}" text-anchor="{anchor}">{spans}</text>')
        return len(lines) * lh

    def rect(self, x, y, w, h, fill, stroke, rx=8, dash=None, sw=1.5):
        dashes = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" '
                 f'stroke="{stroke}" stroke-width="{sw}"{dashes}/>')

    def path(self, d, stroke, marker=None, dash=None, sw=1.6, marker_start=None):
        end = f' marker-end="url(#{marker})"' if marker else ""
        start = f' marker-start="url(#{marker_start})"' if marker_start else ""
        dashes = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="{sw}"{dashes}{end}{start}/>')

    def pause_mark(self, x, y):
        self.add(f'<rect x="{x}" y="{y}" width="3.5" height="12" fill="{C["owner_text"]}"/>'
                 f'<rect x="{x + 6}" y="{y}" width="3.5" height="12" fill="{C["owner_text"]}"/>')

    def flow(self, x, y1, y2):
        self.path(f"M{x},{y1} V{y2 - 2}", C["ink"], "a-dark", sw=1.8)

    def frame(self, top, bottom, color, heading, sub):
        self.add(f'<rect x="28" y="{top}" width="{W - 56}" height="{bottom - top}" rx="14" fill="none" '
                 f'stroke="{color}" stroke-width="2" stroke-dasharray="10 6"/>')
        self.add(f'<rect x="40" y="{top + 10}" width="360" height="44" rx="10" fill="{color}"/>')
        self.text(54, top + 28, [heading], 11.5, "#ffffff", "bold")
        self.text(54, top + 46, [sub], 12, "#ffffff")


# ---------------------------------------------------------------- measuring


def measure(row):
    """Wrap the row's text and store each box's height in it."""
    step = row["step"]
    tag = 118 if step["kind"] == "check" else 0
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
        h = PAD + 24 + len(owner["_lines"]) * 16.5 + (20 if owner.get("wait") else 0)
        owner["_h"] = int(h + PAD)

    for doc in row["docs"]:
        doc["_title"] = wrap(doc["title"], DOC_W - 2 * PAD - 14, 12, True)
        doc["_note"] = wrap(doc["note"], DOC_W - 2 * PAD - 14, 11.5) if doc.get("note") else []
        doc["_h"] = int(2 * 9 + len(doc["_title"]) * 16 + len(doc["_note"]) * 15)


# ---------------------------------------------------------------- drawing


def draw_step(cv, step, y):
    fill, stroke, dash = STEP_STYLE[step["kind"]]
    cv.rect(STEP_X, y, STEP_W, step["_h"], fill, stroke, rx=10, dash=dash, sw=1.8)
    if step["kind"] == "check":
        tag_x, tag_w = STEP_X + STEP_W - PAD - 106, 106
        cv.rect(tag_x, y + 9, tag_w, 20, C["check_stroke"], C["check_stroke"], rx=10, sw=1)
        cv.text(tag_x + tag_w / 2, y + 23, ["full check only"], 11, "#ffffff", "bold", anchor="middle")
    cy = y + PAD + 15
    cy += cv.text(STEP_X + PAD, cy, step["_title"], 15, C["ink"], "bold", lh=19.5) + 4
    cy += cv.text(STEP_X + PAD, cy, step["_body"], 12.5, C["ink"], lh=16.5)
    if step["_reads"]:
        cv.text(STEP_X + PAD, cy + 6, step["_reads"], 11.5, C["muted"], style="italic", lh=15)


def draw_owner(cv, owner, y):
    cv.rect(OWNER_X, y, OWNER_W, owner["_h"], C["owner_fill"], C["owner_stroke"], rx=16,
            sw=2.6 if owner.get("strong") else 1.8)
    px, py = OWNER_X + PAD + 6, y + PAD + 6  # a person mark: a head and shoulders
    cv.add(f'<circle cx="{px}" cy="{py}" r="4.5" fill="{C["owner_stroke"]}"/>')
    cv.add(f'<path d="M{px - 7},{py + 13} a7,7 0 0 1 14,0 z" fill="{C["owner_stroke"]}"/>')
    cv.text(OWNER_X + PAD + 20, y + PAD + 11, ["OWNER"], 11.5, C["owner_text"], "bold")
    cy = y + PAD + 37
    cy += cv.text(OWNER_X + PAD, cy, owner["_lines"], 12.5, C["ink"], lh=16.5)
    if owner.get("wait"):
        cv.pause_mark(OWNER_X + PAD, cy - 4)
        cv.text(OWNER_X + PAD + 14, cy + 6, [owner["wait"]], 11.5, C["owner_text"], "bold")


def draw_doc(cv, doc, y):
    x, w, h = DOC_X, DOC_W, doc["_h"]
    if doc["kind"] == "doc":
        fold = 14
        cv.add(f'<path d="M{x},{y} h{w - fold} l{fold},{fold} v{h - fold} h{-w} z" fill="{C["doc_fill"]}" '
               f'stroke="{C["doc_stroke"]}" stroke-width="1.4"/>')
        cv.add(f'<path d="M{x + w - fold},{y} v{fold} h{fold}" fill="none" stroke="{C["doc_stroke"]}" '
               f'stroke-width="1.4"/>')
    elif doc["kind"] == "git":
        cv.rect(x, y, w, h, C["git_fill"], C["git_stroke"], rx=h / 2 if h < 40 else 14, sw=1.4)
    else:
        cv.rect(x, y, w, h, C["log_fill"], C["log_stroke"], rx=4, dash="5 4", sw=1.4)
    cy = y + 21
    cy += cv.text(x + PAD, cy, doc["_title"], 12, C["ink"], "bold", lh=16)
    if doc["_note"]:
        cv.text(x + PAD, cy, doc["_note"], 11.5, C["muted"], lh=15)


def draw_row(cv, row, y):
    """Draw the row's three boxes and their arrows from y down; return the row's height."""
    step = row["step"]
    draw_step(cv, step, y)
    s_top, s_bot = y, y + step["_h"]
    row["_y"], row["_bot"] = y, s_bot
    heights = [step["_h"]]

    owner = row.get("owner")
    if owner:
        draw_owner(cv, owner, y)
        heights.append(owner["_h"])
        o_bot = y + owner["_h"]
        row["_owner_bot"] = o_bot
        ay = (y + min(o_bot, s_bot)) / 2
        x1, x2 = OWNER_X + OWNER_W, STEP_X
        if owner["dir"] == "to":
            cv.path(f"M{x1},{ay} H{x2 - 2}", C["owner_stroke"], "a-owner", dash="7 4", sw=2)
        elif owner["dir"] == "from":
            cv.path(f"M{x2},{ay} H{x1 + 2}", C["owner_stroke"], "a-owner", dash="7 4", sw=2)
        else:
            cv.path(f"M{x1 + 2},{ay} H{x2 - 2}", C["owner_stroke"], "a-owner", dash="7 4", sw=2,
                    marker_start="a-owner-s")

    dy = y
    for doc in row["docs"]:
        doc["_y"] = dy
        draw_doc(cv, doc, dy)
        mid = dy + doc["_h"] / 2
        sy = max(s_top + 14, min(s_bot - 14, mid))
        straight = abs(sy - mid) < 0.5
        if row.get("feeds"):  # the document feeds the step: the arrow points left
            route = f"H{STEP_X + STEP_W + 2}" if straight else f"H{BUS_X} V{sy} H{STEP_X + STEP_W + 2}"
            cv.path(f"M{DOC_X},{mid} {route}", C["mon_stroke"], "a-mon", sw=1.6)
        else:
            route = f"H{DOC_X - 2}" if straight else f"H{BUS_X} V{mid} H{DOC_X - 2}"
            cv.path(f"M{STEP_X + STEP_W},{sy} {route}", C["faint"], "a-gray", sw=1.4)
        dy += doc["_h"] + 8
    heights.append(dy - 8 - y)
    return max(heights)


def draw_diamond(cv, cx, cy, label):
    cv.add(f'<path d="M{cx},{cy - DIA_H / 2} L{cx + DIA_W / 2},{cy} L{cx},{cy + DIA_H / 2} '
           f'L{cx - DIA_W / 2},{cy} z" fill="#ffffff" stroke="{C["ink"]}" stroke-width="1.6"/>')
    lines = wrap(label, DIA_W - 70, 12.5, True)
    cv.text(cx, cy - (len(lines) - 1) * 8 + 4, lines, 12.5, C["ink"], "bold", anchor="middle", lh=16)


def draw_monitor_shows(cv, top):
    """The box that lists what the monitor's page shows, in two columns; return its height."""
    col_w = 690
    cols_x = (54, 54 + col_w + 30)
    items = []
    for i, (name, desc) in enumerate(MONITOR_SHOWS):
        lines = wrap(f"{i + 1}. {name}: {desc}", col_w - 10, 12.5)
        items.append((lines, len(lines) * 16.5 + 8))
    half = (len(items) + 1) // 2
    columns = (items[:half], items[half:])
    height = int(48 + max(sum(h for _, h in col) for col in columns) + 12)
    cv.rect(40, top, W - 80, height, "#ffffff", C["mon_stroke"], rx=10, sw=1.8)
    cv.text(56, top + 28, ["What the monitor shows (each chart also as a table)"], 15, C["mon_text"], "bold")
    for x, column in zip(cols_x, columns, strict=True):
        cy = top + 52
        for lines, h in column:
            name_end = lines[0].find(":") + 1  # the number and the part's name in bold
            cv.add(f'<text x="{x}" y="{cy}" font-size="12.5" fill="{C["ink"]}"><tspan font-weight="bold">'
                   f'{escape(lines[0][:name_end])}</tspan>{escape(lines[0][name_end:])}</text>')
            if len(lines) > 1:
                cv.text(x, cy + 16.5, lines[1:], 12.5, C["ink"], lh=16.5)
            cy += h
    return height


def draw_body(cv, pre, phase, post, monitor):
    """Draw every row and the connections between them; return the positions the frames need."""
    for row in pre + phase + post + [monitor]:
        measure(row)

    y, prev_bot = TOP, None
    for row in pre:
        if prev_bot is not None:
            cv.flow(STEP_CX, prev_bot, y)
        y += draw_row(cv, row, y) + VGAP
        prev_bot = row["_bot"]

    # the phase
    phase_top = y - 6
    y += 52
    cv.flow(STEP_CX, prev_bot, y)
    diamonds = {}
    for i, row in enumerate(phase):
        if i > 0:
            cv.flow(STEP_CX, prev_bot, y)
        y += draw_row(cv, row, y) + VGAP
        prev_bot = row["_bot"]
        if row.get("diamond"):
            cy = y + DIA_H / 2 - 6
            cv.flow(STEP_CX, prev_bot, cy - DIA_H / 2)
            draw_diamond(cv, STEP_CX, cy, row["diamond"]["text"])
            diamonds[row["diamond"]["key"]] = cy
            prev_bot = cy + DIA_H / 2
            y = prev_bot + VGAP + 8
            cv.text(STEP_CX + 8, prev_bot + 18, [row["diamond"]["down"]], 12, C["ink"], "bold")
    phase_bot = diamonds["next"] + DIA_H / 2 + 40
    by_key = {row["key"]: row for row in phase if "key" in row}

    # not the last phase of the version: round the version's review, into the arrow to the release
    d = diamonds["version"]
    join_y = by_key["release"]["_y"] - 16
    cv.path(f"M{STEP_CX + DIA_W / 2},{d} H{SKIP_X} V{join_y} H{STEP_CX}", C["ink"], None, sw=1.8)
    cv.text(STEP_CX + DIA_W / 2 + 10, d - 8, ["no"], 12, C["ink"], "bold")

    # another phase: back to its test plan
    d = diamonds["next"]
    join_y = by_key["test-plan"]["_y"] - 16
    cv.path(f"M{STEP_CX - DIA_W / 2},{d} H{LOOP_X} V{join_y} H{STEP_CX}", C["step_stroke"], None, sw=2,
            dash="8 4")
    cv.text(LOOP_X + 8, d - 8, ["yes: the next phase"], 12, C["step_stroke"], "bold")

    # the owner of the phase's review answers in the version's review too
    version_review = by_key["version-review"]
    mid = version_review["_y"] + version_review["step"]["_h"] / 2
    cv.path(f"M{OWNER_X + OWNER_W},{by_key['review']['_owner_bot'] - 16} H428 V{mid} H{STEP_X - 2}",
            C["owner_stroke"], "a-owner", dash="7 4", sw=2)

    # after the phases
    y = phase_bot + 30
    cv.flow(STEP_CX, diamonds["next"] + DIA_H / 2, y)
    prev_bot = None
    for row in post:
        if prev_bot is not None:
            if row.get("after") == "dotted":
                cv.path(f"M{STEP_CX},{prev_bot} V{y - 2}", C["faint"], "a-gray", dash="3 4", sw=1.6)
            else:
                cv.flow(STEP_CX, prev_bot, y)
        y += draw_row(cv, row, y) + VGAP
        prev_bot = row["_bot"]

    # the run monitor
    monitor_top = y - VGAP + 30
    y = monitor_top + 70
    y += draw_row(cv, monitor, y) + 26
    cv.path(f"M{STEP_CX},{monitor['_bot']} V{y - 2}", C["mon_stroke"], "a-mon", sw=1.8)
    y += draw_monitor_shows(cv, y) + 20
    monitor_bot = y

    # the run log the steps append to is the log the monitor reads: a line down the right margin
    log, source = pre[1]["docs"][1], monitor["docs"][0]
    log_mid, source_mid = log["_y"] + log["_h"] / 2, source["_y"] + source["_h"] / 2
    cv.add(f'<path d="M{DOC_X + DOC_W},{log_mid} H{W - 5} V{source_mid} H{DOC_X + DOC_W + 2}" fill="none" '
           f'stroke="{C["mon_stroke"]}" stroke-width="1.6" stroke-dasharray="6 4" marker-end="url(#a-mon)"/>')
    label_y = (log_mid + source_mid) / 2
    cv.add(f'<text x="{W - 10}" y="{label_y}" font-size="11.5" font-weight="bold" fill="{C["mon_text"]}" '
           f'text-anchor="middle" transform="rotate(-90 {W - 10} {label_y})">'
           f'the same log, appended to by every step</text>')

    return {
        "phase": (phase_top, phase_bot),
        "monitor": (monitor_top, monitor_bot),
        "bottom": monitor_bot + 10,
    }


def draw_background(cv, layout, height):
    cv.add(f'<rect x="0" y="0" width="{W}" height="{height}" fill="#ffffff"/>')
    cv.text(20, 40, [TITLE], 24, C["ink"], "bold")
    cv.text(20, 66, [SUBTITLE], 13.5, C["muted"])
    lanes = (
        (20, 400, C["owner_bg"], "OWNER", "a person: what they decide and do"),
        (LANE_RUN_X, LANE_RUN_W, C["run_bg"], "THE RUN", "Claude: /ship-phase and its skills"),
        (1020, 480, C["doc_bg"], "DOCUMENTS AND ARTIFACTS",
         "what each step writes; what it reads is in its box"),
    )
    for x, w, fill, title, sub in lanes:
        cv.add(f'<rect x="{x}" y="{LANES_TOP}" width="{w}" height="{layout["bottom"] - LANES_TOP}" rx="12" '
               f'fill="{fill}" stroke="#dee2e6"/>')
        cv.add(f'<text x="{x + w / 2}" y="{LANES_TOP + 26}" font-size="15" font-weight="bold" '
               f'fill="{C["ink"]}" text-anchor="middle" letter-spacing="1">{escape(title)}</text>')
        cv.text(x + w / 2, LANES_TOP + 45, [sub], 12, C["muted"], anchor="middle")
    cv.add(f'<line x1="20" y1="{LANES_TOP + 58}" x2="{W - 20}" y2="{LANES_TOP + 58}" stroke="#dee2e6"/>')
    cv.frame(*layout["phase"], C["step_stroke"], "FOR EACH PHASE vA.B OF THE PLAN, IN ROADMAP ORDER",
             "the next phase starts only after this one is released")
    cv.frame(*layout["monitor"], C["mon_stroke"], "THE RUN MONITOR, BESIDE THE WHOLE RUN",
             "it reads the run log; it writes nothing")


def draw_legend(cv, top):
    cv.rect(20, top, W - 40, LEGEND_H, "#ffffff", "#ced4da", rx=12, sw=1)
    cv.text(40, top + 30, ["Legend"], 15, C["ink"], "bold")
    boxes = {
        "owner": (C["owner_fill"], C["owner_stroke"], 12),
        "step": (C["step_fill"], C["step_stroke"], 6),
        "check": (C["check_fill"], C["check_stroke"], 6),
        "release": (C["rel_fill"], C["rel_stroke"], 6),
        "monitor": (C["mon_fill"], C["mon_stroke"], 6),
        "git": (C["git_fill"], C["git_stroke"], 12),
    }
    for i, (kind, label) in enumerate(LEGEND_BOXES):
        x, y = 40 + (i % 4) * 365, top + 50 + (i // 4) * 40
        if kind in boxes:
            fill, stroke, rx = boxes[kind]
            cv.rect(x, y, 44, 24, fill, stroke, rx=rx, sw=1.8)
        elif kind == "doc":
            cv.add(f'<path d="M{x},{y} h34 l10,10 v14 h-44 z" fill="#ffffff" stroke="{C["doc_stroke"]}" '
                   f'stroke-width="1.4"/><path d="M{x + 34},{y} v10 h10" fill="none" '
                   f'stroke="{C["doc_stroke"]}" stroke-width="1.4"/>')
        else:
            cv.rect(x, y, 44, 24, C["log_fill"], C["log_stroke"], rx=4, dash="5 4", sw=1.4)
        cv.text(x + 54, y + 17, [label], 12.5, C["ink"])
        if kind == "owner":
            cv.pause_mark(x + 180, y + 6)
            cv.text(x + 194, y + 17, ["the run waits"], 12.5, C["ink"])
    y = top + 50 + 2 * 40 + 12
    for i, (color, dash, marker, label) in enumerate(LEGEND_ARROWS):
        x = 40 + i * 365
        cv.path(f"M{x},{y} H{x + 44}", color, marker, dash=dash, sw=2)
        cv.text(x + 54, y + 5, [label], 12.5, C["ink"])
    cv.text(40, y + 40, [FAILURE_NOTE], 12.5, C["fail"], "bold")


def defs():
    markers = [
        f'<marker id="{mid}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
        f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{color}"/></marker>'
        for mid, color in (("a-mon", C["mon_stroke"]), ("a-dark", C["ink"]), ("a-gray", C["faint"]),
                           ("a-owner", C["owner_stroke"]))
    ]
    markers.append(f'<marker id="a-owner-s" viewBox="0 0 10 10" refX="1" refY="5" markerWidth="7" '
                   f'markerHeight="7" orient="auto"><path d="M10,0 L0,5 L10,10 z" '
                   f'fill="{C["owner_stroke"]}"/></marker>')
    return "<defs>" + "".join(markers) + "</defs>"


def build():
    """Return the whole SVG document."""
    pre, phase, post, monitor = copy.deepcopy((PRE, PHASE, POST, MONITOR))
    body = Canvas()
    layout = draw_body(body, pre, phase, post, monitor)
    legend_top = layout["bottom"] + 30
    height = int(legend_top + LEGEND_H + 20)
    background, legend = Canvas(), Canvas()
    draw_background(background, layout, height)
    draw_legend(legend, legend_top)
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" viewBox="0 0 {W} {height}" '
        f'font-family="{FONT}">',
        f"<title>{escape(TITLE)}</title>",
        defs(),
        *background.items,
        *body.items,
        *legend.items,
        "</svg>",
    ]) + "\n"


def main():
    parser = argparse.ArgumentParser(description="Draw the /ship-phase-full-check process as an SVG.")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT,
                        help=f"where to write the SVG (default {DEFAULT_OUT})")
    args = parser.parse_args()
    args.out.write_text(build(), encoding="utf-8")
    print(args.out)


if __name__ == "__main__":
    main()
