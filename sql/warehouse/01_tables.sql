-- Warehouse tables.

CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS dwh;

CREATE TABLE IF NOT EXISTS dwh.dim_date (
    date       date PRIMARY KEY,
    year       integer NOT NULL,
    month      integer NOT NULL,
    month_name text NOT NULL,
    day_name   text NOT NULL
);
INSERT INTO dwh.dim_date
SELECT d::date, EXTRACT(year FROM d), EXTRACT(month FROM d), TO_CHAR(d, 'FMMonth'), TO_CHAR(d, 'FMDay')
FROM generate_series(timestamp '2026-01-01', timestamp '2027-12-31', interval '1 day') AS d
ON CONFLICT DO NOTHING;

-- One row is a city spelling, as customers type it.
CREATE TABLE IF NOT EXISTS dwh.dim_city_mapping (
    raw_city text PRIMARY KEY,   -- lower case, no spaces around it
    city     text NOT NULL
);
INSERT INTO dwh.dim_city_mapping VALUES
    ('riyadh', 'Riyadh'), ('al riyadh', 'Riyadh'), ('الرياض', 'Riyadh'),
    ('jeddah', 'Jeddah'), ('jedda', 'Jeddah'), ('جدة', 'Jeddah'),
    ('dammam', 'Dammam'), ('ad dammam', 'Dammam'), ('الدمام', 'Dammam'),
    ('makkah', 'Makkah'), ('mecca', 'Makkah'), ('مكة', 'Makkah'),
    ('madinah', 'Madinah'), ('medina', 'Madinah'), ('المدينة', 'Madinah')
ON CONFLICT DO NOTHING;

CREATE TABLE IF NOT EXISTS dwh.dim_products (
    product_id   text PRIMARY KEY,
    product_name text
);

-- One row is an order, from the shop or only from the shipping system.
CREATE TABLE IF NOT EXISTS dwh.fact_orders (
    order_no         text PRIMARY KEY,
    data_source      text NOT NULL,
    order_at         timestamptz NOT NULL,
    order_date       date NOT NULL REFERENCES dwh.dim_date,   -- the day in Riyadh
    customer_id      text,
    city             text NOT NULL,
    payment_method   text,
    delivery_company text,
    order_status     text NOT NULL,
    status_at        timestamptz,
    product_total    numeric(12, 2),   -- products after discounts, with VAT
    shipping_total   numeric(12, 2),
    order_total      numeric(12, 2),
    sales            numeric(14, 4),   -- products after discounts, without VAT
    net_sales        numeric(14, 4)    -- sales, or 0 when the order was cancelled or returned
);
CREATE INDEX IF NOT EXISTS fact_orders_order_date ON dwh.fact_orders (order_date);

-- One row is a product line in an order.
CREATE TABLE IF NOT EXISTS dwh.fact_order_items (
    item_id        text PRIMARY KEY,
    order_no       text NOT NULL REFERENCES dwh.fact_orders,
    product_id     text NOT NULL REFERENCES dwh.dim_products,
    is_gift        boolean NOT NULL,
    quantity       integer,
    units_sold     integer,            -- quantity, or 0 for a gift
    price          numeric(12, 2),     -- before discounts, with VAT; unknown for shipping-only orders
    discount       numeric(12, 2),     -- all discounts on the line; unknown for shipping-only orders
    price_paid     numeric(12, 2),     -- after discounts, with VAT
    sales          numeric(14, 4),
    net_sales      numeric(14, 4),
    product_cost   numeric(14, 4)      -- 0 when the order was cancelled or returned; empty when the cost is unknown
);
CREATE INDEX IF NOT EXISTS fact_order_items_order_no ON dwh.fact_order_items (order_no);
CREATE INDEX IF NOT EXISTS fact_order_items_product_id ON dwh.fact_order_items (product_id);

-- One row is one discount on a product line.
CREATE TABLE IF NOT EXISTS dwh.fact_item_price_adjustments (
    price_adjustment_id text PRIMARY KEY,
    item_id             text NOT NULL REFERENCES dwh.fact_order_items ON DELETE CASCADE,
    promotion_id        text,
    coupon_code         text,
    amount              numeric(12, 2)
);
CREATE INDEX IF NOT EXISTS fact_item_price_adjustments_item_id ON dwh.fact_item_price_adjustments (item_id);

-- One row is a product cost from a start date.
CREATE TABLE IF NOT EXISTS dwh.dim_product_cost (
    product_id text NOT NULL,
    valid_from date NOT NULL,
    unit_cost  numeric(12, 2) NOT NULL,   -- without VAT
    PRIMARY KEY (product_id, valid_from)
);

-- One row is an online purchase and the visit that brought it. Money comes from fact_orders.
CREATE TABLE IF NOT EXISTS dwh.fact_web_transactions (
    transaction_id text PRIMARY KEY,   -- the order number
    date           date NOT NULL,
    device         text,
    source         text NOT NULL,
    medium         text NOT NULL,
    campaign       text NOT NULL
);

-- One row is a device on one day, with the visits that reached each step.
CREATE TABLE IF NOT EXISTS dwh.fact_web_funnel (
    date        date NOT NULL REFERENCES dwh.dim_date,
    device      text NOT NULL,
    visits      integer NOT NULL,
    viewed      integer NOT NULL,      -- saw a product
    added       integer NOT NULL,      -- added to the cart
    checkout    integer NOT NULL,
    purchased   integer NOT NULL,
    is_complete boolean NOT NULL,      -- false when a step was not recorded
    PRIMARY KEY (date, device)
);

-- One row is a product on one day.
CREATE TABLE IF NOT EXISTS dwh.fact_web_items (
    date          date NOT NULL REFERENCES dwh.dim_date,
    product_id    text NOT NULL,
    views         integer NOT NULL,
    added_to_cart integer NOT NULL,
    PRIMARY KEY (date, product_id)
);

-- One row is a campaign on one day.
CREATE TABLE IF NOT EXISTS dwh.fact_ad_spend (
    date           date NOT NULL REFERENCES dwh.dim_date,
    platform       text NOT NULL,
    campaign       text NOT NULL,
    spend          numeric(14, 4),     -- in riyals
    impressions    bigint,
    clicks         bigint,
    reported_sales numeric(14, 4),     -- sales that the platform says it brought, in riyals
    PRIMARY KEY (date, platform, campaign)
);

CREATE TABLE IF NOT EXISTS monitoring.warehouse_runs (
    run_id      bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    status      text NOT NULL DEFAULT 'running' CHECK (status IN ('running', 'success', 'failed')),
    error       text,
    started_at  timestamptz NOT NULL DEFAULT now(),
    finished_at timestamptz
);
CREATE TABLE IF NOT EXISTS monitoring.check_results (
    run_id     bigint NOT NULL REFERENCES monitoring.warehouse_runs,
    check_name text NOT NULL,
    level      text NOT NULL,
    bad_rows   bigint NOT NULL,
    PRIMARY KEY (run_id, check_name)
);
