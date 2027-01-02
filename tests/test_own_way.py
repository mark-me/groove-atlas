"""Tests for the lines of the explorer for a moment without a reason."""

import re

import fake_discogs
import pytest
import yaml

ASK = {"X-Groove-Atlas": "1"}


@pytest.fixture
def journey(load, client, app_dir, monkeypatch):
    """Goes to an address as the script does, and gives the part of the page and the stops. Solo is on an album by Dark."""
    rows = [fake_discogs._by_solo(300, "Album", role="Appearance", artist="Dark", has=10)]
    monkeypatch.setattr(fake_discogs, "LISTS", {5: rows})
    monkeypatch.setattr(fake_discogs, "DISCOGRAPHY", rows)
    load(14)

    def go(address: str) -> tuple:
        answer = client.post(address, headers=ASK, follow_redirects=True)
        assert answer.status_code == 200
        return answer.text, yaml.safe_load((app_dir / "journey.yml").read_text())

    return go


def test_each_line_has_a_name_of_its_own_and_is_found_by_it(web):
    from app_explorer.analytics.own_way import LINES, says

    for moment, kinds in LINES.items():
        names = [name for some in kinds for name in some]
        assert len(names) == len(set(names)) and all(re.fullmatch("[a-z-]+", name) for name in names)
        assert all(says(moment, name) == text for some in kinds for name, text in some.items())
    assert says("chosen", "familiar") is says("chosen", "gone") is says("chosen", ["leap"]) is says("person", "leap") is says(None, None) is None


def test_a_line_is_never_that_of_the_last_time(web):
    from app_explorer.analytics.own_way import LINES, SIGNAL, next_lines

    for moment, (plain, others) in LINES.items():
        stops, qty = [], 0
        for _ in range(300):
            line = next_lines(stops)[moment]
            assert not stops or line["key"] != stops[-1]["line"]
            assert next_lines(stops, line["key"])[moment]["key"] != line["key"]
            qty += line["key"] in others
            stops.append({"kind": moment, "line": line["key"]})
        # About half of them are from somewhere else, and all are there some time
        assert 90 < qty < 210 and {stop["line"] for stop in stops} == {*plain, *others}
    assert next_lines([{"kind": "chosen", "line": 3}, {"kind": "start"}])["signal"] == {"text": SIGNAL}


def test_the_logbook_keeps_the_line_and_says_what_happened_first(journey, client, load):
    journey("/explore/master/114?kind=start&line=leap")
    page, stops = journey("/explore/master/300?kind=chosen&line=leap")

    assert "line" not in stops[0] and stops[1]["line"] == "leap"
    said = '<span class="own-way"><span>You chose this one yourself</span> <b>A leap in the dark</b></span>'
    assert said in page and "You left from here" in page
    page, stops = journey("/explore/master/114?kind=back&line=sam")
    assert stops[2]["line"] == "sam" and "<span>You came back here</span> <b>Play it again, Sam</b>" in page

    load(14)
    for address in ("/explore/", "/explore/road"):
        page = client.get(address, headers=ASK, follow_redirects=True).text
        assert said in page and "Play it again, Sam" in page


def test_a_line_that_is_not_there_is_not_kept_and_one_that_is_gone_is_left_out(journey, client, app_dir):
    journey("/explore/master/114?kind=start")
    _, stops = journey("/explore/master/300?kind=chosen&line=%3Cb%3Emade+up")
    assert "line" not in stops[1]

    stops[1]["line"] = "of-a-later-version"
    (app_dir / "journey.yml").write_text(yaml.safe_dump(stops))
    page = client.get("/explore/", follow_redirects=True).text
    assert "<span>You chose this one yourself</span>" in page and "own-way" not in page


def test_choosing_a_star_passes_the_line_on(journey, client, app_dir):
    from db_operations import DBStorage

    journey("/explore/master/114?kind=start")
    star = DBStorage(str(app_dir / "collection.db")).read_sql("SELECT id_star FROM star_album WHERE type = 'master' AND id_album = 300").item()
    _, stops = journey(f"/explore/star/{star}?kind=chosen&line=nose")

    assert stops[1]["line"] == "nose"


def test_the_sky_has_a_line_ready_for_each_moment(journey, client):
    import json

    page, _ = journey("/explore/master/114?kind=start")
    lines = json.loads(re.search(r'id="sky-here">(.*?)</script>', page, re.S)[1])["lines"]

    assert set(lines) == {"chosen", "back", "signal"} and lines["signal"] == {"text": "Take me to your leader"}
    assert all(lines[moment]["key"] and lines[moment]["text"] for moment in ("chosen", "back"))
