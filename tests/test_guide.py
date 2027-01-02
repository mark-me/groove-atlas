"""Tests for the user guide: each screen has its part of it, and Help opens that."""

import re
from pathlib import Path

import pytest

USER = Path(__file__).parent.parent / "docs-site" / "docs" / "user"
# The headings of the one page there was, which links from elsewhere can still have
BEFORE = (
    "sky", "artists", "artists-page", "works", "not-in-your-collection", "around", "also-appears-on", "discover",
    "collection-items", "connections", "people", "figures", "years", "value", "rare",
)


@pytest.fixture
def navigation(app_dir):
    """The menu and the guide's places, which need the app to be there."""
    from app_explorer import navigation

    return navigation


def headings(page: str) -> list:
    return re.findall(r"^#+ .*\{#([\w-]+)\}$", (USER / f"{page}.md").read_text(), re.MULTILINE)


def test_each_screen_has_its_part_of_the_guide(navigation):
    screens = {page for part in navigation.PARTS for tab in part.tabs for page in (tab.endpoint, *tab.pages)}

    assert set(navigation.GUIDE) == screens | {"about.page", "explorer.page", "explorer.place", "settings.loading", "settings.discogs", "settings.password"}


def test_the_page_and_the_heading_are_there(navigation):
    for address in navigation.GUIDE.values():
        page, _, heading = address.partition("/")

        assert (USER / f"{page}.md").is_file(), address
        assert not heading or heading.removeprefix("#") in headings(page), address


def test_a_part_of_the_menu_has_a_page_of_the_same_name(navigation):
    for part in navigation.PARTS:
        pages = {navigation.GUIDE[tab.endpoint].partition("/")[0] for tab in part.tabs}

        # The numbers of the collection have a page of their own below it, at the address they had, and so have the galaxies and the explorer
        assert pages == {part.label.lower()} | {"Collection": {"figures"}, "Home": {"galaxies", "explorer"}}.get(part.label, set())


def test_help_opens_the_guide_at_the_screen_you_are_on(load, settings_page, client, monkeypatch):
    monkeypatch.setattr(settings_page.discogs, "check_user_tokens", lambda: True)
    load(11, 12, 14)

    for address, part in {
        "/": "home/", "/artist/1": "collection/#artists-page", "/collection_item/12": "collection/#record",
        "/person/3": "connections/#person", "/figures/value": "figures/#value", "/config": "settings/#loading",
        "/config/discogs": "settings/#discogs", "/config/password": "settings/#password",
        "/about": "exploring/#about", "/how_long": "play/#how-long", "/songs": "play/#songs", "/trip": "play/#trip", "/guess": "play/#guess",
    }.items():
        assert f'href="/help/user/{part}" target="groove-atlas-help"' in client.get(address).text


def test_a_screen_without_a_part_opens_the_guide_at_its_start(navigation):
    assert navigation.guide(None) == navigation.guide("offline") == "/help/user/"


@pytest.mark.parametrize("heading", BEFORE)
def test_a_link_to_the_one_page_of_before_leads_on(heading):
    links = re.findall(r"\((\w+)\.md(?:#([\w-]+))?\)(?:\*\*)?\{#([\w-]+)\}", (USER / "exploring.md").read_text())
    page, target = next((page, target) for page, target, id_ in links if id_ == heading)

    assert not target or target in headings(page)


@pytest.mark.parametrize(("page", "heading"), [("discover", "evening"), ("discover", "how-long"), ("discover", "songs"), ("discover", "song"), ("figures", "trip")])
def test_a_link_to_what_moved_to_play_leads_on(page, heading):
    assert re.search(rf"\]\(play\.md#{heading}\)\{{#{heading}\}}", (USER / f"{page}.md").read_text())
    assert heading in headings("play")
