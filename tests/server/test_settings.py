"""The settings (app/server/settings.py) over the isolated home: `GET` and `PUT /api/settings`.

Plan rows 33, 34 and 55 of specification/implementation/v0.5-testing.md.
"""

from __future__ import annotations

import json
import os

import pytest
from starlette.testclient import TestClient

from app.server import settings
from app.server.app import create_app
from tests.conftest import TEST_PORT, TEST_TOKEN


def settings_path(home):
    return home / ".praxora" / "settings.json"


def test_a_missing_settings_file_is_system(server):
    assert not settings_path(server.home).exists()
    response = server.client.get("/api/settings")
    assert response.status_code == 200
    assert response.json() == {"theme": "system"}
    assert not settings_path(server.home).exists()


@pytest.mark.parametrize("text", ["", "not json", "[]", '{"theme": "purple"}', '{"theme": 3}', "{}"])
def test_an_unreadable_or_unknown_file_reads_as_system(server, text):
    path = settings_path(server.home)
    path.parent.mkdir(parents=True)
    path.write_text(text)
    assert server.client.get("/api/settings").json() == {"theme": "system"}


@pytest.mark.parametrize(
    "body",
    ['{"theme": "purple"}', '{"theme": "Light"}', '{"theme": null}', '{"theme": ["dark"]}', "{}", "[]",
     '"dark"', "not json", ""],
)
def test_an_unknown_theme_is_refused(server, body):
    path = settings_path(server.home)
    path.parent.mkdir(parents=True)
    path.write_text('{"theme": "dark"}\n')
    response = server.client.put("/api/settings", content=body, headers={"Content-Type": "application/json"})
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "bad_request"
    assert path.read_text() == '{"theme": "dark"}\n'


def test_a_chosen_theme_is_kept_for_the_next_launch(server, monkeypatch):
    replaced = []
    real_replace = os.replace

    def replace(source, target):
        replaced.append((os.fspath(source), os.fspath(target)))
        real_replace(source, target)

    monkeypatch.setattr(os, "replace", replace)
    response = server.client.put("/api/settings", json={"theme": "light"})
    assert response.status_code == 200
    assert response.json() == {"theme": "light"}

    path = settings_path(server.home)
    assert json.loads(path.read_text()) == {"theme": "light"}
    [(source, target)] = replaced
    assert os.path.realpath(target) == os.path.realpath(path)
    assert os.path.dirname(os.path.realpath(source)) == os.path.dirname(os.path.realpath(path))
    assert sorted(p.name for p in path.parent.iterdir()) == ["settings.json"]

    next_launch = create_app(token=TEST_TOKEN, port=TEST_PORT, home=server.home)
    with TestClient(next_launch, base_url=server.url, headers=server.auth()) as client:
        assert client.get("/api/settings").json() == {"theme": "light"}


@pytest.mark.parametrize("theme", settings.THEMES)
def test_each_theme_is_kept(server, theme):
    assert server.client.put("/api/settings", json={"theme": theme}).json() == {"theme": theme}
    assert server.client.get("/api/settings").json() == {"theme": theme}


def test_the_settings_never_go_into_a_project(server):
    server.client.put("/api/settings", json={"theme": "dark"})
    written = [p for p in server.home.rglob("*") if p.is_file()]
    assert written == [settings_path(server.home)]
    assert not server.projects_dir.exists()
