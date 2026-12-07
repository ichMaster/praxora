"""Reconcile a run: where the skills' events, the hooks' events and git disagree.

The skills report what a step means (an issue validated, a commit made); the `PostToolUse` hook records what
actually ran, by its shape (`tool.used` with `data.kind`: `tests`, `commit`, …), whether the agent reported it
or not; git holds what landed. This compares the three and writes the report to the run's folder,
`tracking/runs/<run-id>/reconcile.md` (CONTRACTS.md §The event log). It is a report, never a gate: the
command exits 0 whatever it finds.

    python -m tracking.tracker.reconcile [<run-id>] [--repo <path>]

Without a run id it reconciles the active run, else the newest. Git runs in the main working tree, or in
`--repo`; it is only read.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from tracking.tracker import emit, paths, schema

#: A commit id as a skill names it: hexadecimal, so it can never be read as an option of git.
SHA = re.compile(r"^[0-9a-f]{4,40}$")

#: A tag as a skill names it.
TAG = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._/\-]{0,127}$")

#: The events that claim a commit, and the field that names it.
CLAIMS = {
    "issue.commit": "sha",
    "issue.merged": "sha",
    "finding.fixed": "sha",
    "harden.finding.fixed": "sha",
}


@dataclass
class Report:
    """What `reconcile` found in one run."""

    run_id: str
    lines: int = 0
    set_aside: int = 0
    hook_calls: int = 0
    tests_in_issues: dict[str, int] = field(default_factory=dict)
    tests_outside: int = 0
    reported: set[str] = field(default_factory=set)
    hook_commits: int = 0
    claimed: list[tuple[str, str, str]] = field(default_factory=list)
    missing: list[tuple[str, str, str]] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    missing_tags: list[str] = field(default_factory=list)
    git_checked: bool = True

    @property
    def unreported(self) -> list[str]:
        """The issues whose tests the hooks saw run, with no `issue.validate.end` from their skill."""
        return sorted(issue for issue in self.tests_in_issues if issue not in self.reported)

    @property
    def unseen(self) -> list[str]:
        """The issues that reported tests the hooks never saw; only when the hooks recorded anything."""
        if not self.hook_calls:
            return []
        return sorted(issue for issue in self.reported if issue not in self.tests_in_issues)

    @property
    def disagreements(self) -> int:
        return (
            len(self.unreported) + len(self.unseen) + (1 if self.tests_outside else 0) + len(self.missing)
            + len(self.missing_tags)
        )

    def markdown(self, written: str) -> str:
        """The report, as the file `reconcile.md` holds it."""
        out = [
            f"# Reconcile: {self.run_id}",
            "",
            f"Written {written}. It compares what the skills reported, what the hooks saw and what git "
            "holds. It is a report, never a gate.",
            "",
        ]
        if self.disagreements:
            plural = "s" if self.disagreements != 1 else ""
            out.append(f"**Result:** {self.disagreements} disagreement{plural}.")
        else:
            out.append("**Result:** the skills, the hooks and git agree.")
        tests_seen = sum(self.tests_in_issues.values()) + self.tests_outside
        git_note = "" if self.git_checked else " (git could not be read)"
        out += [
            "",
            "| Check | Found |",
            "|---|---|",
            f"| Lines read, set aside | {self.lines}, {self.set_aside} |",
            f"| Tool calls the hooks saw | {self.hook_calls} |",
            f"| Test runs the hooks saw | {tests_seen}: {tests_seen - self.tests_outside} in an issue, "
            f"{self.tests_outside} in none |",
            f"| Issues whose skill reported its tests | {len(self.reported)} |",
            f"| Commits the hooks saw | {self.hook_commits} |",
            f"| Commits the skills claimed | {len(self.claimed)}, {len(self.missing)} not in git{git_note} |",
            f"| Tags the skills claimed | {len(self.tags)}, {len(self.missing_tags)} not in git{git_note} |",
        ]
        if not self.hook_calls:
            out += ["", "The hooks recorded nothing in this run: they were not registered, or not active."]
        sections = [
            ("Tests the hooks saw that no skill reported",
             [f"- {issue}: the hooks saw {self.tests_in_issues[issue]} test run(s); its skill emitted no "
              "`issue.validate.end`." for issue in self.unreported]),
            ("Tests a skill reported that the hooks did not see",
             [f"- {issue}: `issue.validate.end` with no test run the hooks saw in the issue."
              for issue in self.unseen]),
            ("Test runs charged to no issue",
             [f"- {self.tests_outside} test run(s) outside any issue."] if self.tests_outside else []),
            ("Commits a skill claimed that git does not hold",
             [f"- `{sha}`, claimed by `{event}` of {owner}." for event, owner, sha in self.missing]),
            ("Tags a skill claimed that git does not hold", [f"- `{tag}`" for tag in self.missing_tags]),
        ]
        for title, items in sections:
            if items:
                out += ["", f"## {title}", "", *items]
        return "\n".join(out) + "\n"


def read(run_id: str) -> list[dict[str, Any]]:
    """The run's events that parse and pass the schema, in order."""
    path = paths.events_path(run_id)
    if not path.is_file():
        return []
    events = []
    for text in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            event = json.loads(text)
        except json.JSONDecodeError:
            continue
        if not schema.validate(event):
            events.append(event)
    return events


def reconcile(run_id: str, repo: Path | None = None) -> Report:
    """Compare the run's skill events, hook events and git. Reads only; `write` puts the report on disk."""
    report = Report(run_id=run_id)
    path = paths.events_path(run_id)
    if path.is_file():
        text = path.read_text(encoding="utf-8", errors="replace")
        report.lines = sum(1 for line in text.splitlines() if line)
    events = read(run_id)
    report.set_aside = report.lines - len(events)
    for event in events:
        event_type, scope = event["type"], event["scope"]
        data = event.get("data") or {}
        if event_type == "tool.used":
            report.hook_calls += 1
            kind = data.get("kind")
            issue = scope.get("issue")
            if kind == "tests" and issue:
                report.tests_in_issues[issue] = report.tests_in_issues.get(issue, 0) + 1
            elif kind == "tests":
                report.tests_outside += 1
            elif kind == "commit":
                report.hook_commits += 1
        elif event_type == "issue.validate.end":
            report.reported.add(scope["issue"])
        elif event_type in CLAIMS:
            owner = scope.get("issue") or str(data.get("finding", "the run"))
            report.claimed.append((event_type, owner, str(data.get(CLAIMS[event_type], ""))))
        elif event_type == "release.tagged":
            report.tags.append(str(data.get("tag", "")))
    folder = repo if repo is not None else paths.main_tree()
    seen: dict[str, bool] = {}
    for claim in report.claimed:
        sha = claim[2]
        if sha not in seen:
            found = _git(folder, "cat-file", "-e", f"{sha}^{{commit}}") if SHA.match(sha) else None
            seen[sha] = found is not None
        if not seen[sha]:
            report.missing.append(claim)
    for tag in report.tags:
        found = _git(folder, "rev-parse", "-q", "--verify", f"refs/tags/{tag}") if TAG.match(tag) else None
        if found is None:
            report.missing_tags.append(tag)
    report.git_checked = _git(folder, "rev-parse", "--git-dir") is not None
    return report


def write(report: Report, now: emit.Clock = emit.utc_now) -> Path:
    """Write the report to the run's folder; returns its path."""
    target = paths.reconcile_path(report.run_id)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(report.markdown(emit.timestamp(now())), encoding="utf-8")
    return target


def _git(folder: Path, *args: str) -> str | None:
    """git's output in `folder`, or None when it fails. Read-only commands only."""
    env = {name: value for name, value in os.environ.items() if name not in paths.GIT_LOCATION}
    try:
        done = subprocess.run(["git", *args], cwd=folder, env=env, capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout if done.returncode == 0 else None


def newest_run() -> str | None:
    """The active run, else the newest run in the runs folder."""
    active = paths.current_run_id()
    if active and schema.RUN_ID.match(active):
        return active
    root = paths.runs_root()
    if not root.is_dir():
        return None
    runs = sorted(item.name for item in root.iterdir() if schema.RUN_ID.match(item.name))
    return runs[-1] if runs else None


def main(argv: list[str]) -> int:
    """The command. It prints the report's path, or why there is none, and always exits 0."""
    try:
        import argparse

        parser = argparse.ArgumentParser(prog="tracking.tracker.reconcile")
        parser.add_argument("run_id", nargs="?")
        parser.add_argument("--repo", type=Path)
        args = parser.parse_args(argv)
        run_id = args.run_id or newest_run()
        if run_id is None or not schema.RUN_ID.match(run_id):
            print(f"reconcile: no run {run_id!r}", file=sys.stderr)
            return 0
        if not paths.events_path(run_id).is_file():
            print(f"reconcile: the run {run_id} has no events", file=sys.stderr)
            return 0
        print(write(reconcile(run_id, args.repo)))
    except SystemExit:
        pass
    except Exception as error:  # noqa: BLE001 - a report, never a gate: it exits 0
        print(f"reconcile failed: {type(error).__name__}: {error}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
