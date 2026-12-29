"""What your records are offered for at each load, and what changed the total."""

import datetime as dt

from db_operations import DBStorage

from .value import way

# The numbers of a record at a load, which is the last one that started before they were stored. So a
# load that was stopped and went on is one load
SQL_AT_LOAD = """
    SELECT s.id_release, v.dt_loaded, s.currency, s.amt_price_lowest AS amount, s.dt_loaded AS dt_stored,
        s.qty_want, s.qty_for_sale
    FROM release_stats s ASOF INNER JOIN collection_value v ON s.dt_loaded >= v.dt_loaded
"""
# The prices of the loads that count, each with the load it is from. It is the middle one of the last
# three, as soon as there are three, so one odd seller does not count. A load without a price leaves
# the last one as it is
SQL_PRICES = f"""
    of_load AS ({SQL_AT_LOAD}),
    one_each AS (
        SELECT id_release, dt_loaded, arg_max(amount, dt_stored) AS amount FROM of_load
        WHERE amount IS NOT NULL AND currency = :currency
            AND dt_loaded IN (SELECT dt_loaded FROM collection_copies)
        GROUP BY ALL
    ),
    prices AS (
        SELECT id_release, dt_loaded, CASE WHEN row_number() OVER last_three >= 3
            THEN median(amount) OVER (last_three ROWS 2 PRECEDING) ELSE amount END AS price
        FROM one_each WINDOW last_three AS (PARTITION BY id_release ORDER BY dt_loaded)
    )
"""
# In the order of the picture
STEPS = {
    "bought": ("Bought", "what you bought"),
    "rose": ("Rose", "what rose in price"),
    "fell": ("Fell", "what fell in price"),
    "left": ("Left", "what left your collection"),
    "first": ("First price", "what was not for sale before"),
}
# In pixels. Above and below the steps there is room for their amounts
HEIGHT, EDGE = 240, 28


class Prices(DBStorage):
    """Reads the lowest price of each record at each load, for the copies you had at that moment."""

    def loads(self) -> dict:
        """The loads that can be compared: those with prices in the currency of the last one.

        Returns:
            dict: The `loads`, when each started, in the order of time; the `currency` as a code, and
                `other_currency`, how many loads had another one.
        """
        # A load makes this table, so after an update from before v0.6.0 it is not there until the next one
        if not self.table_exists("collection_copies"):
            return {"loads": [], "currency": None, "other_currency": 0}
        sql = f"""
            WITH of_load AS (SELECT * FROM ({SQL_AT_LOAD}) WHERE amount IS NOT NULL)
            SELECT c.dt_loaded, mode(o.currency) FROM (SELECT DISTINCT dt_loaded FROM collection_copies) c
            LEFT JOIN of_load o ON o.dt_loaded = c.dt_loaded GROUP BY 1 ORDER BY 1
        """
        rows = self.read_sql(sql).rows()
        currency = next((code for _, code in reversed(rows) if code), None)
        # A load in which nothing was for sale has no currency, and fits any
        loads = [at for at, code in rows if code in (None, currency)] if currency else []
        return {"loads": loads, "currency": currency, "other_currency": len(rows) - len(loads) if currency else 0}

    def changed(self, since: str | None = None) -> dict | None:
        """What changed the total of the prices in a period that ends with the last load.

        Args:
            since (str | None): One of the `periods`. Anything else is the last year when there is
                one, and otherwise since the first load.

        Returns:
            dict | None: The `periods` to choose from, which one is `chosen`, when it is `since` and
                `until`; the amounts `then` and `now`; the `steps` from one to the other, each with
                a `name`, `what` it is, the `amount` and its `size` without the sign, how many records
                (`qty`) and the `most`, the title and amount of the one that did the most; the
                `copies` that are there now, as `_copies` gives them, how many that are (`qty`) and
                how many never had a price (`without_price`); the `currency` and `other_currency` as
                in `loads`. With one load there are no `periods` or `steps`.
                None when there is no load with prices.
        """
        found = self.loads()
        loads = found["loads"]
        if not loads:
            return None
        periods = _periods(loads)
        chosen = since if since in periods else next((name for name in ("year", "first") if name in periods), None)
        start, end = periods.get(chosen, loads[-1]), loads[-1]
        copies = self._copies(found["currency"], start, end)
        steps = {name: [] for name in STEPS}
        for copy in copies:
            if not copy["is_there"]:
                # One that came and left in between changed nothing
                if copy["dt_priced"] == start:
                    steps["left"].append((copy["title"], -copy["price_first"]))
                continue
            if copy["price_first"] is None:
                continue
            if copy["dt_priced"] > start:
                steps["bought" if copy["dt_priced"] == copy["dt_first"] else "first"].append((copy["title"], copy["price_first"]))
            change = copy["price_now"] - copy["price_first"]
            if way(change) != "same":
                steps["rose" if way(change) == "up" else "fell"].append((copy["title"], change))
        there = [copy for copy in copies if copy["is_there"]]
        return found | {
            "periods": list(periods),
            "chosen": chosen,
            "since": start,
            "until": end,
            "then": sum(copy["price_first"] for copy in copies if copy["dt_priced"] == start),
            "now": sum(copy["price_now"] or 0 for copy in there),
            "steps": [
                {
                    "key": key, "name": STEPS[key][0], "what": STEPS[key][1], "qty": len(records),
                    "amount": sum(amount for _, amount in records),
                    "size": abs(sum(amount for _, amount in records)),
                    "most": max(records, key=lambda record: abs(record[1])),
                }
                for key, records in steps.items() if records
            ],
            "copies": there,
            "qty": len(there),
            "without_price": sum(copy["price_now"] is None for copy in there),
        }

    def _copies(self, currency: str, start: dt.datetime, end: dt.datetime) -> list:
        """Each copy that was there at a load in the period, with its first price in it and that of now."""
        sql = f"""
            WITH {SQL_PRICES},
            copies AS (
                SELECT c.id_instance, c.id_release, c.dt_loaded, c.date_added, p.price
                FROM collection_copies c ASOF LEFT JOIN prices p
                    ON p.id_release = c.id_release AND c.dt_loaded >= p.dt_loaded
                WHERE c.dt_loaded BETWEEN :start AND :end
                    AND c.dt_loaded NOT IN (SELECT dt_loaded FROM of_load GROUP BY 1 HAVING mode(currency) <> :currency)
            )
            SELECT c.id_instance, ANY_VALUE(c.id_release) AS id_release, ANY_VALUE(r.title) AS title,
                ANY_VALUE(TRY_CAST(LEFT(c.date_added, 10) AS DATE)) AS added, MIN(c.dt_loaded) AS dt_first,
                MIN(c.dt_loaded) FILTER (c.price IS NOT NULL) AS dt_priced,
                arg_min(c.price, c.dt_loaded) AS price_first,
                BOOL_OR(c.dt_loaded = :end) AS is_there, MAX(c.price) FILTER (c.dt_loaded = :end) AS price_now
            FROM copies c LEFT JOIN release r ON r.id_release = c.id_release
            GROUP BY c.id_instance ORDER BY c.id_instance
        """
        return self.read_sql(sql, currency=currency, start=start, end=end).to_dicts()


def _periods(loads: list) -> dict:
    """The periods that differ from each other, each with the load it starts at."""
    if len(loads) < 2:
        return {}
    periods = {"first": loads[0]}
    if len(loads) > 2:
        year_ago = loads[-1] - dt.timedelta(days=365)
        year = min(loads, key=lambda at: abs(at - year_ago))
        periods = {"last": loads[-2]} | ({"year": year} if year not in (loads[0], loads[-2]) else {}) | periods
    return periods


def stairs(changed: dict) -> dict:
    """Works out the picture: a landing for the amount then, the steps, and a landing for now.

    Args:
        changed (dict): What `Prices.changed` gives.

    Returns:
        dict: The `height`, and the `steps`, each with how far its `bottom` is from below, its
            `height`, and the `level` it ends at, in pixels.
    """
    levels = [changed["then"]]
    for step in changed["steps"]:
        levels.append(levels[-1] + step["amount"])
    # The highest and lowest level reach the edges, however small the change is next to the total
    low, high = min(levels), max(levels)
    if high - low < 0.01:
        # Halfway, as there is no step to speak of
        low, high = low - 1, high + 1

    def up(amount: float) -> float:
        return round(EDGE + (amount - low) / (high - low) * (HEIGHT - 2 * EDGE), 1)

    return {
        "height": HEIGHT,
        "then": up(levels[0]),
        "now": up(levels[-1]),
        "steps": [
            step | {"bottom": up(min(a, b)), "height": round(abs(up(b) - up(a)), 1), "level": up(b)}
            for step, a, b in zip(changed["steps"], levels, levels[1:], strict=False)
        ],
    }
