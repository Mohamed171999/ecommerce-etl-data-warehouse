import pytest

from store.api import SHIPPING_REFRESH_TOKEN, SHOP_TOKEN, create_app
from store.generate import build_store

SHOP = {"Authorization": f"Bearer {SHOP_TOKEN}"}
DAY = {"creationDateFrom": "2026-11-05", "creationDateTo": "2026-11-06"}


@pytest.fixture(scope="module")
def store():
    return build_store()


@pytest.fixture
def client():
    return create_app(busy_every=0).test_client()


def shipping_headers(client):
    answer = client.post("/shipping/refreshToken", json={"refresh_token": SHIPPING_REFRESH_TOKEN})
    return {"Authorization": f"Bearer {answer.json['access_token']}"}


def test_same_seed_gives_the_same_store(store):
    assert build_store() == store


def test_order_totals_add_up(store):
    for order in store["shop_orders"]:
        lines = sum(item["priceAfterDiscount"] for item in order["productItems"])
        assert order["productSubTotal"] == pytest.approx(lines)
        assert order["orderTotal"] == pytest.approx(lines + order["shippingTotal"])


def test_store_contains_the_problems_the_pipeline_must_handle(store):
    shop = {order["orderNo"] for order in store["shop_orders"]}
    shipping = {order["orderId"] for order in store["shipping_orders"]}
    items = [item for order in store["shop_orders"] for item in order["productItems"]]
    assert shop < shipping
    assert any(len(item["priceAdjustments"]) == 2 for item in items)
    assert any(item["gift"] for item in items)
    assert any([status for status, _ in events].count("delivery_failed") == 2
               for events in store["events"].values())
    assert all(events == sorted(events, key=lambda e: e[1]) for events in store["events"].values())


def test_misleading_events_are_in_the_store_and_change_nothing_else(store):
    clean = build_store(misleading_events=False)
    assert store["shipping_orders"] == clean["shipping_orders"] and store["shop_orders"] == clean["shop_orders"]
    added = [(event, dict(clean["events"][number]).get("delivered"))
             for number, events in store["events"].items() for event in events if event not in clean["events"][number]]
    assert {status for (status, _), _ in added} == {"information_update", "out_for_delivery"}
    late = [(at, delivered) for (status, at), delivered in added if status == "out_for_delivery"]
    assert any(at == delivered for at, delivered in late) and any(at > delivered for at, delivered in late)


def test_shop_pages_return_every_order_of_the_day_once(client, store):
    numbers, offset = [], 0
    while True:
        page = client.get("/shop/orders", headers=SHOP, query_string={**DAY, "offset": offset}).json
        numbers += [order["orderNo"] for order in page["data"]]
        offset += page["limit"]
        if offset >= page["total"]:
            break
    expected = [o["orderNo"] for o in store["shop_orders"] if o["creationDate"].startswith("2026-11-05")]
    assert numbers == expected and len(numbers) == page["total"]


def test_shop_is_busy_every_seventh_call():
    client = create_app(busy_every=7).test_client()
    codes = [client.get("/shop/orders", headers=SHOP, query_string=DAY).status_code for _ in range(8)]
    assert codes == [200] * 6 + [429, 200]


def test_only_the_failing_day_fails(client):
    client.post("/demo/fail-day", json={"day": "2026-11-05"})

    def code(start, end):
        dates = {"creationDateFrom": start, "creationDateTo": end}
        return client.get("/shop/orders", headers=SHOP, query_string=dates).status_code

    assert code("2026-11-04", "2026-11-05") == 200
    assert code("2026-11-05", "2026-11-06") == 500
    assert code("2026-11-06", "2026-11-07") == 200
    client.post("/demo/fail-day", json={"day": None})
    assert code("2026-11-05", "2026-11-06") == 200


def test_shipping_token_expires():
    client = create_app(token_seconds=0).test_client()
    dates = {"minDate": "2026-11-05", "maxDate": "2026-11-05"}
    answer = client.get("/shipping/orders", headers=shipping_headers(client), query_string=dates)
    assert answer.status_code == 401


def test_nothing_from_the_future_is_shown_until_the_clock_moves(client):
    late = {"creationDateFrom": "2026-11-30", "creationDateTo": "2026-12-08"}
    before = client.get("/shop/orders", headers=SHOP, query_string=late).json["total"]
    client.post("/demo/clock", json={"now": "2026-12-08T00:00:00Z"})
    after = client.get("/shop/orders", headers=SHOP, query_string=late).json["total"]
    assert 0 < before < after


def test_status_changes_when_the_clock_moves(client):
    headers = shipping_headers(client)
    day = {"minDate": "2026-11-29", "maxDate": "2026-11-29"}

    def statuses():
        orders = client.get("/shipping/orders", headers=headers, query_string=day).json["orders"]
        return {order["orderId"]: order["status"] for order in orders}

    before = statuses()
    client.post("/demo/clock", json={"now": "2026-12-08T00:00:00Z"})
    after = statuses()
    assert before.keys() == after.keys() and before != after
    number = next(iter(after))
    answer = client.post("/shipping/orderHistory", headers=headers, json={"orderIds": [number]})
    assert answer.json["orders"][0]["history"][-1]["status"] == after[number]


@pytest.mark.parametrize("bad", [{"limit": 0}, {"limit": 500}, {"limit": "x"}, {"creationDateFrom": "soon"}])
def test_bad_requests_are_refused(client, bad):
    answer = client.get("/shop/orders", headers=SHOP, query_string={**DAY, **bad})
    assert answer.status_code == 400 and "error" in answer.json
