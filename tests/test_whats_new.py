"""Tests for the window with what is new after an update: who gets it, on which page, and when it stays away."""

import importlib.util
import re
from pathlib import Path

import pytest
from werkzeug.security import generate_password_hash

ROOT = Path(__file__).parent.parent
ASK = {"X-Groove-Atlas": "1"}
NEWS = re.compile(r'<dialog id="whats-new"([^>]*)>')


@pytest.fixture(autouse=True)
def seen(app_dir):
    """The file with what was seen. Each test begins without."""
    file = app_dir / "seen.yml"
    file.unlink(missing_ok=True)
    yield file
    file.unlink(missing_ok=True)


@pytest.fixture
def runs(web, monkeypatch):
    """Has another version run."""
    return lambda version: monkeypatch.setitem(web.app.jinja_env.globals, "app_version", version)


@pytest.fixture
def db(app_dir) -> str:
    return str(app_dir / "collection.db")


def window(browser, address: str = "/help-is-not-here") -> dict | None:
    """What the window on a page knows, None without one."""
    found = NEWS.search(browser.get(address).text)
    return found and {"new": "data-is-new" in found[1], **dict(re.findall(r'data-(version|since)="([^"]*)"', found[1]))}


def close(browser, version: str):
    return browser.post("/seen", data={"version": version}, headers=ASK)


def test_it_is_there_until_it_is_closed_and_then_in_no_browser(load, web, client, runs, seen):
    load(14)
    seen.write_text("version: 0.22.0\n")
    runs("0.24.0")
    other = web.app.test_client()

    # Loading the page again does not count as seen
    for address in ("/", "/", "/figures", "/collection_item/14", "/config", "/about"):
        assert window(client, address) == {"new": True, "version": "0.24.0", "since": "0.22.0"}, address

    assert close(client, "0.24.0").json == {"success": True}
    assert window(client, "/") is window(other, "/") is None
    assert "version: 0.24.0" in seen.read_text()
    # About has it for who asks, and there it does not open by itself
    assert window(other, "/about") == {"new": False, "version": "0.24.0"}


def test_the_explorer_and_the_turntable_wait_for_the_next_page(load, client, runs):
    load(14)
    client.post("/sets", headers=ASK)
    runs("0.24.0")

    assert window(client, "/explore/") is window(client, "/set/1/turntable") is None
    assert client.get("/explore/").status_code == client.get("/set/1/turntable").status_code == 200
    assert window(client, "/set/1") == {"new": True, "version": "0.24.0"}


def test_a_guest_never_sees_it_and_cannot_close_it(load, web, runs, settings, seen):
    load(14)
    settings(password=generate_password_hash("mine"), guest_password=generate_password_hash("come in"))
    runs("0.24.0")
    guest, owner = web.app.test_client(), web.app.test_client()
    guest.post("/login", data={"password": "come in"})
    owner.post("/login", data={"password": "mine"})

    assert window(guest, "/") is window(guest, "/about") is None
    assert close(guest, "0.24.0").status_code == 403 and not seen.exists()
    assert window(owner, "/")["new"]


@pytest.mark.parametrize(("has_database", "version", "kept"), [(False, "0.24.0", True), (True, "0.24.0", False), (False, "dev", False)])
def test_a_first_installation_has_seen_it_all(tmp_path, app_dir, has_database, version, kept):
    from app_explorer.whats_new import news, remember_first

    file_db = tmp_path / "collection.db"
    if has_database:
        file_db.touch()
    remember_first(str(file_db), version)

    assert (tmp_path / "seen.yml").exists() is kept
    assert news(str(file_db), version) == ({"since": None} if has_database else None)
    # The next update is one
    if kept:
        remember_first(str(file_db), "0.25.0")
        assert news(str(file_db), "0.25.0") == {"since": "0.24.0"}


@pytest.mark.parametrize(("seen_before", "version", "is_shown"), [
    ("0.9.0", "0.10.0", True), ("0.10.0", "0.9.0", False), ("0.24.0", "0.24.0", False), ("0.24.0", "0.24.1", True), ("0.24.0", "dev", False), ("0.24.0", "0.25.0-rc1", False),
])  # fmt: skip
def test_only_a_newer_release_is_new(client, runs, seen, seen_before, version, is_shown):
    seen.write_text(f"version: {seen_before}\n")
    runs(version)
    assert bool(window(client, "/config")) is is_shown


def test_an_older_version_does_not_change_what_was_seen(client, runs, seen):
    seen.write_text("version: 0.24.0\n")
    runs("0.23.0")
    assert close(client, "0.23.0").status_code == 200 and seen.read_text() == "version: 0.24.0\n"


@pytest.mark.parametrize("version", [None, "", "dev", "0.25.0", "0.24", "../x", pytest.param("0.0." + "9" * 5000, id="long")])
def test_what_is_no_version_that_was_shown_is_refused(client, runs, seen, version):
    runs("0.24.0")
    assert client.post("/seen", data={"version": version} if version is not None else {}, headers=ASK).status_code == 400
    assert client.post("/seen", data={"version": "0.24.0"}).status_code == 403
    assert not seen.exists()


@pytest.mark.parametrize("content", ["- a list", "version: 24", "version: [", "no version"])
def test_a_file_that_cannot_be_used_leaves_the_window_out(client, runs, seen, caplog, content):
    from app_explorer import whats_new

    whats_new._say_once.cache_clear()
    seen.write_text(content)
    runs("0.24.0")

    assert window(client, "/config") is window(client, "/config") is None
    # Once, and not at each page
    assert caplog.text.count("seen.yml cannot be used") == 1


def test_a_folder_that_cannot_be_written_leaves_it_out_too(client, runs, monkeypatch):
    runs("0.24.0")
    monkeypatch.setattr("app_explorer.whats_new.os.access", lambda *args: False)
    assert window(client, "/config") is None


def test_about_leads_to_the_changelog_in_the_app_without_the_script(client, runs):
    runs("0.24.0")
    assert '<a href="/help/project/changelog/#v0240" target="groove-atlas-help" data-whats-new>What is new in it</a>' in client.get("/about").text
    runs("dev")
    page = client.get("/about").text
    assert 'href="https://mark-me.github.io/groove-atlas/project/changelog/" target="_blank"' in page and "whats-new" not in page


def test_the_changelog_in_the_help_has_only_releases_and_links_that_work():
    spec = importlib.util.spec_from_file_location("build_help", ROOT / "docs-site" / "build_help.py")
    build_help = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build_help)
    text = (
        "# Changelog\n\n## 🚧 Unreleased\n\n### ✨ Added\n\n- Soon\n\n## 📦 v0.2.0 {#v020}\n\n- [a](../user/home.md#x), [b](features/menu.md), [c](../graphs/index.md), "
        "[d](decisions.md#d3), [e](https://example.org/x.md), [f](#v010)\n"
    )

    found = build_help.released(text, "https://web/")

    assert "Soon" not in found and "Unreleased" not in found and "## 📦 v0.2.0 {#v020}" in found
    assert re.findall(r"\]\(([^)]*)\)", found) == [
        "../user/home.md#x", "https://web/project/features/menu/", "https://web/graphs/", "https://web/project/decisions/#d3", "https://example.org/x.md", "#v010",
    ]


def test_each_release_has_what_the_window_reads():
    """`changelog.js` goes by the heading of a release, the line with its date, and the title of the block about a load."""
    text = (ROOT / "docs-site" / "docs" / "project" / "changelog.md").read_text()
    script = (ROOT / "src" / "app_explorer" / "static" / "changelog.js").read_text()
    releases = re.split(r"^## ", text, flags=re.MULTILINE)[1:]

    for release in releases:
        head = release.partition("\n")[0]
        if "Unreleased" in head:
            continue
        version = re.search(r"v(\d+\.\d+\.\d+) \{#v(\d+)\}$", head)
        assert version and version[1].replace(".", "") == version[2], head
        assert '\n<span class="md-tag">Release</span>\n\n**🗓️** ' in release, head
        assert set(re.findall(r'^!!! .*?"(.*)"$', release, re.MULTILINE)) <= {re.search(r"const LOAD = '(.*)'", script)[1]}, head
        assert re.search(r"^### .*(Added|Changed|Fixed|Security|Removed)", release, re.MULTILINE), head


def brings(browser) -> dict:
    """What the tab for loading knows of what a new load brings, empty without it."""
    found = re.search(r'<div id="load-brings"([^>]*)>', browser.get("/config/loading").text)
    return dict(re.findall(r'data-(version|since)="([^"]*)"', found[1])) if found else {}


def test_a_new_load_brings_something_until_one_of_this_version_is_done(load, client, runs, monkeypatch):
    runs("0.26.0")
    assert brings(client) == {}
    monkeypatch.setenv("APP_VERSION", "0.25.0")
    load(12)
    assert brings(client) == {"version": "0.26.0", "since": "0.25.0"}
    monkeypatch.setenv("APP_VERSION", "0.26.0")
    load(12)
    assert brings(client) == {}
    # An older version brings nothing
    runs("0.25.0")
    assert brings(client) == {}
    runs("dev")
    assert brings(client) == {}


def test_a_load_that_goes_on_counts_for_the_version_it_began_with(load, app_dir, client, runs, monkeypatch):
    monkeypatch.setenv("APP_VERSION", "0.24.0")
    load(12)
    runs("0.26.0")

    def stop(url):
        if "/releases/" in url:
            raise OSError("stopped")

    for file in app_dir.glob("answers*"):
        file.unlink()
    monkeypatch.setenv("APP_VERSION", "0.25.0")
    with pytest.raises(OSError):
        load(12, 14, before=stop)
    assert brings(client) == {"version": "0.26.0", "since": "0.24.0"}
    monkeypatch.setenv("APP_VERSION", "0.26.0")
    load(12, 14)
    assert brings(client) == {"version": "0.26.0", "since": "0.25.0"}


@pytest.mark.parametrize(("gone", "since"), [([], "0.22.0"), (["star"], "0.19.0"), (["star", "release_companies", "song"], "0.15.0")])
def test_a_load_from_before_says_by_its_tables_how_old_it_is(load, db, client, runs, gone, since):
    from db_operations import DBStorage

    load(12)
    for name_table in ("load_version", *gone):
        DBStorage(db).drop_table(name_table)
    runs("0.26.0")

    assert brings(client) == {"version": "0.26.0", "since": since}


def test_the_settings_open_with_a_database_that_cannot_be_read(load, db, client, runs):
    load(12)
    Path(db).write_bytes(b"no database")
    runs("0.26.0")

    assert client.get("/config/loading").status_code == 200 and brings(client) == {}


def test_each_release_that_needs_a_load_has_a_table_that_tells_it():
    """Only those from before the version of a load was kept."""
    from app_explorer.load_version import _CAME_WITH, number

    text = (ROOT / "docs-site" / "docs" / "project" / "changelog.md").read_text()
    need = {re.search(r"v(\d+\.\d+\.\d+)", release)[1] for release in re.split(r"^## 📦 ", text, flags=re.MULTILINE)[1:] if '!!! warning "Load your collection again"' in release}

    assert {version for version in need if number(version) < (0, 24, 0)} == set(_CAME_WITH.values())
