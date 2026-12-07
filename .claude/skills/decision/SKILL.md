---
name: decision
description: Open, answer, record, supersede, list and check the project's decisions in its append-only decision log, only through the log's command, which generates the decisions document again after each change. The orchestrating session runs it, standalone or at a step of a delivery skill; a fork never does. An answer also updates each place of the specification that names the decision's id. The log, the document and the command come from .claude/pipeline/config.yaml. Use it for requests such as "record this decision", "answer D-###", "what decisions are open", "which decisions are due before vA.B", "supersede D-###", "log that the owner chose X".
---

# Skill: Decision

Keep every decision of the project as one record of an append-only log, and the document generated from it.
Each change is one line appended by the log's command; this skill never writes the log or the document itself.
A question for the owner is an **open** record until it is answered; a decision made at once is a **decided**
record; a decision replaced by a later one is **superseded** and keeps its row, naming its successor.

## Configuration

Read `.claude/pipeline/config.yaml` before anything else. This skill names no project path or command:

| Here | In the configuration |
|---|---|
| the log | `decisions.log`: one line per change of a decision |
| the document | `decisions.document`: generated from the log, never edited by hand |
| `{command}` | `decisions.command`, run from the repository's root |
| the record and the command's verbs | `spec.contracts`, its section on the decision log |
| the specification | the `spec` paths: the places that name a decision's id; never `spec.frozen` |
| `{prefix}` | `issues.prefix`: an issue link is `issue:{prefix}-###` |

The guide (`project.guide`), section **Decisions**, says who decides what, and which steps of the delivery
skills are records.

## Usage

```
/decision open --question Q --option O [--option O…] [--recommend O --why W] [--due vA.B] [--group G-###] [--link kind:ref…]
/decision answer D-### --chosen O --rationale R [--by owner|agent] [--link kind:ref…]
/decision record --question Q --option O… --chosen O --rationale R [--by owner|agent] [--recommend O --why W] [--link kind:ref…] [--date YYYY-MM-DD]
/decision supersede D-### --chosen O --rationale R [--question Q] [--option O…] [--by owner|agent] [--link kind:ref…] [--date YYYY-MM-DD]
/decision list [--status open|decided|superseded]
/decision due vA.B
```

A request in plain words becomes one of these verbs: "the owner chose X" is `record`, "answer D-###" is
`answer`, "what is still open" is `list --status open`. A link is `kind:ref`, with the kind `document` (a path
from the root), `phase` (`vA.B`), `issue` (`{prefix}-###`) or `commit` (a short sha).

## Who runs it

- **Only the orchestrating session:** the session the owner talks to, standalone or at a step of a delivery
  skill. A fork never runs this skill and never writes the log or the document; a question a fork meets comes
  back to the orchestrator, which asks the owner and records the answer here.
- **A delivery skill** runs it at the steps the guide's **Decisions** section names, and commits the two files
  with its step (Step 4).

## Instructions

### Step 0: Read the state

1. Read the configuration and the guide's **Decisions** section.
2. Run `{command} list`. A line of the log that is skipped is reported on stderr: tell the owner its line number
   and reason. Never edit the log to repair it; a skipped line stays as it is.

### Step 1: Shape the change

- **open:** the question in one sentence; two or more options, as the owner would choose between them; a
  recommendation (`--recommend` with `--why`, the reason in one sentence) when the asker has one; `--due vA.B`,
  the phase before whose issues it must be decided, when a phase waits on it; `--group G-###`, the same for the
  records asked together as one table; links to what it concerns.
- **answer:** the option the owner chose, as one of the record's options or in their words; the rationale, one
  or two sentences in the owner's words; `--by owner`, unless the owner left the choice to the agent in so
  many words.
- **record:** a decision made and decided at once: an answer the owner gave in the conversation, an owner step
  agreed, a waived check, a held finding. `--date` only for a decision moved from the specification, with the
  date of the line that states it.
- **supersede:** only a decided record; the new choice and why; the question and the options stay the old
  record's unless given.
- **Never invent the owner's answer.** When the owner has not answered, the record stays open.

### Step 2: Run the command

Run `{command} <verb> …` from the repository's root, each option a separate, quoted argument.

| Exit | Meaning | Then |
|---|---|---|
| 0 | done | a change prints its id; `list` and `due` print one line per record: id, status, due, question |
| 1 | `due` found open records due at the phase or before it | report them; the step that asked waits until they are answered |
| 2 | refused, or used wrongly | the reason is on stderr after `refused: `, and nothing was written; fix the arguments, or ask |

Never write the log or the document by any other means.

### Step 3: An answer reaches the specification

After `answer` or `supersede`, search the `spec` paths, outside `spec.frozen` and the document, for the id
(`D-###`), and update each place to the result:
- an open question becomes a decided one, naming the choice and keeping the id;
- a place that names a superseded id names its successor.

### Step 4: Commit

- **At a step that makes a commit** (an issue, a review, a release): the log, the document and the places
  changed go into that commit.
- **Standalone, or at a step that makes no commit:** commit them at once, alone, as `docs(decisions): D-###
  {verb}: {the question, shortened}` with the running model's `Co-Authored-By` trailer, and push, so the tree
  is clean for the next step.

### Step 5: Report

Report the id and its status, or, for `list` and `due`, a numbered table `# | Id | Status | Due | Question`.
For an answer, name the places of the specification updated.

## Important Rules

- **Only through the command.** The log and the document are written by `{command}` and nothing else.
- **Only the orchestrating session.** A fork never runs this skill.
- **Append-only.** A record is never edited or deleted: it is answered or superseded. A bad line of the log is
  reported, never repaired.
- **The owner's answers are the owner's.** Never record an answer the owner did not give.
