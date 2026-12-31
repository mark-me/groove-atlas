"""Texts as they are compared: a title or a name that is written in more than one way is the same."""

import polars as pl


def fold(texts: pl.Series) -> pl.Series:
    """Texts as they are compared: without capitals, accents and signs, as nobody types those on a phone."""
    letters = texts.fill_null("").str.to_lowercase().str.normalize("NFKD").str.replace_all(r"\p{M}", "")
    # "J.J." is "jj" and "Don't" is "dont", while "AC/DC" is two words
    words = letters.str.replace_all(r"[.'’‘`´]", "").str.replace_all("&", " and ", literal=True)
    words = words.str.replace_all(r"[^\p{L}\p{N}]+", " ").str.strip_chars()
    # A name can be only signs, such as "!!!"
    return words.zip_with(words != "", letters.str.strip_chars())


def folded(texts: list) -> dict:
    """The same for a list: by each text what it is compared as. One at a time would take much longer."""
    texts = list(dict.fromkeys(texts))
    return dict(zip(texts, fold(pl.Series(texts, dtype=pl.String)), strict=True))
