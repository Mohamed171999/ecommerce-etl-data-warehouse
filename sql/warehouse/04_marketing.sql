-- Where each order came from, what the ads cost, and which campaigns make money.

-- Campaign names differ between the links and the ad platforms: "Snap-Prospecting", "Snap Prospecting".
CREATE OR REPLACE FUNCTION staging.campaign_key(name text) RETURNS text IMMUTABLE LANGUAGE sql AS
$$ SELECT REGEXP_REPLACE(LOWER(TRIM(name)), '[\s_-]+', '_', 'g') $$;

-- One row is a purchase. When it was reported more than once, the first visit counts.
CREATE OR REPLACE VIEW staging.web_transactions AS
SELECT DISTINCT ON (transaction_id)
       transaction_id, date, device, source, medium, staging.campaign_key(campaign) AS campaign
FROM raw_web.transactions
ORDER BY transaction_id, date,
         campaign = '(not set)',   -- on the same day, a row with a campaign comes first
         campaign, source, medium;

-- One row is a campaign on one day, in riyals.
CREATE OR REPLACE VIEW staging.ad_spend AS
SELECT s.date, s.platform, staging.campaign_key(s.campaign) AS campaign,
       SUM(s.spend * r.rate)          AS spend,
       SUM(s.impressions)::bigint     AS impressions,
       SUM(s.clicks)::bigint          AS clicks,
       SUM(s.purchase_value * r.rate) AS reported_sales
FROM raw_ads.daily_spend s
LEFT JOIN (VALUES ('SAR', 1.00), ('USD', 3.75)) AS r (currency, rate) USING (currency)
GROUP BY s.date, s.platform, staging.campaign_key(s.campaign);

DELETE FROM dwh.fact_web_transactions t
WHERE NOT EXISTS (SELECT 1 FROM staging.web_transactions w WHERE w.transaction_id = t.transaction_id);

INSERT INTO dwh.fact_web_transactions AS t
SELECT transaction_id, date, device, source, medium, campaign FROM staging.web_transactions
ON CONFLICT (transaction_id) DO UPDATE SET
    date = EXCLUDED.date, device = EXCLUDED.device, source = EXCLUDED.source,
    medium = EXCLUDED.medium, campaign = EXCLUDED.campaign
WHERE t.* IS DISTINCT FROM EXCLUDED.*;

DELETE FROM dwh.fact_ad_spend t
WHERE NOT EXISTS (SELECT 1 FROM staging.ad_spend s
                  WHERE (s.date, s.platform, s.campaign) = (t.date, t.platform, t.campaign));

INSERT INTO dwh.fact_ad_spend AS t
SELECT date, platform, campaign, spend, impressions, clicks, reported_sales FROM staging.ad_spend
ON CONFLICT (date, platform, campaign) DO UPDATE SET
    spend = EXCLUDED.spend, impressions = EXCLUDED.impressions, clicks = EXCLUDED.clicks,
    reported_sales = EXCLUDED.reported_sales
WHERE t.* IS DISTINCT FROM EXCLUDED.*;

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
