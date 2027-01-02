"""Tests for looking around in the universe: an open galaxy, the card of an album, and an artist lit up."""

import re

import pytest

from db_operations import DBStorage


@pytest.fixture
def db(app_dir):
    return lambda sql: DBStorage(str(app_dir / "collection.db")).execute_sql(sql)


@pytest.fixture
def divided(records, db):
    """Six albums: two galaxies, of which the first has two groups and an outsider, and a loose one.

    The drummer 200 is on an album of each group and on the loose one.
    """
    records(
        (3000, [100], ["Bop"], [200]), (3001, [101], ["Bop"], []), (3002, [102], [], [201]),
        (3003, [103], ["Dub"], [200]), (3004, [104], ["Rock"], []), (3005, [105], [], [200]),
    )
    ids = "(SELECT id_release, id_album FROM album_place)"
    db(f"CREATE TABLE of_release AS SELECT * FROM {ids}")
    db("DELETE FROM album_place")
    for id_release, galaxy, group, place, is_outsider in (
        (3000, 4, 1, 0, False), (3001, 4, 1, 1, False), (3002, 4, 1, 2, True), (3003, 4, 2, 0, False), (3004, 7, 1, 0, False),
        (3005, "NULL", "NULL", "NULL", False),
    ):
        db(f"""INSERT INTO album_place (id_album, id_release, id_galaxy, id_group, place, is_outsider, is_new)
            SELECT id_album, id_release, {galaxy}, {group}, {place}, {is_outsider}, false FROM of_release WHERE id_release = {id_release}""")
    db("DELETE FROM galaxy")
    db("""INSERT INTO galaxy VALUES (4, NULL, ['Ann & Co', 'Bob'], ['Bop'], 1980, 1990, 4), (4, 1, ['Ann & Co'], ['Bop'], 1990, 1990, 3),
        (4, 2, ['Lee'], ['Dub'], 1990, 1990, 1), (7, NULL, ['Max'], ['Rock'], 1990, 1990, 1), (7, 1, ['Max'], ['Rock'], 1990, 1990, 1)""")
    db("DELETE FROM galaxy_line")


def picture(page: str) -> str:
    return page.partition('<div class="universe')[2].partition('id="universe-tip"')[0].partition(">")[2]


def stars(page: str, class_name: str = "") -> list:
    found = re.findall(r'<a (?:class="([^"]*)" )?href="/galaxies\?album=(\d+)[^"]*" data-star="\d+"(?: class="([^"]*)")?', picture(page))
    return sorted(int(id_) for before, id_, after in found if class_name in f"{before} {after}")


def plain(html: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)).strip()


def names(page: str) -> list:
    return [plain(name) for name in re.findall(r'class="universe-name"[^>]*>(.*?)</(?:a|p)>', page, re.DOTALL)]


def card(page: str) -> str:
    return page.partition('id="universe-album"')[2].partition("</section>")[0]


def test_an_open_galaxy_has_its_groups_and_only_its_own_albums(divided, client):
    page = client.get("/galaxies?galaxy=4").text

    assert stars(page) == [3000, 3001, 3002, 3003]
    assert stars(page, "is-faint") == [3002]
    assert names(page) == ["Bop Ann &amp; Co · 3", "Dub Lee · 1"]
    assert "Around Ann &amp; Co &amp; Bob Bop · 4, half of them from 1980–1990" in plain(page.partition('id="universe-where"')[2].partition("</p>")[0].partition(">")[2])
    assert 'id="universe-all" href="/galaxies"' in page
    # What ties it to another one is not in it
    assert "universe-lines" not in page
    # The list still has everything
    assert len(set(re.findall(r'<li><a href="/collection_item/(\d+)">', page.partition('id="universe-list"')[2].partition("</details>")[0]))) == 6


def test_an_album_opens_its_galaxy_with_a_card(divided, client):
    page = client.get("/galaxies?album=3003").text

    assert stars(page) == [3000, 3001, 3002, 3003] and stars(page, "is-open") == [3003]
    assert '<a href="/collection_item/3003">Record 3003</a>' in card(page)
    # Closing it stays in the galaxy, so the address says which one that is
    assert re.search(r'id="universe-close"[^>]* href="/galaxies\?galaxy=4"', page)


def test_the_card_of_an_outsider_says_that_it_is_one_and_why(divided, client):
    outsider, loose, other = (card(client.get(f"/galaxies?album={id_}").text) for id_ in (3002, 3005, 3000))

    assert "An outsider: it has little in common with the others here. Discogs has no style for it" in outsider
    assert "It fits in no galaxy" in loose and "Discogs has no style for it" in loose
    assert "universe-why" not in other


def test_a_loose_album_has_its_card_between_the_galaxies(divided, client):
    page = client.get("/galaxies?album=3005").text

    assert len(stars(page)) == 6 and stars(page, "is-open") == [3005]
    assert 'id="universe-all"' not in page


def test_what_is_close_leads_on_within_the_universe(divided, client, db):
    db("DELETE FROM album_close")
    db("INSERT INTO album_close VALUES (3000, 3004, 0, ['Zoe'], [], [])")

    assert '<a href="/galaxies?album=3004">Player 104 – Record 3004 (1990)</a>' in card(client.get("/galaxies?album=3000").text)
    assert "Both with Zoe" in card(client.get("/galaxies?album=3000").text)


@pytest.mark.parametrize("name", ["Player 200", "player 200", " Player 200 "])
def test_an_artist_lights_up_in_all_galaxies(divided, client, name):
    page = client.get("/galaxies", query_string={"artist": name}).text

    # On two albums in one galaxy, and on one that is in none
    assert stars(page, "is-lit") == [3000, 3003, 3005]
    assert "Player 200 : 3 albums in 1 galaxy." in plain(page.partition('id="universe-lit"')[2].partition("</p>")[0].partition(">")[2])
    assert names(page) == ["Around Ann &amp; Co &amp; Bob 2 of 4", "Around Max 0 of 1"]


def test_the_artist_stays_lit_in_a_galaxy_and_on_the_way_back(divided, client):
    page = client.get("/galaxies?galaxy=4&artist=Player+200").text

    assert stars(page, "is-lit") == [3000, 3003]
    assert names(page) == ["Bop 1 of 3", "Dub 1 of 1"]
    assert 'id="universe-all" href="/galaxies?artist=Player%20200"' in page
    assert 'href="/galaxies?album=3000&amp;artist=Player%20200"' in page
    assert re.search(r'id="universe-close"[^>]* href="/galaxies\?galaxy=4&amp;artist=Player%20200"', client.get("/galaxies?album=3000&artist=Player+200").text)


def test_who_made_an_album_lights_up_too(divided, client):
    assert stars(client.get("/galaxies?artist=Player+104").text, "is-lit") == [3004]


def test_a_name_that_is_on_no_album_says_so(divided, client):
    page = client.get("/galaxies", query_string={"artist": '<b>"x&y'}).text

    assert "Nobody on your albums is called “&lt;b&gt;&#34;x&amp;y”" in page and "<b>&#34;" not in page
    assert stars(page, "is-lit") == [] and "has-lit" not in page
    # In an address too
    assert 'href="/galaxies?album=3000&amp;artist=%3Cb%3E%22x%26y"' in page


@pytest.mark.parametrize("query", ["galaxy=99", "album=99", "galaxy=x", "album=x&galaxy=", "artist="])
def test_what_is_not_there_any_more_gives_all_galaxies(divided, client, query):
    answer = client.get(f"/galaxies?{query}")

    assert answer.status_code == 200 and len(stars(answer.text)) == 6
    assert 'id="universe-all"' not in answer.text and 'id="universe-album"' not in answer.text


def test_the_names_to_choose_from(divided, client):
    def found(text: str) -> list:
        return re.findall(r'<option value="([^"]+)"', client.get("/universe_artists", query_string={"artist": text}).text)

    # Those on the most albums first
    assert found("player 20") == ["Player 200", "Player 201"]
    assert found("nobody") == found("") == found(" ") == []


def test_a_collection_that_is_one_group_has_nothing_to_open(load, client):
    load(11, 12, 13)
    page = client.get("/galaxies?album=12").text

    assert stars(page) == [11, 12, 13] and stars(page, "is-open") == [12]
    assert 'id="universe-all"' not in page and "/collection_item/12" in card(page)


def test_a_database_without_galaxies_ignores_what_to_look_at(load, client, db):
    load(11)
    db("DROP TABLE album_place")

    assert client.get("/galaxies?album=11&galaxy=1&amp;artist=x").status_code == 200
    assert client.get("/universe_artists?artist=x").text.strip() == ""
