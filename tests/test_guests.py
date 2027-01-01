"""Tests for the password for guests: what it opens, what stays closed, and what its pages leave out."""

import re
import sys
from collections import Counter

import fake_discogs
import pytest
import yaml
from werkzeug.exceptions import HTTPException
from werkzeug.routing import RequestRedirect
from werkzeug.security import check_password_hash, generate_password_hash

ASK = {"X-Groove-Atlas": "1"}
PAGE = {"Accept": "text/html,application/xhtml+xml"}
OWNER, GUEST = "sésame", "come in"
# The hashes are slow to make on purpose
HASHED = {name: generate_password_hash(name) for name in (OWNER, GUEST)}
# What an address needs to be one of the app, by the name in its rule
FILLED = {"int": "1", "any": "master", "path": "user/", "string": "1", "default": "1"}


@pytest.fixture
def both(settings):
    """An app with both passwords."""
    settings(password=HASHED[OWNER], guest_password=HASHED[GUEST])


@pytest.fixture
def come_in(web, both):
    """A browser that is logged in with a password."""

    def log_in(password: str = GUEST):
        browser = web.app.test_client()
        assert browser.post("/login", data={"password": password}).status_code == 302
        return browser

    return log_in


@pytest.fixture
def guest(come_in):
    return come_in()


@pytest.fixture
def save(client):
    return lambda browser=client, **form: browser.post("/config/guests", data=form, headers=ASK)


@pytest.fixture
def universe(monkeypatch):
    """Solo, of record 14, is on albums by others, so there are ways on from there."""
    rows = [fake_discogs._by_solo(300 + n, f"Album {n}", role="Appearance", artist=f"Dark {n}", has=10 + n) for n in range(5)]
    monkeypatch.setattr(fake_discogs, "LISTS", {5: rows})
    monkeypatch.setattr(fake_discogs, "DISCOGRAPHY", rows)


def read() -> dict:
    from app_explorer.settings import load_settings

    return load_settings()


def address_of(rule) -> str:
    """An address that fits a rule of the app."""

    def fill(part) -> str:
        kind, _, _ = part[1].rpartition(":")
        name, _, choices = kind.partition("(")
        return choices.rstrip(")").split(",")[0] if name == "any" else FILLED[name or "default"]

    return re.sub(r"<([^>]+)>", fill, rule.rule)


def test_every_address_is_on_one_of_the_lists(web):
    """Someone chose for each whether it is for guests. One that is on neither is closed to them."""
    from app_explorer.login import CHANGED_BY_GUESTS, FOR_GUESTS, FOR_THE_OWNER, OPEN

    lists = Counter([*OPEN, *FOR_GUESTS, *FOR_THE_OWNER])
    assert {rule.endpoint for rule in web.app.url_map.iter_rules()} == set(lists)
    assert set(lists.values()) == {1}
    assert CHANGED_BY_GUESTS <= FOR_GUESTS


def test_a_guest_is_refused_what_is_not_on_the_list(web, guest):
    from app_explorer.login import CHANGED_BY_GUESTS, FOR_GUESTS, OPEN

    tried = set()
    for rule in web.app.url_map.iter_rules():
        if rule.endpoint in OPEN:
            continue
        for method in rule.methods - {"HEAD", "OPTIONS"}:
            if rule.endpoint in (FOR_GUESTS if method == "GET" else CHANGED_BY_GUESTS):
                continue
            answer = guest.open(address_of(rule), method=method, headers=ASK)
            assert answer.status_code == 403 and answer.json == {"problem": "This is for the owner, so nothing has changed."}, rule
            tried.add((rule.endpoint, method))
    assert {("settings.page", "GET"), ("settings.give_access", "GET"), ("settings.accept_user_token", "GET"), ("figures_value", "GET"), ("label", "POST"), ("change_choice", "POST")} <= tried


def test_an_address_of_the_owner_leads_a_guest_on(guest):
    answer = guest.get("/config", headers=PAGE)
    assert answer.status_code == 403
    assert "This is for the owner" in answer.text and 'href="/home"' in answer.text and 'action="/logout"' in answer.text
    # HTMX shows what it gets, where the button was
    asked = guest.post("/label/1", headers=ASK | {"HX-Request": "true"})
    assert (asked.status_code, asked.text, asked.mimetype) == (403, "This is for the owner, so nothing has changed.", "text/plain")
    assert guest.get("/nowhere", headers=PAGE).status_code == 404


def test_a_guest_reaches_all_that_is_for_them_and_sees_nothing_else(web, universe, load, come_in, app_dir):
    """Follows the links of the pages from the first one on. None of them leads to what would be refused."""
    from app_explorer.login import CHANGED_BY_GUESTS, FOR_GUESTS, OPEN
    from app_explorer.sets import add_track

    load(11, 12, 13, 14, 15)
    track = {"type": "release", "id": 14, "title": "One", "by": "Solo", "record": "Fourth", "position": "A1", "seconds": 60, "is_estimate": False}
    db = str(app_dir / "collection.db")
    for is_of_guests in (False, True):
        add_track(db, is_of_guests, None, track, name=f"An evening {is_of_guests}")
    owner, guest = come_in(OWNER), come_in()
    assert owner.post("/album/master/301/look_for", headers=ASK).status_code in (200, 404)
    to, seen, visited = web.app.url_map.bind("localhost"), set(), Counter()
    todo = ["/home", to.build("figures_rare"), to.build("in_the_shop"), "/explore/artist/5"]
    while todo:
        address = todo.pop(0)
        endpoint, _ = to.match(address.partition("?")[0], method="GET")
        if address in seen or visited[endpoint] >= 4:
            continue
        seen.add(address)
        visited[endpoint] += 1
        answer = guest.get(address, headers=PAGE)
        if answer.status_code == 302:
            # An album without details is a page at Discogs
            todo += [answer.location] * answer.location.startswith("/")
            continue
        assert answer.status_code == 200, address
        if answer.mimetype != "text/html":
            continue
        page = answer.text
        assert not re.search(r"data-(hide|bring-back|look-for|found)=", page) and "Lowest price" not in page, address
        for name, found in re.findall(r'\b(href|action|hx-get|hx-post|data-[\w-]+)="(/[^"#]*)', page):
            found = found.replace("&amp;", "&")
            if found.startswith(("/help", "//")):
                continue
            changes = name in ("hx-post", "data-begin", "data-move") or found == "/logout"
            try:
                leads_to, _ = to.match(found.partition("?")[0], method="POST" if changes else "GET")
            except (HTTPException, RequestRedirect):
                raise AssertionError(f"{address} leads to {found}, which is not there") from None
            assert leads_to in (CHANGED_BY_GUESTS if changes else FOR_GUESTS | OPEN), f"{address} leads to {found}"
            if not changes and leads_to in FOR_GUESTS and name != "data-copy":
                todo.append(found)
    assert {"artist", "collection_item", "discover", "sets.one", "sets.turntable", "explorer.place", "about.page", "figures_rare", "in_the_shop", "label"} <= set(visited)


def test_the_tab_of_the_explorer_leads_each_to_their_own_journey(universe, load, come_in):
    load(14)
    owner, guest = come_in(OWNER), come_in()
    for who in (owner, guest):
        assert '<a href="/explore/">Explorer</a>' in who.get("/home", headers=PAGE).text
    assert owner.post("/explore/master/301?kind=start", headers=ASK).status_code == 200

    assert owner.get("/explore/", headers=PAGE).location == "/explore/master/301"
    # Who has no journey yet chooses who to leave from
    page = guest.get("/explore/", headers=PAGE).text
    assert "Where do you leave from?" in page and "<h1 class=\"explorer-title\">Galactic Groove</h1>" in page


def test_the_menu_says_who_it_is(guest, come_in):
    page, mine = guest.get("/about").text, come_in(OWNER).get("/about").text
    assert "</i>Guest<" in page and "Log out" in page and "/config" not in page
    assert "</i>Guest<" not in mine and "/config" in mine


def test_there_is_no_price_for_a_guest(load, query, come_in, app_dir):
    from db_operations import DBStorage

    load(14, 15)
    DBStorage(str(app_dir / "collection.db")).execute_sql(
        "INSERT INTO release_stats (id_release, dt_loaded, qty_want, qty_has, qty_for_sale, amt_price_lowest, currency) "
        "VALUES (14, now()::TIMESTAMP + INTERVAL 1 DAY, 900, 10, 7, 54.5, 'EUR')"
    )
    mine, theirs = (come_in(name).get("/figures/rare").text for name in (OWNER, GUEST))
    assert "54.50" in mine and "Lowest price" in mine and ">Value</a>" in mine
    assert "54" not in re.sub(r'="[^"]*"', "", theirs) and "Lowest price" not in theirs and ">Value</a>" not in theirs
    assert "7 for sale" in theirs and "900 want it" in theirs


def test_about_does_not_tell_a_guest_the_settings(settings, come_in):
    pages = []
    for places, ntfy_url in ((None, None), ("wikidata", "https://ntfy.sh/topic")):
        settings(places=places, ntfy_url=ntfy_url)
        pages.append(come_in().get("/about").text)
    assert pages[0] == pages[1] and "When the owner has it on" in pages[0]


def kept(app_dir) -> dict:
    """What is in the files with a journey, a course and a trip, of the owner and of the guests."""
    return {file.name: file.read_text() for name in ("journey", "course", "trip") for file in app_dir.glob(f"{name}*.yml")}


def travel(browser) -> None:
    """Lands at Solo, flies on, sets a course to a star two steps away and goes on with the trip through time."""
    page = browser.post("/explore/master/114?kind=start", headers=ASK, follow_redirects=True).text
    way = re.search(r'class="way [^"]*" href="([^"]*)"', page)[1].replace("&amp;", "&")
    assert browser.post(way, headers=ASK).status_code == 200
    star = re.search(r'data-star="(\d+)"', page)[1]
    assert browser.post("/explore/course", data={"star": star}, headers=ASK).json == {"success": True}
    assert browser.post("/trip", data={"year": 1967}, headers=ASK).status_code == 200


@pytest.fixture
def few_years(web, monkeypatch):
    """A trip with the one year there is."""
    monkeypatch.setattr(sys.modules["app_explorer.analytics.trip"], "YEARS", 1)


@pytest.mark.parametrize(("first", "then"), [(OWNER, GUEST), (GUEST, OWNER)])
def test_a_journey_of_one_changes_nothing_of_the_other(universe, few_years, load, app_dir, come_in, first, then):
    load(14)
    one, other = come_in(first), come_in(then)
    travel(one)
    before = kept(app_dir)
    assert set(before) == {f"{name}{'-guests' * (first == GUEST)}.yml" for name in ("journey", "course", "trip")}

    # Where the one is, the other does not see
    page, home = other.get("/explore/master/114").text, other.get("/").text
    assert "Logbook" not in page and "On your course" not in page and "Drop the course" not in page
    assert 'id="journey-card"' not in home and 'id="journey-card"' in one.get("/").text
    assert "Where do you leave from?" in other.get("/explore/", follow_redirects=True).text
    assert "data-road" not in page

    travel(other)
    other.post("/explore/begin", headers=ASK)
    assert {name: text for name, text in kept(app_dir).items() if name in before} == before
    assert "Logbook" in one.get("/explore/", follow_redirects=True).text


def test_guests_go_on_together(universe, few_years, load, come_in):
    load(14)
    travel(come_in())
    other = come_in()
    assert 'id="journey-card"' in other.get("/").text and "2 stops" in other.get("/").text
    assert "Logbook" in other.get("/explore/", follow_redirects=True).text


def test_a_file_of_guests_that_cannot_be_used_is_named(universe, few_years, load, app_dir, come_in):
    load(14)
    guest, owner = come_in(), come_in(OWNER)
    for name in ("journey", "course", "trip"):
        (app_dir / f"{name}-guests.yml").write_text("no list")
    page, trip = guest.get("/explore/master/114").text, guest.get("/trip").text
    assert "<code>journey-guests.yml</code>" in page and "<code>course-guests.yml</code>" in page and "<code>trip-guests.yml</code>" in trip
    assert "journey-guests.yml" in guest.post("/explore/begin", headers=ASK).json["problem"]
    assert "cannot be used" not in owner.get("/explore/master/114").text + owner.get("/trip").text


@pytest.fixture
def evenings(load, come_in):
    """An owner and a guest, with a set of each: 1 of the owner and 2 of the guest. Both have the one track of record 14."""
    load(14)
    both = come_in(OWNER), come_in()
    for number, browser in enumerate(both, start=1):
        assert browser.post("/sets", headers=ASK).headers["HX-Redirect"] == f"/set/{number}"
        assert add(browser, number).status_code == 200
    return both


def add(browser, id_set: int | str, **more):
    return browser.post("/set_track", data={"type": "release", "id": 14, "set": id_set, "place": 0} | more, headers=ASK | {"HX-Request": "true"})


def sets_in(app_dir) -> dict:
    return {one["id"]: one for one in yaml.safe_load((app_dir / "sets.yml").read_text())}


def change(browser, id_set: int, action: str, **form):
    return browser.post(f"/set/{id_set}/{action}", data=form, headers=ASK | {"HX-Request": "true"}).status_code


CHANGES = [("about", {"name": "Another"}), ("about", {"starts": "21:00"}), ("about", {"others": "1"}), ("move", {"key": 1, "to": 1}), ("take_out", {"key": 1}), ("delete", {})]


@pytest.mark.parametrize(("action", "form"), CHANGES)
def test_a_guest_changes_sets_of_guests_and_the_owner_all(evenings, app_dir, action, form):
    owner, guest = evenings
    before = sets_in(app_dir)
    assert (before[1]["guests"], before[2]["guests"]) == (False, True)

    assert change(guest, 1, action, **form) == 403
    assert sets_in(app_dir) == before
    assert change(guest, 2, action, **form) in (200, 204)
    assert sets_in(app_dir)[1] == before[1] and (sets_in(app_dir).get(2) != before[2] or action == "move")
    assert sets_in(app_dir).get(2, {"guests": True})["guests"] is True

    add(guest, "")
    last = max(sets_in(app_dir))
    for id_set in (1, last):
        assert change(owner, id_set, action, **form) in (200, 204)
    # Also when the owner changed it, it stays one of guests
    assert sets_in(app_dir).get(last, {"guests": True})["guests"] is True


def test_a_guest_sees_a_set_of_the_owner_without_what_changes_it(evenings):
    owner, guest = evenings
    theirs, own, all_of_them = guest.get("/set/1").text, guest.get("/set/2").text, guest.get("/sets").text
    assert "At the turntable" in theirs and 'class="set-track"' in theirs
    assert not re.search(r"hx-post|Take out|Delete this set|Add a track|<input class=\"form-control\"", theirs.partition('id="set"')[2].partition("</main>")[0])
    assert "Take out" in own and "Delete this set" in own and "by a guest" in own and "by a guest" not in theirs
    assert all_of_them.count("by a guest") == 1 and "New set" in all_of_them
    assert "Take out" in owner.get("/set/1").text and "Take out" in owner.get("/set/2").text


def test_add_to_a_set_offers_a_guest_those_of_guests(evenings, app_dir):
    owner, guest = evenings
    window = "/set_track?type=release&id=14"
    offered = [re.findall(r'<option value="(\d*)"', browser.get(window).text) for browser in evenings]
    assert offered == [["2", "1", ""], ["2", ""]]
    assert "(by a guest)" in owner.get(window).text and "(by a guest)" not in guest.get(window).text

    before = sets_in(app_dir)
    for answer in (add(guest, 1), add(guest, 1, instead_of=1), guest.get(f"{window}&set=1", headers={"HX-Request": "true"})):
        assert (answer.status_code, answer.text) == (403, "This set is not of a guest, so nothing has changed.")
    assert sets_in(app_dir) == before
    # A set that is gone is said to be gone, as before
    assert guest.post("/set/9/delete", headers=ASK).status_code == 404


def test_sets_from_before_are_of_the_owner(evenings, app_dir):
    owner, guest = evenings
    file = app_dir / "sets.yml"
    file.write_text(yaml.safe_dump([{name: value for name, value in one.items() if name != "guests"} for one in sets_in(app_dir).values()]))
    assert [change(guest, id_set, "about", name="Mine") for id_set in (1, 2)] == [403, 403]
    assert change(owner, 2, "about", name="Mine") == 200 and sets_in(app_dir)[2]["guests"] is False


def test_another_password_ends_only_the_logins_with_that_one(settings, come_in):
    owner, guest = come_in(OWNER), come_in()
    settings(guest_password=generate_password_hash("another"))
    assert (owner.get("/about").status_code, guest.get("/about").status_code) == (200, 401)

    guest.post("/login", data={"password": "another"})
    settings(password=generate_password_hash("mine"))
    assert (owner.get("/about").status_code, guest.get("/about").status_code) == (401, 200)


def test_without_a_password_for_guests_it_is_as_it_was(settings, client):
    settings(password=HASHED[OWNER])
    assert client.post("/login", data={"password": ""}).status_code == client.post("/login", data={"password": GUEST}).status_code == 401
    client.post("/login", data={"password": OWNER})
    page = client.get("/about")
    assert "/config" in page.text and "Cache-Control" not in page.headers and "historyCacheSize" not in page.text

    settings(password=None)
    client.post("/logout")
    assert "/config" in client.get("/about").text


def test_a_browser_keeps_no_page_from_one_login_to_the_next(guest, come_in):
    for browser in (guest, come_in(OWNER)):
        page = browser.get("/about")
        assert page.headers["Cache-Control"] == "no-store" and '"historyCacheSize": 0' in page.text


def test_the_owner_sets_changes_and_removes_it(settings, web, client, save):
    settings(password=HASHED[OWNER])
    client.post("/login", data={"password": OWNER})
    assert "Let guests in" in client.get("/config/password").text

    save(guest_current=OWNER, guest_new=GUEST)
    assert check_password_hash(read()["guest_password"], GUEST)
    page = client.get("/config/password").text
    assert "Let no guests in any more" in page and GUEST not in page and read()["guest_password"] not in page

    save(guest_current=OWNER, unset="1")
    assert read()["guest_password"] is None and read()["password"] == HASHED[OWNER]


@pytest.mark.parametrize(("form", "field", "problem"), [
    ({"guest_current": GUEST, "guest_new": "x"}, "guest_current", "That is not your own password."),
    ({"guest_new": "x"}, "guest_current", "That is not your own password."),
    ({"guest_current": "wrong", "unset": "1"}, "guest_current", "That is not your own password."),
    ({"guest_current": OWNER, "guest_new": " "}, "guest_new", "Fill in a password."),
    ({"guest_current": OWNER, "guest_new": OWNER}, "guest_new", "This is your own password."),
])  # fmt: skip
def test_what_cannot_be_the_password_for_guests_is_refused(come_in, save, form, field, problem):
    answer = save(come_in(OWNER), **form)
    assert f'id="{field}-problem"' in answer.text and problem in answer.text
    assert read()["guest_password"] == HASHED[GUEST]


def test_the_two_cannot_be_the_same_the_other_way_round_either(come_in):
    form = {"current": OWNER, "new": GUEST, "again": GUEST}
    assert "Guests have this one" in come_in(OWNER).post("/config/password", data=form, headers=ASK).text
    assert read()["password"] == HASHED[OWNER]


def test_it_goes_with_the_password_of_the_owner(come_in):
    owner = come_in(OWNER)
    assert "That for guests then goes too" in owner.get("/config/password").text
    owner.post("/config/password", data={"current": OWNER, "unset": "1"}, headers=ASK)
    assert read()["password"] is None and read()["guest_password"] is None


def test_it_needs_a_password_of_the_owner(settings, client, save):
    settings(password=None)
    assert "First set a password of your own" in client.get("/config/password").text and 'id="form-guests"' not in client.get("/config/password").text
    save(guest_new=GUEST)
    assert read()["guest_password"] is None


@pytest.mark.parametrize(("password", "says"), [(None, "no password"), (GUEST, "are the same")])
def test_a_file_in_which_nobody_would_be_a_guest_opens_nothing(settings, client, password, says):
    settings(password=password, guest_password=GUEST)
    answer = client.get("/about", headers=PAGE)
    assert answer.status_code == 503 and says in answer.text


def test_one_that_is_written_in_the_file_becomes_a_hash(settings, app_dir, web):
    settings(password=HASHED[OWNER], guest_password=GUEST)
    browser = web.app.test_client()
    browser.post("/login", data={"password": GUEST})
    assert "</i>Guest<" in browser.get("/about").text
    kept = yaml.safe_load((app_dir / "settings.yml").read_text())
    assert check_password_hash(kept["guest_password"], GUEST) and kept["password"] == HASHED[OWNER]
