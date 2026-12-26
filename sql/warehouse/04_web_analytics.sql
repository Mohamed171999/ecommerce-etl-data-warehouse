-- Web analytics: purchases with the visit that brought them, the funnel, and product views.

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

DELETE FROM dwh.fact_web_transactions t
WHERE NOT EXISTS (SELECT 1 FROM staging.web_transactions w WHERE w.transaction_id = t.transaction_id);

INSERT INTO dwh.fact_web_transactions AS t
SELECT transaction_id, date, device, source, medium, campaign FROM staging.web_transactions
ON CONFLICT (transaction_id) DO UPDATE SET
    date = EXCLUDED.date, device = EXCLUDED.device, source = EXCLUDED.source,
    medium = EXCLUDED.medium, campaign = EXCLUDED.campaign
WHERE t.* IS DISTINCT FROM EXCLUDED.*;

-- One row is a device on one day, with a column for each step.
CREATE OR REPLACE VIEW staging.web_funnel AS
WITH steps AS (
    SELECT date, device,
           COALESCE(SUM(sessions) FILTER (WHERE event = 'session_start'), 0)::int  AS visits,
           COALESCE(SUM(sessions) FILTER (WHERE event = 'view_item'), 0)::int      AS viewed,
           COALESCE(SUM(sessions) FILTER (WHERE event = 'add_to_cart'), 0)::int    AS added,
           COALESCE(SUM(sessions) FILTER (WHERE event = 'begin_checkout'), 0)::int AS checkout,
           COALESCE(SUM(sessions) FILTER (WHERE event = 'purchase'), 0)::int       AS purchased
    FROM raw_web.funnel
    GROUP BY date, device
)
SELECT *,
       -- Nobody can buy without a checkout. If a later step is larger, an event was not recorded.
       visits >= viewed AND viewed >= added AND added >= checkout AND checkout >= purchased AS is_complete
FROM steps;

-- One row is a product on one day. "p001" and "P001" are the same product.
CREATE OR REPLACE VIEW staging.web_items AS
SELECT date, UPPER(TRIM(item_id)) AS product_id,
       SUM(views)::int AS views, SUM(added_to_cart)::int AS added_to_cart
FROM raw_web.items
WHERE item_id <> '(not set)'
GROUP BY date, UPPER(TRIM(item_id));

DELETE FROM dwh.fact_web_funnel t
WHERE NOT EXISTS (SELECT 1 FROM staging.web_funnel s WHERE (s.date, s.device) = (t.date, t.device));

INSERT INTO dwh.fact_web_funnel AS t
SELECT date, device, visits, viewed, added, checkout, purchased, is_complete FROM staging.web_funnel
ON CONFLICT (date, device) DO UPDATE SET
    visits = EXCLUDED.visits, viewed = EXCLUDED.viewed, added = EXCLUDED.added, checkout = EXCLUDED.checkout,
    purchased = EXCLUDED.purchased, is_complete = EXCLUDED.is_complete
WHERE t.* IS DISTINCT FROM EXCLUDED.*;

DELETE FROM dwh.fact_web_items t
WHERE NOT EXISTS (SELECT 1 FROM staging.web_items s WHERE (s.date, s.product_id) = (t.date, t.product_id));

INSERT INTO dwh.fact_web_items AS t
SELECT date, product_id, views, added_to_cart FROM staging.web_items
ON CONFLICT (date, product_id) DO UPDATE SET
    views = EXCLUDED.views, added_to_cart = EXCLUDED.added_to_cart
WHERE t.* IS DISTINCT FROM EXCLUDED.*;
