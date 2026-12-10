"""The reducer: a run's events become its state (specification/CONTRACTS.md §Runs).

`reduce(lines, now)` is pure: it reads no clock, no environment and no file, and `now` is a parameter, so a
golden run reduces to the same state every time. The tokens the run's sessions spent are a parameter too
(`state(now, usage)`): `tracking.tracker.tokens` reads them from the sessions' transcripts, and the reducer
only attributes them to the run's steps, issues and review fixes. `Reducer` does the same work as the lines
arrive, for a reader that follows a log while it is written: fed the same bytes in any chunks, it gives the
same state as `reduce` over the whole log, and `state` changes nothing, so it may be called at any point.

Tolerance is part of the contract. The reader numbers the lines (`seq`). A line that is not JSON, fails the
schema, or does not fit the run (its scope names a node that is not open, it ends a node that never started,
it follows the run's end) is set aside with its line number and reason and changes nothing; the rest of the
run is read. A last line still without its newline is torn: it is skipped, and read once it is complete.

The state is the shape of CONTRACTS.md §Runs (`header`, `kpi`, `tree`, `seq`, `set_aside`), plus `panels`,
the data of each chart of the dashboard. The ETA is a range, `null` before `run.estimate`.
"""

from __future__ import annotations

import math
import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

from tracking.tracker import schema
from tracking.tracker.usage import KINDS as TOKEN_KINDS
from tracking.tracker.usage import NAME as SESSION_NAME
from tracking.tracker.usage import Usage, rates

TS_FORMAT = "%Y-%m-%dT%H:%M:%S.%f%z"

#: The tree's levels, outermost first, as the scope names them; `harden` is a node at the top.
KINDS = ("version", "phase", "step", "wave", "issue")
NODE_FAMILIES = (*KINDS, "harden", "finding")

#: A node's status (CONTRACTS.md §Runs).
STATUSES = ("pending", "running", "ok", "fail", "skip", "held")

#: The keys of `panels`, one per chart of the dashboard.
PANELS = ("burndown", "velocity", "time", "failures", "tests", "findings", "tokens")

#: The lists of the failure surface.
FAILURES = ("sent_back", "red_gates", "failed", "blocked", "questions")

#: The most set-aside lines the state lists; `set_aside` counts them all.
QUARANTINE_LISTED = 100

#: The longest reason a node or a set-aside line keeps.
REASON_CHARS = 300

#: Events about the GitHub issue, emitted from a step where the issue has no open node.
ABOUT_THE_GITHUB_ISSUE = frozenset({"issue.uploaded", "issue.closed"})

#: The levels above an issue that a record about its GitHub issue may name after they ended.
LATE_LEVELS = ("step", "wave")

#: The issue ends that count it done: merged, or merged and awaiting the owner's checks.
DONE = frozenset({"ok", "held"})

#: The kinds a `*.start` opens again after their end: a step run again after a stop and a resume, the waves of
#: an `execute-issues` run again, numbered from 1 again, and an issue run again with the same scope (an
#: answered question). A phase or a version that has ended is never started again.
REOPENED = frozenset({"step", "wave", "issue"})

PHASE_ID = re.compile(r"^(v\d+)\.\d+$")

#: The steps that review the code: the tree shows a review's findings under it, with its progress, and the
#: ETA counts the reviews still to come (CONTRACTS.md §The event log).
REVIEW_STEPS = ("review-and-fix-issues", "review-version")

#: A review's time, its fixes included, before the run has a review of its own or an estimate to go by.
REVIEW_PRIOR_S = 3600.0

#: The estimate's key for each review step's time (`run.estimate`, `phases[]`).
REVIEW_ESTIMATE = {"review-and-fix-issues": "review_s", "review-version": "version_review_s"}

#: Where a finding stands, as its review's progress counts it.
SETTLED = ("fixed", "deferred", "held", "open")

#: What a finding's node in the tree carries of it.
FINDING_FIELDS = (
    "severity", "title", "disposition", "home", "outcome", "sha", "runs", "red_runs", "last_run",
)

Path = tuple[tuple[str, str], ...]


def parse_ts(value: Any) -> datetime | None:
    """The moment of a `ts`, or None when it is not one."""
    try:
        return datetime.strptime(value, TS_FORMAT)
    except (TypeError, ValueError):
        return None


def _short(text: Any) -> str:
    value = str(text)
    return value if len(value) <= REASON_CHARS else value[:REASON_CHARS] + "…"


def _seconds(value: float) -> float:
    return round(max(0.0, value), 3)


@dataclass
class Node:
    """One node of the tree: a version, phase, step, wave or issue, or the `harden` sweep."""

    kind: str
    id: str
    status: str = "pending"
    reason: str | None = None
    started: str | None = None
    ended: str | None = None
    held_from: str | None = None
    held_s: float = 0.0
    fork: str | None = None
    children: list[Node] = field(default_factory=list)

    @property
    def open(self) -> bool:
        return self.started is not None and self.ended is None

    @property
    def label(self) -> str:
        return f"wave {self.id}" if self.kind == "wave" else self.id


@dataclass
class Issue:
    """What the run knows of one issue, across its attempts and waves; the fork is each attempt's own."""

    id: str
    attempts: int = 0
    starts: int = 0
    sent_back: list[dict[str, Any]] = field(default_factory=list)
    sha: str | None = None
    size: str | None = None
    area: str | None = None
    title: str | None = None
    gh_number: int | None = None
    end: str | None = None

    def as_dict(self, fork: str | None) -> dict[str, Any]:
        return {
            "fork": fork,
            "attempts": self.attempts,
            "sent_back": [dict(entry) for entry in self.sent_back],
            "sha": self.sha,
            "size": self.size,
            "area": self.area,
            "title": self.title,
            "gh_number": self.gh_number,
        }


def reduce(lines: str | bytes | Iterable[str | bytes], now: datetime) -> dict[str, Any]:  # noqa: A001
    """The state of a run at `now`, from its log's lines as a file gives them (each with its newline)."""
    reducer = Reducer()
    if isinstance(lines, (str, bytes)):
        reducer.feed(lines)
    else:
        for text in lines:
            reducer.feed(text)
    return reducer.state(now)


#: The reason a line over the line limit is set aside, unparsed.
TOO_LONG = f"longer than {schema.MAX_LINE_BYTES} bytes"

def empty_state() -> dict[str, Any]:
    """The state when there is no run: every key present, nothing in it."""
    return Reducer().state(datetime(1970, 1, 1, tzinfo=UTC))


class Reducer:
    """A run reduced line by line. `feed` takes the log as it is read; `state` gives the state at `now`."""

    def __init__(self) -> None:
        self._rest = b""
        self._overlong = False
        self.seq = 0
        self.set_aside = 0
        self.quarantine: list[dict[str, Any]] = []
        self.run: dict[str, Any] | None = None
        self.closed = False
        self.status: str | None = None
        self.reason: str | None = None
        self.ended: str | None = None
        self.roots: list[Node] = []
        self.nodes: dict[Path, Node] = {}
        self.issues: dict[str, Issue] = {}
        self.decomposed: dict[str, list[str]] = {}
        self.estimate: dict[str, Any] | None = None
        self.gaps: list[tuple[datetime, datetime]] = []
        self.idle_s = 0.0
        self.held_s = 0.0
        self.tests: tuple[int, int] = (0, 0)
        self.tests_by_phase: dict[str, dict[str, Any]] = {}
        self.sent_back = 0
        self.failures: dict[str, list[dict[str, Any]]] = {name: [] for name in FAILURES}
        self.findings: dict[str, dict[str, Any]] = {}
        self.finding_places: dict[str, list[tuple[str, str | None]]] = {}  # each (phase, step) that names it
        self.finding_times: dict[str, dict[str, str | None]] = {}  # raised, ended
        self.review_marks: dict[tuple[str, str | None], str] = {}  # where the next fix's time starts
        self.review_plans: dict[tuple[str, str | None], str] = {}  # the last finding raised before a fix
        self.review_fixes: dict[tuple[str, str | None], list[str]] = {}  # the findings each review fixed
        self.tool_tests: dict[tuple[str | None, str | None], list[int]] = {}  # test commands, red ones
        self.fix_spans: dict[tuple[tuple[str, str | None], str], tuple[datetime, datetime]] = {}
        self.sessions: dict[str, int] = {}  # each session the hooks saw, with its tool calls
        self.lead_sessions: set[str] = set()  # the sessions that started or resumed the run
        self._lead_pending = False  # the next tool call's session started or resumed the run
        self._status: str | None = None  # the status of the event being applied
        self.burndown: list[dict[str, Any]] = []
        self.completed: list[dict[str, Any]] = []
        self.tools = 0

    # ── reading ──────────────────────────────────────────────────────────────────────────────────────────

    def feed(self, chunk: str | bytes) -> None:
        """Read more of the log. Whole lines are applied; a line still without its newline waits."""
        data = chunk.encode("utf-8") if isinstance(chunk, str) else bytes(chunk)
        if self._overlong:  # the rest of a line already too long: dropped up to its newline
            end = data.find(b"\n")
            if end < 0:
                return
            self._overlong = False
            self.seq += 1
            self._set_aside(TOO_LONG)
            data = data[end + 1:]
        *complete, rest = (self._rest + data).split(b"\n")
        for raw in complete:
            self._line(raw)
        if len(rest) > schema.MAX_LINE_BYTES:
            self._rest, self._overlong = b"", True
        else:
            self._rest = rest

    def _line(self, raw: bytes) -> None:
        self.seq += 1
        reason = self._read(raw)
        if reason is not None:
            self._set_aside(reason)

    def _set_aside(self, reason: str) -> None:
        self.set_aside += 1
        if len(self.quarantine) < QUARANTINE_LISTED:
            self.quarantine.append({"line": self.seq, "reason": _short(reason)})

    def _read(self, raw: bytes) -> str | None:
        """Apply one line; the reason it is set aside, or None when it was applied."""
        if len(raw) > schema.MAX_LINE_BYTES:
            return TOO_LONG
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            return "not UTF-8"
        if not text.strip():
            return "an empty line"
        try:
            event = schema.loads(text)
        except Exception:  # noqa: BLE001 - a nesting too deep to parse is not JSON either
            return "not JSON"
        problems = schema.validate(event)
        if problems:
            return "; ".join(problems[:3])
        try:
            return self._event(event)
        except Exception as error:  # noqa: BLE001 - one line the reducer cannot apply never stops the run
            return f"could not be applied ({type(error).__name__})"

    # ── one event ────────────────────────────────────────────────────────────────────────────────────────

    def _event(self, event: dict[str, Any]) -> str | None:
        """Check that `event` fits the run, then apply it. Nothing changes when it does not fit."""
        event_type: str = event["type"]
        moment = parse_ts(event["ts"])
        if moment is None:
            return f"ts {event['ts']!r} is not a time"
        if self.run is None:
            if event_type != "run.start":
                return "before run.start"
            self._run_start(event, moment)
            return None
        if event_type == "run.start":
            return "a second run.start"
        if event["run_id"] != self.run["id"]:
            return f"belongs to the run {event['run_id']}"
        if self.closed and event_type != "run.resumed":
            return "after the run's end"
        family = schema.family(event_type)
        if family == "run":
            self._run_event(event, moment)
            return None
        if family == "tool":
            self.tools += 1
            self._tool(event)
            return None
        scope: dict[str, str] = event["scope"]
        version, phase = scope.get("version"), scope.get("phase")
        if version and phase and not phase.startswith(version + "."):
            return f"phase {phase} is not in version {version}"
        own, ancestors, problem = self._where(family, scope)
        if problem:
            return problem
        for prefix in ancestors:
            node = self.nodes.get(prefix)
            if node is not None and event_type in ABOUT_THE_GITHUB_ISSUE and prefix[-1][0] in LATE_LEVELS:
                continue  # a GitHub issue is closed when it is: its step may have ended (the owner's trial)
            if node is None or not node.open:
                kind, name = prefix[-1]
                return f"names {kind} {name}, which is not open"
        if own is not None:
            problem = self._own_problem(event_type, own)
            if problem:
                return problem
        self._apply(event, moment, own, ancestors)
        return None

    def _where(self, family: str, scope: dict[str, str]) -> tuple[Path | None, list[Path], str]:
        """The event's own node, the nodes its scope names above it, and a problem with them."""
        if family == "harden":
            return (("harden", "harden"),), [], ""
        if family == "release":
            return None, [], ""  # a tag is a record: a patch release names a phase that has ended
        path: Path = tuple((kind, scope[kind]) for kind in KINDS if kind in scope)
        if family not in KINDS:
            return None, [path[:depth] for depth in range(1, len(path) + 1)], ""
        deeper = [kind for kind in KINDS[KINDS.index(family) + 1 :] if kind in scope]
        if deeper:
            return None, [], f"a {family} event names scope.{deeper[0]}"
        return path, [path[:depth] for depth in range(1, len(path))], ""

    def _own_problem(self, event_type: str, own: Path) -> str:
        node = self.nodes.get(own)
        kind, name = own[-1]
        last = event_type.split(".")[-1] if event_type.count(".") == 1 else ""
        if last == "start":
            ended = node is not None and node.ended and kind not in REOPENED
            return f"{kind} {name} has already ended" if ended else ""
        if last == "end":
            if node is None or not node.open:
                return f"ends {kind} {name}, which is not open"
            open_phase = next((child for child in node.children if child.kind == "phase" and child.open),
                              None)
            if kind == "version" and open_phase is not None:
                # an ended version never opens again: ended now, its open phase could never end
                return f"ends version {name} while phase {open_phase.id} is open"
            return ""
        if last == "skipped" or event_type == "issue.blocked":
            if node is not None and node.ended:
                return f"{kind} {name} has already ended"
            if event_type == "issue.blocked" and node is not None and node.open:
                return f"blocks {kind} {name}, which is running"
            return ""
        if event_type in ABOUT_THE_GITHUB_ISSUE:
            return ""
        return "" if node is not None and node.open else f"names {kind} {name}, which is not open"

    def _apply(
        self, event: dict[str, Any], moment: datetime, own: Path | None, ancestors: list[Path]
    ) -> None:
        event_type: str = event["type"]
        ts: str = event["ts"]
        scope: dict[str, str] = event["scope"]
        data: dict[str, Any] = event.get("data") or {}
        status: str | None = event.get("status")
        last = event_type.split(".")[-1] if event_type.count(".") == 1 else ""
        closing = last in ("end", "skipped") or event_type == "issue.blocked"
        holding = event_type in ("step.held", "issue.question")
        for prefix in ancestors:
            self._resume(self.nodes[prefix], moment)
        if own is not None and own in self.nodes and not closing and not holding:
            self._resume(self.nodes[own], moment)

        if own is not None and last == "start":
            node = self._ensure(own)
            node.status, node.reason, node.ended = "running", None, None
            node.started = node.started or ts
            if event_type == "harden.start":
                node.id = _short(data.get("range", "harden"))
        elif own is not None and closing:
            self._close(self._ensure(own), event_type, ts, moment, status, data)

        handler = getattr(self, "_on_" + event_type.replace(".", "_"), None)
        self._status = status
        if handler is not None:
            handler(scope, data, ts, moment, self.nodes.get(own) if own else None)

    # ── the tree ─────────────────────────────────────────────────────────────────────────────────────────

    def _ensure(self, path: Path) -> Node:
        node = self.nodes.get(path)
        if node is not None:
            return node
        kind, name = path[-1]
        node = Node(kind=kind, id=name)
        (self._ensure(path[:-1]).children if len(path) > 1 else self.roots).append(node)
        self.nodes[path] = node
        return node

    def _resume(self, node: Node, moment: datetime) -> None:
        """A held node goes on running at the next event in its scope."""
        if node.status == "held" and node.open:
            self._unhold(node, moment)
            node.status, node.reason = "running", None

    def _unhold(self, node: Node, moment: datetime) -> None:
        start = parse_ts(node.held_from)
        if start is not None:
            held = self._span(start, moment)
            node.held_s += held
            if node.kind == "step":
                self.held_s += held
        node.held_from = None

    def _close(self, node: Node, event_type: str, ts: str, moment: datetime, status: str | None,
               data: dict[str, Any]) -> None:
        if node.held_from is not None:
            self._unhold(node, moment)
        node.started = node.started or ts
        node.ended = ts
        if event_type.endswith(".skipped"):
            node.status, node.reason = "skip", _short(data.get("reason", ""))
        elif event_type == "issue.blocked":
            node.status, node.reason = "skip", _short(f"blocked by {data.get('blocked_by')}")
        else:
            node.status = status or "ok"
            if node.status == "ok":
                node.reason = None
            elif node.status == "held" and node.reason is None:
                node.reason = "awaiting the owner's checks"

    def _pending_plan(self, plan: list[Any]) -> None:
        """The plan's phases, and their versions, as pending nodes until they start."""
        for phase in plan:
            found = PHASE_ID.match(str(phase))
            if found:
                self._ensure((("version", found.group(1)), ("phase", str(phase))))

    def _phase_node(self, phase: str) -> Node | None:
        found = PHASE_ID.match(phase)
        return self.nodes.get((("version", found.group(1)), ("phase", phase))) if found else None

    def _issue(self, issue_id: str) -> Issue:
        if issue_id not in self.issues:
            self.issues[issue_id] = Issue(id=issue_id)
        return self.issues[issue_id]

    # ── time ─────────────────────────────────────────────────────────────────────────────────────────────

    def _span(self, start: datetime, end: datetime) -> float:
        """The seconds from `start` to `end`, less the gaps a resumed run spent with no session."""
        if end <= start:
            return 0.0
        total = (end - start).total_seconds()
        for gap_start, gap_end in self.gaps:
            low, high = max(start, gap_start), min(end, gap_end)
            if high > low:
                total -= (high - low).total_seconds()
        return max(0.0, total)

    def _held_at(self, moment: datetime) -> float:
        """The seconds the run's steps have waited for the owner, up to `moment`."""
        held = self.held_s
        for node in self.nodes.values():
            start = parse_ts(node.held_from)
            if node.kind == "step" and start is not None and moment > start:
                held += self._span(start, moment)
        return held

    def _held_in(self, node: Node, stop: datetime) -> float:
        """The seconds the steps of `node` (itself included, when it is a step) waited for the owner, up to
        `stop`: the time a node's working clock does not count."""
        held, stack = 0.0, [node]
        while stack:
            item = stack.pop()
            if item.kind == "step":
                held += item.held_s
                start = parse_ts(item.held_from)
                if start is not None and stop > start:
                    held += self._span(start, stop)
            stack.extend(item.children)
        return held

    def _working(self, node: Node, start: datetime | None, stop: datetime) -> float:
        """A node's working seconds from `start` to `stop`: no gaps, no waiting for the owner."""
        return max(0.0, self._span(start, stop) - self._held_in(node, stop)) if start else 0.0

    def _active_at(self, moment: datetime) -> float:
        """The run's own working seconds up to `moment`: no gaps, no waiting for the owner."""
        start = parse_ts(self.run["started"]) if self.run else None
        if start is None:
            return 0.0
        return max(0.0, self._span(start, moment) - self._held_at(moment))

    # ── the run ──────────────────────────────────────────────────────────────────────────────────────────

    def _run_start(self, event: dict[str, Any], moment: datetime) -> None:
        data = event.get("data") or {}
        plan = data.get("plan")
        self.run = {
            "id": event["run_id"],
            "command": data.get("command"),
            "plan": list(plan) if isinstance(plan, list) else [],
            "started": event["ts"],
            "resumes": data.get("resumes"),
            "git": data.get("git") if isinstance(data.get("git"), dict) else None,
            "baseline": data.get("baseline") if isinstance(data.get("baseline"), dict) else None,
        }
        baseline_tests = (self.run["baseline"] or {}).get("tests")
        if isinstance(baseline_tests, int) and not isinstance(baseline_tests, bool):
            self.tests = (baseline_tests, 0)
        self.status = "running"
        self._lead_pending = True
        self._pending_plan(self.run["plan"])
        self._sample(moment)

    def _run_event(self, event: dict[str, Any], moment: datetime) -> None:
        event_type, data = event["type"], event.get("data") or {}
        if event_type == "run.resumed":
            gap = data.get("gap_s")
            if isinstance(gap, (int, float)) and not isinstance(gap, bool) and gap > 0:
                self.gaps.append((moment - timedelta(seconds=gap), moment))
                self.idle_s += float(gap)
            self.closed, self.status, self.reason, self.ended = False, "running", None, None
            self._lead_pending = True
        elif event_type == "run.estimate":
            self.estimate = data
            self._sample(moment)
        elif event_type in ("run.end", "run.aborted"):
            self.closed, self.ended = True, event["ts"]
            self.status = "fail" if event_type == "run.aborted" else event.get("status", "ok")
            self.reason = _short(data["reason"]) if event_type == "run.aborted" else None
            self._sample(moment)

    # ── the event types ──────────────────────────────────────────────────────────────────────────────────

    def _on_phase_end(self, scope: dict[str, str], data: dict[str, Any], ts: str, moment: datetime,
                      node: Node | None) -> None:
        self._sample(moment)

    _on_phase_skipped = _on_phase_end

    def _on_phase_decomposed(self, scope: dict[str, str], data: dict[str, Any], ts: str, moment: datetime,
                             node: Node | None) -> None:
        ids: list[str] = []
        for entry in data.get("issues") or []:
            if not isinstance(entry, dict) or not entry.get("id"):
                continue
            issue = self._issue(str(entry["id"]))
            ids.append(issue.id)
            issue.size = issue.size or (str(entry["size"]) if entry.get("size") else None)
            issue.title = issue.title or (_short(entry["title"]) if entry.get("title") else None)
        self.decomposed[scope["phase"]] = ids
        self._sample(moment)

    def _on_step_held(self, scope: dict[str, str], data: dict[str, Any], ts: str, moment: datetime,
                      node: Node | None) -> None:
        if node is not None:
            node.status, node.reason = "held", _short(data["reason"])
            node.held_from = node.held_from or ts

    def _on_gate_blocked(self, scope: dict[str, str], data: dict[str, Any], ts: str, moment: datetime,
                         node: Node | None) -> None:
        reason = _short(f"{data['gate']}: {data['reason']}")
        step = self.nodes.get(tuple((kind, scope[kind]) for kind in KINDS if kind in scope))
        if step is not None:
            step.reason = reason
        self.failures["red_gates"].append(
            {"phase": scope["phase"], "step": scope["step"], "gate": _short(data["gate"]),
             "reason": _short(data["reason"]), "ts": ts}
        )

    def _on_issue_uploaded(self, scope: dict[str, str], data: dict[str, Any], ts: str, moment: datetime,
                           node: Node | None) -> None:
        issue = self._issue(scope["issue"])
        if isinstance(data.get("gh_number"), int):
            issue.gh_number = data["gh_number"]
        if data.get("title"):
            issue.title = _short(data["title"])

    def _on_issue_closed(self, scope: dict[str, str], data: dict[str, Any], ts: str, moment: datetime,
                         node: Node | None) -> None:
        """The GitHub issue is closed: an issue that waited for the owner's checks has them."""
        issue = self._issue(scope["issue"])
        if isinstance(data.get("gh_number"), int):
            issue.gh_number = data["gh_number"]
        for other in self.nodes.values():
            if other.kind == "issue" and other.id == issue.id and other.ended and other.status == "held":
                other.status, other.reason = "ok", None
                issue.end = "ok"

    def _on_issue_start(self, scope: dict[str, str], data: dict[str, Any], ts: str, moment: datetime,
                        node: Node | None) -> None:
        issue = self._issue(scope["issue"])
        if node is not None:
            node.fork = _short(data["fork"]) if isinstance(data.get("fork"), str) else None
        issue.size, issue.area = str(data["size"]), _short(data["area"])
        issue.end = None
        issue.starts += 1
        issue.attempts = max(issue.attempts, issue.starts)

    def _attempt(self, issue_id: str, value: Any) -> None:
        if isinstance(value, int) and not isinstance(value, bool):
            issue = self._issue(issue_id)
            issue.attempts = max(issue.attempts, value)

    def _on_issue_validate_end(self, scope: dict[str, str], data: dict[str, Any], ts: str, moment: datetime,
                               node: Node | None) -> None:
        self._attempt(scope["issue"], data.get("attempt"))
        self._gate_run(scope["phase"], data, review=False)

    def _gate_run(self, phase: str, data: dict[str, Any], *, review: bool) -> None:
        """One run of the gates, an issue's or a review fix's: counted for its phase, red when it failed; the
        last run's numbers are the phase's."""
        entry = self.tests_by_phase.setdefault(
            phase,
            {"phase": phase, "runs": 0, "red_runs": 0, "review_runs": 0, "review_red_runs": 0, "passed": 0,
             "failed": 0, "duration_s": None, "ruff_errors": None},
        )
        red = int(self._status == "fail")
        entry["runs"] += 1
        entry["red_runs"] += red
        if review:
            entry["review_runs"] += 1
            entry["review_red_runs"] += red
        pytest = data.get("pytest") if isinstance(data.get("pytest"), dict) else {}
        passed, failed = pytest.get("passed"), pytest.get("failed", 0)
        if not isinstance(passed, int) or isinstance(passed, bool):
            return
        failed = failed if isinstance(failed, int) and not isinstance(failed, bool) else 0
        self.tests = (passed, failed)
        ruff = data.get("ruff") if isinstance(data.get("ruff"), dict) else {}
        entry.update(passed=passed, failed=failed, duration_s=pytest.get("duration_s"),
                     ruff_errors=ruff.get("errors"))

    def _tool(self, event: dict[str, Any]) -> None:
        """A tool call the hook saw: its session noted (the first call after the run's start or its resume is
        the call that started it, so its session leads the run), and a test command counted for its phase
        and step, red when it failed."""
        data, scope = event.get("data"), event.get("scope")
        session = data.get("session") if isinstance(data, dict) else None
        if isinstance(session, str) and SESSION_NAME.fullmatch(session):
            self.sessions[session] = self.sessions.get(session, 0) + 1
            if self._lead_pending:
                self.lead_sessions.add(session)
                self._lead_pending = False
        if not isinstance(data, dict) or data.get("kind") != "tests" or not isinstance(scope, dict):
            return
        counts = self.tool_tests.setdefault((scope.get("phase"), scope.get("step")), [0, 0])
        counts[0] += 1
        counts[1] += int(event.get("status") == "fail")

    def _on_issue_merged(self, scope: dict[str, str], data: dict[str, Any], ts: str, moment: datetime,
                         node: Node | None) -> None:
        self._issue(scope["issue"]).sha = _short(data["sha"])

    def _on_issue_sent_back(self, scope: dict[str, str], data: dict[str, Any], ts: str, moment: datetime,
                            node: Node | None) -> None:
        issue = self._issue(scope["issue"])
        issue.sent_back.append({"reason": data["reason"], "attempt": data["attempt"]})
        self._attempt(issue.id, data["attempt"])
        self.sent_back += 1
        if node is not None:
            node.reason = f"sent back: {data['reason']}"
        self.failures["sent_back"].append(
            {"issue": issue.id, "wave": scope.get("wave"), "reason": data["reason"],
             "attempt": data["attempt"], "ts": ts}
        )

    def _on_issue_failed(self, scope: dict[str, str], data: dict[str, Any], ts: str, moment: datetime,
                         node: Node | None) -> None:
        self._attempt(scope["issue"], data["attempt"])
        if node is not None:
            node.reason = _short(data["reason"])
        self.failures["failed"].append(
            {"issue": scope["issue"], "attempt": data["attempt"], "reason": _short(data["reason"]), "ts": ts}
        )

    def _on_issue_question(self, scope: dict[str, str], data: dict[str, Any], ts: str, moment: datetime,
                           node: Node | None) -> None:
        if node is not None:
            node.status, node.reason = "held", _short(data["question"])
            node.held_from = node.held_from or ts
        self.failures["questions"].append(
            {"issue": scope["issue"], "question": _short(data["question"]), "ts": ts}
        )

    def _on_issue_blocked(self, scope: dict[str, str], data: dict[str, Any], ts: str, moment: datetime,
                          node: Node | None) -> None:
        self._issue(scope["issue"])
        self.failures["blocked"].append(
            {"issue": scope["issue"], "blocked_by": _short(data["blocked_by"]), "ts": ts}
        )

    def _on_issue_end(self, scope: dict[str, str], data: dict[str, Any], ts: str, moment: datetime,
                      node: Node | None) -> None:
        issue = self._issue(scope["issue"])
        issue.end = node.status if node is not None else None
        self._attempt(issue.id, data["attempts"])
        if issue.end in DONE and node is not None:
            start = parse_ts(node.started)
            duration = self._span(start, moment) - node.held_s if start else 0.0
            self.completed = [entry for entry in self.completed if entry["issue"] != issue.id]
            self.completed.append(
                {"issue": issue.id, "phase": scope["phase"], "wave": scope.get("wave"), "ended": ts,
                 "duration_s": _seconds(duration), "attempts": issue.attempts}
            )
        self._sample(moment)

    def _finding(self, finding: Any, scope: dict[str, str], ts: str, **fields: Any) -> dict[str, Any]:
        """The finding's entry, made at its first event, with `fields` set; the review that names it (its
        phase and step) noted, so the tree shows it under each review that took it up."""
        key = _short(finding)
        phase = scope.get("phase")
        entry = self.findings.setdefault(
            key,
            {"id": key, "phase": phase, "step": scope.get("step"), "severity": None, "title": None,
             "disposition": None, "home": None, "outcome": "open", "sha": None, "reason": None, "runs": 0,
             "red_runs": 0, "last_run": None, "fix_s": None},
        )
        entry.update({name: value for name, value in fields.items() if value is not None})
        self.finding_times.setdefault(key, {"raised": ts, "ended": None})
        if phase is not None:
            places = self.finding_places.setdefault(key, [])
            if (phase, scope.get("step")) not in places:
                places.append((phase, scope.get("step")))
        return entry

    def _on_finding_raised(self, scope: dict[str, str], data: dict[str, Any], ts: str, moment: datetime,
                           node: Node | None) -> None:
        self._finding(data["finding"], scope, ts, severity=data["severity"], title=_short(data["title"]))
        place = (scope["phase"], scope.get("step"))
        self.review_marks[place] = ts
        if place not in self.review_fixes:
            self.review_plans[place] = ts

    def _on_finding_classified(self, scope: dict[str, str], data: dict[str, Any], ts: str, moment: datetime,
                               node: Node | None) -> None:
        entry = self._finding(data["finding"], scope, ts)
        if data["disposition"] == "fix-now" and entry["outcome"] == "deferred":
            entry["outcome"], entry["home"] = "open", None  # a later review takes up a deferred finding
            self.finding_times[entry["id"]]["ended"] = None
        home = _short(data["home"]) if data.get("home") else None
        self._finding(data["finding"], scope, ts, disposition=data["disposition"], home=home)

    def _on_finding_fixed(self, scope: dict[str, str], data: dict[str, Any], ts: str, moment: datetime,
                          node: Node | None) -> None:
        place = (scope["phase"], scope.get("step"))
        entry = self._finding(data["finding"], scope, ts, outcome="fixed", sha=_short(data["sha"]))
        start = parse_ts(self.review_marks.get(place)) or self._step_start(scope)
        if start is not None:
            entry["fix_s"] = _seconds(self._span(start, moment))
            self.fix_spans[(place, entry["id"])] = (start, moment)
        self.finding_times[entry["id"]]["ended"] = ts
        self.review_marks[place] = ts
        self.review_fixes.setdefault(place, []).append(entry["id"])

    def _on_finding_deferred(self, scope: dict[str, str], data: dict[str, Any], ts: str, moment: datetime,
                             node: Node | None) -> None:
        entry = self._finding(data["finding"], scope, ts, outcome="deferred", home=_short(data["home"]))
        self.finding_times[entry["id"]]["ended"] = ts

    def _on_finding_validate_end(self, scope: dict[str, str], data: dict[str, Any], ts: str, moment: datetime,
                                 node: Node | None) -> None:
        entry = self._finding(data["finding"], scope, ts)
        entry["runs"] += 1
        entry["red_runs"] += int(self._status == "fail")
        entry["last_run"] = self._status
        self._gate_run(scope["phase"], data, review=True)

    def _on_harden_finding_fixed(self, scope: dict[str, str], data: dict[str, Any], ts: str, moment: datetime,
                                 node: Node | None) -> None:
        entry = self._finding(data["finding"], {}, ts, outcome="hardened", sha=_short(data["sha"]))
        self.finding_times[entry["id"]]["ended"] = ts

    def _on_harden_finding_held(self, scope: dict[str, str], data: dict[str, Any], ts: str, moment: datetime,
                                node: Node | None) -> None:
        entry = self._finding(data["finding"], {}, ts, outcome="held", reason=_short(data["reason"]))
        self.finding_times[entry["id"]]["ended"] = ts

    def _step_start(self, scope: dict[str, str]) -> datetime | None:
        path = tuple((kind, scope[kind]) for kind in ("version", "phase", "step") if kind in scope)
        node = self.nodes.get(path) if len(path) == 3 else None
        return parse_ts(node.started) if node else None

    # ── the reviews ──────────────────────────────────────────────────────────────────────────────────────

    def _findings_at(self, phase: str | None, step: str) -> list[str]:
        """The findings a review names: raised, taken up or ended in its step; a finding whose events name
        no step belongs to its phase's review."""
        wanted = {(phase, step)} | ({(phase, None)} if step == "review-and-fix-issues" else set())
        return [key for key, places in self.finding_places.items() if wanted & set(places)]

    @staticmethod
    def _settled(entry: dict[str, Any]) -> str:
        """Where a finding stands: `fixed` (now or hardened later), `deferred` (or classified to be),
        `held`, or `open`."""
        if entry["outcome"] in ("fixed", "hardened"):
            return "fixed"
        if entry["outcome"] in ("deferred", "held"):
            return entry["outcome"]
        return "deferred" if entry["disposition"] == "defer" else "open"

    def _review(self, phase: str | None, step: str, keys: list[str]) -> dict[str, Any]:
        """A review's progress: its findings by severity and by where they stand, their gate runs, and the
        test commands the hook saw in it."""
        summary: dict[str, Any] = {"findings": len(keys), "high": 0, "medium": 0, "low": 0}
        summary.update({name: 0 for name in SETTLED})
        summary.update(runs=0, red_runs=0)
        for key in keys:
            entry = self.findings[key]
            severity = str(entry["severity"] or "").lower()
            if severity in ("high", "medium", "low"):
                summary[severity] += 1
            summary[self._settled(entry)] += 1
            summary["runs"] += entry["runs"]
            summary["red_runs"] += entry["red_runs"]
        commands, red = self.tool_tests.get((phase, step), [0, 0])
        summary.update(test_commands=commands, red_test_commands=red)
        return summary

    def _finding_node(self, key: str, phase: str | None, step: Node, ceiling: datetime) -> dict[str, Any]:
        entry, times = self.findings[key], self.finding_times.get(key, {})
        settled = self._settled(entry)
        mark = parse_ts(self.review_marks.get((phase, step.id))) or parse_ts(step.started)
        elapsed = 0.0
        if settled == "fixed":
            status, reason, elapsed = "ok", None, entry["fix_s"] or 0.0
        elif settled == "deferred":
            status, reason = "skip", f"→ {entry['home']}" if entry["home"] else None
        elif settled == "held":
            status, reason = "held", entry["reason"]
        elif self._effective(step)[2] is not None:
            status, reason = "fail", "not fixed when its review ended"
        elif entry["runs"]:
            status, reason = "running", None
            elapsed = self._span(mark, ceiling) if mark else 0.0
        else:
            status, reason = "pending", None
        return {
            "kind": "finding",
            "id": key,
            "status": status,
            "reason": reason,
            "started": times.get("raised"),
            "ended": times.get("ended") if settled != "open" else None,
            "elapsed_s": _seconds(elapsed),
            "finding": {name: entry[name] for name in FINDING_FIELDS},
            "children": [],
        }

    def _active_of(self, node: Node, end: datetime) -> float:
        """A node's working time up to `end`: its span less its time waiting for the owner."""
        start = parse_ts(node.started)
        if start is None:
            return 0.0
        stop = min(parse_ts(self._effective(node)[2]) or end, end)
        held = node.held_s
        waiting = parse_ts(node.held_from)
        if waiting is not None and not node.ended:
            held += self._span(waiting, stop)
        return max(0.0, self._span(start, stop) - held)

    def _review_active(self, end: datetime) -> float:
        return sum(self._active_of(node, end) for node in self.nodes.values()
                   if node.kind == "step" and node.id in REVIEW_STEPS)

    def _review_prior(self, phase: str, step: str, end: datetime) -> float:
        """A review's time before it starts: the mean of the run's own reviews of its kind that ended, else
        the estimate's, else `REVIEW_PRIOR_S`."""
        done = [self._active_of(node, end) for node in self.nodes.values()
                if node.kind == "step" and node.id == step and node.ended and node.status == "ok"]
        if done:
            return sum(done) / len(done)
        for entry in (self.estimate or {}).get("phases") or []:
            estimated = _number(entry.get(REVIEW_ESTIMATE[step])) if isinstance(entry, dict) else 0.0
            if estimated and str(entry.get("id")) == phase:
                return estimated
        return REVIEW_PRIOR_S

    def _review_off(self, phase: str, step: str) -> bool:
        """Whether the estimate gives the phase's review `0`: the pipeline configuration turns it off."""
        for entry in (self.estimate or {}).get("phases") or []:
            if isinstance(entry, dict) and str(entry.get("id")) == phase and REVIEW_ESTIMATE[step] in entry:
                value = entry[REVIEW_ESTIMATE[step]]
                return isinstance(value, (int, float)) and not isinstance(value, bool) and value == 0
        return False

    def _review_left(self, phase: str, step: str, end: datetime) -> float:
        """The time a review still needs: none once it has ended; while it runs, its open fixes at its own
        time per fix, or what is left of its prior before its first fix; its prior before it starts."""
        found = PHASE_ID.match(phase)
        path = (("version", found.group(1)), ("phase", phase), ("step", step)) if found else None
        node = self.nodes.get(path) if path else None
        if node is not None and node.ended:
            return 0.0
        if node is None and self._review_off(phase, step):
            return 0.0
        prior = self._review_prior(phase, step, end)
        if node is None or not node.open:
            return prior
        fixed = self.review_fixes.get((phase, step), [])
        fixing = sum(self.findings[key]["fix_s"] or 0.0 for key in fixed)
        if fixed and fixing > 0:
            left = sum(
                1 for key in self._findings_at(phase, step)
                if self._settled(self.findings[key]) == "open"
                and (self.findings[key]["disposition"] == "fix-now"
                     or (self.findings[key]["disposition"] is None
                         and self.findings[key]["severity"] in ("HIGH", "MEDIUM")))
            )
            return left * fixing / len(fixed)
        return max(0.0, prior - self._active_of(node, end))

    def _reviews_left(self, end: datetime) -> float:
        """The reviews the plan still holds: each phase's review, and the version's review in the last phase
        of each version in the plan, for the phases that have not ended."""
        plan = [str(phase) for phase in (self.run or {}).get("plan", []) if PHASE_ID.match(str(phase))]
        last = {PHASE_ID.match(phase).group(1): phase for phase in plan}
        total = 0.0
        for phase in plan:
            node = self._phase_node(phase)
            if node is not None and node.ended and node.status in ("ok", "skip"):
                continue
            steps = ["review-and-fix-issues"]
            if last[PHASE_ID.match(phase).group(1)] == phase:
                steps.append("review-version")
            total += sum(self._review_left(phase, step, end) for step in steps)
        return total

    # ── the remaining work ───────────────────────────────────────────────────────────────────────────────

    def _done(self) -> set[str]:
        return {issue.id for issue in self.issues.values() if issue.end in DONE}

    def _remaining(self) -> tuple[int, int, int]:
        """The issues left, as a range (`low`, `high`), and the planned phases not decomposed yet."""
        done = self._done()
        estimated = {
            str(entry.get("id")): entry
            for entry in (self.estimate or {}).get("phases") or []
            if isinstance(entry, dict)
        }
        low = high = undecomposed = 0
        for phase in (self.run or {}).get("plan", []):
            node = self._phase_node(str(phase))
            if node is None or (node.ended and node.status in ("ok", "skip")):
                continue
            if phase in self.decomposed:
                left = sum(1 for issue in self.decomposed[phase] if issue not in done)
                low, high = low + left, high + left
                continue
            undecomposed += 1
            entry = estimated.get(str(phase), {})
            low += _count(entry.get("issues_low"))
            high += max(_count(entry.get("issues_high")), _count(entry.get("issues_low")))
        return low, high, undecomposed

    def _sample(self, moment: datetime) -> None:
        """One point of the burn-down: the issues done and the issues left, at this moment."""
        low, high, undecomposed = self._remaining()
        self.burndown.append(
            {"t_s": _seconds(self._active_at(moment)), "done": len(self._done()), "remaining_low": low,
             "remaining_high": high, "undecomposed": undecomposed}
        )

    def _eta(self, now: datetime) -> dict[str, int] | None:
        """The time left as a range: the issues left at the run's time per issue, its reviews' time left
        apart, plus the reviews still to come (`reviews_s`); None before `run.estimate`, nothing left once the
        run has ended."""
        if self.estimate is None:
            return None
        if self.closed:
            return {"low_s": 0, "high_s": 0, "reviews_s": 0}
        low, high, _ = self._remaining()
        done = len(self._done())
        reviews = self._reviews_left(now)
        if done:
            rate = max(0.0, self._active_at(now) - self._review_active(now)) / done
        else:
            phases = [entry for entry in self.estimate.get("phases") or [] if isinstance(entry, dict)]
            seconds = sum(_number(entry.get("duration_s")) for entry in phases)
            issues = sum(
                (_count(entry.get("issues_low")) + _count(entry.get("issues_high"))) / 2 for entry in phases
            )
            if (seconds <= 0 or issues <= 0) and (low or high):
                return None
            rate = seconds / issues if seconds > 0 and issues > 0 else 0.0
        spread = 0.5 / math.sqrt(done + 1)
        return {
            "low_s": int(round((low * rate + reviews) * (1 - spread))),
            "high_s": int(round((high * rate + reviews) * (1 + spread))),
            "reviews_s": int(round(reviews)),
        }

    # ── the state ────────────────────────────────────────────────────────────────────────────────────────

    def state(self, now: datetime, usage: Iterable[Usage] = ()) -> dict[str, Any]:
        """The run's state at `now`, with the tokens of `usage` (its sessions' messages, as
        `tracking.tracker.tokens` reads them) attributed. It changes nothing, so it may be asked for at any
        point."""
        run = self.run or {}
        end = (parse_ts(self.ended) if self.closed else None) or now
        tree = [self._node(node, end) for node in self.roots]
        done = self._done()
        planned = {issue for ids in self.decomposed.values() for issue in ids}
        planned |= {node.id for node in self.nodes.values() if node.kind == "issue"}
        active = self._active_at(end)
        tokens = self._tokens(usage, end)
        return {
            "id": run.get("id"),
            "command": run.get("command"),
            "plan": list(run.get("plan", [])),
            "status": self.status,
            "reason": self.reason,
            "started": run.get("started"),
            "ended": self.ended if self.closed else None,
            "resumes": run.get("resumes"),
            "seq": self.seq,
            "set_aside": self.set_aside,
            "torn": bool(self._rest.strip()) or self._overlong,
            "quarantine": [dict(entry) for entry in self.quarantine],
            "elapsed_s": _seconds(active),
            "idle_s": _seconds(self.idle_s),
            "git": dict(run["git"]) if run.get("git") else None,
            "baseline": dict(run["baseline"]) if run.get("baseline") else None,
            "header": {
                "running": self._running(),
                "held": self._held(),
                "eta": self._eta(end) if self.run else None,
            },
            "kpi": {
                "phases_done": sum(1 for node in self.nodes.values() if node.kind == "phase" and node.ended
                                   and node.status == "ok"),
                "phases_planned": sum(1 for phase in run.get("plan", []) if PHASE_ID.match(str(phase))),
                "issues_done": len(done),
                "issues_planned": len(planned),
                "sent_back": self.sent_back,
                "tests_passed": self.tests[0],
                "tests_failed": self.tests[1],
                "red_runs": sum(entry["red_runs"] for entry in self.tests_by_phase.values()),
                "red_test_commands": sum(red for _, red in self.tool_tests.values()),
                "tokens": tokens["total"]["total"],
                "tokens_cost_usd": tokens["total"]["cost_usd"],
            },
            "tree": tree,
            "panels": self._panels(end, active, done) | {"tokens": tokens},
        }

    def _effective(self, node: Node) -> tuple[str, str | None, str | None]:
        """A node's status, reason and end as shown: an open node of an ended run did not finish."""
        if node.open and self.closed:
            return "fail", self.reason or "not ended when the run ended", self.ended
        return node.status, node.reason, node.ended

    def _node(self, node: Node, ceiling: datetime, phase: str | None = None) -> dict[str, Any]:
        """A node of the tree, its children below it; a step that reviews the code, or whose events name
        findings, carries its `review` progress, and its findings follow its other children."""
        phase = node.id if node.kind == "phase" else phase
        status, reason, ended = self._effective(node)
        start = parse_ts(node.started)
        stop = min(parse_ts(ended) or ceiling, ceiling)
        out: dict[str, Any] = {
            "kind": node.kind,
            "id": node.id,
            "status": status,
            "reason": reason,
            "started": node.started,
            "ended": ended,
            "elapsed_s": _seconds(self._working(node, start, stop)),
        }
        if node.kind == "issue":
            out["issue"] = (self.issues.get(node.id) or Issue(id=node.id)).as_dict(node.fork)
        findings = self._findings_at(phase, node.id) if node.kind == "step" else []
        if node.kind == "step" and (findings or node.id in REVIEW_STEPS):
            out["review"] = self._review(phase, node.id, findings)
        out["children"] = [self._node(child, stop, phase) for child in node.children]
        out["children"] += [self._finding_node(key, phase, node, stop) for key in findings]
        return out

    def _walk(self) -> Iterable[tuple[list[Node], Node]]:
        stack: list[tuple[list[Node], Node]] = [([], node) for node in reversed(self.roots)]
        while stack:
            above, node = stack.pop()
            yield above, node
            stack.extend((above + [node], child) for child in reversed(node.children))

    def _running(self) -> list[str]:
        """The labels of the path to the deepest running node; the latest started when several are."""
        best: tuple[int, str, int] | None = None
        path: list[str] = []
        for order, (above, node) in enumerate(self._walk()):
            if self._effective(node)[0] != "running" or not node.open:
                continue
            rank = (len(above), node.started or "", order)
            if best is None or rank > best:
                best, path = rank, [item.label for item in above] + [node.label]
        return path

    def _held(self) -> dict[str, Any] | None:
        """The node waiting now, the latest held when several are: its path and its reason."""
        found: tuple[str, list[str], str | None] | None = None
        for above, node in self._walk():
            if node.open and not self.closed and node.status == "held":
                candidate = (node.held_from or "", [item.label for item in above] + [node.label], node.reason)
                if found is None or candidate[0] >= found[0]:
                    found = candidate
        return {"path": found[1], "reason": found[2]} if found else None

    def _panels(self, end: datetime, active: float, done: set[str]) -> dict[str, Any]:
        durations = [entry["duration_s"] for entry in self.completed]
        return {
            "burndown": [dict(point) for point in self.burndown],
            "velocity": {
                "issues": [dict(entry) for entry in self.completed],
                "mean_issue_s": _seconds(sum(durations) / len(durations)) if durations else None,
                "issues_per_hour": round(len(done) * 3600 / active, 3) if active > 0 and done else None,
            },
            "time": self._time(end, active),
            "failures": {name: [dict(entry) for entry in entries] for name, entries in self.failures.items()},
            "tests": self._tests(),
            "findings": [dict(entry) for entry in self.findings.values()],
        }

    def _time(self, end: datetime, active: float) -> dict[str, Any]:
        """Where the time went: each step's working and waiting seconds, each phase's, and the run's."""
        steps: dict[str, dict[str, float]] = {}
        phases: list[dict[str, Any]] = []
        reviews: list[dict[str, Any]] = []
        for above, node in self._walk():
            start = parse_ts(node.started)
            if start is None:
                continue
            ceiling = min([parse_ts(item.ended) or end for item in above] + [end])
            stop = min(parse_ts(self._effective(node)[2]) or ceiling, ceiling)
            elapsed = self._span(start, stop)
            if node.kind == "phase":
                phases.append({"phase": node.id, "elapsed_s": _seconds(self._working(node, start, stop))})
            elif node.kind == "step":
                held = node.held_s
                waiting = parse_ts(node.held_from)
                if waiting is not None and not node.ended:
                    held += self._span(waiting, stop)
                entry = steps.setdefault(node.id, {"active_s": 0.0, "held_s": 0.0})
                entry["active_s"] += max(0.0, elapsed - held)
                entry["held_s"] += held
                phase = next((item.id for item in above if item.kind == "phase"), None)
                if node.id in REVIEW_STEPS or self._findings_at(phase, node.id):
                    reviews.append(self._review_time(phase, node, start, stop, max(0.0, elapsed - held)))
        order = {name: index for index, name in enumerate(schema.STEPS)}
        return {
            "active_s": _seconds(active),
            "held_s": _seconds(self._held_at(end)),
            "idle_s": _seconds(self.idle_s),
            "steps": [
                {"step": name, "active_s": _seconds(values["active_s"]), "held_s": _seconds(values["held_s"])}
                for name, values in sorted(steps.items(), key=lambda item: (order.get(item[0], 99), item[0]))
            ],
            "phases": phases,
            "reviews": reviews,
        }

    def _review_time(self, phase: str | None, node: Node, start: datetime, stop: datetime,
                     active: float) -> dict[str, Any]:
        """Where a review's time went: reviewing (to the last finding it raised before its first fix), each
        fix (from the fix or the finding before it), and the rest (the records, the document)."""
        place = (phase, node.id)
        plan = parse_ts(self.review_plans.get(place))
        if plan:
            reviewing = self._span(start, min(plan, stop))
        else:
            reviewing = 0.0 if place in self.review_fixes else active
        fixes = []
        for key in self.review_fixes.get(place, []):
            entry = self.findings[key]
            fixes.append({"finding": key, "severity": entry["severity"], "fix_s": entry["fix_s"] or 0.0,
                          "runs": entry["runs"], "red_runs": entry["red_runs"]})
        fixing = sum(fix["fix_s"] for fix in fixes)
        commands, red = self.tool_tests.get(place, [0, 0])
        return {
            "phase": phase,
            "step": node.id,
            "active_s": _seconds(active),
            "reviewing_s": _seconds(min(reviewing, active)),
            "fixing_s": _seconds(fixing),
            "other_s": _seconds(max(0.0, active - min(reviewing, active) - fixing)),
            "findings": len(self._findings_at(phase, node.id)),
            "fixes": fixes,
            "test_commands": commands,
            "red_test_commands": red,
        }

    def _tokens(self, usage: Iterable[Usage], end: datetime) -> dict[str, Any]:
        """Where the tokens went: each message of the run's time counted once, for the run and its model; a
        fork's for its issue and its step; a message of a session that leads the run, or of its subagents,
        for the step running then, and in a review for its reviewing, the fix it fell in, or the rest; any
        other session's apart. Its cost is the API's list price of the same tokens."""
        start = parse_ts((self.run or {}).get("started"))
        forks: dict[str, tuple[str | None, str, Node]] = {}
        spans: list[tuple[datetime, datetime, str | None, Node]] = []
        for above, node in self._walk():
            phase = next((item.id for item in above if item.kind == "phase"), None)
            step = next((item.id for item in above if item.kind == "step"), None)
            if node.kind == "issue" and node.fork and step:
                forks.setdefault(node.fork, (phase, step, node))
            begun = parse_ts(node.started)
            if node.kind == "step" and begun is not None:
                ceiling = min([parse_ts(item.ended) or end for item in above] + [end])
                stop = min(parse_ts(self._effective(node)[2]) or ceiling, ceiling)
                spans.append((begun, stop, phase, node))
        total, outside, other = _bucket(), _bucket(), _bucket()
        steps: dict[str, dict[str, Any]] = {}
        issues: dict[int, dict[str, Any]] = {}
        reviews: dict[tuple[str | None, str], dict[str, Any]] = {}
        models: dict[str, dict[str, Any]] = {}
        calculator: dict[tuple[str, bool, str], int] = {}
        leads = self.lead_sessions or set(self.sessions)
        for message in sorted(usage, key=lambda item: item.ts):
            moment = parse_ts(message.ts)
            if moment is None or start is None or not start <= moment <= end:
                continue
            _add(total, message)
            _add(models.setdefault(message.model, {"model": message.model, **_bucket()}), message)
            for kind, amount in zip(TOKEN_KINDS, message.amounts, strict=True):
                if amount:
                    key = (message.model, message.fast, kind)
                    calculator[key] = calculator.get(key, 0) + amount
            if message.session not in leads:
                _add(other, message)
                continue
            fork = forks.get(message.agent) if message.agent else None
            if fork is not None:
                phase, step, node = fork
                _add(steps.setdefault(step, {"step": step, **_bucket()}), message)
                entry = issues.setdefault(id(node), {"issue": node.id, "phase": phase, "fork": node.fork,
                                                     **_bucket()})
                _add(entry, message)
                continue
            found = [span for span in spans if span[0] <= moment <= span[1]]
            if not found:
                _add(outside, message)
                continue
            _, _, phase, node = max(found, key=lambda span: span[0])
            _add(steps.setdefault(node.id, {"step": node.id, **_bucket()}), message)
            if node.id in REVIEW_STEPS or self._findings_at(phase, node.id):
                review = reviews.setdefault((phase, node.id), self._review_tokens(phase, node.id))
                _add(review["total"], message)
                _add(self._review_part(review, phase, node.id, moment), message)
        order = {name: index for index, name in enumerate(schema.STEPS)}
        return {
            "sessions": len(self.sessions),
            "total": _rounded(total),
            "steps": [_rounded(entry) for entry in sorted(
                steps.values(), key=lambda entry: (order.get(entry["step"], 99), entry["step"]))],
            "reviews": [{**review, "total": _rounded(review["total"]),
                         "reviewing": _rounded(review["reviewing"]),
                         "fixes": [_rounded(fix) for fix in review["fixes"]],
                         "other": _rounded(review["other"])} for review in reviews.values()],
            "issues": [_rounded(entry) for entry in issues.values()],
            "outside": _rounded(outside),
            "other_sessions": _rounded(other),
            "models": [_rounded(entry)
                       for entry in sorted(models.values(), key=lambda entry: -entry["total"])],
            "calculator": [_price_row(model, fast, kind, amount)
                           for (model, fast, kind), amount in sorted(calculator.items())],
        }

    def _review_tokens(self, phase: str | None, step: str) -> dict[str, Any]:
        fixes = [{"finding": key, "severity": self.findings[key]["severity"], **_bucket()}
                 for key in self.review_fixes.get((phase, step), [])]
        return {"phase": phase, "step": step, "total": _bucket(), "reviewing": _bucket(), "fixes": fixes,
                "other": _bucket()}

    def _review_part(self, review: dict[str, Any], phase: str | None, step: str,
                     moment: datetime) -> dict[str, Any]:
        """The part of a review a moment falls in, as `_review_time` splits its time."""
        place = (phase, step)
        for fix in review["fixes"]:
            span = self.fix_spans.get((place, fix["finding"]))
            if span is not None and span[0] < moment <= span[1]:
                return fix
        plan = parse_ts(self.review_plans.get(place))
        if (plan is not None and moment <= plan) or (plan is None and place not in self.review_fixes):
            return review["reviewing"]
        return review["other"]

    def _tests(self) -> list[dict[str, Any]]:
        """Each phase's gate runs (an issue's or a review fix's), red ones apart, the last run's numbers, and
        the test commands the hook saw, red ones apart, in the plan's order."""
        plan = [str(phase) for phase in (self.run or {}).get("plan", [])]
        order = {phase: index for index, phase in enumerate(plan)}
        commands: dict[str, list[int]] = {}
        for (phase, _), (runs, red) in self.tool_tests.items():
            if phase is not None:
                counts = commands.setdefault(phase, [0, 0])
                counts[0], counts[1] = counts[0] + runs, counts[1] + red
        entries = []
        for phase in [*self.tests_by_phase, *(name for name in commands if name not in self.tests_by_phase)]:
            entry = dict(self.tests_by_phase.get(phase) or {
                "phase": phase, "runs": 0, "red_runs": 0, "review_runs": 0, "review_red_runs": 0, "passed": 0,
                "failed": 0, "duration_s": None, "ruff_errors": None})
            entry["test_commands"], entry["red_test_commands"] = commands.get(phase, [0, 0])
            entries.append(entry)
        return sorted(entries, key=lambda entry: (order.get(entry["phase"], len(order)), entry["phase"]))

def _bucket() -> dict[str, Any]:
    return {"input": 0, "output": 0, "cache_read": 0, "cache_write": 0, "total": 0, "messages": 0,
            "cost_usd": 0.0}


def _add(bucket: dict[str, Any], message: Usage) -> None:
    bucket["input"] += message.input
    bucket["output"] += message.output
    bucket["cache_read"] += message.cache_read
    bucket["cache_write"] += message.cache_write
    bucket["total"] += message.input + message.output + message.cache_read + message.cache_write
    bucket["messages"] += 1
    bucket["cost_usd"] += message.cost_usd or 0.0


def _rounded(bucket: dict[str, Any]) -> dict[str, Any]:
    return bucket | {"cost_usd": round(bucket["cost_usd"], 6)}


def _price_row(model: str, fast: bool, kind: str, amount: int) -> dict[str, Any]:
    """One line of the calculator: a model's tokens of one kind, their price per million, and their cost."""
    found = rates(model, fast)
    rate = found[TOKEN_KINDS.index(kind)] if found else None
    return {"model": model, "fast": fast, "kind": kind, "tokens": amount, "price_per_mtok": rate,
            "cost_usd": round(amount * rate / 1_000_000, 6) if rate is not None else None}


def _count(value: Any) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) and value > 0 else 0


def _number(value: Any) -> float:
    if isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0:
        return float(value)
    return 0.0
