"""Tests for the ? at a part of a page, which opens what the user guide says about that part."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
USER = ROOT / "docs-site" / "docs" / "user"
TEMPLATES = ROOT / "src" / "app_explorer" / "templates"
# More than this does not read well in a panel
MOST_WORDS = 150


@pytest.fixture
def navigation(app_dir):
    """The places in the guide, which need the app to be there."""
    from app_explorer import navigation

    return navigation


def text_of(address: str) -> str | None:
    """What the panel shows: of a heading the text up to the next, of a point in a list that point."""
    page, place = re.fullmatch(r"([\w-]+)/#([\w-]+)", address).groups()
    text = (USER / f"{page}.md").read_text()
    heading = re.search(rf"^#+ [^\n]*\{{#{place}\}}$(.*?)(?=^#+ |\Z)", text, re.MULTILINE | re.DOTALL)
    point = re.search(rf"^- (\*\*[^*\n]+\*\*\{{ #{place} \}}.*?)(?=^\S|\Z)", text, re.MULTILINE | re.DOTALL)
    found = heading or point
    return found and found[1]


def words(text: str) -> int:
    """How many words are read: without the pictures, the addresses and the lines of a table."""
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)(\{[^}]*\})?", "", text)
    text = re.sub(r"\]\([^)]*\)|\{ #[\w-]+ \}|^\|[ |:-]+$", "", text, flags=re.MULTILINE)
    return len([word for word in text.split() if re.search(r"\w", word)])


def test_each_part_has_a_short_text_in_the_guide(navigation):
    texts = {part: text_of(address) for part, (_, address) in navigation.HELP.items()}

    assert [part for part, text in texts.items() if not text] == []
    assert {part: words(text) for part, text in texts.items() if not 10 <= words(text) <= MOST_WORDS} == {}


def test_each_part_is_on_a_page(navigation):
    used = re.findall(r"what\(([^)]*)\)", "".join(path.read_text() for path in TEMPLATES.rglob("*.html") if path.name != "macro_help.html"))

    assert {part for call in used for part in re.findall(r"'([\w-]+)'", call)} - {"pressing"} == set(navigation.HELP)


def test_a_question_mark_is_a_link_to_the_guide(load, client):
    load(11, 12, 14)

    page = client.get("/collection_item/12").text

    # Without the script it opens the guide there, in the tab of Help
    assert (
        '<a class="what" href="/help/user/collection/#who-plays" target="groove-atlas-help"'
        ' aria-label="Help about Who plays on it" data-help="Who plays on it">?</a>'
    ) in page
    assert page.count('id="help-panel"') == 1


@pytest.mark.parametrize(("address", "part"), [
    ("/artists", "collection/#tuner"), ("/collection_items", "collection/#tuner"), ("/artist/1", "collection/#work"),
    ("/figures", "figures/#music-from"), ("/figures?years=pressings", "figures/#pressed"), ("/figures", "figures/#added"),
])
def test_a_page_explains_its_parts(load, client, address, part):
    load(11, 12, 14)

    assert f'href="/help/user/{part}"' in client.get(address).text
