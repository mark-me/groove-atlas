"""Tests for the names that are of one artist: which count as one, and what follows from it."""

from collections import Counter

import pytest


@pytest.fixture
def one_each(app_dir):
    from app_explorer.discogs_extractor.same_artist import one_each

    def run(aliases: list, members: dict | None = None, groups: tuple = (), named_after: dict | None = None, on: dict | None = None) -> dict:
        return one_each(aliases, members or {}, set(groups), named_after or {}, Counter(on or {}))

    return run


@pytest.fixture
def two_names(records, app_dir):
    """Four albums with the same four players, by 100, 101 and 102. The last two are names of one person, and 101 is on the most.

    Those have the same song, and there is one more album that has nothing with them. The one who is on every record of the made-up Discogs is not on them.
    """
    records(
        (3000, [100], ["Folk"], [201, 202, 203, 204]), (3001, [101], ["Folk"], [201, 202, 203, 204]),
        (3002, [101], ["Folk"], [201, 202, 203, 204]), (3003, [102], ["Folk"], [201, 202, 203, 204]),
        (3004, [103], ["Dub"], [205]),
    )

    def run(*statements: str) -> None:
        from app_explorer.discogs_extractor.derive import DiscogsDerive
        from db_operations import DBStorage

        db = DBStorage(str(app_dir / "collection.db"))
        for sql in (
            "DELETE FROM release_track_artists", "DELETE FROM release_tracks", "DELETE FROM artist_aliases",
            "INSERT INTO release_tracks (id_release, position, title) SELECT id_release, '1', 'Some Darkness' FROM collection_items WHERE id_release < 3004",
            *statements,
        ):
            db.execute_sql(sql)
        derive = DiscogsDerive(file_db=str(app_dir / "collection.db"))
        for step in (derive.same_artist, derive.alike, derive.universe, derive.scenes, derive.families, derive.songs):
            step.process()

    return run


ALIAS = "INSERT INTO artist_aliases (id_artist, id_alias, name_alias) VALUES (102, 101, 'Artist 101')"


def test_names_are_one_from_either_side_and_through_a_third(one_each):
    # The one on the most albums, and of as many the lowest id
    assert one_each([(1, 2), (3, 2)], on={1: 1, 3: 4}) == {1: 3, 2: 3}
    assert one_each([(2, 1)], on={1: 2, 2: 2}) == {2: 1}
    assert one_each([(3, 2), (1, 2)], on={1: 1, 3: 4}) == one_each([(1, 2), (3, 2)], on={1: 1, 3: 4})


def test_the_members_of_a_group_stay_different_people(one_each):
    # 10 is another name of both 1 and 2, who are in it: it is of neither
    assert one_each([(1, 10), (2, 10)], members={10: {1, 2}}, on={1: 3, 2: 3, 10: 1}) == {}
    # Two names of a group are one, and its members are not
    assert one_each([(10, 11)], members={10: {1, 2}, 11: {1, 2}}, on={1: 3, 10: 1, 11: 2}) == {10: 11}


def test_a_group_that_is_another_name_of_one_person_is_that_person(one_each):
    # As Palace is of Will Oldham, who is in it with others
    assert one_each([(1, 2), (1, 10)], members={10: {1, 5}}, on={1: 2, 2: 5, 10: 9}) == {1: 2, 10: 2}
    # And a group named after someone, with its own other name
    assert one_each([(10, 11)], members={10: {1, 5}}, groups=(11,), named_after={10: 1}, on={1: 1, 10: 4, 11: 1}) == {10: 1, 11: 1}


def test_a_group_does_not_get_a_name_that_is_on_no_record(one_each):
    # Such as "The Easy Cure", of which nobody knows that it is a group
    assert one_each([(10, 1)], groups=(10,), on={10: 3}) == {1: 10}
    # Nor one of someone who is nowhere in it, and on fewer records
    assert one_each([(10, 1)], groups=(10,), on={10: 3, 1: 1}) == {1: 10}


def test_someone_with_two_names_is_on_the_albums_once(two_names, app_dir):
    from app_explorer.discogs_extractor.albums import Albums

    two_names(ALIAS)

    albums = Albums(file_db=str(app_dir / "collection.db"))
    number = albums.album_of[3003]
    assert albums.leaders()[number] == {101} and albums.artists[number] == {102}
    assert 101 in albums.players()[number] and 102 not in albums.players()[number]
    assert 101 in albums.people[number] and 102 not in albums.people[number]


def test_albums_under_two_names_are_by_one_artist_for_the_scenes(two_names, query):
    two_names()
    assert query("SELECT qty_albums FROM scene") == [(4,)]

    # Now they are by two artists, and a scene needs three
    two_names(ALIAS)
    assert query("SELECT * FROM scene") == []


def test_someone_is_in_a_scene_once_and_each_name_leads_to_it(two_names, query, client):
    # 201 is 209 on one of the records
    two_names(
        "UPDATE release_credits SET id_artist = 209, name_artist = 'Other Name' WHERE id_artist = 201 AND id_release = 3003",
        "INSERT INTO artist_aliases (id_artist, id_alias, name_alias) VALUES (209, 201, 'Someone')",
    )

    assert query("SELECT id_artist, qty_albums FROM scene_person WHERE id_artist IN (201, 209)") == [(201, 4)]
    [(id_scene,)] = query("SELECT id_scene FROM scene")
    page = client.get("/scene/209", follow_redirects=True)
    assert page.status_code == 200 and page.request.path == f"/scene/{id_scene}"
    # What they did under the other name is there too
    assert "Drums" in page.text


def test_a_song_under_two_names_is_not_by_others(two_names, query):
    two_names()
    assert query("SELECT qty_albums, qty_artists FROM song") == [(4, 3)]

    two_names(ALIAS)
    assert query("SELECT qty_albums, qty_artists FROM song") == [(4, 2)]

    # And without the album by someone else it is no song by others at all
    two_names(ALIAS, "DELETE FROM release_tracks WHERE id_release = 3000")
    assert query("SELECT * FROM song") == []


def test_close_to_it_does_not_have_the_same_artist_under_another_name(two_names, query):
    two_names()
    assert (3003,) in query("SELECT id_release_other FROM album_close WHERE id_release = 3001")

    two_names(ALIAS)
    assert query("SELECT id_release_other FROM album_close WHERE id_release = 3001") == [(3000,)]


def test_a_career_goes_on_under_another_name(two_names, app_dir, monkeypatch):
    from app_explorer.analytics.career import galaxies_of
    from app_explorer.analytics.people import People
    from db_operations import DBStorage

    file_db = str(app_dir / "collection.db")
    two_names(
        "INSERT INTO artist_aliases (id_artist, id_alias, name_alias) VALUES (209, 201, 'Someone')",
        "UPDATE release_credits SET id_artist = 209, name_artist = 'Other Name' WHERE id_artist = 201 AND id_release IN (3002, 3003)",
    )
    # Two galaxies, and in each two of the albums
    db = DBStorage(file_db)
    db.execute_sql("UPDATE album_place SET id_galaxy = CASE WHEN id_release IN (3000, 3003) THEN 1 ELSE 2 END")
    db.execute_sql("DELETE FROM galaxy")
    db.execute_sql("INSERT INTO galaxy (id_galaxy, names_artist, names_style, qty_albums) VALUES (1, ['A'], ['Folk'], 2), (2, ['B'], ['Folk'], 2)")

    # Neither name is on enough albums by itself
    monkeypatch.setattr("app_explorer.analytics.career.ALBUMS", 4)
    found = [galaxies_of(file_db, id_, People(file_db=file_db).person(id_)) for id_ in (201, 209)]
    assert all(one and len(one["tracks"]) == 2 and one["qty_off"] == 0 for one in found)


def test_an_evening_does_not_go_from_someone_to_themselves(two_names, app_dir):
    from app_explorer.analytics.evening import Evening

    two_names(ALIAS)

    db = Evening(file_db=str(app_dir / "collection.db"))
    assert db.between(101, 102)["why_not"] == "same"


def test_a_database_from_before_this_has_every_name_by_itself(two_names, app_dir, client):
    from app_explorer.discogs_extractor.albums import Albums
    from db_operations import DBStorage

    two_names(ALIAS)
    db = DBStorage(str(app_dir / "collection.db"))
    db.execute_sql("DROP TABLE same_artist")

    assert Albums(file_db=str(app_dir / "collection.db")).one == {}
    assert client.get("/artist/102").status_code == 200
