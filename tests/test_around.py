"""Tests for who is around an artist on their page: a solar system on a wide screen."""

import itertools
import re

import fake_discogs
import pytest


@pytest.fixture
def orbits(load, app_dir):
    """The orbits around an artist: per orbit the names of its parts, with those in it."""

    def run(id_artist: int) -> list:
        from app_explorer.analytics import Around, Artists

        file_db = str(app_dir / "collection.db")
        similar = Artists(file_db=file_db).similar_genre_style(id_artist)
        return Around(file_db=file_db).orbits(id_artist, similar=similar)

    return run


def names(orbits: list) -> list:
    return [{part["name"]: [a["name_artist"] for a in part["artists"]] for part in orbit["parts"]} for orbit in orbits]


@pytest.fixture
def band(monkeypatch):
    """Makes artist 1 a group of this many more members, each with that many records."""

    def run(members: dict) -> list:
        artists, releases = dict(fake_discogs.ARTISTS), dict(fake_discogs.RELEASES)
        name, before, *rest = artists[1]
        artists[1] = (name, [*before, *members], *rest)
        records = itertools.count(2000)
        added = []
        for id_artist, qty in members.items():
            artists[id_artist] = (f"Player {id_artist}", [], [1], [], 0)
            for id_release in itertools.islice(records, qty):
                releases[id_release] = (f"Record {id_release}", [id_artist], ["Folk"], ["Folk"], [])
                added.append(id_release)
        monkeypatch.setattr(fake_discogs, "ARTISTS", artists)
        monkeypatch.setattr(fake_discogs, "RELEASES", releases)
        return added

    return run


def test_everyone_is_on_the_closest_orbit_only(load, orbits):
    load(11, 12, 13, 15)

    # Other Band is alike as well, and an offshoot through Ann
    assert names(orbits(1))[:2] == [{"Group members": ["Ann O'Neil", "Bob"]}, {"Offshoots": ["Other Band"]}]
    found = [name for orbit in names(orbits(1)) for part in orbit.values() for name in part]
    assert len(found) == len(set(found)) and "The Duo" not in found


def test_an_artist_with_nobody_around_has_no_picture(load, client, orbits):
    load(14)

    assert orbits(5) == []
    assert 'id="around"' not in client.get("/artist/5").text


def test_who_has_the_most_records_is_shown_and_the_list_has_everyone(load, client, orbits, band):
    records = band({100 + i: 1 + (i == 9) for i in range(10)})
    load(11, *records)

    orbit = orbits(1)[0]
    page = client.get("/artist/1").text.partition('id="around"')[2].partition("</section>")[0]
    picture, _, everyone = page.partition("<details")

    assert (orbit["qty"], len(orbit["shown"]), orbit["shown"][0]["name_artist"]) == (12, 8, "Player 109")
    assert "8 of 12" in picture and "All " in everyone
    assert len(re.findall(r'class="orbit-name">(?:Player|Ann|Bob)', picture)) == 8
    for name in ("Ann O&#39;Neil", "Bob", *(f"Player {100 + i}" for i in range(10))):
        assert everyone.count(f">{name}<") == 1


def test_similar_artists_stay_the_same_whatever_order_the_database_gives(load, app_dir, monkeypatch):
    from app_explorer.analytics import Artists
    from db_operations import DBStorage

    # Forty who are equally alike, of whom 25 are shown; the last by name has the most records
    artists, releases = dict(fake_discogs.ARTISTS), dict(fake_discogs.RELEASES)
    for i in range(40):
        artists[100 + i] = (f"Player {139 - i}", [], [], [], 0)
        releases[2000 + i] = (f"Record {i}", [100 + i], ["Rock"], ["Indie Rock"], [])
    releases[2040] = ("One more", [100], ["Rock"], ["Indie Rock"], [])
    monkeypatch.setattr(fake_discogs, "ARTISTS", artists)
    monkeypatch.setattr(fake_discogs, "RELEASES", releases)
    load(11, 14, *range(2000, 2041))
    file_db = str(app_dir / "collection.db")
    expected = ["Player 139", *(f"Player {100 + i}" for i in range(24))]

    for order in ("id_artist, id_artist_1", "id_artist DESC, id_artist_1 DESC", "hash(id_artist_1)"):
        for table in ("artist_similarity_genres", "artist_similarity_styles"):
            DBStorage(file_db).execute_sql(f"CREATE OR REPLACE TABLE {table} AS SELECT * FROM {table} ORDER BY {order}")
        assert [a["name_artist"] for a in Artists(file_db=file_db).similar_genre_style(1)] == expected


def test_everyone_leads_somewhere(load, client, orbits, band):
    records = band({100: 1, 101: 0})
    load(11, *records)

    # Player 100 has a record, Ann plays on one, and Bob only made artwork
    assert {a["name_artist"]: a["page"] for a in orbits(1)[0]["shown"]} == {
        "Player 100": "artist", "Ann O'Neil": "person", "Bob": None, "Player 101": None,
    }
    page = client.get("/artist/1").text.partition('id="around"')[2].partition("</section>")[0]
    links = re.findall(r'(?<!class="what" )href="([^"]+)"', page)
    assert {"/artist/100", "/person/3", "https://www.discogs.com/artist/4", "https://www.discogs.com/artist/101"} == set(links)
    assert all(client.get(link).status_code == 200 for link in links if link.startswith("/"))
    assert page.count("at Discogs") == 2


def test_a_group_you_have_nothing_by_is_there_too(load, orbits):
    load(13)

    assert names(orbits(3))[0] == {"Member of groups": ["Other Band", "The Duo"]}


def test_nobody_is_on_top_of_another(app_dir):
    from app_explorer.analytics import around

    for qty in range(1, 4):
        for sizes in itertools.product(range(1, around.SHOWN + 1), repeat=qty):
            found = [{"shown": [{} for _ in range(size)]} for size in sizes]
            around.place(found)
            points = [(a["x"], a["y"]) for orbit in found for a in orbit["shown"]]
            wide, high = around.PLANET
            for (x, y), (x2, y2) in itertools.combinations([(0, 0), *points], 2):
                assert abs(x - x2) >= wide or abs(y - y2) >= high, sizes


@pytest.mark.parametrize(
    ("name", "letters"), [("The Pink Floyd", "PF"), ("Björk", "B"), ("Ann O'Neil", "AO"), ("The The", "T"), ("!!!", "!")]
)
def test_who_has_no_picture_has_initials(app_dir, name, letters):
    from app_explorer.analytics.around import initials

    assert initials(name) == letters
