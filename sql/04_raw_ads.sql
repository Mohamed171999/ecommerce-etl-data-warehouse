-- Raw layer: ad spend.

CREATE SCHEMA IF NOT EXISTS raw_ads;

-- One row is a campaign on one day.
CREATE TABLE IF NOT EXISTS raw_ads.daily_spend (
    date           date NOT NULL,
    platform       text NOT NULL,
    campaign       text NOT NULL,
    currency       text NOT NULL,
    spend          numeric(12, 2) NOT NULL,
    impressions    bigint,
    clicks         bigint,
    purchase_value numeric(12, 2),  -- sales that the platform says it brought
    PRIMARY KEY (date, platform, campaign)
);
