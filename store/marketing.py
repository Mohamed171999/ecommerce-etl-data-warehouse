"""Marketing data for the synthetic store: where each order came from, ad spend and product cost.

It uses its own random numbers, so the orders are the same with or without it.
"""

from datetime import datetime, timedelta

RIYADH = timedelta(hours=3)

# source, medium, campaign, share of card and wallet orders, share of COD orders
VISITS = [
    (None, None, None, 12, 12),                                   # not tracked, for example an ad blocker
    ("(direct)", "(none)", "(direct)", 18, 15),
    ("google", "organic", "(organic)", 18, 13),
    ("google", "cpc", "brand_search", 9, 6),
    ("google", "cpc", "shopping_home", 15, 10),
    ("snapchat", "paid_social", "snap_prospecting", 12, 17),
    ("tiktok", "paid_social", "tiktok_prospecting", 7, 21),
    ("snapchat", "paid_social", "snap_retargeting", 9, 6),
]
# campaign: platform, its name there, currency, spend a day, cost of a click, and how much the
# platform overstates its sales. Platforms also count buyers who only saw the ad.
CAMPAIGNS = {
    "brand_search": ("Google Ads", "Brand Search", "SAR", 350, 0.9, 1.1),
    "shopping_home": ("Google Ads", "Shopping Home", "SAR", 1500, 1.4, 1.2),
    "snap_prospecting": ("Snapchat Ads", "Snap Prospecting", "USD", 420, 0.30, 1.5),
    "snap_retargeting": ("Snapchat Ads", "Snap Retargeting", "USD", 130, 0.35, 1.7),
    "tiktok_prospecting": ("TikTok Ads", "TikTok Prospecting", "USD", 520, 0.25, 1.6),
}


def riyadh_day(moment):
    return (moment + RIYADH).date().isoformat()


def make_costs(rng, products):
    """Unit cost without VAT. Some products became more expensive on 1 November."""
    costs = []
    for product in products:
        cost = round(product["price"] / 1.15 * rng.uniform(0.38, 0.58), 2)
        costs.append((product["productId"], "2026-01-01", cost))
        if rng.random() < 0.4:
            costs.append((product["productId"], "2026-11-01", round(cost * 1.08, 2)))
    return costs


def make_web_transactions(rng, orders):
    """Purchases as web analytics reports them: one row is a day, transaction, source, medium and campaign."""
    rows = []
    for order in orders:
        at = datetime.fromisoformat(order["orderDate"].replace("Z", "+00:00"))
        weights = [visit[4 if order["paymentMethod"] == "COD" else 3] for visit in VISITS]
        source, medium, campaign = rng.choices(VISITS, weights)[0][:3]
        if source is None:
            continue
        if campaign in CAMPAIGNS and rng.random() < 0.10:
            campaign = campaign.replace("_", "-").title()  # a link that was typed in another way

        def add(moment, *visit):
            rows.append({
                "at": moment, "date": riyadh_day(moment), "transactionId": order["orderId"],
                "deviceCategory": device, "sessionSource": visit[0], "sessionMedium": visit[1],
                "sessionCampaignName": visit[2], "purchaseRevenue": order["grandTotal"], "currencyCode": "SAR",
            })

        device = rng.choices(["mobile", "desktop", "tablet"], [80, 17, 3])[0]
        add(at, source, medium, campaign)
        # The same purchase again: the customer reopened the confirmation page the next day,
        # or analytics split it over two rows.
        repeated = rng.random()
        if repeated < 0.03:
            add(at + timedelta(days=1), "(direct)", "(none)", "(direct)")
        elif repeated < 0.04 and campaign in CAMPAIGNS:
            add(at, source, medium, "(not set)")
    return sorted(rows, key=lambda row: (row["date"], row["transactionId"]))


def make_ad_reports(rng, days, sale_days, web_transactions):
    """What each ad platform reports for a full day."""
    sold = {}
    for row in web_transactions:
        key = row["date"], row["sessionCampaignName"].lower().replace("-", "_")
        sold[key] = sold.get(key, 0) + row["purchaseRevenue"]

    reports = []
    for day in days:
        for campaign, (platform, name, currency, budget, click_cost, overstated) in CAMPAIGNS.items():
            spend = budget * rng.uniform(0.85, 1.15) * (1.8 if day in sale_days else 1)
            rate = 3.75 if currency == "USD" else 1
            reports.append({
                "date": day, "platform": platform, "campaign": name, "currency": currency,
                "spend": round(spend, 2),
                "impressions": round(spend / click_cost * rng.uniform(60, 90)),
                "clicks": round(spend / click_cost),
                "purchase_value": round(sold.get((day, campaign), 0) * overstated / rate, 2),
            })
    return reports
