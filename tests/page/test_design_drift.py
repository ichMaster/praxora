"""How far the page has drifted from the design handoff's screenshots (TESTING.md §The design checks).

Every screen of `tests/design/screens.py` is rendered in both themes and compared with its screenshot; its
drift (the percentage of pixels that differ) must stay within `tolerance` of its baseline in
`tests/design/drift.json`.
Above it, the page moved away from the design: fix the page, or have the owner decide to raise the baseline.
Below it, the page came closer: lower the baseline, so it cannot drift back. Both go through the report:
`uv run python -m tests.design.report`.
"""

from __future__ import annotations

import re

import pytest

from tests.design.drift import load_baselines, measure
from tests.design.screens import DESIGN, HANDOFFS, NOT_COMPARED, SCREENS, THEMES, shot_path

BASELINES = load_baselines()
DECISION = re.compile(r"^D-\d{3,}$")


# ── the map and the baselines, without a browser ─────────────────────────────────────────────────────


def test_every_screenshot_is_mapped():
    mapped = {(s.handoff, s.shot) for s in SCREENS}
    assert len(mapped) == len(SCREENS), "a screenshot is mapped twice"
    for handoff in HANDOFFS:
        for theme in THEMES:
            folder = shot_path(handoff, theme, "x").parent
            shots = {p.stem for p in folder.glob("*.png")}
            assert shots, folder
            listed = {s for h, s in mapped if h == handoff} | {
                k.split("/", 1)[1] for k in NOT_COMPARED if k.startswith(handoff + "/")
            }
            assert shots == listed, (
                f"{folder.relative_to(DESIGN)}: unmapped {shots - listed}, missing {listed - shots}"
            )


def test_every_compared_screen_has_a_baseline_and_no_other():
    keys = {s.key(t) for s in SCREENS for t in THEMES}
    assert set(BASELINES["screens"]) == keys


def test_a_baseline_is_raised_only_by_a_recorded_decision():
    for key, b in BASELINES["screens"].items():
        raises = BASELINES["raised"].get(key, [])
        for r in raises:
            assert DECISION.match(r["decision"]), f"{key}: {r}"
        ceiling = max([b["recorded"], *(r["to"] for r in raises)])
        assert b["baseline"] <= ceiling, f"{key}: baseline {b['baseline']} above {ceiling} without a decision"


# ── the drift, in the browser ────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("theme", THEMES)
@pytest.mark.parametrize("handoff", HANDOFFS)
def test_the_page_stays_within_its_drift_baseline(open_page, page, handoff, theme):
    blank = page.context.new_page()
    tolerance = BASELINES["tolerance"]
    failures = []
    for screen in (s for s in SCREENS if s.handoff == handoff):
        loaded = []
        got = measure(
            page,
            blank,
            screen,
            theme,
            lambda q, seen=loaded: seen.append(open_page(q)),
            BASELINES["threshold"],
        )
        loaded_problems = [p for x in loaded for p in x.errors + x.outside_requests]
        got = got.percent
        base = BASELINES["screens"][screen.key(theme)]["baseline"]
        if loaded_problems:
            failures.append(f"{screen.key(theme)}: {loaded_problems}")
        if got > base + tolerance:
            failures.append(f"{screen.key(theme)}: drift {got}% is above its baseline {base}% (+{tolerance})")
        elif got < base - tolerance:
            failures.append(
                f"{screen.key(theme)}: drift {got}% is below its baseline {base}%: lower the baseline"
            )
    assert not failures, "\n".join(
        [
            *failures,
            "See them with `uv run python -m tests.design.report`; it also lowers a baseline (--lower).",
        ]
    )


def test_the_drift_check_catches_a_taller_header(open_page, page):
    """The check itself: a header 4px taller than the handoff's moves a screen above its baseline."""
    screen = next(s for s in SCREENS if s.shot == "03-files-01-code")
    base = BASELINES["screens"][screen.key("dark")]["baseline"]
    page.add_init_script(
        "document.addEventListener('DOMContentLoaded', () => document.head.append(Object.assign("
        "document.createElement('style'), { textContent: '.px-header { height: 44px; }' })));"
    )
    got = measure(page, page.context.new_page(), screen, "dark", open_page, BASELINES["threshold"]).percent
    assert got > base + BASELINES["tolerance"]
