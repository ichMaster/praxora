"""`specification/DECISIONS.md`, generated from the decision log (CONTRACTS.md §`.praxora/decisions.jsonl`).

Never edited by hand: its first line says so and names the file it comes from. The same records always give
the same bytes. Standard library only.
"""

from __future__ import annotations

import posixpath
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from tracking.decisions.log import State

NONE = "—"


def cell(text: object) -> str:
    """One table cell: a line break becomes a space and `|` is escaped, so the row stays one row."""
    value = " ".join(str(text).split())
    return value.replace("|", "\\|") or NONE


def links(record: dict, document: str) -> str:
    """The record's links; a document becomes a link relative to the generated document."""
    parts = []
    for item in record["links"]:
        if item["kind"] == "document":
            target = posixpath.relpath(item["ref"], posixpath.dirname(document) or ".")
            parts.append(f"[{posixpath.basename(item['ref'])}]({target})")
        else:
            parts.append(f"{item['kind']} {item['ref']}")
    return "; ".join(parts) if parts else NONE


def render(state: State, log: str, document: str) -> str:
    """The whole document: Open by id, Decided newest first."""
    records = state.records
    open_records = [record for record in records if record["status"] == "open"]
    decided = [record for record in records if record["status"] != "open"]
    decided.sort(key=lambda record: (state.decided_ts(record["id"]) or record["ts"], int(record["id"][2:])))
    decided.reverse()

    lines = [
        f"_Generated from `{log}` by `tracking/decisions`; never edited by hand._",
        "",
        "# Decisions",
        "",
        f"Every decision of the project, one record each, from `{log}`.",
        "Open questions come first, by id; the decided ones follow, newest first.",
        "",
        "## Open",
        "",
    ]
    if open_records:
        lines += ["| Id | Question | Options | Recommended | Due | Links |", "|---|---|---|---|---|---|"]
        for record in open_records:
            recommended = record["recommended"]
            advice = f"{recommended['option']}: {recommended['why']}" if recommended else NONE
            lines.append(
                f"| {record['id']} | {cell(record['question'])} | {cell('; '.join(record['options']))} "
                f"| {cell(advice)} | {record['due'] or NONE} | {cell(links(record, document))} |"
            )
    else:
        lines.append("None.")
    lines += ["", "## Decided", ""]
    if decided:
        lines += [
            "| Id | Date | Question | Chosen | By | Rationale | Links |",
            "|---|---|---|---|---|---|---|",
        ]
        for record in decided:
            when = (state.decided_ts(record["id"]) or record["ts"])[:10]
            chosen = record["chosen"]
            if record["status"] == "superseded":
                chosen = f"{chosen}; superseded by {record['superseded_by']}"
            lines.append(
                f"| {record['id']} | {when} | {cell(record['question'])} | {cell(chosen)} "
                f"| {record['decided_by']} | {cell(record['rationale'])} | {cell(links(record, document))} |"
            )
    else:
        lines.append("None.")
    return "\n".join(lines) + "\n"
