---
name: test-audit
description: Audit a phase's tests after its owner trial and before its review - check them against TESTING.md and the phase's test plan (every DoD item covered, every planned test present and passing, every contract pinned, no network, no real Agent SDK, no skipped or xfailed test, the page rules tested, suites in parallel worktrees) and write the Audit section of vA.B-testing.md with ranked findings, which review-and-fix-issues takes as input.
---

# Skill: Test Audit

Check, after a phase is built and tried, that its tests do what [TESTING.md](../../../specification/TESTING.md)
and the phase's plan say. Write the result as the **Audit** section of
`specification/implementation/vA.B-testing.md`. Each finding is ranked like a review finding;
`/review-and-fix-issues vA.B` copies the findings into its review and fixes the FIX NOW ones.

The audit reads and runs tests. It writes nothing but its own section: no test, no fix.

## Usage

```
/test-audit <phase>
```

- `/test-audit v0.4`: audit the tests of phase v0.4.

Under `/ship-phase` it runs after the owner's trial and before `/review-and-fix-issues`.

## Instructions

### Step 0: Read the inputs

1. **The phase:** normalize the argument to `vA.B`.
2. **The plan:** the Test plan section of `vA.B-testing.md`, and its Owner trial section.
   - A phase without a plan (v0.2 and earlier) is audited against ROADMAP.md §vA.B's DoD and Tests directly.
     Say so in the section.
3. **The phase's changes:**
   - the issues file `vA.B-issues.md`;
   - the commits whose subjects carry its `PRAX-###` ids, and the owner-trial fixes
     (`git log --oneline --grep "PRAX-0"` within the phase's range);
   - the files those commits touched, tests and code alike.
4. **The rules:** TESTING.md (principles, layers, fakes, fixtures, layout, page rules),
   [ARCHITECTURE.md](../../../specification/ARCHITECTURE.md) §Contracts, and
   [CONTRACTS.md](../../../specification/CONTRACTS.md) and [ACCESS.md](../../../specification/ACCESS.md) for
   the contracts the phase touched.

### Step 1: Run the checks

Record each check as ✓ or ✗ with its detail.

1. **Coverage.** Every DoD item and every Tests line of ROADMAP.md §vA.B has a plan row. A missing row is a
   finding, even if a test happens to exist.
2. **Planned tests exist and pass.**
   - Each automated row's test exists at its path and name: search for `def test_<name>` in the file.
   - Run the listed tests together: `uv run pytest <nodeid> <nodeid> …`. All must pass.
   - A test renamed or moved since the plan counts as present if it checks the same behaviour; update nothing
     in the plan, and note it.
3. **Contracts pinned.**
   - For each contract the phase added or changed (a diff in ARCHITECTURE.md §Contracts, CONTRACTS.md or
     ACCESS.md in its commits), a test in `tests/contract/` changed in the same commit and checks the new
     shape.
   - The access table test passes.
4. **No network.** Search the tests and fixtures for:
   - HTTP clients (`requests`, `httpx`, `urllib.request`, `aiohttp`) aimed anywhere but `127.0.0.1`,
     `localhost` or a `TestClient`;
   - sockets to other hosts;
   - `git clone`, `fetch` or `push` against a URL that is not a local path or rewritten by `insteadOf`;
   - Playwright navigation outside `app/web/` or the local server.

   The page fixture's request check must be in use.
5. **No real Agent SDK.**
   - No test imports `claude_agent_sdk` outside `tests/fakes/`.
   - The chat's tests construct the fake client.
   - No test reads `ANTHROPIC_*` variables or starts the `claude` CLI.
6. **No skipped or xfailed test.**
   - No `pytest.mark.skip`, `skipif`, `xfail`, `pytest.skip(` or `importorskip` in the tests.
   - `uv run pytest -rsx` reports 0 skipped and 0 xfailed.
7. **The page rules.** Once the page is served (v0.4 on), each rule of TESTING.md §How the page is tested
   that the phase touched has a page test: renders without error, clicks do what UX.md says, no data as
   HTML, no remote request.
8. **Isolation.**
   - No test writes outside `tmp_path` or uses a fixed port. Search for fixed port numbers, for
     `Path.home()` used outside the guard, and for absolute paths into the user's folders.
   - Two runs of `uv run pytest` at the same time, in two temporary worktrees of the current commit, both
     pass. Remove the worktrees afterwards.
9. **Owner checks.** Every owner row of the plan is `confirmed` or `waived` in the Owner trial section.
10. **Gates.** `uv run ruff check .` and `uv run pytest` are green.

### Step 2: Rank the findings

Each ✗ becomes a finding, ranked with the review's severities:

| Severity | Typical finding |
|---|---|
| 🔴 HIGH | a test reaching the network or a real SDK; a DoD item with no test and no owner check; a contract changed without its test; a failing test |
| 🟠 MEDIUM | a planned test missing; a skipped or xfailed test; a page rule untested; a fixed port or a write outside `tmp_path` |
| 🟡 LOW | a test misnamed or misplaced against TESTING.md; a fixture in the wrong `conftest.py`; a planned test moved without a note |

Each finding gets a recommendation:
- **FIX NOW** when it is small and inside the phase;
- **DEFER → {phase}** when a later phase owns it.

### Step 3: Write the Audit section

Write the **Audit** section of `vA.B-testing.md` in TESTING.md's structure: the checks table, then the findings
table. Never touch the other sections. Commit `docs: vA.B test audit`, with the running model's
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
- **The suite in parallel.** The two-worktree run is part of every audit; its worktrees are removed after it.
