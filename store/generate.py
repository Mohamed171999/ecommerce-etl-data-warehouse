"""Build a synthetic online store. The same seed always gives the same store."""

import random
from datetime import datetime, timedelta, timezone

from store import behaviour, marketing

FIRST_DAY = datetime(2026, 9, 1, tzinfo=timezone.utc)
LAST_DAY = datetime(2026, 12, 7, tzinfo=timezone.utc)
SALE_DAYS = {f"2026-11-{day}" for day in range(24, 29)}
VAT = 1.15

# The same city arrives with different spellings, as customers type it.
CITIES = {
    "Riyadh": ["Riyadh", "riyadh", "Al Riyadh", "الرياض"],
    "Jeddah": ["Jeddah", "Jedda", "جدة"],
    "Dammam": ["Dammam", "Ad Dammam", "الدمام"],
    "Makkah": ["Makkah", "Mecca", "مكة"],
    "Madinah": ["Madinah", "Medina", "المدينة"],
}
KINDS = ["Mug", "Lamp", "Cushion", "Vase", "Blanket", "Clock", "Tray", "Candle"]
STYLES = ["Classic", "Modern", "Linen", "Oak", "Stone"]
COURIERS = ["Courier A", "Courier B", "Courier C"]


def iso(moment):
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def make_products(rng):
    names = [f"{style} {kind}" for kind in KINDS for style in STYLES]
    return [
        {"productId": f"P{i:03d}", "name": name, "price": float(rng.randrange(30, 300, 5))}
        for i, name in enumerate(names, start=1)
    ]


def make_items(rng, order_no, products, on_sale):
    items = []
    for line, product in enumerate(rng.sample(products, rng.choice([1, 1, 2, 2, 3, 4])), start=1):
        quantity = rng.choice([1, 1, 1, 2, 3])
        price = round(product["price"] * quantity, 2)
        item_id = f"{order_no}-{line}"

        # Two promotions can reduce the same line. Each one is its own adjustment.
        discounts = []
        if on_sale or rng.random() < 0.20:
            discounts.append(("SALE-20" if on_sale else "PROMO-10", None, 0.20 if on_sale else 0.10))
        if rng.random() < 0.12:
            discounts.append(("LOYALTY-COUPON", f"LC{rng.randrange(10**6):06d}", 0.05))

        items.append({
            "itemId": item_id,
            "productId": product["productId"],
            "productName": product["name"],
            "quantity": quantity,
            "price": price,
            "gift": False,
            "priceAdjustments": [
                {"priceAdjustmentId": f"{item_id}-A{n}", "promotionId": promotion,
                 "couponCode": coupon, "amount": round(price * rate, 2)}
                for n, (promotion, coupon, rate) in enumerate(discounts, start=1)
            ],
        })

    if rng.random() < 0.08:
        gift = rng.choice(products)
        items.append({
            "itemId": f"{order_no}-{len(items) + 1}", "productId": gift["productId"],
            "productName": gift["name"], "quantity": 1, "price": 0.0, "gift": True,
            "priceAdjustments": [],
        })

    for item in items:
        discount = sum(a["amount"] for a in item["priceAdjustments"])
        item["priceAfterDiscount"] = round(item["price"] - discount, 2)
    return items


def make_events(rng, created, payment):
    """Return the shipment's status events, oldest first."""
    events = [("new", created + timedelta(minutes=rng.randint(1, 10)))]

    def add(status, low_hours, high_hours):
        events.append((status, events[-1][1] + timedelta(hours=rng.uniform(low_hours, high_hours))))

    if rng.random() < 0.05:
        add("cancelled", 1, 12)
        return events

    add("picked_up", 6, 36)
    add("out_for_delivery", 12, 72)
    refused = rng.random() < (0.18 if payment == "COD" else 0.02)
    failed_attempts = rng.choice([1, 2, 2]) if refused else rng.choice([0] * 8 + [1, 2])
    for _ in range(failed_attempts):
        add("delivery_failed", 2, 10)
        add("out_for_delivery", 12, 30)
    if refused:
        add("returned", 24, 96)
        return events

    add("delivered", 2, 10)
    if rng.random() < 0.04:
        add("returned", 72, 400)
    return events


def add_misleading_events(rng, history):
    """Add the events that real couriers send and that must not change the order's status."""
    messy = list(history)
    # A note about the order, for example a corrected phone number. It is not a delivery step.
    if rng.random() < 0.05:
        _, at = rng.choice(history)
        messy.append(("information_update", at + timedelta(minutes=rng.randint(1, 60))))
    # The courier's scan is recorded late, so its time is the same as the delivery or after it.
    for status, at in history:
        if status == "delivered" and rng.random() < 0.02:
            messy.append(("out_for_delivery", at + timedelta(minutes=rng.choice([0, 1, 5]))))
    return sorted(messy, key=lambda event: event[1])


def make_order(rng, order_no, created, products):
    on_sale = created.strftime("%Y-%m-%d") in SALE_DAYS
    items = make_items(rng, order_no, products, on_sale)
    payment = rng.choices(["CARD", "COD", "WALLET"], weights=[50, 35, 15])[0]
    city = rng.choice(CITIES[rng.choices(list(CITIES), weights=[40, 25, 15, 10, 10])[0]])

    subtotal = round(sum(item["priceAfterDiscount"] for item in items), 2)
    shipping = 0.0 if subtotal >= 200 else 20.0
    total = round(subtotal + shipping, 2)

    shop_order = {
        "orderNo": order_no,
        "creationDate": iso(created),
        "lastModified": iso(created + timedelta(minutes=2)),
        "status": "open",
        "currency": "SAR",
        "customerId": f"C{rng.randint(1, 3000):05d}",
        "productSubTotal": subtotal,
        "shippingTotal": shipping,
        "taxTotal": round(total - total / VAT, 2),
        "orderTotal": total,
        "productItems": items,
        "paymentInstruments": [{"paymentInstrumentId": f"{order_no}-PAY",
                                "paymentMethod": payment, "amount": total}],
        "shippingAddress": {"city": city, "countryCode": "SA"},
    }
    shipping_order = {
        "orderId": order_no,
        "orderDate": iso(created),
        "shipmentId": f"S{order_no}",
        "deliveryCompany": rng.choice(COURIERS),
        "paymentMethod": payment,
        "grandTotal": total,
        "currency": "SAR",
        "city": city,
        # The shipping system has no id for a product line, only its position.
        "items": [{"sku": item["productId"], "name": item["productName"],
                   "quantity": item["quantity"], "rowTotal": item["priceAfterDiscount"]}
                  for item in items],
    }
    return shop_order, shipping_order, make_events(rng, created, payment)


def build_store(seed=42, misleading_events=True):
    """Without misleading events the orders are the same, and the last event is always the true status."""
    rng = random.Random(seed)
    events_rng = random.Random(seed + 1)  # its own numbers, so the orders do not change
    products = make_products(rng)
    shop_orders, shipping_orders, events = [], [], {}

    number = 100001
    day = FIRST_DAY
    while day <= LAST_DAY:
        expected = 90 * (1.8 if day.strftime("%Y-%m-%d") in SALE_DAYS else 1)
        seconds = sorted(rng.randrange(86400) for _ in range(round(rng.gauss(expected, 8))))
        for second in seconds:
            order_no = str(number)
            number += 1
            shop, shipping, history = make_order(rng, order_no, day + timedelta(seconds=second), products)
            # About 2% of orders never reach the shop API and exist only in shipping.
            if rng.random() >= 0.02:
                shop_orders.append(shop)
            shipping_orders.append(shipping)
            events[order_no] = add_misleading_events(events_rng, history) if misleading_events else history
        day += timedelta(days=1)

    marketing_rng = random.Random(seed + 2)
    days = [(FIRST_DAY + timedelta(days=n)).strftime("%Y-%m-%d") for n in range((LAST_DAY - FIRST_DAY).days + 1)]
    behaviour_rng = random.Random(seed + 3)
    web = marketing.make_web_transactions(marketing_rng, shipping_orders)
    return {"products": products, "shop_orders": shop_orders,
            "shipping_orders": shipping_orders, "events": events, "web_transactions": web,
            "web_funnel": behaviour.make_funnel(behaviour_rng, days, web),
            "web_items": behaviour.make_item_report(behaviour_rng, days, shipping_orders, products),
            "ad_reports": marketing.make_ad_reports(marketing_rng, days, SALE_DAYS, web),
            "product_costs": marketing.make_costs(marketing_rng, products)}
