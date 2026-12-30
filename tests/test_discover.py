"""Tests for the list of what is missing over all artists."""

import re

import pytest

from db_operations import DBStorage


@pytest.fixture
def add(app_dir):
    """Adds releases to the lists of artists: (artist, id, title, year, how many have it)."""

    def run(*rows, role="Main"):
        for id_artist, id_master, title, year, has in rows:
            DBStorage(str(app_dir / "collection.db")).execute_sql(
                "INSERT INTO artist_masters (id_artist, id_master, title, type, role, year, qty_has) "
                f"VALUES ({id_artist}, {id_master}, '{title}', 'master', '{role}', {year}, {has})"
            )

    return run


@pytest.fixture
def titles(client):
    """The titles on the page, in order."""

    def run(**query) -> list:
        page = client.get("/discover", query_string=query)
        assert page.status_code == 200
        return re.findall(r'<a href="(?:https://www\.discogs\.com|/album)/[^"]+"[^>]*>([^<]+)</a>', page.text)

    return run


def test_the_list_has_what_the_lists_of_the_artists_have_each_release_once(load, client, titles):
    from app_explorer.analytics import Artists, Discover, Tuner, artists_of

    load(11, 12, 13, 14, 15, 17)
    file_db = client.application.view_functions["discover"].__globals__["file_db"]
    of_artists = {
        (row["type"], row["id_master"])
        for artist in artists_of(Tuner(file_db).records())
        for row in Artists(file_db).not_in_collection(artist["id_artist"])["missing"]
    }

    found = Discover(file_db).missing(limit_artist=False)

    listed = [(row["type"], row["id"]) for row in found["releases"]]
    assert len(listed) == len(set(listed)) == found["qty"]
    assert set(listed) == of_artists != set()
    assert titles()[:2] == ["Well known", "Little known"]
    # In the same order too
    of_solo = [row["id_master"] for row in Artists(file_db).not_in_collection(5)["missing"]]
    assert [row["id"] for row in found["releases"] if row["artists"][0]["id_artist"] == 5] == of_solo


def test_what_you_have_and_what_an_artist_only_appears_on_is_not_there(load, add, titles):
    load(14)
    add((5, 900, "A guest", 1990, 9999), role="Appearance")
    add((5, 901, "A bootleg", 1990, 9999), role="UnofficialRelease")

    assert titles(all=1) == ["Well known", "Little known", "One version"]


def test_a_release_by_two_of_your_artists_has_both_names(load, add, client, titles):
    load(12, 14)
    add((2, 900, "Together", 1990, 9000), (5, 900, "Together", 1990, 9000))

    assert titles().count("Together") == 1
    card = client.get("/discover").text.partition("Together</a>")[2].partition("card-footer")[0]
    assert re.findall(r'href="/artist/(\d+)"[^>]*>([^<]+)<', card) == [("2", "Other Band"), ("5", "Solo")]


def test_an_artist_has_three_in_the_list_until_you_ask_for_more(load, add, titles):
    load(14)
    add((5, 900, "Also known", 1985, 4000), (5, 901, "Known too", 1985, 3000))

    assert titles() == ["Well known", "Also known", "Known too"]
    assert titles(all=1) == ["Well known", "Also known", "Known too", "Little known", "One version"]
    # The best known three of what is chosen
    assert titles(decade=1990) == ["Well known", "Little known", "One version"]


def test_the_list_can_be_narrowed_to_a_decade_and_a_genre(load, add, details, client, titles):
    load(12, 14)  # Other Band makes rock, Solo electronic music
    details({201: [], 202: []})
    add((2, 900, "Old rock", 1979, 90), (2, 901, "Rock", 1980, 80), (5, 902, "Old beeps", 1970, 70))
    add((5, 903, "No year", 0, 60))

    assert titles(decade=1970) == ["Old rock", "Old beeps"]
    assert titles(genre="Rock")[:2] == ["Old rock", "Rock"]
    assert "Old beeps" not in titles(genre="Rock")
    assert titles(decade=1970, genre="Electronic") == ["Old beeps"]
    assert "No year" in titles(all=1)
    assert "0s</option>" in client.get("/discover").text and ">0s<" not in client.get("/discover").text


@pytest.fixture
def details(app_dir):
    """Gives albums their own genres, as a load does: {id: genres}."""

    def run(albums: dict, kind: str = "master") -> None:
        db = DBStorage(str(app_dir / "collection.db"))
        for id_, genres in albums.items():
            db.execute_sql(f"DELETE FROM album_genres WHERE type = '{kind}' AND id_album = {id_}")
            for genre in genres:
                db.execute_sql(f"INSERT INTO album_genres VALUES ('{kind}', {id_}, '{genre}')")

    return run


def by_artist(page: str) -> str | None:
    """Of how many the page says that the genre is that of the artist."""
    found = re.search(r'<p id="genre-by-artist"[^>]*>Of ([\w,]+) of these', page)
    return found and found[1]


def test_an_album_is_only_under_its_own_genres(load, add, details, client, titles):
    load(14)  # Solo makes electronic music
    add((5, 900, "A jazz record", 1990, 9000), (5, 901, "Both", 1990, 8000), (5, 902, "Not known", 1990, 7000))
    details({201: ["Electronic"], 202: ["Electronic"], 203: ["Electronic"], 900: ["Jazz"], 901: ["Jazz", "Electronic"]})
    details({203: ["Electronic"]}, kind="release")

    assert titles(genre="Jazz") == ["A jazz record", "Both"]
    assert titles(genre="Electronic", all=1) == ["Both", "Not known", "Well known", "Little known", "One version"]
    # The best known three of the genre, and the radar has the same
    assert titles(genre="Electronic") == ["Both", "Not known", "Well known"]
    radar = client.get("/discover?genre=Jazz").text.partition('id="radar"')[2].partition("</section>")[0]
    assert re.findall(r'aria-label="([^"]+) by Solo', radar) == ["A jazz record", "Both"]


def test_the_page_says_for_how_many_the_genre_is_not_known(load, add, details, client):
    load(14)
    details({201: [], 202: []})
    add((5, 900, "Not known", 1990, 7000))

    def said(query: str) -> str | None:
        return by_artist(client.get(f"/discover?{query}").text)

    assert said("genre=Electronic&all=1") == "all"
    details({201: ["Electronic"], 202: ["Electronic"]})
    assert said("genre=Electronic&all=1") == "2"
    details({900: ["Electronic"]})
    details({203: ["Electronic"]}, kind="release")
    assert said("genre=Electronic&all=1") is None
    # Without a genre it makes no difference
    details({900: []})
    assert said("all=1") is None


def test_a_genre_that_only_an_album_you_miss_has_can_be_chosen(load, add, details, client, titles):
    load(14)
    add((5, 900, "For children", 1990, 9000))
    # And one that you do not miss any more
    details({201: ["Electronic"], 202: ["Electronic"], 900: ["Children"], 114: ["Blues"]})

    page = client.get("/discover").text

    assert re.findall(r"<option[^>]*>([^<]+)</option>", page.partition('name="genre"')[2]) == ["Any genre", "Children", "Electronic"]
    assert titles(genre="Children") == ["For children"]


def test_a_database_from_before_the_details_goes_by_the_artist(load, app_dir, client, titles):
    load(14)
    DBStorage(str(app_dir / "collection.db")).execute_sql("DROP TABLE album_genres")

    assert titles(genre="Electronic", all=1) == ["Well known", "Little known", "One version"]
    assert by_artist(client.get("/discover?genre=Electronic").text) == "all"


def test_a_long_list_has_pages_that_keep_the_choice(load, add, client, titles):
    load(14)
    add(*((5, 1000 + i, f"Number {i}", 1980, 1000 - i) for i in range(60)))

    first = client.get("/discover?decade=1980&all=1").text
    assert "Page 1 of 2" in first
    assert 'href="/discover?page=2&amp;decade=1980&amp;all=1"' in first
    assert titles(decade=1980, all=1) + titles(decade=1980, all=1, page=2) == [f"Number {i}" for i in range(60)]
    for page in (0, -1, 99, "x"):
        assert titles(decade=1980, all=1, page=page)


@pytest.mark.parametrize("query", [{"decade": "x' OR 1=1"}, {"genre": "' OR 1=1 --"}, {"genre": ":x"}, {"decade": 1200}, {"decade": 10**30}, {"page": 10**30}])
def test_a_choice_that_does_not_exist_is_no_error(load, client, query):
    load(14)

    assert client.get("/discover", query_string=query).status_code == 200


def test_a_collection_of_only_a_compilation_has_nothing_to_discover(load, client):
    load(17)

    assert "Nothing by your artists fits this" in client.get("/discover").text


def test_a_database_from_before_the_numbers_shows_the_list_and_says_so(load, app_dir, client, titles):
    load(14)
    assert "loaded before the app kept" not in client.get("/discover").text
    for column in ("qty_has", "qty_want", "name_format"):
        DBStorage(str(app_dir / "collection.db")).execute_sql(f"ALTER TABLE artist_masters DROP COLUMN {column}")

    assert len(titles()) == 3
    assert "loaded before the app kept" in client.get("/discover").text


def test_the_page_says_so_until_each_list_has_the_numbers(load, app_dir, client):
    load(14, 16)
    db = DBStorage(str(app_dir / "collection.db"))

    db.execute_sql("UPDATE artist_masters SET qty_has = 1 WHERE id_artist = 7")
    assert "loaded before the app kept" not in client.get("/discover").text

    db.execute_sql("UPDATE artist_masters SET qty_has = NULL WHERE id_artist = 7")
    assert "loaded before the app kept" in client.get("/discover").text


def circles(client, **query) -> list:
    """The titles in the radar, from the middle outward."""
    page = client.get("/discover", query_string=query).text
    return re.findall(r'class="radar-release[^>]*aria-label="(.+?) by ', page)


@pytest.mark.parametrize("query", [{}, {"all": 1}, {"decade": 1970}, {"genre": "Rock"}, {"decade": 1970, "genre": "Electronic"}])
def test_the_radar_follows_the_choices_of_the_list(load, add, client, titles, query):
    load(12, 14)
    add((2, 900, "Old rock", 1979, 90), (2, 901, "Rock", 1980, 80), (5, 902, "Old beeps", 1970, 70), (5, 903, "Beeps", 1971, 60))

    assert circles(client, **query) == titles(**query) != []
    page = client.get("/discover", query_string=query).text
    named = re.findall(r"<li><b>([^<]+)</b>", page)
    assert named == titles(**query)[:5]


def test_a_release_without_a_year_is_only_in_the_list(load, add, client, titles):
    load(14)
    add((5, 900, "No year", 0, 9000))

    assert titles()[0] == "No year" and "No year" not in circles(client)
    assert "of which 1 without a year is only in the list" in client.get("/discover").text


def test_the_radar_has_the_best_known_two_hundred_and_only_the_first_page(load, add, client):
    load(14)
    add(*((5, 1000 + i, f"Number {i}", 1980 + i % 20, 100000 - i) for i in range(230)))

    assert circles(client, all=1)[:200] == [f"Number {i}" for i in range(200)] == circles(client, all=1)
    assert "The best known 200 of 233" in client.get("/discover?all=1").text
    assert circles(client, all=1, page=2) == []


@pytest.mark.parametrize("years", [[1984], [1980 + i % 10 for i in range(200)], [1950 + i * 7 % 75 for i in range(200)], [1890 + i % 140 for i in range(200)]])
def test_the_circles_stay_in_their_sector_and_apart(app_dir, years):
    import math

    from app_explorer.analytics import radar

    found = radar([{"year": year, "qty_has": 9000 // (i + 1)} for i, year in enumerate(years)])

    far = [math.hypot(release["x"] - 50, release["y"] - 50) for release in found["releases"]]
    assert far == pytest.approx(sorted(far), abs=0.02) and far[-1] < found["outer"]
    # Two on top of each other cannot be told apart. The circles are 1.7 to 3 percent wide
    spots = [(release["x"], release["y"]) for release in found["releases"]]
    assert all(math.dist(a, b) > 0.8 for i, a in enumerate(spots) for b in spots[:i])
    # With the clock from the top, one decade after the other
    angles = {}
    for release, (x, y) in zip(found["releases"], spots, strict=True):
        angles.setdefault(release["year"] // 10, []).append(math.degrees(math.atan2(x - 50, 50 - y)) % 360)
    ends = [(min(of_decade), max(of_decade)) for _, of_decade in sorted(angles.items())]
    assert all(a[1] < b[0] for a, b in zip(ends, ends[1:], strict=False))
    radii = [ring["radius"] for ring in found["rings"]]
    assert radii == sorted(radii) and all(radius < found["outer"] for radius in radii)


def test_nothing_with_a_year_has_no_radar(app_dir):
    from app_explorer.analytics import radar

    assert radar([]) is None and radar([{"year": None, "qty_has": 5}]) is None
