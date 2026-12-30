"""Tests for the pictures of the people on the records. Ann, artist 3, plays on each of them."""

import re

import fake_discogs
import pytest
from discogs_client.exceptions import HTTPError, MalformedResponseError
from requests.exceptions import ConnectionError as RequestsConnectionError
from test_loading import Stopped, everything, stop_at

from db_operations import DBStorage, close_database


@pytest.fixture
def play(monkeypatch):
    """Puts musicians on records at Discogs: their id, and those records. Even ids have a picture."""

    def run(records: dict) -> None:
        artists, releases = dict(fake_discogs.ARTISTS), dict(fake_discogs.RELEASES)
        for id_artist, on in records.items():
            artists[id_artist] = (f"Player {id_artist}", [], [], [], 0)
            for id_release in on:
                *rest, credits = releases[id_release]
                releases[id_release] = (*rest, [*credits, (id_artist, "Drums")])
        monkeypatch.setattr(fake_discogs, "ARTISTS", artists)
        monkeypatch.setattr(fake_discogs, "RELEASES", releases)
        give = fake_discogs._artist

        def without_picture(id_artist: int) -> dict:
            data = give(id_artist)
            if id_artist in records and id_artist % 2:
                del data["images"]
            return data

        monkeypatch.setattr(fake_discogs, "_artist", without_picture)

    return run


@pytest.fixture
def limit(monkeypatch):
    return lambda number: monkeypatch.setattr(
        "app_explorer.discogs_extractor.extractor_picture.PICTURES_PER_LOAD", number
    )


@pytest.fixture
def asked(load):
    """Loads, and gives the players who were asked for, in that order."""

    def run(*collection: int, before=lambda url: None) -> list:
        found = []

        def note(url):
            before(url)
            if match := re.search(r"/artists/(\d{2,})$", url):
                found.append(int(match[1]))

        load(*collection, before=note)
        return found

    return run


def with_picture(query) -> list:
    return [id_ for (id_,) in query("SELECT DISTINCT id_artist FROM artist_images WHERE id_artist >= 20 ORDER BY 1")]


def test_who_is_on_several_records_gets_a_picture_the_most_first(load, asked, query, play, limit):
    play({20: [11, 12], 22: [11, 12, 14], 24: [11], 21: [11, 12, 14]})
    limit(3)  # Ann is one of them

    assert asked(11, 12, 14) == [21, 22]
    # Player 21 has none at Discogs, and is not asked for again
    assert asked(11, 12, 14) == [20]
    assert asked(11, 12, 14) == []
    assert with_picture(query) == [20, 22]


def test_who_did_not_make_the_music_gets_none(asked, monkeypatch, play):
    play({20: [11, 12]})
    releases = {
        id_: (*rest, [(who, "Mastered By" if who == 20 else role) for who, role in credits])
        for id_, (*rest, credits) in fake_discogs.RELEASES.items()
    }
    monkeypatch.setattr(fake_discogs, "RELEASES", releases)

    assert asked(11, 12) == []


def test_an_artist_of_the_collection_has_one_already(load, query):
    asked = []
    load(11, 12, 13, before=asked.append)

    assert len([url for url in asked if url.endswith("/artists/3")]) == 1
    assert query("SELECT count(*) FROM picture_asked") == [(0,)]


def test_someone_who_becomes_an_artist_has_each_picture_once(load, query):
    load(11, 12)
    assert query("SELECT id_artist FROM picture_asked") == [(3,)]

    load(11, 12, 13)

    assert query("SELECT count(*) FROM artist_images WHERE id_artist = 3") == [(2,)]


@pytest.mark.parametrize("address", ["/artists/20", "/artists/22"])
def test_a_load_that_stops_goes_on_and_does_not_do_more(load, asked, query, app_dir, play, limit, address):
    play({20: [11, 12, 14], 22: [11, 12], 24: [11, 12]})
    limit(3)  # Ann is one of them
    load(11, 12, 14)
    whole = everything(query)
    close_database(str(app_dir / "collection.db"))
    for file in app_dir.glob("collection*"):
        file.unlink()

    with pytest.raises(Stopped):
        load(11, 12, 14, before=stop_at(address))
    again = asked(11, 12, 14)

    assert again == ([20, 22] if address.endswith("20") else [22])
    assert everything(query) == whole


def test_a_picture_that_was_stored_halfway_is_not_there_twice(load, query, monkeypatch, play):
    play({20: [11, 12]})
    store = DBStorage.store_append

    def stop(self, df, name_table):
        if name_table == "picture_asked":
            raise Stopped
        store(self, df, name_table)

    with monkeypatch.context() as patch:
        patch.setattr(DBStorage, "store_append", stop)
        with pytest.raises(Stopped):
            load(11, 12)
    load(11, 12)

    assert query("SELECT count(*) FROM artist_images WHERE id_artist = 20") == [(2,)]


@pytest.mark.parametrize(
    "error, again",
    [(MalformedResponseError(200, b"<html>"), True), (HTTPError("Server error", 500), True), (HTTPError("Not found", 404), False)],
)
def test_what_discogs_failed_to_give_is_asked_for_again(load, asked, query, play, error, again):
    play({20: [11, 12], 22: [11, 12]})

    def fail(url):
        if url.endswith("/artists/20"):
            raise error

    load(11, 12, before=fail)
    assert with_picture(query) == [22]

    assert asked(11, 12) == ([20] if again else [])


def test_no_connection_does_not_hold_up_the_load(load, query, play):
    play({20: [11, 12]})

    def fail(url):
        if url.endswith("/artists/20"):
            raise RequestsConnectionError

    load(11, 12, before=fail)

    assert query("SELECT count(*) FROM collection_items") == [(2,)]
    assert with_picture(query) == []


def test_the_page_shows_how_far_the_pictures_are(load, play):
    play({20: [11, 12]})

    told = [state["meta"] for state in load(11, 12)]

    assert list(dict.fromkeys(state["step"] for state in told)) == ["start", "value", "records", "pictures", "albums", "connections"]
    assert {(state["artist"], state["artists"], state["now"]) for state in told if state["artist"]} >= {(1, 2, "Ann O'Neil")}


def pictures(page: str) -> dict:
    """The picture before each name in a list of people."""
    return {
        name: url
        for url, name in re.findall(r'<img src="([^"]+)" class="rounded-circle"[^>]*>(?:</td>\s*<td>|\s*<div class="players-who">)<a [^>]*>([^<]+)</a>', page)
    }


def test_the_pages_show_the_pictures(load, client, play):
    play({20: [11, 12], 21: [11, 12], 24: [11]})
    load(11, 12)
    standard = "/static/images/default_artist.png"

    expected = {"Player 20": "primary.jpg", "Player 21": standard}
    assert pictures(client.get("/people").text).items() >= expected.items()
    assert pictures(client.get("/collection_item/11").text).items() >= (expected | {"Player 24": standard}).items()
    assert 'src="primary.jpg"' in client.get("/person/20").text
    assert standard in client.get("/person/21").text


def test_until_then_the_small_picture_of_a_member_counts(load, client, play, app_dir, limit):
    play({20: [11, 12], 22: [11, 12]})
    limit(0)
    load(11, 12)
    DBStorage(str(app_dir / "collection.db")).execute_sql(
        "INSERT INTO artist_members (id_artist, id_member, name_member, url_thumbnail) "
        "VALUES (1, 20, 'Player 20', 'small.jpg'), (1, 22, 'Player 22', '')"
    )

    shown = pictures(client.get("/collection_item/11").text)

    assert (shown["Player 20"], shown["Player 22"]) == ("small.jpg", "/static/images/default_artist.png")
