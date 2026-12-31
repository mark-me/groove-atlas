"""The albums that the owner looks for in a shop, in shopping.yml next to the database."""

from app_explorer.choices import AlbumChoices, ChoicesError

REMARK = (
    "# The albums that you chose Look for it for, the last one at the end. Take a line out to look for one no longer.\n"
    "# What counts is the type and the id at Discogs; the title and the artist are for who reads this.\n"
)


class ShoppingError(ChoicesError):
    """The file cannot be used. The text says why."""


_file = AlbumChoices("shopping.yml", REMARK, ShoppingError)

# Each with a `type`, an `id`, a `title` and who it is `by`, the last one at the end. ShoppingError says what is wrong
load_shopping = _file.load
# The type and the id of each, and nothing when the file cannot be used
shopping_keys = _file.keys
look_for_album = _file.add
found_album = _file.take_out
