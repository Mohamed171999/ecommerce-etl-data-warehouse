-- Orders, web analytics, ad spend and product cost meet here.

-- One row is an order with the channel that brought it.
CREATE OR REPLACE VIEW dwh.order_channels AS
SELECT o.order_no,
       CASE WHEN w.transaction_id IS NULL           THEN 'Not tracked'
            WHEN w.medium IN ('cpc', 'paid_social') THEN w.campaign
            WHEN w.medium = 'organic'               THEN 'Organic search'
            WHEN w.source = '(direct)'              THEN 'Direct'
            ELSE 'Other'
       END AS channel
FROM dwh.fact_orders o
LEFT JOIN dwh.fact_web_transactions w ON w.transaction_id = o.order_no;

-- One row is a channel on one day. Orders and spend are each added up to that level before they meet,
-- so the spend of a day is not repeated for every order.
CREATE OR REPLACE VIEW dwh.channel_daily AS
WITH costs AS (
    SELECT order_no, SUM(product_cost) AS product_cost
    FROM dwh.fact_order_items
    GROUP BY order_no
),
orders AS (
    SELECT o.order_date AS date, c.channel, COUNT(*) AS orders,
           SUM(o.sales) AS sales, SUM(o.net_sales) AS net_sales, SUM(k.product_cost) AS product_cost
    FROM dwh.fact_orders o
    JOIN dwh.order_channels c USING (order_no)
    LEFT JOIN costs k USING (order_no)
    GROUP BY o.order_date, c.channel
),
spend AS (
    SELECT date, campaign AS channel, SUM(spend) AS spend, SUM(reported_sales) AS reported_sales
    FROM dwh.fact_ad_spend
    GROUP BY date, campaign
)
SELECT date, channel,
       COALESCE(o.orders, 0)         AS orders,
       COALESCE(o.sales, 0)          AS sales,
       COALESCE(o.net_sales, 0)      AS net_sales,
       COALESCE(o.product_cost, 0)   AS product_cost,
       COALESCE(s.spend, 0)          AS spend,
       COALESCE(s.reported_sales, 0) AS reported_sales
FROM orders o
FULL JOIN spend s USING (date, channel);
