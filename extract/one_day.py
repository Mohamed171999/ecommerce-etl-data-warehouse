"""Pull every shop order created on one day.

python -m extract.one_day 2026-11-29
"""

import os
import sys
from datetime import date, timedelta

from extract.calls import CallError, call

URL = os.getenv("SHOP_URL", "http://127.0.0.1:8000") + "/shop/orders"
HEADERS = {"Authorization": f"Bearer {os.getenv('SHOP_TOKEN', 'demo-shop-token')}"}
PAGE_SIZE = 50


def pull_day(day):
    orders = []
    while True:
        page = call("GET", URL, headers=HEADERS, params={
            "creationDateFrom": day.isoformat(),
            "creationDateTo": (day + timedelta(days=1)).isoformat(),
            "limit": PAGE_SIZE,
            "offset": len(orders),
        })
        orders += page["data"]
        print(f"  got {len(page['data'])} orders, {len(orders)} of {page['total']}")
        if len(orders) >= page["total"]:
            return orders
        if not page["data"]:
            raise CallError(f"the shop sent {len(orders)} of {page['total']} orders")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Give one day, for example: python -m extract.one_day 2026-11-29")
    day = date.fromisoformat(sys.argv[1])
    print(f"Pulling {day}")
    try:
        found = pull_day(day)
    except CallError as error:
        raise SystemExit(f"FAILED {day}: {error}")
    print(f"Done: {len(found)} orders, {len({o['orderNo'] for o in found})} different order numbers")
