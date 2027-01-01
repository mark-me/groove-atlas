"""Tests for what a page shows when it has nothing: a picture, why that is, and one button."""

import re

import pytest

from db_operations import DBStorage


def nothing(page: str) -> tuple:
    """The sentence, and the text and the address of each button."""
    (part,) = re.findall(r'<div class="nothing">(.*?)</div>\s*</div>', page, re.S)
    assert part.count("<svg") == 1 and 'aria-hidden="true"' in part and re.search(r"<(path|circle)", part)
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]*>", "", part.partition("</svg>")[2].rpartition("<p>")[0])).strip()
    return text, [(text, address.replace("&amp;", "&")) for address, text in re.findall(r'<a class="pill" href="([^"]*)"[^>]*>([^<]*)</a>', part)]


@pytest.mark.parametrize(("address", "sentence", "back"), [
    ("/?q=zzz", "Nothing in your collection has “zzz” in its name. Look for it under In the shop, which knows the albums you miss too.", "/home"),
    ("/home_search?q=zzz", "Nothing in your collection has “zzz” in its name. Look for it under In the shop, which knows the albums you miss too.", "/home"),
    ("/artists?q=zzz", "No artist in your collection has “zzz” in its name.", "/artists"),
    ("/artists_search?q=zzz&genre=Rock", "No artist in your collection has “zzz” in its name.", "/artists?genre=Rock"),
    ("/collection_items?q=zzz&genre=Rock&style=Punk", "No record in your collection has “zzz” in its name.", "/collection_items?genre=Rock&style=Punk"),
    ("/people?q=zzz", "Nobody on your records has “zzz” in their name.", "/people"),
])  # fmt: skip
def test_a_search_that_finds_nothing_can_be_cleared(load, client, address, sentence, back):
    load(11, 12, 15)

    assert nothing(client.get(address).text) == (sentence, [("Clear the search", back)])
    after = client.get(back, follow_redirects=True)
    assert after.status_code == 200 and 'class="nothing"' not in after.text and "zzz" not in after.text


def test_a_choice_that_nothing_fits_can_be_undone(load, client):
    load(14)

    found = nothing(client.get("/discover?decade=1850&all=1").text)

    assert found == ("Nothing by your artists fits this.", [("Show everything", "/discover?all=1")])
    assert 'class="nothing"' not in client.get("/discover?all=1").text


def test_without_scenes_the_page_says_why(load, client, app_dir):
    load(11)
    sentence, buttons = nothing(client.get("/scenes").text)
    assert sentence.startswith("There are no scenes in your collection: too few people")
    assert buttons == [("What makes a scene", "/help/user/connections/#scene")]

    # As it is after an update, before the next load
    DBStorage(str(app_dir / "collection.db")).execute_sql("DROP TABLE scene")
    sentence, buttons = nothing(client.get("/scenes").text)
    assert "The next load does." in sentence and buttons == [("Go to the load", "/config/loading")]


def test_without_a_rare_record_the_page_says_why(load, client, app_dir):
    load(11)
    sentence, buttons = nothing(client.get("/figures/rare").text)
    assert sentence.startswith("None of your records is wanted by")
    assert buttons == [("Read what counts", "/help/user/figures/#rare")]

    DBStorage(str(app_dir / "collection.db")).execute_sql("DELETE FROM collection_value")
    sentence, buttons = nothing(client.get("/figures/rare").text)
    assert "comes with the next load" in sentence and buttons == [("Go to the load", "/config/loading")]


def test_without_places_the_page_leads_to_the_switch_or_the_load(load, client, settings):
    load(11)
    assert nothing(client.get("/places").text)[1] == [("Turn it on in the settings", "/config/loading#places")]

    settings(places="wikidata")
    assert nothing(client.get("/places").text)[1] == [("Go to the load", "/config/loading")]


def test_what_was_searched_is_not_read_as_html(load, client):
    load(11)

    for address in ("/", "/home_search", "/artists", "/collection_items_search", "/people"):
        page = client.get(address, query_string={"q": "<b>zz"}).text
        assert "“&lt;b&gt;zz”" in page and "“<b>" not in page


def test_a_page_that_is_not_there_leads_home(load, client):
    load(11)

    answer = client.get("/nowhere")

    assert answer.status_code == 404 and '<a href="/" class="pill is-main' in answer.text
