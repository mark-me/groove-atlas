"""Tests for what is special about a pressing: what a load stores, the colours, the kinds, and the pages."""

import re

import pytest
from fake_discogs import COMPANIES, FORMATS
from test_loading import Stopped, stop_at

from db_operations import DBStorage


@pytest.fixture
def pressed_as(monkeypatch):
    """Says what the formats of a release are, each a name, its terms and its text."""
    return lambda id_release, *formats: monkeypatch.setitem(FORMATS, id_release, list(formats))


@pytest.fixture
def of_text(app_dir):
    """What the free text about a record says."""
    from app_explorer.vinyl import pressing

    return lambda text, name="Vinyl": pressing([{"name": name, "terms": "LP", "about": text}])


@pytest.fixture
def pressings(app_dir):
    """Opens the database at each question: a load puts another in its place."""
    from app_explorer.analytics import Pressings

    return lambda: Pressings(file_db=str(app_dir / "collection.db"))


def test_a_load_stores_the_terms_and_the_text_also_of_a_record_that_was_there(load, query, pressed_as):
    load(11, 12)
    pressed_as(11, ("Vinyl", ["LP", "Numbered"], "Blue, 180g"), ("CD", [], None))
    load(11, 12)
    load(11, 12)

    assert query("SELECT name_format, qty_format, terms, about FROM release_formats WHERE id_release = 11 ORDER BY rowid") == [
        ("Vinyl", "1", "LP, Numbered", "Blue, 180g"), ("CD", "1", "", None),
    ]
    assert query("SELECT terms, about FROM release_formats WHERE id_release = 12") == [("LP", None)]


@pytest.mark.parametrize("address", ["/releases/13", "/marketplace/stats/12"])
def test_a_load_that_was_stopped_has_each_format_once(load, query, pressed_as, address):
    load(11, 12, 13)
    for id_release in (11, 12, 13):
        pressed_as(id_release, ("Vinyl", ["Mono"], "Red"))

    with pytest.raises(Stopped):
        load(11, 12, 13, before=stop_at(address))
    load(11, 12, 13)

    assert query("SELECT id_release, terms, about FROM release_formats ORDER BY 1") == [(i, "Mono", "Red") for i in (11, 12, 13)]


@pytest.mark.parametrize(("text", "colour", "drawn"), [
    ("Blue", "Blue", ["#2459b8"]),
    ("White, 180 Gram", "White", ["#f3f1ea"]),
    ("180grm blue vinyl", "blue vinyl", ["#2459b8"]),
    ("Gatefold, Red", "Red", ["#c8202c"]),
    ("Olive Green & Bone Mix [Bible Basher]", "Olive Green & Bone Mix [Bible Basher]", ["#76782f", "#e8dfcb"]),
    ("Gold With White & Red Splatter", "Gold With White & Red Splatter", ["#c9a227", "#f3f1ea", "#c8202c"]),
    ("White Marbled", "White Marbled", ["#f3f1ea", "#8d9296"]),
    ("Light Green Marbled", "Light Green Marbled", ["#2f8f4a", "#f3f1ea"]),
    ("Black & White Split", "Black & White Split", ["#101010", "#f3f1ea"]),
    # See-through
    ("Crystal Clear", "Crystal Clear", ["#dfe9eab8"]),
    ("Clear Green", "Clear Green", ["#2f8f4ab8"]),
    ("Yellow Translucent, 180 Gram", "Yellow Translucent", ["#f2cf2eb8"]),
    # A disc of each colour: the first is drawn, and all are named
    ("Purple, Orange, Yellow & Blue", "Purple, Orange, Yellow & Blue", ["#6b3a9a"]),
])  # fmt: skip
def test_the_text_gives_the_colour(of_text, text, colour, drawn):
    found = of_text(text)

    assert (found["colour"], found["kinds"]) == (colour, ["coloured"])
    assert list(dict.fromkeys(re.findall(r"#\w+", found["drawn"]))) == drawn
    assert ("180deg" in found["drawn"]) == ("Split" in text)


@pytest.mark.parametrize("text", [
    "Dark Orange Labels", "Silver Cover", "Black/Blue Labels", "Plum-red Labels, Gatefold", "Gold Labels", "Black", "Mulberry", "Gatefold", "Art Print", "", None,
])  # fmt: skip
def test_what_is_not_about_the_vinyl_gives_no_colour(of_text, text):
    found = of_text(text)

    assert (found["colour"], found["drawn"], found["kinds"]) == (None, None, [])
    # What the app does not know is still there
    assert found["others"] == (text or None)


def test_a_cd_has_no_colour(of_text):
    assert of_text("Red", "CD")["kinds"] == []


@pytest.mark.parametrize(("text", "weight", "others"), [
    ("180g", 180, None), ("180 Gram", 180, None), ("180-gram", 180, None), ("180gr.", 180, None), ("140 gram, Gatefold", 140, "Gatefold"),
    ("180g Gatefold", 180, "Gatefold"), ("180", None, "180"), ("RC270, 120 RC on rear", None, "RC270, 120 RC on rear"),
])  # fmt: skip
def test_the_weight_stands_by_itself(of_text, text, weight, others):
    assert (of_text(text)["weight"], of_text(text)["others"]) == (weight, others)


@pytest.mark.parametrize("text", [
    "Red; background: url(https://example.org/x)", 'Blue" onload="alert(1)', "Green</style><script>alert(1)</script>", "Blue #ff0000 Mix (expression)",
])
def test_only_colours_of_the_list_get_into_the_style(load, client, of_text, pressed_as, text):
    assert re.fullmatch(r"(?:linear|conic)-gradient\((?:from 20deg, )?(?:#[0-9a-f]{6}(?:b8)?(?:, )?)+\)", of_text(text)["drawn"])

    pressed_as(11, ("Vinyl", ["LP"], text))
    load(11)
    for address in ("/collection_item/11", "/figures/rare"):
        [style] = re.findall(r'style="(--vinyl[^"]*)"', client.get(address).text)
        assert style == f"--vinyl: {of_text(text)['drawn']}"


def test_each_kind_has_its_records_and_a_box_counts_once(load, client, pressings, pressed_as):
    pressed_as(11, ("Vinyl", ["LP", "Limited Edition", "Mono"], "Red"), ("CD", ["Limited Edition"], None), ("Vinyl", ["LP"], "Blue"))
    pressed_as(12, ("CD", ["Mono"], None))
    pressed_as(13, ("Vinyl", ["Misprint", "Single Sided"], None))
    pressed_as(14, ("Vinyl", ["Mispress", "Limited"], "180g"))
    load(11, 12, 13, 14)

    found = pressings().special()
    assert [(one["key"], one["qty"]) for one in found["kinds"]] == [("coloured", 1), ("limited", 1), ("mono", 2), ("etched", 1), ("mistake", 2)]
    # Coloured vinyl comes first, also when the address asks for a kind without records
    assert found["chosen"]["key"] == pressings().special("promo")["chosen"]["key"] == "coloured"
    assert [one["id_release"] for one in found["records"]] == [11]
    assert {one["id_release"] for one in pressings().special("mistake")["records"]} == {13, 14}

    page = client.get("/figures/rare?pressing=mono").text
    special = page[page.index('id="special"') :]
    assert set(re.findall(r'href="/collection_item/(\d+)"', special)) == {"11", "12"}
    # No record comes out of the cover of a CD
    assert special.count('class="special-cover is-record"') == 1


def test_the_first_eighteen_and_then_all(records, client, pressed_as):
    ids = range(3000, 3020)
    for id_release in ids:
        pressed_as(id_release, ("Vinyl", ["Numbered"], None))
    records(*[(id_, [500], ["Rock"], []) for id_ in ids])

    page = client.get("/figures/rare?pressing=numbered").text
    assert page.count('class="special-cover') == 18 and "Show all 20" in page

    page = client.get("/figures/rare?pressing=numbered&all=1").text
    assert page.count('class="special-cover') == 20 and "Show all" not in page


def test_the_page_of_a_record_says_what_is_special(load, client, pressed_as, monkeypatch):
    pressed_as(12, ("Vinyl", ["LP", "Limited Edition", "Numbered", "Record Store Day"], "Blue Translucent, 180g, Gatefold"))
    monkeypatch.setitem(COMPANIES, 12, [(5, "GZ Media (2)", "Pressed By"), (6, "Someone", "Made By")])
    pressed_as(13, ("Vinyl", ["LP", "Mono"], None))
    load(12, 13, 14)

    page = client.get("/collection_item/12").text
    assert "This one is numbered, a limited edition, made for Record Store Day and on coloured vinyl." in page
    for fact in ("Blue Translucent", "180 grams, which is heavy vinyl", "1990, Netherlands", '<a href="/plant/5">GZ Media</a>', "Gatefold"):
        assert f"<dd>{fact}</dd>" in page
    assert "This one is in mono." in client.get("/collection_item/13").text
    # Nothing special leaves the sentence out, and the facts stay
    page = client.get("/collection_item/14").text
    assert "This one is" not in page and "--vinyl" not in page and "<dd>1990, Netherlands</dd>" in page


@pytest.mark.parametrize(("terms", "year", "is_from_then"), [(["LP"], 1990, True), (["LP", "Reissue"], 1990, False), (["LP", "Repress"], 1990, False), (["LP"], 1980, False)])
def test_it_says_when_it_is_from_the_year_of_the_music(load, pressings, pressed_as, terms, year, is_from_then):
    pressed_as(12, ("Vinyl", terms, None))
    load(12)

    assert pressings().of_record(12, year)["is_from_then"] is is_from_then


def test_before_the_next_load_the_pages_work_and_say_what_to_do(load, client, app_dir):
    load(11, 12)
    db = DBStorage(str(app_dir / "collection.db"))
    for column in ("terms", "about"):
        db.execute_sql(f"ALTER TABLE release_formats DROP COLUMN {column}")
    db.execute_sql("DROP TABLE release_companies")

    assert "The next load brings which of your records are in colour" in client.get("/figures/rare").text
    page = client.get("/collection_item/12").text
    assert "--vinyl" not in page and "This one is" not in page and "It was pressed in the year" not in page


def test_with_nothing_special_the_page_says_so(load, client):
    load(11)

    assert "Discogs has nothing special about any of your pressings" in client.get("/figures/rare").text
