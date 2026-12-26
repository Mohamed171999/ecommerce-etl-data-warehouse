-- One row is a campaign on one day, in riyals.
SELECT date, platform, campaign, spend, impressions, clicks, reported_sales
FROM dwh.fact_ad_spend
WHERE date <= %(last_day)s
ORDER BY date, campaign;
