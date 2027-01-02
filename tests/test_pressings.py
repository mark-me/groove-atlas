"""Tests for an album of which there are several pressings: it is there once, except where it is about the thing itself."""

import re

import fake_discogs
import pytest

from db_operations import DBStorage

# The LP was added after the CD, so the CD is the one to show
LP, CD, OTHER, BY_SOLO = 20, 21, 22, 23
ON_BOTH, ON_CD, ON_LP = 50, 51, 52


@pytest.fixture
def collection(load, monkeypatch, app_dir):
    """An album on LP and on CD, one by someone else and another one by the same artist."""
    found = {
        LP: ("Blue", [5], ["Electronic"], ["Ambient"], [(ON_BOTH, "Drums"), (ON_LP, "Guitar")]),
        CD: ("Blue (Remaster)", [5], ["Rock"], ["Dub"], [(ON_BOTH, "Drums"), (ON_CD, "Vocals")]),
        OTHER: ("Green", [2], ["Rock"], ["Ambient"], [(ON_CD, "Drums"), (ON_LP, "Guitar")]),
        BY_SOLO: ("Red", [5], ["Rock"], ["Ambient"], []),
    }
    people = {ON_BOTH: "Max", ON_CD: "Cleo", ON_LP: "Lena"}
    monkeypatch.setattr(fake_discogs, "RELEASES", found)
    # Other Band has no members here. Ann is on every record, and would tie the two artists
    people = {i: (name, [], [], [], 0) for i, name in people.items()} | {2: ("Other Band", [], [], [], 1)}
    monkeypatch.setattr(fake_discogs, "ARTISTS", fake_discogs.ARTISTS | people)
    monkeypatch.setattr(fake_discogs, "MASTERS", {LP: 900, CD: 900})
    monkeypatch.setattr(fake_discogs, "ADDED", {CD: "2019-01-01T00:00:00-08:00"})
    load(*found)
    return DBStorage(str(app_dir / "collection.db"))


def records(page: str, part: str = "") -> list:
    """The records that a page, or a part of it, leads to."""
    if part:
        page = page.partition(f'id="{part}"')[2].partition("</section>")[0]
    return sorted({int(id_) for id_ in re.findall(r'href="/collection_item/(\d+)', page)})


def listed(page: str) -> list:
    """The records in the list of **Records**, each as often as it is there."""
    return sorted(int(id_) for id_ in re.findall(r'<li><a href="/collection_item/(\d+)', page.partition('id="station-list"')[2]))


def test_records_has_it_once_with_how_many_pressings(collection, client):
    page = client.get("/collection_items").text

    assert listed(page) == [CD, OTHER, BY_SOLO]
    assert page.partition('id="station-list"')[2].count("2 pressings") == 1
    assert "3 albums by 2 artists" in page and "Search all 3 albums" in page


@pytest.mark.parametrize(("station", "expected"), [
    ("genre=Electronic", [CD]), ("genre=Rock", [CD, OTHER, BY_SOLO]), ("style=Dub", [CD]), ("style=Ambient", [CD, OTHER, BY_SOLO]),
])
def test_a_station_has_it_when_one_of_its_pressings_fits(collection, client, station, expected):
    assert listed(client.get(f"/collection_items?{station}").text) == expected
    # And both pressings know the way back to it
    if expected == [CD]:
        name = station.partition("=")[2]
        assert all(name in client.get(f"/collection_item/{id_}?{station}").text.partition("<h1")[0] for id_ in (LP, CD))


@pytest.mark.parametrize("text", ["blue", "remaster"])
def test_a_search_finds_it_once_by_the_title_of_any_pressing(collection, client, text):
    assert records(client.get(f"/home_search?q={text}").text) == [CD]
    assert re.findall(r'<li><a href="/collection_item/(\d+)', client.get(f"/collection_items_search?q={text}").text) == [str(CD)]


def test_the_title_of_the_other_pressing_is_found_too(collection, client):
    collection.execute_sql(f"UPDATE collection_items SET title = 'Azure' WHERE id_release = {LP}")

    assert records(client.get("/home_search?q=azure").text) == [CD]


def test_an_artist_has_it_once(collection, client):
    page = client.get("/artist/5").text

    assert records(page, "work") == [CD, BY_SOLO] and "2 albums you have" in re.sub(r"<[^>]+>", "", page)
    assert page.count("2 pressings") == 1
    assert "3 albums" not in page


def test_two_pressings_are_not_several_records_of_others(collection, client):
    people = client.get("/people").text

    # Max is on both pressings of one album, the others on one of its pressings and on another album
    assert "Max" not in people and "Cleo" in people and "Lena" in people
    assert "On 1 of your albums by others" in client.get(f"/person/{ON_BOTH}").text


@pytest.mark.parametrize("person", [ON_CD, ON_LP])
def test_who_is_on_one_pressing_is_on_the_album(collection, client, person):
    page = client.get(f"/person/{person}").text

    assert "On 2 of your albums by others" in page and records(page, "by-others") == [CD, OTHER]


def test_a_pressing_has_its_own_people_and_not_itself_as_another_record(collection, client):
    lp, cd = (client.get(f"/collection_item/{id_}").text.partition('id="people"')[2].partition("</section>")[0] for id_ in (LP, CD))

    assert "Lena" in lp and "Cleo" not in lp and "Cleo" in cd and "Lena" not in cd
    for page in (lp, cd):
        others = re.findall(r'class="players-others">(.*?)</div>', page, re.DOTALL)
        assert records("".join(others)) == [OTHER]
    # From the other record it is one, by whichever pressing someone is on it
    assert set(records(client.get(f"/collection_item/{OTHER}").text)) & {LP, CD} == {CD}


def switch(page: str) -> list:
    """The pressings to choose from on the page of a record: the address, the name and whether it is this one."""
    part = page.partition('aria-label="Your pressings"')[2].partition("</nav>")[0]
    return [(address, name, "aria-current" in more) for more, address, name in re.findall(r'<a class="([^>]*) href="([^"]+)">([^<]+)</a>', part)]


def test_each_pressing_leads_to_the_others(collection, client):
    collection.execute_sql(f"UPDATE collection_items SET year_released = 2010 WHERE id_release = {CD}")
    collection.execute_sql(f"UPDATE release_formats SET name_format = 'CD' WHERE id_release = {CD}")
    for this in (LP, CD):
        assert switch(client.get(f"/collection_item/{this}").text) == [
            (f"/collection_item/{LP}", "Vinyl 1990", this == LP), (f"/collection_item/{CD}", "CD 2010", this == CD),
        ]
    assert switch(client.get(f"/collection_item/{OTHER}").text) == []


def test_another_pressing_keeps_the_station(collection, client):
    page = client.get(f"/collection_item/{CD}?genre=Rock").text

    assert [address for address, _, _ in switch(page)] == [f"/collection_item/{id_}?genre=Rock" for id_ in (LP, CD)]


@pytest.mark.parametrize(("pressings", "names"), [
    ([(["Vinyl"], 1994, "Mute", "A1"), (["CD"], 2010, "Mute", "A1")], ["Vinyl 1994", "CD 2010"]),
    ([(["CD"], 1994, "Mute", "A1"), (["CD"], 1994, "Sire", "A1"), (["CD"], 1995, "Mute", "A1")], ["CD 1994 · Mute", "CD 1994 · Sire", "CD 1995"]),
    ([(["CD"], 1994, "Mute", "A1"), (["CD"], 1994, "Mute", "A2")], ["CD 1994 · A1", "CD 1994 · A2"]),
    ([(["CD"], 1994, "Mute", "none"), (["CD"], 1994, "Mute", None)], ["CD 1994 · no. 1", "CD 1994 · no. 2"]),
    ([(["All Media", "CD", "DVD"], None, None, None), (None, 0, None, None)], ["CD + DVD", "Pressing"]),
])
def test_two_pressings_can_be_told_apart(app_dir, pressings, names):
    from app_explorer.analytics.releases import names_of

    assert names_of([{"formats": f, "year": y, "label": {"label": label, "catno": catno}} for f, y, label, catno in pressings]) == names
    assert len(set(names)) == len(names)


def test_the_network_names_an_album_once_with_what_someone_did_on_any_pressing(collection, client, app_dir):
    from app_explorer.analytics import Network

    for id_release, roles in ((LP, "Drums"), (CD, "Drums, Vocals")):
        collection.execute_sql(
            f"INSERT INTO artist_edge BY NAME SELECT 2 AS id_artist_from, 5 AS id_artist_to, 'credit' AS relation_type, "
            f"{id_release} AS id_release, 'Other Band: {roles}' AS detail"
        )
    network = Network(file_db=str(app_dir / "collection.db"))

    assert network.artists[5]["qty_albums"] == 2
    link = next(link for link in network.links if (link.one, link.other) == (2, 5))
    assert [(record["id_release"], record["detail"]) for record in link.records] == [(CD, "Other Band: Drums, Vocals")]
    assert [step["album"]["id_release"] for step in network.way(2, 5, {"credit"})[1:]] == [CD]
    page = client.get("/connections?artist=5").text
    assert "2 albums, tied to 1" in page and page.count(f'"/collection_item/{CD}"') == 1 and f"/collection_item/{LP}" not in page


def test_a_year_of_the_music_has_it_once_and_the_other_years_have_each(collection, client, app_dir):
    from app_explorer.analytics import Figures

    figures = Figures(file_db=str(app_dir / "collection.db"))
    music = figures.music()
    assert sum(year["qty"] for year in music["years"]) + music["without_year"] == 3
    assert sum(year["qty"] for year in figures.pressings()["years"]) == 4
    assert sum(year["qty"] for year in figures.added()) == 4
    year = next(year["year"] for year in music["years"] if year["qty"])
    chosen = client.get(f"/figures?music={year}").text
    assert records(chosen, "chosen") == [CD, OTHER, BY_SOLO] and "2 pressings" in chosen
    assert records(client.get("/figures?added=2020").text, "chosen") == [LP, OTHER, BY_SOLO]


def test_what_is_wanted_and_what_it_is_worth_stay_apart(collection, client):
    collection.execute_sql("UPDATE release_stats SET qty_want = 100, qty_has = 10")

    assert records(client.get("/figures/rare").text) == [LP, CD, OTHER, BY_SOLO]
    assert "for 4 records" in client.get("/figures/value").text


def test_two_copies_of_one_pressing_are_one_with_two_copies(collection, client):
    collection.execute_sql(
        f"INSERT INTO collection_items SELECT * REPLACE (99999 AS id_instance) FROM collection_items WHERE id_release = {BY_SOLO}"
    )
    page = client.get("/collection_items").text.partition('id="station-list"')[2]

    assert page.count("2 copies") == 1 and page.count("2 pressings") == 1


def test_an_album_you_have_leads_to_the_pressing_you_added_first(collection, client):
    assert client.get("/album/master/900").location == f"/collection_item/{CD}"
    assert client.get("/galaxies?album=" + str(CD)).status_code == 200
