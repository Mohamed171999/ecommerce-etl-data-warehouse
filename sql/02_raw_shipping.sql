-- Raw layer: orders and status events from the shipping system.

CREATE SCHEMA IF NOT EXISTS raw_shipping;

-- One row is an order in the shipping system.
CREATE TABLE IF NOT EXISTS raw_shipping.orders (
    order_id         text PRIMARY KEY,
    order_date       timestamptz NOT NULL,   -- decides what to pull
    shipment_id      text,
    delivery_company text,
    payment_method   text,
    grand_total      numeric(12, 2),
    currency         text,
    city             text,
    extracted_at     timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS orders_order_date ON raw_shipping.orders (order_date);

-- One row is a product line. The shipping system gives lines no id, so their position is used.
CREATE TABLE IF NOT EXISTS raw_shipping.order_items (
    order_id      text NOT NULL REFERENCES raw_shipping.orders,
    item_position integer NOT NULL,
    sku           text,
    name          text,
    quantity      integer,
    row_total     numeric(12, 2),
    PRIMARY KEY (order_id, item_position)
);

-- One row is one status event. There is no link to raw_shipping.orders on purpose:
-- an event can arrive before the daily pull has brought its order.
CREATE TABLE IF NOT EXISTS raw_shipping.status_events (
    order_id    text NOT NULL,
    shipment_id text NOT NULL,
    status      text NOT NULL,
    status_at   timestamptz NOT NULL,
    PRIMARY KEY (order_id, shipment_id, status, status_at)
);

-- One row is an order whose history must be fetched. processed_at is empty while it waits.
CREATE TABLE IF NOT EXISTS raw_shipping.history_pending (
    order_id      text PRIMARY KEY,
    received_at   timestamptz NOT NULL DEFAULT clock_timestamp(),
    attempt_count integer NOT NULL DEFAULT 0,
    last_error    text,
    processed_at  timestamptz
);
CREATE INDEX IF NOT EXISTS history_pending_waiting
    ON raw_shipping.history_pending (received_at) WHERE processed_at IS NULL;

-- One row is an order with its newest status.
CREATE OR REPLACE VIEW raw_shipping.current_status AS
SELECT DISTINCT ON (order_id) order_id, shipment_id, status, status_at
FROM raw_shipping.status_events
ORDER BY order_id, status_at DESC;
