"""Tests for the two texts that the terms of the Discogs API ask for: the attribution and the notice."""

import tomllib
from pathlib import Path

ROOT = Path(__file__).parent.parent
NOTICE = (
    "This application uses Discogs' API but is not affiliated with, sponsored or endorsed by Discogs. "
    "'Discogs' is a trademark of Zink Media, LLC."
)


def _has_both(text: str) -> bool:
    return NOTICE in text and 'href="https://www.discogs.com/"' in text and "Data provided by Discogs.</a>" in text


def test_every_page_of_the_collection_has_both(load, client):
    load(12)

    for address in ("/", "/artists", "/collection_item/12", "/artist/2", "/discover", "/connections", "/figures", "/nowhere"):
        assert _has_both(client.get(address).text.partition("<footer")[2]), address


def test_the_page_to_log_in_has_both(settings, client):
    settings(password="sésame")

    assert _has_both(client.get("/login").text)


def test_the_documentation_and_the_readme_have_both():
    site = tomllib.loads((ROOT / "docs-site" / "zensical.toml").read_text())
    readme = (ROOT / "README.md").read_text()

    assert _has_both(site["project"]["copyright"])
    assert NOTICE in readme and "[Data provided by Discogs.](https://www.discogs.com/)" in readme
