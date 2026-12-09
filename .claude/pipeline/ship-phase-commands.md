# The /ship-phase commands and what each one runs

`config.yaml` is the source: each command runs `ship-phase` with a preset of `ship_phase_presets`, and each
value the preset names replaces the same value of `ship_phase_steps` or `execute_issues`. This table is what
the presets give as of D-084 (2026-12-09). When a preset, a command or a step changes in `config.yaml`, update
this table in the same commit.

| # | Step (its key in `config.yaml`) | `/ship-phase` | `/ship-phase-full-check` | `/ship-phase-fastest` |
|---|---|---|---|---|
| | The preset | `review_only_the_built_phase` (`ship_phase_default_preset`) | `all_checks_thorough` | `skip_all_checks_and_run_issues_fastest` |
| 1 | Test plan before the issues (`test_plan_before_issues`) | yes | yes | no |
| 2 | The issues generated and uploaded to GitHub | yes | yes | yes |
| 3 | Building the issues: the tests in each fork (`tests_in_each_fork`) | the whole suite | the whole suite | only the tests of the files it changed |
| 4 | Building the issues: every gate on the merged result (`gates_on_merged_result`) | after each issue | after each issue | once per batch |
| 5 | The owner's trial of the build | yes | yes | yes |
| 6 | Test audit (`test_audit_after_owner_trial`) | no | yes, with the suite twice in parallel | no |
| 7 | The plugins' checks: Agent SDK verifier, security scan (`plugin_checks_before_phase_review`) | no | yes | no |
| 8 | The phase's code review, fixing HIGH and MEDIUM (`phase_code_review_and_fixes`) | yes | yes | no |
| 9 | The tests after each fix of the review (`tests_for_each_fix`) | the tests of the files the fix changed; every gate once after the last fix | every gate after each fix | — |
| 10 | The whole version's review, in its last phase in the plan (`whole_version_code_review_and_fixes`) | no | yes | no |
| 11 | Every gate, the whole suite, on the commit to be released (`all_gates_before_release`) | yes | yes | yes |
| 12 | The release | yes | yes | yes |

## Notes

1. In all three, at most 3 forks run at once (`max_parallel_forks`), and an issue gets at most 2 attempts
   (`max_attempts_per_issue`).
2. A LOW finding is never fixed, in any review: it is ranked and recorded with its home (D-068).
3. The phase's review reads the whole files the phase changed and checks them against the specification.
4. The whole version's review of `/ship-phase-full-check` reviews every phase of the version built so far as
   one whole, and takes the findings earlier reviews left open.
5. Two presets have no command of their own; run them as `/ship-phase vA.B --preset <name>`:
   1. `skip_whole_version_review`: the configuration's own values without the version's review: the test
      audit and the phase's review run; the plugins' checks are off in the configuration.
   2. `skip_checks_after_owner_trial`: as `/ship-phase`, without the phase's review; every gate still runs
      before the release.

## Changing a command

1. **What a command runs:** change its preset in `ship_phase_presets`.
2. **What a plain `/ship-phase` runs:** `ship_phase_default_preset` names its preset.
3. **A new command:** a skill `.claude/skills/ship-phase-<name>/SKILL.md` like the two that exist, and its entry
   in `ship_phase_preset_commands`; `tests/contract/test_pipeline_config.py` checks the two agree.
