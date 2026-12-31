"""Tests for the two texts that the terms of the Discogs API ask for: the notice, and the line with the data."""

import re
import tomllib
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).parent.parent
NOTICE = (
    "This application uses Discogs' API but is not affiliated with, sponsored or endorsed by Discogs. "
    "'Discogs' is a trademark of Zink Media, LLC."
)
FRONT = "https://www.discogs.com/"
COLLECTION = "https://www.discogs.com/user/some%20one/collection"
# Every page with data, and where at Discogs that is
OF_ONE_THING = {
    "/artist/1": f"{FRONT}artist/1",
    "/person/3": f"{FRONT}artist/3",
    "/collection_item/12": f"{FRONT}release/12",
    "/label/1": f"{FRONT}label/1",
    "/album/master/202": f"{FRONT}master/202",
}
OF_THE_COLLECTION = (
    "/", "/?q=band", "/artists", "/artists?q=a", "/collection_items", "/figures", "/figures?music=1971", "/figures/value",
    "/figures/rare", "/connections", "/connections?artist=1", "/people", "/scenes", "/families", "/styles",
)  # fmt: skip


@pytest.fixture
def access(app_dir):
    """Writes the file with the access to Discogs, which is not there otherwise."""
    file = app_dir / "secrets.yml"

    def write(content: str) -> None:
        file.write_text(content)

    yield write
    file.unlink(missing_ok=True)


@pytest.fixture
def given(access):
    access(yaml.safe_dump({"discogs": {"name": "N", "user": "some one", "token": "TOKEN", "secret": "SECRET", "key": "KEY"}}))


def _lines(page: str) -> list:
    """Where each line leads, and that it is a link that a search engine may follow."""
    links = re.findall(r"<a ([^>]*)>Data provided by Discogs\.</a>", page)
    assert len(links) == page.count("Data provided by") and "nofollow" not in page
    return [re.search(r'href="([^"]*)"', link)[1] for link in links]


@pytest.mark.parametrize("address", OF_ONE_THING)
def test_the_page_of_one_thing_says_near_the_top_where_it_is_at_discogs(load, client, given, address):
    load(11, 12, 14)
    page = client.get(address).text

    assert _lines(page) == [OF_ONE_THING[address]]
    assert "Data provided by" in page.partition("<header class=")[2].partition("<main")[2].partition("</header>")[0]
    # It took the place of the button
    assert "At Discogs" not in page


@pytest.mark.parametrize("address", OF_THE_COLLECTION)
def test_what_is_about_the_collection_leads_to_it_at_discogs(load, client, given, address):
    load(11, 12, 14)
    page = client.get(address, follow_redirects=True).text

    assert _lines(page) == [COLLECTION]
    # In the page, below what it shows, and not in the foot
    assert "Data provided by" in page.partition("<main")[2].partition("</main>")[0][-600:]
    # Only the name leaves the file
    assert not {"TOKEN", "SECRET", "KEY"} & set(re.findall(r"\w+", page))


def test_what_you_miss_is_on_no_page_of_discogs_so_that_leads_to_the_front(load, client, given):
    load(11, 12, 14)

    assert _lines(client.get("/discover").text) == [FRONT]


def test_every_page_of_the_collection_has_the_line_or_a_reason(web, client):
    from app_explorer.about import OF_ONE_THING as named, data_at
    from app_explorer.navigation import PAGES

    # A new page has it by itself, unless it is named
    assert {name for name in PAGES if data_at(name) is None} == named


@pytest.mark.parametrize("content", [None, "", "discogs: {", "other: {}", "discogs: {user: some one}"])
def test_without_access_the_line_leads_to_the_front(load, client, access, content):
    load(12)
    if content is not None:
        access(content)

    assert _lines(client.get("/artists").text) == [FRONT]


def test_a_page_without_data_has_no_line(load, client, given):
    load(12)

    for address in ("/about", "/config", "/nowhere", "/artist/999", "/connections?artist=999", "/scene/999", "/family/999", "/places"):
        assert _lines(client.get(address).text) == [], address


def test_about_has_the_notice_in_sight(client):
    page = client.get("/about").text

    assert NOTICE in page
    assert "<details" not in page


def test_the_page_to_log_in_shows_no_data_so_it_needs_neither(settings, client):
    settings(password="sésame")
    page = client.get("/login").text

    assert _lines(page) == [] and "<footer" not in page and "/about" not in page


def test_the_documentation_and_the_readme_have_both():
    site = tomllib.loads((ROOT / "docs-site" / "zensical.toml").read_text())
    readme = (ROOT / "README.md").read_text()

    # At the foot of every page, those of the guide in the app too
    assert NOTICE in site["project"]["copyright"]
    assert _lines(site["project"]["copyright"]) == [FRONT]
    assert NOTICE in readme and f"[Data provided by Discogs.]({FRONT})" in readme
