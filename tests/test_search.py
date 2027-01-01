"""Tests for the search from every page: what it finds, in which order, and where that leads."""

import html
import re

import pytest
from fake_discogs import COMPANIES

from db_operations import DBStorage


@pytest.fixture
def db(load, app_dir, monkeypatch):
    """Records with something of each of the eight kinds that has "gold" in its name."""
    monkeypatch.setitem(COMPANIES, 12, [(901, "Gold Star Studios", "Recorded At"), (902, "Gold Pressing", "Pressed By")])
    load(11, 12, 14)
    db = DBStorage(str(app_dir / "collection.db"))
    db.execute_sql("UPDATE artist SET name_artist = 'Golden Solo (3)' WHERE id_artist = 5")
    db.execute_sql("UPDATE collection_items SET title = 'Gold' WHERE id_release = 12")
    db.execute_sql("INSERT INTO release_labels (id_release, id_label, name_label) VALUES (12, 903, 'Goldwax')")
    db.execute_sql("DELETE FROM release_credits")
    for id_release in (11, 12):
        db.execute_sql(f"INSERT INTO release_credits (id_release, id_artist, name_artist, role) VALUES ({id_release}, 800, 'Ann Gold', 'Goldophone, Drums')")
    db.execute_sql("DELETE FROM song")
    db.execute_sql(
        "INSERT INTO song (id_song, key, title, words, writers, qty_albums, qty_artists) VALUES (1, 'fools-gold', 'Fool''s Gold', 'fools gold', 'Ann' || chr(10) || 'Bob', 3, 2)"
    )
    return db


def kinds(client, text: str) -> dict:
    """What the search over a page finds: per heading how many, and where each leads, with its name."""
    page = client.get("/search", query_string={"q": text}).text
    return {
        re.search(r"kind=(\w+)", part)[1]: (
            int(re.search(r"<span>([\d,]+)</span>", part)[1]),
            [(address, re.sub("<[^>]+>", "", name)) for address, name in re.findall(r'<a href="([^"]+)" data-found>.*?<b>(.*?)</b>', part, re.S)],
        )
        for part in page.split("<section")[1:]
    }


def test_each_kind_is_found_and_leads_to_its_page(db, client):
    found = kinds(client, "gold")
    drums = kinds(client, "drums")

    assert {kind: one[1] for kind, one in found.items()} == {
        "artists": [("/artist/5", "Golden Solo")],
        "records": [("/collection_item/12", "Gold")],
        "people": [("/person/800", "Ann Gold")],
        "songs": [("/song/fools-gold", "Fool&#39;s Gold")],
        "labels": [("/label/903", "Goldwax")],
        "studios": [("/studio/901", "Gold Star Studios")],
        "plants": [("/plant/902", "Gold Pressing")],
    }
    assert drums["instruments"] == (1, [("/instrument/drums", "Drums")])
    for some in (found, drums):
        for _, all_found in some.values():
            for address, _ in all_found:
                if not address.startswith("/song/"):
                    assert client.get(address).status_code == 200, address
    # The one with exactly that name goes before the other kinds, which keep their order
    assert list(found) == ["records", "artists", "people", "songs", "labels", "studios", "plants"]


def test_words_in_any_order_capitals_accents_and_signs_find_the_same(db, client):
    db.execute_sql("UPDATE artist SET name_artist = 'J.J. Café-Gelder' WHERE id_artist = 5")
    for text in ("jj cafe gelder", "GELDER J.J.", "gel caf", "  Café   jj ", "gelder/jj"):
        assert kinds(client, text) == {"artists": (1, [("/artist/5", "J.J. Café-Gelder")])}, text
    # Each word, and at the start of one
    assert kinds(client, "jj nobody") == kinds(client, "elder") == {}


def test_an_exact_name_comes_first_then_what_starts_with_it_then_the_most_albums(db, client):
    db.execute_sql("DELETE FROM song")
    for number, (title, qty) in enumerate((("The Blue", 9), ("Blue Moon", 2), ("Blue", 1), ("Blue Skies", 5), ("So Blue", 1), ("Blues", 7)), 10):
        db.execute_sql(f"INSERT INTO song (id_song, key, title, words, qty_albums, qty_artists) VALUES ({number}, 'k{number}', '{title}', '{title.lower()}', {qty}, 2)")

    qty, songs = kinds(client, "blue")["songs"]

    assert (qty, [name for _, name in songs]) == (6, ["Blue", "Blues", "Blue Skies", "Blue Moon"])
    page = client.get("/home?q=blue&kind=songs").text
    assert re.findall(r'href="/song/k(\d+)"', page) == ["12", "15", "13", "11", "10", "14"]


def test_a_record_is_found_by_the_title_of_any_pressing_and_an_artist_once(db, client):
    # Someone with a page as an artist has no other
    db.execute_sql("INSERT INTO release_credits (id_release, id_artist, name_artist, role) VALUES (11, 5, 'Golden Solo', 'Bass'), (12, 5, 'Golden Solo', 'Bass')")
    found = kinds(client, "golden")
    assert found == {"artists": (1, [("/artist/5", "Golden Solo")])}
    assert client.get("/person/5").headers["Location"] == "/artist/5"


def test_what_was_searched_for_is_marked_as_it_is_written(app_dir):
    from app_explorer.analytics.search import _marked

    def marked(name: str, *words: str) -> str:
        return "".join(f"[{text}]" if is_found else text for text, is_found in _marked([name], list(words))[name])

    assert marked("Nighthawks At The Diner", "night") == "[Night]hawks At The Diner"
    assert marked("J.J. Cale & Café", "jj", "cafe") == "[J.J]. Cale & [Café]"
    assert marked("Don't Stop (Live)", "dont", "li", "x") == "[Don't] Stop ([Li]ve)"


def test_without_the_studios_the_plants_and_the_songs_the_rest_is_found(db, client):
    db.execute_sql("DROP TABLE release_companies")
    db.execute_sql("DROP TABLE song")
    assert set(kinds(client, "gold")) == {"artists", "records", "people", "labels"}


@pytest.mark.parametrize("text", ["nobody", "%", "' OR 1=1 --", ":x", "<b>x", "!!!"])
def test_nothing_found_leads_to_the_shop(db, client, text):
    page = client.get("/search", query_string={"q": text}).text

    assert 'data-said="Nothing found"' in page and "<b>x" not in page
    link = re.search(r'href="(/in_the_shop\?q=[^"]+)"', page)[1]
    shop = client.get(html.unescape(link)).text
    field = re.search(r'<input[^>]*name="q"[^>]*>', shop.partition("<main")[2])[0]
    assert html.unescape(re.search(r'value="([^"]*)"', field)[1]) == text


def test_it_says_how_many_and_nothing_without_a_text(db, client):
    assert 'data-said="7 found"' in client.get("/search?q=gold").text
    assert client.get("/search?q=").text.strip() == client.get("/search").text.strip() == ""


def test_every_page_has_it_and_without_a_script_it_leads_home(db, client, app_dir):
    for address in ("/", "/people", "/config", "/about", "/nowhere"):
        page = client.get(address).text
        assert '<a class="search-open" href="/home#search-home">' in page and '<dialog id="search"' in page
    assert 'id="search-home"' in client.get("/").text

    (app_dir / "collection.db").unlink()
    page = client.get("/config").text
    assert "search-open" not in page and "search.js" not in page
