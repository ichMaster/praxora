"""The pipeline configuration and the skills that read it (CONTRACTS.md §Pipeline configuration).

`.claude/pipeline/config.yaml` holds every project-specific name, branch, path and command the delivery skills
in `.claude/skills/` use, and `.claude/pipeline/guide.md` the project's rules for them. These tests pin the
file's shape and keep the skills free of the values it holds.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from tests.tracking.conftest import RunLog
from tracking.tracker import paths

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / ".claude" / "pipeline" / "config.yaml"
SKILLS = sorted((ROOT / ".claude" / "skills").glob("*/SKILL.md"))

# Every key a skill reads, by section.
KEYS = {
    "project": {"name", "default_branch", "guide"},
    "issues": {"prefix", "areas"},
    "spec": {
        "vision", "architecture", "roadmap", "contracts", "access", "ux", "testing", "design",
        "implementation", "frozen",
    },
    "gates": {"lint", "tests"},
    "commands": {"test_one", "tests_report"},
    "ship_phase_steps": {
        "test_plan_before_issues", "test_audit_after_owner_trial", "plugin_checks_before_phase_review",
        "phase_code_review_and_fixes", "whole_version_code_review_and_fixes", "all_gates_before_release",
    },
    "execute_issues": {
        "max_parallel_forks", "max_attempts_per_issue", "tests_in_each_fork", "gates_on_merged_result",
    },
    "release": {"version_file", "notes_file", "manifest", "lock", "installed"},
    "runs": {"dir", "emit", "run", "reconcile"},
    "decisions": {"log", "document", "command"},
}

# Each setting that trades a run's time against its thoroughness, and the skills that read it by its key.
STEPS = "ship_phase_steps"
SETTING_READERS = {
    f"{STEPS}.test_plan_before_issues": {"ship-phase", "test-plan", "generate-issues", "test-audit"},
    f"{STEPS}.test_audit_after_owner_trial": {"ship-phase", "test-audit", "review-and-fix-issues"},
    f"{STEPS}.test_audit_after_owner_trial.run_suite_twice_in_parallel": {"test-audit"},
    f"{STEPS}.plugin_checks_before_phase_review": {"ship-phase", "review-and-fix-issues"},
    f"{STEPS}.phase_code_review_and_fixes": {"ship-phase", "review-and-fix-issues"},
    f"{STEPS}.phase_code_review_and_fixes.fix_severities": {"review-and-fix-issues"},
    f"{STEPS}.phase_code_review_and_fixes.tests_for_each_fix": {"review-and-fix-issues"},
    f"{STEPS}.whole_version_code_review_and_fixes": {"ship-phase", "review-and-fix-issues"},
    f"{STEPS}.whole_version_code_review_and_fixes.fix_severities": {"review-and-fix-issues"},
    f"{STEPS}.whole_version_code_review_and_fixes.tests_for_each_fix": {"review-and-fix-issues"},
    f"{STEPS}.all_gates_before_release": {"ship-phase"},
    "execute_issues.max_parallel_forks": {"ship-phase", "execute-issues"},
    "execute_issues.max_attempts_per_issue": {"execute-issues"},
    "execute_issues.tests_in_each_fork": {"execute-issues"},
    "execute_issues.gates_on_merged_result": {"execute-issues"},
    # A preset changes the settings for one run; every skill that reads a setting takes the run's (D-078).
    "ship_phase_presets": {
        "ship-phase", "test-plan", "generate-issues", "execute-issues", "test-audit", "review-and-fix-issues",
    },
    # A plain /ship-phase takes the default preset; a wrapper command runs it with its own preset (D-082).
    "ship_phase_default_preset": {"ship-phase"},
    "ship_phase_preset_commands": {"ship-phase", "ship-phase-full-check", "ship-phase-fastest"},
}

# The sections a preset may change.
PRESET_SECTIONS = ("ship_phase_steps", "execute_issues")

# The keys a step of `ship_phase_steps`, or an entry of its plugins' checks, may have.
STEP_KEYS = {"enabled", "fix_severities", "tests_for_each_fix", "run_suite_twice_in_parallel"}

# The step whose entries are the plugins' checks, one per check.
PLUGIN_CHECKS = "plugin_checks_before_phase_review"

# The reviews whose `fix_severities` say what they fix, and whose `tests_for_each_fix` what each fix runs.
REVIEW_STEPS = ("phase_code_review_and_fixes", "whole_version_code_review_and_fixes")

# The steps that may use a skill of a plugin outside the repository (`optional_skills`, optional), and the
# skills that read each one.
OPTIONAL_STEPS = {"failure"}
OPTIONAL_READERS = {"failure": {"execute-issues", "owner-trial"}}

# A concrete phase or release number: phases are project values too, so a skill says `vA.B` and names the
# configuration key (code review v0.2 #4).
PHASE_NUMBER = re.compile(r"(?<![\w.])v\d+\.\d+(?:\.\d+)?\b")

# The guide's sections the skills send the reader to.
GUIDE_SECTIONS = {
    "Implement", "Writing a version", "Decompose", "Tests", "Test audit", "Security", "Review",
    "Owner trial", "Release", "Decisions",
}


def load() -> dict:
    return yaml.safe_load(CONFIG.read_text(encoding="utf-8"))


def test_the_configuration_has_every_key_the_skills_read():
    config = load()
    for section, keys in KEYS.items():
        assert isinstance(config.get(section), dict), f"{section} is missing"
        assert keys <= config[section].keys(), f"{section} lacks {sorted(keys - config[section].keys())}"
    assert config["sources"] and all(isinstance(path, str) for path in config["sources"])
    assert config["shared_files"] and all(isinstance(path, str) for path in config["shared_files"])
    assert all(isinstance(command, str) and command for command in config["gates"].values())


def check_settings(steps: dict, execute: dict, where: str) -> None:
    """The shapes of `ship_phase_steps` and `execute_issues`, as the configuration holds them or as a preset
    leaves them for a run."""
    for key in ("max_parallel_forks", "max_attempts_per_issue"):
        value = execute[key]
        assert isinstance(value, int) and not isinstance(value, bool) and value >= 1, f"{where}: {key}"
    tests = execute["tests_in_each_fork"]
    assert tests in ("all", "changed_files"), f"{where}: {tests}"
    assert execute["gates_on_merged_result"] in ("after_each_issue", "once_per_batch"), where
    steps = dict(steps)
    plugin_checks = steps.pop(PLUGIN_CHECKS)
    assert isinstance(plugin_checks, dict) and plugin_checks, f"{where}: one entry per plugin's check"
    entries = [(f"{PLUGIN_CHECKS}.{key}", value) for key, value in plugin_checks.items()]
    for step, setting in [*steps.items(), *entries]:
        assert isinstance(setting["enabled"], bool), f"{where}: {step}.enabled is {setting['enabled']!r}"
        # A step runs in every phase or in none: no first phase, no list of phases (D-073).
        assert set(setting) <= STEP_KEYS, f"{where}: {step} has {sorted(set(setting) - STEP_KEYS)}"
    for step in REVIEW_STEPS:
        fix = steps[step]["fix_severities"]
        assert isinstance(fix, list) and fix and set(fix) <= {"HIGH", "MEDIUM"}, (
            f"{where}: {step}.fix_severities is {fix!r}: LOW is never fixed (D-068)")
        assert len(fix) == len(set(fix)), f"{where}: {fix}"
        tests = steps[step]["tests_for_each_fix"]
        assert tests in ("all", "changed_files"), f"{where}: {step}.tests_for_each_fix is {tests!r}"
    assert isinstance(steps["test_audit_after_owner_trial"]["run_suite_twice_in_parallel"], bool), where


def apply_preset(base: dict, preset: dict, where: str = "") -> dict:
    """The settings of one run: each value the preset names replaces the same value of the base, and every
    other value keeps the base's. A preset names nothing the base lacks."""
    merged = dict(base)
    for key, value in preset.items():
        assert key in base, f"{where}{key} is not a setting of the configuration"
        if isinstance(value, dict):
            assert isinstance(base[key], dict), f"{where}{key} is not a section"
            merged[key] = apply_preset(base[key], value, f"{where}{key}.")
        else:
            assert not isinstance(base[key], dict), f"{where}{key} replaces a whole section"
            merged[key] = value
    return merged


def test_the_values_have_their_shapes():
    config = load()
    assert re.fullmatch(r"[A-Z][A-Z0-9]*", config["issues"]["prefix"])
    assert "ops" in config["issues"]["areas"], "the owner's steps need the ops area"
    check_settings(config["ship_phase_steps"], config["execute_issues"], "the configuration")
    assert "{test}" in config["commands"]["test_one"]
    # The skills run from the root of the project being built, and the owner tries that project's build: the
    # configuration names no trial project (D-075), and every release is the installed release.
    assert "trial" not in config, "the pipeline names no trial project"
    installed = config["release"]["installed"]
    assert set(installed) == {"name", "install"}, sorted(installed)
    assert "{version}" in installed["install"]
    optional = config.get("optional_skills") or {}
    assert isinstance(optional, dict), optional
    assert set(optional) <= OPTIONAL_STEPS, f"steps no skill reads: {sorted(set(optional) - OPTIONAL_STEPS)}"
    assert all(re.fullmatch(r"[\w-]+:[\w-]+", skill) for skill in optional.values()), optional
    decisions = config["decisions"]
    assert decisions["log"].endswith(".jsonl") and decisions["document"].endswith(".md")
    module = decisions["command"].split()[-1]
    assert (ROOT / module.replace(".", "/") / "__main__.py").exists(), f"{module} is no command here"


def test_each_preset_changes_only_settings_the_configuration_has():
    """A preset (D-078) names only values of `ship_phase_steps` and `execute_issues` that exist, and the
    settings it leaves for a run keep every rule of the configuration's own."""
    config = load()
    presets = config["ship_phase_presets"]
    assert isinstance(presets, dict) and presets, "the owner's presets"
    for name, preset in presets.items():
        assert re.fullmatch(r"[a-z][a-z0-9]*(?:_[a-z0-9]+)+", name), f"{name}: a name that says what it does"
        assert isinstance(preset, dict) and preset, f"{name} changes nothing"
        other = sorted(set(preset) - set(PRESET_SECTIONS))
        assert not other, f"{name} changes {other}"
        run = {section: apply_preset(config[section], preset.get(section, {}), f"{name}: {section}.")
               for section in PRESET_SECTIONS}
        check_settings(run["ship_phase_steps"], run["execute_issues"], f"the preset {name}")


def test_the_default_preset_and_each_wrapper_command_name_a_preset():
    """A plain /ship-phase takes `ship_phase_default_preset`; each command of `ship_phase_preset_commands` is
    a skill of that name that runs ship-phase with its own preset, and every such skill is listed (D-082)."""
    config = load()
    presets = config["ship_phase_presets"]
    default = config["ship_phase_default_preset"]
    assert default is None or default in presets, f"the default preset {default!r} is no preset"
    commands = config["ship_phase_preset_commands"]
    assert isinstance(commands, dict) and commands, commands
    for command, preset in commands.items():
        assert preset in presets, f"{command} runs {preset!r}, which is no preset"
        skill = ROOT / ".claude" / "skills" / command / "SKILL.md"
        assert skill.is_file(), f"{command} has no skill"
        text = skill.read_text(encoding="utf-8")
        assert "`ship_phase_preset_commands`" in text and "Invoke it through the Skill tool" in text, command
        assert "`ship-phase`" in text, f"{command} does not run ship-phase"
    wrappers = {path.parent.name for path in SKILLS if path.parent.name.startswith("ship-phase-")}
    differ = sorted(wrappers ^ set(commands))
    assert not differ, f"wrapper skills and ship_phase_preset_commands differ: {differ}"


def test_a_preset_replaces_only_what_it_names():
    fix = ["HIGH", "MEDIUM"]
    base = {"review": {"enabled": True, "fix_severities": fix}, "audit": {"enabled": True}}
    run = apply_preset(base, {"review": {"enabled": False}})
    assert run == {"review": {"enabled": False, "fix_severities": fix}, "audit": {"enabled": True}}
    assert base["review"]["enabled"] is True, "the configuration's own values are untouched"
    wrong = ({"no_such_step": {"enabled": False}}, {"review": False}, {"review": {"enabled": {"x": 1}}})
    for preset in wrong:
        with pytest.raises(AssertionError):
            apply_preset(base, preset)


def test_every_path_the_configuration_names_exists():
    config = load()
    spec = dict(config["spec"])
    paths = [config["project"]["guide"], *spec.pop("frozen"), *spec.values(), *config["sources"]]
    paths += config["shared_files"]
    paths += [config["release"][key] for key in ("version_file", "notes_file", "manifest")]
    paths += [config["decisions"]["log"], config["decisions"]["document"]]
    missing = [path for path in paths if not (ROOT / path).exists()]
    assert not missing, f"the configuration names paths that do not exist: {missing}"


#: A command of the `runs` section: Python, through uv or not, running one module of the repository.
MODULE_COMMAND = re.compile(r"(?:uv run )?python3? -m ([a-z_]+(?:\.[a-z_]+)+)")


def module_argv(command: str) -> list[str]:
    """The configured command as this interpreter runs it: the same module, with no uv in between."""
    match = MODULE_COMMAND.fullmatch(command)
    assert match, f"{command!r} is not python -m <module>"
    return [sys.executable, "-m", match.group(1)]


def test_the_runs_section_names_the_folder_and_the_emit_command(runs_dir: Path):
    runs = load()["runs"]
    folder = Path(runs["dir"])
    assert not folder.is_absolute() and ".." not in folder.parts, folder
    for key in ("emit", "run", "reconcile"):
        module = MODULE_COMMAND.fullmatch(runs[key])
        assert module, f"runs.{key} is {runs[key]!r}"
        source = ROOT / (module.group(1).replace(".", "/") + ".py")
        assert source.exists() and '__name__ == "__main__"' in source.read_text(encoding="utf-8"), source

    def run(command: str, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run([*module_argv(command), *args], cwd=ROOT, capture_output=True, text=True,
                              timeout=30)

    assert run(runs["run"], "pending").stdout.strip() == "null"
    started = run(runs["run"], "start", "--command", "/ship-phase vA.B", "--plan", "v0.1", "--tests", "1")
    run_id = started.stdout.strip()
    assert started.returncode == 0 and (runs_dir / run_id / "events.jsonl").is_file(), started
    scope = "version=v0,phase=v0.1"
    for args in (["version.start", "--scope", "version=v0"], ["phase.start", "--scope", scope],
                 ["phase.end", "--scope", scope, "--data", "not JSON"], ["no.such.type"]):
        done = run(runs["emit"], *args, "--emitter", "skill:ship-phase")
        assert (done.returncode, done.stdout) == (0, ""), done
    assert run(runs["emit"], "phase.end").returncode == 0, "no emitter: refused, still 0"
    log = RunLog(runs_dir)
    log.run_id = run_id
    assert [event["type"] for event in log.events()] == ["run.start", "version.start", "phase.start"]
    assert run(runs["run"], "finish", "--phases", "0", "--issues", "0").returncode == 0
    assert json.loads(run(runs["run"], "pending").stdout) is None and not paths.current_pointer().exists()
    reconciled = run(runs["reconcile"], run_id)
    report = Path(reconciled.stdout.strip())
    assert reconciled.returncode == 0 and report == runs_dir / run_id / "reconcile.md", reconciled
    assert "**Result:**" in report.read_text(encoding="utf-8"), "the line ship-phase reports"
    assert run(runs["reconcile"], "run-20991231-235959").returncode == 0, "no such run: still 0"


def test_the_runs_folder_is_the_trackers(monkeypatch: pytest.MonkeyPatch):
    folder = load()["runs"]["dir"]
    assert Path(folder) == paths.RUNS_FOLDER, "the skills and the tracker name one folder"
    monkeypatch.delenv(paths.RUNS_DIR_ENV, raising=False)
    assert paths.runs_root() == paths.main_tree() / folder
    ignored = subprocess.run(["git", "check-ignore", "-q", f"{folder}/run-20260101-000000/events.jsonl"],
                             cwd=ROOT, capture_output=True)
    assert ignored.returncode == 0, f"{folder} is not gitignored"


def project_values(config: dict) -> list[tuple[str, str, bool]]:
    """(what, value, ignore case) for every value of the configuration that a skill must not name."""
    names = [
        ("project.name", config["project"]["name"]),
        ("issues.prefix", config["issues"]["prefix"]),
        ("release.installed.name", config["release"]["installed"]["name"]),
    ]
    owner = re.search(r"github\.com[/:]([\w.-]+)/", config["release"]["installed"]["install"])
    if owner:
        names.append(("the GitHub owner", owner.group(1)))
    exact = [
        ("project.default_branch", config["project"]["default_branch"]),
        ("project.guide", config["project"]["guide"]),
        ("release.lock", config["release"]["lock"]),
        ("runs.dir", config["runs"]["dir"]),
        ("runs.emit", config["runs"]["emit"]),
        ("runs.emit (module)", config["runs"]["emit"].split()[-1]),
        ("runs.run", config["runs"]["run"]),
        ("runs.run (module)", config["runs"]["run"].split()[-1]),
        ("runs.reconcile", config["runs"]["reconcile"]),
        ("runs.reconcile (module)", config["runs"]["reconcile"].split()[-1]),
        ("decisions.command", config["decisions"]["command"]),
        ("decisions.command (module)", config["decisions"]["command"].split()[-1]),
    ]
    for key in ("log", "document"):
        path = config["decisions"][key]
        exact += [(f"decisions.{key}", path), (f"decisions.{key} (file name)", Path(path).name)]
    spec = dict(config["spec"])
    for path in spec.pop("frozen"):
        exact.append(("spec.frozen", path))
    for key, path in spec.items():
        exact.append((f"spec.{key}", path))
        if not path.endswith("/"):
            exact.append((f"spec.{key} (file name)", Path(path).name))
    exact += [("sources", path) for path in config["sources"]]
    optional = config.get("optional_skills") or {}
    exact += [(f"optional_skills.{key}", skill) for key, skill in optional.items()]
    exact += [("shared_files", path) for path in config["shared_files"]]
    exact += [("ship_phase_presets", name) for name in config.get("ship_phase_presets") or {}]
    for key in ("version_file", "notes_file", "manifest"):
        exact.append((f"release.{key}", config["release"][key]))
    for group in ("gates", "commands"):
        for key, command in config[group].items():
            exact.append((f"{group}.{key}", command.split("{")[0].strip()))
    return [(what, value, True) for what, value in names] + [(what, value, False) for what, value in exact]


def pattern(value: str, ignore_case: bool) -> re.Pattern[str]:
    tail = "" if value.endswith("/") else r"(?![\w-])"
    return re.compile(rf"(?<![\w/.-]){re.escape(value)}{tail}", re.IGNORECASE if ignore_case else 0)


@pytest.mark.parametrize("skill", SKILLS, ids=lambda path: path.parent.name)
def test_no_skill_names_a_project_value(skill: Path):
    text = skill.read_text(encoding="utf-8")
    found = [
        f"{what} {value!r} on line {text[: match.start()].count(chr(10)) + 1}"
        for what, value, ignore_case in project_values(load())
        if (match := pattern(value, ignore_case).search(text))
    ]
    assert not found, f"{skill.parent.name} names project values: {found}"


@pytest.mark.parametrize("skill", SKILLS, ids=lambda path: path.parent.name)
def test_no_skill_names_a_phase_number(skill: Path):
    text = skill.read_text(encoding="utf-8")
    found = [
        f"{match.group()!r} on line {text[: match.start()].count(chr(10)) + 1}"
        for match in PHASE_NUMBER.finditer(text)
    ]
    assert not found, f"{skill.parent.name} names phase numbers: {found}"


@pytest.mark.parametrize("skill", SKILLS, ids=lambda path: path.parent.name)
def test_every_skill_reads_the_configuration(skill: Path):
    assert ".claude/pipeline/config.yaml" in skill.read_text(encoding="utf-8")


# A request in plain words is matched against the skills' descriptions, so each names the requests it owns
# (P9, docs/ANTHROPIC-ENGINEERING-SKILLS.md); a description may have at most 1024 characters.
REQUESTS = re.compile(r'Use it(, [^,]+,)? for requests such as "[^"]+"')


@pytest.mark.parametrize("skill", SKILLS, ids=lambda path: path.parent.name)
def test_every_skill_description_parses_and_names_the_requests_it_owns(skill: Path):
    text = skill.read_text(encoding="utf-8")
    assert text.startswith("---\n"), "the skill has no front matter"
    meta = yaml.safe_load(text.split("---\n", 2)[1])
    assert meta["name"] == skill.parent.name
    description = meta["description"]
    assert isinstance(description, str) and len(description) <= 1024, len(description)
    assert REQUESTS.search(description), description


def test_the_guide_has_every_section_the_skills_name():
    guide = (ROOT / load()["project"]["guide"]).read_text(encoding="utf-8")
    headings = set(re.findall(r"^## (.+)$", guide, re.MULTILINE))
    assert GUIDE_SECTIONS <= headings, f"the guide lacks {sorted(GUIDE_SECTIONS - headings)}"
    skills = "\n".join(path.read_text(encoding="utf-8") for path in SKILLS)
    unnamed = [section for section in GUIDE_SECTIONS if f"**{section}**" not in skills]
    assert not unnamed, f"no skill sends the reader to {unnamed}"


@pytest.mark.parametrize("step", sorted(OPTIONAL_STEPS))
def test_each_optional_step_is_read_by_its_skills(step: str):
    for name in OPTIONAL_READERS[step]:
        text = (ROOT / ".claude" / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
        assert f"optional_skills.{step}" in text, f"{name} does not read optional_skills.{step}"


@pytest.mark.parametrize("key", sorted(SETTING_READERS))
def test_each_setting_is_read_by_its_skills(key: str):
    section, *path = key.split(".")
    value = load()[section]
    for part in path:
        value = value[part]
    for name in SETTING_READERS[key]:
        text = (ROOT / ".claude" / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
        assert re.search(rf"`{re.escape(key)}(?:[.`])", text), f"{name} does not read {key}"


def test_each_plugin_check_is_named_in_the_guide_without_phases():
    """The guide's §Review says what each entry of the plugins' checks runs; a check that is on runs in every
    phase, so the guide gives it no phases (D-077). The skills read the entries, never a check's name."""
    config = load()
    guide = (ROOT / config["project"]["guide"]).read_text(encoding="utf-8")
    review = guide.split("\n## Review\n", 1)[1].split("\n## ", 1)[0]
    for entry in config["ship_phase_steps"][PLUGIN_CHECKS]:
        line = re.search(rf"^- `{entry}`: (.+(?:\n  .+)*)", review, re.MULTILINE)
        assert line, f"the guide's §Review does not name {entry}"
        assert not PHASE_NUMBER.search(line.group(1)), f"the guide gives {entry} phases: `enabled` decides"
    skills = "\n".join(path.read_text(encoding="utf-8") for path in SKILLS)
    named = [entry for entry in config["ship_phase_steps"][PLUGIN_CHECKS] if entry in skills]
    assert not named, f"a skill names a plugin's check of this project: {named}"


def test_the_pattern_finds_a_value_and_skips_a_longer_word():
    assert pattern("main", False).search("made from main at 1a2b")
    assert not pattern("main", False).search("the domain and remains")
    assert pattern("app/", False).search("read `app/` first")
    assert not pattern("app/", False).search("webapp/ is elsewhere")
    assert pattern("Stoa", True).search("a stoa trial")
    assert PHASE_NUMBER.search("runs from v0.3 on") and PHASE_NUMBER.search("tag v0.4.0.")
    assert not PHASE_NUMBER.search("phase vA.B, release A.B.0, uv0.3")
