"""Tests for the page About, and for the foot that leads to it."""

import re
import socket

import pytest

from db_operations import DBStorage


# A version that is not released has no place in the changelog of the app
ON_THE_WEB = "https://mark-me.github.io/groove-atlas/project/changelog/"


def _part(page: str, id_: str) -> str:
    """The text of one part of the page."""
    html = page.partition(f'<section id="{id_}">')[2].partition("</section>")[0]
    return re.sub(r"\s+", " ", re.sub(r"<[^>]*>", "", html)).strip()


def _foot(page: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]*>", "", page.partition("<footer")[2].partition(">")[2].partition("</footer>")[0])).strip()


def test_the_foot_is_one_line_with_a_link_to_about(load, web, client, monkeypatch):
    load(11, 12, 14)
    monkeypatch.setitem(web.app.jinja_env.globals, "app_version", "1.2.3")
    monkeypatch.setitem(web.app.jinja_env.globals, "year", lambda: 2031)

    for address in ("/", "/artists", "/collection_item/12", "/discover", "/connections", "/figures", "/config", "/about", "/nowhere"):
        page = client.get(address).text
        foot = page.partition("<footer")[2]
        assert _foot(page) == "2031 • Groove Atlas • Version 1.2.3 • About", address
        assert re.search(r'<a [^>]*href="/about"', foot) and "<p" not in foot and "<br" not in foot
    assert page.count('href="/about"') == 1  # Not in the menu


def test_about_says_when_the_last_load_was(load, client, app_dir):
    load(11, 12, 14)
    db = DBStorage(str(app_dir / "collection.db"))
    db.execute_sql("UPDATE collection_value SET dt_loaded = '2026-01-04 03:00', qty_collection_items = 1400")
    db.execute_sql("INSERT INTO collection_value BY NAME SELECT * REPLACE (TIMESTAMP '2026-02-03 03:00' AS dt_loaded, 1483 AS qty_collection_items) FROM collection_value")

    assert "The last load was on 3 February 2026 and found 1,483 records." in _part(client.get("/about").text, "collection")


@pytest.mark.parametrize("sql", [None, "DELETE FROM collection_value", "DROP TABLE collection_value"])
def test_about_says_that_there_was_no_load(load, client, app_dir, sql):
    if sql:
        load(12)
        DBStorage(str(app_dir / "collection.db")).execute_sql(sql)
    page = client.get("/about")

    assert page.status_code == 200
    assert _part(page.text, "collection").startswith("Your collection Nothing has been loaded yet.")
    assert 'href="/config"' in page.text.partition('<section id="collection">')[2].partition("</section>")[0]


def test_about_says_what_is_on_and_what_is_off(client, settings):
    settings(places=None, ntfy_url=None)
    page = client.get("/about").text
    assert "This is off:" in _part(page, "sources")
    assert "Nothing, as it is off." in _part(page, "leaves") and "Nothing, as messages are off." in _part(page, "leaves")

    settings(places="wikidata", ntfy_url="https://ntfy.sh/not-to-be-told")
    page = client.get("/about").text
    assert "This is on:" in _part(page, "sources")
    assert "A load sends the numbers" in _part(page, "leaves") and "A message when a load is done" in _part(page, "leaves")
    assert "not-to-be-told" not in page


@pytest.mark.parametrize(("version", "place"), [("0.16.0", "/help/project/changelog/#v0160"), ("test", ON_THE_WEB), ("dev", ON_THE_WEB)])
def test_the_version_leads_to_what_is_new_in_it(web, client, monkeypatch, version, place):
    monkeypatch.setitem(web.app.jinja_env.globals, "app_version", version)
    page = client.get("/about").text

    assert f"Version {version}" in page
    assert f'href="{place}"' in page


def test_the_password_closes_about(client, settings):
    settings(password="secret")
    assert "Your collection" not in client.get("/about", follow_redirects=True).text

    client.post("/login", data={"password": "secret"})
    assert "Your collection" in client.get("/about").text


def test_about_asks_nothing_of_anyone(load, client, monkeypatch):
    load(12)

    def refuse(*args, **kwargs):
        raise AssertionError("About asks something of another computer")

    monkeypatch.setattr(socket, "create_connection", refuse)
    monkeypatch.setattr(socket.socket, "connect", refuse)

    assert client.get("/about").status_code == 200


def test_every_outside_address_of_a_page_is_named(client):
    """What each page gets from elsewhere is under "What leaves your computer"."""
    page = client.get("/about").text
    gets = set(re.findall(r'<(?:link|script)[^>]*(?:href|src)="https://([^/"]+)', page))

    assert gets == {"cdn.jsdelivr.net", "cdnjs.cloudflare.com"}
    assert all(name in _part(page, "leaves") for name in ("jsDelivr", "cdnjs", "YouTube", "Discogs"))
