"""Pull orders, web analytics and ad spend into the raw layer, one day at a time, oldest first.

python -m extract.run shop                                          normal run
python -m extract.run shipping
python -m extract.run web
python -m extract.run funnel
python -m extract.run items
python -m extract.run ads
python -m extract.run shop --from 2026-11-05 --to 2026-11-05        forced update
"""

import argparse
import os
from datetime import date, timedelta
from functools import partial
from pathlib import Path

import psycopg

from extract import ads, one_day, save_orders, save_shipping, shipping, web_analytics
from extract.alert import send_alert

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://store:store@127.0.0.1:5440/store")
SQL = Path(__file__).parent.parent / "sql"

FIRST_DAY = date(2026, 9, 1)  # the store's first order
# The synthetic store's clock starts here. A real store would use date.today().
TODAY = date.fromisoformat(os.getenv("PIPELINE_TODAY", "2026-11-30"))

# For each source: the table and day that show how far raw goes, how to pull a day, how to save it.
SOURCES = {
    "shop": ("raw_shop.orders", "creation_date AT TIME ZONE 'UTC'", one_day.pull_day, save_orders.save_orders),
    "shipping": ("raw_shipping.orders", "order_date AT TIME ZONE 'UTC'", shipping.pull_day, save_shipping.save_orders),
    "web": ("raw_web.transactions", "date", partial(web_analytics.pull_day, "transactions"), web_analytics.save_transactions),
    "funnel": ("raw_web.funnel", "date", partial(web_analytics.pull_day, "funnel"), web_analytics.save_funnel),
    "items": ("raw_web.items", "date", partial(web_analytics.pull_day, "items"), web_analytics.save_items),
    "ads": ("raw_ads.daily_spend", "date", ads.pull_day, ads.save),
}


def create_tables(connection):
    for file in sorted(SQL.glob("*.sql")):
        connection.execute(file.read_text(encoding="utf-8"))


def latest_day(connection, source):
    """The newest day in raw, or None when raw is empty."""
    table, day, _, _ = SOURCES[source]
    query = f"SELECT MAX({day})::date FROM {table}"
    return connection.execute(query).fetchone()[0]


def choose_days(latest, forced_from=None, forced_to=None):
    """Return the first and last day to pull."""
    if forced_from is None:
        first = max(FIRST_DAY, latest - timedelta(days=1)) if latest else FIRST_DAY
        return first, TODAY

    # The next normal run starts from the newest order. Jumping ahead would hide the days between.
    next_day = latest + timedelta(days=1) if latest else FIRST_DAY
    if forced_from > next_day:
        raise ValueError(f"days before {forced_from} are still missing, start from {next_day} or earlier")
    if forced_to < forced_from:
        raise ValueError("--to is before --from")
    return forced_from, forced_to


def run(connection, source, forced_from=None, forced_to=None):
    """Return True if every day was saved. Stop at the first day that fails."""
    _, _, pull_day, save = SOURCES[source]
    create_tables(connection)
    first, last = choose_days(latest_day(connection, source), forced_from, forced_to)
    run_id = connection.execute(
        "INSERT INTO monitoring.extract_runs (job, first_day, last_day) VALUES (%s, %s, %s) RETURNING run_id",
        (source, first, last),
    ).fetchone()[0]

    saved, error, day = 0, None, first
    while day <= last:
        print(f"Pulling {source} {day}")
        try:
            rows = pull_day(day)
            save(connection, rows)
        except (RuntimeError, psycopg.Error) as problem:
            error = f"{day}: {problem}"
            break
        saved += len(rows)
        day += timedelta(days=1)

    connection.execute(
        "UPDATE monitoring.extract_runs SET status = %s, rows_saved = %s, error = %s, finished_at = now() WHERE run_id = %s",
        ("failed" if error else "success", saved, error, run_id),
    )
    if error:
        send_alert(f"{source} stopped at {error}")
        return False
    print(f"Done: {source}, {first} to {last}, {saved} rows saved")
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Pull a source into the raw layer")
    parser.add_argument("source", choices=SOURCES)
    parser.add_argument("--from", dest="first", type=date.fromisoformat, help="first day of a forced update")
    parser.add_argument("--to", dest="last", type=date.fromisoformat, help="last day of a forced update")
    options = parser.parse_args()
    if (options.first is None) != (options.last is None):
        parser.error("a forced update needs both --from and --to")
    with psycopg.connect(DATABASE_URL, autocommit=True) as database:
        try:
            succeeded = run(database, options.source, options.first, options.last)
        except ValueError as problem:
            parser.error(str(problem))
    raise SystemExit(0 if succeeded else 1)
