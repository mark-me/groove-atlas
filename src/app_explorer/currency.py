"""The currency in which Discogs gives the price of a record."""

# Those that Discogs accepts, tried in December 2026. It refuses the question for any other, for
# each record again
CURRENCIES = (
    "AUD", "BRL", "CAD", "CHF", "DKK", "EUR", "GBP", "JPY", "MXN", "NZD", "SEK", "USD", "ZAR",
)
# How Discogs writes them in an amount. A code that is not here is written as itself
SYMBOLS = {
    "AUD": "A$", "BRL": "R$", "CAD": "CA$", "EUR": "€", "GBP": "£", "JPY": "¥", "MXN": "MX$", "NZD": "NZ$", "USD": "$",
}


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


def symbol(code: str | None, otherwise: str | None = None) -> str:
    """How an amount is written in a currency, such as `€` for `EUR`.

    Args:
        code (str | None): The code. None for a price from before the app kept it.
        otherwise (str | None): How that of the account is written, which such a price is in.
    """
    return SYMBOLS.get(code, code) or otherwise or "?"


def other_than_account(setting: str | None, written: str | None) -> str | None:
    """Compares the chosen currency with that of an estimate, which is always that of the account.

    Args:
        setting (str | None): The setting, a code such as `EUR`.
        written (str | None): The currency as Discogs writes it in the estimate, such as `€`.

    Returns:
        str | None: The code that is chosen, when it is another one. None otherwise.
    """
    try:
        code = chosen_currency(setting)
    except ValueError:
        return None
    return code if code and written and written not in (code, symbol(code)) else None
