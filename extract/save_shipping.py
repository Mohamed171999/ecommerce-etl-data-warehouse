"""Save shipping orders in the raw layer and queue the new ones for their status history."""

UPSERT_ORDER = """
INSERT INTO raw_shipping.orders (
    order_id, order_date, shipment_id, delivery_company, payment_method, grand_total, currency, city
)
VALUES (
    %(orderId)s, %(orderDate)s, %(shipmentId)s, %(deliveryCompany)s,
    %(paymentMethod)s, %(grandTotal)s, %(currency)s, %(city)s
)
ON CONFLICT (order_id) DO UPDATE SET
    shipment_id      = EXCLUDED.shipment_id,
    delivery_company = EXCLUDED.delivery_company,
    payment_method   = EXCLUDED.payment_method,
    grand_total      = EXCLUDED.grand_total,
    currency         = EXCLUDED.currency,
    city             = EXCLUDED.city,
    extracted_at     = now()
"""


def save_orders(connection, orders):
    """Save the orders in one transaction: either all of them are stored or none."""
    numbers = [order["orderId"] for order in orders]
    with connection.transaction(), connection.cursor() as cursor:
        cursor.executemany(UPSERT_ORDER, orders)
        cursor.execute("DELETE FROM raw_shipping.order_items WHERE order_id = ANY(%s)", (numbers,))
        cursor.executemany(
            "INSERT INTO raw_shipping.order_items VALUES (%s, %s, %s, %s, %s, %s)",
            [(order["orderId"], position, item["sku"], item["name"], item["quantity"], item["rowTotal"])
             for order in orders for position, item in enumerate(order["items"], start=1)],
        )
        # Orders already in the queue are left alone: their changes come from the webhook.
        cursor.executemany(
            "INSERT INTO raw_shipping.history_pending (order_id) VALUES (%s) ON CONFLICT DO NOTHING",
            [(number,) for number in numbers],
        )
