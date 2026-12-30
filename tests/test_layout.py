"""Tests for what every page has: the menu, the help it opens, and the version at the foot."""

import re
import shutil

import pytest




@pytest.fixture
def built(app_dir):
    """A built help in the folder of the app, only for this test."""
    folder = app_dir / "help"
    (folder / "user" / "exploring").mkdir(parents=True)
    (folder / "user" / "index.html").write_text("guide")
    (folder / "user" / "exploring" / "index.html").write_text("exploring")
    (folder / "main.css").write_text("css")
    yield folder
    shutil.rmtree(folder)


def test_the_app_serves_the_help_it_has(built, client):
    assert client.get("/help/").location == "/help/user/"
    assert client.get("/help/user/").text == "guide"
    assert client.get("/help/user/exploring/").text == "exploring"
    assert client.get("/help/main.css").text == "css"
    # The links of a page are relative to its folder
    assert client.get("/help/user/exploring").location == "/help/user/exploring/"


@pytest.mark.parametrize("path", ["user/nothing/", "nothing.css", "../config/config.yml", "%2e%2e/config/config.yml"])
def test_the_help_has_only_its_own_files(built, client, path):
    assert client.get(f"/help/{path}").status_code == 404


def test_without_a_built_help_it_comes_from_the_site(client):
    assert client.get("/help/user/exploring/").location == "https://mark-me.github.io/groove-atlas/" + "user/exploring/"


def test_the_help_asks_for_the_password_too(built, client, settings):
    settings(password="secret")

    assert client.get("/help/user/").status_code == 401
    client.post("/login", data={"password": "secret"})
    assert client.get("/help/user/").text == "guide"


def test_the_menu_opens_the_help(client):
    assert 'href="/help/user/"' in client.get("/nowhere").text


def test_the_menu_says_where_you_are(settings_page, client, monkeypatch):
    monkeypatch.setattr(settings_page.discogs, "check_user_tokens", lambda: True)
    page = client.get("/config").text

    # The menu has the part, and the row of tabs the page itself
    assert page.count('aria-current="page"') == page.count('aria-current="true"') == 1
    assert re.search(r'href="/config" aria-current="true"', page)
    assert re.search(r'href="/config/loading" aria-current="page"', page)


def test_the_foot_names_the_version(web, client, monkeypatch):
    monkeypatch.setitem(web.app.jinja_env.globals, "app_version", "1.2.3")

    foot = client.get("/nowhere").text.partition("<footer")[2]
    assert "Groove Atlas" in foot
    assert "1.2.3" in foot


def test_the_large_pictures_become_smaller_with_the_screen(load, client):
    load(12)

    for address in ("/artist/2", "/collection_item/12"):
        large = re.findall(r'<img [^>]*width="400"[^>]*>', client.get(address).text)
        assert len(large) == 1
        assert "img-fluid" in large[0]
