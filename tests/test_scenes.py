"""Tests for the scenes: which people make one, and the pages that show them."""

import re

import pytest

from db_operations import DBStorage


@pytest.fixture
def scenes(app_dir):
    from app_explorer.discogs_extractor.scenes import scenes

    return scenes


@pytest.fixture
def studio(records, app_dir):
    """Three albums by three artists in 1990, with the same four players, and one by another with none of them.

    Player 204 is on two of them, so they are not on the most.
    """
    records(
        (3000, [100], ["Soul"], [201, 202, 203, 204]), (3001, [101], ["Soul"], [201, 202, 203, 204]),
        (3002, [102], ["Soul"], [201, 202, 203]), (3003, [103], ["Dub"], [205]),
    )

    def run(*statements: str) -> None:
        """Changes the database and looks for the scenes again."""
        from app_explorer.discogs_extractor.derive_scenes import DeriveScenes

        db = DBStorage(str(app_dir / "collection.db"))
        # The one who is on every record of the made-up Discogs would be in it too
        for sql in ("DELETE FROM release_track_artists", *statements):
            db.execute_sql(sql)
        DeriveScenes(file_db=str(app_dir / "collection.db")).process()

    run()
    return run


def together(*albums: tuple) -> tuple:
    """Albums as `scenes` wants them, each with its year, who it is by and who plays on it."""
    return (
        {i: set(who) for i, (_, _, who) in enumerate(albums)},
        {i: {by} for i, (_, by, _) in enumerate(albums)},
        {i: year for i, (year, _, _) in enumerate(albums) if year},
    )


FOUR = (1, 2, 3, 4)


def test_four_people_on_albums_by_three_artists_are_a_scene(scenes):
    [found] = scenes(*together((1970, 50, FOUR), (1968, 51, FOUR), (1971, 52, (1, 2, 3)), (1970, 53, (1, 9))))

    # Those on the most albums first, and the albums by year. The last has too few of them
    assert found["people"] == [1, 2, 3, 4]
    assert found["albums"] == [1, 0, 2]
    assert set(found["artists"]) == {50, 51, 52}


@pytest.mark.parametrize("albums", [
    # A band: all of its albums are by one artist
    [(1970 + i, 50, FOUR) for i in range(5)],
    # A band with a guest appearance on two others
    [*((1970 + i, 50, FOUR) for i in range(5)), (1971, 51, FOUR), (1972, 52, FOUR)],
    # Years apart
    [(1960, 50, FOUR), (1975, 51, FOUR), (1990, 52, FOUR)],
    # Without a year
    [(None, 50, FOUR), (None, 51, FOUR), (None, 52, FOUR)],
    # Three people, two albums, or two artists
    [(1970, 50 + i, (1, 2, 3)) for i in range(4)],
    [(1970, 50, FOUR), (1970, 51, FOUR)],
    [(1970, 50, FOUR), (1970, 51, FOUR), (1971, 50, FOUR), (1971, 51, FOUR)],
    # An album with so many on it that it says nothing
    [(1970, 50 + i, range(41)) for i in range(4)],
    [],
])
def test_what_is_no_scene(scenes, albums):
    assert scenes(*together(*albums)) == []


def test_a_band_that_plays_with_others_can_be_one(scenes):
    own = [(1970 + i, 50, FOUR) for i in range(3)]

    [found] = scenes(*together(*own, *((1970, 51 + i, FOUR) for i in range(3))))
    assert len(found["albums"]) == 6


def test_the_same_collection_gives_the_same_scenes(scenes):
    albums = [(1960 + i % 9, 500 + i % 7, {(i * 3 + k * k) % 40 for k in range(6)}) for i in range(80)]
    first = scenes(*together(*albums))

    assert first and all(scenes(*together(*albums)) == first for _ in range(3))
    people = [person for scene in first for person in scene["people"]]
    assert len(people) == len(set(people))


def ids(page: str, kind: str) -> list:
    return [int(id_) for id_ in re.findall(rf'href="/{kind}/(\d+)"', page)]


def test_a_scene_has_its_people_and_its_records(studio, client):
    overview = client.get("/scenes").text
    assert ids(overview, "scene") == [201]
    assert "Player 201, Player 202 and Player 203" in overview
    assert "4 people on 3 of your albums, mostly from 1990" in overview and "With Player 100, Player 101 and Player 102" in overview

    page = client.get("/scene/201").text
    people, records = (page.partition(f'id="{part}"')[2].partition("</section>")[0] for part in ("people", "records"))
    assert ids(people, "person") == [201, 202, 203, 204]
    assert "Drums · 2 albums" in people
    assert ids(records, "collection_item") == [3000, 3001, 3002]
    assert "Player 201, Player 202, Player 203, Player 204" in records
    assert page.count('class="tape-track"') == 4 and page.count('class="tape-block"') == 11
    # What its links lead to is there
    assert client.get("/person/204").status_code == client.get("/collection_item/3000").status_code == 200


def test_a_scene_does_not_play_with_an_artist_without_a_name(app_dir):
    from app_explorer.analytics.scenes import _artists

    by = [(355, "Unknown Artist"), (194, "Various"), (100, "Ann (2)")]

    assert _artists([{"artists": [{"id_artist": id_, "name_artist": name}]} for id_, name in by]) == ["Ann"]


def test_someone_else_of_the_scene_leads_to_it(studio, client):
    answer = client.get("/scene/204")

    assert (answer.status_code, answer.headers["Location"]) == (302, "/scene/201")


def test_who_and_what_is_in_a_scene_leads_to_it(studio, client):
    pages = {kind: re.findall(r"\d+", " ".join(map(str, some))) for kind, some in {
        "person": range(201, 206), "collection_item": range(3000, 3004), "artist": range(100, 104),
    }.items()}
    leading = {
        (kind, int(id_)) for kind, some in pages.items() for id_ in some if ids(client.get(f"/{kind}/{id_}").text, "scene") == [201]
    }

    # Not the one outside it, their record, or who the records are by
    assert leading == {("person", id_) for id_ in range(201, 205)} | {("collection_item", id_) for id_ in range(3000, 3003)}
    assert "Player 201, Player 202 and Player 203</b></a>, <span class=\"text-nowrap\">1990<" in client.get("/person/204").text


def test_an_artist_with_a_page_and_another_pressing_lead_to_the_scene(studio, client):
    studio(
        "UPDATE release_credits SET id_artist = 100 WHERE id_artist = 204",
        "UPDATE collection_items SET id_master = 77 WHERE id_release IN (3002, 3003)",
        "UPDATE release SET id_master = 77 WHERE id_release IN (3002, 3003)",
    )

    assert client.get("/person/100").headers["Location"] == "/artist/100"
    for page in ("/artist/100", "/collection_item/3003"):
        [id_scene] = ids(client.get(page).text, "scene")
        assert client.get(f"/scene/{id_scene}").status_code == 200


def test_a_record_can_be_in_two_scenes(studio, client, app_dir):
    # The largest first
    for sql in (
        "INSERT INTO scene SELECT 205, 9, 1980, 1984",
        "INSERT INTO scene_person SELECT 205, 205, 0, 9",
        "INSERT INTO scene_album SELECT 205, id_release, 0, year, people FROM scene_album WHERE id_release = 3000",
    ):
        DBStorage(str(app_dir / "collection.db")).execute_sql(sql)
    page = client.get("/collection_item/3000").text

    assert ids(page, "scene") == [205, 201]
    assert "Player 205</b></a>, <span class=\"text-nowrap\">1980–1984<" in page


def test_a_scene_that_went_says_so(studio, client):
    assert "Scenes</a>" in client.get("/people").text
    studio("DELETE FROM release_credits WHERE id_release = 3002")

    answer = client.get("/scene/201")
    assert answer.status_code == 404 and "This scene is not there any more" in answer.text
    assert "/scenes" not in answer.text and "Scenes</a>" not in client.get("/people").text
    assert "There are no scenes in your collection" in client.get("/scenes").text


def test_a_database_from_before_the_scenes_has_none(studio, client, app_dir):
    for table in ("scene", "scene_person", "scene_album"):
        DBStorage(str(app_dir / "collection.db")).execute_sql(f"DROP TABLE {table}")

    assert "Scenes</a>" not in client.get("/connections").text
    assert client.get("/scenes").status_code == 200 and client.get("/scene/201").status_code == 404
    assert client.get("/person/201").status_code == client.get("/collection_item/3000").status_code == 200


def test_the_instrument_can_come_from_another_pressing(studio, client):
    studio(
        "UPDATE collection_items SET id_master = 77 WHERE id_release IN (3002, 3003)",
        "UPDATE release SET id_master = 77 WHERE id_release IN (3002, 3003)",
        "UPDATE release_credits SET id_release = 3003, role = 'Bass' WHERE id_release = 3002 AND id_artist = 203",
    )
    page = client.get("/scene/201").text

    assert "Drums, Bass · 3 albums" in page.partition('id="people"')[2]
    assert ids(page.partition('id="records"')[2], "collection_item") == [3000, 3001, 3002]
