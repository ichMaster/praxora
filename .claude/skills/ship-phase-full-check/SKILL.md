---
name: ship-phase-full-check
description: Run /ship-phase with every check on - the same delivery pipeline over the same selectors (vA.B, vA, vA.B-vA.D, comma-separated), with the preset .claude/pipeline/config.yaml gives this command in ship_phase_preset_commands passed as --preset, in place of the default preset a plain /ship-phase takes. Use it after several phases shipped with the plain /ship-phase - the test audit, the plugins' checks, the phase's review and the whole version's review run, and the version's review covers every phase of the version shipped so far. Use it for requests such as "ship vA.B with the full checks", "ship vA.B with every review", "run the full pipeline with all checks on vA".
---

# Skill: Ship Phase with every check

A wrapper over `ship-phase`: it runs `ship-phase` with the preset the configuration gives this command (every
check on: the test plan, the test audit, the plugins' checks, the phase's review and the whole version's
review), in place of the default preset a plain `ship-phase` takes, and adds nothing else.

## Configuration

Read `.claude/pipeline/config.yaml` before anything else. This skill names no project value:

| Here | In the configuration |
|---|---|
| this command's preset | the entry of `ship_phase_preset_commands` named as this skill is (its `name` above): a preset of `ship_phase_presets` |

## Usage

```
/ship-phase-full-check <selector>[,<selector>…] [--parallel N | --sequential]
```

The selectors and the options are those of `ship-phase`: a phase (`vA.B`), a version (`vA`) or a range
(`vA.B-vA.D`), one or a comma-separated list. It takes no `--preset`: the preset is this command's.

## Instructions

1. **This command's preset.** Read the entry of `ship_phase_preset_commands` named as this skill is. If there
   is none, or it names no preset of `ship_phase_presets`, stop and say so; never fall back to the default
   preset or to another one.
2. **A `--preset` in the arguments** is refused: say that this command has its own preset, and that
   `ship-phase --preset <name>` names another.
3. **Run `ship-phase`.** Invoke it through the Skill tool with the arguments as typed, followed by
   `--preset <this command's preset>`, and follow it fully, as if the owner had typed that command. At its
   plan's confirmation it names the preset and the checks each phase runs. The run's `--command` is the
   command the owner typed here.

## Important Rules

- **A wrapper only.** It runs no step itself and changes no setting; `ship-phase` does the whole run, with its
  gates, its pauses for the owner and its releases.
- **The preset is the configuration's.** Never choose another one, and never take one from the arguments.
