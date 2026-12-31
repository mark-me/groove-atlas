"""Tests for the musicians as tracks on a tape, above the list of people."""

import random
import re

import pytest
from test_people import credit  # noqa: F401

from db_operations import DBStorage


@pytest.fixture
def tracks(client):
    """The tracks on the page: the name of each with the records on it, as id and place."""

    def run(**query) -> dict:
        page = client.get("/people", query_string=query).text
        parts = re.split(r'class="tape-track(?: is-on)?" data-name="([^"]+)"', page.partition('id="tape-about"')[0])[1:]
        return {
            name: re.findall(r'style="--x: ([\d.]+)%"[^>]*data-record="(\d+)"', part)
            for name, part in zip(parts[::2], parts[1::2], strict=True)
        }

    return run


@pytest.fixture
def years(app_dir):
    """Gives records another year: that of the pressing, or of the music, in the list of an artist."""

    def run(pressing: dict, music: dict | None = None) -> None:
        db = DBStorage(str(app_dir / "collection.db"))
        db.execute_sql("DELETE FROM artist_masters")
        for id_release, year in pressing.items():
            db.execute_sql(f"UPDATE collection_items SET year_released = {year} WHERE id_release = {id_release}")
        for id_master, year in (music or {}).items():
            db.execute_sql(f"INSERT INTO artist_masters (id_artist, id_master, type, role, year) VALUES (1, {id_master}, 'master', 'Main', {year})")

    return run


def test_the_blocks_are_the_records_of_the_persons_page(load, credit, client, tracks):  # noqa: F811
    load(11, 12, 14, 17)
    credit((50, "Max (2)", "Drums", 12, 14, 17), (51, "Two", "Piano, Liner Notes", 14, 17), (52, "None", "Photography By", 12, 14))

    found = tracks()

    assert list(found)[0] == "Max" and "Two" in found and "None" not in found
    for name, id_artist in (("Max", 50), ("Two", 51)):
        page = client.get(f"/person/{id_artist}").text
        assert sorted(record for _, record in found[name]) == sorted(re.findall(r'href="/collection_item/(\d+)"', page))
    # The same record is at the same place on each track
    places = {record: x for x, record in found["Max"]}
    assert all(places[record] == x for x, record in found["Two"])


def test_a_block_says_what_it_is(load, credit, client):  # noqa: F811
    load(12, 14, 17)
    credit((50, "Max", "Drums, Vocals", 14, 17))

    page = client.get("/people").text

    assert 'aria-label="Fourth, Solo · 1990: Drums, Vocals"' in page
    assert 'aria-label="Hits, Various · 1990: Drums, Vocals"' in page


def test_the_year_is_that_of_the_music(load, credit, years, client):  # noqa: F811
    load(12, 14, 17)
    credit((50, "Max", "Drums", 12, 14, 17))
    # Record 12 is a pressing from 2020 of master 112, from 1971. Of record 17 nothing is known
    years({12: 2020, 14: 1980, 17: 0}, music={112: 1971})

    page = client.get("/people").text

    assert re.findall(r'data-by="[^"]*?(\d+)"', page.partition('data-name="Max"')[2].partition("tape-track")[0]) == ["1971", "1980"]
    assert "1 of their albums has no year" in page


def test_the_first_twelve_have_a_track_also_of_a_search(load, credit, tracks):  # noqa: F811
    load(12, 14, 15)
    credit(*((100 + i, f"Player {i:02}", "Drums", 12, 14) for i in range(20)), (99, "Zoe", "Bass", 12, 14, 15))

    assert list(tracks()) == ["Zoe", *(f"Player {i:02}" for i in range(11))]
    assert list(tracks(q="player 1")) == [f"Player {i}" for i in range(10, 20)]
    assert tracks(q="nobody") == {}


def test_only_the_first_page_has_the_tape(load, credit, tracks, monkeypatch):  # noqa: F811
    load(12, 14)
    credit(*((100 + i, f"Player {i}", "Drums", 12, 14) for i in range(4)))
    monkeypatch.setattr("app_explorer.analytics.people.QTY_PER_PAGE", 2)

    assert len(tracks()) == 2
    assert tracks(page=2) == {}


@pytest.mark.parametrize(("qty", "first", "last"), [(1, 1990, 1990), (5, 1950, 2020), (150, 1960, 2024), (80, 1990, 1992)])
def test_no_record_is_on_another(app_dir, qty, first, last):
    from app_explorer.analytics.tape import tape

    dice = random.Random(qty)
    records = {i: {"title": "T", "year": dice.randint(first, last), "artists": []} for i in range(qty)}
    person = {"name_artist": "Max", "credits": [{"id_release": i, "roles": ["Drums"]} for i in records]}

    found = tape([person], records)

    blocks = found["tracks"][0]["blocks"]
    assert len(blocks) == qty and [b["year"] for b in blocks] == sorted(b["year"] for b in blocks)
    ends = [b["x"] + found["size"] for b in blocks]
    assert all(end <= block["x"] + 0.01 for end, block in zip(ends, blocks[1:], strict=False)) and ends[-1] <= 100.01
    assert 1 <= len(found["years"]) <= 9


def test_without_any_year_there_is_only_the_list(load, credit, years, tracks, client):  # noqa: F811
    load(12, 14)
    credit((50, "Max", "Drums", 12, 14))
    years({12: 0, 14: 0})

    assert tracks() == {}
    assert "Max" in client.get("/people").text


def lit(page: str) -> tuple:
    """What the tape opens with: the record that is chosen, the tracks that are marked, and the text below it."""
    blocks = {record for more, record in re.findall(r'<a class="tape-block([^"]*)"[^>]*data-record="(\d+)"', page) if "is-chosen" in more}
    tracks = re.findall(r'class="tape-track is-on" data-name="([^"]+)"', page)
    about = page.partition('id="tape-about"')[2].partition("</div>")[0].partition(">")[2]
    return blocks, tracks, " ".join(re.sub(r"<[^>]+>", " ", about).split())


def test_the_tape_opens_with_the_album_that_most_are_on(load, credit, years, client):  # noqa: F811
    load(12, 14, 15, 17)
    credit((50, "Max", "Drums", 12, 14, 17), (51, "Two", "Piano", 14, 17), (52, "Cleo", "Vocals", 14, 12, 17), (53, "Lena", "Oboe", 12, 15))
    # On 14 and 17 are as many, and 17 is the oldest of the two
    years({12: 1960, 14: 1980, 15: 1950, 17: 1970})
    page = client.get("/people").text

    blocks, tracks, about = lit(page)
    assert blocks == {"17"} and set(tracks) == {"Ann O&#39;Neil", "Max", "Two", "Cleo"}
    assert about.startswith("Hits · Various · 1970") and "Max (Drums)" in about and "Two (Piano)" in about and "Lena" not in about
    assert re.search(r'id="tape-about"[^>]*>\s*<img src="[^"]+"', page)


def test_without_an_album_together_nothing_is_chosen(load, credit, client):  # noqa: F811
    load(12, 14, 15, 17)
    credit((50, "Max", "Drums", 12, 14), (51, "Two", "Piano", 15, 17))
    page = client.get("/people?q=max").text

    assert lit(page) == (set(), [], "Each block is one of your albums. Choose one to see who is on it together.")
    assert "has-chosen" not in page
