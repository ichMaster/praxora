"""Reconcile (tracking/tracker/reconcile.py): where the skills, the hooks and git disagree, in a report."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from tests.conftest import run_git
from tracking.tracker import paths, reconcile

ROOT = Path(__file__).resolve().parents[2]
PHASE = {"version": "v0", "phase": "v0.9"}
STEP = {**PHASE, "step": "execute-issues"}
REVIEW = {**PHASE, "step": "review-and-fix-issues"}
RELEASE = {**PHASE, "step": "release-version"}
HOOK = "hook:on-tool-use"


def issue(key: str) -> dict[str, str]:
    return {**STEP, "issue": key}


def command(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "tracking.tracker.reconcile", *args], cwd=ROOT, capture_output=True, text=True,
        timeout=60,
    )


def test_reconcile_writes_its_report_and_never_fails_the_run(run_log, runs_dir, tmp_path):
    run_id = run_log("waves")
    before = paths.events_path(run_id).read_bytes()
    done = command(run_id, "--repo", str(tmp_path))  # not a repository: git cannot vouch for any commit
    assert done.returncode == 0, done.stderr
    report = runs_dir / run_id / "reconcile.md"
    assert done.stdout.strip() == str(paths.reconcile_path(run_id)) and report.is_file()
    text = report.read_text(encoding="utf-8")
    assert text.startswith(f"# Reconcile: {run_id}\n") and "never a gate" in text
    assert "not in git (git could not be read)" in text and "## Commits a skill claimed" in text
    assert paths.events_path(run_id).read_bytes() == before, "reconcile wrote the run's log"
    report.unlink()
    assert command("--repo", str(tmp_path)).returncode == 0 and report.is_file(), "the active run by default"
    for bad in ("../escape", "run-20991231-000000"):
        done = command(bad)
        assert done.returncode == 0 and "reconcile:" in done.stderr
    assert not (runs_dir.parent / "escape").exists()


def test_reconcile_reports_what_the_hooks_saw_and_the_skills_did_not_say(run_log, tmp_path):
    run_id = run_log.start()
    run_log.emit("version.start", {"version": "v0"})
    run_log.emit("phase.start", PHASE)
    run_log.emit("step.start", STEP)
    tests = {"pytest": {"passed": 10, "failed": 0, "duration_s": 1.0}, "ruff": {"errors": 0}}
    for key in ("PRAX-001", "PRAX-002", "PRAX-003"):
        run_log.emit("issue.start", issue(key), size="S", area="tracking", fork=None)
    run_log.emit("tool.used", issue("PRAX-001"), "ok", emitter=HOOK, tool="Bash", kind="tests")
    run_log.emit("tool.used", issue("PRAX-002"), "ok", emitter=HOOK, tool="Bash", kind="tests")
    run_log.emit("issue.validate.end", issue("PRAX-002"), "ok", attempt=1, **tests)
    run_log.emit("issue.validate.end", issue("PRAX-003"), "ok", attempt=1, **tests)
    run_log.emit("tool.used", None, "ok", emitter=HOOK, tool="Bash", kind="tests")
    run_log.emit("tool.used", {"version": "v0"}, "ok", emitter=HOOK, tool="Bash", kind="tests")
    run_log.emit("tool.used", None, "ok", emitter=HOOK, tool="Edit", kind="other")

    report = reconcile.reconcile(run_id, repo=tmp_path)
    assert report.unreported == ["PRAX-001"] and report.unseen == ["PRAX-003"]
    assert report.tests_outside == 2 and report.hook_calls == 5 and report.disagreements == 3
    text = reconcile.write(report).read_text(encoding="utf-8")
    assert "- PRAX-001: the hooks saw 1 test run(s); its skill emitted no `issue.validate.end`." in text
    assert "- PRAX-003: `issue.validate.end` with no test run the hooks saw in the issue." in text
    assert "- 2 test run(s) outside any issue." in text and "**Result:** 3 disagreements." in text


def test_without_hook_events_reconcile_says_so_and_blames_no_skill(run_log, tmp_path):
    run_id = run_log.start()
    report = reconcile.reconcile(run_id, repo=tmp_path)
    assert report.unseen == [] and report.disagreements == 0
    text = report.markdown("2026-12-07T09:00:00.000Z")
    assert "the skills, the hooks and git agree" in text and "The hooks recorded nothing" in text


def test_reconcile_checks_each_claimed_commit_against_git(run_log, git_repo):
    run_id = run_log.start()
    run_log.emit("version.start", {"version": "v0"})
    run_log.emit("phase.start", PHASE)
    run_log.emit("step.start", STEP)
    run_log.emit("issue.start", issue("PRAX-001"), size="S", area="tracking", fork=None)
    run_log.emit("tool.used", issue("PRAX-001"), "ok", emitter=HOOK, tool="Bash", kind="commit")
    run_log.emit("issue.commit", issue("PRAX-001"), "ok", sha="deadbee", files=1)
    run_log.emit("issue.merged", issue("PRAX-001"), "ok", sha=git_repo.main_sha[:7])
    run_log.emit("issue.end", issue("PRAX-001"), "ok", attempts=1)
    run_log.emit("step.end", STEP, "ok")
    run_log.emit("step.start", REVIEW)
    run_log.emit("finding.fixed", REVIEW, "ok", finding="v0.9-1", sha="--output=pwned")
    run_log.emit("finding.fixed", REVIEW, "ok", finding="v0.9-2", sha=git_repo.branch_sha)
    run_log.emit("step.end", REVIEW, "ok")
    run_log.emit("step.start", RELEASE)
    run_log.emit("release.tagged", RELEASE, "ok", tag=git_repo.tag)
    run_log.emit("release.tagged", RELEASE, "ok", tag="v9.9.9")
    refs = run_git(git_repo.path, "for-each-ref")

    report = reconcile.reconcile(run_id, repo=git_repo.path)
    assert len(report.claimed) == 4 and report.hook_commits == 1
    assert report.missing == [
        ("issue.commit", "PRAX-001", "deadbee"), ("finding.fixed", "v0.9-1", "--output=pwned"),
    ]
    assert report.missing_tags == ["v9.9.9"] and report.git_checked
    text = report.markdown("2026-12-07T09:00:00.000Z")
    assert "- `deadbee`, claimed by `issue.commit` of PRAX-001." in text and "- `v9.9.9`" in text
    assert run_git(git_repo.path, "for-each-ref") == refs
    assert run_git(git_repo.path, "status", "--porcelain") == ""
    assert not (git_repo.path / "pwned").exists(), "a claimed value reached git as an option"


def test_reconcile_goes_past_a_huge_line(run_log, tmp_path):
    run_id = run_log.start()
    run_log.raw("[" * 200_000 + "\n")
    run_log.emit("tool.used", None, "ok", tool="Bash", kind="tests", program="pytest")
    report = reconcile.reconcile(run_id, repo=tmp_path)
    assert report.hook_calls == 1
