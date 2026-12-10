---
name: release-version
description: Bump the project version (roadmap phase vA.B -> A.B.0, post-release fix -> A.B.C), update the version file, the build file and its lock, the release notes, the CLAUDE.md status line and the phase's roadmap Status, commit, create an annotated tag and push. From the configured release on, the tag is the owner's installed release; moving it is the owner's step. Files and commands come from .claude/pipeline/config.yaml. Use it for requests such as "release vA.B", "cut A.B.0", "make a patch release", "bump the version and tag it".
---

# Skill: Release Version

Bump the project version, update every version reference, write release notes, commit, tag and push. From
the release the configuration names on, the new tag is the owner's **installed release** (Step 7).

## Configuration

Read `.claude/pipeline/config.yaml` before anything else. This skill names no project file or command:

| Here | In the configuration |
|---|---|
| the version file | `release.version_file` |
| the release notes | `release.notes_file` |
| the build file, and its lock | `release.manifest`, whose project version is bumped; `release.lock`, run after it |
| the installed release | `release.installed`: its `name`, which every release becomes, and the `install` command with `{version}` |
| the roadmap, the execution reports | `spec.roadmap`; `vA.B-execution-report.md` in the folder `spec.implementation` |
| the bug logs | every `vA.B-bugs.md` in the folder `spec.implementation` |
| the branch releases are made on | `project.default_branch` |
| the decisions | the `decision` skill, over `decisions.log` |
| `{emit}` | `runs.emit`: the command that appends one event to the active run's log |

The guide (`project.guide`), section **Release**, has the project's own release notes; section **Decisions**,
which answers of the owner are records.

## Usage

```
/release-version <version> [changelog line 1; changelog line 2; ...]
```

- `/release-version A.B.0`: release phase vA.B and generate the changelog from the commits.
- `/release-version A.B.1 {fix one}; {fix two}`: a patch with given notes.

**Version scheme (`A.B.C`):** `A` = roadmap version (v0→0, v1→1, …), `B` = phase within it, `C` = a
post-release fix on that phase. Roadmap phase `vA.B` → release `A.B.0`, tag `vA.B.0`; a later fix on it bumps
`C` (`A.B.1`, …). Releases are cut per phase. A version beyond the roadmap is a decision the owner makes
explicitly.

**Never change the version without explicit user confirmation**; running this skill, or an orchestrator
that calls it, is that confirmation.

## Instructions

### Step 0: Parse arguments

1. The first argument is the target version. Accept `A.B.C` or `vA.B.C` and normalize to `A.B.C`.
2. The remaining arguments, split on `;`, become the changelog bullets.
3. Validate that the version matches `A.B.C` (digits only) and that `vA.B` is a real roadmap phase.

### Step 1: Verify prerequisites

1. **Branch:** note the current branch; releases are made on `project.default_branch`.
2. **Clean tree:** check `git status`. If it is dirty, ask whether to include the uncommitted changes.
3. **Current version:** read it from the version file, else the latest `v*` tag
   (`git describe --tags --abbrev=0`), else treat it as none.
4. **No downgrade:** refuse if the target is less than or equal to the current version (compare as the
   `A.B.C` tuple; phases release in roadmap order).
5. **Phase releases** (`A.B.0`): check the phase's execution report has no failed, blocked, remaining or
   `awaiting owner` issues. Its manual DoD checks must be confirmed by the owner. If they aren't, stop and say
   what is missing; the owner can waive it explicitly, and the waiver goes into the release notes. A waiver
   is also a record: `/decision record`, the check as the question, the owner's reason as the rationale,
   with a `phase` link; the log and its document go into the release commit (Step 4).

### Step 2: Generate the changelog (if not provided)

1. Collect the commits since the last tag (`git log --oneline <tag>..HEAD`), or all commits if there is no
   tag.
2. Summarize them as concise bullets: group related commits and reference the phase and the issue ids.
3. **Fixed bugs:** every open bug of the bug logs whose fix is among these commits gets a bullet with its id
   and title; in its block, set the release that fixes it to this version and its status to `fixed`.
4. **Format changes:** if a commit changed the format of a file the contracts document (`spec.contracts`)
   defines, add a bullet `Format change: <file>`, so that a return to the previous release knows it may not
   read that file.
5. Show the changelog to the user and ask for confirmation; under `/ship-phase` or
   `/harden-findings --release`, show it without asking.

### Step 3: Update the version files

Touch only files that exist, except the version file and the release notes, which are created if missing.

1. **The version file:** the bare version string, e.g. `A.B.C`.
2. **The build file:** its project version field. Then run the lock command, so the lock records the new
   project version; otherwise the next run rewrites the lock and dirties the tree.
3. **`README.md`:** update it only if it already carries a version string. Never add one.
4. **`CLAUDE.md`:** update the `Latest release:` line under **Project status**, e.g.
   `Latest release: vA.B.0 (phase vA.B — {phase title}).` For a phase release, also update the rest of that
   section, what is built and the next phase (`The next phase is vA.B+1.`), and the same sentences at the top
   of the roadmap's §Status.
5. **The roadmap:** for a phase release, set the phase's Status line and its row in the **Status** table:

   ```
   **Status:** ✅ completed — released `vA.B.0` on YYYY-MM-DD.
   | vA.B | {title} | ✅ completed | `vA.B.0` (YYYY-MM-DD) |
   ```

   For a patch, append it to that row's release cell (`+ vA.B.C`) and to the phase's Status line
   (`· patch vA.B.C`).
6. **The release notes:** prepend a block at the top (after any header) and keep the older entries unchanged:

   ```
   Version <version> (YYYY-MM-DD)
   ---------------------------
   - <changelog item 1>
   - <changelog item 2>
   ```

### Step 4: Commit

Stage only the version files that **exist**: the version file, the release notes, `README.md`, `CLAUDE.md`,
the roadmap, the build file and its lock file, the bug logs Step 2 changed, and the decision log and its
document when Step 1 recorded a waiver. `git add` is fatal on a pathspec that matches nothing:

```bash
for f in <the files above>; do
  if [ -e "$f" ]; then git add "$f"; fi
done
```

Use the `if` form, not `[ -e "$f" ] && git add "$f"`. The latter leaves the loop's exit status at 1 when the
last file is absent.

```bash
git commit -m "$(cat <<'EOF'
Release v<version>

<1-2 sentence summary of what this release includes>

Co-Authored-By: <the running model's trailer> <noreply@anthropic.com>
EOF
)"
```

### Step 5: Tag

```bash
git tag -a v<version> -m "<one-line summary of the release>"
```

Write `release.tagged` (§Events).

### Step 6: Push

If a remote exists, push the branch and then **only the tag just created**, never `--tags` or
`--follow-tags`:

```bash
git push
git push origin "v<version>"
```

Without a remote, say that the release is local only. With one, write `release.pushed` once the tag is
pushed.

### Events

While a run is active (`ship-phase` starts it), the release is two events in the run monitor's log (the
contracts document, `spec.contracts`, §The event log):

```
{emit} release.tagged --emitter skill:release-version --scope <scope> --status ok --data '{"tag": "v<version>"}'
{emit} release.pushed --emitter skill:release-version --scope <scope> --status ok \
  --data '{"tag": "v<version>", "remote": "<the remote>"}'
```

The scope is `version=vA,phase=vA.B` of the release `A.B.C`, with `step=release-version` when `ship-phase`
runs it as a step. The command always exits 0, and with no active run it writes nothing; whatever it prints, the step
goes on; but a line it prints after `refused: ` names an event it did not write and why:
correct that event and send it once more. Each argument is quoted, and a `'` inside the single-quoted JSON is written `'\''`.

### Step 7: The installed release

Every release, a patch included, is the new installed release (`release.installed.name`): the version the
owner uses for real work. Say so in the report. Moving the owner's
installed copy to the new tag is the owner's step; never run it yourself. Print `release.installed.install`
for the owner, with `{version}` filled in, and any note of the guide's **Release** section. When an earlier
release was already installed, print the same command with that release's version too, as the way back,
with the `Format change:` bullets of this release next to it. Without a `release.installed` entry there is no
installed release at all.

### Step 8: Report

```
Released v<version>
  Branch:    <branch>
  Commit:    <short hash>
  Tag:       v<version>
  Pushed:    yes / no (no remote)
  Installed: v<version> is the new {installed name} / none (no release.installed entry)
  Way back:  <the install command with the previous release's version> / none (the first release)
  Files updated:
    - the version file
    - the build file, its lock
    - the release notes
    - CLAUDE.md
    - the roadmap
```

## Important Rules

- **Never downgrade.** Refuse a target less than or equal to the current version.
- **Clean tree first.** If there are uncommitted changes, ask before proceeding.
- **Phase releases need a complete phase.** No failed, blocked, remaining or `awaiting owner` issues, and the
  manual DoD confirmed by the owner (or explicitly waived, and noted).
- **Annotated tags only** (`git tag -a`).
- **Version metadata only.** This skill touches the version file, the build file and its lock, the release
  notes, `README.md`, CLAUDE.md's status line, the phase's Status in the roadmap, the fixed bugs' status and,
  through `/decision`, a waiver's record; never application code.
- **Confirm the changelog** when it is auto-generated, except under `/ship-phase` or
  `/harden-findings --release`.
- **Plain-text release notes.**
- **Never install the release** for the owner.
