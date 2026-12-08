"""Praxora's own settings: `GET` and `PUT /api/settings` over `~/.praxora/settings.json` (CONTRACTS.md
§Settings, §Files).

The settings hold the theme: `system` (follow the system's appearance), `light` or `dark`. A missing file, a
missing key or a value Praxora does not know reads as `system`; `PUT` refuses any other theme with
`bad_request`, and replaces the file whole through the access table's write function. Both routes work before
a project is open.

The file also keeps the projects whose own settings the owner trusts (`trusted_projects`, their roots; code
review v0.6 #1, D-067), written by the chat's `trust` message through `trust`; `PUT` keeps them, and the
routes never show them.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request

from app.server import limits
from app.server.access import Access
from app.server.errors import ApiError

THEMES = ("system", "light", "dark")
NOT_AN_OBJECT = 'The settings are a JSON object, such as {"theme": "system"}.'
DEFAULT_THEME = "system"

GET_ROUTE = "GET /api/settings"
PUT_ROUTE = "PUT /api/settings"


def settings_file(home: Path) -> Path:
    """Where the settings are kept: `~/.praxora/settings.json` of the home `home`."""
    return home / ".praxora" / "settings.json"


def load(path: Path) -> dict[str, Any]:
    """The JSON object in the file at `path`; an empty one when the file is missing or not an object."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def read(path: Path) -> dict[str, str]:
    """The settings in the file at `path`, each missing or unknown value taken as its default."""
    theme = load(path).get("theme")
    return {"theme": theme if theme in THEMES else DEFAULT_THEME}


def trusted(path: Path) -> list[str]:
    """The roots of the projects whose own settings the owner trusts, as the file at `path` keeps them."""
    roots = load(path).get("trusted_projects")
    return [root for root in roots if isinstance(root, str)] if isinstance(roots, list) else []


def file_text(theme: str, roots: list[str]) -> str:
    """The whole file: the theme, and the trusted projects when there are any."""
    data: dict[str, Any] = {"theme": theme}
    if roots:
        data["trusted_projects"] = roots
    return json.dumps(data, indent=2) + "\n"


def trust(access: Access, route: str, path: Path, root: str) -> None:
    """Add the project at `root` to the trusted projects, keeping the theme and the others; `route` writes."""
    roots = trusted(path)
    if root not in roots:
        access.write_text(route, path, file_text(read(path)["theme"], [*roots, root]))


def parse(body: Any) -> dict[str, str]:
    """The settings a `PUT` sends, or `bad_request`."""
    if not isinstance(body, dict):
        raise ApiError("bad_request", NOT_AN_OBJECT)
    if "theme" not in body:
        raise ApiError("bad_request", "The settings need a theme: system, light or dark.")
    if body["theme"] not in THEMES:
        raise ApiError("bad_request", "The theme is system, light or dark.")
    return {"theme": body["theme"]}


def add_routes(app: FastAPI, path: Path, access: Access) -> None:
    """Add the two settings routes to `app`, keeping the settings at `path`. The routes go on the
    application itself, where the access table's check sees them (`access.route_names`)."""

    @app.get("/api/settings")
    def get_settings() -> dict[str, str]:
        return read(path)

    @app.put("/api/settings")
    async def put_settings(request: Request) -> dict[str, str]:
        settings = parse(await limits.json_object(request, NOT_AN_OBJECT))
        access.write_text(PUT_ROUTE, path, file_text(settings["theme"], trusted(path)))
        return settings
