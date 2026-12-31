"""Tests for the screenshots in the user guide. The script that makes them needs a browser, so it is run by hand."""

import ast
import re
from pathlib import Path

SITE = Path(__file__).parent.parent / "docs-site"
SCREENS = SITE / "docs" / "images" / "screens"
SCRIPT = ast.parse((SITE / "screenshots.py").read_text())


def _value(name: str) -> ast.expr:
    """What the script sets a name to. Read, not run: it needs packages that the tests do not have."""
    return next(
        node.value for node in SCRIPT.body if isinstance(node, ast.Assign) and ast.unparse(node.targets[0]) == name
    )


def test_every_screen_is_made_by_the_script_kept_and_shown():
    made = set(ast.literal_eval(_value("SCREENS")))
    kept = {file.stem for file in SCREENS.iterdir()}
    pages = "".join(page.read_text() for page in (SITE / "docs" / "user").glob("*.md"))
    shown = re.findall(r"!\[[^\]]+\]\(\.\./images/screens/([a-z-]+)\.webp\)\{ \.screenshot loading=lazy \}", pages)

    assert made == kept == set(shown)
    assert len(shown) == len(set(shown)) == pages.count("images/screens/")


def test_the_screenshots_are_small_enough_for_the_image():
    limit = eval(compile(ast.Expression(_value("MAX_TOTAL")), "screenshots.py", "eval"))

    assert sum(file.stat().st_size for file in SCREENS.iterdir()) <= limit


def test_no_screen_with_prices_or_settings_is_of_a_real_collection():
    own = ast.literal_eval(_value("OWN"))
    screens = ast.literal_eval(_value("SCREENS"))

    assert set(own) < set(screens)
    private = [name for name, (address, _) in screens.items() if address.startswith(("/figures/", "/config")) and not address.startswith("/figures/year/")]
    assert private and not set(private) & set(own)
