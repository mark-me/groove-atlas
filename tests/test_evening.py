"""Tests for an evening of records: from one artist to another, each record with something of the one before."""

import datetime as dt
import html
import re

import pytest

from db_operations import DBStorage


@pytest.fixture
def shelf(records, app_dir):
    """Loads a record per artist, and makes these pairs the ones that are close: a style, or someone on both."""

    def run(artists: list, ties: dict) -> None:
        records(*[(id_, by, ["Rock"], []) for id_, by in artists])
        db = DBStorage(str(app_dir / "collection.db"))
        db.execute_sql("DELETE FROM album_close")
        for (one, other), (people, styles) in ties.items():
            db.execute_sql(f"INSERT INTO album_close VALUES ({one}, {other}, 1, {people}, {styles}, [])")

    return run


STYLE = [], ["Rock"]


def line(qty: int) -> tuple[list, dict]:
    """So many records in a row, each by its own artist: 1001 by 501, and so on."""
    return [(1000 + i, [500 + i]) for i in range(1, qty + 1)], {(1000 + i, 1001 + i): STYLE for i in range(1, qty)}


def shown(page: str) -> list:
    return re.findall(r'<li>\s*<p>(.*?)</p>.*?<a href="/collection_item/(\d+)">', page, re.S)


def test_seven_records_each_with_what_it_has_of_the_one_before(shelf, client):
    artists, ties = line(7)
    ties[1003, 1004] = ["Ron Carter"], ["Rock"]
    shelf(artists, ties)

    page = client.get("/evening?from=501&to=507").text

    assert [int(id_) for _, id_ in shown(page)] == list(range(1001, 1008))
    # Someone on both is the reason, also when there is a style too
    assert [why for why, _ in shown(page)] == ["You start here", "Both Rock", "Both Rock", "Both with Ron Carter", *["Both Rock"] * 3]
    assert "Seven records from your shelf. Each" in page
    # The ties work both ways
    assert [int(id_) for _, id_ in shown(client.get("/evening?from=507&to=501").text)] == list(range(1007, 1000, -1))


@pytest.mark.parametrize(("qty", "word"), [(5, "Five"), (6, "Six"), (8, "Eight"), (9, "Nine")])
def test_without_seven_it_takes_another_number_and_says_so(shelf, client, qty, word):
    shelf(*line(qty))

    page = client.get(f"/evening?from=501&to={500 + qty}").text

    assert len(shown(page)) == qty
    assert f"{word} records from your shelf, as it did not work with seven." in page


def test_someone_on_both_goes_before_a_style(shelf, client):
    artists, ties = line(7)
    # Another way from the third to the fifth, along 1014
    ties |= {(1003, 1014): (["Ron Carter"], []), (1014, 1005): (["Ron Carter"], [])}
    shelf([*artists, (1014, [514])], ties)

    assert [int(id_) for _, id_ in shown(client.get("/evening?from=501&to=507").text)][3] == 1014


def test_no_artist_is_there_twice(shelf, client):
    artists, ties = line(7)
    # The fourth is by the second as well
    artists[3] = 1004, [504, 502]
    shelf(artists, ties)

    page = client.get("/evening?from=501&to=507").text

    assert shown(page) == []
    assert "nobody twice" in page


def test_a_group_named_after_someone_is_that_artist(shelf, app_dir, client):
    artists, ties = line(7)
    shelf(artists, ties)
    db = DBStorage(str(app_dir / "collection.db"))
    db.execute_sql("UPDATE artist SET name_artist = 'The Player 502 Quintet' WHERE id_artist = 504")
    db.execute_sql("INSERT INTO artist_members (id_artist, id_member, name_member) VALUES (504, 502, 'Player 502')")

    assert shown(client.get("/evening?from=501&to=507").text) == []
    assert "That is the same artist" in client.get("/evening?from=502&to=504").text


def test_it_says_why_there_is_no_evening(shelf, client):
    shelf([*line(7)[0], (1020, [520])], line(7)[1])

    assert "That is the same artist" in client.get("/evening?from=501&to=501").text
    assert "close to those by Player 520" in client.get("/evening?from=501&to=520").text
    # Four records are not an evening
    assert "No evening of five to nine records" in client.get("/evening?from=501&to=504").text


def test_an_album_that_is_only_close_by_a_related_style_is_no_step(shelf, app_dir, client):
    shelf(*line(7))
    DBStorage(str(app_dir / "collection.db")).execute_sql(
        "UPDATE album_close SET styles = [], related = ['Rock', 'Pop'] WHERE id_release = 1003"
    )

    assert shown(client.get("/evening?from=501&to=507").text) == []


def test_names_lead_to_an_address_with_the_artists(shelf, client):
    shelf(*line(7))

    answer = client.get("/evening?from_q=player 501&to_q=Player 507")

    assert (answer.status_code, answer.location) == (302, "/evening?from=501&to=507")
    assert client.get("/evening?from=501&to=999").status_code == 404


def test_a_name_that_several_share_asks_which_one(shelf, client):
    shelf(*line(7))

    page = html.unescape(client.get("/evening?from_q=Player&to_q=Player 507").text)

    assert "Which “Player”?" in page
    assert 'href="/evening?from=502&to=507"' in page
    assert "no records by an artist called “Nobody”" in client.get("/evening?from=501&to_q=Nobody").text


def test_without_a_choice_it_is_the_evening_of_today(shelf, client, web, monkeypatch):
    shelf(*line(7))
    monkeypatch.setattr(web, "today", lambda: dt.date(2026, 12, 31))

    page = client.get("/evening").text

    assert "The evening of today" in page
    assert len(shown(page)) >= 5
    assert shown(page) == shown(client.get("/evening").text)
    assert "The evening of today" not in client.get("/evening?from=501&to=507").text


def test_the_tab_is_there_also_without_an_evening(shelf, app_dir, client):
    shelf(*line(7))
    assert '<a href="/evening"' in client.get("/songs").text.partition('class="part-tabs"')[2].partition("</nav>")[0]

    db = DBStorage(str(app_dir / "collection.db"))
    db.execute_sql("DELETE FROM album_close WHERE id_release > 1003")
    page = client.get("/songs").text.partition('class="part-tabs"')[2].partition("</nav>")[0]
    assert '<a href="/evening"' in page
    # Then it has your own sets
    assert client.get("/evening").location == "/sets"
    assert "From one to another" not in client.get("/sets").text

    # As before v0.12.0
    db.execute_sql("DROP TABLE album_close")
    assert client.get("/discover").status_code == client.get("/evening", follow_redirects=True).status_code == 200
