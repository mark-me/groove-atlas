"""Tests for the people behind the records. Ann, artist 3, plays bass on a track of each of them."""

import re

import pytest

from db_operations import DBStorage


@pytest.fixture
def credit(app_dir):
    """Puts people on records: (artist, name, role, *records)."""

    def run(*rows, table="release_credits"):
        for id_artist, name, role, *records in rows:
            for id_release in records:
                DBStorage(str(app_dir / "collection.db")).execute_sql(
                    f"INSERT INTO {table} (id_artist, name_artist, role, id_release) "
                    f"VALUES ({id_artist}, '{name}', '{role}', {id_release})"
                )

    return run


@pytest.fixture
def people(client):
    """The rows of the list: the address, the name, the number of records and the roles."""

    def run(**query) -> list:
        page = client.get("/people", query_string=query)
        assert page.status_code == 200
        return re.findall(
            r'<td><a href="([^"]+)">([^<]+)</a></td>\s*<td class="text-end">(\d+)</td>\s*<td>([^<]*)</td>', page.text
        )

    return run


def on_records(page: str) -> list:
    """The records in the part of an artist's page."""
    part = page.partition('id="collapseOnRecords"')[2].partition('class="accordion-item"')[0]
    return re.findall(r'href="/collection_item/(\d+)"', part)


def test_the_list_has_who_is_on_several_records_the_most_first(load, credit, people):
    load(12, 14, 17)
    credit((50, "Max (2)", "Drums [Brushes], Liner Notes", 12, 14, 17), (51, "Once", "Piano", 14))
    credit((50, "Max (2)", "Percussion", 12), table="release_track_artists")

    # Once per record; Ann is in Other Band, so record 12 does not count for her
    assert people() == [("/person/50", "Max", "3", "Drums, Percussion"), ("/person/3", "Ann O&#39;Neil", "2", "Bass")]


@pytest.mark.parametrize("role", ["Written-By", "Mastered By", "Artwork", "Engineer, Mixed By", "Executive-Producer"])
def test_who_did_not_make_the_music_is_not_there(load, credit, people, client, role):
    load(14, 17)
    credit((50, "Max", role, 14, 17), (0, "No link", "Drums", 14, 17), (194, "Various", "Drums", 14, 17))

    assert [name for _, name, *_ in people()] == ["Ann O&#39;Neil"]
    assert client.get("/person/50").status_code == 404
    assert client.get("/person/0").status_code == 404
    assert "Max" not in client.get("/collection_item/14").text
    assert "No link" not in client.get("/collection_item/14").text


def test_a_page_has_the_records_and_what_someone_did_on_each(load, credit, client):
    load(12, 14, 17)
    credit((3, "Ann", "Producer", 14))

    page = client.get("/person/3").text

    others, _, own = page.partition("With their own groups")
    assert "On 2 of your records" in others
    assert re.findall(r'href="/collection_item/(\d+)"', others) == ["14", "17"]
    assert "<td>Bass, Producer</td>" in others
    assert "<i>Various</i>" in others and 'href="/artist/5"' in others
    assert re.findall(r'href="/collection_item/(\d+)"', own) == ["12"]


def test_an_artist_of_the_collection_has_one_page(load, client, people):
    load(13, 14, 16, 17)  # Record 13 is by Ann, 16 by her other name

    assert people() == [("/artist/3", "Ann O&#39;Neil", "2", "Bass")]
    assert client.get("/person/3").location == "/artist/3"
    assert on_records(client.get("/artist/3").text) == ["14", "17"]
    assert "On your records by others" not in client.get("/artist/5").text


def test_a_record_leads_to_its_people(load, client):
    load(11)

    page = client.get("/collection_item/11").text
    part = page.partition('id="collapsePeople"')[2].partition('class="accordion-item"')[0]

    # Bob made the artwork
    assert re.findall(r'<a href="([^"]+)">([^<]+)</a></td>\s*<td>([^<]+)</td>', part) == [
        ("/person/3", "Ann O&#39;Neil", "Bass, Guitar")
    ]
    assert client.get("/person/3").status_code == 200


def test_the_search_finds_part_of_a_name(load, credit, people, client):
    load(14, 17)
    credit((50, "Max", "Drums", 14, 17))

    assert [name for _, name, *_ in people(q="o'NEIL")] == ["Ann O&#39;Neil"]
    for text in ("nobody", "%", "' OR 1=1 --", ":x"):
        assert people(q=text) == []
    assert "in their name" in client.get("/people?q=nobody").text


def test_a_long_list_has_pages_that_keep_the_search(load, credit, people, client):
    load(14, 17)
    credit(*((1000 + i, f"Player {i:03}", "Drums", 14, 17) for i in range(120)))

    first = client.get("/people?q=player").text
    assert "Page 1 of 2" in first
    assert 'href="/people?page=2&amp;q=player"' in first
    both = people(q="player") + people(q="player", page=2)
    assert [name for _, name, *_ in both] == [f"Player {i:03}" for i in range(120)]
    for page in (0, 99, "x"):
        assert people(page=page)


def test_a_record_that_left_the_collection_does_not_count(load, app_dir, people, client):
    load(14, 17)
    DBStorage(str(app_dir / "collection.db")).execute_sql("DELETE FROM collection_items WHERE id_release = 17")

    assert people() == []
    assert "Nobody is on" in client.get("/people").text
    assert "On 1 of your records" in client.get("/person/3").text
