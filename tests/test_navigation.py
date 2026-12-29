"""Tests for the menu: its parts, their tabs, and where each page belongs."""

import re

import pytest

# Every address of a page in v0.6.0, with the part and the tab it is in now
ADDRESSES = {
    "/": ("Home", None),
    "/home": ("Home", None),
    "/artists": ("Collection", "Artists"),
    "/artists_all": ("Collection", "Artists"),
    "/artist/1": ("Collection", "Artists"),
    "/collection_items": ("Collection", "Records"),
    "/collection_items_all": ("Collection", "Records"),
    "/collection_item/12": ("Collection", "Records"),
    "/discover?genre=Rock&all=1": ("Discover", None),
    "/connections": ("Connections", "Network"),
    "/connections?artist=1&steps=2": ("Connections", "Network"),
    "/people?q=a": ("Connections", "People"),
    "/person/3": ("Connections", "People"),
    "/figures?music=1971": ("Figures", None),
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

    answer = client.get(address)

    assert answer.status_code == 200
    assert _marked(_menu(answer.text)) == [part]
    assert _marked(_tabs(answer.text)) == ([tab] if tab else [])
    # One link says that it is this page, whether that is the tab or the part itself
    assert answer.text.partition("<main")[0].count('aria-current="page"') + _tabs(answer.text).count('aria-current="page"') == 1


def test_the_menu_has_the_five_parts_and_opens_the_first_tab(load, client):
    load(12)

    links = re.findall(r'<a class="nav-link[^"]*" href="([^"]*)"', _menu(client.get("/").text))

    assert links == ["/home", "/artists", "/discover", "/connections", "/figures"]


def test_the_tabs_lead_to_the_pages_of_the_part(load, client):
    load(12)

    assert re.findall(r'href="([^"]*)"', _tabs(client.get("/artists").text)) == ["/artists", "/collection_items"]
    assert re.findall(r'href="([^"]*)"', _tabs(client.get("/people").text)) == ["/connections", "/people"]


def test_every_page_of_the_collection_has_one_place(web):
    from app_explorer.navigation import PARTS

    placed = [name for part in PARTS for tab in part.tabs for name in (tab.endpoint, *tab.pages)]
    # What a script asks for has no menu
    fragments = {"artists_search", "collection_items_search", "connections_network"}

    assert sorted(placed) == sorted(web.COLLECTION_PAGES - fragments)


def test_a_page_outside_the_parts_has_no_tabs_and_marks_none(client):
    page = client.get("/nowhere").text

    assert _marked(_menu(page)) == []
    assert "part-tabs" not in page
