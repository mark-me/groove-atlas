"""Tests for the page of the galaxies, with a star for each album, and for what the first page says of them."""

import re

import pytest

from db_operations import DBStorage


@pytest.fixture
def universe(app_dir):
    from app_explorer.analytics import universe

    return universe


@pytest.fixture
def db(app_dir):
    return lambda: DBStorage(str(app_dir / "collection.db"))


@pytest.fixture
def two_galaxies(records, db):
    """A collection in two galaxies, with a loose album, and one of the first that ties the two."""
    records(*((id_, [100 + id_ % 3], ["Bop"], []) for id_ in range(3000, 3007)))
    place = "id_album BIGINT, id_release BIGINT, id_galaxy INT, id_group INT, place INT, is_outsider BOOLEAN, is_new BOOLEAN"
    named = "id_galaxy INT, id_group INT, names_artist VARCHAR[], names_style VARCHAR[], year_from INT, year_to INT, qty_albums INT"
    for sql in (
        f"CREATE OR REPLACE TABLE album_place ({place})",
        """INSERT INTO album_place VALUES (1, 3000, 4, 1, 1, false, false), (2, 3001, 4, 1, 0, false, false),
            (3, 3002, 4, 1, 2, true, false), (4, 3003, 7, 1, 0, false, false), (5, 3004, 7, 1, 1, false, false),
            (6, 3005, NULL, NULL, NULL, false, false), (7, 3006, 7, 2, 0, false, false)""",
        f"CREATE OR REPLACE TABLE galaxy ({named})",
        """INSERT INTO galaxy VALUES (4, NULL, ['Ann & Co', 'Bob'], ['Bop'], 1990, 1990, 3), (4, 1, ['Ann & Co'], ['Bop'], 1990, 1990, 3),
            (7, NULL, ['Max'], ['Dub', 'Roots'], 1990, 1990, 3), (7, 1, ['Max'], ['Dub'], 1990, 1990, 2), (7, 2, ['Lee'], ['Roots'], 1990, 1990, 1)""",
        "DELETE FROM galaxy_line",
        "INSERT INTO galaxy_line VALUES (2, 4, 4, 7, 3, ['Zoe']), (2, 7, 4, 7, 3, ['Zoe', 'Kim'])",
    ):
        db().execute_sql(sql)


def part(page: str, start: str, end: str) -> str:
    return page.partition(start)[2].partition(end)[0]


def ids(text: str) -> list:
    return [int(id_) for id_ in re.findall(r'href="/(?:collection_item/|galaxies\?album=)(\d+)"', text)]


def made_up(*sizes: int, name: str = "Someone") -> list:
    """Galaxies of so many albums, in groups of at most forty, each with an outsider for every ten."""
    found, first = [], 1
    for number, size in enumerate(sizes, start=1):
        groups = []
        for start in range(first, first + size, 40):
            some = list(range(start, min(start + 40, first + size)))
            groups.append({"artists": [name], "styles": ["Rock"], "qty": len(some), "core": some[len(some) // 10:], "outsiders": some[:len(some) // 10]})
        found.append({"id_galaxy": number, "artists": [f"{name} {number}", name], "styles": ["Alternative Rock", "Indie Rock"], "qty": size, "groups": groups})
        first += size
    return found


def test_every_album_is_a_star_once_and_is_in_the_list(two_galaxies, client):
    page = client.get("/galaxies").text
    picture, listed = part(page, 'class="universe"', 'id="universe-tip"'), part(page, 'id="galaxy-4"', "</details>")

    assert sorted(ids(picture)) == sorted(ids(listed)) == list(range(3000, 3007))
    # In the list from the middle of each group, the outsiders last
    assert ids(part(page, 'id="galaxy-4"', "<h2")) == [3001, 3000, 3002]
    assert ids(part(page, 'id="galaxy-7"', "<h2")) == [3003, 3004, 3006]
    assert ids(part(page, "In no galaxy", "</details>")) == [3005]
    assert re.findall(r'data-star="(\d+)" class="is-faint"', picture) == ["3002"]
    assert re.findall(r'class="universe-loose is-faint" href="/galaxies\?album=(\d+)"', picture) == ["3005"]
    assert '<a href="/collection_item/3000">Player 100 – Record 3000 (1990)</a>' in listed


def test_a_galaxy_has_its_name_and_opens(two_galaxies, client):
    page = client.get("/galaxies").text

    names = re.findall(r'class="universe-name" href="/galaxies\?([^"]+)" data-galaxy="\d"><b>([^<]+)</b> <span>([^<]+)</span>', page)
    assert names == [("galaxy=4", "Around Ann &amp; Co &amp; Bob", "Bop ·\N{NO-BREAK SPACE}3"), ("galaxy=7", "Around Max", "Dub, Roots ·\N{NO-BREAK SPACE}3")]
    # Its part of the list is there from the galaxy that is open
    assert 'href="#galaxy-4"' in client.get("/galaxies?galaxy=4").text and 'id="galaxy-4"' in page


def test_what_ties_two_galaxies_is_a_bundle_and_in_the_list(two_galaxies, client):
    page = client.get("/galaxies").text
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", part(page, 'data-ends="', "</ul>").partition(">")[2]))

    assert 'data-ties="3001" data-ends="3003 3006"' in page
    assert "Record 3001 (1990) ties “Around Ann &amp; Co &amp; Bob” to “Around Max”. 2 of the 3 ties between them" in text
    assert "Record 3006 (1990) through Zoe, Kim" in text
    # A line to each, on a wide screen and on a tablet. On a phone there are none
    lines = {screen: part(page, f'universe-lines is-{screen}"', "</svg>").count("<path") for screen in ("wide", "middle", "narrow")}
    assert lines == {"wide": 2, "middle": 2, "narrow": 0}


def test_a_small_collection_is_one_galaxy_without_a_name(load, client):
    load(11, 12, 13)
    page = client.get("/galaxies").text

    assert 'aria-label="Your albums"' in page and 'class="universe-name"' not in page
    assert sorted(ids(part(page, 'class="universe"', 'id="universe-tip"'))) == [11, 12, 13]


def test_a_database_that_no_load_has_divided_says_so(load, client, db):
    load(11, 12)
    assert 'href="/galaxies"' in client.get("/").text and "banner.svg" not in client.get("/").text
    db().execute_sql("DROP TABLE album_place")
    home, page = client.get("/").text, client.get("/galaxies").text

    assert "banner.svg" in home and 'id="needs-load"' in home and 'id="today"' in home
    # No tab leads there, only to the explorer, and who kept the address reads the same
    assert 'href="/galaxies"' not in home and '>Explorer</a>' in home
    assert 'id="needs-load"' in page and 'id="universe"' not in page


def test_without_records_there_is_a_first_page(load, client, db):
    load(17)
    for table in ("album_place", "galaxy", "galaxy_line"):
        db().execute_sql(f"DELETE FROM {table}")
    home, page = client.get("/"), client.get("/galaxies")

    assert home.status_code == page.status_code == 200 and "banner.svg" in home.text
    assert 'id="needs-load"' not in home.text + page.text and 'href="/galaxies"' not in home.text
    assert 'id="universe"' not in page.text


def test_home_has_the_rest_in_the_same_order_and_no_galaxies(two_galaxies, client):
    page = client.get("/").text

    assert 'class="universe' not in page and "universe.js" not in page and "data-star" not in page and 'id="about-universe"' not in page
    parts = re.findall(r'id="(search-home|found|trip-card|journey-card|just-in|did-you-know|today|forgotten)"', page)
    assert parts == [one for one in ("search-home", "found", "trip-card", "journey-card", "just-in", "did-you-know", "today", "forgotten") if one in parts]
    assert {"search-home", "found", "today"} <= set(parts)
    # And the galaxies have nothing of that
    assert 'id="today"' not in client.get("/galaxies").text


@pytest.mark.parametrize("query", ["galaxy=4", "album=3000", "artist=Player+100", "missed=master-9000", "until=2020", "galaxy=4&artist=Player+200"])
def test_an_address_of_before_leads_to_the_same_on_the_new_page(two_galaxies, client, query):
    for page in ("/", "/home"):
        answer = client.get(f"{page}?{query}")
        assert answer.status_code == 302 and answer.headers["Location"] == f"/galaxies?{query}"


@pytest.mark.parametrize(("sizes", "loose", "name"), [
    ((1,), 0, "Ann"), ((12,), 3, "Ann"), ((60, 20), 5, "Ann"), ((235, 191, 178, 159, 137, 134, 129, 100, 94, 26), 29, "The Dave Brubeck Quartet"),
    ((900, 700, 500, 400, 400, 300, 300, 300, 100, 100), 60, "The Dave Brubeck Quartet"),
])
def test_nothing_is_on_top_of_another(universe, sizes, loose, name):
    galaxies = made_up(*sizes, name=name)
    alone = list(range(sum(sizes) + 1, sum(sizes) + 1 + loose))
    found = universe(galaxies, alone, [])
    assert found == universe(galaxies, alone, [])

    r = found["r"]
    for galaxy in found["galaxies"]:
        stars = galaxy["stars"]
        assert len(stars) == galaxy["qty"]
        assert all(r <= s["x"] <= galaxy["width"] - r and r <= s["y"] <= galaxy["height"] - r for s in stars)
        # Those that are near by their place in a row are enough to look at
        near = sorted(stars, key=lambda s: s["x"])
        for i, one in enumerate(near):
            for other in near[i + 1:]:
                if other["x"] - one["x"] > 2 * r:
                    break
                assert (other["x"] - one["x"]) ** 2 + (other["y"] - one["y"]) ** 2 > (2 * r) ** 2
    for screen in found["screens"].values():
        boxes = [(p["x"], p["y"], p["x"] + p["box"], p["y"] + g["height"] + p["name"]) for p, g in zip(screen["places"], found["galaxies"], strict=True)]
        for i, box in enumerate(boxes):
            assert box[0] > -0.2 and box[1] > -0.2 and box[2] < screen["width"] + 0.2 and box[3] < screen["height"] + 0.2
            assert not any(box[0] < b[2] - 0.2 and b[0] < box[2] - 0.2 and box[1] < b[3] - 0.2 and b[1] < box[3] - 0.2 for b in boxes[:i])
        assert len(screen["loose"]) == loose
        if len(sizes) > 1:
            assert not [s for s in screen["loose"] if any(b[0] < s["x"] < b[2] and b[1] < s["y"] < b[3] for b in boxes)]


def test_a_line_goes_from_the_album_to_the_star_at_the_other_end(universe):
    galaxies = made_up(30, 30)
    found = universe(galaxies, [], [{"id_release": 5, "galaxies": (1, 2), "qty_ties": 2, "to": [(40, ["Ann"]), (50, ["Ann"])]}])

    for name in ("wide", "middle"):
        screen = found["screens"][name]
        where = {
            star["id_release"]: (place["x"] + (place["box"] - galaxy["width"]) / 2 + star["x"], place["y"] + star["y"])
            for galaxy, place in zip(found["galaxies"], screen["places"], strict=True) for star in galaxy["stars"]
        }
        [lines] = screen["lines"]
        for path, other in zip(lines, (40, 50), strict=True):
            numbers = [float(n) for n in re.findall(r"-?[\d.]+", path)]
            assert numbers[:2] == pytest.approx(where[5], abs=0.2) and numbers[-2:] == pytest.approx(where[other], abs=0.2)
    assert found["screens"]["narrow"]["lines"] == []
