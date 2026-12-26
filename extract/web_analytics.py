"""Read the three web analytics reports, one day at a time: purchases, funnel and products."""

import os

from extract.calls import CallError, call
from extract.save_days import replace_days

STORE = os.getenv("ANALYTICS_URL", "http://127.0.0.1:8000")
HEADERS = {"Authorization": f"Bearer {os.getenv('ANALYTICS_TOKEN', 'demo-analytics-token')}"}
PAGE_SIZE = 100


def pull_day(report, day):
    """report is transactions, funnel or items."""
    rows = []
    while True:
        page = call("GET", f"{STORE}/analytics/{report}", headers=HEADERS,
                    params={"date": day.isoformat(), "limit": PAGE_SIZE, "offset": len(rows)})
        rows += page["rows"]
        if len(rows) >= page["total"]:
            return rows
        if not page["rows"]:
            raise CallError(f"analytics sent {len(rows)} of {page['total']} rows")


def save_transactions(connection, rows):
    replace_days(connection, "raw_web.transactions", """
        INSERT INTO raw_web.transactions VALUES (
            %(date)s, %(transactionId)s, %(deviceCategory)s, %(sessionSource)s, %(sessionMedium)s,
            %(sessionCampaignName)s, %(purchaseRevenue)s, %(currencyCode)s)""", rows)


def save_funnel(connection, rows):
    replace_days(connection, "raw_web.funnel", """
        INSERT INTO raw_web.funnel VALUES (%(date)s, %(deviceCategory)s, %(eventName)s, %(sessions)s)""", rows)


def save_items(connection, rows):
    replace_days(connection, "raw_web.items", """
        INSERT INTO raw_web.items VALUES (%(date)s, %(itemId)s, %(itemsViewed)s, %(itemsAddedToCart)s)""", rows)
