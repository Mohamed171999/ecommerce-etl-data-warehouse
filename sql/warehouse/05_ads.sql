-- Ad spend in riyals, with the same campaign names as web analytics.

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

DELETE FROM dwh.fact_ad_spend t
WHERE NOT EXISTS (SELECT 1 FROM staging.ad_spend s
                  WHERE (s.date, s.platform, s.campaign) = (t.date, t.platform, t.campaign));

INSERT INTO dwh.fact_ad_spend AS t
SELECT date, platform, campaign, spend, impressions, clicks, reported_sales FROM staging.ad_spend
ON CONFLICT (date, platform, campaign) DO UPDATE SET
    spend = EXCLUDED.spend, impressions = EXCLUDED.impressions, clicks = EXCLUDED.clicks,
    reported_sales = EXCLUDED.reported_sales
WHERE t.* IS DISTINCT FROM EXCLUDED.*;
