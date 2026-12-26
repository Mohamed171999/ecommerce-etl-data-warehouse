-- Load the warehouse. New rows are added and only rows that changed are updated.

INSERT INTO dwh.dim_products AS t
SELECT DISTINCT ON (i.product_id) i.product_id, i.product_name
FROM staging.order_items i
JOIN staging.orders o USING (order_no)
WHERE i.product_id IS NOT NULL
ORDER BY i.product_id, o.order_at DESC      -- the newest name
ON CONFLICT (product_id) DO UPDATE SET product_name = EXCLUDED.product_name
WHERE t.product_name IS DISTINCT FROM EXCLUDED.product_name;

INSERT INTO dwh.fact_orders AS t
SELECT order_no, data_source, order_at, order_date, customer_id, city, payment_method, delivery_company,
       order_status, status_at, product_total, shipping_total, order_total, sales, net_sales
FROM staging.orders
ON CONFLICT (order_no) DO UPDATE SET
    data_source      = EXCLUDED.data_source,
    order_at         = EXCLUDED.order_at,
    order_date       = EXCLUDED.order_date,
    customer_id      = EXCLUDED.customer_id,
    city             = EXCLUDED.city,
    payment_method   = EXCLUDED.payment_method,
    delivery_company = EXCLUDED.delivery_company,
    order_status     = EXCLUDED.order_status,
    status_at        = EXCLUDED.status_at,
    product_total    = EXCLUDED.product_total,
    shipping_total   = EXCLUDED.shipping_total,
    order_total      = EXCLUDED.order_total,
    sales            = EXCLUDED.sales,
    net_sales        = EXCLUDED.net_sales
WHERE t.* IS DISTINCT FROM EXCLUDED.*;

DELETE FROM dwh.dim_product_cost t
WHERE NOT EXISTS (SELECT 1 FROM raw_erp.product_costs c
                  WHERE (c.product_id, c.valid_from) = (t.product_id, t.valid_from));

INSERT INTO dwh.dim_product_cost AS t
SELECT product_id, valid_from, unit_cost FROM raw_erp.product_costs
ON CONFLICT (product_id, valid_from) DO UPDATE SET unit_cost = EXCLUDED.unit_cost
WHERE t.unit_cost IS DISTINCT FROM EXCLUDED.unit_cost;

-- A line can disappear: it was removed from the order, or the shop's own lines
-- arrived and replace the ones taken from the shipping system.
DELETE FROM dwh.fact_order_items t
WHERE NOT EXISTS (SELECT 1 FROM staging.order_items i WHERE i.item_id = t.item_id);

INSERT INTO dwh.fact_order_items AS t
SELECT i.item_id, i.order_no, i.product_id, i.is_gift, i.quantity, i.units_sold, i.price, i.discount,
       i.price_paid, i.sales,
       CASE WHEN o.order_status IN ('cancelled', 'returned') THEN 0 ELSE i.sales END,
       CASE WHEN o.order_status IN ('cancelled', 'returned') THEN 0 ELSE i.quantity * c.unit_cost END
FROM staging.order_items i
JOIN dwh.fact_orders o USING (order_no)
LEFT JOIN LATERAL (
    -- The cost that was valid on the day of the order.
    SELECT unit_cost FROM dwh.dim_product_cost c
    WHERE c.product_id = i.product_id AND c.valid_from <= o.order_date
    ORDER BY c.valid_from DESC
    LIMIT 1
) c ON true
ON CONFLICT (item_id) DO UPDATE SET
    order_no   = EXCLUDED.order_no,
    product_id = EXCLUDED.product_id,
    is_gift    = EXCLUDED.is_gift,
    quantity   = EXCLUDED.quantity,
    units_sold = EXCLUDED.units_sold,
    price      = EXCLUDED.price,
    discount   = EXCLUDED.discount,
    price_paid = EXCLUDED.price_paid,
    sales      = EXCLUDED.sales,
    net_sales  = EXCLUDED.net_sales,
    product_cost = EXCLUDED.product_cost
WHERE t.* IS DISTINCT FROM EXCLUDED.*;

DELETE FROM dwh.fact_item_price_adjustments t
WHERE NOT EXISTS (SELECT 1 FROM raw_shop.price_adjustments a WHERE a.price_adjustment_id = t.price_adjustment_id);

INSERT INTO dwh.fact_item_price_adjustments AS t
SELECT price_adjustment_id, item_id, promotion_id, coupon_code, amount
FROM raw_shop.price_adjustments
ON CONFLICT (price_adjustment_id) DO UPDATE SET
    item_id      = EXCLUDED.item_id,
    promotion_id = EXCLUDED.promotion_id,
    coupon_code  = EXCLUDED.coupon_code,
    amount       = EXCLUDED.amount
WHERE t.* IS DISTINCT FROM EXCLUDED.*;

-- Every status event of an order, for delivery analysis.
CREATE OR REPLACE VIEW dwh.fact_status_events AS
SELECT order_id AS order_no, shipment_id, status, status_at
FROM raw_shipping.status_events;

-- One row is a customer.
CREATE OR REPLACE VIEW dwh.dim_customers AS
SELECT customer_id, MIN(order_date) AS first_order_date, MAX(order_date) AS last_order_date, COUNT(*) AS orders
FROM dwh.fact_orders
WHERE customer_id IS NOT NULL
GROUP BY customer_id;

-- One row is a day.
CREATE OR REPLACE VIEW dwh.daily_sales AS
SELECT order_date,
       COUNT(*)                                                AS orders,
       ROUND(SUM(sales), 2)                                    AS sales,
       ROUND(SUM(sales) FILTER (WHERE order_status = 'cancelled'), 2) AS cancelled_sales,
       ROUND(SUM(sales) FILTER (WHERE order_status = 'returned'), 2)  AS returned_sales,
       ROUND(SUM(net_sales), 2)                                AS net_sales
FROM dwh.fact_orders
GROUP BY order_date;
