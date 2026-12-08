"""Praxora's configuration, `~/.praxora/config.toml` (CONTRACTS.md §Files; ARCHITECTURE.md §Contracts).

The owner writes the file; Praxora reads it and never writes it. In v0.5 it holds `projects_dir`, the
projects folder: `~/praxora-projects` when the file, the key or a readable value is missing. `~` is expanded
to the home Praxora runs with, and a relative path is taken from that home. A file that does not parse takes
the defaults too: a typo in the owner's file never stops Praxora from starting.
"""

from __future__ import annotations

import tomllib
from pathlib import Path
from typing import Any

#: The projects folder when nothing configures it.
DEFAULT_PROJECTS_DIR = "~/praxora-projects"


def config_file(home: Path) -> Path:
    """Where the owner keeps Praxora's configuration: `~/.praxora/config.toml` of the home `home`."""
    return home / ".praxora" / "config.toml"


def read(home: Path) -> dict[str, Any]:
    """The configuration as the file holds it; `{}` when the file is missing or does not parse."""
    try:
        data = tomllib.loads(config_file(home).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def expand(value: str, home: Path) -> Path:
    """`value` with a leading `~` as `home`; a relative path is taken from `home`."""
    if value == "~":
        return home
    if value.startswith("~/"):
        return home / value[2:]
    path = Path(value)
    return path if path.is_absolute() else home / path


def projects_dir(home: Path) -> Path:
    """The projects folder: `projects_dir` of the configuration, or `~/praxora-projects`."""
    value = read(home).get("projects_dir")
    if not isinstance(value, str) or not value.strip() or "\x00" in value:
        value = DEFAULT_PROJECTS_DIR
    return expand(value.strip(), home)
