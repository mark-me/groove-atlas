"""Tests for the duos: who played together for one artist after another, and their page."""

import re

import pytest

from db_operations import DBStorage


@pytest.fixture
def duos(app_dir):
    from app_explorer.analytics.duos import duos

    return duos


@pytest.fixture
def played(records, app_dir):
    """Loads albums, each with its id, who it is by, and who plays what on it.."""

    def run(albums: dict, masters: dict | None = None) -> DBStorage:
        records(*[(id_, by, ["Jazz"], []) for id_, (by, _) in albums.items()])
        db = DBStorage(str(app_dir / "collection.db"))
        for table in ("release_track_artists", "release_credits", "artist_members", "artist_groups"):
            db.execute_sql(f"DELETE FROM {table}")
        for id_release, (_, who) in albums.items():
            for person, role in who.items():
                db.execute_sql(
                    f"INSERT INTO release_credits (id_release, id_artist, name_artist, role) VALUES ({id_release}, {person}, 'Player {person}', '{role}')"
                )
        for id_release, id_master in (masters or {}).items():
            for table in ("collection_items", "release"):
                db.execute_sql(f"UPDATE {table} SET id_master = {id_master} WHERE id_release = {id_release}")
        return db

    return run


@pytest.fixture
def found(app_dir):
    """The duos in the database: per pair for how many artists and on how many albums."""
    from app_explorer.analytics import Duos

    def run() -> dict:
        duos = Duos(file_db=str(app_dir / "collection.db")).all(page=1)["duos"]
        return {tuple(one["id_artist"] for one in duo["people"]): (duo["qty_artists"], duo["qty_records"]) for duo in duos}

    return run


def test_a_duo_played_for_three_artists(duos):
    playing = {1: {10, 11, 12}, 2: {10, 11, 12}, 3: {10, 11}, 4: {12, 10}}
    by = {1: {1}, 2: {2}, 3: {3}, 4: {2}}

    # 10 and 12 are on three albums as well, but for two artists
    assert [(duo["pair"], duo["qty_artists"], duo["albums"]) for duo in duos(playing, by, {})] == [((10, 11), 3, {1, 2, 3})]


def test_an_album_by_several_counts_for_one_of_them(duos):
    playing = {album: {10, 11} for album in range(1, 5)}

    assert duos(playing, {1: {1, 2, 3}, 2: {1}, 3: {1}, 4: {1}}, {}) == []
    # Each album can be for another one, whichever goes first
    [duo] = duos(playing, {1: {1, 2, 3}, 2: {1, 2}, 3: {1}, 4: {1}}, {})
    assert duo["qty_artists"] == 3


def test_members_of_a_band_are_no_duo_on_its_records(duos):
    playing = {album: {10, 11, 12} for album in range(1, 5)}
    by = {album: {album} for album in playing}

    # On the first two 10 and 11 are in the band, so two albums are left
    found = duos(playing, by, {1: [{10, 11}], 2: [{10, 11}, {5}]})

    assert {duo["pair"]: duo["qty_artists"] for duo in found} == {(10, 12): 4, (11, 12): 4}


@pytest.mark.parametrize(("qty", "is_duo"), [(25, True), (26, False)])
def test_an_orchestra_makes_no_duos(duos, qty, is_duo):
    playing = {album: set(range(10, 10 + qty)) for album in (1, 2, 3)}

    assert bool(duos(playing, {album: {album} for album in playing}, {})) == is_duo


def test_the_most_artists_first_then_the_most_albums(duos):
    pairs = {(10, 11): (1, 2, 3), (20, 21): (1, 2, 3, 3), (30, 31): (1, 2, 3, 4)}
    playing, by = {}, {}
    for pair, artists in pairs.items():
        for artist in artists:
            by[len(by)] = {artist}
            playing[len(playing)] = set(pair)

    assert [duo["pair"] for duo in duos(playing, by, {})] == [(30, 31), (20, 21), (10, 11)]


def test_the_collection_gives_its_duos(played, found):
    both = {601: "Drums", 602: "Bass"}
    db = played(
        {
            3000: ([500], both), 3001: ([501], both), 3002: ([502], both | {603: "Producer"}),
            # Another pressing of the first album
            3003: ([500], both),
            # By various artists
            3004: ([194], both),
        },
        {3000: 77, 3003: 77},
    )
    assert found() == {(601, 602): (3, 3)}

    # A producer is no player, and members of the band the last one is by are no duo on it
    db.store_rows("artist_members", {"id_artist": "BIGINT", "id_member": "BIGINT", "name_member": "VARCHAR", "url_thumbnail": "VARCHAR"},
                  [(502, 601, "Player 601", ""), (502, 602, "Player 602", "")])
    assert found() == {}


def test_all_names_of_an_artist_are_one(played, found):
    both = {601: "Drums", 602: "Bass"}
    db = played({3000: ([500], both), 3001: ([501], both), 3002: ([502], both)})
    db.store_rows("same_artist", {"id_artist": "BIGINT", "id_one": "BIGINT"}, [(502, 501)])

    assert found() == {}


def test_the_page_has_a_card_for_each(played, client):
    who = {601: "Drums", 602: "Bass", 603: "Piano", 604: "Guitar"}
    played({3000 + i: ([500 + i], who) for i in range(6)})

    page = client.get("/duos").text

    assert "6 duos played together for 3 of your artists or more." in page
    card = page.split('<ul class="duos">')[1].split("</li>")[0]
    assert re.findall(r'href="(/(?:person|instrument|artist)/[^"]+)"', card) == ["/person/601", "/person/602", "/instrument/drums", "/instrument/bass"]
    assert card.count('href="/collection_item/') == 5 and "and 1 more" in card
    # Who has no picture has a letter
    assert card.count('class="duo-letter" aria-hidden="true">P<') == 2
    for path in ("/people", "/instruments"):
        assert '<a class="pill" href="/duos">Duos</a>' in client.get(path).text


def test_the_first_cards_and_then_all_of_them(played, client):
    who = {601 + i: "Drums" for i in range(6)}
    played({3000 + i: ([500 + i], who) for i in range(3)})

    page = client.get("/duos").text
    assert page.count('class="duo-faces"') == 12 and "Show all 15 duos" in page

    assert client.get("/duos?page=1").text.count('class="duo-faces"') == 15


def test_with_too_few_duos_the_choice_is_not_there(played, client):
    played({3000 + i: ([500 + i], {601: "Drums", 602: "Bass"}) for i in range(3)})

    for path in ("/people", "/instruments"):
        assert 'href="/duos"' not in client.get(path).text


def test_without_duos_the_page_says_so(played, client):
    played({3000: ([500], {601: "Drums"})})

    assert "Nobody played together for 3 of your artists" in client.get("/duos").text
