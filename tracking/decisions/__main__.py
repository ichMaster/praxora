"""The decision log's command: `python -m tracking.decisions <verb> …`.

CONTRACTS.md §`.praxora/decisions.jsonl` gives it.

The `decision` skill writes the log only through it. Exit codes: 0 done; 1 `due` found an open decision due at
the phase or before it; 2 a change refused, or the command used wrongly. A refused change writes nothing and
says why on stderr; a line of the file that is skipped is reported on stderr.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from tracking.decisions.log import DOCUMENT, LOG, DecisionError, DecisionLog, link

DONE, DUE, REFUSED = 0, 1, 2


def parser() -> argparse.ArgumentParser:
    command = argparse.ArgumentParser(prog="python -m tracking.decisions", description="The decision log.")
    command.add_argument("--root", default=".", help="the project's root (default: the current folder)")
    command.add_argument("--log", default=LOG, help=f"the log, from the root (default: {LOG})")
    command.add_argument("--document", default=DOCUMENT, help=f"the generated list (default: {DOCUMENT})")
    verbs = command.add_subparsers(dest="verb", required=True)

    def asked(verb: argparse.ArgumentParser, options_required: bool = True) -> None:
        verb.add_argument("--question", required=options_required, help="the question, one sentence")
        verb.add_argument(
            "--option", action="append", dest="options", required=options_required,
            help="an option; repeat it",
        )
        verb.add_argument("--recommend", help="the option recommended, one of --option")
        verb.add_argument("--why", help="the reason for the recommendation, one sentence")

    def linked(verb: argparse.ArgumentParser) -> None:
        verb.add_argument(
            "--link", action="append", default=[],
            help="kind:ref, the kind document, phase, issue or commit; repeat it",
        )

    def decided(verb: argparse.ArgumentParser) -> None:
        verb.add_argument("--chosen", required=True, help="the option chosen")
        verb.add_argument("--rationale", required=True, help="why, one or two sentences")
        verb.add_argument(
            "--by", default="owner", choices=["owner", "agent"], help="who decided (default: owner)"
        )

    opened = verbs.add_parser("open", help="ask a question: an open record")
    asked(opened)
    linked(opened)
    opened.add_argument("--due", help="the phase vA.B before whose issues it must be decided")
    opened.add_argument("--group", help="G-###, shared by the records asked together as one table")

    answer = verbs.add_parser("answer", help="decide an open record")
    answer.add_argument("id", help="D-###")
    decided(answer)
    linked(answer)

    recorded = verbs.add_parser("record", help="a decision made and decided at once")
    asked(recorded)
    decided(recorded)
    linked(recorded)
    recorded.add_argument("--date", help="YYYY-MM-DD, for a decision moved from the specification")

    superseded = verbs.add_parser("supersede", help="replace a decided record by a new one")
    superseded.add_argument("id", help="D-###, the decided record replaced")
    asked(superseded, options_required=False)
    decided(superseded)
    linked(superseded)
    superseded.add_argument("--date", help="YYYY-MM-DD, for a decision moved from the specification")

    listed = verbs.add_parser("list", help="each decision's current state")
    listed.add_argument("--status", choices=["open", "decided", "superseded"], help="only those")

    due = verbs.add_parser("due", help="the open decisions due at a phase or before it; exit 1 if any")
    due.add_argument("phase", help="vA.B")
    return command


def recommendation(arguments: argparse.Namespace) -> dict | None:
    if arguments.recommend is None and arguments.why is None:
        return None
    if arguments.recommend is None or arguments.why is None:
        raise DecisionError("--recommend and --why go together")
    return {"option": arguments.recommend, "why": arguments.why}


def line(record: dict) -> str:
    """One decision in `list` and `due`: id, status, due phase, question."""
    return f"{record['id']}\t{record['status']}\t{record['due'] or '-'}\t{record['question']}"


def run(arguments: argparse.Namespace) -> int:
    log = DecisionLog(Path(arguments.root), arguments.log, arguments.document)
    state = log.state()
    for skipped in state.skipped:
        print(f"{arguments.log} line {skipped.line} skipped: {skipped.reason}", file=sys.stderr)
    links = [link(text) for text in getattr(arguments, "link", [])]
    if arguments.verb == "open":
        record = log.open(
            arguments.question, arguments.options, recommendation(arguments), links, arguments.due,
            arguments.group,
        )
        print(record["id"])
    elif arguments.verb == "answer":
        record = log.answer(arguments.id, arguments.chosen, arguments.rationale, arguments.by, links)
        print(record["id"])
    elif arguments.verb == "record":
        record = log.record(
            arguments.question, arguments.options, arguments.chosen, arguments.rationale, arguments.by,
            recommendation(arguments), links, arguments.date,
        )
        print(record["id"])
    elif arguments.verb == "supersede":
        if arguments.recommend or arguments.why:
            raise DecisionError("a superseding record carries no recommendation; record the choice")
        new, _ = log.supersede(
            arguments.id, arguments.chosen, arguments.rationale, arguments.question, arguments.options,
            arguments.by, links, arguments.date,
        )
        print(new["id"])
    elif arguments.verb == "list":
        for record in state.records:
            if arguments.status is None or record["status"] == arguments.status:
                print(line(record))
    elif arguments.verb == "due":
        records = state.due(arguments.phase)
        for record in records:
            print(line(record))
        return DUE if records else DONE
    return DONE


def main(argv: list[str] | None = None) -> int:
    arguments = parser().parse_args(argv)
    try:
        return run(arguments)
    except DecisionError as error:
        print(f"refused: {error}", file=sys.stderr)
        return REFUSED


if __name__ == "__main__":
    sys.exit(main())
