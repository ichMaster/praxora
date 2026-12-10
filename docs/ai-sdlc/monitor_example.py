"""Fill the run monitor with an example run of the AI SDLC and take its screenshots.

The example is made up: milestone v2 of a payments product, the epic PAY-120 Refunds (phase v2.4) built,
reviewed, accepted and released as 2.4.0, and the epic PAY-140 Invoices (phase v2.5) in its second wave. It
is written in the event log's format (specification/CONTRACTS.md §The event log), with the token counts of
its sessions in the transcripts' format, into a folder of its own: the repository's runs folder and the
real transcripts are never touched.

    uv run python docs/ai-sdlc/monitor_example.py                  # the screenshots into docs/ai-sdlc/
    uv run python docs/ai-sdlc/monitor_example.py --keep DIR       # also keep the example's files in DIR

The screenshots need the installed Google Chrome, as the page tests do. The monitor runs on a free port
with `PRAXORA_RUNS_DIR` and `CLAUDE_CONFIG_DIR` pointed at the example, and is stopped at the end.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from datetime import UTC, datetime, timedelta
from pathlib import Path

OUT_DIR = Path(__file__).parent
ROOT = OUT_DIR.parents[1]
LEAD = "example-lead-session"
LEAD_MODEL, FORK_MODEL = "claude-opus-5-5", "claude-sonnet-5-5"

# A story: (id, size, area, wave, title, what happens: ok, red (sent back once), question (asked, then
# taken again in the next wave))
EPIC_A = [
    ("PAY-121", "M", "api", 1, "Refund API for card payments", "ok"),
    ("PAY-122", "S", "db", 1, "Refunds table and its migration", "red"),
    ("PAY-123", "L", "api", 1, "Partial refunds across currencies", "question"),
    ("PAY-124", "M", "web", 2, "Refund status in the order history", "ok"),
    ("PAY-125", "S", "mail", 2, "Refund e-mail to the customer", "ok"),
    ("PAY-126", "M", "api", 3, "Refund webhooks for the merchant", "ok"),
    ("PAY-131", "S", "api", 3, "Partial refund limits (change request PAY-130)", "ok"),
]
EPIC_B = [
    ("PAY-141", "M", "api", 1, "Invoice model and numbering", "ok"),
    ("PAY-142", "S", "db", 1, "Invoices table and its migration", "red"),
    ("PAY-143", "M", "pdf", 2, "Invoice PDF", "ok"),
    ("PAY-144", "L", "api", 2, "Invoice API", "running"),
    ("PAY-145", "S", "mail", 3, "Invoice e-mail", "later"),
]
EPIC_EARLIER = [
    ("PAY-101", "M", "api", 1, "Dispute API", "ok"),
    ("PAY-102", "S", "db", 1, "Disputes table and its migration", "red"),
    ("PAY-103", "M", "web", 1, "Dispute form in the back office", "red"),
    ("PAY-104", "L", "api", 2, "Evidence upload to the card network", "question"),
    ("PAY-105", "S", "mail", 2, "Dispute e-mail to the merchant", "ok"),
]
FINDINGS_EARLIER = [
    ("HIGH", "Evidence files are stored without a size limit", "fix", 3),
    ("HIGH", "A dispute can be closed twice", "fix", 2),
    ("MEDIUM", "The form loses the reason on a validation error", "fix", 1),
    ("LOW", "The e-mail template repeats the merchant's name", "defer", 0),
    ("LOW", "A log line prints the card's last four digits twice", "defer", 0),
]
FINDINGS_A = [
    ("HIGH", "A refund can exceed the captured amount after a partial refund", "fix", 2),
    ("MEDIUM", "The webhook retries without a backoff", "fix", 1),
    ("MEDIUM", "The refund e-mail shows the amount without its currency", "fix", 1),
    ("LOW", "Two refund tests share one fixture name", "defer", 0),
]


class Log:
    """The example run's events, each at its moment."""

    def __init__(self, run_id: str, start: datetime) -> None:
        self.run_id, self.t, self.events = run_id, start, []
        self.tests = 1480

    def at(self, minutes: float) -> Log:
        self.t += timedelta(minutes=minutes)
        return self

    def emit(self, kind: str, scope: dict, emitter: str = "ship-phase", status=None, data=None) -> None:
        event = {
            "v": 1,
            "ts": self.t.strftime("%Y-%m-%dT%H:%M:%S.") + f"{self.t.microsecond // 1000:03d}Z",
            "run_id": self.run_id,
            "type": kind,
            "scope": scope,
            "emitter": ("hook:" if kind == "tool.used" else "skill:") + emitter,
        }
        if status:
            event["status"] = status
        if data is not None:
            event["data"] = data
        self.events.append(event)

    def tool(self, scope: dict, kind: str = "tests", status: str = "ok") -> None:
        self.emit("tool.used", scope, "on-tool-use", status, {"tool": "Bash", "kind": kind, "session": LEAD})

    def pytest(self, failed: int = 0) -> dict:
        self.tests += 0 if failed else random.randint(6, 14)
        return {"passed": self.tests - failed, "failed": failed, "duration_s": 140.0 + random.random() * 20}


def step(log: Log, scope: dict, name: str, minutes: float) -> None:
    here = {**scope, "step": name}
    log.emit("step.start", here)
    log.tool(here, "other")
    log.at(minutes)
    log.emit("step.end", here, status="ok")


def story(log: Log, scope: dict, sid: str, size: str, area: str, fork: str, mode: str, attempt: int) -> str:
    """One story's events in a wave; returns how it ended: merged, sent_back, question or running."""
    here = {**scope, "issue": sid}
    data = {"size": size, "area": area, "fork": fork}
    log.emit("issue.start", here, "execute-issues", data=data)
    log.at(random.uniform(14, 26))
    if mode == "question" and attempt == 1:
        question = "Is a partial refund in another currency converted at the capture's rate or today's?"
        log.emit("issue.question", here, "execute-issues", "held", {"question": question})
        log.at(1)
        log.emit("issue.end", here, "execute-issues", "skip", {"attempts": attempt})
        return "question"
    log.emit("issue.implement.end", here, "execute-issues", "ok", {"files_changed": random.randint(3, 9)})
    if mode == "running":
        return "running"
    log.tool(here)
    red = mode == "red" and attempt == 1
    log.at(random.uniform(2, 4))
    checks = {"attempt": attempt, "pytest": log.pytest(failed=3 if red else 0), "ruff": {"errors": 0}}
    log.emit("issue.validate.end", here, "execute-issues", "fail" if red else "ok", checks)
    if red:
        log.at(1)
        log.emit(
            "issue.sent_back", here, "execute-issues", "fail", {"reason": "red_gate", "attempt": attempt}
        )
        log.emit("issue.end", here, "execute-issues", "fail", {"attempts": attempt})
        return "sent_back"
    log.at(2)
    log.emit(
        "issue.commit", here, "execute-issues", "ok", {"sha": f"{random.getrandbits(28):07x}", "files": 5}
    )
    return "merged"


def epic(log: Log, version: str, phase: str, stories: list, findings: list, released: bool, tag: str) -> None:
    scope = {"version": version, "phase": phase}
    log.emit("phase.start", scope)
    log.at(1)
    step(log, scope, "test-plan", 9)
    here = {**scope, "step": "generate-issues"}
    log.emit("step.start", here)
    log.at(11)
    plan = [{"id": s[0], "size": s[1], "wave": s[3], "title": s[4]} for s in stories]
    log.emit("phase.decomposed", scope, "generate-issues", "ok", {"issues": plan})
    log.at(1)
    log.emit("step.end", here, status="ok")
    here = {**scope, "step": "upload-issues"}
    log.emit("step.start", here)
    for sid, *_ in stories:
        log.at(0.4)
        url = f"https://example.atlassian.net/browse/{sid}"
        number = int(sid.split("-")[1])
        log.emit(
            "issue.uploaded",
            {**here, "issue": sid},
            "upload-issues",
            "ok",
            {"issue": sid, "gh_number": number, "url": url},
        )
    log.at(1)
    log.emit("step.end", here, status="ok")

    # the factory: the waves
    exe = {**scope, "step": "execute-issues"}
    log.emit("step.start", exe)
    queue = {wave: [s for s in stories if s[3] == wave] for wave in sorted({s[3] for s in stories})}
    attempts: dict[str, int] = {}
    wave = 1
    while wave in queue:
        todo = [s for s in queue[wave] if s[5] != "later"]
        if not todo:
            break
        wscope = {**exe, "wave": str(wave)}
        log.emit("wave.start", wscope, "execute-issues", data={"issues": [s[0] for s in todo]})
        merged, back, running = [], [], False
        begin = log.t
        ends = []
        for sid, size, area, _, _, mode in todo:
            log.t = begin + timedelta(seconds=6 * len(ends))
            attempts[sid] = attempts.get(sid, 0) + 1
            fork = f"{random.getrandbits(28):07x}"
            outcome = story(log, wscope, sid, size, area, fork, mode, attempts[sid])
            FORKS.append((fork, begin, log.t))
            ends.append((log.t, sid, outcome))
            if outcome in ("sent_back", "question"):
                back.append(sid)
                queue.setdefault(wave + 1, []).insert(0, (sid, size, area, wave + 1, "", mode))
            running |= outcome == "running"
        log.t = max(t for t, _, _ in ends)
        if running:
            return  # the epic is in this wave now
        for _, sid, outcome in sorted(ends):
            if outcome != "merged":
                continue
            here = {**wscope, "issue": sid}
            log.at(2)
            log.emit("issue.merged", here, "execute-issues", "ok", {"sha": f"{random.getrandbits(28):07x}"})
            log.tool(here)
            log.emit("issue.closed", here, "execute-issues", "ok", {"gh_number": int(sid.split("-")[1])})
            log.emit("issue.end", here, "execute-issues", "ok", {"attempts": attempts[sid]})
            merged.append(sid)
        log.at(1)
        log.emit("wave.end", wscope, "execute-issues", "ok", {"merged": merged, "sent_back": back})
        wave += 1
    if not released:
        return
    log.at(1)
    log.emit("step.end", exe, status="ok")

    # the acceptance by the PO and the QE: the run waits for them
    here = {**scope, "step": "owner-trial"}
    log.emit("step.start", here)
    log.at(2)
    log.emit("step.held", here, status="held", data={"reason": "the PO and the QE try the build (G7)"})
    log.at(48)
    log.emit("step.end", here, status="ok")
    here = {**scope, "step": "test-audit"}
    log.emit("step.start", here)
    log.tool(here)
    log.at(12)
    log.emit("step.end", here, status="ok")

    # the epic's review, its fixes and G6
    here = {**scope, "step": "review-and-fix-issues"}
    log.emit("step.start", here)
    log.at(14)
    for n, (severity, title, what, _) in enumerate(findings, 1):
        fid = f"{phase}-{n}"
        log.emit(
            "finding.raised",
            here,
            "review-and-fix-issues",
            data={"finding": fid, "severity": severity, "title": title},
        )
        disposition = {"finding": fid, "disposition": "fix-now" if what == "fix" else "defer"}
        if what != "fix":
            disposition["home"] = "backlog"
        log.emit("finding.classified", here, "review-and-fix-issues", data=disposition)
        log.at(0.5)
    for n, (_, _, what, tries) in enumerate(findings, 1):
        fid = f"{phase}-{n}"
        if what != "fix":
            log.emit(
                "finding.deferred", here, "review-and-fix-issues", "skip", {"finding": fid, "home": "backlog"}
            )
            continue
        for attempt in range(1, tries + 1):
            log.at(random.uniform(5, 9))
            log.tool(here, status="fail" if attempt < tries else "ok")
            red = attempt < tries
            checks = {
                "finding": fid,
                "attempt": attempt,
                "pytest": log.pytest(failed=1 if red else 0),
                "ruff": {"errors": 0},
            }
            log.emit("finding.validate.end", here, "review-and-fix-issues", "fail" if red else "ok", checks)
        log.emit(
            "finding.fixed",
            here,
            "review-and-fix-issues",
            "ok",
            {"finding": fid, "sha": f"{random.getrandbits(28):07x}"},
        )
    log.at(3)
    log.emit("step.end", here, status="ok")

    # the release
    here = {**scope, "step": "release-version"}
    log.emit("step.start", here)
    log.tool(here)
    log.at(6)
    log.emit("release.tagged", here, "release-version", "ok", {"tag": tag})
    log.emit("release.pushed", here, "release-version", "ok", {"tag": tag, "remote": "origin"})
    log.at(1)
    log.emit("step.end", here, status="ok")
    log.emit("phase.end", scope, status="ok", data={"tag": tag})
    log.at(2)


FORKS: list[tuple[str, datetime, datetime]] = []


def earlier_run(start: datetime) -> list[dict]:
    """An earlier, finished run of one epic, so that History has a run to compare with."""
    log = Log("run-" + start.strftime("%Y%m%d-%H%M%S"), start)
    log.tests = 1390
    git = {"branch": "main", "head_sha": "9e01b7d", "remote": "git@example.com:payments/service.git"}
    plan = {"command": "/ship-phase v2.3", "plan": ["v2.3"], "baseline": {"tests": 1390}, "git": git}
    log.emit("run.start", {}, data=plan)
    log.at(0.1)
    log.tool({}, "other")
    phases = [{"id": "v2.3", "issues_low": 4, "issues_high": 7, "duration_s": 5 * 3600}]
    total = {"issues_low": 4, "issues_high": 7, "duration_s": 5 * 3600}
    log.emit("run.estimate", {}, data={"source": "roadmap", "phases": phases, "total": total})
    log.emit("version.start", {"version": "v2"})
    log.at(1)
    epic(log, "v2", "v2.3", EPIC_EARLIER, FINDINGS_EARLIER, True, "v2.3.0")
    log.emit("run.end", {}, status="ok", data={"phases_done": 1, "issues_done": 5})
    return log.events


def example_run(start: datetime) -> list[dict]:
    log = Log("run-" + start.strftime("%Y%m%d-%H%M%S"), start)
    git = {"branch": "main", "head_sha": "4f2a9c1", "remote": "git@example.com:payments/service.git"}
    log.emit(
        "run.start",
        {},
        data={
            "command": "/ship-phase v2.4-v2.5",
            "plan": ["v2.4", "v2.5"],
            "baseline": {"tests": 1480},
            "git": git,
        },
    )
    log.at(0.1)
    log.tool({}, "other")
    estimate = {
        "source": "roadmap",
        "phases": [
            {"id": "v2.4", "issues_low": 5, "issues_high": 8, "duration_s": 5 * 3600},
            {"id": "v2.5", "issues_low": 4, "issues_high": 6, "duration_s": 4 * 3600},
        ],
        "total": {"issues_low": 9, "issues_high": 14, "duration_s": 9 * 3600},
    }
    log.emit("run.estimate", {}, data=estimate)
    log.emit("version.start", {"version": "v2"})
    log.at(1)
    epic(log, "v2", "v2.4", EPIC_A, FINDINGS_A, True, "v2.4.0")
    epic(log, "v2", "v2.5", EPIC_B, [], False, "v2.5.0")
    return log.events


def transcript_line(moment: datetime, model: str, big: bool) -> str:
    usage = {
        "input_tokens": random.randint(40, 900),
        "output_tokens": random.randint(600, 4200) if big else random.randint(150, 1200),
        "cache_read_input_tokens": random.randint(40_000, 160_000),
        "cache_creation": {
            "ephemeral_5m_input_tokens": 0,
            "ephemeral_1h_input_tokens": random.randint(800, 9000),
        },
    }
    record = {
        "type": "assistant",
        "timestamp": moment.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
        "message": {"id": f"msg_{random.getrandbits(64):016x}", "model": model, "usage": usage},
    }
    return json.dumps(record)


def transcripts(root: Path, start: datetime, end: datetime) -> None:
    """The token counts: the lead session's messages over the run, and each fork's during its story."""
    project = root / "projects" / "-example-payments-service"
    lines, moment = [], start
    while moment < end:
        lines.append(transcript_line(moment, LEAD_MODEL, False))
        moment += timedelta(seconds=random.uniform(40, 120))
    project.mkdir(parents=True, exist_ok=True)
    (project / f"{LEAD}.jsonl").write_text("\n".join(lines) + "\n")
    agents = project / LEAD / "subagents"
    agents.mkdir(parents=True, exist_ok=True)
    for fork, begin, finish in FORKS:
        lines, moment = [], begin + timedelta(seconds=20)
        while moment < finish:
            lines.append(transcript_line(moment, FORK_MODEL, True))
            moment += timedelta(seconds=random.uniform(25, 70))
        (agents / f"agent-{fork}.jsonl").write_text("\n".join(lines) + "\n")


def build(folder: Path) -> str:
    """Write the example run, ending a few minutes ago, and its transcripts; return the run's id."""
    random.seed(2026)
    FORKS.clear()
    now = datetime.now(UTC).replace(microsecond=0)
    probe = example_run(now)
    span = datetime.fromisoformat(probe[-1]["ts"].replace("Z", "+00:00")) - now
    random.seed(2026)
    FORKS.clear()
    start = now - span - timedelta(minutes=4)
    events = example_run(start)
    run_id = events[0]["run_id"]
    runs = folder / "runs" / run_id
    runs.mkdir(parents=True, exist_ok=True)
    (runs / "events.jsonl").write_text("".join(json.dumps(e, separators=(",", ":")) + "\n" for e in events))
    (folder / "runs" / "current").write_text(run_id + "\n")
    transcripts(folder / "claude", start, now)
    random.seed(2025)
    before = earlier_run(start - timedelta(days=3))
    runs = folder / "runs" / before[0]["run_id"]
    runs.mkdir(parents=True, exist_ok=True)
    (runs / "events.jsonl").write_text("".join(json.dumps(e, separators=(",", ":")) + "\n" for e in before))
    return run_id


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


TIDY_CHARTS = """() => {
  document.getElementById('tree-card').style.display = 'none';
  document.querySelector('section[data-chart=burndown]').style.display = 'none';
  const findings = document.querySelector('section[data-chart=findings]');
  const calc = document.getElementById('calc-card');
  const column = document.createElement('div');
  column.className = 'c6';
  column.style.cssText = 'display:flex;flex-direction:column;gap:14px';
  findings.before(column);
  column.append(findings, calc);
  calc.style.flex = '1';
}"""


def shoot(folder: Path, dest: Path) -> list[Path]:
    """Start the monitor on the example and save its screenshots."""
    from playwright.sync_api import sync_playwright

    port = free_port()
    env = {
        **os.environ,
        "PRAXORA_RUNS_DIR": str(folder / "runs"),
        "CLAUDE_CONFIG_DIR": str(folder / "claude"),
    }
    server = subprocess.Popen(
        [sys.executable, "-m", "tracking.dashboard", "--port", str(port)],
        cwd=ROOT,
        env=env,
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
            # the run now: the header, the key figures, the run tree and the burn-down
            top = dest / "monitor-example-run.png"
            page.screenshot(path=str(top), clip={"x": 0, "y": 0, "width": 1440, "height": 900})
            shots.append(top)
            # the other charts, the calculator and the history: without the long run tree, and without the
            # burn-down, which the first screenshot already shows; the review findings and the calculator
            # stacked in one column beside the tall token chart
            page.evaluate(TIDY_CHARTS)
            page.wait_for_timeout(800)
            first = page.locator("section[data-chart=velocity]").bounding_box()
            last = page.locator("#history-card").bounding_box()
            charts = dest / "monitor-example-charts.png"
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
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--keep", type=Path, help="also keep the example's files in this folder")
    parser.add_argument("--out-dir", type=Path, default=OUT_DIR, help="where the screenshots go")
    args = parser.parse_args()
    folder = Path(tempfile.mkdtemp(prefix="monitor-example-"))
    try:
        print("example run:", build(folder))
        for path in shoot(folder, args.out_dir):
            print(path)
        if args.keep:
            shutil.copytree(folder, args.keep, dirs_exist_ok=True)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
