"""Tests for the collection as a starry sky, on the first page."""

import random
import re
import time

import pytest

from db_operations import DBStorage


@pytest.fixture
def skies(app_dir):
    from app_explorer.analytics import Sky, sky

    return Sky, sky


def artist(id_: int, qty: int = 1, genre: str | None = "Rock") -> dict:
    return {"id_artist": id_, "name": f"Artist {id_}", "qty": qty, "genre": genre}


def many(qty: int, genres: int = 11) -> list:
    dice = random.Random(qty)
    found = [artist(i, int(dice.paretovariate(1.2)), f"Genre {min(int(dice.expovariate(0.4)), genres - 1)}") for i in range(qty)]
    return sorted(found, key=lambda a: -a["qty"])


def stars(page: str) -> dict:
    """The ids of the stars in each galaxy."""
    parts = re.split(r'class="sky-galaxy"[^>]*?aria-label="([^"]+)"', page.partition('id="sky-name"')[0])[1:]
    return {name: sorted(map(int, re.findall(r'<a href="/artist/(\d+)"', part))) for name, part in zip(parts[::2], parts[1::2], strict=True)}


def test_each_artist_is_there_once_in_the_genre_of_most_records(load, client):
    # Artist 1 has two of rock; "Various" of record 17 and "No Artist" of 18 are no stars
    load(11, 12, 13, 14, 15, 16, 17, 18)

    page = client.get("/").text
    listed = {int(i) for i in re.findall(r'href="/artist/(\d+)"', client.get("/artists").text.partition('id="station-list"')[2])}

    assert stars(page) == {"Rock": [1, 2, 7], "Jazz": [3, 4], "Electronic": [5]}
    assert listed == {1, 2, 3, 4, 5, 7}
    # The list below the sky holds the same
    assert {int(i) for i in re.findall(r'href="/artist/(\d+)"', page.partition("<details>")[2])} == listed
    assert all(client.get(f"/artist/{i}").status_code == 200 for i in listed)


def test_with_as_many_in_two_genres_the_largest_in_the_collection_wins(load, app_dir, skies):
    load(11, 12, 14)
    db = DBStorage(str(app_dir / "collection.db"))
    db.execute_sql("INSERT INTO release_genres (id_release, name_genre) VALUES (14, 'Rock')")

    genres = {a["id_artist"]: a["genre"] for a in skies[0](file_db=str(app_dir / "collection.db")).artists()}

    # Electronic comes first by name, but there is more rock
    assert genres == {1: "Rock", 2: "Rock", 5: "Rock"}


def test_a_line_ties_who_played_together_and_not_two_names_of_one(load, app_dir, skies):
    load(11, 13, 16)
    db = DBStorage(str(app_dir / "collection.db"))
    db.execute_sql("DELETE FROM artist_edge")
    db.execute_sql("INSERT INTO artist_edge VALUES (3, 7, 'name', NULL, ''), (1, 3, 'credit', 11, 'Guitar'), (1, 4, 'credit', 11, ''), (1, 4, 'credit', 13, '')")

    ties = skies[0](file_db=str(app_dir / "collection.db")).ties()

    assert ties == [(1, 4), (1, 3)]
    db.execute_sql("DROP TABLE artist_edge")
    assert skies[0](file_db=str(app_dir / "collection.db")).ties() == []


def test_only_the_strongest_tie_between_two_galaxies(skies):
    found = skies[1]([artist(1), artist(2), artist(3, genre="Jazz"), artist(4, genre="Pop")], [(1, 2), (2, 3), (1, 3), (4, 99), (1, 4)])

    for screen in ("wide", "narrow"):
        assert [line["ids"] for line in found[screen]["lines"]] == ["2 3", "1 4"]


def test_eight_genres_have_their_own_galaxy_and_the_others_share_one(skies):
    artists = [artist(100 * g + i, genre=f"Genre {g:02}") for g in range(10) for i in range(12 - g)] + [artist(5000, genre=None)]

    galaxies = skies[1](artists, [])["galaxies"]

    assert [g["name"] for g in galaxies] == [f"Genre {g:02}" for g in range(8)] + ["Other genres"]
    assert len(galaxies[-1]["stars"]) == 4 + 3 + 1


@pytest.mark.parametrize(("qty", "genres"), [(1, 1), (2, 2), (16, 5), (300, 11), (1000, 11), (1000, 1)])
def test_nothing_is_on_top_of_another(skies, qty, genres):
    artists = many(qty, genres)
    began = time.perf_counter()
    found = skies[1](artists, [])
    # It takes a sixth of a second for a thousand: this leaves room for a slow computer
    assert time.perf_counter() - began < 1
    assert found == skies[1](artists, [])

    assert sorted(s["id_artist"] for g in found["galaxies"] for s in g["stars"]) == list(range(qty))
    for galaxy in found["galaxies"]:
        placed = galaxy["stars"]
        for i, one in enumerate(placed):
            assert one["r"] <= one["x"] <= galaxy["width"] - one["r"] and one["r"] <= one["y"] <= 2 * galaxy["radius"]
            assert all((one["x"] - o["x"]) ** 2 + (one["y"] - o["y"]) ** 2 > (one["r"] + o["r"] + 2) ** 2 for o in placed[:i])
    for screen in ("wide", "narrow"):
        sky = found[screen]
        boxes = [(p["x"], p["x"] + g["width"], p["y"], p["y"] + g["height"]) for p, g in zip(sky["places"], found["galaxies"], strict=True)]
        for i, box in enumerate(boxes):
            assert box[0] > -0.2 and box[1] < sky["width"] + 0.2 and box[2] > -0.2 and box[3] < sky["height"] + 0.2
            assert not any(box[0] < b[1] - 0.2 and b[0] < box[1] - 0.2 and box[2] < b[3] - 0.2 and b[2] < box[3] - 0.2 for b in boxes[:i])


def test_the_area_of_a_star_follows_the_records(skies):
    found = skies[1]([artist(1, 16), artist(2, 4), *(artist(i) for i in range(3, 300))], [])["galaxies"][0]["stars"]

    assert found[0]["r"] == pytest.approx(2 * found[1]["r"], abs=0.1) == pytest.approx(4 * found[2]["r"], abs=0.3)


def test_without_artists_there_is_a_first_page(load, client):
    load(17)

    page = client.get("/")

    assert page.status_code == 200 and "banner.svg" in page.text and 'id="sky"' not in page.text
