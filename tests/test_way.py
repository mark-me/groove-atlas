"""Tests for the way from one artist to another."""

import pytest

from test_network import EVERYTHING, on_the_way

NAMES = {1: "One", 2: "Two", 3: "Three", 4: "Four"}


@pytest.fixture
def find_way(app_dir):
    from app_explorer.analytics.way import find_way

    return find_way


def test_two_guests_on_an_album_are_one_step_apart(find_way):
    edges = [(1, 3, "credit", 9, "One: Bass"), (2, 3, "credit", 9, "Two: Drums"), (3, 4, "credit", 9, "Four: Flute")]

    (step,) = find_way(edges, NAMES, 1, 2)

    # Not what the others did on it
    assert (step.id_artist, step.id_album, step.parts) == (2, 9, ["One: Bass", "Two: Drums"])


def test_the_shortest_way_wins_then_an_album_then_the_one_with_the_fewest_people(find_way):
    member, small, large = (1, 2, "member", None, None), (1, 2, "together", 8, None), (1, 2, "together", 7, None)

    assert find_way([member], NAMES, 1, 2)[0].ties == ["member"]
    assert find_way([member, small], NAMES, 1, 2)[0].id_album == 8
    assert find_way([large, (2, 3, "together", 7, None), small], NAMES, 1, 2)[0].id_album == 8
    around = [(1, 3, "together", 5, None), (2, 3, "together", 6, None)]
    assert [step.id_artist for step in find_way([member, *around], NAMES, 1, 2)] == [2]


def test_without_a_way_there_is_none_and_to_yourself_it_has_no_steps(find_way):
    assert find_way([(1, 2, "member", None, None)], NAMES, 1, 4) is None
    assert find_way([(1, 2, "member", None, None), (3, 4, "member", None, None)], NAMES, 1, 4) is None
    assert find_way([], NAMES, 1, 1) == []


def test_the_way_shows_the_album_two_artists_are_on(load, client):
    load(*EVERYTHING)

    page = client.get("/connections?artist=3&to=5").text

    assert on_the_way(page) == [3, 5]
    way = page.partition('class="net-way"')[2].partition("</ol>")[0]
    assert "/collection_item/14" in way and "Fourth" in way and "Ann O&#39;Neil: Bass" in way
    assert "By both" not in way
    assert "/collection_item/14" not in client.get("/connections?artist=3&to=5&ties=member").text
