"""Tests for the search on the first page."""

import re

import pytest

from db_operations import DBStorage


def found(client, text: str) -> tuple:
    """The addresses that were found: those of the artists and those of the records."""
    page = client.get("/home_search", query_string={"q": text}).text
    artists, _, records = page.partition('id="found-records"')
    return re.findall(r'href="/artist/(\d+)"', artists), re.findall(r'href="/collection_item/(\d+)"', records)


def test_artists_and_records_are_found_apart(load, client, app_dir):
    load(11, 12, 14)
    DBStorage(str(app_dir / "collection.db")).execute_sql("UPDATE collection_items SET title = 'The Solo Tapes' WHERE id_release = 12")

    assert found(client, "SOLO") == (["5"], ["12"])
    assert found(client, " fourth ") == ([], ["14"])


@pytest.mark.parametrize("text", ["", "  "])
def test_an_empty_field_finds_nothing_so_the_sky_comes_back(load, client, text):
    load(12)

    answer = client.get("/home_search", query_string={"q": text})

    # Not even a space: the style looks for an empty part
    assert (answer.status_code, answer.text, answer.headers["HX-Replace-Url"]) == (200, "", "/home")
    assert '<div id="found"></div>' in client.get("/", query_string={"q": text}).text


@pytest.mark.parametrize("text", ["nothing", "%", "' OR 1=1 --", ":x", "<b>x"])
def test_a_text_that_nothing_has_says_so(load, client, text):
    load(12)

    page = client.get("/home_search", query_string={"q": text}).text

    assert "Nothing in your collection has" in page
    assert "<b>x" not in page


def test_the_address_brings_back_what_was_found(load, client):
    load(12, 14)
    address = client.get("/home_search?q=second").headers["HX-Replace-Url"]
    page = client.get(address).text

    assert address == "/home?q=second"
    assert 'value="second"' in page and 'href="/collection_item/12"' in page
    # The cards are there too, for when the field is emptied
    assert 'id="today"' in page


def test_the_best_match_comes_first(app_dir):
    from app_explorer.analytics.search import best_first

    names = ["African Head", "American", "Can", "Tin Can", "Vatican"]
    ordered = best_first([{"name": name} for name in names], "name", "CAN")

    assert [item["name"] for item in ordered] == ["Can", "Tin Can", "African Head", "American", "Vatican"]


def test_the_first_are_shown_with_a_way_to_all_of_that_kind(load, client, app_dir):
    load(12)
    DBStorage(str(app_dir / "collection.db")).execute_sql(
        "INSERT INTO collection_items SELECT collection_items.* REPLACE (1000 + n AS id_release, 1000 + n AS id_instance, 'Volume ' || n AS title)"
        " FROM collection_items, range(300) AS more(n)"
    )

    assert len(found(client, "volume")[1]) == 12
    assert 'href="/home?q=volume&amp;kind=records">Show all 300<' in client.get("/home_search?q=volume").text
    page = client.get("/home?q=volume&kind=records").text
    assert len(re.findall(r'href="/collection_item/1\d{3}"><img', page)) == 240
    assert "The first 240 of 300. Type more to find fewer." in page
    # What is no kind counts for none
    assert "Show all 300" in client.get("/home?q=volume&kind=else").text


def test_a_record_that_is_there_twice_is_found_once(load, client, app_dir):
    load(12)
    DBStorage(str(app_dir / "collection.db")).execute_sql("INSERT INTO collection_items SELECT * REPLACE (99 AS id_instance) FROM collection_items")

    assert found(client, "second") == ([], ["12"])


def test_the_number_of_a_namesake_is_no_match(load, client, app_dir):
    load(14)
    DBStorage(str(app_dir / "collection.db")).execute_sql("UPDATE artist SET name_artist = 'Solo (2)' WHERE id_artist = 5")

    assert found(client, "2") == ([], [])
    assert found(client, "solo") == (["5"], [])
