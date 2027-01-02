"""Tests for the menu: its parts, their tabs, and where each page belongs."""

import re
from urllib.parse import parse_qs

import pytest

# Every address of a page in v0.6.0, with the part and the tab it is in now
ADDRESSES = {
    "/": ("Home", "Home"),
    "/home": ("Home", "Home"),
    "/?q=band": ("Home", "Home"),
    "/galaxies": ("Home", "Galaxies"),
    "/?galaxy=1": ("Home", "Galaxies"),
    "/artists": ("Collection", "Artists"),
    "/artists_all": ("Collection", "Artists"),
    "/artist/1": ("Collection", "Artists"),
    "/collection_items": ("Collection", "Records"),
    "/collection_items_all": ("Collection", "Records"),
    "/collection_item/12": ("Collection", "Records"),
    "/label/1": ("Collection", "Records"),
    "/discover?genre=Rock&all=1": ("Discover", "What you miss"),
    "/album/master/202": ("Discover", "What you miss"),
    "/in_the_shop?q=solo": ("Discover", "In the shop"),
    "/songs?q=moon": ("Play", "Songs"),
    "/guess?kind=both": ("Play", "Guess the record"),
    "/instruments": ("Connections", "People"),
    "/duos": ("Connections", "People"),
    "/places?studios=all": ("Connections", "Places"),
    "/places?plants=all": ("Connections", "Places"),
    "/connections": ("Connections", "Network"),
    "/connections?artist=1&steps=2": ("Connections", "Network"),
    "/people?q=a": ("Connections", "People"),
    "/person/3": ("Connections", "People"),
    "/figures?music=1971": ("Collection", "Years"),
    # And those that came after it
    "/figures/value": ("Collection", "Value"),
    "/figures/rare": ("Collection", "Rare and wanted"),
    "/places": ("Connections", "Places"),
}


def _menu(page: str) -> str:
    return page.partition('id="navbarToggle"')[2].partition('<ul class="navbar-nav ms-auto">')[0]


def _tabs(page: str) -> str:
    return page.partition('<nav class="part-tabs"')[2].partition("</nav>")[0]


def _marked(html: str) -> list:
    return [re.sub(r"<[^>]*>", "", text).strip() for text in re.findall(r"<a [^>]*aria-current=[^>]*>(.*?)</a>", html, re.S)]


@pytest.mark.parametrize("address", ADDRESSES)
def test_every_address_leads_to_its_page_and_marks_where_that_is(load, client, address):
    # Without a record of her own, 3 has a page as a person
    load(11, 12, 14)
    part, tab = ADDRESSES[address]

    answer = client.get(address, follow_redirects=True)

    assert answer.status_code == 200
    assert _marked(_menu(answer.text)) == [part]
    assert _marked(_tabs(answer.text)) == ([tab] if tab else [])
    # One link says that it is this page, whether that is the tab or the part itself
    assert answer.text.partition("<main")[0].count('aria-current="page"') + _tabs(answer.text).count('aria-current="page"') == 1


def test_the_menu_has_the_five_parts_and_opens_the_first_tab(load, client):
    load(12)

    links = re.findall(r'<a class="nav-link[^"]*" href="([^"]*)"', _menu(client.get("/").text))

    assert links == ["/home", "/artists", "/evening", "/discover", "/connections"]


def test_the_tabs_lead_to_the_pages_of_the_part(load, client):
    load(12)

    assert re.findall(r'href="([^"]*)"', _tabs(client.get("/artists").text)) == [
        "/artists", "/collection_items", "/figures", "/figures/value", "/figures/rare",
    ]
    assert re.findall(r'href="([^"]*)"', _tabs(client.get("/people").text)) == ["/connections", "/people", "/places"]


def test_a_part_has_five_tabs_at_most(web):
    from app_explorer.navigation import PARTS

    assert max(len(part.tabs) for part in PARTS) <= 5


def test_every_page_of_the_collection_has_one_place(web):
    from app_explorer.navigation import PAGES, PARTS

    placed = [name for part in PARTS for tab in part.tabs for name in (tab.endpoint, *tab.pages)]
    # What works without a collection, or is not a page
    others = {
        "static", "serve_manifest", "serve_sw", "offline", "about.page", "help.page", "login.page", "login.logout",
        "settings.page", "settings.save", "settings.try_message", "settings.give_access", "settings.accept_user_token",
        "change_choice", "settings.start_ETL", "settings.get_task_ETL_id", "settings.start_simulate_ETL", "settings.check_task", "explorer.begin", "explorer.brought", "whats_new.close",
    }

    assert sorted(placed) == sorted(PAGES)
    # A new address gets a place in the menu, or is named here or in COLLECTION_PAGES
    assert set(web.app.view_functions) == web.COLLECTION_PAGES | others


def test_a_page_outside_the_parts_has_no_tabs_and_marks_none(client):
    page = client.get("/nowhere").text

    assert _marked(_menu(page)) == []
    assert "part-tabs" not in page


@pytest.mark.parametrize(
    "query", ["since=year", "since=first&by=label", "since=last&by=genre&group=Rock", "since=first&by=genre&group=Folk%2C+World"]
)
def test_an_address_of_figures_with_a_choice_of_the_value_leads_there(load, client, query):
    load(12)

    answer = client.get(f"/figures?{query}")

    assert answer.status_code == 302
    address, _, after = answer.location.partition("?")
    assert (address, parse_qs(after)) == ("/figures/value", parse_qs(query))
    assert _marked(_tabs(client.get(answer.location).text)) == ["Value"]


def test_a_tab_of_figures_only_works_out_what_it_shows(load, client, web, monkeypatch):
    load(12)
    needs = {"/figures": {"Figures"}, "/figures/value": {"Value", "Prices", "Desk"}, "/figures/rare": {"Wanted", "Value"}}
    parts = {"/figures": {"music", "reissues", "added"}, "/figures/value": {"value", "changed"}, "/figures/rare": {"wanted", "special"}}

    for address, names in needs.items():
        with monkeypatch.context() as patch:
            for other in {"Figures", "Value", "Prices", "Desk", "Wanted"} - names:
                patch.setattr(web, other, None)
            page = client.get(address)
        assert page.status_code == 200
        assert set(re.findall(r'<section id="([a-z]+)"', page.text)) == parts[address]
