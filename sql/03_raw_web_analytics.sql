-- Raw layer: the three web analytics reports.

CREATE SCHEMA IF NOT EXISTS raw_web;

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

-- One row is a step of the visit, on one day and device.
CREATE TABLE IF NOT EXISTS raw_web.funnel (
    date     date NOT NULL,
    device   text NOT NULL,
    event    text NOT NULL,
    sessions integer NOT NULL,      -- visits that had this event
    PRIMARY KEY (date, device, event)
);

-- One row is a product number on one day, written as analytics received it.
CREATE TABLE IF NOT EXISTS raw_web.items (
    date          date NOT NULL,
    item_id       text NOT NULL,
    views         integer NOT NULL,
    added_to_cart integer NOT NULL,
    PRIMARY KEY (date, item_id)
);
