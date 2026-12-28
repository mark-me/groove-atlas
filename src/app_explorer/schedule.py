"""When a load starts by itself."""

import datetime as dt

DAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")


def next_load(moment: str | None, now: dt.datetime) -> dt.datetime | None:
    """Gives the first time after now that a load starts by itself.

    Args:
        moment (str | None): The setting: a day of the week and a time, such as `sunday 03:00`.
        now (dt.datetime): The time on the clock of the owner.

    Returns:
        dt.datetime | None: That time on the same clock, or None without a setting.

    Raises:
        ValueError: If the setting is something else than a day and a time.
    """
    if not moment or not moment.strip():
        return None
    try:
        day, time = moment.lower().split()
        weekday = DAYS.index(day)
        at = dt.datetime.strptime(time, "%H:%M").time()
    except ValueError:
        raise ValueError(f"'{moment}' is not a day and a time, such as 'sunday 03:00'") from None
    date = now.date() + dt.timedelta(days=(weekday - now.weekday()) % 7)
    planned = dt.datetime.combine(date, at)
    return planned if planned > now else planned + dt.timedelta(days=7)
