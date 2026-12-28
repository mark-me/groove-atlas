"""Tests for the releases of others that an artist appears on."""

import re


def appears_on(page: str) -> list:
    """The address and the title of each release in the part, and nothing when it is not there."""
    part = page.partition('id="collapseAppearsOn"')[2].partition('class="accordion-item"')[0]
    return re.findall(r'<a href="([^"]+)"[^>]*stretched-link">([^<]+)</a>', part)


def test_an_artist_shows_what_they_appear_on_the_best_known_first(load, client):
    load(14)

    page = client.get("/artist/5").text

    # Not their own album that Discogs also lists as a guest role, a bootleg or what they produced
    assert appears_on(page) == [
        ("https://www.discogs.com/master/206", "Hits of the year"),
        ("https://www.discogs.com/master/112", "Second"),
        ("https://www.discogs.com/release/13", "Third"),
        ("https://www.discogs.com/master/205", "Someone else&#39;s"),
    ]
    assert "<i>Various</i>" in page
    assert "In your collection</span>" not in page


def test_what_is_in_the_collection_is_marked_and_opens_its_own_page(load, client):
    load(12, 13, 14)

    page = client.get("/artist/5").text

    # Of the first any version counts, the second is the release itself
    assert appears_on(page)[1:3] == [("/collection_item/12", "Second"), ("/collection_item/13", "Third")]
    assert page.count("In your collection</span>") == 2
    assert client.get("/collection_item/12").status_code == 200


def test_an_artist_who_appears_nowhere_else_does_not_have_the_part(load, client):
    load(12)

    assert "Also appears on" not in client.get("/artist/2").text
