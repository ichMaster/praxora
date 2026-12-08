"""Praxora's configuration, `~/.praxora/config.toml` (app/server/config.py; CONTRACTS.md §Files).

Plan rows 56 and 57 of specification/implementation/v0.5-testing.md.
"""

from __future__ import annotations

import pytest
from starlette.testclient import TestClient

from app.server import config
from app.server.app import create_app
from tests.conftest import TEST_PORT, TEST_TOKEN


def write_config(home, text: str):
    path = config.config_file(home)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def test_a_missing_config_gives_the_default_projects_folder(isolated_home):
    assert not config.config_file(isolated_home).exists()
    assert config.projects_dir(isolated_home) == isolated_home / "praxora-projects"
    write_config(isolated_home, '# the owner wrote nothing yet\n[environments.dev]\nport = 8701\n')
    assert config.projects_dir(isolated_home) == isolated_home / "praxora-projects"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ('projects_dir = "~/work/projects"\n', "work/projects"),
        ('projects_dir = "~"\n', ""),
        ('projects_dir = "code"\n', "code"),
        ('projects_dir = "  ~/spaced  "\n', "spaced"),
    ],
)
def test_the_tilde_is_the_home_praxora_runs_with(isolated_home, text, expected):
    write_config(isolated_home, text)
    assert config.projects_dir(isolated_home) == isolated_home / expected


def test_an_absolute_projects_folder_is_kept(isolated_home, tmp_path):
    write_config(isolated_home, f'projects_dir = "{tmp_path / "elsewhere"}"\n')
    assert config.projects_dir(isolated_home) == tmp_path / "elsewhere"


@pytest.mark.parametrize(
    "text",
    ['projects_dir = 7\n', 'projects_dir = ""\n', "projects_dir = [\n", "not toml at all", '\xff\xfe'],
    ids=["number", "empty", "broken", "prose", "bytes"],
)
def test_an_unreadable_value_takes_the_default(isolated_home, text):
    write_config(isolated_home, text)
    assert config.projects_dir(isolated_home) == isolated_home / "praxora-projects"


def test_the_server_takes_its_projects_folder_from_the_config(isolated_home, tmp_path):
    write_config(isolated_home, 'projects_dir = "~/configured"\n')
    app = create_app(token=TEST_TOKEN, port=TEST_PORT, home=isolated_home)
    assert app.state.launch.projects_dir == isolated_home / "configured"
    write_config(isolated_home, f'projects_dir = "{tmp_path / "elsewhere"}"\n')
    app = create_app(token=TEST_TOKEN, port=TEST_PORT, home=isolated_home)
    assert app.state.launch.projects_dir == tmp_path / "elsewhere"


def test_the_config_file_is_never_written(isolated_home, tmp_path, projects_dir, github_remote):
    root = projects_dir()
    path = write_config(isolated_home, f'# the owner\'s own file\nprojects_dir = "{root}"\n')
    before = (path.read_bytes(), path.stat().st_mtime_ns)
    app = create_app(token=TEST_TOKEN, port=TEST_PORT, home=isolated_home)
    launch = app.state.launch
    assert launch.projects_dir == root
    base = f"http://127.0.0.1:{TEST_PORT}"
    with TestClient(app, base_url=base, headers={"Authorization": f"Bearer {TEST_TOKEN}"}) as client:
        assert client.get("/api/projects").json()["projects_dir"] == str(root)
        assert client.post("/api/projects/clone", json={"url": github_remote.https}).status_code == 201
        assert client.put("/api/settings", json={"theme": "light"}).status_code == 200
        assert client.post("/api/projects/open", json={"name": "stoa"}).status_code == 200
        assert client.get("/api/project").status_code == 200
    assert (path.read_bytes(), path.stat().st_mtime_ns) == before
    # `anything` (the agent's tools, a shell) is the owner's to bound, not the server's (ACCESS.md §Writes)
    bounded = [route for route, entry in launch.access.table.items() if "**" not in entry.writes]
    assert "PUT /api/settings" in bounded and "WS /ws/chat" not in bounded
    for route in bounded:
        assert not launch.access.allows(route, path), route
