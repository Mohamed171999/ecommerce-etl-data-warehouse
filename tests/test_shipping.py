"""Shipping orders, the webhook and the worker."""

import json
from datetime import date, timezone

import pytest

from extract import run, shipping
from store.generate import build_store, iso
from webhook import app as webhook_app
from webhook import worker

EVENT = json.dumps({"orderId": "100001", "status": "delivered"}).encode()


@pytest.fixture(scope="module")
def store():
    return build_store()


@pytest.fixture
def webhook(database, test_database):
    return webhook_app.create_app(test_database)


def send(client, body=EVENT, signature=None):
    headers = {"X-Signature": signature or webhook_app.sign(body)}
    return client.post("/webhook/shipping", data=body, headers=headers, content_type="application/json")


def one(database, query, *values):
    return database.execute(query, values).fetchone()[0]


def waiting(database):
    return one(database, "SELECT COUNT(*) FROM raw_shipping.history_pending WHERE processed_at IS NULL")


def expected_events(store, moment, last_day="9999"):
    """The events of each order up to a moment, straight from the generated store."""
    result = {}
    for order in store["shipping_orders"]:
        past = {(status, iso(at)) for status, at in store["events"][order["orderId"]] if iso(at) <= moment}
        if past and order["orderDate"][:10] <= last_day:
            result[order["orderId"]] = past
    return result


def saved_events(database):
    result = {}
    for order_id, status, at in database.execute("SELECT order_id, status, status_at FROM raw_shipping.status_events"):
        result.setdefault(order_id, set()).add((status, iso(at.astimezone(timezone.utc))))
    return result


def test_shipping_has_orders_that_the_shop_does_not(database, shop, store):
    assert run.run(database, "shop") and run.run(database, "shipping")
    expected = [o for o in store["shipping_orders"] if o["orderDate"][:10] <= "2026-09-08"]
    assert one(database, "SELECT COUNT(*) FROM raw_shipping.orders") == len(expected)
    assert one(database, "SELECT COUNT(*) FROM raw_shipping.order_items") == sum(len(o["items"]) for o in expected)
    only_shipping = """SELECT COUNT(*) FROM raw_shipping.orders s
                       LEFT JOIN raw_shop.orders o ON o.order_no = s.order_id WHERE o.order_no IS NULL"""
    assert one(database, only_shipping) > 0


def test_worker_fetches_every_new_order_once(database, shop, store):
    run.run(database, "shipping")
    assert waiting(database) == one(database, "SELECT COUNT(*) FROM raw_shipping.orders")
    assert worker.process_pending(database)
    assert waiting(database) == 0
    assert saved_events(database) == expected_events(store, "2026-11-30T12:00:00Z", "2026-09-08")

    # Pulling the overlap day again does not queue its orders again.
    run.run(database, "shipping")
    assert waiting(database) == 0


def test_expired_token_is_renewed(database, shop, monkeypatch):
    monkeypatch.setattr(shipping, "_token", "an old token")
    assert len(shipping.pull_day(date(2026, 9, 1))) > 0


def test_status_changes_arrive_through_the_webhook(database, webhook, serve, connect_store, store, monkeypatch):
    client = connect_store(webhook_url=serve(webhook) + "/webhook/shipping")
    monkeypatch.setattr(run, "FIRST_DAY", date(2026, 11, 28))
    monkeypatch.setattr(run, "TODAY", date(2026, 11, 29))
    run.run(database, "shipping")
    worker.process_pending(database)
    runs = one(database, "SELECT COUNT(*) FROM monitoring.extract_runs")
    known = saved_events(database)

    answer = client.post("/demo/clock", json={"now": "2026-11-30T18:00:00Z"}).json
    assert answer["sent"] > answer["new_statuses"] > 0 and answer["not_delivered"] == 0
    assert 0 < waiting(database) <= answer["new_statuses"]  # repeated events do not repeat the order
    assert worker.process_pending(database)

    expected = expected_events(store, "2026-11-30T18:00:00Z")
    after = saved_events(database)
    assert all(after[number] == expected[number] for number in known)
    assert any(after[number] != known[number] for number in known)
    assert one(database, "SELECT COUNT(*) FROM monitoring.extract_runs") == runs  # no order was pulled again


def test_an_event_for_an_order_not_pulled_yet_is_kept(database, webhook, shop):
    assert send(webhook.test_client()).status_code == 200
    assert worker.process_pending(database)
    assert "100001" in saved_events(database)
    assert one(database, "SELECT COUNT(*) FROM raw_shipping.orders") == 0


def test_wrong_signature_is_refused(database, webhook):
    client = webhook.test_client()
    assert send(client, signature="0" * 64).status_code == 401
    assert client.post("/webhook/shipping", data=EVENT).status_code == 401
    assert waiting(database) == 0


@pytest.mark.parametrize("body", [b"{}", b"[]", b"text", b'{"orderId": 5}', b'{"orderId": ""}'])
def test_bad_body_is_refused(database, webhook, body):
    assert send(webhook.test_client(), body).status_code == 400
    assert waiting(database) == 0


def test_an_event_during_the_fetch_is_not_lost(database, webhook, shop, monkeypatch):
    client = webhook.test_client()
    send(client)
    real = shipping.pull_histories

    def fetch_while_an_event_arrives(order_ids):
        histories = real(order_ids)
        send(client)
        return histories

    monkeypatch.setattr(worker, "pull_histories", fetch_while_an_event_arrives)
    worker.process_pending(database)
    assert waiting(database) == 1


def test_failed_fetch_stays_in_the_queue(database, webhook, shop, monkeypatch, capsys):
    send(webhook.test_client())
    good = shipping.URL
    monkeypatch.setattr(shipping, "URL", "http://127.0.0.1:9/shipping")
    assert not worker.process_pending(database)
    attempts, error = database.execute("SELECT attempt_count, last_error FROM raw_shipping.history_pending").fetchone()
    assert attempts == 1 and "no answer" in error and "ALERT" in capsys.readouterr().out

    monkeypatch.setattr(shipping, "URL", good)
    assert worker.process_pending(database) and waiting(database) == 0


def test_unknown_order_stays_visible(database, webhook, shop):
    send(webhook.test_client(), json.dumps({"orderId": "does-not-exist"}).encode())
    assert not worker.process_pending(database)
    assert "does not know" in one(database, "SELECT last_error FROM raw_shipping.history_pending")
