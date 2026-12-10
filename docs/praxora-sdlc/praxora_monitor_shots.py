"""Take the run monitor's screenshots of Praxora's own runs, for docs/praxora-sdlc/PRAXORA-SDLC.md.

The runs are real: phase v0.6's run (run-20261208-174852, released as v0.6.0) and phase v0.7's run
(run-20261209-204244, in its owner's trial when the screenshots were taken). They are copied into a folder of
their own, with v0.7's run as the active one, so the repository's runs folder is never written; the token
counts come from Claude Code's transcripts, which the monitor only reads.

    uv run python docs/praxora-sdlc/praxora_monitor_shots.py [--out-dir DIR]

It writes praxora-monitor-run.png (v0.7's run as it stands: the header, the key figures, the run tree and the
burn-down) and praxora-monitor-charts.png (v0.6's whole run: its velocity, time, failures, tests, findings,
tokens and the history). The screenshots need the installed Google Chrome, as the page tests do.
"""

from __future__ import annotations

import argparse
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

OUT_DIR = Path(__file__).parent
ROOT = OUT_DIR.parents[1]
RUNS = ROOT / "tracking" / "runs"
LIVE_RUN = "run-20261209-204244"  # /ship-phase v0.7
DONE_RUN = "run-20261208-174852"  # /ship-phase 0.6
EARLIER_RUN = "run-20261207-223551"  # /ship-phase 0.5, for the history

TIDY_CHARTS = """() => {
  document.getElementById('tree-card').style.display = 'none';
  const findings = document.querySelector('section[data-chart=findings]');
  const calc = document.getElementById('calc-card');
  const column = document.createElement('div');
  column.className = 'c6';
  column.style.cssText = 'display:flex;flex-direction:column;gap:14px';
  findings.before(column);
  column.append(findings, calc);
  calc.style.flex = '1';
}"""


def copy_runs(folder: Path) -> Path:
    """Copy the three real runs into folder/runs, with v0.7's run as the active one."""
    runs = folder / "runs"
    runs.mkdir(parents=True)
    for run_id in (EARLIER_RUN, DONE_RUN, LIVE_RUN):
        shutil.copytree(RUNS / run_id, runs / run_id)
    (runs / "current").write_text(LIVE_RUN + "\n")
    return runs


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def shoot(runs: Path, dest: Path) -> list[Path]:
    """Start the monitor on the copied runs and save its screenshots."""
    from playwright.sync_api import sync_playwright

    port = free_port()
    server = subprocess.Popen(
        [sys.executable, "-m", "tracking.dashboard", "--port", str(port)],
        cwd=ROOT,
        env={**os.environ, "PRAXORA_RUNS_DIR": str(runs)},
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    url = f"http://127.0.0.1:{port}/"
    try:
        for _ in range(100):
            try:
                urllib.request.urlopen(url, timeout=1)
                break
            except OSError:
                time.sleep(0.2)
        with sync_playwright() as play:
            browser = play.chromium.launch(channel="chrome")
            context = browser.new_context(
                viewport={"width": 1440, "height": 900}, device_scale_factor=1.5, bypass_csp=True
            )
            page = context.new_page()
            page.goto(url)
            page.wait_for_selector("#kpis > *", timeout=20000)
            page.wait_for_timeout(2500)
            shots = []
            # v0.7's run as it stands: the header, the key figures, the run tree and the burn-down
            top = dest / "praxora-monitor-run.png"
            page.screenshot(path=str(top), clip={"x": 0, "y": 0, "width": 1440, "height": 900})
            shots.append(top)
            # v0.6's whole run, picked from the Run menu: its charts without the long run tree
            page.select_option("#run-pick", DONE_RUN)
            page.wait_for_timeout(2500)
            page.evaluate(TIDY_CHARTS)
            page.wait_for_timeout(800)
            first = page.locator("section[data-chart=burndown]").bounding_box()
            last = page.locator("#history-card").bounding_box()
            charts = dest / "praxora-monitor-charts.png"
            height = last["y"] + last["height"] - first["y"] + 24
            page.screenshot(
                path=str(charts),
                full_page=True,
                clip={"x": 0, "y": first["y"] - 16, "width": 1440, "height": height},
            )
            shots.append(charts)
            browser.close()
        return shots
    finally:
        server.terminate()
        server.wait(timeout=10)


def main() -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    parser.add_argument("--out-dir", type=Path, default=OUT_DIR, help="where the screenshots go")
    args = parser.parse_args()
    folder = Path(tempfile.mkdtemp(prefix="praxora-monitor-"))
    try:
        for path in shoot(copy_runs(folder), args.out_dir):
            print(path)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
