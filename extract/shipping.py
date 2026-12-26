"""Read the shipping API: orders by day, and the status history of chosen orders."""

import os

from extract.calls import CallError, call

URL = os.getenv("SHIPPING_URL", "http://127.0.0.1:8000") + "/shipping"
REFRESH_TOKEN = os.getenv("SHIPPING_REFRESH_TOKEN", "demo-refresh-token")
PAGE_SIZE = 100
HISTORY_SIZE = 100  # the API accepts up to 100 orders in one call

_token = None


def shipping_call(method, path, **options):
    """Call the API. Its token expires quickly, so on 401 get a new one and call again."""
    global _token
    for renewed in (False, True):
        if _token is None:
            _token = call("POST", f"{URL}/refreshToken", json={"refresh_token": REFRESH_TOKEN})["access_token"]
        try:
            return call(method, URL + path, headers={"Authorization": f"Bearer {_token}"}, **options)
        except CallError as error:
            if error.status != 401 or renewed:
                raise
            _token = None


def pull_day(day):
    orders, page = [], 1
    while True:
        rows = shipping_call("GET", "/orders", params={
            "minDate": day.isoformat(), "maxDate": day.isoformat(),
            "page": page, "perPage": PAGE_SIZE,
        })["orders"]
        orders += rows
        print(f"  page {page}: {len(rows)} orders")
        if len(rows) < PAGE_SIZE:  # this API gives no total; a short page is the last one
            return orders
        page += 1


def pull_histories(order_ids):
    return shipping_call("POST", "/orderHistory", json={"orderIds": order_ids})["orders"]
