---
name: test-audit
description: Audit a phase's tests after its owner trial and before its review - check them against the project's testing strategy and the phase's test plan (every DoD item covered, every planned test present and passing, every contract pinned, no network, no real external service, no skipped or expected-failure test, the user-interface rules tested, the suite in parallel worktrees) and write the Audit section of the phase's testing document with ranked findings, which review-and-fix-issues takes as input. Paths and commands come from .claude/pipeline/config.yaml. Use it for requests such as "audit the tests of vA.B", "are the tests of vA.B complete", "check the tests before the review".
---

# Skill: Test Audit

Check, after a phase is built and tried, that its tests do what the testing strategy and the phase's plan
say. Write the result as the **Audit** section of the phase's testing document. Each finding is ranked like a
review finding; `/review-and-fix-issues vA.B` copies the findings into its review and fixes the FIX NOW ones.

The audit reads and runs tests. It writes nothing but its own section: no test, no fix.

## Configuration

Read `.claude/pipeline/config.yaml` before anything else. This skill names no project path or command:

| Here | In the configuration |
|---|---|
| the roadmap | `spec.roadmap` |
| the architecture, the contracts, the access table | `spec.architecture`, `spec.contracts`, `spec.access` |
| the testing strategy | `spec.testing` |
| the testing document, the issues file | `vA.B-testing.md`, `vA.B-issues.md` in the folder `spec.implementation` |
| the issue ids | `issues.prefix`, as `{prefix}-###` |
| the gates | every command in `gates` |
| some tests only | `commands.test_one` |
| the skipped and expected-failure tests | `commands.tests_report` |
| the phases audited, under `/ship-phase` | `ship_phase_steps.test_audit_after_owner_trial`: `enabled`: `true`, every phase; `false`, none |
| the two-worktree run of check 8 | `ship_phase_steps.test_audit_after_owner_trial.run_suite_twice_in_parallel` |
| the run's preset | `--preset <name>`, which `ship-phase` passes from its run: each value of `ship_phase_presets.<name>` replaces the same value of `ship_phase_steps` or `execute_issues` for this call, and the rest keep the configuration's; without it, the configuration's own |

The guide (`project.guide`), section **Test audit**, adds the project's own checks to Step 1.

## Usage

```
/test-audit <phase> [--preset <name>]
```

- `/test-audit vA.B`: audit the tests of phase vA.B.
- `--preset <name>`: read the settings with that preset of `ship_phase_presets` applied; `ship-phase` passes
  its run's.

Under `/ship-phase` it runs after the owner's trial and before `/review-and-fix-issues`.

## Instructions

### Step 0: Read the inputs

1. **The phase:** normalize the argument to `vA.B`.
2. **The plan:** the Test plan section of the testing document, and its Owner trial section.
   - A phase without a plan (its run turned `ship_phase_steps.test_plan_before_issues` off, in the
     configuration or by its preset, so the testing document has no Test plan section) is audited against the
     roadmap §vA.B's DoD and Tests directly. Say so in the section.
3. **The phase's changes:**
   - the issues file;
   - the commits whose subjects carry its `{prefix}-###` ids, and the owner-trial fixes
     (`git log --oneline --grep "{prefix}-"` within the phase's range);
   - the files those commits touched, tests and code alike.
4. **The rules:** the testing strategy (principles, layers, fakes, fixtures, layout, user-interface rules), the
   architecture's §Contracts, and the contracts document and the access table for the contracts the phase
   touched.

### Step 1: Run the checks

Record each check as ✓ or ✗ with its detail.

1. **Coverage.** Every DoD item and every Tests line of the roadmap §vA.B has a plan row. A missing row is a
   finding, even if a test happens to exist.
2. **Planned tests exist and pass.**
   - Each automated row's test exists at its path and name: search for its definition in the file.
   - Run the listed tests together with `commands.test_one`. All must pass.
   - A test renamed or moved since the plan counts as present if it checks the same behaviour; update nothing
     in the plan, and note it.
3. **Contracts pinned.** For each contract the phase added or changed (a diff in the architecture's
   §Contracts, the contracts document or the access table in its commits), a test changed in the same commit
   and checks the new shape.
4. **No network.** Search the tests and fixtures for:
   - HTTP clients aimed anywhere but `127.0.0.1`, `localhost` or an in-process test client;
   - sockets to other hosts;
   - `git clone`, `fetch` or `push` against a URL that is not a local path or rewritten by `insteadOf`;
   - browser navigation outside the project's own files or its local server.
5. **No real external service.** Every service the testing strategy fakes is faked in every test that uses it;
   no test reads a credential variable or starts a real session of it.
6. **No skipped or expected-failure test.**
   - No skip or expected-failure marker, and no skip call, in the tests.
   - `commands.tests_report` reports 0 skipped and 0 expected failures.
7. **The user-interface rules.** Each rule of the testing strategy for the user interface that the phase
   touched has a test.
8. **Isolation.**
   - No test writes outside its temporary folder or uses a fixed port. Search for fixed port numbers, for the
     home folder used outside the strategy's guard, and for absolute paths into the owner's folders.
   - Two runs of the `gates.tests` command at the same time, in two temporary worktrees of the current
     commit, both pass. Remove the worktrees afterwards. When `run_suite_twice_in_parallel` is `false`,
     this run is left out: the check records it as off in the configuration, and the first bullet alone
     decides it.
9. **Owner checks.** Every owner row of the plan is `confirmed` or `waived` in the Owner trial section.
10. **Gates.** Every command in `gates` is green.
11. **The project's checks:** each check of the guide's **Test audit** section.

### Step 2: Rank the findings

Each ✗ becomes a finding, ranked with the review's severities, by its impact on the project, never by the
size of its fix:

| Severity | Typical finding |
|---|---|
| 🔴 HIGH | a test reaching the network or a real external service; a DoD item with no test and no owner check; a contract changed without its test; a failing test |
| 🟠 MEDIUM | a planned test missing; a skipped or expected-failure test; a user-interface rule untested; a fixed port or a write outside the temporary folder |
| 🟡 LOW | a test misnamed or misplaced against the strategy; a fixture in the wrong fixture file; a planned test moved without a note |

Each finding gets a recommendation, by the review's fix rule:
- **FIX NOW** for a HIGH or MEDIUM finding inside the phase;
- **DEFER → {phase}** for every LOW finding, and for one a later phase owns.

### Step 3: Write the Audit section

Write the **Audit** section of the testing document in the strategy's structure: the checks table, then the
findings table. Never touch the other sections. Commit `docs: vA.B test audit`, with the running model's
`Co-Authored-By` trailer, and push.

### Step 4: Report

Report:
- the checks with ✗;
- the findings by severity;
- the final gate status.

Under `/ship-phase`, continue with `/review-and-fix-issues vA.B`, which takes the findings as input.

## Important Rules

- **Audit, don't fix.** The audit writes only its section; fixes go through `/review-and-fix-issues`.
- **Run, don't assume.** A test counts as present only when it is found and has passed in this audit's
  run.
- **Every ✗ is a finding,** ranked, with a recommendation.
- **The suite in parallel.** The two-worktree run is part of every audit unless
  `ship_phase_steps.test_audit_after_owner_trial.run_suite_twice_in_parallel` is `false`; its worktrees are
  removed after it.
