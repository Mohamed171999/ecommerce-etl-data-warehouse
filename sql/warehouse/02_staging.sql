-- Staging: clean the raw data and apply the business rules. Nothing is stored here.

-- One row is a product line.
CREATE OR REPLACE VIEW staging.order_items AS
WITH discounts AS (
    -- A line can have several discounts. Add them up first, so the line is never repeated.
    SELECT item_id, SUM(amount) AS discount
    FROM raw_shop.price_adjustments
    GROUP BY item_id
),
lines AS (
    SELECT i.item_id, i.order_no, i.product_id, i.product_name, i.gift AS is_gift, i.quantity,
           i.price, COALESCE(d.discount, 0) AS discount, i.price_after_discount AS price_paid
    FROM raw_shop.order_items i
    LEFT JOIN discounts d USING (item_id)

    UNION ALL

    -- Orders that never reached the shop: use the shipping system's lines.
    SELECT s.order_id || '-S' || s.item_position, s.order_id, s.sku, s.name, s.row_total = 0, s.quantity,
           NULL, NULL, s.row_total
    FROM raw_shipping.order_items s
    WHERE NOT EXISTS (SELECT 1 FROM raw_shop.orders o WHERE o.order_no = s.order_id)
)
SELECT *,
       CASE WHEN is_gift THEN 0 ELSE quantity END AS units_sold,
       ROUND(price_paid / 1.15, 4) AS sales          -- prices include 15% VAT
FROM lines;

-- One row is an order with its current status.
CREATE OR REPLACE VIEW staging.current_status AS
SELECT DISTINCT ON (order_id) order_id, status, status_at
FROM raw_shipping.status_events
WHERE status <> 'information_update'                               -- a note, not a delivery step
ORDER BY order_id,
         status IN ('delivered', 'returned', 'cancelled') DESC,    -- a finished order never reopens
         status_at DESC;                                           -- then the newest event

-- One row is an order.
CREATE OR REPLACE VIEW staging.orders AS
WITH item_totals AS (
    SELECT order_no, SUM(price_paid) AS product_total, SUM(sales) AS sales
    FROM staging.order_items
    GROUP BY order_no
),
payments AS (
    SELECT order_no, STRING_AGG(DISTINCT payment_method, '+' ORDER BY payment_method) AS payment_method
    FROM raw_shop.payments
    GROUP BY order_no
),
joined AS (
    SELECT COALESCE(o.order_no, s.order_id)                       AS order_no,
           CASE WHEN o.order_no IS NULL THEN 'shipping' ELSE 'shop' END AS data_source,
           COALESCE(o.creation_date, s.order_date)                AS order_at,
           o.customer_id,
           LOWER(TRIM(COALESCE(a.city, s.city)))                  AS raw_city,
           COALESCE(p.payment_method, s.payment_method)           AS payment_method,
           s.delivery_company,
           COALESCE(c.status, 'unknown')                          AS order_status,
           c.status_at,
           COALESCE(o.product_sub_total, t.product_total)         AS product_total,
           COALESCE(o.shipping_total, s.grand_total - t.product_total) AS shipping_total,
           COALESCE(o.order_total, s.grand_total)                 AS order_total,
           t.sales
    FROM raw_shop.orders o
    FULL JOIN raw_shipping.orders s            ON s.order_id = o.order_no
    LEFT JOIN item_totals t                    ON t.order_no = COALESCE(o.order_no, s.order_id)
    LEFT JOIN payments p                       ON p.order_no = o.order_no
    LEFT JOIN raw_shop.shipping_addresses a    ON a.order_no = o.order_no
    LEFT JOIN staging.current_status c         ON c.order_id = COALESCE(o.order_no, s.order_id)
)
SELECT j.*,
       (j.order_at AT TIME ZONE 'Asia/Riyadh')::date AS order_date,
       COALESCE(m.city, 'Unknown')                   AS city,
       CASE WHEN j.order_status IN ('cancelled', 'returned') THEN 0 ELSE j.sales END AS net_sales
FROM joined j
LEFT JOIN dwh.dim_city_mapping m USING (raw_city);
