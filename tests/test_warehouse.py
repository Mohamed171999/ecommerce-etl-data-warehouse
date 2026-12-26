"""The warehouse: business rules, checks, and updates."""

from datetime import datetime, timedelta, timezone

import pytest

from extract import run
from store.generate import build_store, iso
from warehouse import checks
from warehouse.build import build
from webhook import worker


@pytest.fixture
def loaded(database, shop):
    """Raw data for the first week, and a warehouse built from it."""
    assert run.run(database, "shop") and run.run(database, "shipping") and worker.process_pending(database)
    assert build(database)
    return database


def one(database, query):
    return database.execute(query).fetchone()[0]


def expected_orders():
    """The same rules in Python, straight from the generated store."""
    store = build_store(misleading_events=False)  # here the last event is always the true status
    in_shop = {order["orderNo"] for order in store["shop_orders"]}
    result = {}
    for order in store["shipping_orders"]:
        if order["orderDate"][:10] > "2026-09-08":
            continue
        number = order["orderId"]
        created = datetime.fromisoformat(order["orderDate"].replace("Z", "+00:00"))
        status = [s for s, at in store["events"][number] if iso(at) <= "2026-11-30T12:00:00Z"][-1]
        sales = sum(item["rowTotal"] for item in order["items"]) / 1.15
        result[number] = {
            "source": "shop" if number in in_shop else "shipping",
            "date": (created + timedelta(hours=3)).date(),
            "status": status,
            "sales": sales,
            "net": 0 if status in ("cancelled", "returned") else sales,
        }
    return result


def test_business_rules_give_the_expected_numbers(loaded):
    expected = expected_orders()
    rows = loaded.execute("SELECT order_no, data_source, order_date, order_status, sales, net_sales FROM dwh.fact_orders").fetchall()
    assert len(rows) == len(expected)
    for number, source, day, status, sales, net_sales in rows:
        order = expected[number]
        assert (source, day, status) == (order["source"], order["date"], order["status"])
        assert float(sales) == pytest.approx(order["sales"], abs=0.001)
        assert float(net_sales) == pytest.approx(order["net"], abs=0.001)
    assert {order["source"] for order in expected.values()} == {"shop", "shipping"}


def test_gifts_and_stacked_discounts_do_not_change_sales(loaded):
    assert one(loaded, "SELECT SUM(units_sold) + SUM(sales) FROM dwh.fact_order_items WHERE is_gift") == 0
    twice = "SELECT item_id FROM dwh.fact_item_price_adjustments GROUP BY item_id HAVING COUNT(*) = 2"
    assert one(loaded, f"SELECT COUNT(*) FROM ({twice}) t") > 0
    assert one(loaded, "SELECT SUM(sales) FROM dwh.fact_order_items") == one(loaded, "SELECT SUM(sales) FROM dwh.fact_orders")


def test_every_city_spelling_is_mapped(loaded):
    cities = {row[0] for row in loaded.execute("SELECT DISTINCT city FROM dwh.fact_orders")}
    assert cities == {"Riyadh", "Jeddah", "Dammam", "Makkah", "Madinah"}


def test_second_build_changes_nothing(loaded):
    versions = "SELECT array_agg(xmin::text ORDER BY order_no) FROM dwh.fact_orders"
    before = one(loaded, versions)
    assert build(loaded)
    assert one(loaded, versions) == before  # no row was written again


def test_a_returned_order_leaves_net_sales(loaded):
    number, net_sales = loaded.execute(
        "SELECT order_no, net_sales FROM dwh.fact_orders WHERE order_status = 'delivered' LIMIT 1").fetchone()
    before = one(loaded, "SELECT SUM(net_sales) FROM dwh.fact_orders")
    loaded.execute("INSERT INTO raw_shipping.status_events VALUES (%s, 'S' || %s, 'returned', now())", (number, number))
    assert build(loaded)
    assert one(loaded, "SELECT SUM(net_sales) FROM dwh.fact_orders") == before - net_sales
    assert one(loaded, "SELECT SUM(net_sales) FROM dwh.fact_order_items") == before - net_sales


@pytest.mark.parametrize("name, events, expected", [
    ("a message arrives late, with its true time",
     [("delivered", 14, 0), ("out_for_delivery", 10, 0)], "delivered"),
    ("a scan is recorded after the delivery",
     [("out_for_delivery", 10, 0), ("delivered", 14, 0), ("out_for_delivery", 14, 1)], "delivered"),
    ("two events have the same time",
     [("delivered", 14, 0), ("out_for_delivery", 14, 0)], "delivered"),
    ("a note comes after the delivery",
     [("delivered", 14, 0), ("information_update", 14, 5)], "delivered"),
    ("a note comes while the order is on its way",
     [("picked_up", 9, 0), ("information_update", 9, 30)], "picked_up"),
    ("the customer returns a delivered order",
     [("delivered", 14, 0), ("returned", 20, 0)], "returned"),
    ("a scan is recorded after the return",
     [("delivered", 14, 0), ("returned", 20, 0), ("out_for_delivery", 21, 0)], "returned"),
    ("delivery works on the second attempt",
     [("out_for_delivery", 9, 0), ("delivery_failed", 10, 0), ("out_for_delivery", 12, 0)], "out_for_delivery"),
])
def test_current_status(loaded, name, events, expected):
    number = one(loaded, "SELECT MIN(order_no) FROM dwh.fact_orders")
    loaded.execute("DELETE FROM raw_shipping.status_events WHERE order_id = %s", (number,))
    for status, hour, minute in events:  # in the order they arrive
        loaded.execute("INSERT INTO raw_shipping.status_events VALUES (%s, 'S', %s, %s)",
                       (number, status, datetime(2026, 9, 3, hour, minute, tzinfo=timezone.utc)))
    assert build(loaded)
    status = loaded.execute("SELECT order_status FROM dwh.fact_orders WHERE order_no = %s", (number,)).fetchone()[0]
    assert status == expected, name


def test_shop_lines_replace_shipping_lines_when_the_order_arrives(loaded):
    """An order known only to shipping reaches the shop later. It must not be counted twice."""
    number, total, lines = loaded.execute("""
        SELECT order_no, order_total, (SELECT COUNT(*) FROM dwh.fact_order_items i WHERE i.order_no = f.order_no)
        FROM dwh.fact_orders f WHERE data_source = 'shipping' LIMIT 1""").fetchone()
    before = one(loaded, "SELECT SUM(sales) FROM dwh.fact_orders")
    loaded.execute("""
        INSERT INTO raw_shop.orders (order_no, creation_date, product_sub_total, shipping_total, order_total)
        SELECT order_no, order_at, product_total, shipping_total, order_total FROM dwh.fact_orders WHERE order_no = %s""", (number,))
    loaded.execute("""
        INSERT INTO raw_shop.order_items
        SELECT order_id || '-' || item_position, order_id, sku, name, quantity, row_total, row_total, row_total = 0
        FROM raw_shipping.order_items WHERE order_id = %s""", (number,))
    assert build(loaded)
    row = loaded.execute("SELECT data_source, order_total FROM dwh.fact_orders WHERE order_no = %s", (number,)).fetchone()
    assert row == ("shop", total)
    assert loaded.execute("SELECT COUNT(*) FROM dwh.fact_order_items WHERE order_no = %s", (number,)).fetchone()[0] == lines
    assert one(loaded, "SELECT SUM(sales) FROM dwh.fact_orders") == before


def test_bad_data_does_not_replace_good_numbers(loaded, capsys):
    before = one(loaded, "SELECT SUM(sales) FROM dwh.fact_orders")
    loaded.execute("DELETE FROM raw_shop.order_items WHERE order_no = (SELECT MIN(order_no) FROM raw_shop.orders)")
    assert not build(loaded)
    assert one(loaded, "SELECT SUM(sales) FROM dwh.fact_orders") == before
    assert "ALERT" in capsys.readouterr().out
    assert one(loaded, "SELECT status FROM monitoring.warehouse_runs ORDER BY run_id DESC LIMIT 1") == "failed"
    assert one(loaded, "SELECT COUNT(*) FROM monitoring.check_results WHERE level = 'error' AND bad_rows > 0") > 0


def test_unknown_city_is_a_warning_only(loaded):
    loaded.execute("UPDATE raw_shop.shipping_addresses SET city = 'Atlantis' WHERE order_no = (SELECT MIN(order_no) FROM raw_shop.orders)")
    assert build(loaded)
    assert dict((name, bad) for name, _, bad in checks.run_checks(loaded))["orders with a city that is not in the mapping"] == 1


BREAK = {
    "every raw order is in the warehouse once": "INSERT INTO raw_shipping.orders (order_id, order_date) VALUES ('X', now())",
    "order totals match the source": "UPDATE dwh.fact_orders SET order_total = order_total + 1, shipping_total = shipping_total + 1",
    "products plus shipping make the order total": "UPDATE dwh.fact_orders SET shipping_total = shipping_total + 1",
    "product lines add up to their order": "UPDATE dwh.fact_order_items SET sales = sales + 1",
    "price minus discounts is the price paid": "DELETE FROM dwh.fact_item_price_adjustments",
    "order status matches its events": "UPDATE dwh.fact_orders SET order_status = 'new'",
    "finished orders stay finished": "UPDATE dwh.fact_orders SET order_status = 'out_for_delivery'",
    "ad spend matches the source": "INSERT INTO raw_ads.daily_spend VALUES ('2026-09-03', 'X', 'X', 'SAR', 5, 1, 1, 1)",
    "every order is in one channel": """
        CREATE OR REPLACE VIEW dwh.order_channels AS
        SELECT order_no, 'Direct' AS channel FROM dwh.fact_orders UNION ALL SELECT order_no, 'Other' FROM dwh.fact_orders""",
    "visits and product views match the source": "INSERT INTO raw_web.items VALUES ('2026-09-03', 'P001', 5, 1)",
}


def test_every_error_check_can_find_its_problem(loaded):
    assert BREAK.keys() == checks.ERRORS.keys()
    for name, damage in BREAK.items():
        with loaded.transaction(force_rollback=True):
            loaded.execute(damage)
            assert one(loaded, checks.ERRORS[name]) > 0, name
