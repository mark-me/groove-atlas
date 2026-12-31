"""Tests for the newest albums on the first page, and what each of them brought."""

import datetime as dt
import html
import re

import pytest

from db_operations import DBStorage

DAY = dt.date(2026, 12, 31)


@pytest.fixture
def execute(app_dir):
    return lambda sql: DBStorage(str(app_dir / "collection.db")).execute_sql(sql)


@pytest.fixture
def shelf(records, execute, web, monkeypatch):
    """Loads records, each with the days ago that it was added, and nothing close to another. It is the day `DAY`."""
    monkeypatch.setattr(web, "today", lambda: DAY)

    def run(*rows: tuple) -> None:
        records(*[row[1:] for row in rows])
        for ago, id_release, *_ in rows:
            execute(f"UPDATE collection_items SET date_added = '{DAY - dt.timedelta(ago)}T12:00:00-08:00' WHERE id_release = {id_release}")
        execute("DELETE FROM album_close")
        # The bass player that every made-up record has
        execute("DELETE FROM release_track_artists")

    return run


@pytest.fixture
def said(client):
    """What the first page says of each new album: the title and the sentence, in that order."""

    def read(address: str = "/") -> list:
        part = client.get(address).text.partition('<section id="just-in"')[2].partition("</section>")[0]
        return [
            tuple(
                html.unescape(re.sub(r"<[^>]*>", "", found[1])) if (found := re.search(pattern, item, re.S)) else None
                for pattern in (r"<h3>(.*?)</h3>", r'<p class="just-in-brought">(.*?)</p>')
            )
            for item in part.split("<li>")[1:]
        ]

    return read


# From long ago: a record by 501 on which 601 plays, and two by 502
OLD = (900, 1, [501], ["Rock"], [601]), (800, 2, [502], ["Rock"], [601]), (700, 3, [502], ["Rock"], [])


def test_each_says_the_first_sentence_that_is_true(shelf, said):
    shelf(
        *OLD,
        (5, 4, [503], ["Dub", "Rock"], [601]),  # A new style goes before a new artist
        (4, 5, [504], ["Rock"], [601]),  # and that before someone who is known
        (3, 6, [502], ["Rock"], [601, 602]),
    )

    assert said() == [
        ("Record 6", "Player 601 is on it, and on 3 of your albums by others"),
        ("Record 5", "Your first by Player 504"),
        ("Record 4", "Your first Dub"),
    ]


def test_without_any_of_these_it_says_what_was_there_already_and_is_closest(shelf, said, execute):
    shelf(*OLD, (5, 4, [502], ["Rock"], []), (4, 5, [501], ["Rock"], []))
    # 5 came later than 4, so that is not it
    execute("INSERT INTO album_close (id_release, id_release_other, place) VALUES (4, 5, 1), (4, 1, 2)")

    assert said() == [("Record 5", None), ("Record 4", "Closest to Record 1, which you have since 2024")]


def test_the_later_of_two_on_a_day_is_not_the_first(shelf, said, execute):
    shelf(*OLD, (5, 4, [503], ["Rock"], []), (5, 5, [503], ["Rock"], []))
    execute("UPDATE collection_items SET date_added = replace(date_added, 'T12', 'T09') WHERE id_release = 5")

    assert said() == [("Record 4", None), ("Record 5", "Your first by Player 503")]


def test_who_only_plays_with_the_same_artist_is_not_worth_saying(shelf, said):
    shelf(*OLD, (90, 4, [502], ["Rock"], [603]), (5, 5, [502], ["Rock"], [603]))

    assert said() == [("Record 5", None)]


def test_a_producer_does_not_play_and_the_one_on_the_most_is_named(shelf, said, execute):
    shelf(*OLD, (90, 4, [501], ["Rock"], [602, 603]), (80, 5, [501], ["Rock"], [603]), (5, 6, [502], ["Rock"], [602, 603, 601]))
    execute("UPDATE release_credits SET role = 'Producer' WHERE id_artist = 601")

    assert said() == [("Record 6", "Player 603 is on it, and on 2 of your albums by others")]


def test_a_group_named_after_someone_you_have_is_not_a_first(shelf, said, execute):
    shelf(*OLD, (5, 4, [503], ["Rock"], []))
    execute("UPDATE artist SET name_artist = 'The Player 501 Quintet' WHERE id_artist = 503")
    execute("INSERT INTO artist_members (id_artist, id_member, name_member) VALUES (503, 501, 'Player 501')")

    assert said() == [("Record 4", None)]


def test_various_is_never_a_first_artist(load, execute, web, monkeypatch, said):
    monkeypatch.setattr(web, "today", lambda: DAY)
    load(12, 17)
    execute("UPDATE collection_items SET date_added = '2026-12-30T12:00:00-08:00' WHERE id_release = 17")
    execute("DELETE FROM album_close")
    execute("DELETE FROM release_track_artists")

    assert said() == [("Hits", None)]


def test_another_pressing_is_not_new(shelf, said, execute):
    shelf(*OLD, (5, 4, [501], ["Rock"], []))
    execute("UPDATE collection_items SET id_master = 900 WHERE id_release IN (1, 4)")

    assert said() == []


@pytest.mark.parametrize(("qty", "shown"), [(19, 12), (20, 0)])
def test_a_day_of_entering_is_left_out(shelf, said, qty, shown):
    shelf(*OLD, *[(3, 100 + i, [502], ["Rock"], []) for i in range(qty)])

    assert len(said()) == shown


def test_new_is_thirty_days(shelf, said):
    shelf(*OLD, (30, 4, [501], ["Rock"], []), (31, 5, [501], ["Rock"], []))
    assert [title for title, _ in said()] == ["Record 4"]


def test_without_a_new_album_the_part_is_not_there(shelf, client, execute):
    shelf(*OLD)
    assert 'id="just-in"' not in client.get("/").text

    execute("UPDATE collection_items SET date_added = NULL")
    assert client.get("/").status_code == 200


def test_three_are_in_sight_and_the_others_open_without_a_script(shelf, client):
    shelf(*OLD, *[(5, 100 + i, [502], ["Rock"], []) for i in range(5)])
    part = client.get("/").text.partition('<section id="just-in"')[2].partition("</section>")[0]
    before, _, after = part.partition("<details>")

    assert (before.count("<li>"), after.count("<li>")) == (3, 2)
    assert "More of what came in</summary>" in after


def test_every_link_opens(shelf, client, execute):
    shelf(*OLD, (5, 4, [503], ["Dub"], []), (4, 5, [504], ["Rock"], []), (3, 6, [502], ["Rock"], [601]), (2, 7, [502], ["Rock"], []))
    execute("INSERT INTO album_close (id_release, id_release_other, place) VALUES (7, 1, 1)")
    part = client.get("/").text.partition('<section id="just-in"')[2].partition("</section>")[0]
    links = {address for address in re.findall(r'href="([^"]*)"', part) if not address.startswith("/help/")}

    assert {"/artist/504", "/person/601", "/collection_item/1", "/collection_items?style=Dub"} <= links
    assert all(client.get(address, follow_redirects=True).status_code == 200 for address in links)


def test_it_needs_nothing_that_an_older_load_did_not_make(shelf, said, execute):
    shelf(*OLD, (5, 4, [501], ["Rock"], []))
    execute("DROP TABLE album_close")
    execute("DROP TABLE album_place")

    assert said() == [("Record 4", None)]
