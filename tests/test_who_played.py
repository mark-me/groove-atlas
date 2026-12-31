"""Tests for who of a band plays on which of its albums, on the page of the band."""

import re

import fake_discogs
import pytest

GUITAR, DRUMS = "Guitar [Lead], Written-By", "Drums"


@pytest.fixture
def band(load, client, monkeypatch):
    """Loads a band 50 with these records, and gives its page.

    Each record has a year, how many tracks, and who did what on it. `members` are the ids of the members.
    """

    def run(records: dict, members: tuple = (51, 52, 53), masters: dict | None = None) -> str:
        people = {id_: (f"Member {id_}", [], [50], [], 0) for id_ in members} | {60: ("Guest", [], [], [], 0)}
        monkeypatch.setattr(fake_discogs, "ARTISTS", fake_discogs.ARTISTS | {50: ("The Band", list(members), [], [], 0)} | people)
        monkeypatch.setattr(fake_discogs, "RELEASES", {id_: (f"Record {id_}", [50], ["Rock"], ["Punk"], credits) for id_, (_, _, credits) in records.items()})
        monkeypatch.setattr(fake_discogs, "MASTERS", masters or {})
        release, item = fake_discogs._release, fake_discogs._collection_item

        def with_tracks(id_release: int) -> dict:
            tracks = [{"position": f"A{number}", "type_": "track", "title": f"Track {number}", "duration": ""} for number in range(records[id_release][1])]
            heading = {"position": "", "type_": "heading", "title": "Side one", "duration": ""}
            return release(id_release) | {"tracklist": [heading, *tracks]}

        def with_year(id_release: int) -> dict:
            row = item(id_release)
            return row | {"basic_information": row["basic_information"] | {"year": records[id_release][0]}}

        monkeypatch.setattr(fake_discogs, "_release", with_tracks)
        monkeypatch.setattr(fake_discogs, "_collection_item", with_year)
        load(*records)
        return client.get("/artist/50").text

    return run


def table(page: str) -> dict | None:
    """The years above the columns, and per member what each column has: the roles, `-` or `?`."""
    if 'id="who-played"' not in page:
        return None
    part = page.partition('id="who-played"')[2].partition("</section>")[0]
    rows = {}
    for row in re.findall(r"<tr.*?</tr>", part.partition("<tbody>")[2], re.S):
        cells = re.findall(r"<td>(.*?)</td>", row, re.S)
        rows[re.search(r'<th scope="row"><a [^>]+>([^<]+)</a>', row)[1]] = [
            found[1] if (found := re.search(r': ([^":]+)"></a>', cell)) else "-" if "not in the credits" in cell else "?" if "no credits known" in cell else cell
            for cell in cells
        ]
    return {"years": re.findall(r"<span>(\d{4}|\?)</span>", part), "rows": rows, "text": re.sub(r"\s+", " ", re.sub(r"<[^>]*>", "", part))}


ALBUMS = {
    501: (1984, 8, [(51, GUITAR), (52, DRUMS)]),
    502: (1990, 8, [(51, GUITAR), (53, DRUMS)]),
    503: (1986, 8, [(51, "Vocals"), (52, "Drums, Producer")]),
}


def test_a_block_for_each_album_that_a_member_plays_on(band):
    found = table(band(ALBUMS))

    assert found["years"] == ["1984", "1986", "1990"]
    # Without the remarks, and without who wrote it or produced it
    assert found["rows"] == {"Member 51": ["Guitar", "Vocals", "Guitar"], "Member 52": ["Drums", "Drums", "-"], "Member 53": ["-", "-", "Drums"]}
    assert list(found["rows"]) == ["Member 51", "Member 52", "Member 53"]
    assert "hatched" not in found["text"] and "On none of these" not in found["text"]


def test_the_block_says_who_plays_what_and_leads_to_the_record(band):
    page = band(ALBUMS)

    assert '<a class="played-block" href="/collection_item/501" aria-label="Member 52 on Record 501, 1984: Drums"></a>' in page
    assert '<th scope="row"><a href="/person/52">Member 52</a></th>' in page


def test_an_album_without_credits_is_hatched_and_a_single_is_not_there(band):
    found = table(band(ALBUMS | {504: (1987, 5, [(60, "Piano"), (51, "Producer")]), 505: (1985, 4, [(51, GUITAR)])}))

    assert found["years"] == ["1984", "1986", "1987", "1990"]
    assert [row[2] for row in found["rows"].values()] == ["?", "?", "?"]
    assert "Of a hatched album Discogs does not have the credits" in found["text"]
    # A guest is no member
    assert "Guest" not in found["text"]


def test_two_pressings_are_one_album_with_the_credits_of_both(band):
    records = ALBUMS | {504: (2011, 9, [(53, "Bass")]), 505: (2012, 3, [(52, "Bells")])}

    found = table(band(records, masters={501: 900, 504: 900, 505: 900}))

    assert len(found["years"]) == 3
    assert [row[0] for row in found["rows"].values()] == ["Guitar", "Bells, Drums", "Bass"]


def test_who_is_on_none_of_them_is_named_below(band):
    found = table(band(ALBUMS, members=(51, 52, 53, 54)))

    assert "Member 54" not in found["rows"]
    assert "On none of these by their credits: Member 54." in found["text"]


def test_one_without_a_year_comes_last(band):
    assert table(band(ALBUMS | {504: (0, 8, [(51, GUITAR)])}))["years"] == ["1984", "1986", "1990", "?"]


@pytest.mark.parametrize("records", [
    # One line-up
    {id_: (year, 8, [(51, GUITAR), (52, DRUMS)]) for id_, year in ((501, 1984), (502, 1985), (503, 1986))},
    # The third has no credits, or is a single
    ALBUMS | {503: (1986, 8, [])},
    ALBUMS | {503: (1986, 4, [(51, GUITAR)])},
    ALBUMS | {503: (1986, 8, [(51, "Producer")])},
])  # fmt: skip
def test_without_something_to_say_the_part_is_not_there(band, records):
    assert table(band(records)) is None


def test_someone_alone_does_not_have_it(band, client):
    band(ALBUMS)

    assert client.get("/artist/51").status_code == 404
    assert table(client.get("/person/51").text) is None


def test_only_the_first_twelve_are_shown_at_first(band):
    members = tuple(range(51, 60)) + tuple(range(61, 66))
    # The last two are on one album, and that is the first one
    records = {
        501: (1984, 8, [(id_, GUITAR) for id_ in members]),
        502: (1985, 8, [(id_, GUITAR) for id_ in members[:12]]),
        503: (1986, 8, [(id_, GUITAR) for id_ in members[:12]]),
    }

    page = band(records, members=members)

    more = re.findall(r'<tr data-more>\s*<th scope="row"><a [^>]+>([^<]+)<', page)
    assert more == ["Member 64", "Member 65"]
    assert "Show 2 more" in page


def test_what_wikidata_calls_a_compilation_is_left_out_when_it_is_on(band, client, settings, app_dir):
    from db_operations import DBStorage

    band(ALBUMS | {504: (1999, 20, [(51, GUITAR)])}, masters={504: 904})
    db = DBStorage(str(app_dir / "collection.db"))
    db.execute_sql("INSERT INTO album_kind VALUES (50, now(), 904, 'compilation'), (50, now(), NULL, NULL)")
    years = lambda: table(client.get("/artist/50").text)["years"]  # noqa: E731

    assert years()[-1] == "1999"
    settings(places="wikidata")
    assert years() == ["1984", "1986", "1990"]
