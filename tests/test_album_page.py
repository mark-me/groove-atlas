"""Tests for the page of an album that is missing. Artist 5 misses the masters 201 and 202, and release 203."""

import datetime as dt
import re

import fake_discogs
import pytest

from db_operations import DBStorage


@pytest.fixture
def execute(app_dir):
    return lambda sql: DBStorage(str(app_dir / "collection.db")).execute_sql(sql)


@pytest.fixture
def credit(execute):
    """Puts someone on the tracks of album 202."""

    def run(id_artist: int, role: str, name: str = "Someone") -> None:
        execute(
            "INSERT INTO album_track_artists (type, id_album, id_artist, name_artist, role) "
            f"VALUES ('master', 202, {id_artist}, '{name}', '{role}')"
        )

    return run


def known(page: str) -> dict:
    """Who is on the page: what is said about them, and the records of theirs, by where they lead."""
    part = page.partition('<section id="people"')[2].partition("</section>")[0]
    return {
        re.search(r'<div class="players-who"><a href="([^"]+)"', one)[1]: (
            re.search(r"<span>(.*?)</span>", one, re.S)[1],
            [int(id_) for id_ in re.findall(r'href="/collection_item/(\d+)"', one)],
        )
        for one in part.split("<li>")[1:]
    }


def test_the_page_has_what_the_load_stored(load, client):
    load(14)

    page = client.get("/album/master/202").text

    assert "<h1>Well known</h1>" in page and '<a href="/artist/5">Solo</a>' in page
    assert 'src="primary-202.jpg"' in page
    assert "<p>1990</p>" in page and "5,000 people have it" in page
    assert re.findall(r'class="opener-label"[^>]*>([^<]+)<', page) == ["Jazz", "Rock", "Fusion"]
    tracks = page.partition('<section id="tracks"')[2]
    assert "Side one" in tracks and "<b>Start</b><span>4:05</span>" in tracks
    assert 'href="https://example.org/202"' in tracks and "Listen to 1 video<" in page
    assert 'href="https://www.discogs.com/master/202" target="_blank"' in page


def test_only_a_genre_you_have_leads_to_its_station(load, client):
    load(13, 14)  # Record 13 is jazz

    page = client.get("/album/master/202").text

    assert re.findall(r'<a class="opener-label" href="([^"]+)"', page) == ["/collection_items?genre=Jazz"]


def test_the_artist_and_who_plays_on_it_are_there_with_your_records(load, credit, client):
    load(11, 12, 14)
    credit(3, "Vocals, Written-By")

    page = client.get("/album/master/202").text

    # 3 plays guitar on it already, and is on all three records, without being an artist of yours. The
    # one by Solo is only counted
    assert known(page) == {
        "/artist/5": ("on 1 album of yours", [14]),
        "/person/3": ("Guitar, Vocals · on 3 albums of yours", [11, 12]),
    }
    for address in known(page):
        assert client.get(address).status_code == 200


def test_who_you_do_not_know_or_did_not_play_is_not_there(load, credit, client):
    load(11, 14)
    credit(4, "Artwork")
    credit(77, "Drums")
    credit(0, "Drums")
    credit(194, "Performer")

    assert set(known(client.get("/album/master/202").text)) == {"/artist/5", "/person/3"}


def test_records_by_the_artist_of_the_album_are_counted_but_not_shown_with_who_plays(load, execute, client):
    load(11, 14)
    execute("UPDATE release_artists SET id_artist = 5 WHERE id_release = 11")

    found = known(client.get("/album/master/202").text)

    assert found["/person/3"] == ("Guitar · on 2 albums of yours", [])
    assert found["/artist/5"] == ("on 2 albums of yours", [11, 14])


def test_an_artist_who_plays_on_their_own_album_is_there_once(load, credit, client):
    load(14)
    credit(5, "Piano")

    assert known(client.get("/album/master/202").text)["/artist/5"] == ("Piano · on 1 album of yours", [14])


def test_a_part_without_anything_is_left_out(load, execute, client):
    load(14)
    for table in ("genres", "styles", "tracks", "track_artists", "videos"):
        execute(f"DELETE FROM album_{table}")
    execute("UPDATE artist_masters SET year = 0, qty_has = NULL")

    page = client.get("/album/master/202").text

    assert "<h1>Well known</h1>" in page and "Not in your collection.</p>" in page
    assert 'id="tracks"' not in page and "Listen to" not in page and "opener-labels" not in page


def test_an_album_without_details_leads_to_discogs(load, execute, client):
    load(14)
    execute("DELETE FROM album WHERE id_album = 202")
    execute("UPDATE album SET is_known = false WHERE id_album = 201")

    for id_album in (201, 202):
        assert client.get(f"/album/master/{id_album}").location == f"https://www.discogs.com/master/{id_album}"


def test_a_database_from_before_the_details_leads_to_discogs(load, execute, client):
    load(14)
    execute("DROP TABLE album")

    assert client.get("/album/master/202").location == "https://www.discogs.com/master/202"
    assert 'href="/album/' not in client.get("/discover").text


def test_the_cover_from_before_it_was_kept_is_that_of_the_list(load, execute, client):
    load(14)
    execute("UPDATE artist_masters SET url_thumb = 'small.jpg'")
    execute("ALTER TABLE album DROP COLUMN url_cover")

    assert 'src="small.jpg"' in client.get("/album/master/202").text


@pytest.mark.parametrize(("address", "record"), [
    # An album, by the version of it that you have, and a release that is the record itself
    ("/album/master/114", 14), ("/album/release/14", 14),
])
def test_an_album_you_have_by_now_leads_to_your_record(load, client, address, record):
    load(14)

    assert client.get(address).location == f"/collection_item/{record}"


def test_an_album_you_buy_leads_to_the_record_after_the_next_load(load, monkeypatch, client):
    monkeypatch.setattr(fake_discogs, "DISCOGRAPHY", [fake_discogs._by_solo(114, "Fourth"), fake_discogs._by_solo(112, "Second", has=10)])
    load(14)
    assert client.get("/album/master/112").status_code == 200

    load(12, 14)

    assert client.get("/album/master/112").location == "/collection_item/12"


@pytest.mark.parametrize("address", ["/album/master/999", "/album/release/202", "/album/label/202", "/album/master/x"])
def test_an_album_that_no_artist_of_yours_made_is_not_found(load, client, address):
    load(14)

    assert client.get(address).status_code == 404


def test_every_list_of_what_you_miss_opens_the_page_or_else_discogs(load, execute, client):
    load(14)
    execute("DELETE FROM album WHERE id_album = 201")

    radar, listed = client.get("/discover").text.split('<section id="radar"')[1].split("</section>", 1)
    for part in (radar, listed, client.get("/artist/5?work=miss").text, client.get("/collection_item/14").text):
        assert re.search(r'href="/album/master/202"(?! target)', part)
        assert 'href="https://www.discogs.com/master/201" target="_blank" rel="noopener"' in part
        assert "discogs.com/master/202" not in part and 'href="/album/master/201"' not in part


@pytest.mark.parametrize(("day", "address"), [
    (dt.date(2026, 12, 31), r"/album/master/20[12]"),
    # Of this one Discogs gives no details, so it has no page here
    (dt.date(2027, 1, 1), "https://www.discogs.com/release/203"),
])
def test_the_card_of_today_opens_the_page(load, client, web, monkeypatch, day, address):
    monkeypatch.setattr(web, "today", lambda: day)
    load(14)

    today = client.get("/").text.partition('id="today"')[2]

    assert re.search(rf'<h3><a href="{address}"', today)
