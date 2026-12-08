"""The docks (UC-34): a panel opens beside the main one from the rail's menu or by dragging its icon onto an
edge, moves, closes and resizes within its limits, and shows its compact layout when it is narrow."""

from __future__ import annotations

import re

from playwright.sync_api import Locator, Page, expect

VIEW = {"width": 1440, "height": 900}
COMPACT = re.compile(r"\bpx-compact\b")


def rail_item(page: Page, label: str) -> Locator:
    return page.locator(".px-rail-item").filter(has=page.get_by_text(label, exact=True))


def host(page: Page, where: str) -> Locator:
    return page.locator(f"{where} .px-panel-host")


def drag(page: Page, handle: Locator, dx: float, dy: float) -> None:
    box = handle.bounding_box()
    x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    page.mouse.move(x, y)
    page.mouse.down()
    page.mouse.move(x + dx, y + dy, steps=6)
    page.mouse.up()


def size(page: Page, side: str) -> dict:
    return page.evaluate(
        "(side) => { const d = document.querySelector('.px-dock-' + side);"
        " const shown = side === 'bottom' ? d.offsetHeight : d.offsetWidth;"
        " return { state: PX.state.sizes[side], shown }; }",
        side,
    )


def test_a_panel_opens_on_the_right_from_the_rail_menu(open_page, page):
    page.set_viewport_size(VIEW)
    open_page("screen=chat&view=ended")
    rail_item(page, "Files").click(button="right")
    menu = page.locator('.px-dock-menu[role="menu"]')
    expect(menu.locator('[role="menuitem"]')).to_have_text(
        ["Open in the main area", "Open on the left", "Open on the right", "Open at the bottom"]
    )
    menu.locator('[data-place="right"]').click()
    expect(menu).to_have_count(0)
    expect(host(page, ".px-dock-right")).to_have_attribute("data-panel", "files")
    expect(host(page, ".px-dock-right")).to_have_class(COMPACT)
    # The main panel keeps working beside it.
    expect(host(page, ".px-main")).to_have_attribute("data-panel", "chat")
    expect(rail_item(page, "Files")).to_have_class(re.compile(r"\bis-docked\b"))
    # The menu then marks where the panel is and offers to close it.
    rail_item(page, "Files").click(button="right")
    expect(menu.locator('[data-place="right"]')).to_have_class(re.compile(r"\bis-here\b"))
    expect(menu.locator('[data-place="close"]')).to_have_text("Close this panel")
    page.keyboard.press("Escape")
    expect(menu).to_have_count(0)


def test_a_panel_dragged_to_the_bottom_docks_there(open_page, page):
    page.set_viewport_size(VIEW)
    open_page("screen=chat&view=ended")
    item = rail_item(page, "Terminal")
    box = item.bounding_box()
    page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    page.mouse.down()
    page.mouse.move(box["x"] + 300, box["y"] + 200, steps=6)
    zone = page.locator('.px-drop-zone[data-place="bottom"]')
    expect(zone).to_be_visible()
    expect(page.locator(".px-drop-zone")).to_have_count(4)
    target = zone.bounding_box()
    page.mouse.move(target["x"] + target["width"] / 2, target["y"] + target["height"] / 2, steps=6)
    # The place under the pointer is marked, and only that one.
    expect(zone).to_have_class(re.compile(r"\bis-hot\b"))
    expect(page.locator(".px-drop-zone.is-hot")).to_have_count(1)
    page.mouse.up()
    expect(page.locator(".px-drop")).to_have_count(0)
    expect(host(page, ".px-dock-bottom")).to_have_attribute("data-panel", "terminal")
    expect(host(page, ".px-main")).to_have_attribute("data-panel", "chat")


def test_a_dock_resizes_within_its_limits(open_page, page):
    page.set_viewport_size(VIEW)
    open_page("layout=right-chat")
    handle = page.locator(".px-resize-right")
    assert size(page, "right") == {"state": 460, "shown": 460}
    drag(page, handle, -100, 0)
    assert size(page, "right") == {"state": 560, "shown": 560}
    drag(page, handle, -600, 0)
    assert size(page, "right") == {"state": 720, "shown": 720}
    drag(page, handle, 600, 0)
    assert size(page, "right") == {"state": 260, "shown": 260}
    # The keyboard: the boundary is a separator the arrow keys move.
    handle.focus()
    page.keyboard.press("End")
    assert size(page, "right")["state"] == 720
    page.keyboard.press("Home")
    page.keyboard.press("ArrowLeft")
    assert size(page, "right") == {"state": 270, "shown": 270}
    expect(handle).to_have_attribute("aria-valuenow", "270")
    page.keyboard.press("ArrowRight")
    page.keyboard.press("ArrowRight")
    assert size(page, "right")["state"] == 260

    open_page("layout=bottom-term")
    handle = page.locator(".px-resize-bottom")
    assert size(page, "bottom")["state"] == 250
    drag(page, handle, 0, -600)
    assert size(page, "bottom") == {"state": 560, "shown": 560}
    drag(page, handle, 0, 500)
    assert size(page, "bottom") == {"state": 140, "shown": 140}


def test_a_narrow_dock_shows_the_compact_layout(open_page, page):
    page.set_viewport_size(VIEW)
    open_page("layout=right-chat")
    expect(host(page, ".px-dock-right")).to_have_class(COMPACT)
    main = host(page, ".px-main")
    expect(main).not_to_have_class(COMPACT)  # 1440 - 68 - 460 = 912 px
    # The right dock at its widest leaves the main area 652 px: the main panel turns compact.
    page.locator(".px-resize-right").focus()
    page.keyboard.press("End")
    expect(main).to_have_class(COMPACT)
    # A narrow window makes the main area compact; the bottom dock keeps its full layout, as the handoff
    # draws it under a narrow main area (10-docked-03).
    open_page("layout=bottom-term")
    expect(host(page, ".px-main")).not_to_have_class(COMPACT)
    page.set_viewport_size({"width": 800, "height": 900})
    expect(host(page, ".px-main")).to_have_class(COMPACT)
    expect(host(page, ".px-dock-bottom")).not_to_have_class(COMPACT)


def test_the_dock_header_moves_or_closes_the_panel(open_page, page):
    page.set_viewport_size(VIEW)
    open_page("layout=right-chat")
    page.get_by_role("button", name="Move Chat on the left").click()
    expect(host(page, ".px-dock-left")).to_have_attribute("data-panel", "chat")
    expect(page.locator(".px-dock-right")).to_have_count(0)
    page.get_by_role("button", name="Move Chat at the bottom").click()
    expect(host(page, ".px-dock-bottom")).to_have_attribute("data-panel", "chat")
    expect(page.locator(".px-dock-left")).to_have_count(0)
    page.get_by_role("button", name="Open Chat in the main area").click()
    expect(host(page, ".px-main")).to_have_attribute("data-panel", "chat")
    expect(page.locator(".px-dock")).to_have_count(0)

    open_page("layout=right-chat")
    page.get_by_role("button", name="Close Chat").click()
    expect(page.locator(".px-dock")).to_have_count(0)
    expect(page.locator('.px-panel-host[data-panel="chat"]')).to_have_count(0)
    expect(host(page, ".px-main")).to_have_attribute("data-panel", "files")


def test_a_taken_place_closes_the_panel_there(open_page, page):
    page.set_viewport_size(VIEW)
    open_page("layout=right-chat")
    rail_item(page, "Terminal").click(button="right")
    page.locator('.px-dock-menu [data-place="right"]').click()
    expect(host(page, ".px-dock-right")).to_have_attribute("data-panel", "terminal")
    expect(page.locator('.px-panel-host[data-panel="chat"]')).to_have_count(0)
    expect(rail_item(page, "Chat")).not_to_have_class(re.compile(r"\bis-docked\b"))
    expect(host(page, ".px-main")).to_have_attribute("data-panel", "files")


def test_the_main_panel_moved_to_a_dock_is_replaced(open_page, page):
    page.set_viewport_size(VIEW)
    open_page("screen=chat&view=ended")
    rail_item(page, "Chat").click(button="right")
    page.locator('.px-dock-menu [data-place="left"]').click()
    expect(host(page, ".px-dock-left")).to_have_attribute("data-panel", "chat")
    # The main area shows the next panel that is not docked.
    expect(host(page, ".px-main")).to_have_attribute("data-panel", "files")
    rail_item(page, "Files").click(button="right")
    page.locator('.px-dock-menu [data-place="right"]').click()
    expect(host(page, ".px-main")).to_have_attribute("data-panel", "commits")
