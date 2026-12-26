"""Split shop orders into rows and save them in the raw layer."""

UPSERT_ORDER = """
INSERT INTO raw_shop.orders (
    order_no, creation_date, last_modified, status, currency, customer_id,
    product_sub_total, shipping_total, tax_total, order_total
)
VALUES (
    %(orderNo)s, %(creationDate)s, %(lastModified)s, %(status)s, %(currency)s, %(customerId)s,
    %(productSubTotal)s, %(shippingTotal)s, %(taxTotal)s, %(orderTotal)s
)
ON CONFLICT (order_no) DO UPDATE SET
    last_modified     = EXCLUDED.last_modified,
    status            = EXCLUDED.status,
    currency          = EXCLUDED.currency,
    customer_id       = EXCLUDED.customer_id,
    product_sub_total = EXCLUDED.product_sub_total,
    shipping_total    = EXCLUDED.shipping_total,
    tax_total         = EXCLUDED.tax_total,
    order_total       = EXCLUDED.order_total,
    extracted_at      = now()
"""


def save_orders(connection, orders):
    """Save the orders in one transaction: either all of them are stored or none."""
    numbers = [order["orderNo"] for order in orders]
    items = [(order["orderNo"], item) for order in orders for item in order["productItems"]]

    with connection.transaction(), connection.cursor() as cursor:
        cursor.executemany(UPSERT_ORDER, orders)

        # An order that was pulled before may have changed, so its details are replaced.
        # Deleting a product line also deletes its price adjustments.
        for table in ("order_items", "payments", "shipping_addresses"):
            cursor.execute(f"DELETE FROM raw_shop.{table} WHERE order_no = ANY(%s)", (numbers,))

        cursor.executemany(
            "INSERT INTO raw_shop.order_items VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
            [(i["itemId"], number, i["productId"], i["productName"], i["quantity"],
              i["price"], i["priceAfterDiscount"], i["gift"]) for number, i in items],
        )
        cursor.executemany(
            "INSERT INTO raw_shop.price_adjustments VALUES (%s, %s, %s, %s, %s)",
            [(a["priceAdjustmentId"], i["itemId"], a["promotionId"], a["couponCode"], a["amount"])
             for _, i in items for a in i["priceAdjustments"]],
        )
        cursor.executemany(
            "INSERT INTO raw_shop.payments VALUES (%s, %s, %s, %s)",
            [(p["paymentInstrumentId"], order["orderNo"], p["paymentMethod"], p["amount"])
             for order in orders for p in order["paymentInstruments"]],
        )
        cursor.executemany(
            "INSERT INTO raw_shop.shipping_addresses VALUES (%s, %s, %s)",
            [(order["orderNo"], order["shippingAddress"]["city"], order["shippingAddress"]["countryCode"])
             for order in orders],
        )
