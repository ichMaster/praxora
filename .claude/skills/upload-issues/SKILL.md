---
name: upload-issues
description: Upload a phase issues file (vA.B-issues.md in the implementation folder) to GitHub one issue at a time, with the phase's labels (vA.B::phase, vA.B::size, vA.B::area) and dependency comments, then write and commit vA.B-github-report.md. The folder, the issue prefix and the areas come from .claude/pipeline/config.yaml. Use it for requests such as "upload the issues of vA.B", "create the GitHub issues for vA.B".
---

# Skill: Upload Phase Issues to GitHub

Upload the issues from one phase issues file to GitHub one at a time, with labels prefixed by the phase and
with dependency links. Then record the `{prefix}-###` → GitHub number mapping.

## Configuration

Read `.claude/pipeline/config.yaml` before anything else. This skill names no project, path or prefix:

| Here | In the configuration |
|---|---|
| `{prefix}` | `issues.prefix`: issue ids are `{prefix}-###` |
| `{impl}` | `spec.implementation`, the folder of the per-phase documents |
| the areas | the keys of `issues.areas`, each with what it covers |
| the roadmap | `spec.roadmap` |
| `{emit}` | `runs.emit`: the command that appends one event to the active run's log |

## Usage

```
/upload-issues <phase-issues-file>
```

Example: `/upload-issues @{impl}vA.B-issues.md`

If the file doesn't exist yet, run `/generate-issues vA.B` first.

## Instructions

### Step 0: Preconditions

1. `gh auth status`. If it isn't authenticated, tell the user to run `gh auth login` and stop.
2. `git remote -v`. If the repo has no GitHub remote, stop and tell the user to create one
   (`gh repo create`). Never create the remote yourself. There is no offline flow.

### Step 1: Read the issues file

Determine the phase `vA.B` from the filename or heading. The label prefix is `vA.B::`.

From the **Issues Summary Table**, parse each issue's ID, Title, Size, Area, Phase and Dependencies. Then
parse each `### {prefix}-###` section: Description, What needs to be done, Dependencies, Expected result,
Acceptance criteria.

### Step 2: Confirm with the user

Show the target repository, the number of issues, and the full list of labels. Ask for confirmation,
except under `/ship-phase`, whose plan, confirmed at its start, covers it.

### Step 3: Create labels (if missing)

Labels have the form `vA.B::{category}` or `vA.B::{category}:{value}`. The phase title for the `vA.B::phase`
description comes from its `### vA.B` heading in the roadmap.

```bash
gh label create "vA.B::phase"  --color "0E8A16" --description "Phase vA.B — {phase title}" 2>/dev/null || true
gh label create "vA.B::size:S" --color "28A745" --description "Small — one function or file" 2>/dev/null || true
gh label create "vA.B::size:M" --color "FFC107" --description "Medium — a feature across a few files" 2>/dev/null || true
gh label create "vA.B::size:L" --color "DC3545" --description "Large — a new component or a contract change" 2>/dev/null || true
# one per area used in this phase, from issues.areas, with what it covers as the description
gh label create "vA.B::area:{area}" --color "1D76DB" --description "{what the area covers}" 2>/dev/null || true
gh label create "vA.B::area:ops"    --color "D93F0B" --description "Owner performs: the trial or another owner step" 2>/dev/null || true
```

### Step 4: Create issues one by one

Create the issues **sequentially, one `gh issue create` per issue, never batched**, in summary-table order.
After each one, show the result and move straight on; don't wait for confirmation between issues.

1. **Skip duplicates.** If an issue whose title starts with `{prefix}-###:` already exists, skip it and record
   its existing number:
   `gh issue list --state all --search "{prefix}-### in:title" --json number,title`.
2. Build the body:

   ```markdown
   ## Description
   {description}

   ## What needs to be done
   {full content}

   ## Dependencies
   {dependency list, with #numbers of already-created issues}

   ## Expected result
   {expected result}

   ## Acceptance criteria
   {checklist, including any **Manual (owner):** items}

   ---
   **ID:** {prefix}-###
   **Size:** {S/M/L}
   **Phase:** {vA.B}
   **Area:** {area}
   ```

3. Create it:

   ```bash
   gh issue create \
     --title "{prefix}-###: {title}" \
     --label "vA.B::phase,vA.B::size:{S/M/L},vA.B::area:{area}" \
     --body "$(cat <<'BODY'
   {issue body}
   BODY
   )"
   ```

4. Record the mapping `{prefix}-###` → `#number` and report `Created {prefix}-### -> #{number}: {title}`.
   Write its `issue.uploaded` (§Events), and the same for an issue skipped as a duplicate, with its existing
   number.
5. For each dependency that is already created, comment:
   `gh issue comment {number} --body "Blocked by #{dep-number} ({prefix}-###)"`.

### Step 5: Write and commit the report

Write `{impl}vA.B-github-report.md`:

```markdown
# Phase vA.B — GitHub Issues Report

**Uploaded:** {date}
**Repository:** {repo URL}
**Total issues:** {count} ({created} created, {skipped} already existed)

## Issue Mapping

| ID | GitHub # | Title | Phase | Labels | URL |
|----|----------|-------|-------|--------|-----|
| {prefix}-001 | #5 | ... | vA.B | vA.B::phase, vA.B::size:S, vA.B::area:{area} | {url} |

## Labels Created

- vA.B::phase
- vA.B::size:S, vA.B::size:M, vA.B::size:L
- vA.B::area:{list}
```

Commit the issues file (if it isn't committed yet) together with the report as
`docs: upload vA.B issues to GitHub`, with the running model's `Co-Authored-By` trailer, and push.
`/execute-issues` needs a clean tree and reads this mapping.

### Events

While a run is active (`ship-phase` starts it), each issue, created or found, is one event in the run
monitor's log (the contracts document, `spec.contracts`, §The event log):

```
{emit} issue.uploaded --emitter skill:upload-issues \
  --scope version=vA,phase=vA.B,step=upload-issues,issue={prefix}-### --status ok \
  --data '{"issue": "{prefix}-###", "gh_number": N, "url": "<the issue's URL>"}'
```

The command always exits 0, and with no active run it writes nothing; whatever it prints, the step
goes on; but a line it prints after `refused: ` names an event it did not write and why:
correct that event and send it once more. Each argument is quoted, and a `'` inside the single-quoted JSON is written `'\''`.

### Step 6: Report to the user

Report the number of issues created and skipped, a link to the repository's issues page, and the report
path. Suggest `/execute-issues vA.B::phase`.

## Error Handling

- **`gh` unauthenticated:** tell the user to run `gh auth login`.
- **No remote:** tell the user to run `gh repo create`.
- **Issue with the same `{prefix}-###` already exists:** skip it and note it in the report.
- **Label creation fails:** continue; the labels may already exist.
- **Any other failure:** report what was created so far and what remains, and still write the report for
  the created issues.
