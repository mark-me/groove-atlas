"""Tests for the band families: who makes one, where they are on the map, and the pages that show them."""

import re

import pytest

import fake_discogs
from db_operations import DBStorage


@pytest.fixture
def families(app_dir):
    from app_explorer.discogs_extractor.families import families

    return families


# Three bands and a solo artist: 201 was in the first two, 202 in the last two, and 203 only in one
MEMBERS = {100: [201, 203], 101: [201, 202], 102: [202], 103: []}


@pytest.fixture
def bands(monkeypatch, records, app_dir):
    """Loads records, with who is a member of which band."""

    def run(*rows: tuple, members: dict = MEMBERS, names: dict | None = None) -> None:
        ids = {*members, *(m for some in members.values() for m in some)}
        made_up = {
            i: ((names or {}).get(i, f"Player {i}"), members.get(i, []), [b for b, some in members.items() if i in some], [], 0) for i in ids
        }
        monkeypatch.setattr(fake_discogs, "ARTISTS", fake_discogs.ARTISTS | made_up)
        records(*rows)
        db = DBStorage(str(app_dir / "collection.db"))
        # The one who is on every record of the made-up Discogs
        db.execute_sql("DELETE FROM release_track_artists")

    return run


ROWS = ((3000, [100], [], [201, 203]), (3001, [101], [], [201, 202]), (3002, [102], [], [202]), (3003, [102], [], []), (3004, [103], [], [201]))


def derive(app_dir) -> None:
    from app_explorer.discogs_extractor.derive_families import DeriveFamilies

    DeriveFamilies(file_db=str(app_dir / "collection.db")).process()


def ids(page: str, kind: str) -> list:
    return [int(id_) for id_ in re.findall(rf'href="/{kind}/(\d+)[?"]', page)]


def test_members_who_went_between_three_bands_make_a_family(families):
    [found] = families({1: {10: {0}, 11: {1, 2}}, 2: {11: {2}, 12: {3}}, 3: {10: {0}}}, {10: {0}, 11: {1, 2}, 12: {3, 4, 5}})

    # Those with the most albums first, and who is in one band only is not named
    assert found == {"artists": [12, 11, 10], "people": {1: {10: {0}, 11: {1, 2}}, 2: {11: {2}, 12: {3}}}, "qty_albums": 6}


@pytest.mark.parametrize("played", [
    {},
    {1: {10: {0}}},
    # Two bands are a tie in the network, and two times two are not one family
    {1: {10: {0}, 11: {1}}},
    {1: {10: {0}, 11: {1}}, 2: {12: {2}, 13: {3}}},
])
def test_what_is_no_family(families, played):
    assert families(played, {i: {i - 10} for i in range(10, 14)}) == []


def test_a_large_family_is_divided_the_same_each_time(families):
    # Four groups of five bands that all have a member in common, with one person between each two groups
    played = {group: {group * 10 + i: {group * 10 + i} for i in range(5)} for group in range(4)}
    played |= {100 + group: {group * 10: {0}, group * 10 + 10: {1}} for group in range(3)}
    albums = {group * 10 + i: {group * 10 + i} for group in range(4) for i in range(5)}
    found = families(played, albums)

    assert sorted(sorted(one["artists"]) for one in found) == [[group * 10 + i for i in range(5)] for group in range(4)]
    assert all(families(played, albums) == found for _ in range(3))


def test_nobody_is_over_another_on_the_map(app_dir):
    from app_explorer.discogs_extractor.family_map import cover_box, person_box, places

    many = [cover_box("The Good, The Bad & The Queen")] * 12 + [person_box("Someone Else")] * 18
    for boxes, lines in (
        (many, [(i % 12, 12 + i // 2) for i in range(36)]), ([cover_box("A")] * 3, [(0, 1), (1, 2)]),
    ):
        spots, width, height = places(boxes, lines)
        for i, ((x, y), (w, h)) in enumerate(zip(spots, boxes)):
            assert w / 2 <= x <= width - w / 2 and h / 2 <= y <= height - h / 2
            for (a, b), (v, k) in zip(spots[:i], boxes):
                assert abs(x - a) >= (w + v) / 2 or abs(y - b) >= (h + k) / 2
        assert places(boxes, lines) == (spots, width, height)


def test_a_line_that_runs_behind_someone_or_crosses_another_is_seen(app_dir):
    from app_explorer.discogs_extractor.family_map import _cross, _is_behind

    assert _cross((0, 0), (10, 10), (0, 10), (10, 0)) and not _cross((0, 0), (10, 0), (0, 5), (10, 5))
    assert _is_behind((0, 0), (100, 0), (50, 5), (20, 20)) and not _is_behind((0, 0), (100, 0), (50, 25), (20, 20))
    # Past the end of the line
    assert not _is_behind((0, 0), (100, 0), (150, 0), (20, 20))


def test_a_family_has_its_artists_and_who_ties_them(bands, client):
    bands(*ROWS)
    overview = client.get("/families").text

    # 102 has the most albums. The guest on 3004 is no member, so 103 is not in it
    assert ids(overview, "family") == [102]
    assert "The family of Player 102 and Player 100" in overview
    assert "3 artists on 4 albums of yours, tied by Player 201 and Player 202" in overview

    page = client.get("/family/102").text
    assert set(re.findall(r'id="who-(\d+)"', page)) == {"100", "101", "102", "201", "202"}
    # Without a choice it opens with who ties the most
    card = page.partition('class="family-card"')[2].partition("</section>")[0]
    assert ">Player 201</h2>" in card and ids(card, "collection_item") == [3000, 3001] and ids(card, "person") == [201]
    whole = page.partition('class="family-list"')[2]
    assert ids(whole, "collection_item") == [3000, 3001, 3002, 3001]


def test_who_is_chosen_lights_up_what_ties_them(bands, client):
    bands(*ROWS)

    def lit(page):
        return {int(i) for i in re.findall(r'id="who-(\d+)"[^>]*class="[^"]*is-lit', page)}, page.count('class="is-lit"')

    assert lit(client.get("/family/102?who=201").text) == ({201, 100, 101}, 2)
    # Of an artist also the bands on the other side of who plays with it
    page = client.get("/family/102?who=100").text
    assert lit(page) == ({201, 100, 101}, 2)
    assert "Player 201</a>, also with Player 101" in page
    # Someone who is not in it chooses nobody
    assert "Player 201</h2>" in client.get("/family/102?who=99").text and client.get("/family/102?who=x").status_code == 200


def test_a_member_who_is_on_none_of_the_albums_ties_nothing(bands, client):
    bands(*ROWS[:2], (3002, [102], [], []))

    assert "There are no families in your collection" in client.get("/families").text


def test_only_producing_does_not_make_a_member_a_tie(bands, client, app_dir):
    bands(*ROWS)
    DBStorage(str(app_dir / "collection.db")).execute_sql("UPDATE release_credits SET role = 'Producer' WHERE id_release = 3002")
    derive(app_dir)

    assert client.get("/family/102").status_code == 404


def test_who_has_albums_of_their_own_is_on_the_map_as_an_artist(bands, client):
    bands(*ROWS[:2], (3002, [201], [], []))
    page = client.get("/family/100").text

    assert re.findall(r'id="who-201"[^>]*class="([^"]*)"', page) == ["is-artist ties is-lit"]
    assert "1 album of their own" in page and ids(page, "artist").count(201) == 1


def test_groups_named_after_one_leader_are_one_artist(bands, client):
    names = {100: "The Ann Trio", 101: "The Ann Quintet", 201: "Ann", 102: "Bebop", 103: "Cool"}
    members = {100: [201], 101: [201], 102: [201], 103: [201]}
    rows = [(3000 + i, [100 + i], [], [201]) for i in range(4)]
    bands(*rows, members=members, names=names)

    # The two are Ann, who also played in the others
    page = client.get("/family/201").text
    assert set(re.findall(r'id="who-(\d+)"', page)) == {"201", "102", "103"}
    assert "2 albums of their own" in page and "The Ann Trio" not in page
    assert client.get("/person/201").status_code == 200 and "/person/201" in page

    # Without one of those, they are two artists and no family
    bands(*rows[:3], members=members, names=names)
    assert "There are no families" in client.get("/families").text


def test_another_artist_of_the_family_leads_to_it(bands, client):
    bands(*ROWS)

    answer = client.get("/family/100?who=202")
    assert (answer.status_code, answer.headers["Location"]) == (302, "/family/102?who=202")


def test_the_tab_has_what_there_is(bands, client, app_dir):
    bands(*ROWS)
    # Families and no scene: the tab opens with those, and there is nothing to switch
    assert "Scenes</a>" in client.get("/people").text
    assert client.get("/scenes").headers["Location"] == "/families"
    assert "scenes-switch" not in client.get("/families").text

    db = DBStorage(str(app_dir / "collection.db"))
    for sql in ("INSERT INTO scene SELECT 201, 3, 1990, 1990", "INSERT INTO scene_person SELECT 201, 201, 0, 3",
                "INSERT INTO scene_album SELECT 201, 3000, 0, 1990, [201]"):
        db.execute_sql(sql)
    for address, chosen in (("/scenes", "Scenes"), ("/families", "Families")):
        switch = client.get(address).text.partition('class="scenes-switch"')[2].partition("</nav>")[0]
        assert re.findall(r'aria-current="page">(\w+)<', switch) == [chosen] and switch.count("<a ") == 2

    db.execute_sql("DELETE FROM family")
    assert "scenes-switch" not in client.get("/scenes").text


def test_a_family_that_went_says_so(bands, client, app_dir):
    bands(*ROWS)
    assert "/families" in client.get("/family/103").text
    DBStorage(str(app_dir / "collection.db")).execute_sql("DELETE FROM release_credits WHERE id_release = 3002")
    derive(app_dir)

    answer = client.get("/family/102")
    assert answer.status_code == 404 and "This family is not there any more" in answer.text
    assert "/families" not in answer.text and "Scenes</a>" not in answer.text


def test_a_database_from_before_the_families_has_none(bands, client, app_dir):
    bands(*ROWS)
    for table in ("family", "family_artist", "family_person", "family_tie"):
        DBStorage(str(app_dir / "collection.db")).execute_sql(f"DROP TABLE {table}")

    assert "The next load does" in client.get("/families").text and client.get("/family/102").status_code == 404
    assert "Scenes</a>" not in client.get("/people").text and client.get("/scenes").status_code == 200
