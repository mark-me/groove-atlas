"""Tests for who is nearly complete: what Wikidata is asked, which albums count, and the part of Discover."""

import re

import fake_discogs
import pytest
import requests

STUDIO, ALBUM, LIVE, COMPILATION, SINGLE = "Q208569", "Q482994", "Q209939", "Q222910", "Q134556"


class Answer:
    """What `requests` gives back."""

    def __init__(self, rows: list) -> None:
        self.rows = [{name: {"value": value} for name, value in row.items()} for row in rows]

    def raise_for_status(self) -> None:
        pass

    def json(self) -> dict:
        return {"results": {"bindings": self.rows}}


@pytest.fixture
def wikidata(app_dir, monkeypatch):
    """Knows these albums: by artist, the number of each master with its kinds. Of the places it knows nothing."""
    from app_explorer.discogs_extractor import extractor_wikidata

    class Wikidata:
        known = {}
        is_silent = False
        # The artists of each question about albums
        asked = []

    made_up = Wikidata()
    made_up.asked = []

    def post(address, data=None, **sent):
        if address != extractor_wikidata.ADDRESS or "P1954" not in data["query"]:
            return Answer([])
        numbers = [int(number) for number in re.findall(r'"(\d+)"', data["query"].partition("}")[0])]
        made_up.asked.append(numbers)
        if made_up.is_silent:
            raise requests.ConnectionError("no way there")
        return Answer([
            {"discogs": str(id_), "master": str(master), "kind": f"http://www.wikidata.org/entity/{kind}"}
            for id_ in numbers for master, kinds in made_up.known.get(id_, {}).items() for kind in kinds
        ])  # fmt: skip

    monkeypatch.setattr(extractor_wikidata.requests, "post", post)
    monkeypatch.setattr(extractor_wikidata.time, "sleep", lambda seconds: None)
    return made_up


@pytest.fixture
def shelf(load, wikidata, settings, monkeypatch):
    """Loads artists with albums: by artist, how many they have in the collection and which masters are missing.

    The masters in the collection are the number of the artist times 1000, and up. All are studio albums, unless
    `known` says otherwise.
    """

    def run(artists: dict, known: dict | None = None, is_on: bool = True, titles: dict | None = None) -> None:
        settings(places="wikidata" if is_on else None)
        releases, masters, lists, everyone = {}, {}, {}, {}
        for id_artist, (qty, missing) in artists.items():
            everyone[id_artist] = (f"Artist {id_artist}", [], [], [], 1)
            have = [id_artist * 1000 + number for number in range(qty)]
            for id_master in have:
                releases[id_master + 500] = (f"Album {id_master}", [id_artist], ["Rock"], ["Punk"], [])
                masters[id_master + 500] = id_master
            lists[id_artist] = [
                fake_discogs._by_solo(id_, (titles or {}).get(id_, f"Album {id_}"), has=10) for id_ in (*have, *missing)
            ]
            wikidata.known[id_artist] = {id_: [STUDIO] for id_ in (*have, *missing)} | (known or {})
        monkeypatch.setattr(fake_discogs, "ARTISTS", fake_discogs.ARTISTS | everyone)
        monkeypatch.setattr(fake_discogs, "RELEASES", releases)
        monkeypatch.setattr(fake_discogs, "MASTERS", masters)
        monkeypatch.setattr(fake_discogs, "LISTS", lists)
        load(*releases)

    wikidata.known = {}
    return run


def nearly(page: str) -> dict:
    """Who is nearly complete, in order, with what is missing."""
    part = re.search(r'<section id="nearly".*?</section>', page, re.S)
    found = {}
    for one in re.split(r"<h3>", part[0])[1:] if part else []:
        found[re.search(r">([^<]+)</a></h3>", one)[1]] = re.findall(r'<li class="is-missed">.*?/>([^<]+)</a>', one, re.S)
    return found


def test_who_has_one_to_three_to_go_and_twice_as_many(shelf, client):
    shelf({
        20: (3, [901]),
        21: (4, [902, 903]),
        22: (3, [904, 905]),  # Not twice as many
        23: (6, [906, 907, 908]),
        24: (8, [909, 910, 911, 912]),  # Too many to go
        25: (2, [913]),  # Two albums is too few
        26: (4, []),  # Nothing to go
        27: (5, [914]),
    })  # fmt: skip

    # The fewest to go first, and then who has the most
    assert nearly(client.get("/discover").text) == {
        "Artist 27": ["Album 914"], "Artist 20": ["Album 901"],
        "Artist 21": ["Album 902", "Album 903"], "Artist 23": ["Album 906", "Album 907", "Album 908"],
    }  # fmt: skip


def test_only_a_studio_album_that_wikidata_knows_counts(shelf, client):
    shelf(
        {20: (4, range(900, 908))},
        known={900: [LIVE], 901: [COMPILATION, STUDIO], 902: [SINGLE], 903: [], 904: ["Q1"], 905: [ALBUM, LIVE], 906: [ALBUM], 907: [STUDIO, ALBUM]},
    )

    assert nearly(client.get("/discover").text) == {"Artist 20": ["Album 906", "Album 907"]}


def test_what_you_have_counts_only_as_a_studio_album_too(shelf, client):
    shelf({20: (4, [901, 902])}, known={20000: [LIVE]})

    # Three of them, and two to go
    assert nearly(client.get("/discover").text) == {}


def test_only_the_list_of_the_artist_at_discogs_counts(shelf, client):
    shelf({20: (3, [901])}, known={999: [STUDIO]})

    assert nearly(client.get("/discover").text) == {"Artist 20": ["Album 901"]}


def test_not_for_me_is_not_missing(shelf, client):
    shelf({20: (4, [901, 902])})

    client.post("/album/master/901/hide", headers={"X-Groove-Atlas": "1"})
    assert nearly(client.get("/discover").text) == {"Artist 20": ["Album 902"]}

    client.post("/album/master/902/hide", headers={"X-Groove-Atlas": "1"})
    assert 'id="nearly"' not in client.get("/discover").text


def test_the_choices_do_not_change_it(shelf, client):
    shelf({20: (3, [901])})

    assert nearly(client.get("/discover?genre=Jazz&decade=1850").text) == {"Artist 20": ["Album 901"]}


def test_after_ten_the_others_are_behind_a_line(shelf, client):
    shelf({id_: (3, [id_ + 880]) for id_ in range(20, 32)})

    page = client.get("/discover").text

    assert len(nearly(page)) == 12
    assert len(nearly(page.partition('<details id="nearly-more">')[0] + "</section>")) == 10
    assert "Show 2 more" in page
    assert "Nearly complete: 12 artists" in page


def test_a_title_cannot_put_html_in_the_page(shelf, client):
    shelf({20: (3, [901])}, titles={901: "<i>x</i>", 20000: '"><i>y</i>'})

    page = client.get("/discover").text

    assert "<i>x</i>" not in page and "<i>y</i>" not in page


def test_with_wikidata_off_nothing_is_asked_and_the_page_leads_to_the_switch(shelf, client, wikidata, query):
    shelf({20: (3, [901])}, is_on=False)

    page = client.get("/discover").text

    assert wikidata.asked == []
    assert query("SELECT * FROM album_kind") == []
    assert re.search(r'<section id="nearly".*?href="/config/loading#places".*?</section>', page, re.S)
    assert nearly(page) == {}


def test_turning_it_off_hides_it_and_the_next_load_removes_it(shelf, client, settings, query):
    shelf({20: (3, [901])})

    settings(places=None)
    assert nearly(client.get("/discover").text) == {}

    shelf({20: (3, [901])}, is_on=False)
    assert query("SELECT * FROM album_kind") == []


def test_before_the_load_the_page_says_that_it_asks(shelf, client, settings):
    shelf({20: (3, [901])}, is_on=False)
    settings(places="wikidata")

    assert "The next load asks Wikidata which albums" in client.get("/discover").text


def test_a_collection_without_an_artist_with_three_albums_says_nothing(shelf, client, wikidata):
    shelf({20: (2, [901])})

    assert wikidata.asked == []
    assert 'id="nearly"' not in client.get("/discover").text


def test_a_load_goes_on_when_wikidata_is_silent_and_the_next_asks_again(shelf, client, wikidata, query, monkeypatch):
    from app_explorer.tasks import discogs_etl

    results, run = [], discogs_etl.run
    monkeypatch.setattr(discogs_etl, "run", lambda: results.append(run()))
    wikidata.is_silent = True
    shelf({20: (3, [901])})

    assert results[0]["wikidata_missing"] is True and results[0]["records"] == 3
    assert query("SELECT * FROM album_kind") == []

    wikidata.is_silent = False
    shelf({20: (3, [901])})

    assert results[1]["wikidata_missing"] is False
    assert nearly(client.get("/discover").text) == {"Artist 20": ["Album 901"]}


def test_what_is_known_stays_when_wikidata_is_silent_later(shelf, client, wikidata):
    shelf({20: (3, [901])})
    wikidata.is_silent = True
    shelf({20: (3, [901]), 21: (3, [902])})

    # It asked for the new one only, twice
    assert wikidata.asked == [[20], [21], [21]]
    assert nearly(client.get("/discover").text) == {"Artist 20": ["Album 901"]}


def test_an_artist_without_an_album_at_wikidata_is_not_asked_for_each_time(shelf, wikidata, query):
    shelf({20: (3, [901])}, known=dict.fromkeys((20000, 20001, 20002, 901), []))
    shelf({20: (3, [901])})

    assert wikidata.asked == [[20]]
    assert query("SELECT id_artist, id_master, kind FROM album_kind") == [(20, None, None)]


@pytest.mark.parametrize("number", ["1001583-The-Beatles-Bad-Boy-", "", "²", "9" * 40, "-5", "12.5"])
def test_a_number_that_is_none_is_skipped(app_dir, number):
    from app_explorer.discogs_extractor.extractor_kinds import kinds_of

    rows = [{"master": number, "kind": f"http://www.wikidata.org/entity/{STUDIO}"}, {"master": "7", "kind": f"http://www.wikidata.org/entity/{ALBUM}"}]

    assert kinds_of(rows) == {7: "studio"}


@pytest.mark.parametrize(("kinds", "kind"), [
    ([STUDIO], "studio"), ([ALBUM], "studio"), ([STUDIO, LIVE], "live"), ([ALBUM, COMPILATION], "compilation"),
    ([SINGLE], "single"), (["Q169930", ALBUM], "ep"), (["Q4176708", ALBUM], "soundtrack"), (["Q963099", ALBUM], "remix"),
    (["Q10590726", ALBUM], "video"), (["Q20089094", ALBUM], "video"), (["Q1"], "other"),
])  # fmt: skip
def test_what_kind_an_album_is(app_dir, kinds, kind):
    from app_explorer.discogs_extractor.extractor_kinds import kinds_of

    for some in (kinds, kinds[::-1]):
        assert kinds_of([{"master": "7", "kind": f"http://www.wikidata.org/entity/{one}"} for one in some]) == {7: kind}
