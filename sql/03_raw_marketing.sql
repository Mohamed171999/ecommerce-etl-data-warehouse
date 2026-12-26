-- Raw layer: web analytics, ad spend and product cost.

CREATE SCHEMA IF NOT EXISTS raw_web;
CREATE SCHEMA IF NOT EXISTS raw_ads;
CREATE SCHEMA IF NOT EXISTS raw_erp;

-- One row is a purchase from one source on one day. The same purchase can have several rows.
CREATE TABLE IF NOT EXISTS raw_web.transactions (
    date           date NOT NULL,   -- the day in Riyadh
    transaction_id text NOT NULL,   -- the order number
    device         text,
    source         text NOT NULL,
    medium         text NOT NULL,
    campaign       text NOT NULL,
    revenue        numeric(12, 2),  -- with VAT and shipping
    currency       text,
    PRIMARY KEY (date, transaction_id, source, medium, campaign)
);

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

-- One row is a product cost from a start date.
CREATE TABLE IF NOT EXISTS raw_erp.product_costs (
    product_id text NOT NULL,
    valid_from date NOT NULL,
    unit_cost  numeric(12, 2) NOT NULL,   -- without VAT
    PRIMARY KEY (product_id, valid_from)
);
