"""The currency in which Discogs gives the price of a record."""

# Those that Discogs accepts, tried in December 2026. It refuses the question for any other, for
# each record again
CURRENCIES = (
    "AUD", "BRL", "CAD", "CHF", "DKK", "EUR", "GBP", "JPY", "MXN", "NZD", "SEK", "USD", "ZAR",
)


def chosen_currency(setting: str | None) -> str | None:
    """Reads the currency that the owner has chosen.

    Args:
        setting (str | None): The setting, a code such as `EUR`.

    Returns:
        str | None: The code, or None without a setting: that of the account at Discogs counts.

    Raises:
        ValueError: If Discogs does not have it.
    """
    code = (setting or "").strip().upper()
    if not code:
        return None
    if code not in CURRENCIES:
        raise ValueError(f"'{setting}' is not one of {', '.join(CURRENCIES)}")
    return code
