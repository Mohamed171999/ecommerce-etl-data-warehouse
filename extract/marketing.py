"""Read web analytics reports and ad spend, one day at a time.

These sources correct recent days, so a day that is pulled again replaces what was saved.
"""

import csv
import io
import os

from extract.calls import CallError, call

STORE = os.getenv("MARKETING_URL", "http://127.0.0.1:8000")
WEB_HEADERS = {"Authorization": f"Bearer {os.getenv('ANALYTICS_TOKEN', 'demo-analytics-token')}"}
ADS_HEADERS = {"Authorization": f"Bearer {os.getenv('ADS_TOKEN', 'demo-ads-token')}"}
PAGE_SIZE = 100


def pull_web_day(report, day):
    """report is transactions, funnel or items."""
    rows = []
    while True:
        page = call("GET", f"{STORE}/analytics/{report}", headers=WEB_HEADERS,
                    params={"date": day.isoformat(), "limit": PAGE_SIZE, "offset": len(rows)})
        rows += page["rows"]
        if len(rows) >= page["total"]:
            return rows
        if not page["rows"]:
            raise CallError(f"analytics sent {len(rows)} of {page['total']} rows")


def pull_ads_day(day):
    text = call("GET", f"{STORE}/ads/report", headers=ADS_HEADERS, params={"date": day.isoformat()},
                read=lambda response: response.text)
    return list(csv.DictReader(io.StringIO(text)))


def replace_days(connection, table, insert, rows):
    with connection.transaction(), connection.cursor() as cursor:
        cursor.execute(f"DELETE FROM {table} WHERE date = ANY(%s::date[])", (list({row["date"] for row in rows}),))
        cursor.executemany(insert, rows)


def save_web(connection, rows):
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


def save_ads(connection, rows):
    replace_days(connection, "raw_ads.daily_spend", """
        INSERT INTO raw_ads.daily_spend VALUES (
            %(date)s, %(platform)s, %(campaign)s, %(currency)s, %(spend)s, %(impressions)s, %(clicks)s,
            %(purchase_value)s)""", rows)
