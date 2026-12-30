"""Tests for where the albums you miss belong in the universe: their place, and next to which of yours."""

import numpy as np
import pytest

from db_operations import DBStorage


@pytest.fixture
def open_stars(app_dir):
    from app_explorer.discogs_extractor import open_stars

    return open_stars


@pytest.fixture
def alike(app_dir):
    from app_explorer.discogs_extractor import alike

    return alike


@pytest.fixture
def missed(records, app_dir, query):
    """Six albums in two galaxies, the first in two groups. Returns what derives the open stars for these missed albums.

    An album is its type, id, the artists it is by, its styles, and who plays on it.
    """
    records(
        (3000, [100], ["Bop"], [200]), (3001, [101], ["Bop"], [200]), (3002, [102], ["Modal"], [201]), (3003, [103], ["Modal"], [201]),
        (3004, [104], ["Punk"], [202]), (3005, [105], ["Punk"], [202]),
    )
    db = DBStorage(str(app_dir / "collection.db"))
    db.execute_sql("DELETE FROM release_track_artists")
    db.execute_sql("UPDATE album_place SET id_galaxy = IF(id_release < 3004, 4, 7), id_group = IF(id_release IN (3002, 3003), 2, 1)")
    for table in ("artist_masters", "album", "album_styles", "album_track_artists"):
        db.execute_sql(f"DELETE FROM {table}")

    def derive(*albums: tuple) -> tuple[list, list]:
        from app_explorer.discogs_extractor.derive_open_stars import DeriveOpenStars

        for type_album, id_, by, styles, on in albums:
            db.execute_sql(f"INSERT INTO album (type, id_album, is_known) VALUES ('{type_album}', {id_}, true)")
            for artist in by:
                db.execute_sql(f"INSERT INTO artist_masters (id_artist, id_master, title, type, role) VALUES ({artist}, {id_}, 'Missed {id_}', '{type_album}', 'Main')")
            for style in styles:
                db.execute_sql(f"INSERT INTO album_styles VALUES ('{type_album}', {id_}, '{style}')")
            for person, role in on:
                db.execute_sql(f"INSERT INTO album_track_artists (type, id_album, name_artist, role, id_artist) VALUES ('{type_album}', {id_}, 'N', '{role}', {person})")
        DeriveOpenStars(file_db=str(app_dir / "collection.db")).process()
        return (
            query("SELECT type, id_album, id_galaxy, id_group, place FROM open_star ORDER BY id_galaxy, place"),
            query("""SELECT n.id_album, p.id_release, n.people, n.styles, n.related FROM open_star_next n
                INNER JOIN album_place p ON p.id_album = n.id_other ORDER BY n.id_album, n.place"""),
        )

    derive.db = db
    return derive


def test_a_missed_album_is_as_alike_as_it_would_be_when_you_had_it(open_stars, alike):
    people = {0: {1, 2}, 1: {2, 3}, 2: {4}, 3: {1, 2, 3}}
    styles = {0: {"Bop"}, 1: {"Bop", "Modal"}, 2: {"Punk"}, 3: {"Modal"}}
    names, kin = alike.style_kinship(styles, {})

    found_people = open_stars.toward_by_people([people[0]], people, 4)
    found_style = open_stars.toward_by_style([styles[0]], styles, names, kin, 4)

    assert np.allclose(found_people[0, 1:], alike.alike_by_people(people, 4)[0, 1:])
    assert np.allclose(found_style[0, 1:], alike.alike_by_style(styles, names, kin, 4)[0, 1:])


def test_a_missed_album_goes_where_its_people_and_styles_are_and_without_them_nowhere(open_stars):
    toward = np.array([[0.9, 0.8, 0.1], [0, 0, 0.4], [0, 0, 0]])

    assert open_stars.place(open_stars.ties_of(toward, 0.5), np.array([3, 3, 7])).tolist() == [3, 7, -1]
    assert open_stars.place(toward, np.array([-1, -1, -1])).tolist() == [-1, -1, -1]


def test_of_an_artist_one_missed_album_is_shown_next_to_albums_by_others(open_stars):
    toward = np.array([[0.9, 0.5, 0.4], [0.9, 0.6, 0.4], [0.9, 0, 0]])

    by = [{1}, {1}, {1, 2}]
    shown = open_stars.choose(*open_stars.fit(toward, by, {0: {1}, 1: {5}, 2: {6}}), np.array([0, 0, 0]), by)

    assert shown == [{"missed": 1, "part": 0, "next_to": [1, 2]}]


def test_a_missed_album_goes_to_its_galaxy_and_group_and_says_why(missed):
    stars, next_to = missed(("master", 9000, [102], ["Modal"], [(200, "Drums")]), ("release", 9000, [104], ["Punk"], []))

    assert stars == [("master", 9000, 4, 2, 0), ("release", 9000, 7, 1, 0)]
    # By others only: 3002 is by the same artist
    assert (9000, 3003, [], ["Modal"], []) in next_to
    assert (9000, 3000, ["Player 200"], [], []) in next_to
    assert 3002 not in [other for _, other, *_ in next_to]


def test_what_you_have_or_has_no_details_is_no_open_star(missed):
    missed.db.execute_sql("INSERT INTO artist_masters (id_artist, id_master, title, type, role) VALUES (100, 9001, 'No details', 'master', 'Main')")
    missed.db.execute_sql("INSERT INTO album (type, id_album, is_known) VALUES ('master', 9001, false)")

    stars, _ = missed(("release", 3000, [100], ["Bop"], [(200, "Drums")]), ("master", 9002, [101], ["Polka"], []), ("master", 9003, [101], ["Bop"], []))

    # 3000 is in the collection, and nothing by others is like 9002
    assert [star[:2] for star in stars] == [("master", 9003)]


def test_who_only_designed_the_sleeve_is_no_reason(missed):
    stars, _ = missed(("master", 9000, [104], [], [(200, "Design")]))

    assert stars == []


def test_what_is_hidden_is_kept_so_it_can_be_brought_back(missed, app_dir):
    from app_explorer.hidden import hide

    hide(str(app_dir / "collection.db"), {"type": "master", "id": 9000, "title": "Missed", "by": "Player"})

    assert missed(("master", 9000, [102], ["Modal"], []))[0] == [("master", 9000, 4, 2, 0)]


def test_in_blocks_it_finds_the_same(missed, monkeypatch):
    albums = [("master", 9000 + n, [100 + n % 6], [("Bop", "Modal", "Punk")[n % 3]], [(200 + n % 2, "Drums")]) for n in range(9)]
    whole = missed(*albums)
    monkeypatch.setattr("app_explorer.discogs_extractor.derive_open_stars.AT_ONCE", 2)

    assert missed() == whole and len(whole[0]) == 6


def test_a_load_without_anything_missed_makes_empty_tables(missed):
    assert missed() == ([], [])

