"""The decision log: `.praxora/decisions.jsonl` (CONTRACTS.md §`.praxora/decisions.jsonl`).

One line per change of a decision; each line is the whole record as of that change, so a decision's state is
its last line. Lines are only appended, one write each, and `DECISIONS.md` is generated again after each one.
Standard library only.
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from pathlib import Path, PurePosixPath

from tracking.decisions.render import render

LOG = ".praxora/decisions.jsonl"
DOCUMENT = "specification/DECISIONS.md"
LINE_LIMIT = 64 * 1024  # bytes in one line; a longer line is reported and skipped without being parsed

EVENTS = {"requested": "open", "decided": "decided", "superseded": "superseded"}  # event -> its status
DECIDERS = ("owner", "agent")
LINK_KINDS = ("document", "phase", "issue", "commit")
FIELDS = (
    "id", "event", "ts", "question", "options", "recommended", "chosen", "decided_by", "rationale", "links",
    "due", "group", "status", "supersedes", "superseded_by", "session_id",
)

DECISION_ID = re.compile(r"D-\d{3,}")
GROUP_ID = re.compile(r"G-\d{3,}")
PHASE = re.compile(r"v(\d+)\.(\d+)")
TIMESTAMP = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z")
COMMIT = re.compile(r"[0-9a-f]{7,40}")
DRIVE = re.compile(r"[A-Za-z]:")
ID_IN_LINE = re.compile(rb'"id"\s*:\s*"D-(\d+)"')


class DecisionError(ValueError):
    """A change or a record the log refuses; the message says why."""


def utc_now() -> datetime:
    return datetime.now(UTC)


def timestamp(moment: datetime) -> str:
    """`ts` as the contract writes it: UTC, milliseconds, `Z`."""
    moment = moment.astimezone(UTC)
    return moment.strftime("%Y-%m-%dT%H:%M:%S.") + f"{moment.microsecond // 1000:03d}Z"


def day_timestamp(day: str) -> str:
    """The `ts` of a record moved from a "decided" line of the specification: its date at midnight UTC."""
    try:
        parsed = date.fromisoformat(day)
    except ValueError as error:
        raise DecisionError(f"the date {day!r} is not YYYY-MM-DD") from error
    return f"{parsed.isoformat()}T00:00:00.000Z"


def phase_key(phase: str) -> tuple[int, int]:
    """`vA.B` as numbers, so that `v0.9` comes before `v0.10`."""
    match = PHASE.fullmatch(phase)
    if not match:
        raise DecisionError(f"the phase {phase!r} is not vA.B")
    return int(match.group(1)), int(match.group(2))


def _text(value: object) -> bool:
    return isinstance(value, str) and value.strip() != ""


def check(record: object) -> None:
    """Refuse a record that breaks the contract, with the reason; return None for a valid one."""
    if not isinstance(record, dict):
        raise DecisionError("a record is a JSON object")
    missing = [name for name in FIELDS if name not in record]
    extra = sorted(set(record) - set(FIELDS))
    if missing or extra:
        raise DecisionError(f"the record's fields: missing {missing}, unknown {extra}")
    if not isinstance(record["id"], str) or not DECISION_ID.fullmatch(record["id"]):
        raise DecisionError(f"id {record['id']!r} is not D-###")
    if record["event"] not in EVENTS:
        raise DecisionError(f"event {record['event']!r} is not one of {sorted(EVENTS)}")
    if record["status"] != EVENTS[record["event"]]:
        raise DecisionError(f"status {record['status']!r} does not follow event {record['event']!r}")
    if not isinstance(record["ts"], str) or not TIMESTAMP.fullmatch(record["ts"]):
        raise DecisionError(f"ts {record['ts']!r} is not YYYY-MM-DDTHH:MM:SS.mmmZ")
    if not _text(record["question"]):
        raise DecisionError("the question is empty")
    options = record["options"]
    if not isinstance(options, list) or not options or not all(_text(option) for option in options):
        raise DecisionError("options is a list of one or more texts")
    if len(set(options)) != len(options):
        raise DecisionError("an option is given twice")
    recommended = record["recommended"]
    if recommended is not None:
        if not isinstance(recommended, dict) or set(recommended) != {"option", "why"}:
            raise DecisionError("recommended is {option, why} or null")
        if recommended["option"] not in options:
            raise DecisionError(f"the recommended option {recommended['option']!r} is not one of the options")
        if not _text(recommended["why"]):
            raise DecisionError("the recommendation has no reason")
    if record["status"] == "open":
        for name in ("chosen", "decided_by", "rationale"):
            if record[name] is not None:
                raise DecisionError(f"{name} is null while the record is open")
    else:
        if not _text(record["chosen"]):
            raise DecisionError("a decided record has its chosen option")
        if record["decided_by"] not in DECIDERS:
            raise DecisionError(f"decided_by {record['decided_by']!r} is not one of {list(DECIDERS)}")
        if not _text(record["rationale"]):
            raise DecisionError("a decided record has its rationale")
    _check_links(record["links"])
    if record["due"] is not None and not (isinstance(record["due"], str) and PHASE.fullmatch(record["due"])):
        raise DecisionError(f"due {record['due']!r} is not vA.B or null")
    group = record["group"]
    if group is not None and not (isinstance(group, str) and GROUP_ID.fullmatch(group)):
        raise DecisionError(f"group {group!r} is not G-### or null")
    for name in ("supersedes", "superseded_by"):
        value = record[name]
        if value is not None and not (isinstance(value, str) and DECISION_ID.fullmatch(value)):
            raise DecisionError(f"{name} {value!r} is not D-### or null")
    if record["status"] == "superseded" and record["superseded_by"] is None:
        raise DecisionError("a superseded record names the record that supersedes it")
    if record["session_id"] is not None and not isinstance(record["session_id"], str):
        raise DecisionError("session_id is a text or null")


def _check_links(links: object) -> None:
    if not isinstance(links, list):
        raise DecisionError("links is a list")
    for link in links:
        if not isinstance(link, dict) or set(link) != {"kind", "ref"}:
            raise DecisionError(f"a link is {{kind, ref}}: {link!r}")
        kind, ref = link["kind"], link["ref"]
        if kind not in LINK_KINDS:
            raise DecisionError(f"the link kind {kind!r} is not one of {list(LINK_KINDS)}")
        if not _text(ref):
            raise DecisionError(f"the {kind} link has no ref")
        if kind == "phase" and not PHASE.fullmatch(ref):
            raise DecisionError(f"the phase link {ref!r} is not vA.B")
        if kind == "commit" and not COMMIT.fullmatch(ref):
            raise DecisionError(f"the commit link {ref!r} is not a short sha")
        if kind == "document" and not inside_project(ref):
            raise DecisionError(f"the document link {ref!r} is not a path inside the project")


def inside_project(ref: str) -> bool:
    """A path from the project's root that stays in it: relative, `/`-separated, with no `..` segment."""
    if ref.startswith("/") or "\\" in ref or DRIVE.match(ref):
        return False
    return ".." not in PurePosixPath(ref).parts


def link(text: str) -> dict:
    """A link from the command's `kind:ref`."""
    kind, sep, ref = text.partition(":")
    if not sep:
        raise DecisionError(f"a link is kind:ref, not {text!r}")
    return {"kind": kind, "ref": ref}


def new_record(
    decision: str,
    event: str,
    ts: str,
    question: str,
    options: Iterable[str],
    *,
    recommended: dict | None = None,
    chosen: str | None = None,
    decided_by: str | None = None,
    rationale: str | None = None,
    links: Iterable[dict] = (),
    due: str | None = None,
    group: str | None = None,
    supersedes: str | None = None,
    session_id: str | None = None,
) -> dict:
    """A whole record in the contract's field order, checked before it is returned."""
    record = {
        "id": decision,
        "event": event,
        "ts": ts,
        "question": question,
        "options": list(options),
        "recommended": recommended,
        "chosen": chosen,
        "decided_by": decided_by,
        "rationale": rationale,
        "links": list(links),
        "due": due,
        "group": group,
        "status": EVENTS.get(event, event),
        "supersedes": supersedes,
        "superseded_by": None,
        "session_id": session_id,
    }
    check(record)
    return record


@dataclass(frozen=True)
class Skipped:
    """A line of the file that was not read: its number (from 1) and why."""

    line: int
    reason: str


@dataclass
class State:
    """What the file holds: each decision's lines in order, the lines skipped, and the highest id seen."""

    history: dict[str, list[dict]] = field(default_factory=dict)
    skipped: list[Skipped] = field(default_factory=list)
    highest: int = 0

    @property
    def records(self) -> list[dict]:
        """Each decision's current state, its last line, in id order."""
        return [lines[-1] for _, lines in sorted(self.history.items(), key=lambda item: int(item[0][2:]))]

    def get(self, decision: str) -> dict | None:
        lines = self.history.get(decision)
        return lines[-1] if lines else None

    def decided_ts(self, decision: str) -> str | None:
        """When the decision was decided: the `ts` of its `decided` line."""
        for line in self.history.get(decision, []):
            if line["event"] == "decided":
                return line["ts"]
        return None

    def next_id(self) -> str:
        return f"D-{self.highest + 1:03d}"

    def due(self, phase: str) -> list[dict]:
        """The open decisions due at `phase` or before it."""
        limit = phase_key(phase)
        return [
            record
            for record in self.records
            if record["status"] == "open" and record["due"] is not None and phase_key(record["due"]) <= limit
        ]


def parse(data: bytes) -> State:
    """Read the file's bytes: a line that does not parse, breaks the contract or is too long is skipped."""
    state = State()
    for number, raw in enumerate(data.split(b"\n"), start=1):
        if not raw.strip():
            continue
        for match in ID_IN_LINE.finditer(raw):
            state.highest = max(state.highest, int(match.group(1)))
        if len(raw) > LINE_LIMIT:
            state.skipped.append(Skipped(number, f"longer than {LINE_LIMIT} bytes"))
            continue
        try:
            record = json.loads(raw)
            check(record)
        except (UnicodeDecodeError, json.JSONDecodeError, DecisionError) as error:
            state.skipped.append(Skipped(number, str(error)))
            continue
        state.history.setdefault(record["id"], []).append(record)
    return state


class DecisionLog:
    """The log of one project: its two files, written only here, and the clock its changes take."""

    def __init__(
        self,
        root: Path,
        log: str = LOG,
        document: str = DOCUMENT,
        now: Callable[[], datetime] = utc_now,
    ) -> None:
        self.root = Path(root)
        self.log_name = Path(log).as_posix()
        self.document_name = Path(document).as_posix()
        self.log_path = self.root / log
        self.document_path = self.root / document
        self.now = now

    # ── reading ──────────────────────────────────────────────────────────────────────────────────────

    def state(self) -> State:
        try:
            data = self.log_path.read_bytes()
        except FileNotFoundError:
            data = b""
        return parse(data)

    def records(self) -> list[dict]:
        return self.state().records

    def due(self, phase: str) -> list[dict]:
        return self.state().due(phase)

    # ── the changes ──────────────────────────────────────────────────────────────────────────────────

    def open(
        self,
        question: str,
        options: list[str],
        recommended: dict | None = None,
        links: Iterable[dict] = (),
        due: str | None = None,
        group: str | None = None,
        session_id: str | None = None,
    ) -> dict:
        """Ask a question: a `requested` record, open until it is answered."""
        record = new_record(
            self.state().next_id(), "requested", timestamp(self.now()), question, options,
            recommended=recommended, links=links, due=due, group=group, session_id=session_id,
        )
        self._append([record])
        return record

    def answer(
        self,
        decision: str,
        chosen: str,
        rationale: str,
        decided_by: str = "owner",
        links: Iterable[dict] = (),
    ) -> dict:
        """Decide an open record. A record that is not open, or does not exist, is refused."""
        current = self.state().get(decision)
        if current is None:
            raise DecisionError(f"{decision} is not a record of the log")
        if current["status"] != "open":
            raise DecisionError(f"{decision} is {current['status']}, not open")
        record = {
            **current,
            "event": "decided",
            "status": "decided",
            "ts": timestamp(self.now()),
            "chosen": chosen,
            "rationale": rationale,
            "decided_by": decided_by,
            "links": [*current["links"], *links],
        }
        self._append([record])
        return record

    def record(
        self,
        question: str,
        options: list[str],
        chosen: str,
        rationale: str,
        decided_by: str = "owner",
        recommended: dict | None = None,
        links: Iterable[dict] = (),
        day: str | None = None,
        session_id: str | None = None,
    ) -> dict:
        """A decision made and decided at once; `day` dates one moved from the specification."""
        ts = day_timestamp(day) if day else timestamp(self.now())
        record = new_record(
            self.state().next_id(), "decided", ts, question, options, recommended=recommended, chosen=chosen,
            decided_by=decided_by, rationale=rationale, links=links, session_id=session_id,
        )
        self._append([record])
        return record

    def supersede(
        self,
        decision: str,
        chosen: str,
        rationale: str,
        question: str | None = None,
        options: list[str] | None = None,
        decided_by: str = "owner",
        links: Iterable[dict] = (),
        day: str | None = None,
    ) -> tuple[dict, dict]:
        """Replace a decided record by a new one: the new record, and the old one's `superseded` line."""
        state = self.state()
        old = state.get(decision)
        if old is None:
            raise DecisionError(f"{decision} is not a record of the log")
        if old["status"] != "decided":
            raise DecisionError(f"{decision} is {old['status']}; only a decided record is superseded")
        ts = day_timestamp(day) if day else timestamp(self.now())
        new_id = state.next_id()
        new = new_record(
            new_id, "decided", ts, question or old["question"], options or list(old["options"]),
            chosen=chosen, decided_by=decided_by, rationale=rationale, links=links, supersedes=decision,
        )
        ended = {**old, "event": "superseded", "status": "superseded", "ts": ts, "superseded_by": new_id}
        check(ended)
        self._append([new, ended])
        return new, ended

    # ── writing ──────────────────────────────────────────────────────────────────────────────────────

    def _append(self, records: list[dict]) -> None:
        """Append each record as one line, in one write each, then generate the document again."""
        lines = [json.dumps(record, ensure_ascii=False).encode() + b"\n" for record in records]
        for line in lines:
            if len(line) > LINE_LIMIT:
                raise DecisionError(f"the record is longer than {LINE_LIMIT} bytes")
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        descriptor = os.open(self.log_path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
        try:
            for line in lines:
                os.write(descriptor, line)
        finally:
            os.close(descriptor)
        self.generate()

    def generate(self) -> None:
        """Write `DECISIONS.md` again from the file, replacing it whole."""
        text = render(self.state(), self.log_name, self.document_name)
        self.document_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.document_path.with_name(f".{self.document_path.name}.tmp")
        temporary.write_text(text, encoding="utf-8")
        os.replace(temporary, self.document_path)
