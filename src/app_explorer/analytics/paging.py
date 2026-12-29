"""How a long list is divided into pages, or grows in steps."""

# So many artists or records at a time, so a large collection opens as fast as a small one
QTY_PER_STEP = 24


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


def in_steps(items: list, qty: int) -> tuple[list, int | None]:
    """Takes the first of a list that grows in steps.

    Args:
        items (list): All of the list.
        qty (int): How many to show. Rounded up to a whole number of steps, one at least.

    Returns:
        tuple[list, int | None]: What to show, and how many to show next: None when all are shown.
    """
    qty = max(1, -(-qty // QTY_PER_STEP)) * QTY_PER_STEP
    return items[:qty], qty + QTY_PER_STEP if len(items) > qty else None


def last_step(shown: list) -> list:
    """What the last step added to a list, as `in_steps` gives it."""
    return shown[(len(shown) - 1) // QTY_PER_STEP * QTY_PER_STEP :]
