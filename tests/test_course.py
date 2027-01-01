"""Tests for a course in the explorer: the way to an artist, its next step among the ways, and the file it is kept in."""

import json
import re

import fake_discogs
import pytest
import yaml

pytestmark = pytest.mark.usefixtures("apart")
ASK = {"X-Groove-Atlas": "1"}


@pytest.fixture
def chain(records, query):
    """Player 21 to 23 by way of 22, and 23 to 25 by way of 24. Nobody knows 26. Gives the star of each."""
    records((31, [21], ["Rock"], [22]), (32, [23], ["Rock"], [22, 24]), (33, [25], ["Rock"], [24]), (34, [26], ["Rock"], []))
    return {name: id_star for id_star, name in query("SELECT id_star, name FROM star")}


@pytest.fixture
def course(app_dir):
    """Opens the database at each question: a load puts another in its place."""
    from app_explorer.analytics.course import Course

    return lambda: Course(str(app_dir / "collection.db"))


@pytest.fixture
def kept(app_dir):
    """What is in the file."""
    return lambda: yaml.safe_load((app_dir / "course.yml").read_text()) or []


@pytest.fixture
def post(client):
    def go(address: str, **form) -> str:
        answer = client.post(address, headers=ASK, data=form, follow_redirects=True)
        assert answer.status_code == 200
        return answer.text

    return go


def ways(page: str) -> list:
    return [address.replace("&amp;", "&") for address in re.findall(r'class="way [^"]*" href="([^"]*)"', page)]


def test_a_course_goes_along_people_and_albums(chain, course):
    steps = course().steps(chain["Player 21"], chain["Player 25"])

    assert steps == [{"person": 22, "id_star": chain["Player 23"]}, {"person": 24, "id_star": chain["Player 25"]}]
    assert course().steps(chain["Player 25"], chain["Player 25"]) == []


def test_it_says_so_without_a_known_way(chain, course):
    assert course().steps(chain["Player 21"], chain["Player 26"]) is None
    # A star that is gone since
    assert course().steps(chain["Player 21"], 12345) is None


def test_who_is_on_a_few_records_goes_before_who_is_on_many(records, query, course):
    # 22 is on twenty others, and 24 and 25 on the two in between only
    many = [(100 + n, [200 + n], ["Rock"], [22]) for n in range(20)]
    records((31, [21], ["Rock"], [22, 24]), (32, [23], ["Rock"], [22, 24]), *many)
    stars = {name: id_star for id_star, name in query("SELECT id_star, name FROM star")}

    assert [step["person"] for step in course().steps(stars["Player 21"], stars["Player 23"])] == [24]


def test_an_album_with_a_crowd_is_no_step_but_can_be_where_it_goes(records, query, course):
    crowd = list(range(40, 54))
    # 40 is on the album with the crowd, and so is 53, who leads on
    records((31, [21], ["Rock"], [40]), (32, [23], ["Rock"], crowd), (33, [25], ["Rock"], [53]))
    stars = {name: id_star for id_star, name in query("SELECT id_star, name FROM star")}

    assert course().steps(stars["Player 21"], stars["Player 25"]) is None
    assert [step["id_star"] for step in course().steps(stars["Player 21"], stars["Player 23"])] == [stars["Player 23"]]


def test_the_next_step_is_the_first_of_the_ways(chain, client, post, kept):
    start = f"/explore/star/{chain['Player 21']}?kind=start"
    page = post(start)
    assert "On your course" not in page and 'id="set-course"' in page

    post("/explore/course", star=chain["Player 25"])
    assert kept() == [{"star": chain["Player 25"], "name": "Player 25", "since": 1}]
    page = client.get("/explore/", follow_redirects=True).text
    assert re.search(r"On your course to <b>Player 25</b>: 2 jumps to go", page)
    first = ways(page)[0]
    assert "kind=course" in first and "person=22" in first
    # Each star is among the ways once
    sky = json.loads(re.search(r'id="sky-here">(.*?)</script>', page)[1])
    assert len({way["star"] for way in sky["ways"]}) == len(sky["ways"]) and [way["kind"] for way in sky["ways"]].count("course") == 1
    assert len(sky["course"]) == 2 and sky["course"][0] == sky["ways"][0]["star"]

    page = post(first)
    assert "Player 22 plays drums on records by Player 21 and by Player 23" in page and "1 jump to go" in page and "on your course" in page
    last = ways(page)[0]
    # The script shows the place before it is a stop
    assert "You have arrived at <b>Player 25</b>, in 2 jumps" in client.get(last).text and "jumps" not in kept()[0]
    page = post(last)
    assert "You have arrived at <b>Player 25</b>, in 2 jumps" in page and kept()[0]["jumps"] == 2
    # It is over once you leave, and stays until then
    assert "You have arrived" in client.get("/explore/", follow_redirects=True).text
    page = post(ways(page)[0])
    assert "You have arrived" not in page and "On your course" not in page and kept() == []


def test_a_course_to_where_you_are_says_that_you_are_there(chain, client, post):
    post(client.get(f"/explore/star/{chain['Player 21']}?kind=start").headers["Location"])
    post("/explore/course", star=chain["Player 21"])
    assert "You are at <b>Player 21</b> already" in client.get("/explore/", follow_redirects=True).text


def test_another_way_works_the_course_out_again(chain, post):
    post(f"/explore/star/{chain['Player 21']}?kind=start")
    post("/explore/course", star=chain["Player 25"])

    page = post(f"/explore/star/{chain['Player 26']}?kind=chosen")
    assert "No known way leads from here to <b>Player 25</b>" in page
    assert "1 jump to go" in post(f"/explore/star/{chain['Player 23']}?kind=chosen")


def test_it_can_be_dropped_and_goes_with_the_logbook(chain, post, kept):
    post(f"/explore/star/{chain['Player 21']}?kind=start")
    for address in ("/explore/course", "/explore/begin"):
        post("/explore/course", star=chain["Player 25"])
        assert kept()
        post(address)
        assert kept() == []


def test_a_goal_is_found_by_its_name(chain, client):
    found = client.get("/explore/course?q=player+25").text
    assert f'data-goal="{chain["Player 25"]}"' in found and "<html" not in found
    assert "No star is called" in client.get("/explore/course?q=nobody").text
    assert client.post("/explore/course", headers=ASK, data={"star": "1"}).status_code == 404


def test_a_file_that_cannot_be_used_stops_no_journey(chain, app_dir, client, post):
    file = app_dir / "course.yml"
    file.write_text("- star: here\n")

    page = post(f"/explore/star/{chain['Player 21']}?kind=start")
    assert "There is no course, as the file" in page and ways(page)
    answer = client.post("/explore/course", headers=ASK, data={"star": chain["Player 25"]})
    assert answer.status_code == 409 and "cannot be used" in answer.json["problem"]
    assert client.post("/explore/begin", headers=ASK).status_code == 200
    assert file.read_text() == "- star: here\n"


def test_a_course_leads_to_an_artist_you_do_not_have(load, query, course, monkeypatch):
    rows = [fake_discogs._by_solo(301, "Album", role="Appearance", artist="Dark", has=10)]
    monkeypatch.setattr(fake_discogs, "LISTS", {5: rows})
    monkeypatch.setattr(fake_discogs, "DISCOGRAPHY", rows)
    load(14)
    stars = {name: id_star for id_star, name in query("SELECT id_star, name FROM star")}

    assert [step["person"] for step in course().steps(stars["Solo"], stars["Dark"])] == [5]
