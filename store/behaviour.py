"""What visitors did before they bought, as web analytics reports it.

It is built backwards from the real purchases, with its own random numbers, so nothing else changes.
"""

from collections import Counter
from datetime import datetime

from store.marketing import riyadh_day

STEPS = ["session_start", "view_item", "add_to_cart", "begin_checkout", "purchase"]
# device: share of purchases, then the share of visits that go on from each step to the next one.
# On phones, the checkout itself loses more buyers.
DEVICES = {
    "mobile": (0.80, [0.62, 0.14, 0.52, 0.42]),
    "desktop": (0.17, [0.64, 0.15, 0.55, 0.64]),
    "tablet": (0.03, [0.62, 0.14, 0.53, 0.55]),
}
# A release of the mobile site broke the checkout event for three days. Customers could still buy.
BROKEN_DAYS = {"2026-10-13", "2026-10-14", "2026-10-15"}


def make_funnel(rng, days, web_transactions):
    """One row is a day, a device and an event, with the number of visits that had the event."""
    bought = {}
    for row in web_transactions:
        bought.setdefault((row["date"], row["deviceCategory"]), set()).add(row["transactionId"])

    rows = []
    for day in days:
        purchases = {device: len(bought.get((day, device), ())) for device in DEVICES}
        for device, (share, rates) in DEVICES.items():
            expected = sum(purchases.values()) * share
            visits = [purchases[device]]
            for rate in reversed(rates):
                expected /= rate
                left = expected * (1 - rate) * rng.uniform(0.92, 1.08)  # visits that stopped at this step
                visits.insert(0, visits[0] + round(left))
            if device == "mobile" and day in BROKEN_DAYS:
                visits[3] = round(visits[3] * 0.1)
            rows += [{"date": day, "deviceCategory": device, "eventName": step, "sessions": count}
                     for step, count in zip(STEPS, visits)]
    return rows


def make_item_report(rng, days, orders, products):
    """One row is a day and a product, with its views and how often it was added to a cart."""
    lines = Counter(riyadh_day(datetime.fromisoformat(order["orderDate"].replace("Z", "+00:00")))
                    for order in orders for _ in order["items"])
    numbers = [product["productId"] for product in products]
    cart_rate = {number: rng.uniform(0.10, 0.17) for number in numbers}
    interest = {number: rng.uniform(0.7, 1.3) for number in numbers}  # some products wait in more carts
    for number in rng.sample(numbers, 3):  # many people look at these, and few add them
        cart_rate[number] = rng.uniform(0.035, 0.05)

    rows = []
    for day in days:
        for number in numbers:
            added = round(lines[day] / len(numbers) / 0.24 * interest[number] * rng.uniform(0.7, 1.3))
            views = round(added / cart_rate[number] * rng.uniform(0.9, 1.1))
            # An old page template sends the product number in small letters, as if it were another product.
            old_views, old_added = (round(views * 0.2), round(added * 0.2)) if rng.random() < 0.10 else (0, 0)
            rows.append({"date": day, "itemId": number, "itemsViewed": views - old_views,
                         "itemsAddedToCart": added - old_added})
            if old_views:
                rows.append({"date": day, "itemId": number.lower(), "itemsViewed": old_views,
                             "itemsAddedToCart": old_added})
        rows.append({"date": day, "itemId": "(not set)", "itemsViewed": rng.randint(20, 60), "itemsAddedToCart": 0})
    return rows
