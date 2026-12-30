"""Tests for the albums that are close to each other: how a load finds them, and the page of a record."""

import random
import re

import fake_discogs
import pytest

from db_operations import DBStorage

STYLES = ["Glam", "Hard Rock", "Blues Rock", "Dub", "Roots Reggae", "Hard Bop", "Modal"]


@pytest.fixture
def derive(app_dir):
    """Changes the database and derives what is close again; gives the table."""

    def run(*statements: str) -> list:
        from app_explorer.discogs_extractor.derive_alike import DeriveAlike

        db = DBStorage(str(app_dir / "collection.db"))
        for sql in statements:
            db.execute_sql(sql)
        DeriveAlike(file_db=str(app_dir / "collection.db")).process()
        return db.read_sql("SELECT * FROM album_close ORDER BY id_release, place").to_dicts()

    return run


@pytest.fixture
def records(load, monkeypatch):
    """Loads these records: id, artists, styles, and who plays drums on it."""

    def run(*rows: tuple) -> None:
        found = {id_: (f"Record {id_}", by, ["Rock"], styles, [(i, "Drums") for i in on]) for id_, by, styles, on in rows}
        everyone = {i for _, by, _, on in rows for i in (*by, *on)}
        made_up = {i: (f"Player {i}", [], [], [], 0) for i in everyone if i not in fake_discogs.ARTISTS}
        monkeypatch.setattr(fake_discogs, "ARTISTS", fake_discogs.ARTISTS | made_up)
        monkeypatch.setattr(fake_discogs, "RELEASES", found)
        load(*found)

    return run


def test_styles_that_go_together_are_family_and_others_are_not(app_dir):
    from app_explorer.discogs_extractor.alike import style_kinship

    styles = {i: {"Glam", "Hard Rock"} for i in range(5)} | {i: {"Dub"} for i in range(5, 10)}
    # Hard Bop and Modal are never on one album, but often by one artist
    styles |= {10: {"Hard Bop"}, 11: {"Modal"}, 12: {"Hard Bop"}, 13: {"Modal"}}
    names, kin = style_kinship(styles, {10: {1}, 11: {1}, 12: {2}, 13: {2}} | {i: {100 + i} for i in range(10)})

    def family(one: str, other: str) -> float:
        return kin[names.index(one), names.index(other)]

    assert family("Glam", "Hard Rock") > family("Hard Bop", "Modal") > 0
    assert family("Glam", "Dub") == family("Dub", "Glam") == family("Hard Bop", "Dub") == 0
    assert family("Dub", "Dub") == 1


def test_who_is_rare_counts_for_more_than_who_is_on_many_albums(app_dir):
    from app_explorer.discogs_extractor.alike import alike_by_people

    # 1 is on five albums, 2 on two
    alike = alike_by_people({0: {1, 2}, 1: {1}, 2: {2}, 3: {1}, 4: {1}, 5: {1}}, 8)

    assert alike[0, 2] > alike[0, 1] > 0
    assert alike[0, 6] == alike[0, 0] == 0


def test_every_reason_is_true_and_no_album_is_its_own_neighbour(records, derive, query):
    chance = random.Random(4)
    records(*(
        (3000 + i, [100 + chance.randrange(9)], chance.sample(STYLES, chance.randrange(4)) or None, chance.sample(range(50, 62), chance.randrange(4)))
        for i in range(40)
    ))
    close = derive()

    names = dict(query("SELECT id_artist, name_artist FROM artist UNION SELECT id_artist, name_artist FROM release_credits UNION SELECT id_artist, name_artist FROM release_track_artists"))
    by, on, styles = ({i: set() for i in range(3000, 3040)} for _ in range(3))
    for id_release, id_artist in query("SELECT id_release, id_artist FROM release_artists"):
        by[id_release].add(id_artist)
        on[id_release].add(names[id_artist])
    for id_release, id_artist in query("SELECT id_release, id_artist FROM release_credits UNION SELECT id_release, id_artist FROM release_track_artists"):
        on[id_release].add(names[id_artist])
    for id_release, name in query("SELECT id_release, name_style FROM release_styles"):
        styles[id_release].add(name)

    assert len(close) > 100
    assert {len(row["related"]) for row in close} == {0, 2}
    for row in close:
        one, other = row["id_release"], row["id_release_other"]
        assert row["people"] or row["styles"] or row["related"]
        assert len(row["people"]) <= 3 and set(row["people"]) <= on[one] & on[other]
        assert len(row["styles"]) <= 3 and set(row["styles"]) <= styles[one] & styles[other]
        assert bool(row["styles"]) == bool(styles[one] & styles[other])
        if row["related"]:
            assert row["related"][0] in styles[one] and row["related"][1] in styles[other]
        assert not by[one] & by[other]
    for id_release in by:
        others = [row["id_release_other"] for row in close if row["id_release"] == id_release]
        artists = [artist for other in others for artist in by[other]]
        assert len(others) == len(set(others)) <= 4
        assert max((artists.count(artist) for artist in artists), default=0) <= 2

    # The same collection, with its rows in another order
    tables = ("collection_items", "release_styles", "release_artists", "release_credits", "release_track_artists")
    assert derive(*(f"CREATE OR REPLACE TABLE {t} AS SELECT * FROM {t} ORDER BY hash(id_release) DESC" for t in tables)) == close


def test_two_pressings_are_one_album_that_opens_the_first(records, derive):
    records((3000, [1], ["Glam"], [50]), (3001, [2], ["Glam"], [50]), (3002, [2], ["Glam"], [50]), (3003, [5], ["Dub"], []))
    close = derive(
        "UPDATE collection_items SET id_master = 9 WHERE id_release IN (3001, 3002)",
        "UPDATE collection_items SET date_added = '2020-01-0' || (3005 - id_release) || 'T00:00:00'",
    )

    others = {id_: [row["id_release_other"] for row in close if row["id_release"] == id_] for id_ in range(3000, 3004)}
    assert others == {3000: [3002], 3001: [3000], 3002: [3000], 3003: []}


@pytest.mark.parametrize("rows", [
    [(3000, [1], ["Glam"], [50])],
    [(3000, [1], None, []), (3001, [2], None, [])],
    [(3000, [194], ["Glam"], [355]), (3001, [118760], None, [355])],
])
def test_a_collection_without_anything_in_common_has_nothing_close(records, derive, client, rows):
    records(*rows)

    assert derive("DELETE FROM release_track_artists") == []
    page = client.get("/collection_item/3000")
    assert page.status_code == 200 and 'id="close"' not in page.text


def test_the_page_says_what_is_close_and_why(records, derive, client):
    records(
        (3000, [1], ["Glam"], [50]), (3001, [2], ["Glam", "Hard Rock"], [50]), (3002, [5], ["Hard Rock"], []),
        (3003, [7], ["Dub"], []), (3004, [2], ["Glam", "Hard Rock"], []), (3005, [7], ["Dub"], []),
        (3006, [194], ["Glam"], []), (3007, [7], ["Dub"], []),
    )
    derive("DELETE FROM release_track_artists")

    page = client.get("/collection_item/3000").text
    part = page.partition('<section id="close"')[2].partition("</section>")[0]
    found = {
        int(id_): (by, why)
        for id_, by, why in re.findall(r'collection_item/(\d+)">.*?</a><span>([^<]*)</span><span>([^<]*)</span>', part)
    }

    assert found == {
        3001: ("Other Band", "Both with Player 50 · Both Glam"),
        3004: ("Other Band", "Both Glam"),
        3006: ("Various", "Both Glam"),
        3002: ("Solo", "Glam is close to Hard Rock"),
    }
    # What is close is not there again below it
    assert not re.findall(r"collection_item/300[1246]", page.partition('<section id="alike"')[2])


@pytest.mark.parametrize(("names", "expected"), [(["A"], "A"), (["A", "B"], "A and B"), (["A", "B", "C"], "A, B and C")])
def test_the_names_in_a_reason_read_as_a_sentence(app_dir, names, expected):
    from app_explorer.analytics.releases import _reasons

    assert _reasons(names, [], []) == [f"Both with {expected}"]


def test_the_page_opens_before_a_load_has_found_them(load, client, app_dir):
    load(11, 12)
    DBStorage(str(app_dir / "collection.db")).execute_sql("DROP TABLE album_close")

    assert client.get("/collection_item/12").status_code == 200
