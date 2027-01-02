"""Tests for the sentence on the first page about what you may not know of your collection."""

import datetime as dt
import html
import re
from collections import Counter

import pytest
from fake_discogs import COMPANIES, FORMATS

from db_operations import DBStorage

DAY = dt.date(2027, 1, 2)
VAN_GELDER, HAARLEM = (900, "Van Gelder Studio, Inc."), (800, "CBS, Haarlem")


@pytest.fixture
def finds(app_dir):
    """The finds by their kind."""
    from app_explorer.analytics.did_you_know import Finds

    def run() -> dict:
        found = {}
        for find in Finds(str(app_dir / "collection.db")).all():
            found.setdefault(find["kind"], []).append(find)
        return found

    return run


@pytest.fixture
def some(app_dir, monkeypatch):
    """Says which finds there are, by how many of each kind, all about record 11."""
    from app_explorer.analytics.did_you_know import Finds

    def run(**kinds: int) -> None:
        made = [
            {"key": f"{kind} {i}", "kind": kind, "text": f"{kind} {i}.", "of": "Songs", "endpoint": "songs", "asked": {}, "records": {11}}
            for kind, qty in kinds.items() for i in range(qty)
        ]
        monkeypatch.setattr(Finds, "all", lambda self: made)

    return run


@pytest.fixture
def shelf(records, app_dir, monkeypatch):
    """Six records by six artists, with the same song, studio, plant and two players, of whom none has a record. All are picture discs."""
    from app_explorer.discogs_extractor.derive_songs import DeriveSongs

    def run(qty: int = 6) -> DBStorage:
        ids = range(3000, 3000 + qty)
        for id_release in ids:
            monkeypatch.setitem(COMPANIES, id_release, [(*VAN_GELDER, "Recorded At"), (*HAARLEM, "Pressed By")])
            monkeypatch.setitem(FORMATS, id_release, [("Vinyl", ["LP", "Picture Disc", "Limited Edition"], None)])
        records(*[(id_release, [510 + i], ["Rock"], []) for i, id_release in enumerate(ids)])
        file_db = str(app_dir / "collection.db")
        db = DBStorage(file_db)
        for table in ("release_tracks", "release_track_artists", "release_credits", "artist_members", "artist_groups", "artist_masters"):
            db.execute_sql(f"DELETE FROM {table}")
        for i, id_release in enumerate(ids):
            db.execute_sql(f"INSERT INTO release_tracks (id_release, position, title, duration) VALUES ({id_release}, 'A1', 'Night And Day', '3:00')")
            for id_artist, role in ((601, "Sitar"), (602, "English Horn"), (603, "Vocals"), (604, "Mastered By"), (700, "Written-By")):
                db.execute_sql(f"INSERT INTO release_credits (id_release, id_artist, name_artist, role) VALUES ({id_release}, {id_artist}, 'Player {id_artist}', '{role}')")
            db.execute_sql(f"UPDATE release SET year = {1972 + i} WHERE id_release = {id_release}")
        DeriveSongs(file_db).process()
        return db

    return run


def part(page: str) -> str:
    return page.partition('<section id="did-you-know"')[2].partition("</section>")[0]


def first(client) -> str:
    """The first page, after it has asked for what it did not wait for."""
    client.get("/?find=")
    return client.get("/").text


def says(page: str) -> str | None:
    found = re.search(r'<p class="find-says">(.*?)</p>', part(page))
    return html.unescape(found[1]) if found else None


def test_each_kind_gives_the_number_of_its_page(shelf, finds, client, web, monkeypatch):
    from flask import url_for

    from app_explorer.analytics import duos

    monkeypatch.setattr(duos, "QTY_LEAST", 1)
    shelf()

    found = finds()

    # As many albums each, so the database gives them in any order
    texts = {kind: sorted(find["text"] for find in some) for kind, some in found.items()}
    plays_on = "plays on six of your albums by others, and you have none under their own name."
    assert texts == {
        "song": ["You have “Night And Day” by six artists."],
        "studio": ["Six of your albums were recorded in the same place: Van Gelder Studio, Inc."],
        "instrument": ["You can hear the English horn on six of your albums.", "You can hear the sitar on six of your albums."],
        "duo": [f"Player {one} and Player {other} played together for six of your artists." for one, other in ((601, 602), (601, 603), (602, 603))],
        # Who only worked on them does not play
        "person": [f"Player {id_} {plays_on}" for id_ in (601, 602, 603)],
        "plant": ["Six of your records come from CBS, Haarlem, all pressed between 1972 and 1977."],
        # There are many limited editions
        "special": ["Six of your records are picture discs."],
    }
    on_page = {
        "song": "6 albums of yours, by 6 artists", "studio": "6 albums of yours were recorded here", "instrument": "On 6 albums of yours",
        "duo": "For 6 artists, on 6 albums", "person": "On 6 of your albums by others", "plant": "6 records of yours were pressed here, from 1972 to 1977",
        "special": "Picture disc 6",
    }
    for kind, some in found.items():
        for find in some:
            with web.app.test_request_context():
                address = url_for(find["endpoint"], **find["asked"])
            page = client.get(address).text
            assert on_page[kind] in " ".join(re.sub("<[^>]+>", "", page).split()), address
            assert "#" not in address or f'id="{address.partition("#")[2]}"' in page
            assert find["records"] == set(range(3000, 3006))


def test_below_the_lowest_number_it_is_no_find(shelf, finds):
    shelf(5)
    assert set(finds()) == {"studio", "instrument", "special"}

    shelf(3)
    assert finds() == {}


def test_an_instrument_on_many_albums_is_not_special(shelf, finds):
    shelf(16)
    assert "instrument" not in finds()


def test_a_plant_has_pressed_all_of_them_before_2000(shelf, finds):
    db = shelf()
    db.execute_sql("UPDATE release SET year = 2000 WHERE id_release = 3000")
    assert "plant" not in finds()

    # Of one without a year nobody knows
    db.execute_sql("UPDATE release SET year = 0 WHERE id_release = 3000")
    db.execute_sql("UPDATE collection_items SET year_released = 0 WHERE id_release = 3000")
    assert "plant" not in finds()


def test_who_has_a_record_of_their_own_is_no_find(shelf, finds):
    db = shelf(7)
    db.execute_sql("UPDATE release_artists SET id_artist = 601 WHERE id_release = 3006")

    assert [find["asked"]["id_artist"] for find in finds()["person"]] == [602, 603]


def test_one_two_and_many_are_written_right(app_dir):
    from app_explorer.analytics import did_you_know as says_of

    assert [says_of.song("Help", qty) for qty in (1, 2, 1234)] == ["You have “Help” by one artist.", "You have “Help” by two artists.", "You have “Help” by 1,234 artists."]
    assert [says_of.studio("Hansa", qty) for qty in (1, 2, 13)] == [
        "One of your albums was recorded in this place: Hansa.", "Two of your albums were recorded in the same place: Hansa.", "13 of your albums were recorded in the same place: Hansa.",
    ]
    assert [says_of.instrument("Fender Rhodes", qty) for qty in (1, 12)] == [f"You can hear the Fender Rhodes on {qty} of your albums." for qty in ("one", "twelve")]
    assert [says_of.duo(["A", "B"], qty) for qty in (1, 3)] == [f"A and B played together for {qty} of your artists." for qty in ("one", "three")]
    assert [says_of.person("A", qty) for qty in (1, 20)] == [f"A plays on {qty} of your albums by others, and you have none under their own name." for qty in ("one", "20")]
    assert says_of.plant("X", 1, 1980, 1980) == "One of your records comes from X, pressed in 1980."
    assert says_of.plant("X", 2, 1980, 1980) == "Two of your records come from X, all pressed in 1980."
    assert [says_of.special("picture-disc", qty) for qty in (1, 2)] == ["One of your records is a picture disc.", "Two of your records are picture discs."]


def test_every_kind_of_special_pressing_is_on_its_page(app_dir):
    from app_explorer.analytics.did_you_know import SPECIAL
    from app_explorer.vinyl import KINDS

    assert SPECIAL.keys() <= KINDS.keys()


@pytest.mark.parametrize("kinds", [{"a": 50, "b": 43, "c": 4, "d": 4}, {"a": 5, "b": 5}, {"a": 6, "b": 3, "c": 3}, {"a": 1, "b": 11, "c": 10}])
def test_all_have_their_turn_and_never_one_kind_two_days_in_a_row(app_dir, kinds):
    from app_explorer.analytics.did_you_know import in_turn

    made = [{"key": f"{kind} {i}", "kind": kind} for kind, qty in kinds.items() for i in range(qty)]
    order = in_turn(made)

    assert Counter(find["key"] for find in order) == Counter(find["key"] for find in made)
    # After the last one the first comes again
    assert all(order[i]["kind"] != order[i - 1]["kind"] for i in range(len(order)))
    assert in_turn(made[::-1]) == order


def test_a_kind_with_more_than_half_of_them_is_there_two_days_in_a_row(app_dir):
    from app_explorer.analytics.did_you_know import in_turn

    assert in_turn([]) == []
    assert len(in_turn([{"key": "a", "kind": "a"}])) == 1
    kinds = [find["kind"] for find in in_turn([{"key": f"{i}", "kind": "a" if i < 9 else "b"} for i in range(12)])]
    assert sum(kind == kinds[i - 1] for i, kind in enumerate(kinds)) == 6


def test_it_is_the_same_all_day_and_another_the_next(load, client, web, some, monkeypatch):
    load(11, 12)
    some(song=6, duo=6)

    seen = []
    for days in range(13):
        monkeypatch.setattr(web, "today", lambda days=days: DAY + dt.timedelta(days))
        seen.append(says(first(client)))
        assert says(client.get("/").text) == seen[-1]
    assert len(set(seen[:12])) == 12
    assert seen[12] == seen[0]


def test_another_one_is_of_another_kind(load, client, some):
    load(11, 12)
    some(song=6, duo=6)
    page = first(client)

    for _ in range(12):
        address = html.unescape(re.search(r'id="another-find" href="([^"#]*)#did-you-know"', part(page))[1])
        before, page = says(page), client.get(address).text
        assert says(page).split()[0] != before.split()[0]


def test_with_one_kind_another_one_is_never_the_same(load, client, some):
    load(11, 12)
    some(song=10)

    assert all(says(client.get("/?find=song+3").text) != "song 3." for _ in range(20))
    # A find that is there no more, as the collection has changed
    assert says(client.get("/?find=song+99").text)


def test_with_too_few_finds_it_is_not_there(load, client, some):
    load(11, 12)
    some(song=9)
    assert says(first(client)) is None

    load(11, 12, 13)
    some(song=10)
    assert says(first(client))


def test_the_page_shows_where_it_is_from_and_the_covers(shelf, client, monkeypatch):
    from app_explorer.analytics import did_you_know, duos

    monkeypatch.setattr(duos, "QTY_LEAST", 1)
    monkeypatch.setattr(did_you_know, "QTY_LEAST", 1)
    shelf()

    text = part(first(client))

    assert re.search(r'<a class="pill is-main" href="/[^"]+">Show me</a>', text)
    assert re.search(r'<p class="find-of">From [A-Z]', text)
    # The first by year, and no more than fit next to each other
    assert re.findall(r'href="/collection_item/(\d+)"', text) == ["3000", "3001", "3002", "3003"]


def test_a_database_of_before_the_companies_has_none_about_them(shelf, finds, client):
    db = shelf()
    for table in ("release_companies", "song", "song_track"):
        db.execute_sql(f"DROP TABLE {table}")
    db.execute_sql("ALTER TABLE release_formats DROP COLUMN terms")

    assert set(finds()) == {"instrument", "person"}
    assert client.get("/?find=").status_code == client.get("/").status_code == 200


def test_the_first_page_does_not_wait_for_it_after_a_load(load, client, monkeypatch):
    from app_explorer.analytics.did_you_know import Finds

    def fail(self):
        raise AssertionError("It is worked out while the page waits")

    load(11, 12)
    with monkeypatch.context() as patch:
        patch.setattr(Finds, "all", fail)
        text = part(client.get("/").text)

    assert 'hx-trigger="load"' in text and 'hx-get="/home?find="' in text
    # Without JavaScript it is a link
    assert 'href="/home?find=#did-you-know"' in text
    # Here there are too few, so what the page gets is nothing
    assert 'id="did-you-know"' not in client.get("/home?find=").text
    assert 'id="did-you-know"' not in client.get("/").text
