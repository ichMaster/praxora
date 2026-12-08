"""Praxora's own settings: `GET` and `PUT /api/settings` over `~/.praxora/settings.json` (CONTRACTS.md
§Settings, §Files).

The settings hold the theme: `system` (follow the system's appearance), `light` or `dark`. A missing file, a
missing key or a value Praxora does not know reads as `system`; `PUT` refuses any other theme with
`bad_request`, and replaces the file whole through the access table's write function. Both routes work before
a project is open.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request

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


def read(path: Path) -> dict[str, str]:
    """The settings in the file at `path`, each missing or unknown value taken as its default."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    theme = data.get("theme") if isinstance(data, dict) else None
    return {"theme": theme if theme in THEMES else DEFAULT_THEME}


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
        try:
            body = json.loads(await request.body())
        except ValueError as error:
            raise ApiError("bad_request", NOT_AN_OBJECT) from error
        settings = parse(body)
        access.write_text(PUT_ROUTE, path, json.dumps(settings, indent=2) + "\n")
        return settings
