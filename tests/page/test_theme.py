"""The theme (UC-35): the button on the project list and in the window, its menu, a choice that applies at
once and that the server keeps (`PUT /api/settings`), the page starting in the kept theme, and System
following the system's appearance."""

from __future__ import annotations

import json
import urllib.request

import pytest
from playwright.sync_api import Page, expect


def settings(live, theme: str | None = None) -> dict:
    """GET /api/settings, or PUT it with `theme` first."""
    body = None if theme is None else json.dumps({"theme": theme}).encode()
    headers = {**live.auth(), "Content-Type": "application/json"}
    req = urllib.request.Request(
        f"{live.url}/api/settings", data=body, headers=headers, method="GET" if theme is None else "PUT"
    )
    with urllib.request.urlopen(req, timeout=5) as res:
        return json.loads(res.read())


def shown(page: Page) -> str:
    return page.get_attribute("html", "data-theme")


def menu_items(page: Page) -> list[tuple[str, str]]:
    found = page.eval_on_selector_all(
        ".px-theme-menu [role=menuitemradio]", "els => els.map((e) => [e.dataset.theme, e.ariaChecked])"
    )
    return [tuple(x) for x in found]


def wait_for_kept(page: Page, live, theme: str) -> None:
    for _ in range(50):
        if settings(live) == {"theme": theme}:
            return
        page.wait_for_timeout(100)
    assert settings(live) == {"theme": theme}


def test_choosing_light_switches_the_page_and_keeps_it(open_page, page, live_server):
    page.emulate_media(color_scheme="dark")
    open_page("screen=chat&view=ended")
    assert shown(page) == "dark"
    page.locator(".px-header .px-theme-btn").click()
    assert menu_items(page) == [("system", "true"), ("light", "false"), ("dark", "false")]
    page.locator('.px-theme-menu [data-theme="light"]').click()
    # At once, before the server answers; the menu closes and the button says so.
    assert shown(page) == "light"
    expect(page.locator(".px-theme-menu")).to_have_count(0)
    expect(page.locator(".px-header .px-theme-btn")).to_have_attribute("aria-label", "Theme: Light")
    wait_for_kept(page, live_server, "light")
    kept = live_server.home / ".praxora" / "settings.json"
    assert json.loads(kept.read_text())["theme"] == "light"
    # The next launch's page (here: the page loaded again) opens in it.
    open_page("screen=chat&view=ended")
    assert shown(page) == "light"


def test_system_follows_the_systems_appearance(open_page, page, live_server):
    page.emulate_media(color_scheme="dark")
    open_page("screen=chat&view=ended")
    assert shown(page) == "dark"
    page.emulate_media(color_scheme="light")
    expect(page.locator("html")).to_have_attribute("data-theme", "light")
    page.emulate_media(color_scheme="dark")
    expect(page.locator("html")).to_have_attribute("data-theme", "dark")
    # Dark overrides the system's appearance until System is chosen again.
    page.locator(".px-header .px-theme-btn").click()
    page.locator('.px-theme-menu [data-theme="dark"]').click()
    page.emulate_media(color_scheme="light")
    page.wait_for_timeout(100)
    assert shown(page) == "dark"
    page.locator(".px-header .px-theme-btn").click()
    page.locator('.px-theme-menu [data-theme="system"]').click()
    assert shown(page) == "light"
    wait_for_kept(page, live_server, "system")


@pytest.mark.parametrize("query", ["screen=chat&view=ended", "screen=projects"])
def test_the_page_starts_in_the_kept_theme(open_page, page, live_server, query):
    assert settings(live_server, "light") == {"theme": "light"}
    page.emulate_media(color_scheme="dark")
    open_page(query)
    assert shown(page) == "light"
    page.locator(".px-header .px-theme-btn").click()
    assert menu_items(page) == [("system", "false"), ("light", "true"), ("dark", "false")]
    # A theme the query chose (the tests' and the design checks' sample states) stays as the query says.
    open_page(query + "&theme=dark")
    assert shown(page) == "dark"


@pytest.mark.parametrize("query", ["screen=projects", "screen=chat&view=ended"])
def test_the_theme_button_is_on_the_list_and_in_the_window(open_page, page, query):
    page.set_viewport_size({"width": 1440, "height": 900})
    open_page(query)
    button = page.locator(".px-header .px-theme-btn")
    expect(button).to_have_count(1)
    header = page.locator(".px-header").bounding_box()
    box = button.bounding_box()
    assert header["x"] + header["width"] - (box["x"] + box["width"]) < 16, "not at the right of the header"
    expect(button).to_have_attribute("aria-haspopup", "menu")
    expect(button).to_have_attribute("aria-expanded", "false")
    button.click()
    expect(button).to_have_attribute("aria-expanded", "true")
    menu = page.locator('.px-theme-menu[role="menu"]')
    expect(menu.locator("[role=menuitemradio]")).to_have_text(
        ["System Follows the system", "Light", "Dark"], use_inner_text=True
    )
    page.keyboard.press("Escape")
    expect(menu).to_have_count(0)
