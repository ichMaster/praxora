"""The project list on the server's data (UX.md UC-01, UC-02; PRAX-020): the repositories with their branches,
Open, Add from GitHub with its progress and errors, the empty and the missing folder, Loading and Error, the
hostile names, and the keyboard."""

from __future__ import annotations

import json
import shutil
import urllib.request

from playwright.sync_api import Page, expect

from tests import hostile
from tests.conftest import run_git

HOST = '.px-body-projects .px-panel-host[data-panel="projects"]'
NOT_GITHUB = (
    "That isn't a GitHub repository URL. Use https://github.com/owner/repository or "
    "git@github.com:owner/repository.git."
)

# Every control in the window, each marked with its place, and whether it can be reached and has a name.
CONTROLS = """
() => [...document.querySelectorAll(
    '#app button, #app input, #app select, #app textarea, #app a[href], #app [tabindex], #app [role=button]')]
  .filter((el) => !el.closest('.px-menu-catcher'))
  .map((el, i) => {
    el.dataset.pxControl = String(i);
    const label = (el.getAttribute('aria-label') || '').trim() || el.getAttribute('aria-labelledby')
      || (el.labels && [...el.labels].map((l) => l.textContent.trim()).join(' '))
      || (el.textContent || '').trim();
    return { i, cls: el.className, named: !!label, disabled: !!el.disabled, tabbable: el.tabIndex >= 0 };
  })
"""

# The elements that hostile text would make if the page put it into the DOM as HTML.
MADE = "() => document.querySelectorAll('#app img, #app svg, #app script, #app iframe, #app b').length"


def view(page: Page) -> str:
    return page.locator(HOST).get_attribute("data-view")


def rows(page: Page) -> list[tuple[str, str]]:
    return [
        (r.locator(".px-projects-name").inner_text(), r.locator(".px-projects-branch").inner_text().strip())
        for r in page.locator(".px-projects-row").all()
    ]


def get(live, path: str) -> dict:
    req = urllib.request.Request(live.url + path, headers=live.auth())
    with urllib.request.urlopen(req, timeout=5) as res:
        return json.loads(res.read())


# ── UC-01: the list and Open ─────────────────────────────────────────────────────────────────────────


def test_the_list_shows_each_repository_with_its_branch(open_page, page, live_server, projects_dir):
    projects_dir(
        repos=("stoa", "lumi", "kiln"), plain=("notes",), worktrees={"trial": "stoa"}, detached=("lumi",)
    )
    run_git(live_server.projects_dir / "kiln", "switch", "--quiet", "--create", "develop")
    loaded = open_page()
    assert not loaded.errors and not loaded.outside_requests
    # The window opens on the project list, every repository and worktree in it, each with its branch.
    expect(page.locator(HOST)).to_have_attribute("data-view", "list")
    assert rows(page) == [
        ("kiln", "develop"),
        ("lumi", "detached HEAD"),
        ("stoa", "main"),
        ("trial", "trial"),
    ]
    assert page.locator(".px-projects-count").inner_text() == "4"
    head = page.locator(".px-projects-head").inner_text()
    assert str(live_server.projects_dir) in head, "the folder is named"
    assert page.locator(".px-header").inner_text().split() == ["Praxora", "/", "Projects"]


def test_open_shows_the_project_window(open_page, page, live_server, projects_dir, browser):
    projects_dir(repos=("stoa", "kiln"))
    open_page()
    page.get_by_role("button", name="Open stoa").click()
    # The project window: its name and branch in the header, the rail, and Chat in the main area.
    expect(page.locator(".px-header-name")).to_have_text("stoa")
    expect(page.locator(".px-header-branch")).to_have_text("main")
    expect(page.locator('.px-main .px-panel-host[data-panel="chat"]')).to_have_count(1)
    expect(page.locator(".px-rail .px-rail-item")).to_have_count(10)
    assert get(live_server, "/api/project")["name"] == "stoa"
    # A browser opened with Copy browser link shows the same window: the server has the project open.
    other = browser.new_context().new_page()
    other.goto(live_server.link)
    expect(other.locator(".px-header-name")).to_have_text("stoa")
    expect(other.locator(".px-header-branch")).to_have_text("main")
    expect(other.locator('.px-main .px-panel-host[data-panel="chat"]')).to_have_count(1)
    other.context.close()


def test_the_window_of_a_project_shows_no_update_notice(open_page, page, live_server, projects_dir, browser):
    # Code review v0.5 #1: the window of a real project showed the sample page's "Project changed 5 files ·
    # 2 commits", which no server sends before change detection (v0.8).
    projects_dir(repos=("stoa",))
    open_page()
    page.get_by_role("button", name="Open stoa").click()
    expect(page.locator(".px-header-name")).to_have_text("stoa")
    expect(page.locator(".px-update-pill")).to_have_count(0)
    # Nor does a tab opened later on the open project.
    other = browser.new_context().new_page()
    other.goto(live_server.link)
    expect(other.locator(".px-header-name")).to_have_text("stoa")
    expect(other.locator(".px-update-pill")).to_have_count(0)
    other.context.close()


def test_an_empty_projects_folder_offers_add_from_github(open_page, page, live_server, projects_dir):
    projects_dir(repos=())
    open_page()
    expect(page.locator(HOST)).to_have_attribute("data-view", "empty")
    expect(page.locator(".px-projects-empty-title")).to_have_text(
        f"No repositories in {live_server.projects_dir} yet"
    )
    expect(page.get_by_label("Add from GitHub")).to_be_editable()
    expect(page.get_by_role("button", name="Clone")).to_be_enabled()
    assert page.locator(".px-projects-row").count() == 0


def test_a_missing_projects_folder_is_named(open_page, page, live_server):
    assert not live_server.projects_dir.exists()
    open_page()
    expect(page.locator(HOST)).to_have_attribute("data-view", "missing")
    expect(page.locator(".px-projects-empty-title")).to_have_text("The projects folder doesn't exist")
    expect(page.locator(".px-projects-path")).to_have_text(str(live_server.projects_dir))
    # Add from GitHub is kept: the first clone creates the folder.
    expect(page.get_by_label("Add from GitHub")).to_be_editable()
    expect(page.get_by_role("button", name="Clone")).to_be_enabled()


def test_opening_a_removed_project_says_why_and_reloads_the_list(open_page, page, live_server, projects_dir):
    projects_dir(repos=("stoa", "kiln"))
    open_page()
    assert [name for name, _ in rows(page)] == ["kiln", "stoa"]
    shutil.rmtree(live_server.projects_dir / "kiln")
    page.get_by_role("button", name="Open kiln").click()
    notice = page.locator(".px-projects-notice")
    expect(notice).to_have_text("kiln is not a project of the projects folder; it may have been removed.")
    # The list as it is now, and still the project list: nothing opened.
    expect(page.locator(".px-projects-row")).to_have_count(1)
    assert rows(page) == [("stoa", "main")]
    expect(page.locator(HOST)).to_have_attribute("data-view", "list")
    assert page.locator(".px-rail").count() == 0


# ── UC-02: Add from GitHub ───────────────────────────────────────────────────────────────────────────


def test_a_clone_shows_progress_then_the_new_project(
    open_page, page, live_server, projects_dir, github_remote
):
    projects_dir(repos=("stoa",))
    open_page()
    live_server.hold("POST /api/projects/clone")
    field = page.get_by_label("Add from GitHub")
    field.fill(github_remote.https)
    page.get_by_role("button", name="Clone").click()
    # git is cloning: the field and Clone are unavailable, and the list shows the repository being cloned.
    expect(page.locator(HOST)).to_have_attribute("data-view", "cloning")
    expect(page.locator(".px-projects-clone")).to_be_disabled()
    expect(page.locator(".px-projects-clone")).to_have_text("Cloning")
    expect(field).to_be_disabled()
    expect(field).to_have_value(github_remote.https)
    expect(page.locator(".px-projects-progress")).to_contain_text("Cloning into 'sample'…")
    first = page.locator(".px-projects-row").first
    expect(first.locator(".px-projects-name")).to_have_text("sample")
    expect(first.locator(".px-projects-cloning")).to_have_text("cloning…")
    expect(first.get_by_role("button", name="Open sample")).to_be_disabled()
    live_server.release("POST /api/projects/clone")
    # It ends: the new project in the list with its branch, and the field free again.
    expect(page.locator(HOST)).to_have_attribute("data-view", "list")
    expect(page.locator(".px-projects-row")).to_have_count(2)
    assert rows(page) == [("sample", "main"), ("stoa", "main")]
    expect(field).to_be_enabled()
    expect(field).to_have_value("")
    assert (live_server.projects_dir / "sample" / "src" / "app.py").is_file()


def test_a_clone_error_is_shown_next_to_the_field(open_page, page, live_server, projects_dir, github_remote):
    projects_dir(repos=("stoa",))
    taken = github_remote.add("stoa")
    open_page()
    field = page.get_by_label("Add from GitHub")
    block = page.locator(".px-projects-clone-block")

    def clone(url: str, view_: str) -> str:
        field.fill(url)
        page.get_by_role("button", name="Clone").click()
        expect(page.locator(HOST)).to_have_attribute("data-view", view_)
        expect(field).to_be_enabled()
        if view_ == "list":
            return ""
        expect(field).to_have_value(url)  # the field keeps the URL
        return block.locator(".px-projects-err").inner_text()

    # Not a GitHub URL: the server's words.
    assert clone("gitlab.com/hollis-dev/ember", "err-url").strip() == NOT_GITHUB
    # The folder exists: named, and left as it is.
    said = clone(taken, "err-exists").strip()
    target = live_server.projects_dir / "stoa"
    assert said == f"{target} already exists. Move or rename that folder to clone this repository."
    # git failed: git's own output, and no folder left behind.
    clone(github_remote.missing, "err-git")
    expect(block.locator(".px-projects-err-line")).to_have_text("git couldn't clone the repository:")
    output = block.locator(".px-projects-git").inner_text()
    assert "no-such-repository" in output
    assert not (live_server.projects_dir / "no-such-repository").exists()
    assert rows(page) == [("stoa", "main")]
    # The next clone starts afresh: the error goes.
    clone(github_remote.https, "list")
    expect(block.locator(".px-projects-err")).to_have_count(0)


# ── Loading and Error ────────────────────────────────────────────────────────────────────────────────


def test_the_list_shows_loading_until_the_server_answers(open_page, page, live_server, projects_dir):
    projects_dir(repos=("stoa",))
    live_server.hold("GET /api/projects")
    open_page(settle=False)
    expect(page.locator(HOST)).to_have_attribute("data-view", "loading")
    expect(page.locator(".px-loading-line")).to_have_text("Loading projects…")
    page.wait_for_timeout(300)
    assert view(page) == "loading"
    live_server.release("GET /api/projects")
    expect(page.locator(HOST)).to_have_attribute("data-view", "list")
    assert rows(page) == [("stoa", "main")]


def test_a_failed_list_shows_the_servers_reason(open_page, page, live_server, projects_dir):
    projects_dir(repos=("stoa",))
    reason = "PermissionError: [Errno 13] Permission denied: '/somewhere/projects'"
    live_server.fail("GET /api/projects", 500, "internal", reason)
    loaded = open_page()
    expect(page.locator(HOST)).to_have_attribute("data-view", "error")
    expect(page.locator(".px-error-title")).to_have_text("Couldn't load projects")
    expect(page.locator(".px-error-reason")).to_have_text(reason)
    # The theme button keeps working.
    page.locator(".px-header .px-theme-btn").click()
    page.locator('.px-theme-menu [data-theme="light"]').click()
    assert page.get_attribute("html", "data-theme") == "light"
    # Try again asks the server again.
    live_server.heal()
    page.get_by_role("button", name="Try again").click()
    expect(page.locator(HOST)).to_have_attribute("data-view", "list")
    assert rows(page) == [("stoa", "main")]
    assert not [e for e in loaded.errors if "500" not in e]


# ── hostile names and the keyboard ───────────────────────────────────────────────────────────────────


def test_hostile_project_names_are_shown_as_text(open_page, page, live_server, hostile_repo):
    dialogs: list[str] = []
    page.on("dialog", lambda d: (dialogs.append(d.message), d.dismiss()))
    loaded = open_page()
    assert rows(page) == [(hostile.NAME, hostile.BRANCH)]
    assert page.evaluate(MADE) == 0
    expect(page.get_by_role("button", name=f"Open {hostile.NAME}")).to_be_enabled()
    page.wait_for_timeout(200)
    assert dialogs == []
    assert not loaded.errors and not loaded.outside_requests


def test_every_control_is_reachable_and_named(design_state, page):
    every = ("list", "cloning", "err-url", "err-exists", "err-git", "empty", "missing", "loading", "error")
    for state in every:
        design_state.load(state, "screen=projects")
        controls = page.evaluate(CONTROLS)
        assert controls, state
        unnamed = [c["cls"] for c in controls if not c["named"]]
        assert not unnamed, (state, unnamed)
        # Tab reaches every control that is available; one unavailable while git clones stays out of the way.
        wanted = {c["i"] for c in controls if c["tabbable"] and not c["disabled"]}
        assert all(c["tabbable"] for c in controls), (state, controls)
        page.evaluate("() => document.activeElement && document.activeElement.blur()")
        reached = set()
        for _ in range(len(controls) + 3):
            page.keyboard.press("Tab")
            got = page.evaluate("() => document.activeElement && document.activeElement.dataset.pxControl")
            if got is not None:
                reached.add(int(got))
        assert wanted <= reached, (state, wanted - reached)
