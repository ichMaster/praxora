---
name: ship-phase-fastest
description: Run /ship-phase the fastest way - the same delivery pipeline over the same selectors (vA.B, vA, vA.B-vA.D, comma-separated), with the preset .claude/pipeline/config.yaml gives this command in ship_phase_preset_commands passed as --preset, in place of the default preset a plain /ship-phase takes - no test plan, no check after the owner's trial, each fork running only its own files' tests and the gates once per batch. The owner's trial and the release still run. Use it for requests such as "ship vA.B as fast as possible", "ship vA.B the fastest way", "ship vA.B without any checks".
---

# Skill: Ship Phase, the fastest way

A wrapper over `ship-phase`: it runs `ship-phase` with the preset the configuration gives this command (the
fastest run: no test plan, no check after the owner's trial, and the issues built with the least testing in
each fork), in place of the default preset a plain `ship-phase` takes, and adds nothing else.

## Configuration

Read `.claude/pipeline/config.yaml` before anything else. This skill names no project value:

| Here | In the configuration |
|---|---|
| this command's preset | the entry of `ship_phase_preset_commands` named as this skill is (its `name` above): a preset of `ship_phase_presets` |

## Usage

```
/ship-phase-fastest <selector>[,<selector>…] [--parallel N | --sequential]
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
