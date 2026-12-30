"""Tests for the details of the albums that are missing. Artist 5 made what is in the list of the fake Discogs."""

import re

import fake_discogs
import pytest
from discogs_client.exceptions import HTTPError, MalformedResponseError
from requests.exceptions import ConnectionError as RequestsConnectionError
from test_loading import Stopped, everything, stop_at

from db_operations import DBStorage, close_database


@pytest.fixture
def works(monkeypatch):
    """Gives artist 5 these albums besides record 14: their id, and how many people have them."""

    def run(albums: dict, kind: str = "master") -> None:
        rows = [fake_discogs._by_solo(id_, f"Album {id_}", kind, has=has) for id_, has in albums.items()]
        monkeypatch.setattr(fake_discogs, "DISCOGRAPHY", [fake_discogs._by_solo(114, "Fourth", has=9999), *rows])

    return run


@pytest.fixture
def limit(monkeypatch):
    return lambda number: monkeypatch.setattr("app_explorer.discogs_extractor.extractor_album.ALBUMS_PER_LOAD", number)


@pytest.fixture
def asked(load):
    """Loads, and gives the albums that were asked for, in that order."""

    def run(*collection: int, before=lambda url: None) -> list:
        found = []

        def note(url):
            before(url)
            if match := re.search(r"/masters/(\d+)$", url):
                found.append(int(match[1]))

        load(*collection, before=note)
        return found

    return run


def test_the_best_known_come_first_a_part_in_each_load_and_once(asked, works, limit):
    works({301: 10, 302: 500, 303: 40, 304: 7000, 305: 1})
    limit(2)

    assert [asked(14) for _ in range(4)] == [[304, 302], [303, 301], [305], []]


def test_of_each_artist_the_ten_best_known(asked, works):
    works({300 + n: 1000 - n for n in range(15)})

    # Record 114 is in the collection, and does not take a place
    assert asked(14) == [300 + n for n in range(10)]


def test_what_discogs_has_of_an_album_is_kept(load, query, works):
    works({301: 10})

    load(14)

    assert query("SELECT type, id_album, is_known, url_cover FROM album") == [("master", 301, True, "primary-301.jpg")]
    kept = {
        table: query(f"SELECT * EXCLUDE (type, id_album) FROM album_{table} WHERE type = 'master' AND id_album = 301")
        for table in ("genres", "styles", "tracks", "track_artists", "videos")
    }
    assert kept == {
        "genres": [("Jazz",), ("Rock",)],
        "styles": [("Fusion",)],
        "tracks": [("", "Side one", ""), ("A1", "Start", "4:05")],
        "track_artists": [("Ann O'Neil", "Guitar", 3, "A1")],
        "videos": [("https://example.org/301", "Start", 245)],
    }


def test_what_came_out_in_one_version_has_the_details_of_that_release(load, query, works):
    # With the number of an album too, as the two are counted apart at Discogs
    works({15: 10}, kind="release")
    fake_discogs.DISCOGRAPHY.append(fake_discogs._by_solo(15, "Album 15", has=5))

    load(14)

    assert query("SELECT type, name_genre FROM album_genres ORDER BY ALL") == [("master", "Jazz"), ("master", "Rock"), ("release", "Rock")]
    # It is no record of the collection
    assert query("SELECT id_release FROM release") == [(14,)]


def test_an_answer_with_almost_nothing_in_it_counts(asked, query, works, monkeypatch):
    works({301: 10})
    monkeypatch.setattr(fake_discogs, "_album", lambda id_master: {"id": id_master, "title": "Album", "genres": ["Jazz"]})

    assert asked(14) == [301]

    assert query("SELECT name_genre FROM album_genres") == [("Jazz",)]
    assert asked(14) == []


def test_an_album_you_buy_keeps_its_details_and_is_not_asked_for(asked, query, works):
    works({301: 10, 116: 5})
    assert asked(14) == [301, 116]

    # A version of 116
    assert asked(14, 16) == []
    assert query("SELECT COUNT(*) FROM album WHERE id_album = 116") == [(1,)]


@pytest.mark.parametrize("address", ["/masters/304", "/masters/302"])
def test_a_load_that_stops_goes_on_and_does_not_do_more(load, asked, query, app_dir, works, limit, address):
    works({301: 10, 302: 500, 304: 7000})
    limit(2)
    load(14)
    whole = everything(query)
    close_database(str(app_dir / "collection.db"))
    for file in app_dir.glob("collection*"):
        file.unlink()

    with pytest.raises(Stopped):
        load(14, before=stop_at(address))
    again = asked(14)

    assert again == ([304, 302] if address.endswith("304") else [302])
    assert everything(query) == whole


@pytest.mark.parametrize("table", ["album_tracks", "album"])
def test_an_album_that_was_stored_halfway_is_not_there_twice(load, query, monkeypatch, works, table):
    works({301: 10})
    store = DBStorage.store_append

    def stop(self, df, name_table):
        if name_table == table:
            raise Stopped
        store(self, df, name_table)

    with monkeypatch.context() as patch:
        patch.setattr(DBStorage, "store_append", stop)
        with pytest.raises(Stopped):
            load(14)
    load(14)

    counts = [query(f"SELECT COUNT(*) FROM {name}")[0][0] for name in ("album", "album_genres", "album_tracks", "album_videos")]
    assert counts == [1, 2, 2, 1]


@pytest.mark.parametrize(
    ("error", "again"),
    [
        (MalformedResponseError(200, b"<html>"), True), (HTTPError("Server error", 500), True),
        (HTTPError("Log in first", 401), True), (HTTPError("Not found", 404), False),
    ],
)
def test_what_discogs_failed_to_give_is_asked_for_again(asked, query, works, error, again):
    works({301: 10, 302: 5})

    def fail(url):
        if url.endswith("/masters/301"):
            raise error

    asked(14, before=fail)
    assert query("SELECT id_album, is_known FROM album ORDER BY 1") == ([(302, True)] if again else [(301, False), (302, True)])

    assert asked(14) == ([301] if again else [])


def test_no_connection_does_not_hold_up_the_load(load, query, works):
    works({301: 10})

    def fail(url):
        if "/masters/" in url:
            raise RequestsConnectionError

    load(14, before=fail)

    assert query("SELECT count(*) FROM collection_items") == [(1,)]
    assert query("SELECT count(*) FROM album") == [(0,)]


def test_the_page_shows_how_far_the_albums_are(load, works):
    works({301: 10, 302: 5})

    told = [state["meta"] for state in load(14) if state["meta"]["step"] == "albums"]

    assert [(state["artist"], state["artists"], state["now"]) for state in told[1:]] == [(1, 2, "Album 301"), (2, 2, "Album 302")]
