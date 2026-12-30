"""Tests for everything an artist made. Artist 5 made what is in the list of the fake Discogs."""

import re

import fake_discogs
import pytest

from db_operations import DBStorage


@pytest.fixture
def analytics(app_dir):
    from app_explorer import analytics

    return analytics


@pytest.fixture
def execute(app_dir):
    return lambda sql: DBStorage(str(app_dir / "collection.db")).execute_sql(sql)


@pytest.fixture
def many(monkeypatch):
    """Gives artist 5 this many releases besides record 14, the first the best known."""

    def change(qty: int) -> None:
        rows = [fake_discogs._by_solo(1000 + n, f"Release {n}", has=10000 - n) | {"year": 1950 + n % 60} for n in range(qty)]
        monkeypatch.setattr(fake_discogs, "DISCOGRAPHY", [fake_discogs._by_solo(114, "Fourth", has=1), *rows])

    return change


def record(id_: int, year: int | None = 1990, id_master: int | None = None) -> dict:
    return {"id_release": id_, "id_master": id_master, "title": f"Record {id_}", "year": year, "url_cover": None}


def release(id_: int, has: int | None = None, owned: int | None = None, kind: str = "master", year: int = 1990) -> dict:
    return {
        "type": kind, "id_master": id_, "title": f"Release {id_}", "year": year, "qty_has": has,
        "id_release_owned": owned, "url_thumb": "", "url_discogs": f"https://www.discogs.com/{kind}/{id_}", "album": None, "is_wanted": False,
    }


def section(page: str) -> str:
    return page.partition('<section id="work"')[2].partition("</section>")[0]


def shown(page: str) -> list:
    """The address and the title of each cover, in its order."""
    return re.findall(r'<li class="is-[^>]*>\s*<a href="([^"]+)"[^>]*><span class="work-frame">.*?</span>([^<]+)</a>', section(page))


def numbers(page: str) -> list:
    """The buttons, with their numbers."""
    return re.findall(r'<a id="work-(?:all|have|miss)"[^>]*>([^<]+)</a>', section(page))


# What is there


def test_every_release_is_there_once(load, client):
    load(14)

    page = client.get("/artist/5").text

    # Two in the list of Discogs are the record that is there: any version counts
    assert shown(page) == [
        ("/collection_item/14", "Fourth"),
        ("/album/master/201", "Little known"),
        ("https://www.discogs.com/release/203", "One version"),
        ("/album/master/202", "Well known"),
    ]
    assert numbers(page) == ["All 4", "You have 1", "You miss 3"]
    assert "5,000 have it" in section(page)


def test_two_records_of_one_album_are_both_there_with_its_number(analytics):
    found = analytics.works(
        [record(1, id_master=100), record(2, id_master=100), record(3)],
        [release(100, 500, owned=1), release(2, 7, owned=2, kind="release"), release(101, 30)],
    )

    assert [(item["id_release"], item["qty_has"]) for item in found["have"]] == [(1, 500), (2, 500), (3, None)]
    assert [item["url_discogs"] for item in found["miss"]] == ["https://www.discogs.com/master/101"]


def test_a_record_under_another_name_is_there_too(analytics):
    # Both are versions of record 8, which does not name this artist
    found = analytics.works([record(1)], [release(100, 5, owned=8), release(8, 9, owned=8, kind="release")])

    assert [(item["id_release"], item["qty_has"]) for item in found["have"]] == [(1, None), (8, 9)]
    assert found["miss"] == []


# The sizes


def sizes(found: dict) -> list:
    return [item["size"] for item in found["miss"]]


def test_a_third_has_each_size_the_best_known_the_largest(analytics):
    found = analytics.works([], [release(n, 100 - n) for n in range(9)])

    assert sizes(found) == ["large"] * 3 + ["middle"] * 3 + ["small"] * 3
    # As many people is as large
    assert len(set(sizes(analytics.works([], [release(n, 5 if n < 4 else 1) for n in range(6)]))[:4])) == 1


@pytest.mark.parametrize("numbers", [[None, None, None], [5], [5, 5, 5]])
def test_without_a_difference_all_are_the_middle_size(analytics, numbers):
    assert set(sizes(analytics.works([], [release(n, has) for n, has in enumerate(numbers)]))) == {"middle"}


def test_one_that_is_not_known_is_the_middle_size(analytics):
    assert sizes(analytics.works([], [release(1, 50), release(2, 1), release(3)])) == ["large", "middle", "middle"]


def test_without_numbers_the_page_says_so(load, client, execute):
    load(14)
    for column in ("qty_has", "qty_want"):
        execute(f"ALTER TABLE artist_masters DROP COLUMN {column}")

    part = section(client.get("/artist/5").text)

    assert "is not known yet" in part and "A larger cover" not in part and "have it</" not in part
    assert set(re.findall(r'<li class="is-(\w+)', part)) == {"middle"}


# The decades


def test_the_decades_are_in_order_and_what_has_no_year_is_last(analytics):
    items = [{"title": title, "year": year} for title, year in (("b", 1979), ("A", 1979), ("z", 1970), ("c", None), ("d", 2000), ("e", 1980))]

    found = [(decade["name"], [item["title"] for item in decade["items"]]) for decade in analytics.by_decade(items)]

    assert found == [("1970s", ["z", "A", "b"]), ("1980s", ["e"]), ("2000s", ["d"]), ("Without a year", ["c"])]


def test_an_artist_without_years_has_a_page(load, client, execute):
    load(14)
    for table, column in (("artist_masters", "year"), ("collection_items", "year_released"), ("release", "year")):
        execute(f"UPDATE {table} SET {column} = 0")

    part = section(client.get("/artist/5").text)

    assert re.findall(r"<h3>([^<]+)</h3>", part) == ["Without a year"]
    assert part.count('<span class="work-frame">') == 4


# What to show


@pytest.mark.parametrize(
    ("chosen", "qty_miss", "qty", "expected"),
    [
        (None, 30, 24, (None, 25, 24, 48)), ("miss", 30, 48, ("miss", 30, 30, None)), ("have", 30, 24, ("have", 1, 0, None)),
        ("other", 30, 24, (None, 25, 24, 48)), ("miss", 0, 24, (None, 1, 0, None)),
    ],
)
def test_what_is_chosen_of_the_work(analytics, chosen, qty_miss, qty, expected):
    found = analytics.works([record(1)], [release(100 + n) for n in range(qty_miss)])

    work = analytics.choose_work(found, chosen, qty)

    assert (work["chosen"], sum(len(d["items"]) for d in work["decades"]), work["qty_shown"], work["more"]) == expected
    assert (work["qty_have"], work["qty_miss"]) == (1, qty_miss)


def test_the_buttons_choose_and_keep_their_numbers(load, client):
    load(14)

    have, miss = (client.get(f"/artist/5?work={show}").text for show in ("have", "miss"))

    assert [address for address, _ in shown(have)] == ["/collection_item/14"]
    assert len(shown(miss)) == 3 and all(address.startswith(("https", "/album/")) for address, _ in shown(miss))
    assert numbers(have) == numbers(miss) == ["All 4", "You have 1", "You miss 3"]
    assert re.findall(r'id="work-(\w+)"[^>]*aria-current="true"', have + miss) == ["have", "miss"]
    # Something else is all of it
    assert len(shown(client.get("/artist/5?work=x&shown=y").text)) == 4


def test_a_long_list_starts_with_the_best_known_and_ends_with_all(load, client, many):
    many(50)
    load(14)

    qtys, address = [], "/artist/5"
    while address:
        page = client.get(address).text
        titles = [title for _, title in shown(page)]
        qtys.append(len(titles))
        assert "Fourth" in titles and "Release 0" in titles
        assert numbers(page) == ["All 51", "You have 1", "You miss 50"]
        more = re.search(r'id="work-more" href="([^"#]+)#work"', page)
        address = more and more[1].replace("&amp;", "&")
    assert qtys == [25, 49, 51]
    assert "Showing the 24 best known of the 50 you miss" in client.get("/artist/5").text
    assert "Show more" not in section(client.get("/artist/5?work=have").text)
    assert len(shown(client.get("/artist/5?shown=-3").text)) == 25


def test_with_only_records_you_have_there_is_nothing_to_choose(load, client, execute):
    load(14)
    execute("DELETE FROM artist_masters")

    page = client.get("/artist/5?work=miss").text

    assert shown(page) == [("/collection_item/14", "Fourth")]
    assert numbers(page) == [] and "A dashed one" not in page and "you miss" not in page


def test_having_and_missing_are_in_words_too(load, client):
    load(14)

    part = section(client.get("/artist/5").text)

    for item in part.split("<li ")[1:]:
        assert (", in your collection<" in item) == ("is-have" in item.partition(">")[0])
        assert (", not in your collection" in item) != ("is-have" in item.partition(">")[0])
        # Without details it has no page here
        assert (", opens at Discogs<" in item) == ('<a href="/' not in item)


@pytest.mark.parametrize("part", ["records", "miss", "works", "missing", "others"])
def test_an_address_of_before_leads_to_its_part(load, client, part):
    load(11, 12, 13, 14, 15)

    page = client.get("/artist/3").text

    assert page.count(f' id="{part}"') == 1
    place = page.index(f' id="{part}"')
    assert (place < page.index('id="work"')) == (part != "others")
    assert (place < page.index('id="around"')) and (part != "others" or place > page.index("Everything they made"))


# The ways to the page and back


def test_the_station_is_kept_for_the_way_back(load, client):
    load(11, 15)

    assert 'href="/artist/1?genre=Rock&amp;style=Punk"' in client.get("/artists?genre=Rock&style=Punk").text
    page = client.get("/artist/1?genre=Rock&style=Punk").text
    assert 'href="/artists?genre=Rock&amp;style=Punk">‹ Back to Punk<' in page
    assert 'href="/artist/1?genre=Rock&amp;style=Punk&amp;work=miss#work"' in page
    assert "Back to" not in client.get("/artist/1?genre=Jazz").text
    assert "Back to" not in client.get("/artist/1").text


def test_a_genre_and_a_style_lead_to_their_station(load, client):
    load(11)

    page = client.get("/artist/1").text

    assert 'href="/artists?genre=Rock">Rock<' in page and 'href="/artists?style=Indie+Rock">Indie Rock<' in page
