"""Shop, shipping, web analytics and ads APIs for the synthetic store.

They misbehave on purpose, the way real ones do:
- the shop API answers 429 (too many requests) to every 7th call;
- the shipping token expires after one minute, then calls answer 401;
- the daily reports of the current day are not complete until the day ends;
- /demo/fail-day makes one day fail until it is cleared.

When the store's clock moves, every new status is sent to the webhook.
Some events are sent twice and they arrive in no particular order.
"""

import csv
import hashlib
import hmac
import io
import json
import os
import random
import secrets
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import requests
from flask import Flask, Response, abort, jsonify, request

from store.generate import build_store, iso
from store.marketing import RIYADH

# Demo values for a server that runs only on this computer.
SHOP_TOKEN = os.getenv("SHOP_TOKEN", "demo-shop-token")
SHIPPING_REFRESH_TOKEN = os.getenv("SHIPPING_REFRESH_TOKEN", "demo-refresh-token")
ANALYTICS_TOKEN = os.getenv("ANALYTICS_TOKEN", "demo-analytics-token")
ADS_TOKEN = os.getenv("ADS_TOKEN", "demo-ads-token")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "demo-webhook-secret")


def read_date(value, name):
    try:
        moment = datetime.fromisoformat((value or "").replace("Z", "+00:00"))
    except ValueError:
        abort(400, f"{name} must be a date such as 2026-11-29 or 2026-11-29T00:00:00Z")
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


def read_number(name, default, low, high):
    try:
        number = int(request.args.get(name, default))
    except ValueError:
        abort(400, f"{name} must be a whole number")
    if not low <= number <= high:
        abort(400, f"{name} must be between {low} and {high}")
    return number


def send_event(webhook_url, event):
    """Send one event, up to three times. Return True if the webhook saved it."""
    body = json.dumps(event).encode()
    signature = hmac.new(WEBHOOK_SECRET.encode(), body, hashlib.sha256).hexdigest()
    headers = {"Content-Type": "application/json", "X-Signature": signature}
    for _ in range(3):
        try:
            if requests.post(webhook_url, data=body, headers=headers, timeout=10).status_code == 200:
                return True
        except requests.RequestException:
            pass
    return False


def create_app(token_seconds=60, busy_every=7, webhook_url=None):
    app = Flask(__name__)
    app.json.ensure_ascii = False
    app.json.sort_keys = False
    store = build_store()
    state = {
        "now": datetime(2026, 11, 30, 12, tzinfo=timezone.utc),  # the store's clock
        "calls": 0,
        "fail_day": None,
        "tokens": {},
    }

    @app.errorhandler(400)
    @app.errorhandler(401)
    @app.errorhandler(429)
    @app.errorhandler(500)
    def as_json(error):
        return jsonify(error=error.description), error.code

    def bearer():
        return request.headers.get("Authorization", "").removeprefix("Bearer ")

    def happened(order_no):
        return [(status, at) for status, at in store["events"][order_no] if at <= state["now"]]

    @app.get("/shop/orders")
    def shop_orders():
        """Orders with creationDateFrom <= creationDate < creationDateTo."""
        if bearer() != SHOP_TOKEN:
            abort(401, "wrong or missing token")
        state["calls"] += 1
        if busy_every and state["calls"] % busy_every == 0:
            abort(429, "too many requests, try again")

        start = read_date(request.args.get("creationDateFrom"), "creationDateFrom")
        end = min(read_date(request.args.get("creationDateTo"), "creationDateTo"), state["now"])
        limit = read_number("limit", 50, 1, 200)
        offset = read_number("offset", 0, 0, 10**9)
        failing = state["fail_day"]
        if failing and iso(start)[:10] <= failing and f"{failing}T00:00:00Z" < iso(end):
            abort(500, "the shop is not available")

        found = [o for o in store["shop_orders"] if iso(start) <= o["creationDate"] < iso(end)]
        return jsonify(limit=limit, offset=offset, total=len(found), data=found[offset:offset + limit])

    @app.post("/shipping/refreshToken")
    def refresh_token():
        body = request.get_json(silent=True) or {}
        if body.get("refresh_token") != SHIPPING_REFRESH_TOKEN:
            abort(401, "wrong refresh token")
        token = secrets.token_hex(16)
        state["tokens"][token] = time.time() + token_seconds
        return jsonify(access_token=token, expires_in=token_seconds)

    def check_shipping_token():
        if state["tokens"].get(bearer(), 0) <= time.time():
            abort(401, "token expired or missing")

    @app.get("/shipping/orders")
    def shipping_orders():
        """Orders from minDate to maxDate, both days included. The last page is short or empty."""
        check_shipping_token()
        start = iso(read_date(request.args.get("minDate"), "minDate"))[:10]
        end = iso(read_date(request.args.get("maxDate"), "maxDate"))[:10]
        page = read_number("page", 1, 1, 10**9)
        per_page = read_number("perPage", 100, 1, 100)

        found = [o for o in store["shipping_orders"]
                 if start <= o["orderDate"][:10] <= end and happened(o["orderId"])]
        rows = found[(page - 1) * per_page:page * per_page]
        return jsonify(orders=[{**o, "status": happened(o["orderId"])[-1][0]} for o in rows])

    @app.post("/shipping/orderHistory")
    def order_history():
        """Every status event so far, for up to 100 orders."""
        check_shipping_token()
        order_ids = (request.get_json(silent=True) or {}).get("orderIds")
        if not isinstance(order_ids, list) or not 1 <= len(order_ids) <= 100:
            abort(400, "orderIds must be a list of 1 to 100 order numbers")
        return jsonify(orders=[
            {"orderId": number, "shipmentId": f"S{number}",
             "history": [{"status": status, "date": iso(at)} for status, at in happened(number)]}
            for number in map(str, order_ids) if number in store["events"]
        ])

    def finished(day):
        """The part of the day in Riyadh that has passed, from 0 to 1."""
        return max(0, min((state["now"] + RIYADH - day).total_seconds() / 86400, 1))

    def analytics_page(find):
        """One page of a daily analytics report."""
        if bearer() != ANALYTICS_TOKEN:
            abort(401, "wrong or missing token")
        day = read_date(request.args.get("date"), "date")
        limit = read_number("limit", 100, 1, 100)
        offset = read_number("offset", 0, 0, 10**9)
        found = find(day, iso(day)[:10])
        return jsonify(total=len(found), rows=found[offset:offset + limit])

    def so_far(report, day, date):
        """The rows of one day. The counts of the current day are not complete."""
        part = finished(day)
        return [{key: round(value * part) if isinstance(value, int) else value for key, value in row.items()}
                for row in store[report] if row["date"] == date and part > 0]

    @app.get("/analytics/funnel")
    def web_funnel():
        """Visits that reached each step on one day, by device."""
        return analytics_page(lambda day, date: so_far("web_funnel", day, date))

    @app.get("/analytics/items")
    def web_items():
        """Product views and additions to the cart on one day."""
        return analytics_page(lambda day, date: so_far("web_items", day, date))

    @app.get("/analytics/transactions")
    def web_transactions():
        """Purchases of one day in Riyadh, as web analytics saw them."""
        return analytics_page(lambda day, date: [
            {key: value for key, value in row.items() if key != "at"}
            for row in store["web_transactions"] if row["date"] == date and row["at"] < state["now"]])

    @app.get("/ads/report")
    def ads_report():
        """A CSV file with one row for each campaign on one day."""
        if bearer() != ADS_TOKEN:
            abort(401, "wrong or missing token")
        day = read_date(request.args.get("date"), "date")
        part = finished(day)
        text = io.StringIO()
        writer = csv.DictWriter(text, list(store["ad_reports"][0]), lineterminator="\n")
        writer.writeheader()
        for row in store["ad_reports"]:
            if row["date"] == iso(day)[:10] and part > 0:
                writer.writerow({**row, "spend": round(row["spend"] * part, 2),
                                 "purchase_value": round(row["purchase_value"] * part, 2),
                                 "impressions": round(row["impressions"] * part),
                                 "clicks": round(row["clicks"] * part)})
        return Response(text.getvalue(), mimetype="text/csv")

    @app.post("/demo/fail-day")
    def fail_day():
        """{"day": "2026-11-05"} makes that day fail. {"day": null} clears it."""
        day = (request.get_json(silent=True) or {}).get("day")
        state["fail_day"] = iso(read_date(day, "day"))[:10] if day else None
        return jsonify(fail_day=state["fail_day"])

    @app.post("/demo/clock")
    def clock():
        """{"now": "2026-12-01T12:00:00Z"} moves the store's clock and sends the new statuses."""
        before = state["now"]
        state["now"] = read_date((request.get_json(silent=True) or {}).get("now"), "now")
        events = [{"orderId": number, "status": status, "date": iso(at)}
                  for number, history in store["events"].items()
                  for status, at in history if before < at <= state["now"]]
        if not webhook_url:
            return jsonify(now=iso(state["now"]), new_statuses=len(events), sent=0, not_delivered=0)

        rng = random.Random(7)
        outgoing = events + [event for event in events if rng.random() < 0.10]
        rng.shuffle(outgoing)
        with ThreadPoolExecutor(8) as pool:
            delivered = sum(pool.map(lambda event: send_event(webhook_url, event), outgoing))
        return jsonify(now=iso(state["now"]), new_statuses=len(events), sent=len(outgoing),
                       not_delivered=len(outgoing) - delivered)

    return app


if __name__ == "__main__":
    url = os.getenv("WEBHOOK_URL", "http://127.0.0.1:8001/webhook/shipping")
    create_app(webhook_url=url).run(host="127.0.0.1", port=int(os.getenv("STORE_PORT", "8000")))
