"""Tests for the career of someone: the galaxies they played in."""

import re

import pytest

from db_operations import DBStorage


@pytest.fixture
def career(app_dir):
    from app_explorer.analytics.career import career

    return career


@pytest.fixture
def because(app_dir):
    from app_explorer.analytics.career import because

    return because


@pytest.fixture
def played(records, app_dir):
    """Drummer 200 is on five albums, first with 100 and 101 in galaxy 4, then with 102 in galaxy 7. And 201 is on one."""
    records(
        (3000, [100], ["Bop"], [200, 201]), (3001, [100], ["Bop"], [200]), (3002, [101], ["Bop"], [200]),
        (3003, [102], ["Dub"], [200]), (3004, [102], ["Dub"], [200]), (3005, [102], [], [200]),
    )
    db = DBStorage(str(app_dir / "collection.db"))
    # The one who is on every record of the made-up Discogs would be a tie of them all
    db.execute_sql("DELETE FROM release_track_artists")
    for id_release, year, galaxy in ((3000, 1960, 4), (3001, 1961, 4), (3002, 1962, 4), (3003, 1970, 7), (3004, 1971, 7), (3005, 1972, "NULL")):
        db.execute_sql(f"UPDATE collection_items SET year_released = {year} WHERE id_release = {id_release}")
        db.execute_sql(f"UPDATE release SET year = {year} WHERE id_release = {id_release}")
        db.execute_sql(f"UPDATE album_place SET id_galaxy = {galaxy}, id_group = 1 WHERE id_release = {id_release}")
    db.execute_sql("DELETE FROM galaxy")
    db.execute_sql("INSERT INTO galaxy VALUES (4, NULL, ['Ann', 'Bob'], ['Bop'], 1960, 1962, 3), (7, NULL, [], ['Dub'], 1970, 1971, 2)")
    db.execute_sql("INSERT INTO galaxy BY NAME SELECT * REPLACE (1 AS id_group) FROM galaxy")
    return db


def tracks(page: str) -> list:
    """The name of each track, its galaxy, and its blocks: the record and what is said about it."""
    found = []
    for track in page.partition('id="career"')[2].partition("</section>")[0].split('class="tape-track"')[1:]:
        blocks = re.findall(r'href="/collection_item/(\d+)".*?data-about="([^"]*)"', track)
        name = re.search(r'href="/(?:home)?\?galaxy=(\d+)[^"]*"[^>]*>([^<]*)</a><small>([^<]*)', track)
        found.append((*name.groups(), [int(id_) for id_, _ in blocks], [about for _, about in blocks]))
    return found


def test_the_page_of_a_person_has_a_track_for_each_galaxy(played, client):
    page = client.get("/person/200").text

    first, second = tracks(page)
    assert first[:4] == ("4", "Player 100, Player 101", "Around Ann &amp; Bob", [3000, 3001, 3002])
    assert second[:4] == ("7", "Player 102", "Dub", [3003, 3004])
    assert first[4][0] == "Drums. What ties it to the 2 others here: Bop (on 2)."
    # The one in no galaxy
    assert "1 album is not on it" in page
    assert client.get("/galaxies?galaxy=4&artist=Player+200").status_code == client.get("/collection_item/3000").status_code == 200


def test_what_a_block_says_when_there_is_no_role_or_reason(played, client):
    played.execute_sql("DELETE FROM release_styles")
    assert tracks(client.get("/person/200").text)[1][4][0] == "Drums. Discogs says too little about it to tell why it is here."

    # An album by 100 that is in the other galaxy stays with those by 100
    played.execute_sql("UPDATE album_place SET id_galaxy = 7 WHERE id_release = 3001")
    played.execute_sql("INSERT INTO release_artists BY NAME SELECT 100 AS id_artist, 3002 AS id_release")
    found = tracks(client.get("/person/200").text)
    assert found[0][3] == [3000, 3001, 3002] and "It is here with the other albums by Player 100." in found[0][4][1]


def test_an_artist_has_it_too_with_their_own_albums(played, client):
    played.execute_sql("UPDATE release_artists SET id_artist = 100 WHERE id_release IN (3002, 3003, 3004)")
    played.execute_sql("DELETE FROM release_credits")

    found = tracks(client.get("/artist/100").text)
    assert [(name, records) for _, name, _, records, _ in found] == [("Their own albums", [3000, 3001, 3002]), ("Their own albums", [3003, 3004])]
    assert found[0][4][0].startswith("They made it. ")


def test_who_is_on_too_few_albums_has_no_career(played, client):
    assert 'id="career"' not in client.get("/person/201").text and 'id="career"' not in client.get("/artist/100").text
    played.execute_sql("UPDATE album_place SET id_galaxy = 4")
    assert 'id="career"' not in client.get("/person/200").text
    # A database from before the galaxies
    played.execute_sql("DROP TABLE album_place")
    page = client.get("/person/200")
    assert page.status_code == 200 and 'id="career"' not in page.text


def test_a_career_has_the_galaxies_in_the_order_of_their_years_and_with_whom(career):
    years, galaxy = {0: 1970, 1: 1972, 2: 1955, 3: 1957, 4: 1959, 5: 1990}, {0: 8, 1: 8, 2: 3, 3: 3, 4: 3, 5: 9}
    leaders = {0: {20}, 1: {20}, 2: {30}, 3: {31}, 4: {31}, 5: {40}}

    found = career(1, [5, 0, 1, 2, 3, 4], years, galaxy, leaders)

    assert [(step["galaxy"], step["albums"], step["with"]) for step in found] == [(3, [2, 3, 4], [31, 30]), (8, [0, 1], [20]), (9, [5], [40])]


def test_the_albums_by_one_artist_stay_together_but_not_those_of_your_own(career):
    years, galaxy, by_one = dict.fromkeys(range(6), 1970), {0: 1, 1: 1, 2: 1, 3: 1, 4: 2, 5: 2}, dict.fromkeys(range(6), {20})

    assert career(1, range(6), years, galaxy, by_one) == []
    assert [step["galaxy"] for step in career(20, range(6), years, galaxy, by_one)] == [1, 2]
    # By others too, so there is a second job
    assert len(career(1, range(6), years, galaxy, by_one | {4: {30}, 5: {30}})) == 2


def test_without_two_galaxies_or_enough_albums_with_a_year_there_is_no_career(career):
    years, leaders = dict.fromkeys(range(6), 1970), {i: {20 + i} for i in range(6)}

    assert career(1, range(6), years, dict.fromkeys(range(6), 1), leaders) == []
    assert career(1, range(6), years, {0: 1, 1: 1, 2: 1, 3: 1, 4: 1, 5: 2}, leaders) == []
    assert career(1, range(6), {0: 1970}, {i: i % 2 for i in range(6)}, leaders) == []


def test_the_reason_is_who_is_on_enough_others_and_the_styles_with_how_many(because):
    people, styles = {0: {1, 2}, 1: {1}, 2: {1, 2}, 3: {1}}, {0: {"Bop", "Modal"}, 1: {"Bop"}, 3: {"Punk"}}

    assert because({9}, 0, [0, 1, 2, 3], people, styles) == {"people": [(1, 3)], "styles": [("Bop", 1)]}
    assert because({1}, 0, [0, 1, 2, 3], people, styles)["people"] == []
