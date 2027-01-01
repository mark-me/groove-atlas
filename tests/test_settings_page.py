"""Tests for changing the settings on their page: what is saved, what is refused, and what stays secret."""

import logging
import re
from unittest.mock import Mock

import pytest
from werkzeug.security import check_password_hash, generate_password_hash

FROM_THE_APP = {"X-Groove-Atlas": "1"}
SECRETS = {
    "discogs_consumer_key": "KeyOfTheApp", "discogs_consumer_secret": "HiddenOfTheApp",
    "ntfy_url": "https://:tk_hidden@ntfy.example.org/topic",
}


@pytest.fixture
def save(client):
    """Sends a form of the page, as the page does."""
    return lambda part, **form: client.post(f"/config/{part}", data=form, headers=FROM_THE_APP)


@pytest.fixture
def every_tab(client):
    """The text of all tabs of the page, for what has to be on one of them, or on none."""
    return lambda: "".join(client.get(f"/config/{tab}").text for tab in ("loading", "discogs", "password"))


def read() -> dict:
    from app_explorer.settings import load_settings

    return load_settings()


@pytest.mark.parametrize(
    "part, form, saved",
    [
        ("discogs", {"currency": "EUR"}, {"currency": "EUR"}),
        ("discogs", {"currency": ""}, {"currency": None}),
        (
            "discogs", {"discogs_consumer_key": " abc ", "discogs_consumer_secret": "def", "currency": "USD"},
            {"discogs_consumer_key": "abc", "discogs_consumer_secret": "def"},
        ),
        ("loading", {"every": "week", "day": "friday", "time": "22:30"}, {"load_at": "friday 22:30"}),
        ("loading", {"every": "month", "day": "friday", "date": "15", "time": "22:30"}, {"load_at": "day 15 22:30"}),
        ("loading", {"every": "", "day": "friday", "time": "22:30"}, {"load_at": None}),
        ("places", {"places": "1"}, {"places": "wikidata"}),
        ("places", {}, {"places": None}),
        ("messages", {"ntfy_url": "https://ntfy.sh/topic"}, {"ntfy_url": "https://ntfy.sh/topic"}),
        ("messages", {"ntfy_url": SECRETS["ntfy_url"]}, {"ntfy_url": SECRETS["ntfy_url"]}),
        ("messages", {"ntfy_url": "", "unset": "1"}, {"ntfy_url": None}),
        ("address", {"url": "http://my-server:5000/"}, {"url": "http://my-server:5000"}),
    ],
)
def test_a_setting_is_saved_and_the_others_stay(settings, save, part, form, saved):
    settings(**SECRETS, load_at="sunday 03:00", currency="USD")
    before = read()

    answer = save(part, **form)

    assert answer.status_code == 200 and "is-invalid" not in answer.text
    assert read() == before | saved


@pytest.mark.parametrize(
    "part, form, field",
    [
        ("discogs", {"currency": "XXX"}, "currency"),
        ("discogs", {"discogs_consumer_key": "abc"}, "discogs_consumer_secret"),
        ("discogs", {"discogs_consumer_secret": "abc"}, "discogs_consumer_key"),
        ("discogs", {"discogs_consumer_key": "a b", "discogs_consumer_secret": "abc"}, "discogs_consumer_key"),
        ("loading", {"every": "week", "day": "someday", "time": "03:00"}, "time"),
        ("loading", {"every": "week", "day": "sunday", "time": ""}, "time"),
        ("loading", {"every": "week"}, "time"),
        ("loading", {"every": "month", "date": "29", "time": "03:00"}, "time"),
        ("loading", {"every": "month", "day": "sunday", "time": "03:00"}, "time"),
        ("loading", {"every": "year", "date": "1", "time": "03:00"}, "time"),
        ("messages", {"ntfy_url": ""}, "ntfy_url"),
        ("messages", {"ntfy_url": "ntfy.sh/topic"}, "ntfy_url"),
        ("messages", {"ntfy_url": "https://ntfy.sh"}, "ntfy_url"),
        ("messages", {"ntfy_url": "http://[/topic"}, "ntfy_url"),
        ("address", {"url": "my-server:5000"}, "url"),
        ("address", {"url": "http://my-server:port"}, "url"),
        ("address", {"url": "javascript://my-server"}, "url"),
        ("address", {}, "url"),
        ("password", {"new": "", "again": ""}, "new"),
        ("password", {"new": "sesame", "again": "sesami"}, "again"),
    ],
)
def test_what_cannot_be_right_is_not_saved_and_the_field_says_why(settings, save, app_dir, part, form, field):
    settings(**SECRETS)
    before = (app_dir / "settings.yml").read_bytes()

    answer = save(part, **form)

    assert f'id="{field}-problem"' in answer.text and f'aria-describedby="{field}-problem"' in answer.text
    assert (app_dir / "settings.yml").read_bytes() == before


def test_the_page_shows_no_secret(settings, client, save, every_tab):
    hashed = generate_password_hash("sesame")
    settings(**SECRETS)
    pages = [every_tab(), save("messages", ntfy_url="tk_typed").text]
    pages.append(save("discogs", discogs_consumer_secret="typed_secret").text)
    settings(password=hashed)
    client.post("/login", data={"password": "sesame"})
    pages += [every_tab(), save("password", current="typed_secret", new="typed_secret").text]

    for page in pages:
        assert "settings-form" in page
        assert not [hidden for hidden in (*SECRETS.values(), hashed, "tk_", "typed_secret") if hidden in page]


def test_a_refused_field_keeps_what_was_typed(save):
    assert 'value="my-&lt;server&gt;"' in save("address", url="my-<server>").text


def test_a_password_can_be_set_changed_and_removed(settings, web, client, save):
    settings(password=None)
    assert save("password", new="sesame", again="sesame").headers["HX-Redirect"] == "/config/password"
    assert check_password_hash(read()["password"], "sesame")
    # The one who set it has to log in as well
    assert client.get("/config", headers={"Accept": "text/html"}).status_code == 302

    client.post("/login", data={"password": "sesame"})
    other = web.app.test_client()
    other.post("/login", data={"password": "sesame"})
    save("password", current="sesame", new="another", again="another")
    assert check_password_hash(read()["password"], "another")
    assert client.get("/config").status_code == other.get("/config").status_code == 401

    client.post("/login", data={"password": "another"})
    save("password", current="another", unset="1")
    assert read()["password"] is None
    assert client.get("/config").status_code == 200


@pytest.mark.parametrize("form", [{"new": "mine", "again": "mine"}, {"unset": "1"}])
@pytest.mark.parametrize("current", [{}, {"current": ""}, {"current": "wrong"}])
def test_the_password_only_changes_with_the_one_of_now(settings, client, save, caplog, form, current):
    settings(password=(hashed := generate_password_hash("sesame")))
    client.post("/login", data={"password": "sesame"})

    with caplog.at_level(logging.WARNING):
        answer = save("password", **form, **current)

    assert "That is not the password of now." in answer.text
    assert read()["password"] == hashed
    assert "wrong one" in caplog.text


@pytest.mark.parametrize("part", ["discogs", "loading", "messages", "address", "password", "try_message"])
def test_nobody_else_changes_a_setting(settings, client, app_dir, part):
    form = {"url": "https://elsewhere.example", "new": "mine", "again": "mine", "unset": "1"}
    before = (app_dir / "settings.yml").read_bytes()
    # A page elsewhere cannot send the header
    assert client.post(f"/config/{part}", data=form).status_code == 403
    assert (app_dir / "settings.yml").read_bytes() == before

    settings(password=generate_password_hash("sesame"))
    before = (app_dir / "settings.yml").read_bytes()
    assert client.post(f"/config/{part}", data=form, headers=FROM_THE_APP).status_code == 401
    assert (app_dir / "settings.yml").read_bytes() == before


def test_a_part_that_is_not_there(save):
    assert save("nothing").status_code == 404


def test_a_file_that_cannot_be_written_stays_and_the_page_says_so(settings, save, app_dir, monkeypatch):
    settings(currency="USD")
    before = (app_dir / "settings.yml").read_bytes()
    monkeypatch.setattr("app_explorer.settings.os.replace", Mock(side_effect=OSError("Read-only file system")))

    answer = save("discogs", currency="EUR")

    assert "cannot write settings.yml" in answer.text and "fa-check" not in answer.text
    assert (app_dir / "settings.yml").read_bytes() == before
    assert [left.name for left in app_dir.glob("settings.yml*")] == ["settings.yml"]


def test_a_new_key_leads_to_giving_access(settings_page, settings, save, monkeypatch):
    monkeypatch.setattr(settings_page.discogs, "check_user_tokens", lambda: False)
    settings(discogs_consumer_key=None, discogs_consumer_secret=None)

    answer = save("discogs", discogs_consumer_key="abc", discogs_consumer_secret="def")

    assert answer.headers["HX-Redirect"] == "/config/discogs"
    assert settings_page.discogs.consumer_key == "abc"


def test_discogs_that_does_not_answer_leads_back_to_the_page(settings_page, settings, client, monkeypatch):
    settings(**SECRETS)
    monkeypatch.setattr(settings_page.discogs, "request_user_access", Mock(side_effect=settings_page.RequestException("oauth_token=hidden")))

    assert client.get("/discogs_access").location == "/config/discogs"
    assert "Discogs does not answer" in client.get("/config").text


def test_a_test_message_goes_to_the_address_that_is_saved(settings, save, monkeypatch, caplog):
    settings(ntfy_url=SECRETS["ntfy_url"])
    monkeypatch.setattr("app_explorer.message.requests.post", post := Mock(return_value=Mock(status_code=200)))
    assert "Sent" in save("try_message", ntfy_url="https://elsewhere.example/topic").text
    assert post.call_args.args == (SECRETS["ntfy_url"],)

    post.return_value.status_code = 403
    assert "could not be sent: status 403" in save("try_message").text
    post.side_effect = ValueError(SECRETS["ntfy_url"])
    assert "could not be sent: ValueError" in save("try_message").text
    assert "tk_hidden" not in caplog.text


def test_without_an_address_there_is_no_button_for_a_test(settings, save, every_tab):
    settings(ntfy_url=SECRETS["ntfy_url"])
    assert "Send a test message" in every_tab()

    settings(ntfy_url=None)
    assert "Send a test message" not in every_tab()
    assert "there is no address" in save("try_message").text


def test_a_moment_that_is_wrong_in_the_file_can_be_corrected(settings, client, save):
    settings(load_at="zondag 03:00")
    assert "No load starts by itself" in client.get("/config/loading").text

    assert "The next load starts by itself on Monday" in save("loading", every="week", day="monday", time="04:00").text


def test_no_field_takes_the_name_of_something_a_form_has(settings, every_tab):
    """`form.remove` would be the button of that name, and HTMX could not put the answer in place."""
    settings(ntfy_url=SECRETS["ntfy_url"])

    names = re.findall(r'name="(\w+)"', every_tab())

    assert "unset" in names
    assert not {"remove", "submit", "reset", "action", "method", "id", "name", "elements", "closest", "matches"} & set(names)


@pytest.mark.parametrize(
    "moment, chosen",
    [("friday 22:30", ("week", "friday", "1", "22:30")), ("day 15 9:05", ("month", "sunday", "15", "09:05")), (None, ("", "sunday", "1", "03:00"))],
)
def test_the_form_shows_the_moment_that_is_saved(settings, client, moment, chosen):
    settings(load_at=moment)

    page = client.get("/config/loading").text
    form = page[page.index('id="form-loading"'):page.index('id="save-loading"')]
    lists = [re.search(rf'id="{name}".*?</select>', form, re.S)[0] for name in ("every", "day", "date")]
    # Without a choice that is marked, the browser takes the first
    marked = [re.search(r"<option([^>]*) selected>([^<]*)", part) or re.search(r"<option([^>]*)>([^<]*)", part) for part in lists]
    values = [value[1] if (value := re.search(r'value="(.*?)"', option[1])) else option[2] for option in marked]

    assert (*values, re.search(r'id="time" name="time" value="(.*?)"', form)[1]) == chosen


@pytest.fixture
def access(settings_page, settings, monkeypatch):
    """The file with the access to Discogs, as an earlier version left it, and a Discogs that gives another."""
    settings(discogs_consumer_key="old", discogs_consumer_secret="s")
    # Not the key that another test left, which would count as a change
    settings_page.discogs.use_keys("old", "s")
    kept = {"discogs": {"token": "t", "secret": "ts", "user": "u", "name": "n"}}
    file = settings_page.discogs.user_secrets_file
    monkeypatch.setattr(file, "read_secrets", lambda: kept["discogs"])
    monkeypatch.setattr(file, "write_secrets", lambda dict_secrets: kept.update(discogs=dict_secrets))
    monkeypatch.setattr(settings_page.discogs, "_login", None)
    asked = []

    def fetch(self, client, method, url, data=None, headers=None, json_format=True):
        asked.append((url.rsplit("/", 1)[1], self.client.resource_owner_key))
        if url.endswith("identity"):
            return b'{"id": 1, "username": "me", "resource_url": "https://api.discogs.com/users/me"}', 200
        if url.endswith("users/me"):
            return b'{"id": 1, "username": "me", "name": "Me"}', 200
        if url.endswith("access_token") and self.client.resource_owner_key != "login":
            return b"", 401
        return (b"oauth_token=login&oauth_token_secret=x" if url.endswith("request_token") else b"oauth_token=new&oauth_token_secret=y"), 200

    monkeypatch.setattr("discogs_client.fetchers.OAuth2Fetcher.fetch", fetch)
    return Mock(kept=kept, asked=asked)


def test_a_login_at_discogs_goes_on_whatever_the_settings_page_does(access, client, save):
    client.get("/config")
    assert "oauth_token=login" in client.get("/discogs_access").location
    client.get("/config")
    save("discogs", currency="EUR")

    assert client.get("/receive-token?oauth_verifier=v").location == "/config/discogs"

    assert "The app has access to your account at Discogs." in client.get("/config").text
    assert access.kept["discogs"] == {"token": "new", "secret": "y", "user": "me", "name": "Me", "key": "old"}


@pytest.mark.parametrize("why", ["refused by the owner", "started again", "no answer", "refused by Discogs"])
def test_without_access_the_page_says_so_and_the_old_one_stays(access, settings_page, client, monkeypatch, caplog, why):
    before = dict(access.kept["discogs"])
    client.get("/discogs_access")
    if why == "started again":
        settings_page.discogs._login = None
    if why == "no answer":
        monkeypatch.setattr("discogs_client.fetchers.OAuth2Fetcher.fetch", Mock(side_effect=settings_page.RequestException("oauth_token=login")))
    if why == "refused by Discogs":
        monkeypatch.setattr("discogs_client.fetchers.OAuth2Fetcher.fetch", Mock(return_value=(b"", 401)))

    client.get("/receive-token" + ("" if why == "refused by the owner" else "?oauth_verifier=v"))

    page = client.get("/config/discogs").text
    assert "Discogs did not give the app access" in page and "The app has access to your account." in page
    assert access.kept["discogs"] == before
    assert "oauth_token" not in caplog.text


def test_access_belongs_to_the_key_it_was_given_to(access, client, save):
    # From an earlier version, that did not keep the key
    assert "The app has access to your account." in client.get("/config/discogs").text
    assert "key" not in access.kept["discogs"]

    save("discogs", discogs_consumer_key="new", discogs_consumer_secret="s")
    page = client.get("/config/discogs").text
    assert "Now give the app access" in page and "Allow Discogs access" in page
    assert "data-start-load" not in client.get("/config/loading").text

    save("discogs", discogs_consumer_key="old", discogs_consumer_secret="s")
    page = client.get("/config/discogs").text
    assert "Now give the app access" not in page and "The app has access to your account." in page
    assert "data-start-load" in client.get("/config/loading").text
    assert access.kept["discogs"]["token"] == "t"


def test_a_worker_does_not_use_the_access_of_another_key(app_dir, access, client, save, monkeypatch):
    from app_explorer import tasks
    from app_explorer.settings import load_settings

    monkeypatch.setattr("utils.secrets_yaml.SecretsYAML.read_secrets", lambda self: access.kept["discogs"])
    has_access = lambda: tasks._discogs(load_settings(), "collection.db").check_user_tokens()  # noqa: E731
    assert has_access()

    save("discogs", discogs_consumer_key="new", discogs_consumer_secret="s")

    assert not has_access()


def test_no_test_reaches_the_real_access_to_discogs(app_dir, settings_page):
    from app_explorer import tasks
    from app_explorer.settings import load_settings

    for discogs in (settings_page.discogs, tasks._discogs(load_settings(), "collection.db")):
        assert discogs.user_secrets_file._file == str(app_dir / "secrets.yml")


@pytest.fixture
def has_access(settings_page, monkeypatch):
    """Says whether the app has access to Discogs."""
    return lambda answer: monkeypatch.setattr(settings_page.discogs, "check_user_tokens", lambda: answer)


def tabs(page: str) -> dict:
    """The tabs of the page, with what a screen reader says of each, and the one that is open."""
    row = re.search(r'<nav class="part-tabs" id="settings-tabs".*?</nav>', page, re.S)[0]
    links = re.findall(r"<a ([^>]*)>(.*?)</a>", row)
    return {"open": [re.sub(r"<.*", "", text) for marks, text in links if "aria-current" in marks]} | {
        re.search(r'href="/config/(\w+)"', marks)[1]: re.sub(r"<[^>]+>", "", text) for marks, text in links
    }


def test_every_form_is_on_one_tab_and_what_it_saves_leads_back_there(settings_page, has_access, client, settings, save):
    from app_explorer.settings_form import FORMS

    has_access(True)
    # There is a form for guests once the owner has a password
    settings(password=generate_password_hash("sesame"))
    client.post("/login", data={"password": "sesame"})
    pages = {tab: client.get(f"/config/{tab}").text for tab in settings_page.TABS}

    for part in FORMS:
        assert [tab for tab, page in pages.items() if f'id="form-{part}"' in page] == [
            tab for tab, parts in settings_page.TABS.items() if part in parts
        ]
        # An answer has the row of tabs, with the one it was sent from open
        tab = next(tab for tab, parts in settings_page.TABS.items() if part in parts)
        assert tabs(save(part, currency="XXX", time="no", url="no").text)["open"] == [tab.capitalize()]


def test_the_page_opens_on_discogs_until_the_app_has_access(has_access, client):
    has_access(False)
    assert tabs(client.get("/config").text)["open"] == ["Discogs"]

    has_access(True)
    assert tabs(client.get("/config").text)["open"] == ["Loading"]
    assert client.get("/config/elsewhere").status_code in (404, 405)


@pytest.mark.parametrize("on", ["loading", "discogs", "password"])
def test_each_tab_says_which_of_them_has_a_problem(has_access, settings, client, on):
    says = lambda: {name: text for name, text in tabs(client.get(f"/config/{on}").text).items() if ":" in text}  # noqa: E731
    has_access(True)
    settings(load_at="sunday 03:00", currency="EUR")
    assert says() == {}

    settings(load_at="zondag 03:00", currency="XXX")
    assert says() == {"loading": "Loading: no load starts by itself", "discogs": "Discogs: the currency is not used"}

    has_access(False)
    assert says()["discogs"] == "Discogs: the app has no access"


def test_a_problem_that_is_solved_leaves_the_tab_at_once(has_access, settings, save):
    has_access(True)
    settings(load_at="zondag 03:00")

    assert ":" in tabs(save("loading", every="week", day="monday", time="").text)["loading"]
    answer = save("loading", every="week", day="monday", time="04:00").text
    assert 'hx-swap-oob="true"' in answer and tabs(answer)["loading"] == "Loading"
