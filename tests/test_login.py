"""Tests for the password: what it closes, the page that asks for it, and staying logged in."""

import re
import stat

import pytest

# Only who is logged in gets to hear that it is not there; it has the menu, and needs no collection
NOWHERE = "/nowhere"
PAGE = {"Accept": "text/html,application/xhtml+xml"}


@pytest.fixture
def closed(web, client, monkeypatch):
    """A browser that is not logged in, at an app with a password."""
    monkeypatch.setitem(web.config, "password", "sésame")
    return client


def log_in(client, password="sésame", address="/login"):
    return client.post(address, data={"password": password})


def test_a_password_closes_every_address(web, closed):
    from app_explorer.login import OPEN

    for rule in web.app.url_map.iter_rules():
        if rule.endpoint in OPEN:
            continue
        address = re.sub(r"<[^>]+>", "1", rule.rule)
        method = "GET" if "GET" in rule.methods else "POST"
        answer = closed.open(address, method=method, headers=PAGE | {"X-Groove-Atlas": "1"})
        assert answer.status_code == 401 or answer.location.startswith("/login?next=/"), address
    assert closed.get(NOWHERE).status_code == 401


def test_what_is_open_says_nothing_about_the_collection():
    from app_explorer.login import OPEN

    assert OPEN == {"static", "login.page", "serve_manifest", "serve_sw", "offline"}


def test_the_password_leads_to_the_page_that_was_asked_for(closed):
    asked = closed.get("/receive-token?oauth_verifier=1&x=2", headers=PAGE)
    assert 'type="password"' in closed.get(asked.location).text

    assert log_in(closed, address=asked.location).location == "/receive-token?oauth_verifier=1&x=2"
    assert closed.get(NOWHERE).status_code == 404


def test_a_wrong_password_says_so_and_opens_nothing(closed):
    for wrong in ("wrong", "", "sesame"):
        answer = log_in(closed, wrong)
        assert answer.status_code == 401
        assert "That is not the password" in answer.text
    assert closed.get(NOWHERE).status_code == 401


@pytest.mark.parametrize("elsewhere", ["https://example.org", "//example.org", "/\\example.org", "/%0d%0aexample", ""])
def test_the_login_leads_to_no_other_site(closed, elsewhere):
    assert log_in(closed, address=f"/login?next={elsewhere}").location == "/home"


def test_logging_out_closes_the_app_again(closed):
    log_in(closed)
    assert "Log out" in closed.get(NOWHERE).text

    assert closed.post("/logout").location == "/login"
    assert closed.get(NOWHERE).status_code == 401


def test_another_password_ends_every_login(web, closed, monkeypatch):
    log_in(closed)
    monkeypatch.setitem(web.config, "password", "another")

    assert closed.get(NOWHERE).status_code == 401


def test_a_script_is_told_instead_of_sent_to_the_login(closed):
    answer = closed.get("/artists_search?query=a", headers={"HX-Request": "true", "Accept": "*/*"})

    assert (answer.status_code, answer.headers["HX-Refresh"]) == (401, "true")


def test_the_cookie_is_only_for_the_app_and_stays(closed):
    cookie = log_in(closed).headers["Set-Cookie"]
    assert "groove_atlas=" in cookie and "HttpOnly" in cookie and "SameSite=Lax" in cookie and "Expires=" in cookie
    assert "Secure" not in cookie

    behind_https = closed.post("/login", data={"password": "sésame"}, headers={"X-Forwarded-Proto": "https"})
    assert "Secure" in behind_https.headers["Set-Cookie"]


def test_without_a_password_there_is_no_login(client):
    assert client.get("/login").location == "/home"
    page = client.get(NOWHERE)
    assert page.status_code == 404 and "Log out" not in page.text


def test_the_key_for_the_cookies_is_kept_for_the_owner_alone(app_dir, tmp_path):
    from app_explorer.login import secret_key

    file = tmp_path / "session.key"
    key = secret_key(file)

    assert len(key) == 64 and secret_key(file) == key
    assert stat.S_IMODE(file.stat().st_mode) == 0o600
    assert [left.name for left in tmp_path.iterdir()] == ["session.key"]
    # A folder that is not there keeps nothing, and does not keep the app from starting
    assert secret_key(tmp_path / "none" / "session.key") != key
