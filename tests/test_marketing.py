"""Web analytics, ad spend and product cost: from the sources to the profit of each campaign."""

from datetime import date

import pytest

from extract import erp, run
from store import erp as store_erp
from store.generate import build_store
from store.marketing import CAMPAIGNS
from warehouse import checks
from warehouse.build import build
from webhook import worker


@pytest.fixture(scope="module")
def store():
    return build_store(misleading_events=False)  # here the last event is always the true status


@pytest.fixture
def loaded(database, test_database, shop):
    store_erp.fill(database)
    assert all(run.run(database, source) for source in ("shop", "shipping", "web", "ads"))
    assert erp.copy_costs(database, test_database) and worker.process_pending(database)
    assert build(database)
    return database


def one(database, query, *values):
    return database.execute(query, values).fetchone()[0]


def test_campaign_profit_matches_an_independent_calculation(loaded, store):
    first_visit = {}
    for row in store["web_transactions"]:
        if row["date"] <= "2026-09-08" and row["sessionCampaignName"] != "(not set)":
            first_visit.setdefault(row["transactionId"], row["sessionCampaignName"].lower().replace("-", "_"))
    costs = {}
    for product, valid_from, cost in store["product_costs"]:
        costs.setdefault(product, cost)  # September, so the first cost

    expected = {name: 0.0 for name in CAMPAIGNS}
    for order in store["shipping_orders"]:
        channel = first_visit.get(order["orderId"])
        # September orders were finished long before the store's clock, so the last event is their status.
        if channel not in expected or store["events"][order["orderId"]][-1][0] in ("cancelled", "returned"):
            continue
        for item in order["items"]:
            expected[channel] += item["rowTotal"] / 1.15 - item["quantity"] * costs[item["sku"]]
    for row in store["ad_reports"]:
        if row["date"] <= "2026-09-08":
            expected[row["campaign"].lower().replace(" ", "_")] -= row["spend"] * (3.75 if row["currency"] == "USD" else 1)

    found = dict(loaded.execute("""
        SELECT channel, SUM(net_sales) - SUM(product_cost) - SUM(spend) FROM dwh.channel_daily
        WHERE channel = ANY(%s) GROUP BY channel""", (list(CAMPAIGNS),)).fetchall())
    assert found.keys() == expected.keys()
    for name, profit in found.items():
        assert float(profit) == pytest.approx(expected[name], abs=0.5), name


def test_a_purchase_reported_twice_counts_once(loaded):
    assert one(loaded, "SELECT COUNT(*) FROM raw_web.transactions") > one(loaded, "SELECT COUNT(*) FROM dwh.fact_web_transactions")
    number = one(loaded, "SELECT MIN(transaction_id) FROM dwh.fact_web_transactions WHERE medium = 'cpc'")
    before = loaded.execute("SELECT * FROM dwh.fact_web_transactions WHERE transaction_id = %s", (number,)).fetchone()
    for day, source, medium, campaign in [("2026-09-20", "(direct)", "(none)", "(direct)"),
                                          (before[1], before[3], before[4], "(not set)")]:
        loaded.execute("INSERT INTO raw_web.transactions VALUES (%s, %s, 'mobile', %s, %s, %s, 1, 'SAR')",
                       (day, number, source, medium, campaign))
    assert build(loaded)
    after = loaded.execute("SELECT * FROM dwh.fact_web_transactions WHERE transaction_id = %s", (number,)).fetchall()
    assert after == [before]  # the first visit keeps the order


def test_campaign_names_from_links_and_platforms_meet(loaded):
    assert one(loaded, "SELECT COUNT(DISTINCT campaign) FROM raw_web.transactions WHERE medium IN ('cpc', 'paid_social')") > len(CAMPAIGNS)
    used = {row[0] for row in loaded.execute("SELECT DISTINCT campaign FROM dwh.fact_web_transactions WHERE medium IN ('cpc', 'paid_social')")}
    assert used == {row[0] for row in loaded.execute("SELECT DISTINCT campaign FROM dwh.fact_ad_spend")} == set(CAMPAIGNS)


def test_pulling_a_day_again_replaces_its_spend(database, connect_store, monkeypatch):
    client = connect_store()
    monkeypatch.setattr(run, "FIRST_DAY", date(2026, 11, 29))
    monkeypatch.setattr(run, "TODAY", date(2026, 11, 30))
    spend = "SELECT SUM(spend) FROM raw_ads.daily_spend WHERE date = %s"
    assert run.run(database, "ads")
    half_day, full_day = one(database, spend, "2026-11-30"), one(database, spend, "2026-11-29")
    client.post("/demo/clock", json={"now": "2026-12-01T12:00:00Z"})
    assert run.run(database, "ads")
    assert one(database, spend, "2026-11-30") > half_day  # the day has ended, so its spend is complete
    assert one(database, spend, "2026-11-29") == full_day
    assert one(database, "SELECT COUNT(*) FROM raw_ads.daily_spend") == 2 * len(CAMPAIGNS)


def test_an_order_uses_the_cost_of_its_own_day(loaded):
    product, number, quantity, cost, day = loaded.execute("""
        SELECT i.product_id, i.item_id, i.quantity, i.product_cost, o.order_date
        FROM dwh.fact_order_items i JOIN dwh.fact_orders o USING (order_no)
        WHERE o.order_status = 'delivered' AND NOT i.is_gift ORDER BY i.item_id LIMIT 1""").fetchone()
    query = "SELECT product_cost FROM dwh.fact_order_items WHERE item_id = %s"
    loaded.execute("INSERT INTO raw_erp.product_costs VALUES (%s, %s::date + 1, 999)", (product, day))
    assert build(loaded) and one(loaded, query, number) == cost  # a later cost does not change it
    loaded.execute("INSERT INTO raw_erp.product_costs VALUES (%s, %s, 7)", (product, day))
    assert build(loaded) and one(loaded, query, number) == quantity * 7


def test_a_returned_order_brings_no_profit(loaded):
    number, channel, net_sales, cost = loaded.execute("""
        SELECT o.order_no, c.channel, o.net_sales, (SELECT SUM(product_cost) FROM dwh.fact_order_items i WHERE i.order_no = o.order_no)
        FROM dwh.fact_orders o JOIN dwh.order_channels c USING (order_no)
        WHERE o.order_status = 'delivered' AND c.channel = 'tiktok_prospecting' LIMIT 1""").fetchone()
    margin = "SELECT SUM(net_sales) - SUM(product_cost) FROM dwh.channel_daily WHERE channel = %s"
    before = one(loaded, margin, channel)
    loaded.execute("INSERT INTO raw_shipping.status_events VALUES (%s, 'S', 'returned', now())", (number,))
    assert build(loaded)
    assert one(loaded, margin, channel) == before - (net_sales - cost)


def test_unknown_currency_stops_the_build(loaded):
    before = one(loaded, "SELECT SUM(spend) FROM dwh.fact_ad_spend")
    loaded.execute("UPDATE raw_ads.daily_spend SET currency = 'EUR' WHERE date = '2026-09-03' AND campaign = 'Brand Search'")
    assert not build(loaded)
    assert one(loaded, "SELECT SUM(spend) FROM dwh.fact_ad_spend") == before


def test_marketing_warnings_find_their_problems(loaded):
    loaded.execute("DELETE FROM raw_erp.product_costs WHERE product_id = 'P001'")
    loaded.execute("DELETE FROM raw_ads.daily_spend WHERE campaign = 'Brand Search'")
    loaded.execute("INSERT INTO raw_web.transactions VALUES ('2026-09-03', 'TEST', 'mobile', 'x', 'y', 'z', 1, 'SAR')")
    assert build(loaded)
    found = {name: bad for name, _, bad in checks.run_checks(loaded)}
    assert found["sold products with no cost"] == 1
    assert found["paid orders from a campaign with no spend"] > 0
    assert found["web purchases with no order"] == 1


def test_costs_stay_when_the_erp_fails(loaded, test_database, capsys):
    before = one(loaded, "SELECT COUNT(*) FROM raw_erp.product_costs")
    loaded.execute("DELETE FROM product_costs")
    assert not erp.copy_costs(loaded, test_database)
    assert not erp.copy_costs(loaded, test_database + "_missing")
    assert one(loaded, "SELECT COUNT(*) FROM raw_erp.product_costs") == before
    assert "ALERT" in capsys.readouterr().out


@pytest.mark.parametrize("path", ["/analytics/transactions", "/ads/report"])
def test_marketing_apis_need_their_token(connect_store, path):
    client = connect_store()
    assert client.get(path, query_string={"date": "2026-09-01"}).status_code == 401
