"""Read ad spend, one CSV report for each day."""

import csv
import io
import os

from extract.calls import call
from extract.save_days import replace_days

STORE = os.getenv("ADS_URL", "http://127.0.0.1:8000")
HEADERS = {"Authorization": f"Bearer {os.getenv('ADS_TOKEN', 'demo-ads-token')}"}


def pull_day(day):
    text = call("GET", f"{STORE}/ads/report", headers=HEADERS, params={"date": day.isoformat()},
                read=lambda response: response.text)
    return list(csv.DictReader(io.StringIO(text)))


def save(connection, rows):
    replace_days(connection, "raw_ads.daily_spend", """
        INSERT INTO raw_ads.daily_spend VALUES (
            %(date)s, %(platform)s, %(campaign)s, %(currency)s, %(spend)s, %(impressions)s, %(clicks)s,
            %(purchase_value)s)""", rows)
