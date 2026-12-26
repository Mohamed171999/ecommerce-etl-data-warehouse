-- Raw layer: shop orders as they arrived. One nested order is split into five tables.

CREATE SCHEMA IF NOT EXISTS raw_shop;
CREATE SCHEMA IF NOT EXISTS monitoring;

-- One row is an order.
CREATE TABLE IF NOT EXISTS raw_shop.orders (
    order_no          text PRIMARY KEY,
    creation_date     timestamptz NOT NULL,   -- set once by the shop; decides what to pull
    last_modified     timestamptz,
    status            text,
    currency          text,
    customer_id       text,
    product_sub_total numeric(12, 2),
    shipping_total    numeric(12, 2),
    tax_total         numeric(12, 2),
    order_total       numeric(12, 2),
    extracted_at      timestamptz NOT NULL DEFAULT now()   -- for monitoring only
);
CREATE INDEX IF NOT EXISTS orders_creation_date ON raw_shop.orders (creation_date);

-- One row is a product line in an order.
CREATE TABLE IF NOT EXISTS raw_shop.order_items (
    item_id              text PRIMARY KEY,
    order_no             text NOT NULL REFERENCES raw_shop.orders,
    product_id           text,
    product_name         text,
    quantity             integer,
    price                numeric(12, 2),
    price_after_discount numeric(12, 2),
    gift                 boolean
);
CREATE INDEX IF NOT EXISTS order_items_order_no ON raw_shop.order_items (order_no);

-- One row is one discount on a product line.
CREATE TABLE IF NOT EXISTS raw_shop.price_adjustments (
    price_adjustment_id text PRIMARY KEY,
    item_id             text NOT NULL REFERENCES raw_shop.order_items ON DELETE CASCADE,
    promotion_id        text,
    coupon_code         text,
    amount              numeric(12, 2)
);
CREATE INDEX IF NOT EXISTS price_adjustments_item_id ON raw_shop.price_adjustments (item_id);

-- One row is a payment.
CREATE TABLE IF NOT EXISTS raw_shop.payments (
    payment_instrument_id text PRIMARY KEY,
    order_no              text NOT NULL REFERENCES raw_shop.orders,
    payment_method        text,
    amount                numeric(12, 2)
);
CREATE INDEX IF NOT EXISTS payments_order_no ON raw_shop.payments (order_no);

-- One row is the shipping address of an order.
CREATE TABLE IF NOT EXISTS raw_shop.shipping_addresses (
    order_no     text PRIMARY KEY REFERENCES raw_shop.orders,
    city         text,
    country_code text
);

-- One row is a run of a pull job.
CREATE TABLE IF NOT EXISTS monitoring.extract_runs (
    run_id       bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    job          text NOT NULL,
    first_day    date NOT NULL,
    last_day     date NOT NULL,
    status       text NOT NULL DEFAULT 'running' CHECK (status IN ('running', 'success', 'failed')),
    orders_saved integer NOT NULL DEFAULT 0,
    error        text,
    started_at   timestamptz NOT NULL DEFAULT now(),
    finished_at  timestamptz
);
