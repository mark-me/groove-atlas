"""How a long list is divided into pages."""


def divide(qty: int, qty_per_page: int, page: int) -> tuple[int, int]:
    """Finds the page to show.

    Args:
        qty (int): How many there are in the list.
        qty_per_page (int): How many go on a page.
        page (int): The page asked for, from 1.

    Returns:
        tuple[int, int]: The page, which is the nearest one when that page is not there, and how many
            pages there are: at least one.
    """
    pages = max(1, -(-qty // qty_per_page))
    return min(max(1, page), pages), pages
