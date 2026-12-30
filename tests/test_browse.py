"""Tests for Artists and Records: the one of today, the tuner, and the list of what is on."""

import datetime as dt
import re

import pytest

from db_operations import DBStorage

DAY = dt.date(2026, 12, 29)
# As in the collection: "Various" of record 17 and "No Artist" of 18 have no page
ALL = (11, 12, 13, 14, 15, 16, 17, 18)


@pytest.fixture
def tuner(app_dir):
    from app_explorer.analytics import tuner

    return tuner


@pytest.fixture
def execute(app_dir):
    return lambda sql: DBStorage(str(app_dir / "collection.db")).execute_sql(sql)


@pytest.fixture
def today(app_dir):
    """The one of a day, `record` or `artist`, from the collection that is loaded."""
    from app_explorer.analytics import Today, Tuner

    def choose(kind: str, day: dt.date | None = DAY, not_this: int | None = None) -> dict:
        file_db = str(app_dir / "collection.db")
        return getattr(Today(file_db), kind)(Tuner(file_db).records(), day, not_this)

    return choose


def record(id_: int, genres: str = "Rock", styles: str = "", artists: tuple = (1,), year: int | None = 1990) -> dict:
    """A record as the tuner reads it. Artist 0 has no page."""
    return {
        "id_release": id_, "title": f"Record {id_}", "year": year, "url_cover": None,
        "genres": set(filter(None, genres.split("|"))), "styles": set(filter(None, styles.split("|"))),
        "artists": [{"id_artist": a, "name": f"Artist {a}", "has_page": a != 0} for a in artists],
    }


def collection(*records: dict) -> dict:
    return {r["id_release"]: r for r in records}


def listed(page: str, part: str = "station") -> list:
    """The ids in the list, in its order: of the first link of each."""
    items = page.partition(f'id="{part}-list"')[2].partition("</ul>")[0].split("<li>")[1:]
    return [int(re.search(r'href="/(?:artist|collection_item)/(\d+)["?]', item)[1]) for item in items]


def stations(page: str) -> list:
    return re.findall(r'class="tuner-station[^>]*>([^<]*)<', page)


# The tuner


def test_the_dial_has_all_and_the_eight_styles_with_the_most_records(tuner):
    names = [f"Style {letter}" for letter in "abcdefghij"]
    # The last two have as many as the eighth, so the alphabet decides
    records = [record(n * 100 + k, styles=name) for n, name in enumerate(names) for k in range(max(9 - n, 2))]

    station = tuner.tune(collection(*records), "Rock")

    assert [one["name"] for one in station["stations"]] == [None, *names[:8]]
    assert station["more"] == [{"name": "Style i", "qty": 2}, {"name": "Style j", "qty": 2}]
    places = [one["place"] for one in station["stations"]]
    assert places == sorted(places) and 0 < places[0] and places[-1] < 100


def test_a_smaller_style_that_is_on_is_at_the_end_of_the_dial(tuner):
    records = [record(n * 10 + k, styles=f"Style {n}") for n in range(10) for k in range(10 - n)]

    station = tuner.tune(collection(*records), "Rock", "Style 9")

    assert [one["name"] for one in station["stations"]][-1] == "Style 9"
    assert (station["before"], station["after"]) == ("Style 7", None)


@pytest.mark.parametrize("qty, sides", [(0, ["on"]), (1, ["on", "after"]), (2, ["on", "after", "before"])])
def test_the_dial_goes_round_and_names_the_neighbours(tuner, qty, sides):
    records = [record(n, styles=f"Style {n}") for n in range(qty)] or [record(1)]

    station = tuner.tune(collection(*records))

    assert [one["side"] for one in station["stations"]] == sides
    assert station["has_others"] is (qty > 0)


def test_a_station_in_a_genre_has_the_records_with_both(tuner):
    records = collection(
        record(1, "Rock|Pop", "Folk Rock"), record(2, "Rock", "Folk Rock|Prog Rock"), record(3, "Pop", "Folk Rock"), record(4, "Rock"),
    )

    assert set(tuner.tune(records, "Rock", "Folk Rock")["records"]) == {1, 2}
    assert set(tuner.tune(records, None, "Folk Rock")["records"]) == {1, 2, 3}
    assert set(tuner.tune(records, "Rock")["records"]) == {1, 2, 4}


def test_what_is_often_heard_with_a_style_shares_the_most_records(tuner):
    records = collection(
        record(1, styles="A|B"), record(2, styles="A|B|C"), record(3, styles="A|D"), record(4, "Pop", "A|E"), record(5, "Pop", "A|E"),
    )

    assert tuner.tune(records, "Rock", "A")["often"] == ["B", "C"]
    assert tuner.tune(records, None, "A")["often"] == ["B", "E"]
    assert tuner.tune(records, "Rock")["often"] == []


def test_the_years_are_those_of_the_records_that_have_one(tuner):
    records = collection(record(1, year=1979), record(2, year=None), record(3, year=1961))

    station = tuner.tune(records)

    assert (station["first_year"], station["last_year"]) == (1961, 1979)
    assert tuner.tune(collection(record(2, year=None)))["first_year"] is None


def test_a_station_that_is_gone_gives_what_is_left_of_the_address(tuner):
    records = collection(record(1, styles="A"))

    assert (tuner.tune(records, "Jazz", "A")["name"], tuner.tune(records, "Rock", "Z")["name"]) == ("A", "All Rock")
    assert tuner.tune({})["name"] == "Everything"


def test_on_artists_the_numbers_count_artists_with_a_page(tuner):
    records = collection(
        record(1, "Rock", "A", (1, 2)), record(2, "Rock", "A", (1,)), record(3, "Pop", "B", (0,)), record(4, "Jazz", "A", (0, 3)),
    )

    station = tuner.tune(records, count_artists=True)

    # Nobody to show in Pop, so it is not there
    assert station["genres"] == [{"name": None, "qty": 3}, {"name": "Rock", "qty": 2}, {"name": "Jazz", "qty": 1}]
    assert [(a["id_artist"], a["qty"]) for a in station["artists"]] == [(1, 2), (2, 1), (3, 1)]


@pytest.mark.parametrize(
    "records_each, sizes",
    [
        ([5, 4], []),
        ([5, 4, 3], [(1, 1), (2, 2)]),
        ([1] * 5, [(3, 5)]),
        ([1] * 30, [(4, 13)]),
        ([9, 9, 4, 4, 4, 1], [(2, 2), (3, 4)]),
        (list(range(20, 0, -1)), [(1, 1), (2, 3), (3, 4), (4, 5)]),
    ],
)
def test_the_line_up_gives_as_many_records_the_same_size(tuner, records_each, sizes):
    rows = tuner.line_up([{"id_artist": n, "name": str(n), "qty": qty} for n, qty in enumerate(records_each)])

    assert [(row["size"], len(row["artists"])) for row in rows] == sizes
    size_of = {}
    for row in rows:
        for artist in row["artists"]:
            assert size_of.setdefault(artist["qty"], row["size"]) == row["size"]


# The pages


def test_every_record_with_a_genre_can_be_reached_through_the_tuner(load, client):
    load(*ALL)
    page = client.get("/collection_items").text
    genres = re.findall(r'id="genre-\d+" href="([^"]+)"', page)

    found = set()
    for address in genres:
        in_genre = client.get(address.replace("&amp;", "&")).text
        for style in re.findall(r'id="(?:style|more)-\d+" href="([^"]+)"', in_genre):
            on = listed(client.get(style.replace("&amp;", "&")).text)
            assert on, style
            found |= set(on)

    assert found == set(ALL)
    assert len(genres) == 5


@pytest.mark.parametrize("address", ["/artists", "/collection_items"])
def test_the_numbers_are_those_of_what_a_station_shows(load, client, address):
    load(*ALL)
    page = client.get(address).text

    pills = re.findall(r'id="genre-\d+" href="([^"]+)".*?<small>(\d+)</small>', page)

    assert len(pills) >= 4
    for link, qty in pills:
        on = client.get(link.replace("&amp;", "&")).text
        assert len(listed(on)) == int(qty)
        assert f"Showing {qty} of {qty}" in on


def test_a_record_that_is_there_twice_is_on_the_station_once(load, client, execute):
    load(11, 12)
    execute("INSERT INTO collection_items SELECT * REPLACE (id_instance + 5000 AS id_instance) FROM collection_items WHERE id_release = 12")

    assert listed(client.get("/collection_items").text) == [11, 12]


def test_the_list_is_in_the_order_of_the_title_without_what_is_in_front(load, client, execute):
    load(11, 12, 14)
    execute("UPDATE collection_items SET title = '\"zebra\"' WHERE id_release = 11")
    execute("UPDATE collection_items SET title = '...And so on' WHERE id_release = 14")

    assert listed(client.get("/collection_items").text) == [14, 12, 11]


def test_a_search_looks_through_all_of_the_collection(load, client):
    load(11, 12, 14)

    page = client.get("/collection_items?genre=Rock&q=fourth").text

    assert listed(page, "search") == [14]
    # For when the field is emptied
    assert listed(page) == [11, 12]
    assert client.get("/collection_items_search?genre=Rock&q=fourth").headers["HX-Replace-Url"] == "/collection_items?genre=Rock&q=fourth"
    assert client.get("/collection_items_search?genre=Rock&q=").headers["HX-Replace-Url"] == "/collection_items?genre=Rock"
    assert client.get("/collection_items_search?genre=Rock&q=").text == ""


def test_a_long_list_comes_in_steps_that_the_address_remembers(load, client, execute, web):
    load(14)
    execute("INSERT INTO collection_items SELECT c.* REPLACE (id_release + i AS id_release, 'Volume ' || LPAD(i::VARCHAR, 2, '0') AS title) FROM collection_items c, range(1, 51) r(i)")
    step = web.QTY_PER_STEP

    page = client.get("/collection_items").text
    more = client.get(f"/collection_items_more?shown={2 * step}")
    last = client.get(f"/collection_items_more?shown={3 * step}")

    assert len(listed(page)) == step and f"shown={2 * step}" in page
    assert more.text.count("<li>") == step and 'hx-swap-oob="true"' in more.text
    assert last.text.count("<li>") == 51 - 2 * step and "Show more" not in last.text
    # Together they are the whole list, and going back has as much of it
    whole = client.get("/collection_items?shown=51").text
    ids = [int(i) for text in (page.partition('id="station-list"')[2], more.text, last.text) for i in re.findall(r'<li><a href="/collection_item/(\d+)["?]', text)]
    assert ids == listed(whole) and len(set(ids)) == 51
    assert len(listed(client.get(more.headers["HX-Replace-Url"]).text)) == 2 * step
    assert len(listed(client.get("/collection_items_search?q=volume").text, "search")) == step


def test_what_a_list_shows_is_known_without_a_page(load, app_dir):
    from app_explorer.analytics import browse, first_of_station

    load(*ALL)
    file_db = str(app_dir / "collection.db")

    on = browse(file_db, "collection_items", genre="Rock", style="Punk")
    found = browse(file_db, "artists", genre="Rock", text=" ann ")

    assert [r["id_release"] for r in on["found"]["shown"]] == [15, 17, 12, 16]
    assert on["choice"] == {"genre": "Rock", "style": "Punk", "q": None} and on["found"]["more"] is None
    # A search goes past the station, which is still there for when the field is emptied
    assert [a["name"] for a in found["found"]["shown"]] == ["Ann O'Neil", "Annie"]
    assert (found["text"], found["choice"]["q"]) == ("ann", "ann")
    assert {a["name"] for a in first_of_station(file_db, found)["shown"]} == {"The Duo", "Other Band", "Annie"}


@pytest.mark.parametrize(
    ("qty", "shown", "more", "added"), [(1, 24, 48, 24), (25, 48, 72, 24), (49, 50, None, 2), (0, 24, 48, 24), (-30, 24, 48, 24)]
)
def test_a_list_grows_in_whole_steps(app_dir, qty, shown, more, added):
    from app_explorer.analytics.paging import in_steps, last_step

    first, next_qty = in_steps(list(range(50)), qty)

    assert (first, next_qty) == (list(range(shown)), more)
    assert last_step(first) == first[-added:]
    assert in_steps([], qty) == ([], None) and last_step([]) == []


@pytest.mark.parametrize(
    ("genre", "style", "name"),
    [("Rock", "Punk", "Punk"), ("Rock", None, "All Rock"), (None, "Punk", "Punk"), (None, None, None), ("", "", None), ("Jazz", "Punk", None), ("Rock", "Folk", None)],
)
def test_the_way_back_is_to_a_station_that_it_is_on(tuner, genre, style, name):
    station = tuner.station_of(genre, style, ["Rock"], ["Punk"])

    assert (station and station["name"]) == name


@pytest.mark.parametrize("shown", ["0", "-5", "x", "99999999999999999999"])
def test_a_strange_number_to_show_gives_a_page(load, client, shown):
    load(11, 12)

    for address in ("/collection_items", "/artists", "/collection_items_more", "/artists_more"):
        assert client.get(address, query_string={"shown": shown}).status_code == 200


def test_a_name_with_signs_stays_a_name(load, client, execute):
    load(11, 12)
    execute("UPDATE release_genres SET name_genre = 'Folk, World, & Country'")
    execute("UPDATE release_styles SET name_style = '<b>Rhythm & Blues' WHERE name_style = 'Punk'")

    page = client.get("/collection_items", query_string={"genre": "Folk, World, & Country", "style": "<b>Rhythm & Blues"}).text

    assert listed(page) == [12]
    assert "<b>Rhythm" not in page and "&lt;b&gt;Rhythm &amp; Blues" in page


def test_the_old_addresses_lead_to_the_pages(load, client):
    load(12)

    assert client.get("/artists_all").location == "/artists"
    assert client.get("/collection_items_all").location == "/collection_items"


@pytest.mark.parametrize("releases", [(), (17,), (18,)])
def test_without_an_artist_to_show_the_pages_open(load, client, releases):
    load(*releases)

    for address in ("/artists", "/collection_items"):
        answer = client.get(address)
        assert answer.status_code == 200
        assert ('id="today"' in answer.text) == (address == "/collection_items" and bool(releases))


# The one of today


def test_the_one_of_today_stays_all_day_and_changes(load, client, today, web, monkeypatch):
    load(*ALL)
    monkeypatch.setattr(web, "today", lambda: DAY)

    def opened(address: str) -> str:
        return re.search(r'<section class="opener".*?<h2>(.*?)</h2>', client.get(address).text, re.S)[1]

    for kind, address, name in (("record", "/collection_items", "title"), ("artist", "/artists", "name")):
        assert {opened(address) for _ in range(3)} == {today(kind)[name].replace("'", "&#39;")}
        assert len({today(kind, DAY + dt.timedelta(days=n))[name] for n in range(30)}) > 2


def test_another_one_is_another(load, today):
    load(11, 14)

    assert {today("record", None, not_this=11)["id_release"] for _ in range(20)} == {14}
    load(14)
    # There is no other
    assert today("record", None, not_this=14)["id_release"] == 14


def test_the_ways_on_from_a_record(load, client, today, execute):
    load(11, 12, 14)
    execute("UPDATE collection_items SET year_released = 1950 WHERE id_release = 14")
    execute("UPDATE artist_masters SET year = 1950 WHERE id_master IN (14, 114)")

    first, fourth = today("record", not_this=14), today("record", None, not_this=11)
    while first["id_release"] != 11:
        first = today("record", None, not_this=14)
    while fourth["id_release"] != 14:
        fourth = today("record", None, not_this=11)

    # Ann plays on the first, and has a bass part on the second. The artist who only drew does not count
    assert (first["person"]["name_artist"], first["person"]["qty_others"]) == ("Ann O'Neil", 2)
    assert first["same_year"] == {"year": 1990, "qty": 1, "titles": ["Second"]}
    assert first["added"] == dt.date(2020, 1, 1)
    # The only one of its year, by who misses two albums
    assert fourth["same_year"] is None
    assert fourth["missing"]["qty"] == 3
    assert [r["title"] for r in fourth["missing"]["releases"]] == ["Well known", "Little known"]


def test_the_ways_on_from_an_artist(load, today):
    load(11, 12, 14)

    duo = today("artist", None)
    while duo["id_artist"] != 1:
        duo = today("artist", None)

    assert duo["person"]["name_artist"] == "Ann O'Neil"
    # On the second and the fourth, which are by others
    assert duo["person"]["qty_others"] == 2
    assert (duo["group"]["name"], duo["group"]["is_member"]) == ("Other Band", False)
    assert (duo["qty"], duo["first_year"], duo["styles"]) == (1, 1990, ["Indie Rock"])


def test_one_without_a_way_on_is_only_chosen_when_all_are(today, load, execute):
    load(11, 12, 14, 16)
    execute("DELETE FROM release_credits")
    execute("DELETE FROM release_track_artists")
    execute("DELETE FROM artist_masters")
    execute("UPDATE collection_items SET year_released = 1960 + id_release WHERE id_release IN (11, 12)")

    assert {today("record", DAY + dt.timedelta(days=n))["id_release"] for n in range(30)} == {14, 16}

    execute("UPDATE collection_items SET year_released = 0")
    alone = today("record")
    assert not any(alone[way] for way in ("person", "same_year", "missing"))


def test_a_way_on_leads_to_a_page(load, client):
    load(*ALL)

    for address in ("/artists", "/collection_items"):
        ways = client.get(address).text.partition('class="opener-on"')[2].partition("</section>")[0]
        links = re.findall(r'href="([^"]+)"', ways)
        assert len(links) >= 3
        for link in links:
            assert client.get(link.replace("&amp;", "&"), follow_redirects=True).status_code == 200


def test_only_a_record_goes_back_into_its_sleeve(load, client):
    load(11, 12)
    records, artists = client.get("/collection_items").text, client.get("/artists").text

    assert "/static/sleeve.js" in records and "is-record" in records and 'id="another"' in records
    assert "/static/sleeve.js" not in artists
