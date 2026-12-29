"""Which years a picture names."""


def year_step(qty_years: int, most: int) -> int:
    """How far apart the years are that a picture names, such as 10 for 1970, 1980 and 1990.

    Args:
        qty_years (int): How many years the picture has.
        most (int): How many of them there is room to name.

    Returns:
        int: The step: a year is named when it can be divided by it.
    """
    return next(step for step in (1, 2, 5, 10, 20, 50, 100, 1000) if qty_years / step <= most)
